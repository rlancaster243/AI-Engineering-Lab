"""Per-stage CPU timing wrappers for Lab 02 WP-4 (Scope A).

Latency is measured outside the adapters with time.process_time and never
written into turn logs or scorer results.
"""
import time


class StageTimer:
    """Accumulates CPU seconds and call counts for each adapter stage."""

    def __init__(self):
        self.stt = 0.0
        self.tts = 0.0
        self.calendar = 0.0
        self.calls = {"stt": 0, "tts": 0, "calendar": 0}

    def add(self, stage, elapsed):
        setattr(self, stage, getattr(self, stage) + elapsed)
        self.calls[stage] += 1

    def as_dict(self):
        return {
            "stt": self.stt,
            "tts": self.tts,
            "calendar": self.calendar,
            "calls": dict(self.calls),
        }


class _TimedBase:
    def __init__(self, inner, timer, stage):
        self._inner = inner
        self._timer = timer
        self._stage = stage

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def _time(self, fn):
        t0 = time.process_time()
        try:
            return fn()
        finally:
            self._timer.add(self._stage, time.process_time() - t0)


class TimedSTT(_TimedBase):
    def __init__(self, inner, timer):
        super().__init__(inner, timer, "stt")

    def listen(self):
        return self._time(self._inner.listen)


class TimedTTS(_TimedBase):
    def __init__(self, inner, timer):
        super().__init__(inner, timer, "tts")

    def speak(self, text, lang="en"):
        return self._time(lambda: self._inner.speak(text, lang))

    def stop(self):
        return self._time(self._inner.stop)


class TimedCalendar(_TimedBase):
    def __init__(self, inner, timer):
        super().__init__(inner, timer, "calendar")

    def read_bookings(self):
        return self._time(self._inner.read_bookings)

    def free_slots(self):
        return self._time(self._inner.free_slots)

    def apply(self, change):
        return self._time(lambda: self._inner.apply(change))


def cpu_model():
    """Return the 'model name' line from /proc/cpuinfo, or 'unknown'."""
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as fh:
            for line in fh:
                if line.lower().startswith("model name"):
                    parts = line.split(":", 1)
                    if len(parts) == 2 and parts[1].strip():
                        return parts[1].strip()
    except OSError:
        pass
    return "unknown"
