"""Adapter selector for Lab 02 WP-4 (Scope A)."""
from adapters import FakeCalendar, FakeSTT, FakeTTS
from audio_files import FileTTS

REGISTRY = {
    "stt": frozenset({"fake"}),
    "tts": frozenset({"fake", "file"}),
    "calendar": frozenset({"fake"}),
}

DEFAULTS = {
    "stt": "fake",
    "tts": "fake",
    "calendar": "fake",
}


class UnknownAdapter(Exception):
    """Raised when an adapter name is not allowed in Scope A."""


def available():
    """Return allowed adapter names per kind as sorted lists."""
    return {k: sorted(v) for k, v in REGISTRY.items()}


def validate(kind, name):
    """Validate (kind, name) without constructing an adapter. Raises UnknownAdapter if invalid."""
    if kind not in REGISTRY:
        raise UnknownAdapter("unknown adapter kind %r; allowed kinds: %s" % (kind, ", ".join(sorted(REGISTRY))))
    allowed = sorted(REGISTRY[kind])
    if name not in REGISTRY[kind]:
        raise UnknownAdapter(
            "unknown %s adapter %r; allowed: %s (real engines wait for the Scope B pick)"
            % (kind, name, ", ".join(allowed))
        )


def select(kind, name, **opts):
    """Construct and return (adapter, label) for the requested kind and name."""
    validate(kind, name)
    if kind == "stt":
        if "dialogue" in opts:
            return FakeSTT.from_dialogue(opts["dialogue"], opts.get("fail_calls")), name
        return FakeSTT(opts.get("items", []), opts.get("fail_calls")), name
    if kind == "tts":
        if name == "fake":
            return FakeTTS(opts.get("fail_calls"), opts.get("fail_stop_calls")), name
        if not isinstance(opts.get("out_dir"), str) or not opts.get("out_dir"):
            raise ValueError("tts adapter 'file' requires a non-empty out_dir path")
        return FileTTS(
            opts["out_dir"],
            inner=opts.get("inner"),
            fail_calls=opts.get("fail_calls"),
            fail_stop_calls=opts.get("fail_stop_calls"),
        ), name
    if kind == "calendar":
        if "fixture" not in opts:
            raise ValueError("calendar adapter 'fake' requires fixture")
        return FakeCalendar(
            opts["fixture"],
            opts.get("fail_ops"),
            allow_double_book=opts.get("allow_double_book", False),
        ), name
    raise UnknownAdapter("unknown adapter kind %r" % (kind,))
