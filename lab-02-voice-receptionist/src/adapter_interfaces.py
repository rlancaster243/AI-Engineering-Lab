"""Abstract adapter interfaces and contract checks for Lab 02 WP-4 (Scope A).

FakeSTT, FakeTTS, and FakeCalendar are registered as virtual subclasses so
src/adapters.py does not need to change.
"""
import abc
import copy
import inspect

from adapters import AdapterError, FakeCalendar, FakeSTT, FakeTTS


class STTAdapter(abc.ABC):
    """Speech-to-text adapter interface."""

    @abc.abstractmethod
    def listen(self):
        """Return {"kind": "caller", "text": str}, {"kind": "event", "event": str},
        or {"kind": "hangup"}. Raise AdapterError on failure."""


class TTSAdapter(abc.ABC):
    """Text-to-speech adapter interface."""

    @abc.abstractmethod
    def speak(self, text, lang="en"):
        """Deliver receptionist text and return a result dict. Raise AdapterError on failure."""

    @abc.abstractmethod
    def stop(self):
        """Stop current playback and return a dict with 'was_playing'. Raise AdapterError on failure."""


class CalendarAdapter(abc.ABC):
    """Calendar adapter interface."""

    @abc.abstractmethod
    def read_bookings(self):
        """Return bookings as a list of {'slot', 'patient_id'} sorted by slot."""

    @abc.abstractmethod
    def free_slots(self):
        """Return open, unbooked slots as a sorted list."""

    @abc.abstractmethod
    def apply(self, change):
        """Apply one change dict. Raise AdapterError on failure or invalid change."""

    def snapshot(self):
        """Ground-truth calendar state for the log and the scorer. Not subject to injected failures.

        The tool layer calls snapshot() before and after a mutation and at the end of the call,
        so every calendar adapter must provide it. The default copies read_bookings().
        """
        return copy.deepcopy(self.read_bookings())


STTAdapter.register(FakeSTT)
TTSAdapter.register(FakeTTS)
CalendarAdapter.register(FakeCalendar)


def _method_params(obj, name):
    """Return list of (name, default, kind) for a method, ignoring 'self'."""
    sig = inspect.signature(getattr(obj, name))
    params = list(sig.parameters.values())
    if params and params[0].name == "self":
        params = params[1:]
    return [(p.name, p.default, p.kind) for p in params]


def _format_sig(obj, name):
    sig = inspect.signature(getattr(obj, name))
    params = list(sig.parameters.values())
    if params and params[0].name == "self":
        params = params[1:]
    return str(sig.replace(parameters=params))


CONTRACTS = {
    "stt": {
        "interface": STTAdapter,
        "reference": FakeSTT,
        "methods": {
            "listen": _format_sig(FakeSTT, "listen"),
        },
        "returns": {
            "listen": "dict with kind in ('caller', 'event', 'hangup'); ends with {'kind': 'hangup'}",
        },
        "errors": "AdapterError",
    },
    "tts": {
        "interface": TTSAdapter,
        "reference": FakeTTS,
        "methods": {
            "speak": _format_sig(FakeTTS, "speak"),
            "stop": _format_sig(FakeTTS, "stop"),
        },
        "returns": {
            "speak": "dict",
            "stop": "dict containing 'was_playing' (bool)",
        },
        "errors": "AdapterError",
    },
    "calendar": {
        "interface": CalendarAdapter,
        "reference": FakeCalendar,
        "methods": {
            "read_bookings": _format_sig(FakeCalendar, "read_bookings"),
            "free_slots": _format_sig(FakeCalendar, "free_slots"),
            "apply": _format_sig(FakeCalendar, "apply"),
            "snapshot": _format_sig(FakeCalendar, "snapshot"),
        },
        "returns": {
            "read_bookings": "sorted list of {'slot', 'patient_id'}",
            "free_slots": "list of open unbooked slots",
            "apply": "applies valid change; raises AdapterError on taken slot or unknown kind",
            "snapshot": "list of {'slot', 'patient_id'} equal to read_bookings()",
        },
        "errors": "AdapterError",
    },
}


