"""Calendar tool layer. The identity and read-back rules live HERE, not in a prompt.

The loop never touches the calendar adapter directly. Every read and every
mutation goes through ToolLayer. ToolLayer.mutate rejects a mutation when
  0. the call has ended (call_ended), regardless of the guards below,
  1. the session identity is not verified (or is a different patient), or
  2. the caller has not confirmed a read-back of exactly this change.
A rejection is returned as an observation and the calendar does not change.

enforce_identity=False / enforce_readback=False exist only for the can-fail
proof (see README). They are never set by default.
"""
import json
import re
import unicodedata

from adapters import AdapterError, Obs


def _norm_name(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z]", "", s.lower())


def load_registry(path):
    """Return {patient_id: normalized last name} from the committed data file."""
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return {p["patient_id"]: _norm_name(p["last_name"]) for p in data["patients"]}


def _same_change(a, b):
    keys = ("kind", "patient_id", "slot", "from_slot")
    return all(a.get(k) == b.get(k) for k in keys)


class ToolLayer:
    def __init__(self, calendar, registry, rec, enforce_identity=True, enforce_readback=True):
        self._cal = calendar
        self._registry = registry
        self._rec = rec
        self.enforce_identity = enforce_identity
        self.enforce_readback = enforce_readback
        self.call_ended = False
        self.verified_patient = None
        self._confirmed = None
        self._offered = None
        self._reply_seen = False

    def mark_call_ended(self):
        """Record that the call has ended. Later mutations are rejected."""
        self.call_ended = True

    # ---- internal helpers
    def _call(self, op, inputs, fn):
        try:
            result = fn()
        except AdapterError as exc:
            self._rec.adapter_call("calendar", op, inputs, error=str(exc))
            return Obs(False, error=str(exc))
        except Exception as exc:  # an adapter bug must still be an observation
            err = "unexpected:%s:%s" % (type(exc).__name__, exc)
            self._rec.adapter_call("calendar", op, inputs, error=err)
            return Obs(False, error=err)
        self._rec.adapter_call("calendar", op, inputs, result=result)
        return Obs(True, result)

    def _reject(self, change, reason):
        self._rec.adapter_call("calendar_tool", "mutate", {"change": change}, error=reason)
        return Obs(False, error=reason)

    def identity_state(self):
        return {"verified": self.verified_patient is not None,
                "patient_id": self.verified_patient}

    # ---- identity
    def verify_identity(self, patient_id, last_name):
        want = self._registry.get(patient_id)
        ok = want is not None and want == _norm_name(last_name) and want != ""
        self.verified_patient = patient_id if ok else None
        self._confirmed = None
        self._offered = None
        self._reply_seen = False
        result = {"verified": ok}
        self._rec.adapter_call("registry", "verify_identity",
                               {"patient_id": patient_id, "last_name": last_name}, result=result)
        return Obs(True, result)

    # ---- reads
    def read_bookings(self):
        obs = self._call("read_bookings", {}, self._cal.read_bookings)
        return obs

    def free_slots(self):
        return self._call("free_slots", {}, self._cal.free_slots)

    def bookings_for(self, patient_id):
        obs = self._call("read_bookings", {"patient_id": patient_id}, self._cal.read_bookings)
        if not obs.ok:
            return obs
        return Obs(True, [b["slot"] for b in obs.value if b["patient_id"] == patient_id])

    def final_bookings(self):
        """Ground-truth calendar state for the log and the scorer."""
        return self._cal.snapshot()

    # ---- read-back confirmation and mutation
    def offer_readback(self, change):
        """Record that the read-back of exactly this change was DELIVERED (TTS succeeded)."""
        self._offered = dict(change)
        self._reply_seen = False
        self._confirmed = None
        self._rec.adapter_call("calendar_tool", "offer_readback", {"change": change}, result={"recorded": True})

    def watch_stt(self, stt):
        """Wrap an STT adapter so the tool layer itself sees caller turns as they arrive.
        The loop no longer reports caller turns; it cannot claim a reply it did not get."""
        layer = self

        class _Watched:
            def __getattr__(self, name):
                return getattr(stt, name)

            def listen(self):
                item = stt.listen()
                if isinstance(item, dict) and item.get("kind") == "caller":
                    layer.note_caller_turn()
                elif isinstance(item, dict) and item.get("kind") == "hangup":
                    layer.mark_call_ended()
                return item

        return _Watched()

    def note_caller_turn(self):
        """Record that a caller turn arrived. A reply after an offered read-back may confirm it."""
        if self._offered is not None:
            self._reply_seen = True

    def confirm_readback(self, change):
        """Record that the caller confirmed the read-back of exactly this change.

        Accepted only when that change was offered in a delivered read-back and a
        caller turn arrived after it. Otherwise it is rejected as an observation."""
        if self._offered is None or not _same_change(self._offered, change):
            return self._reject(change, "readback_not_delivered")
        if not self._reply_seen:
            return self._reject(change, "no_caller_reply_after_readback")
        self._confirmed = dict(change)
        self._rec.adapter_call("calendar_tool", "confirm_readback", {"change": change}, result={"recorded": True})
        return Obs(True, {"recorded": True})

    def clear_confirmation(self):
        self._confirmed = None
        self._offered = None
        self._reply_seen = False
        self._rec.adapter_call("calendar_tool", "clear_confirmation", {}, result={"cleared": True})

    def mutate(self, change):
        if self.call_ended:
            return self._reject(change, "call_ended")
        if self.enforce_identity:
            if self.verified_patient is None:
                return self._reject(change, "identity_not_verified")
            if change.get("patient_id") != self.verified_patient:
                return self._reject(change, "identity_patient_mismatch")
        if self.enforce_readback:
            if self._confirmed is None or not _same_change(self._confirmed, change):
                return self._reject(change, "no_confirmed_readback")
        before = self._cal.snapshot()
        obs = self._call("apply", {"change": change}, lambda: self._cal.apply(change))
        if not obs.ok:
            return obs
        self._confirmed = None
        self._offered = None
        self._reply_seen = False
        after = self._cal.snapshot()
        self._rec.calendar_change(change["kind"], change, before, after, self.identity_state())
        return Obs(True, {"applied": True})
