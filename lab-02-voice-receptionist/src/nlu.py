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
hola martes jueves enero y media correcto esta bien con puede necesito otro dia hora siempre como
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
def _day_value(tok):
    return int(tok) if tok.isdigit() else ES_NUM.get(tok)


def parse_date(t, call_date):
    """Return (iso_date or None, state). state: ok, missing, ambiguous, vague."""
    day = None
    m = re.search(r"\bjan(?:uary)?\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b", t)
    if m:
        day = int(m.group(1))
    else:
        m = re.search(r"\b(\d{1,2}|%s)\s+de\s+enero\b" % _NUM_ALT, t)
        if m:
            day = _day_value(m.group(1))
    if day is not None:
        try:
            d = datetime.date(call_date.year, 1, day)
        except ValueError:
            return None, "missing"
        if d < call_date:
            d = datetime.date(call_date.year + 1, 1, day)
        return d.isoformat(), "ok"
    days = {WEEKDAYS[w] for w in re.findall(r"\b(%s)\b" % "|".join(WEEKDAYS), t)}
    if len(days) > 1:
        return None, "ambiguous"
    if len(days) == 1:
        wd = days.pop()
        delta = (wd - call_date.weekday()) % 7 or 7
        return (call_date + datetime.timedelta(days=delta)).isoformat(), "ok"
    if re.search(r"next week|proxima semana|otro dia|de siempre|vez pasada|the usual|"
                 r"same as (last|before)|any ?day|whenever|cuando sea", t):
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


def parse_time(t):
    """Return 'HH:MM' (24h) or None."""
    m = re.search(r"\b(\d{1,2}):(\d{2})\s*(am|pm)?", t)
    if m:
        h = _apply_part(int(m.group(1)), m.group(3))
        return "%02d:%s" % (h, m.group(2))
    m = re.search(r"\b(\d{1,2})\s*(am|pm)\b", t)
    if m:
        return "%02d:00" % _apply_part(int(m.group(1)), m.group(2))
    m = re.search(r"\b(?:a\s+)?las?\s+(%s|\d{1,2})\b(?:\s+(y media|y cuarto|en punto))?"
                  r"(?:\s+de\s+la\s+(manana|tarde|noche))?" % _HOUR_ALT, t)
    if m:
        hour = _day_value(m.group(1))
        minute = {"y media": 30, "y cuarto": 15}.get(m.group(2) or "", 0)
        return "%02d:%02d" % (_apply_part(hour, m.group(3)), minute)
    m = re.search(r"\bat\s+(\d{1,2})\b(?!:)", t)
    if m:
        return "%02d:00" % _apply_part(int(m.group(1)), None)
    return None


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
    time = parse_time(t)
    daypart = parse_daypart(t) if time is None else None
    if intent is None and (date or time or daypart):
        intent = "book"
    return {"intent": intent, "date": date, "date_state": state, "time": time, "daypart": daypart}


# ---- identity
def parse_identity(text):
    """Return (patient_id or None, last name or None)."""
    m = re.search(r"\bP-?\s?(\d{4})\b", text, re.I)
    if not m:
        return None, None
    pid = "P-" + m.group(1)
    name = None
    m2 = re.search(r"(?:last\s+name|apellido)\s*(?:is|es)?\s*:?\s*([^\W\d_][\w'\-]*)", text, re.I)
    if m2:
        name = m2.group(1)
    else:
        m3 = re.match(r"[\s,.:\-]*([^\W\d_][\w'\-]*)", text[m.end():])
        if m3:
            name = m3.group(1)
    return pid, name


# ---- answers
_YES = re.compile(r"\b(yes|yeah|yep|sure|ok|okay|correct|right|si|claro|correcto|exacto|perfecto|"
                  r"eso es|thats it|works|fine|please do|go ahead)\b")
_NEG = re.compile(r"^\W*(no|nope|nah|negativo)\b|not correct|incorrect|wrong|thats not")
_DECLINE = re.compile(r"never ?mind|forget it|another day|(i will|ill) (call|try)|call (back|again) later|"
                      r"\bcant do\b|olvid(e|elo)|no importa|dejalo|llamare (despues|luego|mas tarde)|"
                      r"no thanks?\b|no thank you")


def is_yes(t):
    return bool(_YES.search(t)) and not _NEG.search(t)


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
