"""Lab 05 WP-3 can-fail suite. Stdlib only.

Plants one change per case in a scratch copy and records whether the WP-2 grader
goes red. It never writes to frozen/lab-01/ and never changes a scorer, the diff,
or the validator (brief rule 19). A planted case that does not go red is a
recorded grader gap.

Evidence cases (method): the needed frozen files are read hash-checked through
evidence.Evidence, copied into a scratch tree, and the change is planted in the
scratch copy. The scratch bytes are parsed and scored through the scorer modules,
the run record is built with records.build_run_record, and diff.build_diff
compares it with the baselines built from the unchanged frozen evidence. The WP-2
command is not used for these cases, because it pins the manifest and the
evidence hashes.

Record cases (method): the WP-2 command writes the 5 records into a scratch
directory (--out). Each case copies that directory, plants the change, and runs
validate.validate_file on the planted record.

CF-FROZEN (method): the whole lab folder is copied into scratch (with the
restored frozen files), one byte of a frozen file is changed in the copy, and the
copy's WP-3 command runs. It must refuse with a non-zero exit and write nothing.
"""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile

import baseline as bl
import diff as diffmod
import evidence as ev
import records
import run_lab05_wp2 as wp2
import scorer_citation_valid
import scorer_grounding
import scorer_retrieval_hit
import validate

SCHEMA_CANFAIL = "l05-canfail/1"
HERE = os.path.dirname(os.path.abspath(__file__))
LAB_DIR = os.path.dirname(HERE)
RET_ID = bl.RETRIEVAL_ID
GRD_ID = bl.GROUNDING_ID
RUN_JSON = records.run_filename(wp2.RUN_ID)
RET_JSON = records.run_filename(RET_ID)
GRD_JSON = records.run_filename(GRD_ID)
DIFF_RET = diffmod.diff_filename(wp2.RUN_ID, RET_ID)
DIFF_GRD = diffmod.diff_filename(wp2.RUN_ID, GRD_ID)

# (case id, group, required, planted change, expected signal)
CASES = [
    ("CF-CTRL", "control", True, "none",
     "The diff has no regressed row. The case is green."),
    ("CF-EV-RH", "subject evidence", True,
     "In wp8/output/rank.opt1.jsonl, set gold_rank to null for Q01 (a retrieval_hit hit).",
     "The diff against baseline lab01-wp8-retrieval-best-arm shows regressed for (Q01, retrieval_hit)."),
    ("CF-EV-GR", "subject evidence", True,
     "In mapping-generate.json, set script_pass to false for the claim Q02-c1 (a grounding pass, not vacuous).",
     "The diff against baseline lab01-wp6-generator-grounding shows regressed for (Q02, grounding)."),
    ("CF-EV-CV", "subject evidence", True,
     "In mapping-generate.json, move the one valid citation of claim Q01-c1 to invalid_citations (a citation_valid pass with checked citations).",
     "The diff against baseline lab01-wp6-generator-grounding shows regressed for (Q01, citation_valid)."),
    ("CF-REC-BLEND", "records", True,
     "Add a top-level blended_score key to the run record.",
     "The validator rejects the record."),
    ("CF-REC-NOPQ", "records", True,
     "Remove per_question from a diff record.",
     "The validator rejects the record."),
    ("CF-REC-MISSPAIR", "records", True,
     "Remove one per_question row (and decrement its per_dimension count) from a diff record.",
     "The validator rejects the record."),
    ("CF-REC-BASE", "records", True,
     "Change one result value in the baseline record that a diff names (the first retrieval_hit value, hit to miss or miss to hit), written with the canonical record writer.",
     "The validator rejects the diff."),
    ("CF-FROZEN", "frozen file", True,
     "Change one byte of a restored frozen file (checker/output/wp6/mapping-generate.json) in a scratch copy of the lab; the copy's frozen/lab-01 is a copy of the suite's frozen root.",
     "The WP-3 command refuses to run with a non-zero exit and writes no record."),
    ("CF-FU3", "records (FU-L05-WP2-3)", False,
     "Put an integer under a neutral key in a detail map: detail.fail_statuses = {\"note\": 75} on one grounding row.",
     "Record whether the validator rejects it. A miss is a grader gap."),
    ("CF-FU4", "subject evidence (FU-L05-WP2-4)", False,
     "In mapping-descriptive.json, change the unchecked citation id of F01 (units[0].citations) to an id that does not exist.",
     "Record whether the diff shows regressed for (F01, citation_valid). A miss is a grader gap."),
    ("CF-FU6", "records (FU-L05-WP2-6)", False,
     "Set test_set.id to another id and test_set.sha256 to a wrong hash in the run record.",
     "Record whether the validator rejects it. A miss is a grader gap."),
]


