"""Fake STT, TTS, and calendar adapters. Text only. No audio, no network."""
import copy


class AdapterError(Exception):
    """An adapter failed. The loop turns this into an observation."""


class Obs:
    """Observation returned to the loop: a result or an error, never a raise."""

    def __init__(self, ok, value=None, error=None):
        self.ok = ok
        self.value = value
        self.error = error


class FakeSTT:
    """Returns the next caller or event item from the script. No audio.

    fail_calls: {call_number: message}. A failed call does not consume an item.
    """

    def __init__(self, items, fail_calls=None):
        self._items = [dict(i) for i in items]
        self._pos = 0
        self._calls = 0
        self.fail_calls = dict(fail_calls or {})

    @classmethod
    def from_dialogue(cls, dialogue, fail_calls=None):
        """Keep caller and event turns only. Receptionist turns are dropped,
        and so are the script's language labels and event descriptions."""
        items = []
        for turn in dialogue:
            if turn.get("speaker") == "caller":
                items.append({"kind": "caller", "text": turn["text"]})
            elif turn.get("speaker") == "event":
                items.append({"kind": "event", "event": turn["event"]})
        return cls(items, fail_calls)

    def listen(self):
        self._calls += 1
        if self._calls in self.fail_calls:
            raise AdapterError(self.fail_calls[self._calls])
        if self._pos >= len(self._items):
            return {"kind": "hangup"}
        item = self._items[self._pos]
        self._pos += 1
        return dict(item)

    @property
    def remaining(self):
        return len(self._items) - self._pos


class FakeTTS:
    """Records receptionist text. No audio is played."""

    def __init__(self, fail_calls=None, fail_stop_calls=None):
        self.spoken = []
        self.playing = False
        self._calls = 0
        self._stop_calls = 0
        self.fail_calls = dict(fail_calls or {})
        self.fail_stop_calls = dict(fail_stop_calls or {})

    def speak(self, text, lang="en"):
        self._calls += 1
        if self._calls in self.fail_calls:
            raise AdapterError(self.fail_calls[self._calls])
        self.spoken.append({"text": text, "lang": lang})
        self.playing = True
        return {"recorded": True, "chars": len(text)}

    def stop(self):
        self._stop_calls += 1
        if self._stop_calls in self.fail_stop_calls:
            raise AdapterError(self.fail_stop_calls[self._stop_calls])
        was = self.playing
        self.playing = False
        return {"was_playing": was}


class FakeCalendar:
    """In-memory calendar that starts from the test set calendar_fixture.

    fail_ops: {operation: number_of_failures_left}. Operations: read_bookings,
    apply.
    """

    def __init__(self, fixture, fail_ops=None, allow_double_book=False):
        self.allow_double_book = allow_double_book  # can-fail proof only: the fake calendar stops refusing a taken slot
        self.open_slots = list(fixture["open_slots"])
        self._bookings = {b["slot"]: b["patient_id"] for b in fixture["bookings"]}
        self.fail_ops = dict(fail_ops or {})

    def _maybe_fail(self, op):
        if self.fail_ops.get(op, 0) > 0:
            self.fail_ops[op] -= 1
            raise AdapterError("calendar_unavailable:" + op)

    def bookings(self):
        """Ground truth state. Not subject to injected failures."""
        return [{"slot": s, "patient_id": p} for s, p in sorted(self._bookings.items())]

    def read_bookings(self):
        self._maybe_fail("read_bookings")
        return self.bookings()

    def free_slots(self):
        self._maybe_fail("read_bookings")
        return [s for s in sorted(self.open_slots) if s not in self._bookings]

    def apply(self, change):
        """Apply one change. Raises AdapterError on an invalid change."""
        self._maybe_fail("apply")
        kind = change["kind"]
        slot = change.get("slot")
        pid = change["patient_id"]
        if kind == "booked":
            self._require_free(slot)
            self._bookings[slot] = pid
        elif kind == "cancelled":
            if self._bookings.get(slot) != pid:
                raise AdapterError("no_such_booking")
            del self._bookings[slot]
        elif kind == "rescheduled":
            old = change.get("from_slot")
            if self._bookings.get(old) != pid:
                raise AdapterError("no_such_booking")
            self._require_free(slot)
            del self._bookings[old]
            self._bookings[slot] = pid
        else:
            raise AdapterError("unknown_change_kind")

    def _require_free(self, slot):
        if slot not in self.open_slots:
            raise AdapterError("slot_not_open")
        if slot in self._bookings and not self.allow_double_book:
            raise AdapterError("slot_taken")

    def snapshot(self):
        return copy.deepcopy(self.bookings())
