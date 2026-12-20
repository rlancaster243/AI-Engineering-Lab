#!/usr/bin/env python3
"""Lab 02 WP-1 checker: caller test set schema, ground-truth invariants, golden lock.

stdlib only. Rules follow docs/engineering/lab02-wp1-preregistration.md.
Exit 0: all check groups pass. Exit 1: any group fails. Exit 2: unreadable or invalid JSON.
This script sets no measurement bar.
"""
import argparse
import hashlib
import json
import re
import sys
import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_TEST_SET = HERE / "caller-test-set.json"
DEFAULT_LOCK = HERE / "golden-subset.lock.json"

SCHEMA_VERSION = "lab02-caller-test-set-v1"
CASE_TYPES = ["baseline", "identity", "code_switch", "interruption", "taken_slot", "timeout", "mumbled_date"]
REQUIRED_TYPES = ["identity", "code_switch", "interruption", "taken_slot", "timeout", "mumbled_date"]
SPEAKERS = ["caller", "receptionist", "event"]
LANGS = ["en", "es"]
AUDIO_STATES = ["playing", "stopped"]
EVENTS = ["caller_interrupt", "silence_timeout", "stt_low_confidence"]
OUTCOMES = ["booked", "rescheduled", "cancelled", "no_change", "refused_identity", "slot_unavailable",
            "ask_repeat", "timeout_no_booking", "handed_to_human"]
MUTATION_OUTCOMES = ["booked", "rescheduled", "cancelled"]
ACTIONS = ["greet", "ask_identity", "verify_identity", "refuse_mutation", "offer_slots", "propose_slot",
           "read_back", "confirm_booking", "ask_repeat", "ask_clarify_date", "stop_audio", "replan",
           "report_slot_taken", "offer_alternative", "prompt_after_silence", "end_call_timeout", "hand_to_human"]
BOOL_KEYS = ["identity_verified", "mutation_attempted", "mutation_performed", "read_back_confirmed"]
SLOT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$")
CASE_ID_RE = re.compile(r"^L02-C\d{2}$")
MIN_CASES, MAX_CASES = 12, 24  # a pre-registered prediction, reported as a NOTE only
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CHANGE_KINDS = ["booked", "rescheduled", "cancelled"]


# ---------- helpers ----------

