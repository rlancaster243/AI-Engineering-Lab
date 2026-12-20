"""Deterministic English/Spanish text helpers for the rule-based receptionist.

Regex and word lists only. No model call. Text is lower-cased, accent-stripped,
and apostrophes are removed before matching.
"""
import datetime
import re
import unicodedata

ES_NUM = {
    "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6,
    "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12,
    "trece": 13, "catorce": 14, "quince": 15, "dieciseis": 16, "diecisiete": 17,
    "dieciocho": 18, "diecinueve": 19, "veinte": 20, "veintiuno": 21,
    "veintidos": 22, "veintitres": 23, "veinticuatro": 24, "veinticinco": 25,
    "veintiseis": 26, "veintisiete": 27, "veintiocho": 28, "veintinueve": 29,
    "treinta": 30, "treinta y uno": 31,
}
_NUM_ALT = "|".join(sorted(ES_NUM, key=len, reverse=True))
_HOUR_ALT = "|".join(sorted([w for w, v in ES_NUM.items() if v <= 12], key=len, reverse=True))

WEEKDAYS = {
    "monday": 0, "lunes": 0, "tuesday": 1, "martes": 1, "wednesday": 2, "miercoles": 2,
    "thursday": 3, "jueves": 3, "friday": 4, "viernes": 4, "saturday": 5, "sabado": 5,
    "sunday": 6, "domingo": 6,
}

ES_WORDS = set("""el la los las de por favor quiero cita mi es si gracias apellido para que una un
hola martes jueves enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre y media correcto esta bien con puede necesito otro dia hora siempre como
vez pasada nueve dos tarde manana murmullo eso cambiar cancelar cancele reservar buenas""".split())
EN_WORDS = set("""i id the to my is am and for want need would like book appointment hi yes please can
you it that your last name at on next morning afternoon thank thanks wait not only make instead
correct right works fine move cancel never mind""".split())

MUTATION_INTENTS = ("book", "reschedule", "cancel")


def norm(text):
    t = unicodedata.normalize("NFKD", text)
    t = "".join(c for c in t if not unicodedata.combining(c))
    return t.lower().replace("'", "").replace("’", "")


def detect_lang(text, previous="en"):
    toks = re.findall(r"[a-z]+", norm(text))
    es = sum(1 for w in toks if w in ES_WORDS)
    en = sum(1 for w in toks if w in EN_WORDS)
    if es > en:
        return "es"
    if en > es:
        return "en"
    return previous


# ---- intent
def parse_intent(t):
    if re.search(r"\b(cancel|cancelar|cancele|anular)\b", t):
        return "cancel"
    if re.search(r"\b(move|reschedule|change|cambiar|mover|reprogramar)\b", t):
        return "reschedule"
    if re.search(r"what times?|do you have|availability|available|que horarios?|que horas", t):
        return "inquiry"
    if re.search(r"\b(book|appointment|schedule|cita|reservar|doctor|visit|consulta|"
                 r"i would like|id like|quiero|i need|necesito)\b", t):
        return "book"
    return None


# ---- date
MONTHS = {
    "january": 1, "jan": 1, "enero": 1, "february": 2, "feb": 2, "febrero": 2,
    "march": 3, "mar": 3, "marzo": 3, "april": 4, "apr": 4, "abril": 4,
    "may": 5, "mayo": 5, "june": 6, "jun": 6, "junio": 6, "july": 7, "jul": 7, "julio": 7,
    "august": 8, "aug": 8, "agosto": 8, "september": 9, "sept": 9, "sep": 9,
    "septiembre": 9, "setiembre": 9, "october": 10, "oct": 10, "octubre": 10,
    "november": 11, "nov": 11, "noviembre": 11, "december": 12, "dec": 12, "diciembre": 12,
}
_MON_ALT = "|".join(sorted(MONTHS, key=len, reverse=True))
_ORD = r"(?:st|nd|rd|th)"
# Each pattern: (regex, group of the day token, group of the month name).
_DATE_PATTERNS = (
    (re.compile(r"\b(%s)\.?\s+(\d{1,2})%s?\b" % (_MON_ALT, _ORD)), 2, 1),            # march 9, march 9th
    (re.compile(r"\b(\d{1,2})%s?\s+of\s+(%s)\b" % (_ORD, _MON_ALT)), 1, 2),          # 9th of march
    (re.compile(r"\b(\d{1,2})%s\s+(%s)\b" % (_ORD, _MON_ALT)), 1, 2),                 # 9th march
    (re.compile(r"\b(\d{1,2}|%s)\s+de\s+(%s)\b" % (_NUM_ALT, _MON_ALT)), 1, 2),       # 9 de marzo
)


def _day_value(tok):
    return int(tok) if tok.isdigit() else ES_NUM.get(tok)


