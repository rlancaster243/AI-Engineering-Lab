#!/usr/bin/env python3
"""Compare layout adapter results against fixtures/layouts/ground-truth.json.

Reports exact match counts per layout and field, route counts, mismatches,
wrong values routed to pass, and baseline unchanged extractor.py route counts.
Sets no bar, floor, or threshold.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys

LAB_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = LAB_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import extractor  # noqa: E402
import fake_ocr  # noqa: E402
import router  # noqa: E402
import validator  # noqa: E402

DEFAULT_RESULT = LAB_ROOT / "outputs" / "layouts-result.json"
DEFAULT_GT = LAB_ROOT / "fixtures" / "layouts" / "ground-truth.json"
DEFAULT_MANIFEST = LAB_ROOT / "fixtures" / "layouts" / "manifest.json"
REGISTRY_PATH = LAB_ROOT / "corpus" / "vendor-registry.json"
DATE_RANGE_PATH = LAB_ROOT / "corpus" / "date-range.json"

RECORD_FIELDS = (
    "invoice_id",
    "vendor_id",
    "vendor_name",
    "invoice_date",
    "currency",
    "line_items",
    "subtotal",
    "tax",
    "total",
)
ROUTES = ("pass", "fail", "human-review")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _expected_layout_id(gt_layout: str) -> str:
    return "unknown" if gt_layout == "UNK" else gt_layout


def _check_manifest(manifest_path: Path, gt_path: Path, base_root: Path) -> list[str]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    files = manifest.get("files")
    if not isinstance(files, dict):
        return ["manifest 'files' must be an object"]
    errors: list[str] = []
    for rel_path, expected_hash in sorted(files.items()):
        target = base_root / rel_path
        if rel_path == "fixtures/layouts/ground-truth.json":
            target = gt_path
        if not target.is_file():
            errors.append(f"manifest missing file: {rel_path}")
            continue
        actual_hash = _sha256_file(target)
        if actual_hash != expected_hash:
            errors.append(
                f"manifest sha256 mismatch for {rel_path}: expected {expected_hash}, got {actual_hash}"
            )
    if "fixtures/layouts/ground-truth.json" not in files:
        errors.append("manifest missing entry for fixtures/layouts/ground-truth.json")

    layouts_dir = base_root / "fixtures" / "layouts"
    if layouts_dir.is_dir():
        disk_txt = {f"fixtures/layouts/{p.name}" for p in layouts_dir.glob("*.txt")}
    else:
        disk_txt = set()
    manifest_txt = {
        rel for rel in files if rel.startswith("fixtures/layouts/") and rel.endswith(".txt")
    }
    for extra in sorted(disk_txt - manifest_txt):
        errors.append(f"unlisted fixture file not in manifest: {extra}")
    for missing_disk in sorted(manifest_txt - disk_txt):
        errors.append(f"manifest fixture entry missing on disk: {missing_disk}")

    if gt_path.is_file():
        gt_data = json.loads(gt_path.read_text(encoding="utf-8"))
        for entry in gt_data.get("fixtures", []):
            gt_file = entry.get("file") if isinstance(entry, dict) else None
            if gt_file and gt_file not in files:
                errors.append(f"ground truth file not in manifest: {gt_file}")
    return errors


def _new_bucket() -> dict:
    return {
        "n": 0,
        "layout_match": 0,
        "field_matches": {f: 0 for f in RECORD_FIELDS},
        "route_counts": {r: 0 for r in ROUTES},
        "route_match": 0,
        "baseline_routes": {r: 0 for r in ROUTES},
    }


def _infer_base_root(manifest_path: Path) -> Path:
    resolved = manifest_path.resolve()
    if resolved.parent.name == "layouts" and resolved.parent.parent.name == "fixtures":
        return resolved.parent.parent.parent
    return LAB_ROOT


def compare_layouts(
    result_path: Path,
    gt_path: Path,
    manifest_path: Path,
    strict_exit: bool = False,
    out_path: Path | None = None,
) -> int:
    try:
        base_root = _infer_base_root(manifest_path)
        manifest_errors = _check_manifest(manifest_path, gt_path, base_root)
        if manifest_errors:
            for err in manifest_errors:
                print(f"MANIFEST ERROR: {err}")
            return 1
        result_data = json.loads(result_path.read_text(encoding="utf-8"))
        gt_data = json.loads(gt_path.read_text(encoding="utf-8"))
        registry = validator.load_registry(REGISTRY_PATH)
        date_range = validator.load_date_range(DATE_RANGE_PATH)
    except Exception as exc:
        print(f"INPUT ERROR: {exc}", file=sys.stderr)
        return 1

    res_by_id: dict[str, dict] = {}
    mismatches: list[dict] = []
    for entry in result_data.get("fixtures", []):
        fid = entry["fixture_id"]
        if fid in res_by_id:
            mismatches.append(
                {
                    "fixture_id": fid,
                    "field": "fixture",
                    "expected": "unique",
                    "actual": "duplicate",
                }
            )
        else:
            res_by_id[fid] = entry

    gt_fixtures = gt_data.get("fixtures", [])
    if not isinstance(gt_fixtures, list) or not gt_fixtures:
        print("INPUT ERROR: ground truth 'fixtures' must be a non-empty list", file=sys.stderr)
        return 1

    by_layout: dict[str, dict] = {}
    totals = _new_bucket()
    wrong_to_pass: list[str] = []

    for gt_entry in gt_fixtures:
        fid = gt_entry["fixture_id"]
        layout = gt_entry["layout"]
        bucket = by_layout.setdefault(layout, _new_bucket())
        bucket["n"] += 1
        totals["n"] += 1

        # Baseline: unchanged src/extractor.py on the same fixture text
        fixture_path = base_root / gt_entry["file"]
        raw_text = fake_ocr.fake_ocr(fixture_path)
        base_rec = extractor.extract(raw_text, None)
        base_findings = validator.validate_record(base_rec, registry, date_range)
        base_route = router.route_record(base_rec, base_findings)["route"]
        bucket["baseline_routes"][base_route] = bucket["baseline_routes"].get(base_route, 0) + 1
        totals["baseline_routes"][base_route] = totals["baseline_routes"].get(base_route, 0) + 1

        res_entry = res_by_id.get(fid)
        if res_entry is None:
            mismatches.append({"fixture_id": fid, "field": "fixture", "expected": "present", "actual": "missing"})
            continue

        expected_lid = _expected_layout_id(layout)
        actual_lid = res_entry.get("layout")
        if actual_lid == expected_lid:
            bucket["layout_match"] += 1
            totals["layout_match"] += 1
        else:
            mismatches.append({"fixture_id": fid, "field": "layout", "expected": expected_lid, "actual": actual_lid})

        gt_rec = gt_entry["record"]
        act_rec = res_entry.get("record") or {}
        record_diff = False
        for field in RECORD_FIELDS:
            exp_val = gt_rec.get(field)
            act_val = act_rec.get(field)
            if act_val == exp_val:
                bucket["field_matches"][field] += 1
                totals["field_matches"][field] += 1
            else:
                record_diff = True
                if layout != "UNK":
                    mismatches.append({"fixture_id": fid, "field": field, "expected": exp_val, "actual": act_val})

        act_route = res_entry.get("route")
        exp_route = gt_entry["expected_route"]
        if act_route in bucket["route_counts"]:
            bucket["route_counts"][act_route] += 1
            totals["route_counts"][act_route] += 1
        if act_route == exp_route:
            bucket["route_match"] += 1
            totals["route_match"] += 1
        else:
            mismatches.append({"fixture_id": fid, "field": "route", "expected": exp_route, "actual": act_route})

        if layout == "UNK" and act_route == "pass" and act_route == exp_route:
            mismatches.append({"fixture_id": fid, "field": "route", "expected": "not pass", "actual": act_route})

        if act_route == "pass" and record_diff:
            wrong_to_pass.append(fid)

    gt_ids = {entry["fixture_id"] for entry in gt_fixtures}
    for fid in sorted(res_by_id):
        if fid not in gt_ids:
            mismatches.append({"fixture_id": fid, "field": "fixture", "expected": "absent", "actual": "extra"})

    def _fmt_bucket(label: str, b: dict) -> list[str]:
        n = b["n"]
        f_parts = [f"{f}={b['field_matches'][f]} of {n}" for f in RECORD_FIELDS]
        rc = b["route_counts"]
        br = b["baseline_routes"]
        return [
            f"[{label}] n={n} layout={b['layout_match']} of {n}",
            "  fields: " + ", ".join(f_parts),
            f"  routes: pass={rc['pass']} fail={rc['fail']} human-review={rc['human-review']} (match={b['route_match']} of {n})",
            f"  baseline extractor: pass={br['pass']} fail={br['fail']} human-review={br['human-review']}",
        ]

    lines = ["Lab 03 L03-LAYOUTS comparison (counts only; no bar)"]
    for layout in sorted(by_layout):
        lines.extend(_fmt_bucket(layout, by_layout[layout]))
    lines.extend(_fmt_bucket("TOTAL", totals))
    lines.append(f"mismatches: {len(mismatches)}")
    for mm in mismatches:
        lines.append(
            f"  MISMATCH {mm['fixture_id']} {mm['field']}: expected={mm['expected']!r} actual={mm['actual']!r}"
        )
    if wrong_to_pass:
        for fid in wrong_to_pass:
            lines.append(f"  wrong value routed to pass: {fid}")
    else:
        lines.append("wrong value routed to pass: 0")

    print("\n".join(lines))

    if out_path is not None:
        report = {
            "schema_version": "1",
            "packet": "L03-LAYOUTS",
            "by_layout": by_layout,
            "totals": totals,
            "mismatches": mismatches,
            "wrong_value_routed_to_pass": wrong_to_pass,
            "bar": None,
            "routing_threshold": None,
        }
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if strict_exit and mismatches:
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare layout results against layout ground truth.")
    parser.add_argument("--result", type=Path, default=DEFAULT_RESULT)
    parser.add_argument("--layout-ground-truth", type=Path, default=DEFAULT_GT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    return compare_layouts(
        result_path=args.result,
        gt_path=args.layout_ground_truth,
        manifest_path=args.manifest,
        strict_exit=args.strict_exit,
        out_path=args.out,
    )


if __name__ == "__main__":
    raise SystemExit(main())
