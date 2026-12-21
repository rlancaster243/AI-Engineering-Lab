"""Lab 05 WP-4: judge calibration harness (library). Stdlib only.

Joins, per Layer B item, the judge label, the agent reference label, and the human
label if one exists. Computes agreement per item and per label source (agree/n).
Reads frozen files only through evidence.Evidence (manifest-checked). No model call,
no network. The judge is a recorded label file (see docs/engineering/wp4-preregistration.md).
Human agreement is OPEN while no human label file exists. No agent label counts as a
human label. No blended score, no bar.
"""
import json
import os
import re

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
KNOWN_AGENT_SEATS = ("debug examiner", "claudebot reviewer seat", "claudebot", "codexbot", "dsh-judge")
AGENT_WORDS = {"claudebot", "codexbot", "examiner", "agent", "model", "llm", "judge", "seat", "bot"}
REGISTER_REL = os.path.join("docs", "engineering", "wp4-label-register.json")
DEFAULT_REGISTER = os.path.join(ev.LAB_DIR, REGISTER_REL)
HEX64 = re.compile(r"^[0-9a-f]{64}$")
ROLES = ("judge", "agent_reference", "human")
LABEL_LINE = re.compile(r"^(I\d{3}) (SUPPORTED|UNSUPPORTED)(?: (.*))?$")
RULE_JUDGE_KEYS = ("kind", "judge_id", "agreement_rate", "agreement_n")
DETAIL_SOURCE_KEYS = ("label_source", "human_agreement", "human_n")


class CalibrationError(Exception):
    pass


def is_agent_seat(writer, seats=()):
    w = (writer or "").strip().casefold()
    if w in KNOWN_AGENT_SEATS or w in {s.casefold() for s in seats}:
        return True
    return bool(AGENT_WORDS & set(re.split(r"[^a-z0-9-]+", w)))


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
    seats = reg.get("agent_seats") if isinstance(reg.get("agent_seats"), list) else []
    roles = {}
    human_paths = []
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
            human_paths.append(path)
            if is_agent_seat(writer, seats):
                errs.append("%s: label file marked human but its writer %r is an agent seat" % (where, writer))
        if path in LAYER_B_AGENT_FILES and kind != "agent":
            errs.append("%s: %s is a Layer B agent label file and must be marked agent" % (where, path))
        roles[role] = roles.get(role, 0) + 1
    for need in ("judge", "agent_reference"):
        if roles.get(need, 0) != 1:
            errs.append("register needs exactly one %s file" % need)
    if roles.get("human", 0) > 1:
        errs.append("register lists more than one human label file")
    if sorted(human_paths) != sorted(reg.get("human_label_files") or []):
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


def build_record(evidence, register, register_sha256, check_frozen_exit=0):
    """Join and compare. `evidence` is an evidence.Evidence (or a subclass that plants a change)."""
    errs = check_register(register)
    if errs:
        raise CalibrationError("label register rejected: " + "; ".join(errs))
    by_role = {f["role"]: f for f in register["files"]}
    texts = {}
    for f in register["files"]:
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
        "inputs": {p: evidence.sha_of(p) for p in sorted({PACKET, KEY} | {f["path"] for f in register["files"]})},
        "label_register": {"path": REGISTER_REL.replace(os.sep, "/"), "sha256": register_sha256,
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


def run(frozen_root=ev.DEFAULT_ROOT, register_path=DEFAULT_REGISTER, check_frozen_exit=0, evidence=None):
    reg, sha = load_register(register_path)
    return build_record(evidence or ev.Evidence(frozen_root), reg, sha, check_frozen_exit)


# --------------------------------------------------------------- judged rows
def check_judged_rows(rows, rule_rows=()):
    """Errors for judged rows in l05-run/1 form. Done here, not in the validator (brief rule 19).

    A judged row has kind judge, judge_id, agreement_rate (0..1), agreement_n (>= 1), and names its
    label source in detail.label_source. With detail.human_n 0 it records detail.human_agreement OPEN.
    It must not sit on a rule dimension and must not replace a rule score for the same pair."""
    errs = []
    rule_pairs = {(r["question_id"], r["dimension"]) for r in rule_rows}
    rule_dims = {d for d, m in dimensions.DIMENSIONS.items() if getattr(m, "KIND", "rule") == "rule"}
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
        if "agreement_rate" in r and not (isinstance(rate, (int, float)) and not isinstance(rate, bool) and 0 <= rate <= 1):
            errs.append("%s: agreement_rate must be a number within 0..1" % w)
        if "agreement_n" in r and not (isinstance(n, int) and not isinstance(n, bool) and n >= 1):
            errs.append("%s: agreement_n must be an integer of at least 1" % w)
        d = r.get("detail") if isinstance(r.get("detail"), dict) else {}
        if not (isinstance(d.get("label_source"), str) and d["label_source"]):
            errs.append("%s: detail.label_source must name the label source" % w)
        if d.get("human_n") == 0 and d.get("human_agreement") != "OPEN":
            errs.append("%s: human_n is 0, so detail.human_agreement must be OPEN" % w)
        if r.get("dimension") in rule_dims or (r.get("question_id"), r.get("dimension")) in rule_pairs:
            errs.append("%s: a judged row must not replace a rule score (%s, %s)" % (w, r.get("question_id"), r.get("dimension")))
    return errs


def write_record(rec, path):
    return records.write_record(rec, path)