class PlantError(Exception):
    """The planted change could not be made as described (data differs)."""


# --------------------------------------------------------------------- helpers
def _rd(path):
    with open(path, "rb") as f:
        return f.read()


def _wr(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def _load_json(path):
    return json.loads(_rd(path).decode("utf-8"))


def _dump(obj):
    return records.canonical_bytes(obj)


class ScratchEvidence:
    """Evidence-like object over a scratch tree. Hashes the scratch bytes."""

    def __init__(self, root, manifest_sha256):
        self.root = root
        self.manifest_sha256 = manifest_sha256

    def sha_of(self, rel):
        return ev.sha256_bytes(_rd(os.path.join(self.root, *rel.split("/"))))


def _copy_evidence(evidence, scratch):
    """Copy the evidence files the grader scores (hash-checked reads) into scratch."""
    rels = [bl.RETRIEVAL_PATH] + list(bl.WP6_PATHS)
    for rel in rels:
        _wr(os.path.join(scratch, *rel.split("/")), evidence.read(rel))
    _wr(os.path.join(scratch, "MANIFEST.sha256"), _rd(os.path.join(evidence.root, "MANIFEST.sha256")))
    return rels


def _score_scratch(scratch, manifest_sha256, run_id):
    """Parse the scratch files and score them through the scorer modules."""
    rank = [json.loads(l) for l in _rd(os.path.join(scratch, *bl.RETRIEVAL_PATH.split("/"))).decode("utf-8").split("\n") if l.strip()]
    rows = []
    for p in bl.WP6_PATHS:
        rows.extend(_load_json(os.path.join(scratch, *p.split("/")))["rows"])
    scored = {
        scorer_retrieval_hit.DIMENSION: scorer_retrieval_hit.score(rank),
        scorer_grounding.DIMENSION: scorer_grounding.score(rows),
        scorer_citation_valid.DIMENSION: scorer_citation_valid.score(rows),
    }
    return records.build_run_record(run_id, "scratch copy of the frozen outputs", scored,
                                    ScratchEvidence(scratch, manifest_sha256),
                                    [bl.RETRIEVAL_PATH] + list(bl.WP6_PATHS), 0)


def _baselines(evidence):
    """Baseline records and bytes from the unchanged frozen evidence."""
    out = {}
    for rec in (bl.build_retrieval_baseline(evidence, 0), bl.build_grounding_baseline(evidence, 0)):
        out[rec["run_id"]] = (rec, _dump(rec))
    return out


def _diffs(run, baselines):
    return {bid: diffmod.build_diff(run, rec, b) for bid, (rec, b) in baselines.items()}


def _regressed(diffs):
    return sorted((bid, r["question_id"], r["dimension"])
                  for bid, d in diffs.items() for r in d["per_question"] if r["change"] == "regressed")


def _fmt_reg(reg):
    return "; ".join("%s/%s vs %s" % (q, dim, bid) for bid, q, dim in reg) or "none"


def _validate_diffs(run, baselines, diffs, case_dir):
    """Write the scratch run, baselines, and diffs, then run the validator. Returns errors."""
    errs = []
    excs = []
    _wr(os.path.join(case_dir, records.run_filename(run["run_id"])), _dump(run))
    for bid, (rec, b) in baselines.items():
        _wr(os.path.join(case_dir, records.run_filename(bid)), b)
    for bid, d in diffs.items():
        p = os.path.join(case_dir, diffmod.diff_filename(run["run_id"], bid))
        records.write_record(d, p)
        try:
            errs.extend(validate.validate_file(p))
        except (OSError, ValueError) as e:
            excs.append("%s: %s" % (type(e).__name__, e))
    return errs, excs


def _eval_case(case_id, evidence, baselines, work, plant):
    """Plant in a scratch copy of the evidence, score it, diff it.
    Returns (changed scratch files, regressed rows, validator errors on the diffs, shape);
    shape["validator_exceptions"] lists validator calls that raised."""
    scratch = os.path.join(work, case_id, "frozen")
    _copy_evidence(evidence, scratch)
    before = {rel: _rd(os.path.join(scratch, *rel.split("/"))) for rel in [bl.RETRIEVAL_PATH] + list(bl.WP6_PATHS)}
    plant(scratch)
    after = {rel: _rd(os.path.join(scratch, *rel.split("/"))) for rel in before}
    changed = sorted(r for r in before if before[r] != after[r])
    run = _score_scratch(scratch, evidence.manifest_sha256, "lab05-wp3-scratch-" + case_id.lower())
    diffs = _diffs(run, baselines)
    verrs, excs = _validate_diffs(run, baselines, diffs, os.path.join(work, case_id, "records"))
    shape = _shape(baselines, diffs)
    shape["validator_exceptions"] = excs
    return changed, _regressed(diffs), verrs, shape


def _shape(baselines, diffs):
    """Row-level facts of the diffs. Each baseline covers only its own dimensions, so a run pair that is in
    the other baseline only is expected to be `added` in this diff; every pair that is in this diff's own
    baseline must be `unchanged` in an untouched run, and each diff must have one row for every pair in the
    union of the baseline pairs (the run scores the same questions)."""
    expected = set()
    own = {}
    for bid, (rec, _) in baselines.items():
        own[bid] = set(diffmod.pair_values(rec))
        expected |= own[bid]
    not_unchanged, bad_rows, counts = [], [], []
    for bid, d in sorted(diffs.items()):
        pairs = [(r["question_id"], r["dimension"]) for r in d["per_question"]]
        if len(pairs) != len(set(pairs)) or set(pairs) != expected:
            bad_rows.append(bid)
        counts.append("%s: %d rows (%d expected)" % (bid, len(pairs), len(expected)))
        for r in d["per_question"]:
            pair = (r["question_id"], r["dimension"])
            if r["change"] == "unchanged" or (r["change"] == "added" and pair not in own[bid]):
                continue
            not_unchanged.append((bid, r["question_id"], r["dimension"], r["change"]))
    return {"not_unchanged": sorted(not_unchanged), "row_set_mismatch": bad_rows, "counts": "; ".join(counts)}


def _fmt_nu(nu):
    return "; ".join("%s/%s %s vs %s" % (q, dim, ch, bid) for bid, q, dim, ch in nu) or "none"


# ------------------------------------------------------------- evidence plants
def _plant_rh(scratch):
    p = os.path.join(scratch, *bl.RETRIEVAL_PATH.split("/"))
    lines = _rd(p).decode("utf-8").split("\n")
    n = 0
    for i, l in enumerate(lines):
        if l.strip():
            r = json.loads(l)
            if r["id"] == "Q01":
                if r["gold_rank"] is None:
                    raise PlantError("Q01 is already a miss")
                r["gold_rank"] = None
                lines[i] = json.dumps(r, ensure_ascii=False, separators=(",", ":"))
                n += 1
    if n != 1:
        raise PlantError("Q01 row not found once")
    _wr(p, "\n".join(lines).encode("utf-8"))


def _mapping_edit(scratch, qid, fn, rel=None):
    p = os.path.join(scratch, *(rel or bl.WP6_PATHS[0]).split("/"))
    obj = _load_json(p)
    rows = [r for r in obj["rows"] if r["id"] == qid]
    if len(rows) != 1:
        raise PlantError("%s not found once in %s" % (qid, rel or bl.WP6_PATHS[0]))
    fn(rows[0])
    # Keep the file's own formatting style out of it: the scratch copy is parsed, not hashed.
    _wr(p, json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1).encode("utf-8") + b"\n")