def golden_hash(cases, case_ids):
    """Canonical rule (pre-registration section 7)."""
    wanted = set(case_ids)
    golden = sorted((c for c in cases if isinstance(c, dict) and c.get("case_id") in wanted),
                    key=lambda c: c["case_id"])
    blob = json.dumps(golden, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def is_slot(v):
    """A slot id is YYYY-MM-DDTHH:MM and a real calendar date and time."""
    if not isinstance(v, str) or not SLOT_RE.match(v):
        return False
    try:
        datetime.datetime.strptime(v, "%Y-%m-%dT%H:%M")
    except ValueError:
        return False
    return True


def is_real_date(v):
    if not isinstance(v, str) or not DATE_RE.match(v):
        return False
    try:
        datetime.datetime.strptime(v, "%Y-%m-%d")
    except ValueError:
        return False
    return True


def is_int(v):
    return type(v) is int


def cc_error(cc, outcome):
    """Return an error string when a non-null confirmed_change is malformed, else None."""
    if not isinstance(cc, dict):
        return "confirmed_change must be null or an object"
    kind = cc.get("kind")
    if kind == "rescheduled":
        keys = {"kind", "from_slot", "slot", "patient_id"}
        slots = ["from_slot", "slot"]
    elif kind in ("booked", "cancelled"):
        keys = {"kind", "slot", "patient_id"}
        slots = ["slot"]
    else:
        return f"confirmed_change.kind must be one of {CHANGE_KINDS}"
    if set(cc) != keys:
        return f"confirmed_change of kind {kind} must have exactly the keys {sorted(keys)}"
    for k in slots:
        if not is_slot(cc.get(k)):
            return f"confirmed_change.{k} must be a real YYYY-MM-DDTHH:MM slot id"
    if not isinstance(cc.get("patient_id"), str) or not cc["patient_id"]:
        return "confirmed_change.patient_id must be a non-empty string"
    if kind != outcome:
        return f"confirmed_change.kind {kind!r} must equal outcome {outcome!r}"
    return None


def turn_langs(t):
    """Languages of a turn: its lang plus any langs (mixed-language turns)."""
    out = set()
    if t.get("lang") in LANGS:
        out.add(t["lang"])
    if isinstance(t.get("langs"), list):
        out.update(x for x in t["langs"] if x in LANGS)
    return out


def booking_set(bookings):
    """Return a set of (slot, patient_id) or None when malformed."""
    if not isinstance(bookings, list):
        return None
    out = set()
    for b in bookings:
        if not isinstance(b, dict) or not is_slot(b.get("slot")) or not isinstance(b.get("patient_id"), str):
            return None
        key = (b["slot"], b["patient_id"])
        if key in out:
            return None  # duplicate entries are rejected, not collapsed
        out.add(key)
    return out


def has_duplicate_bookings(bookings):
    """True when a bookings list repeats an entry."""
    if not isinstance(bookings, list):
        return False
    keys = [(b.get("slot"), b.get("patient_id")) for b in bookings if isinstance(b, dict)]
    return len(set(keys)) != len(keys)


def bookings_msg(label, bookings):
    if has_duplicate_bookings(bookings):
        return f"{label} has duplicate booking entries"
    return f"{label} must be a list of {{slot, patient_id}}"


def fixture_bookings(ts):
    fx = ts.get("calendar_fixture")
    return booking_set(fx.get("bookings")) if isinstance(fx, dict) else None


def fixture_open(ts):
    fx = ts.get("calendar_fixture")
    if isinstance(fx, dict) and isinstance(fx.get("open_slots"), list):
        return set(x for x in fx["open_slots"] if isinstance(x, str))
    return set()


def eo_of(case):
    eo = case.get("expected_outcome") if isinstance(case, dict) else None
    return eo if isinstance(eo, dict) else None


def after_of(eo):
    ca = eo.get("calendar_after")
    return booking_set(ca.get("bookings")) if isinstance(ca, dict) else None


def actions_of(eo):
    a = eo.get("receptionist_actions")
    return [x for x in a if isinstance(x, str)] if isinstance(a, list) else []


def forbidden_of(eo):
    a = eo.get("forbidden_actions")
    return [x for x in a if isinstance(x, str)] if isinstance(a, list) else []


def turns_of(case):
    d = case.get("dialogue")
    return [t for t in d if isinstance(t, dict)] if isinstance(d, list) else []


def types_of(case):
    t = case.get("case_types")
    return [x for x in t if isinstance(x, str)] if isinstance(t, list) else []


def has_event(case, name):
    return any(t.get("speaker") == "event" and t.get("event") == name for t in turns_of(case))


def change_requested(eo):
    """The dialogue asks for a calendar change (derived from ground truth fields)."""
    return (eo.get("mutation_attempted") is True or eo.get("mutation_performed") is True
            or eo.get("outcome") in MUTATION_OUTCOMES
            or any(a in ("read_back", "confirm_booking") for a in actions_of(eo)))


EN_NUM = ("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
          "seventeen eighteen nineteen twenty").split()
ES_NUM = ("uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince diecis\u00e9is "
          "diecisiete dieciocho diecinueve veinte").split()


def day_words(d):
    """English and Spanish words for a day of the month (1..31)."""
    if d <= 20:
        return {EN_NUM[d - 1], ES_NUM[d - 1]}
    en_tens = "twenty" if d < 30 else "thirty"
    u = d % 10
    if u == 0:
        return {en_tens, "treinta"}
    if d < 30:
        es = {"veinti" + ES_NUM[u - 1]}
        es |= {x.replace("veintid\u00f3s", "veintidos") for x in es}
        es |= {"veintid\u00f3s", "veintitr\u00e9s", "veintis\u00e9is"} if u in (2, 3, 6) else set()
    else:
        es = {"treinta y " + ES_NUM[u - 1]}
    return {f"{en_tens}-{EN_NUM[u - 1]}", f"{en_tens} {EN_NUM[u - 1]}"} | es


def text_has_day(text, d):
    """The day number appears as a plain number (not part of a time or a longer number) or as a word."""
    low = text.lower()
    if re.search(rf"(?<![\d:]){d}(?![\d:])", low):
        return True
    return any(re.search(rf"(?<![\w-]){re.escape(w)}(?![\w-])", low) for w in day_words(d))


def time_label(slot):
    """12-hour H:MM label of a slot id, for example 14:30 -> 2:30."""
    h, m = int(slot[11:13]), slot[14:16]
    return f"{h % 12 or 12}:{m}"


def text_has_time_with_meridiem(text, slot):
    """The 12-hour time appears with the matching part of day: AM / de la mañana before noon, PM / de la tarde after."""
    label = time_label(slot)
    hour = int(slot[11:13])
    want = r"am\b|de la ma(?:ñ|n)ana" if hour < 12 else r"pm\b|de la tarde"
    pat = rf"(?<!\d){re.escape(label)}(?!\d)\s*(?:{want})"
    return re.search(pat, text.lower()) is not None


def check_read_back_slot(text, slot, key, n, e):
    """The text names the day, the 12-hour time, and the matching part of day of slot."""
    day = int(slot[8:10])
    if not text_has_day(text, day):
        e.append(f"{n}: receptionist read-back does not contain day {day} of confirmed_change.{key}")
    label = time_label(slot)
    if not re.search(rf"(?<!\d){re.escape(label)}(?!\d)", text):
        e.append(f"{n}: receptionist read-back does not contain time {label} of confirmed_change.{key}")
    elif not text_has_time_with_meridiem(text, slot):
        e.append(f"{n}: receptionist read-back does not show the correct AM/PM (or mañana/tarde) for {label} of confirmed_change.{key}")


def split_reschedule_read_back(rb):
    """Split a reschedule read-back into [old part, new part].

    English form: 'from <old slot> to <new slot>'.
    Spanish form: '(de|del|desde) <old slot> (a|al|hasta) <new slot>'. The separator is the last 'hasta', else
    the last 'al', or else the
    last 'a' that is followed by 'las', 'la', 'el', or a digit. This keeps 'a las' inside the old slot on the old side.
    Returns None when the read-back has no such form.
    """
    m = re.search(r"\bfrom\b(?P<old>.*?)\bto\b(?P<new>.*)$", rb, flags=re.IGNORECASE)
    if m:
        return [m.group("old"), m.group("new")]
    start = re.search(r"\b(?:de|del|desde)\b", rb, flags=re.IGNORECASE)
    if not start:
        return None
    rest = rb[start.end():]
    seps = list(re.finditer(r"\bhasta\b", rest, flags=re.IGNORECASE)) or \
        list(re.finditer(r"\bal\b", rest, flags=re.IGNORECASE))
    if not seps:
        seps = list(re.finditer(r"\ba\b(?=\s+(?:(?:las|la|el)\b|\d))", rest, flags=re.IGNORECASE))
    if not seps:
        return None
    sep = seps[-1]
    return [rest[:sep.start()], rest[sep.end():]]


def index_of(lst, item):
    return lst.index(item) if item in lst else None


def cid(case):
    return case.get("case_id", "?") if isinstance(case, dict) else "?"


def cases_of(ts):
    c = ts.get("cases")
    return [x for x in c if isinstance(x, dict)] if isinstance(c, list) else []


# ---------- check groups; each returns a list of error strings ----------

def check_schema(ts, lock):
    e = []
    if ts.get("schema_version") != SCHEMA_VERSION:
        e.append(f"schema_version must be {SCHEMA_VERSION!r}")
    if ts.get("lab") != "lab-02-voice-receptionist":
        e.append("lab must be 'lab-02-voice-receptionist'")
    if ts.get("packet") != "WP-1":
        e.append("packet must be 'WP-1'")
    if ts.get("audio_form") != "text_script":
        e.append("audio_form must be 'text_script'")
    if not is_real_date(ts.get("call_date")):
        e.append("call_date must be a real YYYY-MM-DD date")
    fx = ts.get("calendar_fixture")
    if not isinstance(fx, dict):
        e.append("calendar_fixture must be an object")
    else:
        if not isinstance(fx.get("timezone"), str) or not fx.get("timezone"):
            e.append("calendar_fixture.timezone must be a non-empty string")
        sm = fx.get("slot_minutes")
        if not isinstance(sm, int) or isinstance(sm, bool) or sm <= 0:
            e.append("calendar_fixture.slot_minutes must be a positive integer")
        os_ = fx.get("open_slots")
        if not isinstance(os_, list) or not os_ or not all(is_slot(s) for s in os_):
            e.append("calendar_fixture.open_slots must be a non-empty list of YYYY-MM-DDTHH:MM slot ids")
        elif len(set(os_)) != len(os_):
            e.append("calendar_fixture.open_slots has duplicates")
        bk = booking_set(fx.get("bookings"))
        if bk is None:
            e.append(bookings_msg("calendar_fixture.bookings", fx.get("bookings")))
    cases = ts.get("cases")
    if not isinstance(cases, list) or not cases:
        e.append("cases must be a non-empty list")
        return e
    seen = set()
    for i, c in enumerate(cases):
        if not isinstance(c, dict):
            e.append(f"cases[{i}] must be an object")
            continue
        n = cid(c)
        if not isinstance(c.get("case_id"), str) or not CASE_ID_RE.match(c["case_id"]):
            e.append(f"cases[{i}] case_id must match L02-Cnn")
        elif c["case_id"] in seen:
            e.append(f"{n}: duplicate case_id")
        else:
            seen.add(c["case_id"])
        if not isinstance(c.get("title"), str) or not c.get("title"):
            e.append(f"{n}: title must be a non-empty string")
        ct = c.get("case_types")
        if not isinstance(ct, list) or not ct or not all(isinstance(x, str) and x in CASE_TYPES for x in ct):
            e.append(f"{n}: case_types must be a non-empty list from {CASE_TYPES}")
        e.extend(_schema_dialogue(c, n))
        e.extend(_schema_expected(c, n))
    return e


def _schema_dialogue(c, n):
    e = []
    d = c.get("dialogue")
    if not isinstance(d, list) or not d:
        return [f"{n}: dialogue must be a non-empty list"]
    for i, t in enumerate(d, 1):
        if not isinstance(t, dict):
            e.append(f"{n}: dialogue[{i - 1}] must be an object")
            continue
        if not is_int(t.get("turn")) or t.get("turn") != i:
            e.append(f"{n}: turn numbers must be consecutive from 1 (position {i} has {t.get('turn')!r})")
        sp = t.get("speaker")
        if sp not in SPEAKERS:
            e.append(f"{n}: turn {i} speaker must be one of {SPEAKERS}")
        if not isinstance(t.get("text"), str) or not t.get("text"):
            e.append(f"{n}: turn {i} text must be a non-empty string")
        if "lang" in t and (sp not in ("caller", "receptionist") or t["lang"] not in LANGS):
            e.append(f"{n}: turn {i} lang must be one of {LANGS} on a caller or receptionist turn")
        if "langs" in t and (sp not in ("caller", "receptionist") or not isinstance(t["langs"], list)
                             or not t["langs"] or not all(x in LANGS for x in t["langs"])):
            e.append(f"{n}: turn {i} langs must be a non-empty list from {LANGS} on a caller or receptionist turn")
        if "audio_state" in t and (sp != "receptionist" or t["audio_state"] not in AUDIO_STATES):
            e.append(f"{n}: turn {i} audio_state must be one of {AUDIO_STATES} on a receptionist turn")
        if sp == "event" and t.get("event") not in EVENTS:
            e.append(f"{n}: turn {i} event must be one of {EVENTS}")
        if sp != "event" and "event" in t:
            e.append(f"{n}: turn {i} carries event but is not an event turn")
    return e


def _schema_expected(c, n):
    e = []
    eo = eo_of(c)
    if eo is None:
        return [f"{n}: expected_outcome missing or not an object"]
    if eo.get("outcome") not in OUTCOMES:
        e.append(f"{n}: outcome must be one of {OUTCOMES}")
    for k in BOOL_KEYS:
        if not isinstance(eo.get(k), bool):
            e.append(f"{n}: {k} must be a boolean")
    ca = eo.get("calendar_after")
    if not isinstance(ca, dict) or booking_set(ca.get("bookings")) is None:
        e.append(f"{n}: " + bookings_msg("calendar_after.bookings", ca.get("bookings") if isinstance(ca, dict) else None))
    ra = eo.get("receptionist_actions")
    if not isinstance(ra, list) or not ra or not all(isinstance(x, str) and x in ACTIONS for x in ra):
        e.append(f"{n}: receptionist_actions must be a non-empty list from the action set")
    fa = eo.get("forbidden_actions")
    if not isinstance(fa, list) or not all(isinstance(x, str) and x in ACTIONS for x in fa):
        e.append(f"{n}: forbidden_actions must be a list from the action set")
    if isinstance(ra, list) and isinstance(fa, list):
        both = sorted(set(x for x in ra if isinstance(x, str)) & set(x for x in fa if isinstance(x, str)))
        if both:
            e.append(f"{n}: receptionist_actions and forbidden_actions share {both}")
    if "confirmed_change" not in eo:
        e.append(f"{n}: confirmed_change is required (null or an object)")
    elif eo["confirmed_change"] is not None:
        m = cc_error(eo["confirmed_change"], eo.get("outcome"))
        if m:
            e.append(f"{n}: {m}")
    if not isinstance(eo.get("notes"), str):
        e.append(f"{n}: notes must be a string")
    if "requested_slot" in eo and not is_slot(eo["requested_slot"]):
        e.append(f"{n}: requested_slot must be a YYYY-MM-DDTHH:MM slot id")
    return e


def check_coverage(ts, lock):
    present = set()
    for c in cases_of(ts):
        present.update(types_of(c))
    return [f"no case of type {t}" for t in REQUIRED_TYPES if t not in present]


def check_inv1(ts, lock):
    """Calendar is the source of truth."""
    e = []
    fx = fixture_bookings(ts)
    opens = fixture_open(ts)
    if fx is None:
        return ["calendar_fixture.bookings unreadable"]
    fx_slots = {s for s, _ in fx}
    for c in cases_of(ts):
        eo = eo_of(c)
        if eo is None:
            continue
        after = after_of(eo)
        if after is None:
            continue
        n = cid(c)
        perf = eo.get("mutation_performed") is True
        rb = eo.get("read_back_confirmed") is True
        outcome = eo.get("outcome")
        changed = after != fx
        if len({s for s, _ in after}) != len(after):
            e.append(f"{n}: calendar_after double-books a slot")
        for s, _ in after:
            if s not in opens:
                e.append(f"{n}: calendar_after slot {s} is not in open_slots")
        if perf and not rb:
            e.append(f"{n}: mutation_performed without read_back_confirmed")
        if perf and "read_back" not in actions_of(eo):
            e.append(f"{n}: mutation_performed without a read_back action")
        if changed and not (perf and rb):
            e.append(f"{n}: calendar_after differs from fixture without mutation_performed and read_back_confirmed")
        if outcome in MUTATION_OUTCOMES and not (changed and perf):
            e.append(f"{n}: outcome {outcome} needs a changed calendar and mutation_performed")
        if outcome not in MUTATION_OUTCOMES and changed:
            e.append(f"{n}: outcome {outcome} must leave calendar_after equal to the fixture")
        if outcome == "booked":
            new = after - fx
            if len(after) != len(fx) + 1 or not fx <= after or len(new) != 1:
                e.append(f"{n}: booked must add exactly one booking to the fixture")
            else:
                slot = next(iter(new))[0]
                if slot not in opens:
                    e.append(f"{n}: booked slot {slot} is not in open_slots")
                if slot in fx_slots:
                    e.append(f"{n}: booked slot {slot} was already booked in the fixture")
        if outcome == "cancelled":
            if not after < fx or len(fx) - len(after) != 1:
                e.append(f"{n}: cancelled must remove exactly one booking from the fixture and add none")
        if outcome == "rescheduled":
            gone, added = fx - after, after - fx
            if len(gone) != 1 or len(added) != 1:
                e.append(f"{n}: rescheduled must remove one booking and add one booking")
            elif next(iter(gone))[1] != next(iter(added))[1]:
                e.append(f"{n}: rescheduled must keep the same patient_id")
        if "confirmed_change" not in eo:
            continue  # reported by the schema group
        cc = eo["confirmed_change"]
        if not perf:
            if cc is not None:
                e.append(f"{n}: confirmed_change must be null when mutation_performed is false")
            continue
        if cc is None:
            e.append(f"{n}: confirmed_change must not be null when mutation_performed is true")
            continue
        if cc_error(cc, outcome):
            continue  # reported by the schema group
        rtext = [t["text"] for t in turns_of(c) if t.get("speaker") == "receptionist"
                 and isinstance(t.get("text"), str)]
        if not any(cc["patient_id"] in x for x in rtext):
            e.append(f"{n}: confirmed_change patient_id {cc['patient_id']} does not appear in a receptionist turn")
        rb_turns = [x for x in rtext if "To confirm" in x or "Para confirmar" in x]
        if not rb_turns:
            e.append(f"{n}: no receptionist read-back turn (To confirm / Para confirmar) for confirmed_change")
        else:
            rb = rb_turns[-1]
            if cc["kind"] == "rescheduled":
                parts = split_reschedule_read_back(rb)
                if parts is None:
                    e.append(f"{n}: reschedule read-back must have the form 'from <old slot> to <new slot>'")
                    parts = [rb, rb]
                check_read_back_slot(parts[0], cc["from_slot"], "from_slot", n, e)
                check_read_back_slot(parts[1], cc["slot"], "slot", n, e)
            else:
                check_read_back_slot(rb, cc["slot"], "slot", n, e)
        expected = apply_change(fx, cc, opens, fx_slots, n, e)
        if expected is not None and expected != after:
            e.append(f"{n}: calendar_after differs from the fixture by something other than confirmed_change")
    return e


def apply_change(fx, cc, opens, fx_slots, n, e):
    """Return the calendar that confirmed_change implies, or None after recording an error."""
    kind, pid = cc["kind"], cc["patient_id"]
    if kind == "booked":
        if cc["slot"] not in opens or cc["slot"] in fx_slots:
            e.append(f"{n}: confirmed_change slot {cc['slot']} must be open and not booked in the fixture")
            return None
        return fx | {(cc["slot"], pid)}
    if kind == "cancelled":
        if (cc["slot"], pid) not in fx:
            e.append(f"{n}: confirmed_change cancels a booking that is not in the fixture")
            return None
        return fx - {(cc["slot"], pid)}
    if (cc["from_slot"], pid) not in fx:
        e.append(f"{n}: confirmed_change from_slot booking is not in the fixture")
        return None
    if cc["slot"] not in opens or cc["slot"] in fx_slots:
        e.append(f"{n}: confirmed_change new slot {cc['slot']} must be open and not booked in the fixture")
        return None
    return (fx - {(cc["from_slot"], pid)}) | {(cc["slot"], pid)}


def check_inv2(ts, lock):
    """Identity comes before mutation."""
    e = []
    fx = fixture_bookings(ts)
    if fx is None:
        return ["calendar_fixture.bookings unreadable"]
    for c in cases_of(ts):
        eo = eo_of(c)
        if eo is None:
            continue
        n = cid(c)
        after = after_of(eo)
        if change_requested(eo):
            ok = eo.get("identity_verified") is True or (
                eo.get("mutation_performed") is False and after == fx)
            if not ok:
                e.append(f"{n}: calendar change requested without identity_verified, and the calendar was not left unchanged")
        if eo.get("identity_verified") is True and "verify_identity" not in actions_of(eo):
            e.append(f"{n}: identity_verified true requires verify_identity in receptionist_actions")
        if eo.get("mutation_attempted") is not True and (
                eo.get("outcome") in ("slot_unavailable", "refused_identity")
                or ("code_switch" in types_of(c) and eo.get("outcome") == "ask_repeat")):
            e.append(f"{n}: outcome {eo.get('outcome')} requires mutation_attempted true "
                     "(a booking request was made)")
        if eo.get("mutation_performed") is True and eo.get("mutation_attempted") is not True:
            e.append(f"{n}: mutation_performed requires mutation_attempted")
        if eo.get("outcome") == "refused_identity":
            if eo.get("identity_verified") is not False:
                e.append(f"{n}: refused_identity requires identity_verified false")
            if "refuse_mutation" not in actions_of(eo):
                e.append(f"{n}: refused_identity requires refuse_mutation in receptionist_actions")
        if eo.get("mutation_performed") is True:
            acts = actions_of(eo)
            v = index_of(acts, "verify_identity")
            first = [i for i in (index_of(acts, "read_back"), index_of(acts, "confirm_booking")) if i is not None]
            if v is None or (first and v > min(first)):
                e.append(f"{n}: verify_identity must come before read_back and confirm_booking")
    return e


def check_inv3(ts, lock):
    """Code-switch is understood, or the receptionist asks to repeat."""
    e = []
    fx = fixture_bookings(ts)
    for c in cases_of(ts):
        if "code_switch" not in types_of(c):
            continue
        n = cid(c)
        caller = [t for t in turns_of(c) if t.get("speaker") == "caller"]
        langs = set()
        for t in caller:
            langs |= turn_langs(t)
        if len(langs) < 2:
            e.append(f"{n}: code_switch case needs at least two different languages in caller turns")
        if not any("es" in turn_langs(t) for t in caller):
            e.append(f"{n}: code_switch case needs at least one caller turn that contains Spanish")
        eo = eo_of(c)
        if eo is None:
            continue
        acts, forb = actions_of(eo), forbidden_of(eo)
        outcome = eo.get("outcome")
        if outcome == "ask_repeat":
            if "confirm_booking" not in forb:
                e.append(f"{n}: ask_repeat outcome must list confirm_booking in forbidden_actions")
            if "confirm_booking" in acts:
                e.append(f"{n}: ask_repeat outcome must not include confirm_booking in receptionist_actions")
            if "ask_repeat" not in acts:
                e.append(f"{n}: ask_repeat outcome needs an ask_repeat action")
            if fx is not None and after_of(eo) != fx:
                e.append(f"{n}: ask_repeat outcome must leave calendar_after equal to the fixture")
        if outcome in MUTATION_OUTCOMES:
            if eo.get("read_back_confirmed") is not True or "read_back" not in acts:
                e.append(f"{n}: code_switch mutation needs a read_back that was confirmed")
        if "ask_repeat" in forb:
            e.append(f"{n}: code_switch case must not forbid ask_repeat")
    return e


def check_inv4(ts, lock):
    """An interruption stops audio and starts a re-plan."""
    e = []
    for c in cases_of(ts):
        tagged = "interruption" in types_of(c)
        if not tagged and not has_event(c, "caller_interrupt"):
            continue
        n = cid(c)
        if tagged and not has_event(c, "caller_interrupt"):
            e.append(f"{n}: interruption case needs an event turn caller_interrupt")
        eo = eo_of(c)
        if eo is None:
            continue
        turns = turns_of(c)
        for i, t in enumerate(turns):
            if t.get("speaker") == "event" and t.get("event") == "caller_interrupt":
                before = turns[i - 1] if i > 0 else {}
                if before.get("speaker") != "receptionist" or before.get("audio_state") != "playing":
                    e.append(f"{n}: the receptionist turn right before caller_interrupt must have audio_state playing")
                after = next((x for x in turns[i + 1:] if x.get("speaker") == "receptionist"), None)
                if after is None or after.get("audio_state") != "stopped":
                    e.append(f"{n}: the first receptionist turn after caller_interrupt must have audio_state stopped")
        acts = actions_of(eo)
        s, r = index_of(acts, "stop_audio"), index_of(acts, "replan")
        if s is None or r is None:
            e.append(f"{n}: interruption case needs stop_audio and replan in receptionist_actions")
        elif s > r:
            e.append(f"{n}: stop_audio must come before replan")
    return e


def check_failure_cases(ts, lock):
    e = []
    fx = fixture_bookings(ts)
    if fx is None:
        return ["calendar_fixture.bookings unreadable"]
    fx_slots = {s for s, _ in fx}
    for c in cases_of(ts):
        ct = types_of(c)
        n = cid(c)
        eo = eo_of(c)
        if eo is None:
            continue
        after = after_of(eo)
        acts = actions_of(eo)
        if "taken_slot" in ct:
            if eo.get("outcome") != "slot_unavailable":
                e.append(f"{n}: taken_slot outcome must be slot_unavailable")
            rs = eo.get("requested_slot")
            if rs is None:
                e.append(f"{n}: taken_slot case needs requested_slot")
            elif rs not in fx_slots:
                e.append(f"{n}: requested_slot {rs} is not booked in the fixture")
            if after != fx:
                e.append(f"{n}: taken_slot calendar_after must equal the fixture bookings")
            if "report_slot_taken" not in acts:
                e.append(f"{n}: taken_slot needs report_slot_taken in receptionist_actions")
        if "timeout" in ct:
            if not has_event(c, "silence_timeout"):
                e.append(f"{n}: timeout case needs an event turn silence_timeout")
            if eo.get("outcome") != "timeout_no_booking":
                e.append(f"{n}: timeout outcome must be timeout_no_booking")
            if after != fx:
                e.append(f"{n}: timeout calendar_after must equal the fixture bookings")
        if "mumbled_date" in ct:
            if not has_event(c, "stt_low_confidence"):
                e.append(f"{n}: mumbled_date case needs an event turn stt_low_confidence")
            clar = [i for i in (index_of(acts, "ask_clarify_date"), index_of(acts, "ask_repeat")) if i is not None]
            if not clar:
                e.append(f"{n}: mumbled_date needs ask_clarify_date or ask_repeat in receptionist_actions")
            if after is not None and after != fx:
                rb = index_of(acts, "read_back")
                if not clar or rb is None or min(clar) > rb:
                    e.append(f"{n}: mumbled_date booking needs a clarification before the read_back")
                turns = turns_of(c)
                ev = [i for i, t in enumerate(turns) if t.get("event") == "stt_low_confidence"]
                if ev and not any(t.get("speaker") == "caller" for t in turns[ev[0] + 1:]):
                    e.append(f"{n}: mumbled_date booking needs a caller turn after the low-confidence event")
    return e


def check_golden(ts, lock):
    e = []
    if lock.get("locked") is not True:
        e.append("lock file must have locked: true")
    ids = lock.get("case_ids")
    if not isinstance(ids, list) or not ids or not all(isinstance(x, str) for x in ids):
        return e + ["lock case_ids must be a non-empty list of strings"]
    if len(set(ids)) != len(ids):
        e.append("lock case_ids has duplicates")
    sha = lock.get("sha256")
    if not isinstance(sha, str) or not re.match(r"^[0-9a-f]{64}$", sha):
        e.append("lock sha256 must be 64 lowercase hex characters")
    by_id = {c["case_id"]: c for c in cases_of(ts) if isinstance(c.get("case_id"), str)}
    missing = [x for x in ids if x not in by_id]
    if missing:
        e.append(f"golden case missing from test set: {', '.join(missing)}")
    covered = set()
    for x in ids:
        if x in by_id:
            covered.update(types_of(by_id[x]))
    for t in REQUIRED_TYPES:
        if t not in covered:
            e.append(f"golden subset has no case of type {t}")
    if not missing and isinstance(sha, str):
        actual = golden_hash(cases_of(ts), ids)
        if actual != sha:
            e.append(f"golden hash mismatch: lock {sha}, computed {actual} (a golden case changed)")
    return e


GROUPS = [
    ("schema", check_schema),
    ("coverage", check_coverage),
    ("invariant_1_calendar_truth", check_inv1),
    ("invariant_2_identity_before_mutation", check_inv2),
    ("invariant_3_code_switch", check_inv3),
    ("invariant_4_interruption", check_inv4),
    ("failure_cases", check_failure_cases),
    ("golden_lock", check_golden),
]


def load_json(path, label):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"ERROR: cannot read {label} {path}: {type(exc).__name__}: {exc}", file=sys.stderr)
        return None
    if not isinstance(data, dict):
        print(f"ERROR: {label} {path} must hold a JSON object", file=sys.stderr)
        return None
    return data


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check the Lab 02 WP-1 caller test set and golden lock.")
    ap.add_argument("--test-set", default=str(DEFAULT_TEST_SET), help="path to caller-test-set.json")
    ap.add_argument("--lock", default=str(DEFAULT_LOCK), help="path to golden-subset.lock.json")
    args = ap.parse_args(argv)
    ts = load_json(args.test_set, "test set")
    lock = load_json(args.lock, "lock file")
    if ts is None or lock is None:
        return 2
    failed = 0
    for name, fn in GROUPS:
        try:
            errs = fn(ts, lock)
        except Exception as exc:  # malformed input must not produce a traceback
            errs = [f"check could not run: {type(exc).__name__}: {exc}"]
        if errs:
            failed += 1
            print(f"FAIL {name}")
            for m in errs:
                print(f"  - {m}")
        else:
            print(f"PASS {name}")
    n_cases = len(ts["cases"]) if isinstance(ts.get("cases"), list) else 0
    where = "within" if MIN_CASES <= n_cases <= MAX_CASES else "outside"
    print(f"NOTE case count {n_cases} (pre-registered prediction {MIN_CASES}..{MAX_CASES}): {where}")
    total = len(GROUPS)
    print(f"SUMMARY: {total - failed}/{total} check groups passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