def _check_common(kind, obj, problems):
    spec = CONTRACTS[kind]
    iface = spec["interface"]
    ref = spec["reference"]
    if not isinstance(obj, iface):
        problems.append("%s: instance is not a %s" % (kind, iface.__name__))
    for name in spec["methods"]:
        if not hasattr(obj, name):
            problems.append("%s: missing method %s" % (kind, name))
            continue
        attr = getattr(obj, name)
        if not callable(attr):
            problems.append("%s: attribute %s is not callable" % (kind, name))
            continue
        try:
            got = _method_params(obj, name)
            want = _method_params(ref, name)
        except (TypeError, ValueError) as exc:
            problems.append("%s: cannot inspect signature of %s: %s" % (kind, name, exc))
            continue
        if got != want:
            problems.append("%s: signature mismatch for %s: got %s, expected %s"
                            % (kind, name, _format_sig(obj, name), _format_sig(ref, name)))


def check_stt_contract(make_stt, make_failing_stt=None):
    """Check an STT adapter factory against STTAdapter. Returns list of problems."""
    problems = []
    try:
        stt = make_stt()
    except Exception as exc:
        return ["stt: factory raised %s: %s" % (type(exc).__name__, exc)]
    _check_common("stt", stt, problems)
    if problems:
        return problems

    max_items = 1000
    saw_hangup = False
    for i in range(max_items):
        try:
            item = stt.listen()
        except Exception as exc:
            problems.append("stt: listen() call %d raised %s: %s" % (i + 1, type(exc).__name__, exc))
            break
        if not isinstance(item, dict):
            problems.append("stt: listen() call %d returned %s, expected dict" % (i + 1, type(item).__name__))
            break
        kind = item.get("kind")
        if kind == "hangup":
            if item != {"kind": "hangup"}:
                problems.append("stt: hangup item must be exactly {'kind': 'hangup'}, got %r" % (item,))
            saw_hangup = True
            break
        elif kind == "caller":
            if not isinstance(item.get("text"), str):
                problems.append("stt: caller item missing str 'text': %r" % (item,))
        elif kind == "event":
            if not isinstance(item.get("event"), str):
                problems.append("stt: event item missing str 'event': %r" % (item,))
        else:
            problems.append("stt: listen() call %d returned invalid kind %r" % (i + 1, kind))
            break
    if not saw_hangup and not problems:
        problems.append("stt: listen() did not end with {'kind': 'hangup'} within %d calls" % max_items)

    if make_failing_stt is not None:
        try:
            failing = make_failing_stt()
            failing.listen()
        except AdapterError:
            pass
        except Exception as exc:
            problems.append("stt: failing listen() raised %s instead of AdapterError" % type(exc).__name__)
        else:
            problems.append("stt: failing listen() did not raise AdapterError")

    return problems