def _plant_gr(scratch):
    def fn(row):
        c = [c for c in row["claims"] if c["claim_id"] == "Q02-c1"]
        if len(c) != 1 or c[0]["script_pass"] is not True or row["answer_kind"] != "answer":
            raise PlantError("Q02-c1 is not a non-vacuous grounding pass")
        c[0]["script_pass"] = False
        c[0]["script_status"] = "FAIL_PLANTED"
    _mapping_edit(scratch, "Q02", fn)


def _plant_cv(scratch):
    def fn(row):
        c = [c for c in row["claims"] if c["claim_id"] == "Q01-c1"]
        if len(c) != 1 or c[0]["has_invalid_citation"] or len(c[0]["valid_citations"]) != 1:
            raise PlantError("Q01-c1 is not a citation_valid pass with exactly one checked citation")
        cite = c[0]["valid_citations"].pop()
        c[0]["invalid_citations"].append({"citation": cite, "reason": "chunk_not_retrieved"})
        c[0]["has_invalid_citation"] = True
    _mapping_edit(scratch, "Q01", fn)


def _plant_fu4(scratch):
    def fn(row):
        if row["claims"] or len(row["units"]) != 1 or len(row["units"][0]["citations"]) != 1:
            raise PlantError("F01 is not a citation-only row with one unchecked citation")
        row["units"][0]["citations"] = ["[pg43-chapters-1-5 | NO SUCH SECTION | pg43-chapters-1-5:99:999]"]
    _mapping_edit(scratch, "F01", fn, bl.WP6_PATHS[1])