def _may_is_month(t, m):
    """Bare English 'may' is a month only when the number has an ordinal suffix, or a time follows the
    phrase, or the phrase ends the reply, optionally with a courtesy word ("may 20", "may 2 at 9", "may 9 please"). "i may 2 come" is not a date."""
    if not m.group(0).startswith("may"):  # "9 of may" / "9th may" read the other way round
        return True
    if re.search(r"\d" + _ORD + r"\b", m.group(0)):
        return True
    rest = t[m.end():]
    if re.fullmatch(r"[\s.,!?]*(?:(?:please|thanks|thank you|por favor|gracias)[\s.,!?]*)?", rest):
        return True  # the phrase ends the reply, perhaps with a courtesy word
    return bool(re.match(r"[\s,]*(?:at\b|a las?\b|\d{1,2}\s*(?:am|pm)\b|\d{1,2}:\d{2})", rest))


def find_date_text(t):
    """The first month-and-day phrase in t, as (match, month number, day number), or None.
    The day may be impossible (32). parse_date and strip_slot_text both use this, so what is
    parsed is what is stripped."""
    best = None
    for rx, day_g, mon_g in _DATE_PATTERNS:
        for m in rx.finditer(t):
            if m.group(mon_g) == "may" and not _may_is_month(t, m):
                continue
            if best is None or m.start() < best[0].start():
                best = (m, MONTHS[m.group(mon_g)], _day_value(m.group(day_g)))
            break
    return best


def parse_date(t, call_date):
    """Return (iso_date or None, state). state: ok, missing, ambiguous, vague."""
    found = find_date_text(t)
    if found:
        _, month, day = found
        d = None
        for year in (call_date.year, call_date.year + 1):
            try:
                cand = datetime.date(year, month, day)
            except ValueError:  # impossible day, or Feb 29 in a non-leap year: try next year
                continue
            if cand >= call_date:
                d = cand
                break
        if d is None:
            return None, "missing"
        return d.isoformat(), "ok"
    days = {WEEKDAYS[w] for w in re.findall(r"\b(%s)\b" % "|".join(WEEKDAYS), t)}
    if len(days) > 1:
        return None, "ambiguous"
    if len(days) == 1:
        wd = days.pop()
        delta = (wd - call_date.weekday()) % 7 or 7
        return (call_date + datetime.timedelta(days=delta)).isoformat(), "ok"
    if re.search(r"next week|proxima semana|otro dia|de siempre|vez pasada|the usual|"
                 r"same as (last|before)|any ?day|whenever|cuando sea|"
                 r"sometime|\bsoon\b|in a bit|middle of the (month|week)|mid ?(month|week)|"
                 r"\bpronto\b|mitad de(l)? mes", t):
        return None, "vague"
    return None, "missing"


# ---- time
def _apply_part(hour, part, explicit_24=False):
    if explicit_24 or hour >= 13:
        return hour
    if part in ("pm", "tarde", "noche"):
        return hour if hour == 12 else hour + 12
    if part in ("am", "manana"):
        return 0 if hour == 12 else hour
    if hour == 12:
        return 12
    if 1 <= hour <= 6:
        return hour + 12
    return hour


def _hm(hour, minute, part=None):
    """Return 'HH:MM', or None when the hour or minute is out of range."""
    if hour is None or not 0 <= minute <= 59:
        return None
    if part and not 1 <= hour <= 12:
        return None
    h = _apply_part(hour, part)
    if not 0 <= h <= 23:
        return None
    return "%02d:%02d" % (h, minute)


def _parse_time(t):
    """Return (time or None, bad). bad is True when a time was said but is impossible."""
    m = re.search(r"\b(\d{1,2}):(\d{2})\s*(am|pm)?", t)
    if m:
        v = _hm(int(m.group(1)), int(m.group(2)), m.group(3))
        return v, v is None
    m = re.search(r"\b(\d{1,2})\s*(am|pm)\b", t)
    if m:
        v = _hm(int(m.group(1)), 0, m.group(2))
        return v, v is None
    m = re.search(r"\b(?:a\s+)?las?\s+(%s|\d{1,2})\b(?:\s+(y media|y cuarto|en punto))?"
                  r"(?:\s+de\s+la\s+(manana|tarde|noche))?" % _HOUR_ALT, t)
    if m:
        minute = {"y media": 30, "y cuarto": 15}.get(m.group(2) or "", 0)
        v = _hm(_day_value(m.group(1)), minute, m.group(3))
        return v, v is None
    m = re.search(r"\bat\s+(\d{1,2})\b(?!:)", t)
    if m:
        v = _hm(int(m.group(1)), 0)
        return v, v is None
    return None, False