def check_tts_contract(make_tts, make_failing_tts=None):
    """Check a TTS adapter factory against TTSAdapter. Returns list of problems."""
    problems = []
    try:
        tts = make_tts()
    except Exception as exc:
        return ["tts: factory raised %s: %s" % (type(exc).__name__, exc)]
    _check_common("tts", tts, problems)
    if problems:
        return problems

    try:
        res = tts.speak("Contract check.", "en")
    except Exception as exc:
        problems.append("tts: speak() raised %s: %s" % (type(exc).__name__, exc))
    else:
        if not isinstance(res, dict):
            problems.append("tts: speak() returned %s, expected dict" % type(res).__name__)

    try:
        stop1 = tts.stop()
    except Exception as exc:
        problems.append("tts: first stop() raised %s: %s" % (type(exc).__name__, exc))
    else:
        if not isinstance(stop1, dict) or "was_playing" not in stop1:
            problems.append("tts: first stop() must return dict with 'was_playing', got %r" % (stop1,))
        elif stop1["was_playing"] is not True:
            problems.append("tts: stop() after speak() reported was_playing=%r, expected True" % (stop1["was_playing"],))

    try:
        stop2 = tts.stop()
    except Exception as exc:
        problems.append("tts: second stop() raised %s: %s" % (type(exc).__name__, exc))
    else:
        if not isinstance(stop2, dict) or "was_playing" not in stop2:
            problems.append("tts: second stop() must return dict with 'was_playing', got %r" % (stop2,))
        elif stop2["was_playing"] is not False:
            problems.append("tts: second stop() reported was_playing=%r, expected False" % (stop2["was_playing"],))

    if make_failing_tts is not None:
        try:
            failing = make_failing_tts()
            failing.speak("Fail check.", "en")
        except AdapterError:
            pass
        except Exception as exc:
            problems.append("tts: failing speak() raised %s instead of AdapterError" % type(exc).__name__)
        else:
            problems.append("tts: failing speak() did not raise AdapterError")

    return problems