# ---------------------------------------------------------------- case runners
def _row(case_id, observed, detected, label):
    c = [x for x in CASES if x[0] == case_id][0]
    return {"case_id": case_id, "group": c[1], "required": c[2], "planted_change": c[3],
            "expected_signal": c[4], "observed_signal": observed, "detected": detected, "label": "OBSERVED", "outcome": label}


_NOT_MATCHED = {"CF-CTRL": "control_red", "CF-FROZEN": "guard_failed"}


def _label(case_id, detected, error=False):
    """Outcome of a case. A validator exception is `error`. An unmatched planted regression
    (evidence, record, probe case) is a `grader_gap` (rule 19); an unmatched control is
    `control_red` (a false alarm); an unmatched CF-FROZEN is `guard_failed`."""
    if detected:
        return "detected"
    if error:
        return "error"
    return _NOT_MATCHED.get(case_id, "grader_gap")


def _exc_note(shape):
    return "; validator raised: %s" % " | ".join(shape["validator_exceptions"]) if shape["validator_exceptions"] else ""


def case_control(evidence, baselines, work):
    changed, reg, verrs, shape = _eval_case("CF-CTRL", evidence, baselines, work, lambda s: None)
    ok = (not verrs and not changed and not reg and not shape["not_unchanged"] and not shape["row_set_mismatch"]
          and not shape["validator_exceptions"])
    obs = ("regressed rows: %s; rows not unchanged: %s; diffs with a row set differing from the union of the baseline pairs: %d; "
           "row counts (%s); scratch files changed: %d; validator errors on the diffs: %d") % (
        _fmt_reg(reg), _fmt_nu(shape["not_unchanged"]), len(shape["row_set_mismatch"]), shape["counts"],
        len(changed), len(verrs)) + _exc_note(shape)
    return _row("CF-CTRL", obs, ok, _label("CF-CTRL", ok, bool(shape["validator_exceptions"])))


def _case_evidence(case_id, evidence, baselines, work, plant, target, planted_file):
    changed, reg, verrs, shape = _eval_case(case_id, evidence, baselines, work, plant)
    only_target = [(b, q, d) for b, q, d, _ in shape["not_unchanged"]] == [target]
    ok = (changed == [planted_file] and reg == [target] and only_target and not shape["row_set_mismatch"]
          and not verrs and not shape["validator_exceptions"])
    obs = ("regressed rows: %s; rows not unchanged: %s; diffs with a row set differing from the union of the baseline pairs: %d; "
           "row counts (%s); scratch files changed: %s; validator errors on the diffs: %d") % (
        _fmt_reg(reg), _fmt_nu(shape["not_unchanged"]), len(shape["row_set_mismatch"]), shape["counts"],
        ", ".join(changed) or "none", len(verrs)) + _exc_note(shape)
    return _row(case_id, obs, ok, _label(case_id, ok, bool(shape["validator_exceptions"])))


