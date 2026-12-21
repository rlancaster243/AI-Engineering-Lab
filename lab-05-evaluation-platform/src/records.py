"""l05-run/1 run record writer. One row per (question, dimension). No blended score."""
import hashlib
import json
import os

import dimensions
from evidence import sha256_bytes

SCHEMA_RUN = "l05-run/1"


def canonical_bytes(obj):
    """UTF-8 JSON, sorted keys, 2-space indent, trailing newline."""
    return (json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def sort_results(rows):
    return sorted(rows, key=lambda r: (r["dimension"], r["question_id"]))


def count_results(results):
    """Per-dimension counts keyed by the dimension's declared values, plus n."""
    out = {}
    for dim in sorted({r["dimension"] for r in results}):
        c = {v: 0 for v in dimensions.values(dim)}
        n = 0
        for r in results:
            if r["dimension"] == dim:
                c[r["value"]] += 1
                n += 1
        c["n"] = n
        out[dim] = c
    return out


def scorer_entry(module):
    path = module.__file__
    if path.endswith(".pyc"):
        raise RuntimeError("scorer source path expected")
    with open(path, "rb") as f:
        code = f.read()
    return {"dimension": module.DIMENSION, "scorer": module.SCORER, "version": module.VERSION,
            "code_sha256": sha256_bytes(code), "kind": module.KIND}


def test_set_block(results):
    # test_set.id names a family of sets (the question ids in the evidence a record
    # covers); test_set.sha256 pins the actual set. Records share the id, not the sha256.
    pairs = sorted({(r["question_id"], r["subset"]) for r in results})
    text = "".join("%s\t%s\n" % p for p in pairs)
    return {
        "id": "lab01-frozen-evidence-question-ids",
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "golden_sha256": None,
        "regression_only": True,
    }


def build_run_record(run_id, subject_label, scored, evidence, evidence_paths, check_frozen_exit):
    """scored: {dimension: [result rows]}. evidence_paths: frozen-relative paths read."""
    results = sort_results([r for dim in sorted(scored) for r in scored[dim]])
    return {
        "schema": SCHEMA_RUN,
        "run_id": run_id,
        "scorer_set": [scorer_entry(dimensions.DIMENSIONS[d]) for d in sorted(scored)],
        "evidence": {"manifest_sha256": evidence.manifest_sha256, "check_frozen_exit": check_frozen_exit},
        "test_set": test_set_block(results),
        "subject": {
            "label": subject_label,
            "evidence_paths": sorted(evidence_paths),
            "evidence_sha256": {p: evidence.sha_of(p) for p in sorted(evidence_paths)},
        },
        "results": results,
        "per_dimension_counts": count_results(results),
    }


def write_record(obj, path):
    data = canonical_bytes(obj)
    with open(path, "wb") as f:
        f.write(data)
    return sha256_bytes(data)


def run_filename(run_id):
    return "run-%s.json" % run_id