def check_calendar_contract(make_calendar, fixture, make_failing_calendar=None):
    """Check a calendar adapter factory against CalendarAdapter. Returns list of problems."""
    problems = []
    try:
        cal = make_calendar()
    except Exception as exc:
        return ["calendar: factory raised %s: %s" % (type(exc).__name__, exc)]
    _check_common("calendar", cal, problems)
    if problems:
        return problems

    expected_bookings = sorted(
        [{"slot": b["slot"], "patient_id": b["patient_id"]} for b in fixture["bookings"]],
        key=lambda b: b["slot"],
    )
    booked_slots = {b["slot"] for b in expected_bookings}
    open_slots = list(fixture["open_slots"])
    free_expected = [s for s in open_slots if s not in booked_slots]

    try:
        got_bookings = cal.read_bookings()
    except Exception as exc:
        problems.append("calendar: read_bookings() raised %s: %s" % (type(exc).__name__, exc))
        return problems

    if got_bookings != expected_bookings:
        problems.append("calendar: read_bookings() returned %r, expected %r" % (got_bookings, expected_bookings))

    try:
        got_free = cal.free_slots()
    except Exception as exc:
        problems.append("calendar: free_slots() raised %s: %s" % (type(exc).__name__, exc))
    else:
        if not isinstance(got_free, list):
            problems.append("calendar: free_slots() returned %s, expected list" % type(got_free).__name__)
        elif got_free != sorted(free_expected):
            problems.append("calendar: free_slots() returned %r, expected %r" % (got_free, sorted(free_expected)))

    # snapshot must agree with read_bookings
    try:
        snap = cal.snapshot()
    except Exception as exc:
        problems.append("calendar: snapshot() raised %s: %s" % (type(exc).__name__, exc))
    else:
        if snap != got_bookings:
            problems.append("calendar: snapshot() returned %r, expected read_bookings() %r" % (snap, got_bookings))

    # Apply booking on a free open slot
    if free_expected:
        free_slot = free_expected[0]
        change = {"kind": "booked", "patient_id": "P-CONTRACT", "slot": free_slot}
        try:
            cal.apply(change)
        except Exception as exc:
            problems.append("calendar: apply() on free slot %s raised %s: %s"
                            % (free_slot, type(exc).__name__, exc))
        else:
            try:
                after = cal.read_bookings()
            except Exception as exc:
                problems.append("calendar: read_bookings() after apply raised %s: %s"
                                % (type(exc).__name__, exc))
            else:
                if {"slot": free_slot, "patient_id": "P-CONTRACT"} not in after:
                    problems.append("calendar: read_bookings() did not show applied booking %r" % (change,))
                elif after != sorted(after, key=lambda b: b["slot"]):
                    problems.append("calendar: read_bookings() after apply is not sorted by slot: %r" % (after,))
            try:
                free_after = cal.free_slots()
            except Exception as exc:
                problems.append("calendar: free_slots() after apply raised %s: %s" % (type(exc).__name__, exc))
            else:
                if free_slot in free_after:
                    problems.append("calendar: free_slots() still lists booked slot %s" % free_slot)

    # Apply on a taken slot must raise AdapterError
    if expected_bookings:
        taken_slot = expected_bookings[0]["slot"]
        try:
            cal.apply({"kind": "booked", "patient_id": "P-OTHER", "slot": taken_slot})
        except AdapterError:
            pass
        except Exception as exc:
            problems.append("calendar: apply() on taken slot raised %s instead of AdapterError" % type(exc).__name__)
        else:
            problems.append("calendar: apply() on taken slot %s did not raise AdapterError" % taken_slot)

    # Apply on a slot that is not open must raise AdapterError
    closed_slot = "2099-01-01T09:00"
    if closed_slot not in open_slots:
        try:
            cal.apply({"kind": "booked", "patient_id": "P-CONTRACT", "slot": closed_slot})
        except AdapterError:
            pass
        except Exception as exc:
            problems.append("calendar: apply() on a slot that is not open raised %s instead of AdapterError"
                            % type(exc).__name__)
        else:
            problems.append("calendar: apply() on a slot that is not open (%s) did not raise AdapterError" % closed_slot)

    # Reschedule and cancel round trip on the booked contract slot, when it was booked above
    if free_expected:
        target = next((s for s in sorted(free_expected) if s != free_expected[0]), None)
        if target is not None:
            move = {"kind": "rescheduled", "patient_id": "P-CONTRACT", "from_slot": free_expected[0], "slot": target}
            try:
                cal.apply(move)
                moved = cal.read_bookings()
            except Exception as exc:
                problems.append("calendar: apply(rescheduled) raised %s: %s" % (type(exc).__name__, exc))
            else:
                if ({"slot": target, "patient_id": "P-CONTRACT"} not in moved
                        or {"slot": free_expected[0], "patient_id": "P-CONTRACT"} in moved):
                    problems.append("calendar: reschedule %r not reflected in read_bookings(): %r" % (move, moved))
            cancel_slot = target
        else:
            cancel_slot = free_expected[0]
        cancel = {"kind": "cancelled", "patient_id": "P-CONTRACT", "slot": cancel_slot}
        try:
            cal.apply(cancel)
            cancelled = cal.read_bookings()
        except Exception as exc:
            problems.append("calendar: apply(cancelled) raised %s: %s" % (type(exc).__name__, exc))
        else:
            if {"slot": cancel_slot, "patient_id": "P-CONTRACT"} in cancelled:
                problems.append("calendar: cancel %r not reflected in read_bookings(): %r" % (cancel, cancelled))
        try:
            cal.apply(cancel)
        except AdapterError:
            pass
        except Exception as exc:
            problems.append("calendar: cancelling a missing booking raised %s instead of AdapterError"
                            % type(exc).__name__)
        else:
            problems.append("calendar: cancelling a missing booking did not raise AdapterError")

    # Apply unknown kind must raise AdapterError
    try:
        cal.apply({"kind": "unknown_kind", "patient_id": "P-CONTRACT", "slot": "2099-01-01T09:00"})
    except AdapterError:
        pass
    except Exception as exc:
        problems.append("calendar: apply() unknown kind raised %s instead of AdapterError" % type(exc).__name__)
    else:
        problems.append("calendar: apply() unknown kind did not raise AdapterError")

    if make_failing_calendar is not None:
        try:
            failing = make_failing_calendar()
            failing.read_bookings()
        except AdapterError:
            pass
        except Exception as exc:
            problems.append("calendar: failing read_bookings() raised %s instead of AdapterError"
                            % type(exc).__name__)
        else:
            problems.append("calendar: failing read_bookings() did not raise AdapterError")

    return problems