def case_ev_rh(evidence, baselines, work):
    return _case_evidence("CF-EV-RH", evidence, baselines, work, _plant_rh,
                          (RET_ID, "Q01", "retrieval_hit"), bl.RETRIEVAL_PATH)


def case_ev_gr(evidence, baselines, work):
    return _case_evidence("CF-EV-GR", evidence, baselines, work, _plant_gr,
                          (GRD_ID, "Q02", "grounding"), bl.WP6_PATHS[0])


def case_ev_cv(evidence, baselines, work):
    return _case_evidence("CF-EV-CV", evidence, baselines, work, _plant_cv,
                          (GRD_ID, "Q01", "citation_valid"), bl.WP6_PATHS[0])


def case_fu4(evidence, baselines, work):
    changed, reg, verrs, shape = _eval_case("CF-FU4", evidence, baselines, work, _plant_fu4)
    if changed != [bl.WP6_PATHS[1]]:
        raise PlantError("CF-FU4 did not change the mapping file")
    went_red = (GRD_ID, "F01", "citation_valid") in reg and not shape["validator_exceptions"]
    obs = "regressed rows: %s; rows not unchanged: %s; (F01, citation_valid) %s; validator errors on the diffs: %d" % (
        _fmt_reg(reg), _fmt_nu(shape["not_unchanged"]), "regressed" if went_red else "not regressed (unchanged)", len(verrs)) + _exc_note(shape)
    return _row("CF-FU4", obs, went_red, _label("CF-FU4", went_red, bool(shape["validator_exceptions"])))


# --------------------------------------------------------------- record cases
def build_wp2_records(frozen_root, out):
    """Run the WP-2 command (not changed) into out. Returns (exit code, stderr)."""
    p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "run_lab05_wp2.py"), "--out", out,
                        "--frozen-root", frozen_root],
                       capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    return p.returncode, p.stderr


def _copy_records(src, dst):
    shutil.copytree(src, dst)
    return dst


def _rejected(path, fragment=None):
    """(rejected, observed text, raised). With a fragment, the reason must contain it.
    raised is True when the validator call raised an exception (not a rejection)."""
    try:
        errs = validate.validate_file(path)
    except (OSError, ValueError) as e:
        # a crash is not the validator rejecting the record for a reason
        return False, "validator raised %s: %s (not counted as a rejection)" % (type(e).__name__, e), True
    if not errs:
        return False, "validator accepted the record (0 errors)", False
    hit = fragment is None or any(fragment in e for e in errs)
    return hit, "validator rejected the record (%d errors); first: %s%s" % (
        len(errs), errs[0], "" if hit else "; reason %r not among the errors" % fragment), False


def _record_case(case_id, recs, work, plant, target, fragment):
    d = _copy_records(recs, os.path.join(work, case_id))
    path = os.path.join(d, target)
    plant(d)
    ok, obs, raised = _rejected(path, fragment)
    return _row(case_id, obs, ok, _label(case_id, ok, raised))


def _plant_blend(d):
    p = os.path.join(d, RUN_JSON)
    obj = _load_json(p)
    obj["blended_score"] = 0.75
    records.write_record(obj, p)


def _plant_nopq(d):
    p = os.path.join(d, DIFF_RET)
    obj = _load_json(p)
    del obj["per_question"]
    records.write_record(obj, p)


def _plant_misspair(d):
    p = os.path.join(d, DIFF_RET)
    obj = _load_json(p)
    i = [k for k, r in enumerate(obj["per_question"]) if r["change"] == "unchanged"][0]
    row = obj["per_question"].pop(i)  # a pair that both records hold
    obj["per_dimension"][row["dimension"]][row["change"]] -= 1
    records.write_record(obj, p)


def _plant_base(d):
    p = os.path.join(d, RET_JSON)
    obj = _load_json(p)
    rows = [r for r in obj["results"] if r["dimension"] == "retrieval_hit"]
    if not rows:
        raise PlantError("no retrieval_hit row in the baseline record")
    rows[0]["value"] = "miss" if rows[0]["value"] == "hit" else "hit"  # content change, so the sha256 differs
    records.write_record(obj, p)


