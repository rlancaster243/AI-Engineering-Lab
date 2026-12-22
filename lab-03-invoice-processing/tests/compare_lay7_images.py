#!/usr/bin/env python3
"""Compare Lab 03 LAY-7 real Gemini OCR results against fake_ocr and ground truth.

Only this script reads ``tests/ground-truth.json`` for LAY-7. Sets no bar,
floor, threshold, or routing threshold. Exits 0 when comparison runs and 2 on
input or integrity errors.
"""

import argparse
import json
from pathlib import Path
import sys

TESTS_DIR = Path(__file__).resolve().parent
SRC_DIR = TESTS_DIR.parent / "src"
for _p in (str(TESTS_DIR), str(SRC_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from compare_scope_b_ocr import (
    COMPARE_FIELDS,
    DEFAULT_LAB_ROOT,
    InputError,
    ROUTES,
    _deep_equal,
    _display_path,
    _index,
    _load_json_with_hash,
    _normalize_transcript,
    _sha256_bytes,
    _str_list,
    _strict_bytes_lf,
    wilson_95,
)
from extractor import extract
from fake_ocr import fake_ocr
from gemini_client import ledger_summary as gemini_ledger_summary
from router import route_record
from run_scope_b_ocr import _load_reference_files
from validator import validate_record

EXPECTED_VARIANTS = ("rotated", "low_contrast", "light_noise")
EXPECTED_INVOICES = 32
EXPECTED_IMAGES = 96
FAKE_OCR_LIMIT = (
    "fake_ocr reads clean plain text (corpus/invoices/INV-xxx.txt), not rendered "
    "images, and cannot measure image degradation."
)
LIMITS = [
    FAKE_OCR_LIMIT,
    "96 synthetically degraded PNGs (32 invoices x rotated/low_contrast/light_noise) in one fixed layout",
    "single model run; no comparator model",
    "no bar, floor, threshold, or routing threshold is set",
]


def _rate_block(count: int, total: int) -> dict:
    return {
        "count": count,
        "total": total,
        "rate": round(count / total, 6) if total else None,
        "wilson_95": wilson_95(count, total),
    }


def _read_bytes(path: Path, label: str) -> bytes:
    try:
        return path.read_bytes()
    except OSError as exc:
        raise InputError(f"cannot read {label} {path}: {exc}") from exc


def _resolve_ocr_path(lab_root: Path, run_dir: Path, item: dict, image_id: str) -> Path:
    ocr_file = item.get("ocr_text_file")
    if isinstance(ocr_file, str) and ocr_file:
        cand = Path(ocr_file)
        if cand.is_absolute():
            return cand
        under_lab = lab_root / cand
        if under_lab.is_file():
            return under_lab
    return run_dir / "ocr" / f"{image_id}.txt"


def _evaluate_arm_fake(
    lab_root: Path,
    gt_by_id: dict[str, dict],
    corpus_by_inv: dict[str, tuple[bytes, str]],
    registry: dict,
    date_range: tuple,
) -> dict:
    transcript_exact = 0
    all_fields_match = 0
    route_counts = {r: 0 for r in ROUTES}
    wrong_route_ids: list[str] = []
    mismatch_ids: list[str] = []
    invoice_ids = sorted(corpus_by_inv)

    for inv_id in invoice_ids:
        corpus_raw, corpus_text = corpus_by_inv[inv_id]
        gt = gt_by_id[inv_id]
        exp_val = gt.get("expected_validation")
        exp_failures = _str_list(gt.get("expected_failures", []))
        if exp_val not in ("pass", "fail") or exp_failures is None:
            raise InputError(f"ground-truth invoice {inv_id} has invalid expected labels")

        text = fake_ocr(lab_root / "corpus" / "invoices" / f"{inv_id}.txt")
        rec = extract(text, inv_id)
        findings = validate_record(rec, registry, date_range)
        routed = route_record(rec, findings)
        route = routed.get("route")
        failures = _str_list(routed.get("failures"))
        if route in route_counts:
            route_counts[route] += 1

        t_ok = _normalize_transcript(text) == _normalize_transcript(corpus_text)
        f_ok = all(_deep_equal(rec.get(f), gt.get(f)) for f in COMPARE_FIELDS)
        r_ok = route == exp_val
        fl_ok = failures is not None and sorted(failures) == sorted(exp_failures)
        transcript_exact += int(t_ok)
        all_fields_match += int(f_ok)
        if not r_ok:
            wrong_route_ids.append(inv_id)
        if not (t_ok and f_ok and r_ok and fl_ok):
            mismatch_ids.append(inv_id)

    n = len(invoice_ids)
    return {
        "adapter": "src/fake_ocr.py",
        "invoices": n,
        "transcript_exact": _rate_block(transcript_exact, n),
        "all_fields_match": _rate_block(all_fields_match, n),
        "routing": {
            "counts": route_counts,
            "wrong_route": len(wrong_route_ids),
            "wrong_route_ids": wrong_route_ids,
        },
        "mismatch_ids": mismatch_ids,
        "limit": FAKE_OCR_LIMIT,
    }


def _aggregate_rows(rows: list[dict]) -> dict:
    n = len(rows)
    t_exact = sum(1 for r in rows if r["transcript_exact"])
    t_strict = sum(1 for r in rows if r["transcript_strict_equal"])
    f_ok = sum(1 for r in rows if r["all_fields_match"])
    route_counts = {rt: sum(1 for r in rows if r["route"] == rt) for rt in ROUTES}
    wrong_route_ids = [r["image_id"] for r in rows if not r["route_correct"]]
    mismatch_ids = [r["image_id"] for r in rows if r["is_mismatch"]]
    t_mismatch_ids = [r["image_id"] for r in rows if not r["transcript_exact"]]
    return {
        "images": n,
        "transcript_exact": _rate_block(t_exact, n),
        "transcript_strict_equal": _rate_block(t_strict, n),
        "all_fields_match": _rate_block(f_ok, n),
        "routing": {
            "counts": route_counts,
            "wrong_route": len(wrong_route_ids),
            "wrong_route_image_ids": wrong_route_ids,
        },
        "wrong_route_image_ids": wrong_route_ids,
        "mismatch_image_ids": mismatch_ids,
        "transcript_mismatch_image_ids": t_mismatch_ids,
    }


def compare(lab_root: Path, run_dir: Path, ledger_path: Path) -> dict:
    manifest_path = lab_root / "fixtures" / "lay7-manifest.json"
    result_path = run_dir / "lay7-result.json"
    gt_path = lab_root / "tests" / "ground-truth.json"

    manifest, manifest_sha = _load_json_with_hash(manifest_path)
    result, result_sha = _load_json_with_hash(result_path)
    gt_obj, gt_sha = _load_json_with_hash(gt_path)
    if not isinstance(manifest, dict) or not isinstance(manifest.get("images"), list):
        raise InputError(f"invalid manifest structure in {manifest_path}")
    if not isinstance(result, dict) or not isinstance(result.get("items"), list):
        raise InputError(f"invalid result structure in {result_path}")
    if result.get("image_set") != "lay7":
        raise InputError(f"result 'image_set' must be 'lay7', got {result.get('image_set')!r}")
    if not isinstance(gt_obj, dict) or not isinstance(gt_obj.get("invoices"), list):
        raise InputError(f"invalid ground-truth structure in {gt_path}")

    man_by_id = _index(manifest["images"], "image_id", "lay7 manifest images")
    res_by_id = _index(result["items"], "image_id", "lay7 result items")
    gt_by_id = _index(gt_obj["invoices"], "invoice_id", "ground-truth invoices")
    if len(man_by_id) != EXPECTED_IMAGES:
        raise InputError(f"expected {EXPECTED_IMAGES} manifest images, got {len(man_by_id)}")

    missing_res = sorted(set(man_by_id) - set(res_by_id))
    if missing_res:
        raise InputError(f"missing {len(missing_res)} result items: {', '.join(missing_res[:5])}")
    extra_res = sorted(set(res_by_id) - set(man_by_id))
    if extra_res:
        raise InputError(f"unexpected {len(extra_res)} extra result items: {', '.join(extra_res[:5])}")

    sha_mismatches = [
        img_id for img_id, m in man_by_id.items()
        if res_by_id[img_id].get("image_sha256") != m.get("image_sha256")
    ]
    if sha_mismatches:
        raise InputError(f"image_sha256 mismatch for: {', '.join(sha_mismatches)}")

    ledger_sha = _sha256_bytes(_read_bytes(ledger_path, "ledger"))
    try:
        ledger_sum = gemini_ledger_summary(ledger_path)
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot summarize ledger {ledger_path}: {exc}") from exc

    try:
        registry, date_range = _load_reference_files(lab_root / "corpus")
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise InputError(f"cannot load validator reference files: {exc}") from exc

    corpus_by_inv: dict[str, tuple[bytes, str]] = {}
    for m in man_by_id.values():
        inv_id = m["invoice_id"]
        if inv_id in corpus_by_inv:
            continue
        if inv_id not in gt_by_id:
            raise InputError(f"invoice {inv_id} missing from ground truth")
        raw = _read_bytes(lab_root / m.get("text_file", f"corpus/invoices/{inv_id}.txt"), f"corpus {inv_id}")
        try:
            corpus_by_inv[inv_id] = (raw, raw.decode("utf-8"))
        except UnicodeDecodeError as exc:
            raise InputError(f"invalid UTF-8 in corpus {inv_id}: {exc}") from exc
    if len(corpus_by_inv) != EXPECTED_INVOICES:
        raise InputError(f"expected {EXPECTED_INVOICES} unique invoices, got {len(corpus_by_inv)}")

    fake_arm = _evaluate_arm_fake(lab_root, gt_by_id, corpus_by_inv, registry, date_range)

    image_sha_map: dict[str, str] = {}
    ocr_sha_map: dict[str, str | None] = {}
    ocr_sha_verified = 0
    reextract_verified = 0
    rows: list[dict] = []
    for img_id in sorted(man_by_id):
        m = man_by_id[img_id]
        item = res_by_id[img_id]
        inv_id = m["invoice_id"]
        variant = m.get("variant")
        corpus_raw, corpus_text = corpus_by_inv[inv_id]
        gt = gt_by_id[inv_id]
        exp_val = gt["expected_validation"]
        exp_failures = _str_list(gt.get("expected_failures", [])) or []

        image_sha_map[img_id] = m["image_sha256"]
        ocr_path = _resolve_ocr_path(lab_root, run_dir, item, img_id)
        ocr_raw: bytes | None = None
        ocr_text: str | None = None
        ocr_status = item.get("ocr_status")
        if ocr_path.is_file():
            ocr_raw = _read_bytes(ocr_path, f"OCR text {img_id}")
            try:
                ocr_text = ocr_raw.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise InputError(f"invalid UTF-8 in OCR text {ocr_path}: {exc}") from exc
            actual_ocr_sha = _sha256_bytes(ocr_raw)
            ocr_sha_map[img_id] = actual_ocr_sha
            if ocr_status == "ok":
                recorded_ocr_sha = item.get("ocr_text_sha256")
                if not isinstance(recorded_ocr_sha, str) or actual_ocr_sha != recorded_ocr_sha:
                    raise InputError(
                        f"ocr_text_sha256 mismatch for {img_id}: "
                        f"expected {recorded_ocr_sha!r}, got {actual_ocr_sha!r}"
                    )
                ocr_sha_verified += 1
            fresh_rec = extract(ocr_text, img_id)
            if not _deep_equal(fresh_rec, item.get("extracted")):
                raise InputError(f"re-extracted record mismatch for {img_id}")
            reextract_verified += 1
        elif ocr_status == "ok":
            raise InputError(f"missing OCR text file for ok item {img_id}: {ocr_path}")
        else:
            ocr_sha_map[img_id] = item.get("ocr_text_sha256")

        t_exact = ocr_text is not None and _normalize_transcript(ocr_text) == _normalize_transcript(corpus_text)
        t_strict = ocr_raw is not None and _strict_bytes_lf(ocr_raw) == _strict_bytes_lf(corpus_raw)
        rec = item.get("extracted") if isinstance(item.get("extracted"), dict) else None
        f_ok = rec is not None and all(_deep_equal(rec.get(f), gt.get(f)) for f in COMPARE_FIELDS)
        routed = item.get("route") if isinstance(item.get("route"), dict) else {}
        route = routed.get("route")
        failures = _str_list(routed.get("failures"))
        r_ok = route == exp_val
        fl_ok = failures is not None and sorted(failures) == sorted(exp_failures)
        rows.append(
            {
                "image_id": img_id,
                "invoice_id": inv_id,
                "variant": variant,
                "transcript_exact": t_exact,
                "transcript_strict_equal": t_strict,
                "all_fields_match": f_ok,
                "route": route,
                "expected_validation": exp_val,
                "route_correct": r_ok,
                "failure_list_match": fl_ok,
                "is_mismatch": not (t_exact and f_ok and r_ok and fl_ok),
            }
        )

    by_variant = {v: _aggregate_rows([r for r in rows if r["variant"] == v]) for v in EXPECTED_VARIANTS}
    overall = _aggregate_rows(rows)
    return {
        "schema_version": "1",
        "packet": "L03-LAY7-IMAGES",
        "model": result.get("model"),
        "seed": result.get("seed", manifest.get("seed")),
        "bar": None,
        "routing_threshold": None,
        "stopped": result.get("stopped"),
        "hashes": {
            "manifest_path": _display_path(manifest_path, lab_root),
            "manifest_sha256": manifest_sha,
            "result_path": _display_path(result_path, lab_root),
            "result_sha256": result_sha,
            "ground_truth_path": _display_path(gt_path, lab_root),
            "ground_truth_sha256": gt_sha,
            "ledger_path": _display_path(ledger_path, lab_root),
        },
        "ledger_sha256": ledger_sha,
        "ledger_summary": ledger_sum,
        "image_sha256_verified": len(image_sha_map),
        "ocr_text_sha256_verified": ocr_sha_verified,
        "reextract_verified": reextract_verified,
        "image_sha256": image_sha_map,
        "ocr_text_sha256": ocr_sha_map,
        "fake_ocr": fake_arm,
        "per_variant": by_variant,
        "overall": overall,
        "limits": list(LIMITS),
    }


def _print_summary(m: dict) -> None:
    fk = m["fake_ocr"]
    ov = m["overall"]
    ls = m["ledger_summary"]
    print(f"lay7 compare: model={m['model']} seed={m['seed']} verified_sha256={m['image_sha256_verified']}")
    print(
        f"  fake_ocr (n={fk['invoices']}): exact={fk['transcript_exact']['count']}/{fk['invoices']} "
        f"fields={fk['all_fields_match']['count']}/{fk['invoices']} "
        f"routes={fk['routing']['counts']} wrong_route={fk['routing']['wrong_route']}"
    )
    for v, d in m["per_variant"].items():
        print(
            f"  {v} (n={d['images']}): exact={d['transcript_exact']['count']}/{d['images']} "
            f"strict={d['transcript_strict_equal']['count']}/{d['images']} "
            f"fields={d['all_fields_match']['count']}/{d['images']} "
            f"routes={d['routing']['counts']} wrong_route={d['routing']['wrong_route']}"
        )
    print(
        f"  overall (n={ov['images']}): exact={ov['transcript_exact']['count']}/{ov['images']} "
        f"strict={ov['transcript_strict_equal']['count']}/{ov['images']} "
        f"fields={ov['all_fields_match']['count']}/{ov['images']} "
        f"routes={ov['routing']['counts']} wrong_route={ov['routing']['wrong_route']}"
    )
    print(f"  ledger: calls={ls['calls']} est_usd={ls['estimated_usd']} sha256={m['ledger_sha256']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab-root", type=Path, default=DEFAULT_LAB_ROOT)
    parser.add_argument("--run-dir", type=Path, default=None)
    parser.add_argument("--ledger", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    lab_root = args.lab_root
    if args.run_dir is None:
        run_dir = lab_root / "fixtures" / "images" / "lay7-run"
    elif args.run_dir.is_absolute() or args.run_dir.exists():
        run_dir = args.run_dir
    else:
        run_dir = lab_root / args.run_dir
    ledger_path = args.ledger if args.ledger is not None else run_dir / "ledger.jsonl"
    out_path = args.out if args.out is not None else run_dir / "lay7-comparison.json"

    try:
        measurement = compare(lab_root=lab_root, run_dir=run_dir, ledger_path=ledger_path)
    except InputError as exc:
        print(f"error: {exc}")
        return 2

    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(measurement, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"error: cannot write {out_path}: {exc}")
        return 2

    _print_summary(measurement)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