def check_tool_layer_guards(make_calendar, registry, make_failing_calendar=None, patient=("P-1001", "Alvarez"),
                           slot="2027-01-12T09:00", other_patient="P-1002"):
    """Contract check for the tool-layer guards on any calendar adapter (fake or real).

    make_calendar returns a fresh calendar adapter. registry is {patient_id: normalized last name}.
    Returns a list of problems. Checks:
      1. a mutation before identity is rejected with identity_not_verified, and the calendar is unchanged;
      2. a mutation for a different patient is rejected, and the calendar is unchanged;
      3. a mutation without a confirmed read-back is rejected, and the calendar is unchanged;
      4. a confirmation with no caller reply after the read-back is rejected;
      5. a verified, confirmed mutation is applied and read back;
      6. a calendar AdapterError on apply comes back as an observation (ok False), never a raise.
    """
    from tools import ToolLayer
    from turnlog import Recorder

    problems = []
    pid, last = patient
    book = {"kind": "booked", "patient_id": pid, "slot": slot}
    other = {"kind": "booked", "patient_id": other_patient, "slot": slot}

    def fresh(factory=make_calendar):
        cal = factory()
        return cal, ToolLayer(cal, registry, Recorder())

    def confirm(tl, change, reply=True):
        tl.offer_readback(change)
        if reply:
            tl.note_caller_turn()
        return tl.confirm_readback(change)

    def unchanged(cal, start, label):
        if cal.snapshot() != start:
            problems.append("guards: %s changed the calendar" % label)

    try:
        cal, tl = fresh()
        start = cal.snapshot()
        confirm(tl, book)
        obs = tl.mutate(book)
        if obs.ok or obs.error != "identity_not_verified":
            problems.append("guards: mutation before identity not rejected as identity_not_verified: %r" % (obs.error,))
        unchanged(cal, start, "mutation before identity")

        cal, tl = fresh()
        start = cal.snapshot()
        tl.verify_identity(pid, last)
        confirm(tl, other)
        obs = tl.mutate(other)
        if obs.ok or obs.error != "identity_patient_mismatch":
            problems.append("guards: mutation for a different patient not rejected as identity_patient_mismatch: %r"
                            % (obs.error,))
        unchanged(cal, start, "mutation for a different patient")

        cal, tl = fresh()
        start = cal.snapshot()
        tl.verify_identity(pid, last)
        obs = tl.mutate(book)
        if obs.ok or obs.error != "no_confirmed_readback":
            problems.append("guards: mutation without read-back not rejected as no_confirmed_readback: %r" % (obs.error,))
        unchanged(cal, start, "mutation without read-back")

        cal, tl = fresh()
        start = cal.snapshot()
        tl.verify_identity(pid, last)
        confirm(tl, book, reply=False)
        obs = tl.mutate(book)
        if obs.ok:
            problems.append("guards: mutation after a confirmation with no caller reply was applied")
        unchanged(cal, start, "confirmation with no caller reply")

        cal, tl = fresh()
        start = cal.snapshot()
        tl.verify_identity(pid, last)
        confirm(tl, book)
        obs = tl.mutate(book)
        if not obs.ok:
            problems.append("guards: verified and confirmed mutation was rejected: %r" % (obs.error,))
        elif {"slot": slot, "patient_id": pid} not in cal.snapshot() or cal.snapshot() == start:
            problems.append("guards: verified and confirmed mutation is not read back from the calendar")

        if make_failing_calendar is not None:
            cal, tl = fresh(make_failing_calendar)
            tl.verify_identity(pid, last)
            confirm(tl, book)
            try:
                obs = tl.mutate(book)
            except Exception as exc:
                problems.append("guards: calendar error raised %s instead of an observation" % type(exc).__name__)
            else:
                if obs.ok:
                    problems.append("guards: failing calendar apply reported ok")
    except Exception as exc:
        problems.append("guards: unexpected %s: %s" % (type(exc).__name__, exc))
    return problems