def parse_time(t):
    """Return 'HH:MM' (24h) or None. An impossible time (25:00, 9:75) is None."""
    return _parse_time(t)[0]


def parse_daypart(t):
    if re.search(r"afternoon|por la tarde|en la tarde|de la tarde", t):
        return "afternoon"
    if re.search(r"not (the )?morning|no (en )?la manana", t):
        return "afternoon" if "afternoon" in t else None
    if re.search(r"morning|por la manana|de la manana|en la manana", t):
        return "morning"
    return None


# ---- request
GARBLED = re.compile(r"\[[^\]]*\]")


def parse_request(text, call_date):
    t = norm(text)
    intent = parse_intent(t)
    if GARBLED.search(t):
        return {"intent": intent, "date": None, "date_state": "garbled", "time": None, "daypart": None}
    date, state = parse_date(t, call_date)
    time, bad_time = _parse_time(t)
    if bad_time:  # an impossible time such as 25:00 or 9:75 is treated as a garbled transcript
        return {"intent": intent, "date": None, "date_state": "garbled", "time": None, "daypart": None}
    daypart = parse_daypart(t) if time is None else None
    if intent is None and (date or time or daypart):
        intent = "book"
    return {"intent": intent, "date": date, "date_state": state, "time": time, "daypart": daypart}


# ---- identity
_ID_FILLER = {"and", "y", "my", "mi", "is", "es", "name", "last", "its", "it", "im", "i", "am", "the",
              "apellido", "nombre", "me", "llamo", "soy", "e", "also", "then", "uh", "um", "eh"}


def parse_identity(text):
    """Return (patient_id or None, last name or None)."""
    m = re.search(r"\bP-?\s?(\d{4})\b", text, re.I)
    if not m:
        return None, None
    pid = "P-" + m.group(1)
    name = None
    sep = r"[\s,:;.\-]*"
    m2 = re.search(r"(?:last\s+name|apellido)" + sep + r"(?:(?:is|es|it['’]?s)\b" + sep + r")?"
                   r"([^\W\d_][\w'\-]*)", text, re.I)
    if not m2:
        m2 = re.search(r"(?:my\s+name\s+is|me\s+llamo)\s*:?\s*([^\W\d_][\w'\-]*)", text, re.I)
    if m2 and m2.group(1).lower().replace("'", "").replace("’", "") in _ID_FILLER:
        m2 = None
    if m2:
        name = m2.group(1)
    else:  # first word after the ID that is not filler
        for w in re.findall(r"[^\W\d_][\w'\-]*", text[m.end():]):
            if w.lower().replace("'", "").replace("’", "") not in _ID_FILLER:
                name = w
                break
    return pid, name


# ---- answers
_YES = re.compile(r"\b(yes|yeah|yep|sure|ok|okay|correct|right|si|claro|correcto|exacto|perfecto|"
                  r"eso es|thats it|works|fine|please do|go ahead)\b")
_NEG = re.compile(r"^\W*(no|nope|nah|negativo)\b|not correct|incorrect|wrong|thats not")
_DECLINE = re.compile(r"never ?mind|forget it|another day|(i will|ill) (call|try)|call (back|again) later|"
                      r"\bcant do\b|olvid(e|elo)|no importa|dejalo|llamare (despues|luego|mas tarde)|"
                      r"no thanks?\b|no thank you")


_HEDGE = re.compile(r"\?|\bno\b|\bnot\b|\bnunca\b|\btampoco\b|\bpero\b|\bbut\b|\bwait\b|\bespera|"
                    r"\b(dont|doesnt|isnt|wasnt|cant|wont|couldnt|wouldnt|shouldnt|arent|didnt|havent|hasnt)\b|"
                    r"\bunsure\b|\bmaybe\b|\bi think\b|\bquizas?\b")
_PLAIN_OK = set("""yes yeah yep sure ok okay correct right si claro correcto exacto perfecto eso es thats that
it its works fine please do go ahead gracias thanks thank you por favor very much muy a the""".split())


def has_negation(t):
    """A negation, hedge, or question anywhere in the reply."""
    return bool(_HEDGE.search(t))


def is_yes(t):
    """A yes-word, with no negation, hedge, or question anywhere in the reply."""
    return bool(_YES.search(t)) and not _NEG.search(t) and not has_negation(t)


_VERBS = {"booked": ("book",), "cancelled": ("cancel",), "rescheduled": ("move", "reschedule")}
_ALL_VERBS = ("book", "cancel", "move", "reschedule")
_GLUE = {"at", "on", "el", "las", "la", "en", "de", "of"}  # joins left over after the slot text is removed