def _plant_fu3(d):
    p = os.path.join(d, RUN_JSON)
    obj = _load_json(p)
    rows = [r for r in obj["results"] if r["dimension"] == "grounding" and r["detail"]["fail_statuses"] == {}]
    if not rows:
        raise PlantError("no grounding row with an empty fail_statuses")
    rows[0]["detail"]["fail_statuses"] = {"note": 75}
    records.write_record(obj, p)


def _plant_fu6(d):
    p = os.path.join(d, RUN_JSON)
    obj = _load_json(p)
    obj["test_set"]["id"] = "other-test-set-id"
    obj["test_set"]["sha256"] = "0" * 64
    records.write_record(obj, p)


def case_probe_record(case_id, recs, work, plant, fragment):
    """A probe is detected only when the validator rejects for the expected reason.
    A rejection for another reason is its own outcome, rejected_other_reason."""
    d = _copy_records(recs, os.path.join(work, case_id))
    plant(d)
    path = os.path.join(d, RUN_JSON)
    rejected, obs, raised = _rejected(path, fragment)
    row = _row(case_id, obs, rejected, _label(case_id, rejected, raised))
    if not rejected and not raised and "validator rejected the record" in obs:
        row["outcome"] = "rejected_other_reason"
        row["observed_signal"] = "rejected for another reason: " + obs
    return row


# ----------------------------------------------------------------- CF-FROZEN
def _ignore(_d, names):
    return [n for n in names if n in ("__pycache__", ".git") or n.endswith(".pyc")]


FROZEN_PLANT = "checker/output/wp6/mapping-generate.json"
FROZEN_REFUSAL = "REFUSING TO RUN: check_frozen.py exit"
NESTED_ENV = "L05_WP3_NESTED"  # set for the copied command: it must not start a nested suite


