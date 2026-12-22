#!/usr/bin/env python3
"""Compare Lab 03 Scope B real Gemini OCR results against corpus and ground truth.

Only this comparison script reads ``tests/ground-truth.json``. Sets no bar,
floor, threshold, or routing threshold. Exits 0 when comparison runs (even if
mismatches are found) and 2 on input errors.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path

DEFAULT_LAB_ROOT = Path(__file__).resolve().parent.parent
EXPECTED_PACKET = "L03-SCOPE-B-OCR"
EXPECTED_SCOPE = "B"
Z_95 = 1.959964

COMPARE_FIELDS = (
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
LIMITS = [
    "32 clean rendered synthetic invoices in one fixed layout (FU-L03-W2-2)",
    "no degraded, rotated, or multi-layout images in this packet",
    "single model gemini-4-helium; no comparator model run",
    "no bar, floor, threshold, or routing threshold is set",
]


class InputError(Exception):
    pass


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _load_json_with_hash(path: Path) -> tuple[object, str]:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise InputError(f"cannot read {path}: {exc}") from exc
    try:
        obj = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise InputError(f"cannot parse {path}: {exc}") from exc
    return obj, _sha256_bytes(raw)


def _index(items: list, key: str, where: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for pos, item in enumerate(items):
        if not isinstance(item, dict):
            raise InputError(f"{where}[{pos}] must be an object")
        ident = item.get(key)
        if not isinstance(ident, str) or not ident:
            raise InputError(f"{where}[{pos}] has no non-empty string {key}")
        if ident in out:
            raise InputError(f"duplicate {key} {ident!r} in {where}")
        out[ident] = item
    return out


def _deep_equal(a, b) -> bool:
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_deep_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(_deep_equal(x, y) for x, y in zip(a, b))
    return a == b


def _str_list(value) -> list[str] | None:
    if isinstance(value, list) and all(isinstance(x, str) for x in value):
        return value
    return None


def _normalize_transcript(text: str) -> str:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    lines = [line.rstrip(" \t") for line in lines]
    while lines and lines[0] == "":
        lines.pop(0)
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def _strict_bytes_lf(raw: bytes) -> bytes:
    return raw.replace(b"\r\n", b"\n")


def wilson_95(k: int, n: int) -> list[float] | None:
    """Return 95% Wilson score interval [low, high] rounded to 6 decimals."""
    if n == 0:
        return None
    p = k / n
    z2 = Z_95 * Z_95
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = Z_95 * math.sqrt(p * (1.0 - p) / n + z2 / (4.0 * n * n)) / denom
    return [round(max(0.0, center - half), 6), round(min(1.0, center + half), 6)]


def _read_ledger_info(ledger_path: Path | None, result_obj: dict) -> dict:
    if ledger_path is not None:
        try:
            raw = ledger_path.read_bytes()
        except OSError as exc:
            raise InputError(f"cannot read ledger {ledger_path}: {exc}") from exc
        calls = 0
        ok = 0
        errors = 0
        cap_stops = 0
        input_tokens = 0
        cached_tokens = 0
        output_tokens = 0
        estimated_usd = 0.0
        lines = 0
        for line in raw.decode("utf-8", errors="replace").splitlines():
            s = line.strip()
            if not s:
                continue
            try:
                obj = json.loads(s)
            except ValueError as exc:
                raise InputError(f"invalid JSONL in ledger {ledger_path}: {exc}") from exc
            if not isinstance(obj, dict):
                continue
            lines += 1
            event = obj.get("event")
            if event == "call":
                calls += 1
                if obj.get("ok") is True:
                    ok += 1
                else:
                    errors += 1
            elif event == "cap_stop":
                cap_stops += 1
            for field, acc in (
                ("input_tokens", "in"),
                ("cached_tokens", "ca"),
                ("output_tokens", "ou"),
            ):
                val = obj.get(field)
                if not isinstance(val, bool) and isinstance(val, (int, float)):
                    if acc == "in":
                        input_tokens += int(val)
                    elif acc == "ca":
                        cached_tokens += int(val)
                    else:
                        output_tokens += int(val)
            est = obj.get("estimated_usd")
            if not isinstance(est, bool) and isinstance(est, (int, float)):
                estimated_usd += float(est)
        return {
            "source": "ledger_file",
            "path": ledger_path.as_posix(),
            "sha256": _sha256_bytes(raw),
            "summary": {
                "lines": lines,
                "calls": calls,
                "ok": ok,
                "errors": errors,
                "cap_stops": cap_stops,
                "input_tokens": input_tokens,
                "cached_tokens": cached_tokens,
                "output_tokens": output_tokens,
                "estimated_usd": round(estimated_usd, 8),
            },
        }

    recorded = result_obj.get("ledger")
    if isinstance(recorded, dict):
        return {
            "source": "result_recorded",
            "path": recorded.get("path"),
            "sha256": recorded.get("sha256"),
            "summary": recorded.get("summary"),
        }
    return {
        "source": "none",
        "path": None,
        "sha256": None,
        "summary": None,
    }


def _display_path(path: Path, lab_root: Path) -> str:
    try:
        return path.resolve().relative_to(lab_root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def compare(
    lab_root: Path,
    result_path: Path,
    ocr_dir: Path,
    ledger_path: Path | None = None,
) -> dict:
    result_obj, result_sha = _load_json_with_hash(result_path)
    if not isinstance(result_obj, dict):
        raise InputError("result file must be a JSON object")
    if result_obj.get("packet") != EXPECTED_PACKET:
        raise InputError(f"result file 'packet' must be {EXPECTED_PACKET!r}")
    if result_obj.get("scope") != EXPECTED_SCOPE:
        raise InputError(f"result file 'scope' must be {EXPECTED_SCOPE!r}")

    records = result_obj.get("records")
    routed = result_obj.get("routed")
    images_meta = result_obj.get("images")
    if not isinstance(records, list) or not isinstance(routed, list) or not isinstance(images_meta, list):
        raise InputError("result file must contain 'records', 'routed', and 'images' lists")

    manifest_path = lab_root / "fixtures" / "manifest.json"
    manifest_obj, manifest_sha = _load_json_with_hash(manifest_path)
    if not isinstance(manifest_obj, dict) or not isinstance(manifest_obj.get("images"), list):
        raise InputError(f"invalid manifest structure in {manifest_path}")

    gt_path = lab_root / "tests" / "ground-truth.json"
    gt_obj, gt_sha = _load_json_with_hash(gt_path)
    if not isinstance(gt_obj, dict) or not isinstance(gt_obj.get("invoices"), list):
        raise InputError(f"invalid ground-truth structure in {gt_path}")

    rec_by_id = _index(records, "invoice_id", "result records")
    routed_by_id = _index(routed, "invoice_id", "result routed")
    img_by_id = _index(images_meta, "invoice_id", "result images")
    manifest_by_id = _index(manifest_obj["images"], "invoice_id", "manifest images")
    gt_by_id = _index(gt_obj["invoices"], "invoice_id", "ground-truth invoices")

    ledger_info = _read_ledger_info(ledger_path, result_obj)

    transcript_exact_count = 0
    strict_equal_count = 0
    all_fields_match_count = 0
    field_matches = {f: 0 for f in COMPARE_FIELDS}
    route_counts = {r: 0 for r in ROUTES}
    image_sha_match_count = 0
    wrong_route_ids: list[str] = []
    mismatch_ids: list[str] = []
    transcript_mismatch_ids: list[str] = []
    rows: list[dict] = []

    invoice_ids = list(manifest_by_id.keys())
    for inv_id in invoice_ids:
        man_entry = manifest_by_id[inv_id]
        gt_entry = gt_by_id.get(inv_id)
        if gt_entry is None:
            raise InputError(f"invoice {inv_id} missing from ground truth")

        exp_val = gt_entry.get("expected_validation")
        exp_failures = _str_list(gt_entry.get("expected_failures", []))
        if exp_val not in ("pass", "fail") or exp_failures is None:
            raise InputError(f"ground-truth invoice {inv_id} has bad expected labels")

        text_file = man_entry.get("text_file")
        if not isinstance(text_file, str) or not text_file:
            raise InputError(f"manifest entry {inv_id} missing text_file")
        corpus_path = lab_root / text_file
        try:
            corpus_raw = corpus_path.read_bytes()
            corpus_text = corpus_raw.decode("utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise InputError(f"cannot read corpus text {corpus_path}: {exc}") from exc

        ocr_txt_path = ocr_dir / f"{inv_id}.txt"
        ocr_raw: bytes | None = None
        ocr_text: str | None = None
        ocr_sha: str | None = None
        if ocr_txt_path.is_file():
            try:
                ocr_raw = ocr_txt_path.read_bytes()
                ocr_text = ocr_raw.decode("utf-8")
                ocr_sha = _sha256_bytes(ocr_raw)
            except (OSError, UnicodeDecodeError) as exc:
                raise InputError(f"cannot read OCR text {ocr_txt_path}: {exc}") from exc

        transcript_exact = (
            ocr_text is not None
            and _normalize_transcript(ocr_text) == _normalize_transcript(corpus_text)
        )
        strict_equal = (
            ocr_raw is not None
            and _strict_bytes_lf(ocr_raw) == _strict_bytes_lf(corpus_raw)
        )
        if transcript_exact:
            transcript_exact_count += 1
        else:
            transcript_mismatch_ids.append(inv_id)
        if strict_equal:
            strict_equal_count += 1

        got_img = img_by_id.get(inv_id)
        man_img_sha = man_entry.get("image_sha256")
        got_img_sha = got_img.get("image_sha256") if got_img is not None else None
        img_sha_match = isinstance(man_img_sha, str) and got_img_sha == man_img_sha
        if img_sha_match:
            image_sha_match_count += 1

        got_rec = rec_by_id.get(inv_id)
        per_field = {}
        all_ok = True
        for field in COMPARE_FIELDS:
            ok = got_rec is not None and _deep_equal(got_rec.get(field), gt_entry.get(field))
            per_field[field] = ok
            if ok:
                field_matches[field] += 1
            else:
                all_ok = False
        if all_ok:
            all_fields_match_count += 1

        got_routed = routed_by_id.get(inv_id)
        route = got_routed.get("route") if got_routed is not None else None
        failures = _str_list(got_routed.get("failures")) if got_routed is not None else None
        if route in route_counts:
            route_counts[route] += 1
        route_correct = route == exp_val
        if not route_correct:
            wrong_route_ids.append(inv_id)

        fl_match = failures is not None and sorted(failures) == sorted(exp_failures)
        if not (transcript_exact and all_ok and route_correct and fl_match):
            mismatch_ids.append(inv_id)

        rows.append(
            {
                "invoice_id": inv_id,
                "image_sha256": got_img_sha,
                "manifest_image_sha256": man_img_sha,
                "image_sha256_match": img_sha_match,
                "corpus_text_sha256": _sha256_bytes(corpus_raw),
                "ocr_status": got_img.get("ocr_status") if got_img is not None else "missing",
                "ocr_text_sha256": ocr_sha,
                "transcript_exact": transcript_exact,
                "strict_equal": strict_equal,
                "field_matches": per_field,
                "all_fields_match": all_ok,
                "route": route,
                "expected_validation": exp_val,
                "route_correct": route_correct,
                "expected_failures": exp_failures,
                "failures": failures,
                "failure_list_match": fl_match,
            }
        )

    n = len(invoice_ids)
    return {
        "schema_version": "1",
        "packet": EXPECTED_PACKET,
        "scope": EXPECTED_SCOPE,
        "adapter": result_obj.get("adapter"),
        "model": result_obj.get("model"),
        "bar": None,
        "routing_threshold": None,
        "hashes": {
            "result_path": _display_path(result_path, lab_root),
            "result_sha256": result_sha,
            "manifest_path": _display_path(manifest_path, lab_root),
            "manifest_sha256": manifest_sha,
            "ground_truth_path": _display_path(gt_path, lab_root),
            "ground_truth_sha256": gt_sha,
        },
        "ledger": ledger_info,
        "counts": {
            "invoices": n,
            "records_in_result": len(records),
            "ocr_errors": result_obj.get("ocr_errors"),
            "image_sha256_match": image_sha_match_count,
            "transcript_exact": transcript_exact_count,
            "strict_equal": strict_equal_count,
            "all_fields_match": all_fields_match_count,
            "field_matches": field_matches,
        },
        "intervals": {
            "transcript_exact_wilson_95": wilson_95(transcript_exact_count, n),
            "all_fields_match_wilson_95": wilson_95(all_fields_match_count, n),
        },
        "routing": {
            "counts": route_counts,
            "wrong_route_ids": wrong_route_ids,
            "mismatch_ids": mismatch_ids,
            "transcript_mismatch_ids": transcript_mismatch_ids,
        },
        "stopped": result_obj.get("stopped"),
        "rows": rows,
        "limits": list(LIMITS),
    }


def _print_summary(m: dict) -> None:
    c = m["counts"]
    n = c["invoices"]
    r = m["routing"]
    rc = r["counts"]
    iv = m["intervals"]
    print(f"scope-b compare: model={m['model']} invoices={n}")
    print(f"image_sha256_match={c['image_sha256_match']} of {n}")
    print(
        f"transcript_exact={c['transcript_exact']} of {n} "
        f"wilson_95={iv['transcript_exact_wilson_95']} "
        f"strict_equal={c['strict_equal']} of {n}"
    )
    print(
        f"all_fields_match={c['all_fields_match']} of {n} "
        f"wilson_95={iv['all_fields_match_wilson_95']}"
    )
    print(
        f"routing: pass={rc['pass']} fail={rc['fail']} "
        f"human-review={rc['human-review']} ocr_errors={c['ocr_errors']}"
    )
    print(f"wrong_route_ids: {', '.join(r['wrong_route_ids']) or 'none'}")
    print(f"mismatch_ids: {', '.join(r['mismatch_ids']) or 'none'}")
    led = m.get("ledger") or {}
    lsum = led.get("summary") or {}
    if lsum:
        print(
            f"ledger: calls={lsum.get('calls')} est_usd={lsum.get('estimated_usd')} "
            f"sha256={led.get('sha256')}"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--lab-root",
        type=Path,
        default=DEFAULT_LAB_ROOT,
        help="Path to the lab-03-invoice-processing directory.",
    )
    parser.add_argument(
        "--result",
        type=Path,
        default=None,
        help="Path to scope-b-result.json (default: <lab-root>/fixtures/images/scope-b/scope-b-result.json).",
    )
    parser.add_argument(
        "--ocr-dir",
        type=Path,
        default=None,
        help="Directory holding INV-xxx.txt OCR outputs (default: <lab-root>/fixtures/images/scope-b/ocr).",
    )
    parser.add_argument(
        "--ledger",
        type=Path,
        default=None,
        help="Optional path to ledger.jsonl to hash and summarize directly.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional output JSON path. If omitted, prints summary only.",
    )
    args = parser.parse_args(argv)
    lab_root = args.lab_root
    result_path = (
        args.result
        if args.result is not None
        else lab_root / "fixtures" / "images" / "scope-b" / "scope-b-result.json"
    )
    ocr_dir = (
        args.ocr_dir
        if args.ocr_dir is not None
        else lab_root / "fixtures" / "images" / "scope-b" / "ocr"
    )

    try:
        measurement = compare(
            lab_root=lab_root,
            result_path=result_path,
            ocr_dir=ocr_dir,
            ledger_path=args.ledger,
        )
    except InputError as exc:
        print(f"error: {exc}")
        return 2

    if args.out is not None:
        try:
            payload = json.dumps(measurement, indent=2, allow_nan=False) + "\n"
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(payload, encoding="utf-8")
        except (OSError, ValueError) as exc:
            print(f"error: cannot write {args.out}: {exc}")
            return 2

    _print_summary(measurement)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