def _strip_verb(t, kind):
    """Remove 'do it' and the verb that matches the pending change. A conflicting verb stays."""
    verbs = _VERBS.get(kind) if kind else ("book", "cancel")
    t = re.sub(r"\bdo it\b", " ", t)
    for v in verbs or ():
        t = re.sub(r"\b%s it\b" % v, " ", t)
    return t


def is_plain_yes(t, kind=None):
    """A short yes and nothing else. kind is the pending change kind (booked, cancelled, rescheduled)."""
    t = _strip_verb(t, kind)
    toks = re.findall(r"[a-z0-9]+", t)  # digits are tokens: "yes, the 14" or "yes 2" is not a plain yes
    return is_yes(t) and 0 < len(toks) <= 6 and all(w in _PLAIN_OK for w in toks)


_TIME_STRIP = (
    r"\b\d{1,2}:\d{2}\s*(?:am|pm)?",
    r"\b\d{1,2}\s*(?:am|pm)\b",
    r"\b(?:a\s+)?las?\s+(?:%s|\d{1,2})\b(?:\s+(?:y media|y cuarto|en punto))?"
    r"(?:\s+de\s+la\s+(?:manana|tarde|noche))?" % _HOUR_ALT,
    r"\bat\s+\d{1,2}\b(?!:)",
)


def strip_slot_text(t, slot):
    """Remove the pending slot's own date (only when the phrase names exactly that date), the one time that
    parse_request would read, and the slot's own weekday.
    Only the first match of each is removed, so a second, different date or time stays as leftover."""
    found = find_date_text(t)
    slot_date = datetime.datetime.strptime(slot[:10], "%Y-%m-%d")
    if found and (found[1], found[2]) == (slot_date.month, slot_date.day):
        # Only the pending slot's own date is removed. An impossible day (march 32) or any other date stays
        # in the reply, so the read-back yes fails and the caller is asked again.
        m = found[0]
        t = t[:m.start()] + " " + t[m.end():]
    for pat in _TIME_STRIP:
        m = re.search(pat, t)
        if m:
            t = t[:m.start()] + " " + t[m.end():]
            break
    wd = datetime.datetime.strptime(slot[:10], "%Y-%m-%d").weekday()
    names = [w for w, v in WEEKDAYS.items() if v == wd]
    return re.sub(r"\b(%s)\b" % "|".join(names), " ", t, count=1)


def is_readback_yes(t, change):
    """A yes to a read-back: a plain yes once the pending slot's date/time text is removed. Any leftover
    digit, ordinal, number word, other word or conflicting verb makes it not a yes (the caller re-asks)."""
    rest = strip_slot_text(t, change["slot"])
    toks = re.findall(r"[a-z0-9]+", _strip_verb(rest, change["kind"]))
    if not toks or len(toks) > 8:
        return False
    if not is_yes(rest) or not all(w in _PLAIN_OK or w in _GLUE for w in toks):
        return False
    return True


def is_negative(t):
    return bool(_NEG.search(t))


def is_strong_decline(t):
    return bool(_DECLINE.search(t))


# ---- formatting
EN_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
ES_DAYS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
EN_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
             "September", "October", "November", "December"]
ES_MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
             "septiembre", "octubre", "noviembre", "diciembre"]


def fmt_slot(slot, lang, year=False):
    d = datetime.datetime.strptime(slot, "%Y-%m-%dT%H:%M")
    h12 = d.hour % 12 or 12
    clock = "%d:%02d" % (h12, d.minute)
    if lang == "es":
        part = "de la mañana" if d.hour < 12 else "de la tarde"
        yr = " de %d" % d.year if year else ""
        return "%s %d de %s%s a las %s %s" % (ES_DAYS[d.weekday()], d.day, ES_MONTHS[d.month - 1], yr, clock, part)
    part = "AM" if d.hour < 12 else "PM"
    yr = ", %d" % d.year if year else ""
    return "%s %s %d%s at %s %s" % (EN_DAYS[d.weekday()], EN_MONTHS[d.month - 1], d.day, yr, clock, part)


def fmt_clock(slot, lang):
    d = datetime.datetime.strptime(slot, "%Y-%m-%dT%H:%M")
    h12 = d.hour % 12 or 12
    if lang == "es":
        return "%d:%02d %s" % (h12, d.minute, "de la mañana" if d.hour < 12 else "de la tarde")
    return "%d:%02d %s" % (h12, d.minute, "AM" if d.hour < 12 else "PM")


def fmt_date(slot, lang):
    d = datetime.datetime.strptime(slot[:10], "%Y-%m-%d")
    if lang == "es":
        return "%s %d de %s" % (ES_DAYS[d.weekday()], d.day, ES_MONTHS[d.month - 1])
    return "%s %s %d" % (EN_DAYS[d.weekday()], EN_MONTHS[d.month - 1], d.day)
