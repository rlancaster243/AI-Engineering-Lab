"""Lab 05 WP-4: judge calibration harness (library). Stdlib only.

Joins, per Layer B item, the judge label, the agent reference label, and the human
label if one exists. Computes agreement per item and per label source (agree/n).
Reads frozen files only through evidence.Evidence (manifest-checked). A human label
file is not frozen evidence: it is read from docs/engineering/human-labels/ under the lab
folder and checked against its register sha256 (format: docs/engineering/wp4-human-label-format.md).
No model call, no network. The judge is a recorded label file (see docs/engineering/wp4-preregistration.md).
Human agreement is OPEN while no human label file exists. No agent label counts as a
human label. No blended score, no bar.
"""
import json
import os
import re
import unicodedata

import dimensions
import evidence as ev
import records

SCHEMA_RECORD = "l05-calibration/1"
SCHEMA_REGISTER = "l05-label-register/1"
DIMENSION = "semantic_grounding"
JUDGE_ID = "recorded-agent-claudebot-reviewer-wp6"
WP6 = "checker/output/wp6/"
PACKET = WP6 + "layer-b-packet.md"
KEY = WP6 + "layer-b-packet-key.json"
EXAMINER = WP6 + "examiner-labels.txt"
CLAUDEBOT = WP6 + "claudebot-reviewer-labels.txt"
LAYER_B_AGENT_FILES = (EXAMINER, CLAUDEBOT)  # agent reader files, pinned in code
LABEL_WORDS = ("SUPPORTED", "UNSUPPORTED")
KNOWN_AGENT_SEATS = ("debug examiner", "claudebot reviewer seat", "claudebot", "codexbot", "dsh-judge",
                     "mesh orchestrator", "mesh system", "principal architect", "solutions architecture",
                     "delivery engineer")
# The gate is the human_reviewers allowlist in the register. This filter is a backstop: it rejects a known
# agent seat, a model-family word, a model-family word followed by digits (gpt6), or a placeholder. It is
# blunt, not a judge of names: a human whose name contains such a word (for example "Claude Monet") is
# rejected too and cannot be a human writer under this register.
MODEL_FAMILY_TOKENS = {"claude", "gpt", "chatgpt", "gemini", "codex", "deepseek", "grok", "sonnet", "opus", "fable",
                       "llama", "haiku", "hermes", "claudebot", "codexbot"}
FAMILY_DIGITS = re.compile(r"^(?:%s)\d" % "|".join(sorted(MODEL_FAMILY_TOKENS)))
# Known agent label files and the writer the register must name for each.
# Pre-registered role to path: the judge is the ClaudeBot file, the agent reference is the Examiner file.
ROLE_PATHS = {"judge": CLAUDEBOT, "agent_reference": EXAMINER}
AGENT_FILE_WRITERS = {CLAUDEBOT: "claudebot reviewer seat", EXAMINER: "debug examiner"}
PLACEHOLDERS = {"tbd", "unknown", "n/a", "none", "x"}
HUMAN_DIR = "docs/engineering/human-labels/"
REGISTER_REL = os.path.join("docs", "engineering", "wp4-label-register.json")
DEFAULT_REGISTER = os.path.join(ev.LAB_DIR, REGISTER_REL)
HEX64 = re.compile(r"^[0-9a-f]{64}$")
ROLES = ("judge", "agent_reference", "human")
LABEL_LINE = re.compile(r"^(I\d{3}) (SUPPORTED|UNSUPPORTED)(?: (.*))?$")
HUMAN_LINE = re.compile(r"^(I\d{3}) (SUPPORTED|UNSUPPORTED) (\S.*)$")
REVIEWER_LINE = re.compile(r"^Reviewer: (\S.*)$")
RULE_JUDGE_KEYS = ("kind", "judge_id", "agreement_rate", "agreement_n")
DETAIL_SOURCE_KEYS = ("label_source", "human_agreement", "human_n")


class CalibrationError(Exception):
    pass