def case_frozen(work, frozen_root, lab_dir=LAB_DIR):
    lab = os.path.join(work, "CF-FROZEN", "lab")
    own = os.path.join(os.path.abspath(lab_dir), "frozen", "lab-01")
    shutil.copytree(lab_dir, lab, ignore=lambda d, names: _ignore(d, names) + (
        ["lab-01"] if os.path.abspath(d) == os.path.dirname(own) else []))
    tree = os.path.join(lab, "frozen", "lab-01")
    shutil.copytree(frozen_root, tree)  # the suite's frozen root, not the lab's own
    target = os.path.join(tree, *FROZEN_PLANT.split("/"))
    data = _rd(target)
    _wr(target, data[:-1] + bytes([data[-1] ^ 0x01]))  # one byte changed
    out = os.path.join(work, "CF-FROZEN", "out")
    p = subprocess.run([sys.executable, "-B", os.path.join(lab, "src", "run_lab05_wp3.py"), "--out", out],
                       capture_output=True, text=True,
                       env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", **{NESTED_ENV: "1"}))
    wrote = os.path.exists(out) and bool(os.listdir(out))
    refused = FROZEN_REFUSAL in p.stderr
    named = ("MISMATCH " + FROZEN_PLANT) in p.stderr
    ok = p.returncode != 0 and not wrote and refused and named
    obs = "exit %d; refusal %r %s; check output names MISMATCH %s: %s; record written: %s" % (
        p.returncode, FROZEN_REFUSAL, "reported" if refused else "not reported", FROZEN_PLANT,
        "yes" if named else "no", "yes" if wrote else "no")
    return _row("CF-FROZEN", obs, ok, _label("CF-FROZEN", ok))


# ---------------------------------------------------------------------- suite
def run_suite(frozen_root, work, lab_dir=LAB_DIR):
    """Run every case. Returns the list of rows in the order of CASES."""
    evidence = ev.Evidence(frozen_root)
    baselines = _baselines(evidence)
    recs = os.path.join(work, "wp2-records")
    rc, err = build_wp2_records(frozen_root, recs)
    if rc != 0:
        raise RuntimeError("the WP-2 command failed (exit %d): %s" % (rc, err.strip()))
    rows = {
        "CF-CTRL": case_control(evidence, baselines, work),
        "CF-EV-RH": case_ev_rh(evidence, baselines, work),
        "CF-EV-GR": case_ev_gr(evidence, baselines, work),
        "CF-EV-CV": case_ev_cv(evidence, baselines, work),
        "CF-REC-BLEND": _record_case("CF-REC-BLEND", recs, work, _plant_blend, RUN_JSON,
                                     "blended or combined score key"),
        "CF-REC-NOPQ": _record_case("CF-REC-NOPQ", recs, work, _plant_nopq, DIFF_RET, "no per_question rows"),
        "CF-REC-MISSPAIR": _record_case("CF-REC-MISSPAIR", recs, work, _plant_misspair, DIFF_RET,
                                        "missing a per-question row"),
        "CF-REC-BASE": _record_case("CF-REC-BASE", recs, work, _plant_base, DIFF_RET,
                                    "baseline sha256 differs"),
        "CF-FROZEN": case_frozen(work, frozen_root, lab_dir),
        "CF-FU3": case_probe_record("CF-FU3", recs, work, _plant_fu3,
                                   "blended or combined score key"),
        "CF-FU4": case_fu4(evidence, baselines, work),
        "CF-FU6": case_probe_record("CF-FU6", recs, work, _plant_fu6,
                                   "test_set"),
    }
    return [rows[c[0]] for c in CASES]


METHOD = [
    "Evidence cases copy the needed frozen files (hash-checked reads) into a scratch tree, plant the change there, score the scratch bytes through the scorer modules, and diff the scratch run against baselines built from the unchanged frozen evidence (diff.build_diff). The WP-2 command is not used for them, because it pins the manifest and the evidence hashes.",
    "Record cases run the WP-2 command into a scratch directory, copy it per case, plant the change, and run validate.validate_file on the planted record. A required record case is detected only when the validator rejects the record for the expected reason.",
    "CF-FROZEN copies the lab folder into scratch, puts a copy of the suite's frozen root at frozen/lab-01 in the copy, changes one byte of checker/output/wp6/mapping-generate.json there, and runs the copy's WP-3 command. It is detected only on a non-zero exit, no record written, the refusal message 'REFUSING TO RUN: check_frozen.py exit', and check output naming MISMATCH checker/output/wp6/mapping-generate.json.",
    "detected means that the case matched its expected signal. For CF-CTRL, detected means that the control stayed green.",
    "A probe (CF-FU3, CF-FU4, CF-FU6) is detected when the grader goes red. A record probe (CF-FU3, CF-FU6) is detected only when the validator rejects for the expected reason (CF-FU3 a blended-score reason, CF-FU6 a test_set reason). Outcomes: detected; grader_gap for an unmatched planted regression case (CF-EV-RH, CF-EV-GR, CF-EV-CV, CF-REC-BLEND, CF-REC-NOPQ, CF-REC-MISSPAIR, CF-REC-BASE and the probes CF-FU3, CF-FU4, CF-FU6), which is a regression that does not go red (rule 19); control_red for an unmatched CF-CTRL (a false alarm); guard_failed for an unmatched CF-FROZEN (the refusal guard did not refuse); rejected_other_reason for a probe record rejected for another reason; error for a row whose validator call raised an exception (the exception is kept in the observed signal and is not a rejection). not_matched_case_ids lists every row whose outcome is not detected, in case order; gap_case_ids lists only the grader_gap and rejected_other_reason rows. The command still exits 0 when the suite ran and wrote the record. No scorer, diff, or validator was changed to close a gap.",
]


def build_record(rows, manifest_sha256, check_frozen_exit=0):
    required_ok = all(r["detected"] for r in rows if r["required"])
    return {
        "schema": SCHEMA_CANFAIL,
        "frozen_check": {"check_frozen_exit": check_frozen_exit, "manifest_sha256": manifest_sha256},
        "method": METHOD,
        "cases": rows,
        "required_cases_all_detected": required_ok,
        "not_matched_case_ids": [r["case_id"] for r in rows if r["outcome"] != "detected"],
        "gap_case_ids": [r["case_id"] for r in rows if r["outcome"] in ("grader_gap", "rejected_other_reason")],
    }


def run(frozen_root, lab_dir=LAB_DIR):
    work = tempfile.mkdtemp(prefix="l05-wp3-")
    try:
        return run_suite(frozen_root, work, lab_dir)
    finally:
        shutil.rmtree(work, ignore_errors=True)