# L05-3 (FU packet): the backstop is a deny filter by the form of the name. It reads no list of human
# writers. Every rule below rejects; none accepts. See is_agent_seat.
# Family words that are also ordinary human names or words: rejected as a whole name, or beside a separate
# suffix token (Manus AI, Bard Bot, Mistral 2), or glued to a suffix (manusbot); not as one word among
# other personal-name words ("Manus O'Riordan", "Alexander Bard" pass).
FAMILY_AMBIGUOUS = {"manus", "mistral", "perplexity", "bard"}
FAMILY_EXTRA = {"qwen", "copilot"} | FAMILY_AMBIGUOUS
FAMILIES = MODEL_FAMILY_TOKENS | FAMILY_EXTRA
ROLE_WORDS = {"agent", "assistant", "examiner", "orchestrator", "copilot", "llm"}
# A role word alone, with a plural s, with digits, with x, with v and digits, or with a bot, agent, ai, or
# assistant suffix (examiner, examiners, examiner2, examinerx, examinerv2, examinerbot, agentai). "Agentsmith" is not matched.
ROLE_RE = re.compile(r"^(?:%s)(?:s\d*|x|v?\d+|(?:bots?|agents?|ai|assistant)\d*)?$" % "|".join(sorted(ROLE_WORDS)))
CHATBOT_RE = re.compile(r"^chatbots?\d*$")
BOT_RE = re.compile(r"^bots?(\d*)$")
# "Bot" apart from other words is the Dutch surname, so "Ben Bot" and "Gerrit Bot" pass. A spaced Bot is rejected when
# it stands alone, has digits, is glued to another word, or when another token is a family or role word, a number
# word, a digit, holds "bot", or is one of these generic words. "<unlisted word> Bot" (for example "Zed Bot") passes.
BOT_SIGNALS = {"reviewer", "judge", "seat", "system", "debug", "mesh", "helper", "worker", "grader", "review",
               "ai", "auto", "chat", "claudebot", "support", "help", "test", "robo", "robot", "kai", "demo", "dev",
               "qa", "sales", "task", "mod", "ops", "mail", "web", "news", "code", "data", "service", "reply",
               "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "zero"}
FAMILY_SUFFIXES = {"bot", "bots", "agent", "ai", "assistant"}
SUFFIX_RE = re.compile(r"^(?:%s)\d*$" % "|".join(sorted(FAMILY_SUFFIXES)))
# A family word plus s or x (GPTs, Claudes, Groks, Grokx), digits allowed. Not for the ambiguous family words (Bards
# is a surname). "Llamas" is a surname too, so llama takes x but not s (a recorded limit: "Llamax" is rejected).
PLURAL_X_RE = re.compile(r"^(?:s|x)\d*$")
PLURAL_FAMILIES = FAMILIES - FAMILY_AMBIGUOUS
# Wildcard step (R7): in a word that mixes ASCII letters with other letters, each non-ASCII letter stands for any one
# letter. The word is matched against role words, family words, and chatbot, each alone or with a suffix (s, x,
# bot, bots, agent, ai, assistant), and against compact seat forms. Wholly non-Latin words are not touched.
WILD_SUFFIXES = ("", "s", "x", "bot", "bots", "agent", "agents", "ai", "assistant")
WILD_CANDIDATES = sorted({w + x for w in (ROLE_WORDS | FAMILIES | {"chatbot"}) for x in WILD_SUFFIXES} | {"bot", "bots"})
# Cyrillic, Greek, Armenian, and Latin small-capital or dotless letters that look like a Latin letter. Folded only
# inside a token that also holds a Latin letter, so a wholly non-Latin name is not folded.
LOOKALIKES = {
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p", "\u0441": "c", "\u0445": "x", "\u0443": "y",
    "\u0456": "i", "\u0458": "j", "\u0455": "s", "\u04bb": "h", "\u0501": "d", "\u043a": "k", "\u04cf": "l",
    "\u051b": "q", "\u051d": "w",
    "\u0410": "A", "\u0412": "B", "\u0415": "E", "\u041a": "K", "\u041c": "M", "\u041d": "H", "\u041e": "O",
    "\u0420": "P", "\u0421": "C", "\u0422": "T", "\u0425": "X", "\u0423": "Y", "\u0406": "I", "\u0408": "J",
    "\u0405": "S",
    "\u0391": "A", "\u0392": "B", "\u0395": "E", "\u0396": "Z", "\u0397": "H", "\u0399": "I", "\u039a": "K",
    "\u039c": "M", "\u039d": "N", "\u039f": "O", "\u03a1": "P", "\u03a4": "T", "\u03a5": "Y", "\u03a7": "X",
    "\u03bf": "o", "\u03bd": "v", "\u03c1": "p", "\u03c5": "u", "\u03c7": "x", "\u03b9": "i", "\u03ba": "k",
    "\u0585": "o", "\u057d": "u", "\u0578": "n", "\u0581": "g", "\u0570": "h", "\u0584": "p",
    "\u0131": "i", "\u0269": "i", "\u026a": "i", "\u0261": "g", "\u0274": "n", "\u0280": "r", "\u1d05": "d",
    "\u1d07": "e", "\u029f": "l", "\u029c": "h", "\u1d0f": "o", "\u1d00": "a", "\u0299": "b", "\u1d04": "c",
    "\u0262": "g", "\u1d0a": "j", "\u1d0b": "k", "\u1d0d": "m", "\u1d18": "p", "\ua731": "s", "\u1d1b": "t",
    "\u1d1c": "u", "\u1d20": "v", "\u1d21": "w", "\u028f": "y", "\u1d22": "z", "\u0138": "k",
}
LEET_COMMON = {"0": "o", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"}
LEETS = (None, str.maketrans(dict(LEET_COMMON, **{"1": "i"})), str.maketrans(dict(LEET_COMMON, **{"1": "l"})))
IGNORABLE_RANGES = ((0x34F, 0x34F), (0x115F, 0x1160), (0x17B4, 0x17B5), (0x180B, 0x180F), (0x200B, 0x200F),
                    (0x202A, 0x202E), (0x2060, 0x206F), (0x3164, 0x3164), (0xFE00, 0xFE0F), (0xFEFF, 0xFEFF),
                    (0xFFA0, 0xFFA0), (0x1BCA0, 0x1BCA3), (0x1D173, 0x1D17A), (0xE0000, 0xE0FFF))


def _compact(s):
    return "".join(ch for ch in s.casefold() if ch.isalnum())


def _ignorable(ch):
    o = ord(ch)
    return unicodedata.category(ch) in ("Cf", "Cc", "Mn", "Me") or any(lo <= o <= hi for lo, hi in IGNORABLE_RANGES)


def _clean(name, leet=None):
    """NFKC, whitespace to one space, drop default-ignorable, format, control, and combining characters (this
    removes the Hangul fillers too). Original is untouched. leet is None or a digit-to-letter table."""
    t = unicodedata.normalize("NFKC", name)
    t = "".join(" " if ch.isspace() else ch for ch in t)
    t = unicodedata.normalize("NFKD", t)
    t = "".join(ch for ch in t if not _ignorable(ch))
    t = unicodedata.normalize("NFC", t)
    return t.translate(leet) if leet else t


def _runs(name, leet=None, mode="fold", keep=False, camel=True):
    """Runs of letters and digits, each a list of tokens, split at a lower-to-upper case change, case-folded.
    mode fold: look-alikes folded to Latin inside a run that holds a Latin letter. mode project: the non-ASCII
    letters of such a run are dropped. mode wild: each non-ASCII letter of such a run becomes "?", a one-letter
    wildcard. A run wholly non-Latin is never changed. keep leaves the case; camel False leaves a run unsplit."""
    out = []
    for run in re.split(r"[^\w]+|_+", _clean(name, leet)):
        if not run:
            continue
        if re.search(r"[A-Za-z]", run):
            if mode == "project":
                run = "".join(ch for ch in run if ord(ch) < 128)
            elif mode == "wild":
                run = "".join(ch if ord(ch) < 128 else "?" for ch in run)
            else:
                run = "".join(LOOKALIKES.get(ch, ch) for ch in run)
        parts = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", run).split() if camel else [run]
        out.append([part if keep else part.casefold() for part in parts])
    return out


def _tokens(name, leet=None):
    return [t for run in _runs(name, leet) for t in run]


def _legacy_agent_seat(writer, seats):
    w = writer.strip().casefold()
    if not w or w in PLACEHOLDERS or w in KNOWN_AGENT_SEATS or w in {s.casefold() for s in seats if isinstance(s, str)}:
        return True
    toks = set(re.split(r"[^a-z0-9]+", w))
    return bool(MODEL_FAMILY_TOKENS & toks) or any(FAMILY_DIGITS.match(t) for t in toks)


def _compact_forms(c):
    forms = {c, c.rstrip("0123456789")}
    forms |= {f[:-1] for f in list(forms) if f.endswith("s")}
    forms.discard("")
    return forms


def _wild_eq(pattern, word):
    return len(pattern) == len(word) and all(a == "?" or a == b for a, b in zip(pattern, word))


def _signal(t):
    """A token that is not a plain personal-name word: generic, family, role, suffix, number, or digit token."""
    return (t in BOT_SIGNALS or t in FAMILIES or t == "x" or not t.isalpha() or "bot" in t
            or bool(ROLE_RE.match(t) or SUFFIX_RE.match(t) or CHATBOT_RE.match(t)))


def _rule_for(runs, seats, seat_compacts):
    """Rule name for one reading of the name (runs of tokens), or None."""
    toks = [t for run in runs for t in run]
    if not toks:
        return "R0s"
    if _legacy_agent_seat(" ".join(toks), seats):
        return "R0s"  # R0 applied to the folded skeleton
    if _compact_forms("".join(toks)) & seat_compacts:
        return "R1"
    if any(ROLE_RE.match(t) or CHATBOT_RE.match(t) for t in toks):
        return "R2"
    bots = [t for t in toks if BOT_RE.match(t)]
    if bots:
        others = [t for t in toks if not BOT_RE.match(t)]
        if (not others or any(BOT_RE.match(t).group(1) for t in bots)
                or any(BOT_RE.match(t) and len(run) > 1 for run in runs for t in run)
                or any(_signal(t) for t in others)):
            return "R2"
    if (FAMILIES - FAMILY_AMBIGUOUS) & set(toks):
        return "R3"
    amb = FAMILY_AMBIGUOUS & set(toks)
    if amb and (len(toks) == 1 or sum(t in amb for t in toks) > 1 or any(_signal(t) for t in toks if t not in amb)):
        return "R3"
    if any(t.startswith(f) and SUFFIX_RE.match(t[len(f):]) for t in toks for f in FAMILIES):
        return "R4"
    if any(t.startswith(f) and PLURAL_X_RE.match(t[len(f):]) and not (f == "llama" and t[len(f):].startswith("s"))
           for t in toks for f in PLURAL_FAMILIES):
        return "R4"
    if toks == ["ai"]:
        return "R6"
    return None


def _wild_rule(runs, seats, seat_compacts):
    """R7: non-ASCII letters of mixed-script words as one-letter wildcards (see WILD_CANDIDATES)."""
    toks = [t for run in runs for t in run]
    if not any("?" in t for t in toks):
        return None
    compact = "".join(ch for t in toks for ch in t if ch.isalnum() or ch == "?")
    if compact.count("?") <= 3 and any(_wild_eq(f, sc) for f in _compact_forms(compact) for sc in seat_compacts):
        return "R7"
    for ri, run in enumerate(runs):
        for ti, t in enumerate(run):
            if "?" not in t or t.count("?") > 3 or sum(ch.isascii() and ch.isalpha() for ch in t) < 2:
                continue
            m = re.match(r"^(.*?)(v?\d+)?$", t)
            stem, tail = m.group(1), m.group(2) or ""
            for cand in WILD_CANDIDATES:
                if _wild_eq(stem, cand):
                    new = [list(r) for r in runs]
                    new[ri][ti] = cand + tail
                    if _rule_for(new, seats, seat_compacts):
                        return "R7"
    return None


# Keyboard look-alikes (R8): a second simplified form, compared with simplified seats, role words, and family words.
# i, l, I, 1, |, and ! count as one letter, rn counts as m, and single-letter pieces split by spaces, hyphens, or
# dots are joined (E-x-a-m-i-n-e-r). Vertical-bar and inverted-exclamation forms (U+2223, U+FF5C, U+FFE8, U+01C0,
# U+00A1 and similar) are read after normalization and count as i. "llm" is left out (it would match the surname
# Lim). A name of two or more pieces is also joined whole and compared with the long role and family words only,
# so "Exam iner" is caught but a pair such as "Hai Ku" or "Son Net" is not. The short family words fable and llama
# are different: "Fabie" and "Liama" are people's names, so their l/i swap applies only to a token that holds a 1,
# a | or !, or a capital I that is not the first letter and not in an all-capitals token ("FabIe", "Fab1e",
# "Fab|e"). Spelled out with true letters (F-a-b-l-e) they are still caught. "Claude" is joined whole only when a
# piece is a single letter or the name has no space ("C-l-a-u-d-e", "Clau-De", "ClauDe"), so "Clau De" passes.
KB_TABLE = str.maketrans({"l": "i", "1": "i", "|": "i", "!": "i"})
KB_SUFFIXES = ("", "s", "x", "bot", "bots", "agent", "agents", "ai", "assistant")
KB_JOIN_WORDS = {"examiner", "assistant", "orchestrator", "chatgpt", "deepseek", "claude", "copilot"}
KB_BARS = str.maketrans({c: "1" for c in "|!\u00a1\u2223\u2502\u2503\u01c0\u01c3\u00a6\u2758\u23d0\u05c0"})
KB_SHORT = {"fable", "llama"}


def _simp(s):
    return s.casefold().replace("rn", "m").translate(KB_TABLE)


KB_ALL = (ROLE_WORDS | FAMILIES | {"chatbot"}) - FAMILY_AMBIGUOUS - {"llm"}
KB_WORDS = {_simp(w + x) for w in KB_ALL - KB_SHORT for x in KB_SUFFIXES}
KB_SHORT_PLAIN = {w + x for w in KB_SHORT for x in KB_SUFFIXES} - {"llamas"}  # the surname Llamas passes
KB_SHORT_SIMP = {_simp(w) for w in KB_SHORT_PLAIN}
KB_JOINED = {_simp(w + x) for w in KB_JOIN_WORDS for x in ("", "s", "x")}
KB_CLAUDES = {_simp("claude" + x) for x in ("", "s", "x")}


def _marked(t):
    """A token that holds a 1, or a capital I past the first letter (not in an all-capitals token)."""
    return "1" in t or ("I" in t[1:] and not t.isupper())


def _keyboard_rule(writer, leet, seat_compacts):
    text = _clean(writer).translate(KB_BARS)
    runs = _runs(text, leet, "fold", keep=True)
    flat = [t for run in runs for t in run]
    singles = len(flat) > 1 and any(len(t) == 1 and t.isalpha() for t in flat)
    joined, piece = [], ""
    for t in flat + [""]:
        if len(t) == 1 and t.isalpha():
            piece += t
            continue
        if piece:
            joined.append(piece)
            piece = ""
        if t:
            joined.append(t)
    whole_runs = [t for run in _runs(text, leet, "fold", keep=True, camel=False) for t in run]
    for t in joined + whole_runs:
        for c in (re.sub(r"v?\d+$", "", t), t):
            if _simp(c) in KB_WORDS or c.casefold() in KB_SHORT_PLAIN or (_simp(c) in KB_SHORT_SIMP and _marked(c)):
                return "R8"
    whole = "".join(ch for t in joined for ch in t if ch.isalnum())
    forms = {_simp(f) for f in _compact_forms(whole)}
    if forms & {_simp(sc) for sc in seat_compacts}:
        return "R8"
    if len(joined) > 1 and forms & KB_JOINED:
        if not forms & KB_CLAUDES or singles or " " not in text.strip():
            return "R8"
    return None


def agent_rule(writer, seats=()):
    """Name of the first rule (R0, R0s, R1 to R4, R6 to R8) that marks the writer agent-like, or None. A non-string
    is R0."""
    if not isinstance(writer, str):
        return "R0"
    if _legacy_agent_seat(writer, seats):
        return "R0"
    seat_compacts = {_compact(x) for x in tuple(KNOWN_AGENT_SEATS) + tuple(s for s in seats if isinstance(s, str))}
    seat_compacts.discard("")
    for leet in LEETS:
        for mode in ("fold", "project", "wild"):
            runs = _runs(writer, leet, mode)
            r = _wild_rule(runs, seats, seat_compacts) if mode == "wild" else _rule_for(runs, seats, seat_compacts)
            if r:
                return r
    for leet in LEETS:
        r = _keyboard_rule(writer, leet, seat_compacts)
        if r:
            return r
    return None


def is_agent_seat(writer, seats=()):
    """True for an agent-like or placeholder writer name (see agent_rule): a known agent seat, a model-family id,
    a role word (agent, assistant, examiner) alone or with digits, a plural s, x, v and digits, or a bot, agent,
    ai, or assistant suffix, chatbot, a bot token that stands alone, carries digits, is glued to another word, or
    sits beside a generic, family, role, number, or digit token, an ambiguous family word (Manus, Mistral,
    Perplexity, Bard) alone or beside a suffix token, a family word plus a bot or agent suffix, or a placeholder. Before matching it applies NFKC, whitespace folding, removal of default-ignorable,
    format, control, and combining characters (zero-width, Hangul fillers, variation selectors), case folding, a
    fixed table of Cyrillic, Greek, Armenian, and Latin small-capital or dotless look-alike letters (only inside a
    word that also has a Latin letter), digit-for-letter swaps (1 to i or l, 0, 3, 4, 5, 7), and an ASCII-letters
    projection of mixed-script words, and a wildcard step: in a word that mixes ASCII letters with other letters,
    each non-ASCII letter stands for any one letter (R7), and a keyboard look-alike form (i, l, 1, |, ! as one letter,
    rn as m, single letters joined, R8). A family word plus s or x is rejected (R4). Other unusual spellings are not caught. A superset of
    the pre-L05-3 filter. Not the gate: a human writer must also be on the register's human_reviewers list (see
    check_register). The filter holds no list of allowed human writers."""
    return agent_rule(writer, seats) is not None


def human_path_error(path):
    """None if path is a lab-relative human label file path under HUMAN_DIR, else the reason."""
    if not isinstance(path, str) or not path.startswith(HUMAN_DIR) or not path.endswith(".txt"):
        return "human label file path must be %s*.txt" % HUMAN_DIR
    rest = path[len(HUMAN_DIR):]
    if not rest or "/" in rest or "\\" in rest or ".." in rest:
        return "human label file path must be a plain file name under %s" % HUMAN_DIR
    return None


# ------------------------------------------------------------------ register
def load_register(path=DEFAULT_REGISTER):
    try:
        with open(path, "rb") as f:
            data = f.read()
        return json.loads(data.decode("utf-8")), ev.sha256_bytes(data)
    except (OSError, UnicodeDecodeError, ValueError) as e:
        raise CalibrationError("label register unreadable: %s" % e)


def check_register(reg):
    """Return a list of errors. An empty list means the register is acceptable."""
    errs = []
    if not isinstance(reg, dict) or reg.get("schema") != SCHEMA_REGISTER:
        return ["register schema is not %s" % SCHEMA_REGISTER]
    files = reg.get("files")
    if not isinstance(files, list) or not files:
        return ["register has no files list"]
    seats = [x for x in reg.get("agent_seats", []) if isinstance(x, str)] if isinstance(reg.get("agent_seats"), list) else []
    if "agent_seats" in reg and not (isinstance(reg["agent_seats"], list)
                                     and all(isinstance(x, str) for x in reg["agent_seats"])):
        errs.append("agent_seats must be a list of names")
    reviewers = reg.get("human_reviewers", [])
    if not isinstance(reviewers, list) or not all(isinstance(x, str) and x.strip() for x in reviewers):
        errs.append("human_reviewers must be a list of non-empty names")
        reviewers = []
    for x in reviewers:
        if is_agent_seat(x, seats):
            errs.append("human_reviewers entry %r looks like an agent or a placeholder" % x)
    allowed = {x.strip().casefold() for x in reviewers}
    roles = {}
    human_paths = []
    paths_by_role = {}
    for i, f in enumerate(files):
        where = "files[%d]" % i
        if not isinstance(f, dict):
            errs.append("%s: not an object" % where)
            continue
        path, kind, role, writer = f.get("path"), f.get("writer_kind"), f.get("role"), f.get("writer")
        if not isinstance(path, str) or not path:
            errs.append("%s: path missing" % where)
        if not (isinstance(f.get("sha256"), str) and HEX64.match(f["sha256"])):
            errs.append("%s: sha256 missing or malformed" % where)
        if not isinstance(writer, str) or not writer.strip():
            errs.append("%s: writer missing" % where)
        if kind not in ("human", "agent"):
            errs.append("%s: writer_kind must be human or agent" % where)
        if role not in ROLES:
            errs.append("%s: role must be one of %s" % (where, ", ".join(ROLES)))
        if (kind == "human") != (role == "human"):
            errs.append("%s: role human needs writer_kind human, and writer_kind human needs role human" % where)
        if kind == "human":
            if isinstance(path, str):
                human_paths.append(path)
            if is_agent_seat(writer, seats):
                errs.append("%s: label file marked human but its writer %r is an agent seat" % (where, writer))
            if not isinstance(writer, str) or writer.strip().casefold() not in allowed:
                errs.append("%s: writer %r is not on human_reviewers; a human label needs a confirmed reviewer" % (where, writer))
            perr = human_path_error(path)
            if perr:
                errs.append("%s: %s" % (where, perr))
        if isinstance(path, str) and path in LAYER_B_AGENT_FILES:
            if kind != "agent":
                errs.append("%s: %s is a Layer B agent label file and must be marked agent" % (where, path))
            want = AGENT_FILE_WRITERS.get(path)
            if want and isinstance(writer, str) and writer.strip().casefold() != want:
                errs.append("%s: writer %r does not match the known writer of %s" % (where, writer, path))
        if isinstance(role, str) and role in ROLE_PATHS and path != ROLE_PATHS[role]:
            errs.append("%s: role %s must use %s as pre-registered, not %r" % (where, role, ROLE_PATHS[role], path))
        if isinstance(role, str):
            roles[role] = roles.get(role, 0) + 1
            if isinstance(path, str):
                paths_by_role.setdefault(role, []).append(path)
    for need in ("judge", "agent_reference"):
        if roles.get(need, 0) != 1:
            errs.append("register needs exactly one %s file" % need)
    if roles.get("human", 0) > 1:
        errs.append("register lists more than one human label file")
    if (paths_by_role.get("judge") and paths_by_role.get("judge") == paths_by_role.get("agent_reference")):
        errs.append("the judge file and the agent_reference file are the same file; agreement would be the judge "
                    "against itself")
    listed = reg.get("human_label_files")
    listed = [] if listed is None else listed
    if not isinstance(listed, list) or not all(isinstance(x, str) for x in listed):
        errs.append("human_label_files must be a list of paths")
    elif sorted(human_paths) != sorted(listed):
        errs.append("human_label_files does not match the files marked human")
    return errs


# ------------------------------------------------------------------- parsing
def parse_labels(text, where="labels"):
    """{item id: (label, justification)}. Raises CalibrationError on a bad line or a repeated id."""
    out = {}
    for n, line in enumerate(text.split("\n"), 1):
        if not line.strip():
            continue
        m = LABEL_LINE.match(line)
        if not m:
            raise CalibrationError("%s line %d: not '<item id> SUPPORTED|UNSUPPORTED <text>'" % (where, n))
        if m.group(1) in out:
            raise CalibrationError("%s line %d: repeated item id %s" % (where, n, m.group(1)))
        out[m.group(1)] = (m.group(2), m.group(3) or "")
    return out


def parse_human_file(text, where="human labels"):
    """(reviewer name, {item id: (label, reason)}) for a returned human file. Strict: the first
    non-blank line is 'Reviewer: <name>'; every other non-blank line is 'I0NN SUPPORTED|UNSUPPORTED <reason>'
    with an upper-case label word and a non-empty reason."""
    reviewer, out = None, {}
    if text.startswith("\ufeff"):
        text = text[1:]
    for n, line in enumerate(text.split("\n"), 1):
        line = line.rstrip("\r")
        if not line.strip():
            continue
        if reviewer is None:
            m = REVIEWER_LINE.match(line)
            if not m or not m.group(1).strip():
                raise CalibrationError("%s line %d: the first line must be 'Reviewer: <name>'" % (where, n))
            reviewer = m.group(1).strip()
            continue
        m = HUMAN_LINE.match(line)
        if not m:
            raise CalibrationError("%s line %d: not '<item id> SUPPORTED|UNSUPPORTED <reason>'" % (where, n))
        if m.group(1) in out:
            raise CalibrationError("%s line %d: repeated item id %s" % (where, n, m.group(1)))
        out[m.group(1)] = (m.group(2), m.group(3))
    if reviewer is None:
        raise CalibrationError("%s: no 'Reviewer: <name>' line" % where)
    if not out:
        raise CalibrationError("%s: the file has a Reviewer line but no item lines; a human label file needs at "
                               "least one '<item id> SUPPORTED|UNSUPPORTED <reason>' line" % where)
    return reviewer, out


def read_human_file(f, lab_dir):
    """Read a registered human label file from under lab_dir (not frozen evidence). Checks the path,
    the register sha256, and that the reviewer line names the registered writer."""
    perr = human_path_error(f["path"])
    if perr:
        raise CalibrationError(perr)
    base = os.path.realpath(os.path.join(lab_dir, *HUMAN_DIR.strip("/").split("/")))
    full = os.path.realpath(os.path.join(lab_dir, *f["path"].split("/")))
    if os.path.dirname(full) != base:
        raise CalibrationError("human label file resolves outside %s: %s" % (HUMAN_DIR, f["path"]))
    try:
        with open(full, "rb") as fh:
            data = fh.read()
        text = data.decode("utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise CalibrationError("human label file unreadable: %s: %s" % (f["path"], e))
    if ev.sha256_bytes(data) != f["sha256"]:
        raise CalibrationError("register sha256 differs from the file bytes: %s" % f["path"])
    reviewer, labs = parse_human_file(text, f["path"])
    if reviewer.casefold() != f["writer"].strip().casefold():
        raise CalibrationError("Reviewer line %r does not match the registered writer %r" % (reviewer, f["writer"]))
    return labs


ITEM_HEAD = re.compile(r"^## (I\d{3})$", re.M)


def parse_packet(text):
    """[(item id, question, claim, passage)] in packet order, taken from layer-b-packet.md."""
    heads = list(ITEM_HEAD.finditer(text))
    items = []
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        block = text[m.end():end]
        q = re.search(r"^\*\*Question\*\* (.*?)\n\n\*\*Claim\*\* ", block, re.S | re.M)
        c = re.search(r"\n\n\*\*Claim\*\* (.*?)\n\n\*\*Passage\*\*\n\n", block, re.S)
        if not q or not c:
            raise CalibrationError("packet item %s: Question, Claim, or Passage not found" % m.group(1))
        passage = block[c.end():].strip("\n")
        items.append((m.group(1), q.group(1).strip(), c.group(1).strip(), passage))
    return items


# -------------------------------------------------------------------- record
def _agree(a, b):
    return None if a is None or b is None else a == b


def _count(rows, key):
    got = [r["agreement"][key] for r in rows if r["agreement"][key] is not None]
    return sum(1 for g in got if g), len(got)


def _rate(agree, n):
    return round(agree / n, 4) if n else None


def build_record(evidence, register, register_sha256, check_frozen_exit=0, lab_dir=ev.LAB_DIR,
                 register_label=None):
    """Join and compare. `evidence` is an evidence.Evidence (or a subclass that plants a change)."""
    errs = check_register(register)
    if errs:
        raise CalibrationError("label register rejected: " + "; ".join(errs))
    by_role = {f["role"]: f for f in register["files"]}
    texts = {}
    for f in register["files"]:
        if f["role"] == "human":
            texts["human"] = read_human_file(f, lab_dir)
            continue
        data = evidence.read(f["path"])
        if ev.sha256_bytes(data) != f["sha256"]:
            raise CalibrationError("register sha256 differs from the file bytes: %s" % f["path"])
        texts[f["role"]] = parse_labels(data.decode("utf-8"), f["path"])
    key = json.loads(evidence.read(KEY).decode("utf-8"))["items"]
    packet_ids = [p[0] for p in parse_packet(evidence.read(PACKET).decode("utf-8"))]
    if sorted(key) != sorted(packet_ids):
        raise CalibrationError("key item ids differ from packet item ids")
    for role, labs in texts.items():
        extra = sorted(set(labs) - set(key))
        if extra:
            raise CalibrationError("%s file has item ids not in the key: %s" % (role, ", ".join(extra)))
    judge, ref, human = texts["judge"], texts["agent_reference"], texts.get("human", {})
    rows = []
    for iid in sorted(key):
        j = judge.get(iid, (None,))[0]
        r = ref.get(iid, (None,))[0]
        h = human.get(iid, (None,))[0]
        rows.append({
            "item_id": iid,
            "claim_id": key[iid],
            "judge_label": j,
            "reference_labels": {"agent_reference": r, "human": h, "judge_file_self": j},
            "agreement": {"agent_reference": _agree(j, r), "human": _agree(j, h), "judge_self": _agree(j, j)},
        })
    ag, an = _count(rows, "agent_reference")
    hg, hn = _count(rows, "human")
    sg, sn = _count(rows, "judge_self")

    def src(role):
        f = by_role.get(role)
        return None if f is None else {"path": f["path"], "sha256": f["sha256"], "writer": f["writer"],
                                       "writer_kind": f["writer_kind"]}
    judge_f = by_role["judge"]
    return {
        "schema": SCHEMA_RECORD,
        "dimension": DIMENSION,
        "label": "OBSERVED",
        "judge": {"judge_id": JUDGE_ID, "source": "recorded label file, no model call", "path": judge_f["path"],
                  "sha256": judge_f["sha256"], "writer": judge_f["writer"], "writer_kind": judge_f["writer_kind"]},
        "inputs": {p: evidence.sha_of(p) for p in sorted({PACKET, KEY} | {f["path"] for f in register["files"] if f["role"] != "human"})},
        "label_register": {"path": register_label or REGISTER_REL.replace(os.sep, "/"), "sha256": register_sha256,
                           "human_label_files": sorted(register.get("human_label_files") or [])},
        "evidence": {"manifest_sha256": evidence.manifest_sha256, "check_frozen_exit": check_frozen_exit},
        "items": rows,
        "human_agreement": "OPEN" if hn == 0 else "%d/%d" % (hg, hn),
        "human_n": hn,
        "agent_agreement": {
            "agree": ag, "n": an, "rate": _rate(ag, an),
            "kind": "agent-agreement proxy; not a human agreement",
            "reference": src("agent_reference"),
        },
        "judge_self_agreement": {
            "agree": sg, "n": sn, "rate": _rate(sg, sn), "independent": False,
            "note": "the judge file against its own file; the same labels, so not independent",
        },
        "human_source": src("human"),
        "judged_rows": [],
        "judged_rows_note": "no judged rows written in WP-4; a judged row needs the checks in calibration.check_judged_rows",
        "gaps": ([] if hn else ["no human label file exists; human agreement is OPEN with human_n 0"]),
    }


def register_label_for(path):
    """The register path actually used: relative to the lab folder when inside it, else the base name.
    Never absolute, so the record stays deterministic."""
    full, lab = os.path.realpath(path), os.path.realpath(ev.LAB_DIR)
    if full.startswith(lab + os.sep):
        return os.path.relpath(full, lab).replace(os.sep, "/")
    return os.path.basename(full)


def run(frozen_root=ev.DEFAULT_ROOT, register_path=DEFAULT_REGISTER, check_frozen_exit=0, evidence=None,
        lab_dir=ev.LAB_DIR):
    reg, sha = load_register(register_path)
    return build_record(evidence or ev.Evidence(frozen_root), reg, sha, check_frozen_exit, lab_dir,
                        register_label_for(register_path))


# --------------------------------------------------------------- judged rows
def _parse_frac(x):
    m = re.match(r"^(\d+)/(\d+)$", x) if isinstance(x, str) else None
    return (int(m.group(1)), int(m.group(2))) if m else None


def check_judged_rows(rows, rule_rows=()):
    """Errors for judged rows in l05-run/1 form. Done here, not in the validator (brief rule 19).

    Follows brief deliverable 7. A judged row has kind judge, judge_id, agreement_rate (0..1),
    agreement_n (>= 1), dimension semantic_grounding, a non-empty question_id, and a named
    detail.label_source.
    - detail.human_n 0: accepted only if detail.human_agreement is exactly "OPEN". The rate and n are then
      the agreement against the named non-human label source, and detail.agreement_kind must say it is an
      agent-agreement proxy and not a human agreement. label_source "human" is rejected.
    - detail.human_n >= 1: label_source must be human, agreement_n equals human_n, and
      detail.human_agreement is "a/n" with n == human_n and a/n equal to agreement_rate (within rounding).
    A row never sits on a rule dimension, never replaces a rule row for the same (question, dimension),
    and no two judged rows share a (question, dimension) pair."""
    errs = []
    rule_pairs = {(r.get("question_id"), r.get("dimension")) for r in rule_rows
                  if isinstance(r, dict) and isinstance(r.get("question_id"), str) and isinstance(r.get("dimension"), str)}
    rule_dims = {d for d, m in dimensions.DIMENSIONS.items() if getattr(m, "KIND", "rule") == "rule"}
    seen = set()
    for i, r in enumerate(rows):
        w = "judged_rows[%d]" % i
        if not isinstance(r, dict) or r.get("kind") != "judge":
            errs.append("%s: kind must be judge" % w)
            continue
        for k in RULE_JUDGE_KEYS:
            if k not in r:
                errs.append("%s: missing %s" % (w, k))
        if "judge_id" in r and not (isinstance(r["judge_id"], str) and r["judge_id"]):
            errs.append("%s: judge_id must be a non-empty string" % w)
        rate, n = r.get("agreement_rate"), r.get("agreement_n")
        rate_ok = isinstance(rate, (int, float)) and not isinstance(rate, bool) and 0 <= rate <= 1
        n_ok = isinstance(n, int) and not isinstance(n, bool) and n >= 1
        if "agreement_rate" in r and not rate_ok:
            errs.append("%s: agreement_rate must be a number within 0..1" % w)
        if "agreement_n" in r and not n_ok:
            errs.append("%s: agreement_n must be an integer of at least 1" % w)
        qid = r.get("question_id")
        if not (isinstance(qid, str) and qid.strip()):
            errs.append("%s: question_id must be a non-empty string" % w)
        if r.get("dimension") != DIMENSION:
            errs.append("%s: dimension must be %s" % (w, DIMENSION))
        dim = r.get("dimension")
        pair = (qid, dim) if isinstance(qid, str) and isinstance(dim, str) else None
        if pair is not None and pair in seen:
            errs.append("%s: a second judged row for (%s, %s)" % (w, qid, r.get("dimension")))
        if pair is not None:
            seen.add(pair)
        d = r.get("detail") if isinstance(r.get("detail"), dict) else {}
        src, hn, ha = d.get("label_source"), d.get("human_n"), d.get("human_agreement")
        src_ok = isinstance(src, str) and bool(src.strip())
        if not src_ok:
            errs.append("%s: detail.label_source must name the label source" % w)
        if not (isinstance(hn, int) and not isinstance(hn, bool) and hn >= 0):
            errs.append("%s: detail.human_n must be an integer of at least 0" % w)
        elif hn == 0:
            if ha != "OPEN":
                errs.append("%s: detail.human_n is 0, so detail.human_agreement must be exactly OPEN" % w)
            if src_ok and src.strip().casefold() == "human":
                errs.append("%s: detail.human_n is 0, so label_source must not be human" % w)
            kind = d.get("agreement_kind")
            if not (isinstance(kind, str) and "proxy" in kind.casefold() and "not a human agreement" in kind.casefold()):
                errs.append("%s: with human_n 0 detail.agreement_kind must say the rate is an agent-agreement "
                            "proxy, not a human agreement" % w)
        else:
            if src_ok and src != "human":
                errs.append("%s: human_n is %d, so detail.label_source must be human, not %r" % (w, hn, src))
            if n_ok and n != hn:
                errs.append("%s: agreement_n must equal detail.human_n" % w)
            frac = _parse_frac(ha)
            if frac is None or frac[1] != hn or frac[0] > frac[1]:
                errs.append("%s: detail.human_agreement must be 'a/n' with n equal to human_n" % w)
            elif rate_ok and abs(frac[0] / frac[1] - rate) > 0.00005 + 1e-9:
                errs.append("%s: detail.human_agreement %s does not match agreement_rate %s" % (w, ha, rate))
        if (isinstance(dim, str) and dim in rule_dims) or (pair is not None and pair in rule_pairs):
            errs.append("%s: a judged row must not replace a rule score (%s, %s)" % (w, qid, r.get("dimension")))
    return errs


def write_record(rec, path):
    return records.write_record(rec, path)
