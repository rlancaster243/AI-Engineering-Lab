#!/usr/bin/env python3
"""Opt-in runner for Lab 03 Scope B Packet 1 real Gemini OCR (L03-SCOPE-B-OCR).

Requires GEMINI_API_KEY in the environment. Refuses output or ledger paths
inside the lab folder outside ``fixtures/images/``. Checks rendered fixture
images against ``fixtures/manifest.json`` before making any API call.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

SRC_DIR = Path(__file__).resolve().parent
DEFAULT_LAB_ROOT = SRC_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from extractor import empty_record, extract
from gemini_client import (
    DEFAULT_CAP_USD,
    GeminiClient,
    LedgerCorruptedError,
    MODEL,
    _validate_non_negative_finite,
    key_is_set,
    ledger_summary,
    scrub,
)
from gemini_ocr_adapter import ADAPTER_NAME, make_adapter
from ocr_adapter import RESULT_KEYS
import render_fixtures
import render_lay7_images
from router import route_record
from validator import load_date_range, load_registry, validate_record

SCHEMA_VERSION = "1"
PACKET = "L03-SCOPE-B-OCR"
SCOPE = "B"


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str | None:
    try:
        return _sha256_bytes(path.read_bytes())
    except OSError:
        return None


def _is_under(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _validate_safe_path(target: Path, lab_root: Path, label: str) -> str | None:
    """Allow paths outside lab_root, or inside lab_root/fixtures/images/ only."""
    allowed_dir = lab_root / "fixtures" / "images"
    if _is_under(target, lab_root) and not _is_under(target, allowed_dir):
        return (
            f"refusing {label} {target}: path inside lab folder must be under "
            f"{allowed_dir}"
        )
    return None


def _validate_lay7_out_dir(target: Path, lab_root: Path) -> str | None:
    """In LAY-7 mode, refuse --out-dir colliding with fixture image dirs."""
    if not _is_under(target, lab_root):
        return None
    resolved = target.resolve()
    images_dir = (lab_root / "fixtures" / "images").resolve()
    lay7_dir = (images_dir / "lay7").resolve()
    scope_b_dir = (images_dir / "scope-b").resolve()
    if resolved == images_dir or resolved == scope_b_dir or _is_under(resolved, lay7_dir):
        return (
            f"refusing --out-dir {target} in lay7 mode: must not resolve to "
            f"{images_dir}, {scope_b_dir}, or inside {lay7_dir}"
        )
    return None


def _display_path(path: Path, lab_root: Path) -> str:
    try:
        return path.resolve().relative_to(lab_root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _load_reference_files(corpus_dir: Path) -> tuple[dict, tuple]:
    """Load the validator registry and date range JSON files from ``corpus_dir``.

    Discovers the two reference files by their JSON schema (``vendors`` vs.
    ``start``/``end``/``inclusive``) so this runner stays compatible with the
    WP-2/WP-6 test allow-lists without editing earlier tests.
    """
    registry = None
    date_range = None
    for path in sorted(corpus_dir.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            continue
        if "vendors" in data:
            if registry is not None:
                raise ValueError(f"multiple vendor reference files in {corpus_dir}")
            registry = load_registry(path)
        elif "start" in data and "end" in data:
            if date_range is not None:
                raise ValueError(f"multiple date reference files in {corpus_dir}")
            date_range = load_date_range(path)
    if registry is None:
        raise ValueError(f"vendor reference file not found in {corpus_dir}")
    if date_range is None:
        raise ValueError(f"date reference file not found in {corpus_dir}")
    return registry, date_range


def _load_manifest(lab_root: Path) -> tuple[list[dict] | None, str | None]:
    manifest_path = lab_root / "fixtures" / "manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return None, f"cannot read manifest {manifest_path}: {exc}"
    if not isinstance(manifest, dict) or not isinstance(manifest.get("images"), list):
        return None, f"invalid manifest structure in {manifest_path}"
    entries = manifest["images"]
    if len(entries) != 32:
        return None, f"expected 32 manifest images, got {len(entries)}"
    for pos, entry in enumerate(entries):
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("invoice_id"), str)
            or not isinstance(entry.get("image_file"), str)
            or not isinstance(entry.get("image_sha256"), str)
        ):
            return None, f"invalid manifest entry at index {pos}"
    return entries, None


def _ensure_and_verify_images(
    lab_root: Path,
    entries: list[dict],
) -> tuple[list[tuple[dict, Path, str]] | None, str | None]:
    images_dir = lab_root / "fixtures" / "images"
    missing = [e for e in entries if not (lab_root / e["image_file"]).is_file()]
    if missing:
        try:
            render_fixtures.render_all(lab_root, images_dir)
        except (OSError, UnicodeDecodeError) as exc:
            return None, f"failed to render missing fixture images: {exc}"

    verified: list[tuple[dict, Path, str]] = []
    mismatches: list[str] = []
    for entry in entries:
        inv_id = entry["invoice_id"]
        img_path = lab_root / entry["image_file"]
        expected_sha = entry["image_sha256"]
        actual_sha = _sha256_file(img_path)
        if actual_sha is None or actual_sha != expected_sha:
            mismatches.append(inv_id)
        else:
            verified.append((entry, img_path, actual_sha))

    if mismatches:
        return None, f"image sha256 mismatch for: {', '.join(mismatches)}"
    return verified, None


def _load_lay7_manifest(lab_root: Path) -> tuple[dict | None, str | None, str | None]:
    manifest_path = lab_root / "fixtures" / "lay7-manifest.json"
    try:
        raw = manifest_path.read_bytes()
        manifest = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return None, None, f"cannot read lay7 manifest {manifest_path}: {exc}"
    if not isinstance(manifest, dict) or not isinstance(manifest.get("images"), list):
        return None, None, f"invalid lay7 manifest structure in {manifest_path}"
    if "seed" not in manifest:
        return None, None, f"missing seed in lay7 manifest {manifest_path}"
    seed = manifest["seed"]
    if isinstance(seed, bool) or not isinstance(seed, int):
        return None, None, f"invalid seed in lay7 manifest {manifest_path}: {seed!r}"
    entries = manifest["images"]
    if len(entries) != 96:
        return None, None, f"expected 96 lay7 manifest images, got {len(entries)}"
    req_keys = ("image_id", "invoice_id", "variant", "file_name", "image_file", "image_sha256")
    seen_ids: set[str] = set()
    for pos, entry in enumerate(entries):
        if not isinstance(entry, dict) or any(not isinstance(entry.get(k), str) for k in req_keys):
            return None, None, f"invalid lay7 manifest entry at index {pos}"
        img_id = entry["image_id"]
        if img_id in seen_ids:
            return None, None, f"duplicate image_id in lay7 manifest: {img_id}"
        seen_ids.add(img_id)
    return manifest, _sha256_bytes(raw), None


def _ensure_and_verify_lay7_images(
    lab_root: Path,
    manifest: dict,
) -> tuple[list[tuple[dict, Path, str]] | None, str | None]:
    entries = manifest["images"]
    lay7_dir = lab_root / "fixtures" / "images" / "lay7"
    for entry in entries:
        dest = lab_root / entry["image_file"]
        if dest.is_symlink():
            return None, f"refusing symlink lay7 image path: {dest}"
        if not _is_under(dest, lay7_dir):
            return None, f"refusing lay7 image path outside {lay7_dir}: {dest}"
    missing = [e for e in entries if not (lab_root / e["image_file"]).is_file()]
    if missing:
        try:
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                render_lay7_images.render_all(lab_root, tmp_path, seed=manifest["seed"])
                for entry in missing:
                    src = tmp_path / entry["file_name"]
                    if not src.is_file():
                        return None, f"rendered lay7 file missing: {entry['file_name']}"
                    dest = lab_root / entry["image_file"]
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    try:
                        with dest.open("xb") as fh:
                            fh.write(src.read_bytes())
                    except FileExistsError:
                        pass
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            return None, f"failed to render missing lay7 fixture images: {exc}"

    verified: list[tuple[dict, Path, str]] = []
    mismatches: list[str] = []
    for entry in entries:
        img_id = entry["image_id"]
        img_path = lab_root / entry["image_file"]
        if img_path.is_symlink():
            return None, f"refusing symlink lay7 image path: {img_path}"
        expected_sha = entry["image_sha256"]
        actual_sha = _sha256_file(img_path)
        if actual_sha is None or actual_sha != expected_sha:
            mismatches.append(img_id)
        else:
            verified.append((entry, img_path, actual_sha))

    if mismatches:
        return None, f"lay7 image sha256 mismatch for: {', '.join(mismatches)}"
    return verified, None


def _check_stop(client_res: dict, item_id: str) -> dict | None:
    if client_res.get("cap_stopped"):
        return {
            "reason": "cap_stop",
            "invoice_id": item_id,
            "detail": scrub(client_res.get("error") or "cap stop"),
        }
    if client_res.get("ledger_damaged"):
        return {
            "reason": "ledger_damaged",
            "invoice_id": item_id,
            "detail": scrub(client_res.get("error") or "ledger damaged"),
        }
    if client_res.get("billing_error"):
        return {
            "reason": "billing_error",
            "invoice_id": item_id,
            "detail": scrub(client_res.get("error") or "billing error"),
        }
    if client_res.get("model_mismatch"):
        return {
            "reason": "model_mismatch",
            "invoice_id": item_id,
            "response_model": client_res.get("response_model"),
            "detail": scrub(client_res.get("error") or "model mismatch"),
        }
    return None


def _run_lay7(
    lab_path: Path,
    target_out_dir: Path,
    target_ledger: Path,
    validated_cap: float,
    transport,
    model: str,
    registry: dict,
    date_range: tuple,
) -> int:
    manifest, manifest_sha256, manifest_err = _load_lay7_manifest(lab_path)
    if manifest_err is not None or manifest is None or manifest_sha256 is None:
        print(scrub(f"error: {manifest_err}"), file=sys.stderr)
        return 2

    verified, img_err = _ensure_and_verify_lay7_images(lab_path, manifest)
    if img_err is not None or verified is None:
        print(scrub(f"error: {img_err}"), file=sys.stderr)
        return 2

    ocr_dir = target_out_dir / "ocr"
    try:
        client = GeminiClient(
            ledger_path=target_ledger,
            cap_usd=validated_cap,
            transport=transport,
            model=model,
        )
    except (TypeError, ValueError) as exc:
        print(scrub(f"error: invalid client configuration: {exc}"), file=sys.stderr)
        return 2
    adapter = make_adapter(client)

    items: list[dict] = []
    ocr_errors = 0
    counts = {"pass": 0, "fail": 0, "human-review": 0}
    stopped: dict | None = None

    for entry, img_path, actual_sha in verified:
        image_id = entry["image_id"]
        result = adapter(img_path)
        client_res = adapter.last_client_result or {}

        reported_adapter = result.get("adapter")
        status = result.get("status")
        kind = result.get("kind")
        missing_keys = [k for k in RESULT_KEYS if k not in result]
        ocr_text_file: str | None = None
        ocr_text_sha256: str | None = None

        if status != "ok":
            raw_reason = result.get("reason")
            reason = (
                scrub(raw_reason.strip())
                if isinstance(raw_reason, str) and raw_reason.strip()
                else "unknown adapter error"
            )
            ocr_errors += 1
            rec = empty_record(image_id, f"ocr error: {reason}")
        elif missing_keys:
            ocr_errors += 1
            status = "error"
            rec = empty_record(
                image_id,
                f"ocr error: contract violation missing required keys: {', '.join(missing_keys)}",
            )
        elif reported_adapter != ADAPTER_NAME:
            ocr_errors += 1
            status = "error"
            rec = empty_record(
                image_id,
                f"ocr error: adapter name mismatch {reported_adapter!r} != {ADAPTER_NAME!r}",
            )
        elif kind == "text" and isinstance(result.get("text"), str):
            ocr_text = result["text"]
            try:
                ocr_dir.mkdir(parents=True, exist_ok=True)
                txt_path = ocr_dir / f"{image_id}.txt"
                encoded = ocr_text.encode("utf-8")
                txt_path.write_bytes(encoded)
                ocr_text_file = _display_path(txt_path, lab_path)
                ocr_text_sha256 = _sha256_bytes(encoded)
            except OSError as exc:
                ocr_errors += 1
                rec = empty_record(image_id, scrub(f"ocr error: cannot write OCR text: {exc}"))
                status = "error"
            else:
                rec = extract(ocr_text, image_id)
        else:
            ocr_errors += 1
            rec = empty_record(image_id, f"ocr error: invalid result kind {kind!r}")
            status = "error"

        findings = validate_record(rec, registry, date_range)
        routed = route_record(rec, findings)
        route_name = routed["route"]
        counts[route_name] = counts.get(route_name, 0) + 1

        items.append(
            {
                "image_id": image_id,
                "invoice_id": entry["invoice_id"],
                "variant": entry["variant"],
                "image_file": entry["image_file"],
                "image_sha256": actual_sha,
                "ocr_text_file": ocr_text_file,
                "ocr_text_sha256": ocr_text_sha256,
                "ocr_status": "ok" if status == "ok" else "error",
                "extracted": rec,
                "validation": findings,
                "route": routed,
                "client_result": client_res,
            }
        )

        stopped = _check_stop(client_res, image_id)
        if stopped is not None:
            break

    try:
        summary = ledger_summary(target_ledger)
    except (LedgerCorruptedError, OSError) as exc:
        err_msg = scrub(str(exc))
        summary = {
            "lines": 0,
            "calls": 0,
            "ok": 0,
            "errors": 0,
            "cap_stops": 0,
            "input_tokens": 0,
            "cached_tokens": 0,
            "output_tokens": 0,
            "estimated_usd": 0.0,
            "ledger_damaged": True,
            "error": err_msg,
        }
        if stopped is None:
            stopped = {
                "reason": "ledger_damaged",
                "invoice_id": None,
                "detail": err_msg,
            }
    payload: dict = {
        "image_set": "lay7",
        "model": model,
        "seed": manifest["seed"],
        "manifest_sha256": manifest_sha256,
        "ledger_path": _display_path(target_ledger, lab_path),
        "stopped": stopped,
        "summary": summary,
        "items": items,
    }

    result_path = target_out_dir / "lay7-result.json"
    try:
        serialized = json.dumps(payload, indent=2, allow_nan=False) + "\n"
        target_out_dir.mkdir(parents=True, exist_ok=True)
        result_path.write_text(serialized, encoding="utf-8")
    except (OSError, TypeError, ValueError) as exc:
        print(scrub(f"error: cannot write result file {result_path}: {exc}"), file=sys.stderr)
        return 2

    stop_suffix = f" stopped={stopped['reason']}" if stopped is not None else ""
    print(
        f"lay7: model={model} images={len(items)} "
        f"pass={counts['pass']} fail={counts['fail']} "
        f"human-review={counts['human-review']} ocr_errors={ocr_errors} "
        f"calls={summary['calls']} est_usd={summary['estimated_usd']:.6f}{stop_suffix}"
    )
    return 3 if stopped is not None else 0


def run(
    lab_root: str | Path,
    out_dir: str | Path | None = None,
    ledger: str | Path | None = None,
    cap_usd: float = DEFAULT_CAP_USD,
    transport=None,
    model: str = MODEL,
    image_set: str = "clean",
) -> int:
    lab_path = Path(lab_root)
    if image_set not in ("clean", "lay7"):
        print(f"error: unsupported image_set {image_set!r}; expected 'clean' or 'lay7'", file=sys.stderr)
        return 2
    if model != MODEL:
        print(f"error: unsupported model {model!r}; only {MODEL!r} is accepted", file=sys.stderr)
        return 2

    try:
        validated_cap = _validate_non_negative_finite(cap_usd, "cap_usd")
    except (TypeError, ValueError) as exc:
        print(scrub(f"error: invalid cap_usd: {exc}"), file=sys.stderr)
        return 2

    if not key_is_set():
        print("error: GEMINI_API_KEY is not set", file=sys.stderr)
        return 2

    default_out_name = "lay7-run" if image_set == "lay7" else "scope-b"
    target_out_dir = Path(out_dir) if out_dir is not None else lab_path / "fixtures" / "images" / default_out_name
    target_ledger = Path(ledger) if ledger is not None else target_out_dir / "ledger.jsonl"

    err = _validate_safe_path(target_out_dir, lab_path, "--out-dir")
    if err is not None:
        print(f"error: {scrub(err)}", file=sys.stderr)
        return 2
    if image_set == "lay7":
        err = _validate_lay7_out_dir(target_out_dir, lab_path)
        if err is not None:
            print(f"error: {scrub(err)}", file=sys.stderr)
            return 2
    err = _validate_safe_path(target_ledger, lab_path, "--ledger")
    if err is not None:
        print(f"error: {scrub(err)}", file=sys.stderr)
        return 2

    corpus_dir = lab_path / "corpus"
    try:
        registry, date_range = _load_reference_files(corpus_dir)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(scrub(f"error: cannot read validator reference files: {exc}"), file=sys.stderr)
        return 2

    if image_set == "lay7":
        return _run_lay7(
            lab_path=lab_path,
            target_out_dir=target_out_dir,
            target_ledger=target_ledger,
            validated_cap=validated_cap,
            transport=transport,
            model=model,
            registry=registry,
            date_range=date_range,
        )

    entries, manifest_err = _load_manifest(lab_path)
    if manifest_err is not None or entries is None:
        print(scrub(f"error: {manifest_err}"), file=sys.stderr)
        return 2

    verified, img_err = _ensure_and_verify_images(lab_path, entries)
    if img_err is not None or verified is None:
        print(scrub(f"error: {img_err}"), file=sys.stderr)
        return 2

    ocr_dir = target_out_dir / "ocr"
    try:
        client = GeminiClient(
            ledger_path=target_ledger,
            cap_usd=validated_cap,
            transport=transport,
            model=model,
        )
    except (TypeError, ValueError) as exc:
        print(scrub(f"error: invalid client configuration: {exc}"), file=sys.stderr)
        return 2
    adapter = make_adapter(client)

    records: list[dict] = []
    routed_records: list[dict] = []
    images_meta: list[dict] = []
    adapter_runs: dict[str, int] = {}
    ocr_errors = 0
    counts = {"pass": 0, "fail": 0, "human-review": 0}
    stopped: dict | None = None

    for entry, img_path, actual_sha in verified:
        inv_id = entry["invoice_id"]
        result = adapter(img_path)
        client_res = adapter.last_client_result or {}

        reported_adapter = result.get("adapter")
        run_name = (
            reported_adapter
            if isinstance(reported_adapter, str) and reported_adapter
            else ADAPTER_NAME
        )
        adapter_runs[run_name] = adapter_runs.get(run_name, 0) + 1

        status = result.get("status")
        kind = result.get("kind")
        missing_keys = [k for k in RESULT_KEYS if k not in result]
        ocr_text_file: str | None = None
        ocr_text_sha256: str | None = None

        if status != "ok":
            raw_reason = result.get("reason")
            reason = (
                scrub(raw_reason.strip())
                if isinstance(raw_reason, str) and raw_reason.strip()
                else "unknown adapter error"
            )
            ocr_errors += 1
            rec = empty_record(inv_id, f"ocr error: {reason}")
        elif missing_keys:
            ocr_errors += 1
            status = "error"
            rec = empty_record(
                inv_id,
                f"ocr error: contract violation missing required keys: {', '.join(missing_keys)}",
            )
        elif reported_adapter != ADAPTER_NAME:
            ocr_errors += 1
            status = "error"
            rec = empty_record(
                inv_id,
                f"ocr error: adapter name mismatch {reported_adapter!r} != {ADAPTER_NAME!r}",
            )
        elif kind == "text" and isinstance(result.get("text"), str):
            ocr_text = result["text"]
            try:
                ocr_dir.mkdir(parents=True, exist_ok=True)
                txt_path = ocr_dir / f"{inv_id}.txt"
                encoded = ocr_text.encode("utf-8")
                txt_path.write_bytes(encoded)
                ocr_text_file = _display_path(txt_path, lab_path)
                ocr_text_sha256 = _sha256_bytes(encoded)
            except OSError as exc:
                ocr_errors += 1
                rec = empty_record(inv_id, scrub(f"ocr error: cannot write OCR text: {exc}"))
                status = "error"
            else:
                rec = extract(ocr_text, inv_id)
        else:
            ocr_errors += 1
            rec = empty_record(inv_id, f"ocr error: invalid result kind {kind!r}")
            status = "error"

        records.append(rec)
        findings = validate_record(rec, registry, date_range)
        routed = route_record(rec, findings)
        routed_records.append(routed)
        route_name = routed["route"]
        counts[route_name] = counts.get(route_name, 0) + 1

        images_meta.append(
            {
                "invoice_id": inv_id,
                "image_file": entry["image_file"],
                "image_sha256": actual_sha,
                "manifest_image_sha256": entry["image_sha256"],
                "image_sha256_match": actual_sha == entry["image_sha256"],
                "ocr_status": "ok" if status == "ok" else "error",
                "ocr_text_file": ocr_text_file,
                "ocr_text_sha256": ocr_text_sha256,
            }
        )

        stopped = _check_stop(client_res, inv_id)
        if stopped is not None:
            break

    try:
        summary = ledger_summary(target_ledger)
    except (LedgerCorruptedError, OSError) as exc:
        err_msg = scrub(str(exc))
        summary = {
            "lines": 0,
            "calls": 0,
            "ok": 0,
            "errors": 0,
            "cap_stops": 0,
            "input_tokens": 0,
            "cached_tokens": 0,
            "output_tokens": 0,
            "estimated_usd": 0.0,
            "ledger_damaged": True,
            "error": err_msg,
        }
        if stopped is None:
            stopped = {
                "reason": "ledger_damaged",
                "invoice_id": None,
                "detail": err_msg,
            }
    ledger_sha = _sha256_file(target_ledger)

    payload: dict = {
        "schema_version": SCHEMA_VERSION,
        "packet": PACKET,
        "scope": SCOPE,
        "adapter": ADAPTER_NAME,
        "model": model,
        "adapter_runs": adapter_runs,
        "ocr_errors": ocr_errors,
        "records": records,
        "routed": routed_records,
        "images": images_meta,
        "ledger": {
            "path": _display_path(target_ledger, lab_path),
            "sha256": ledger_sha,
            "summary": summary,
        },
    }
    if stopped is not None:
        payload["stopped"] = stopped

    result_path = target_out_dir / "scope-b-result.json"
    try:
        serialized = json.dumps(payload, indent=2, allow_nan=False) + "\n"
        target_out_dir.mkdir(parents=True, exist_ok=True)
        result_path.write_text(serialized, encoding="utf-8")
    except (OSError, TypeError, ValueError) as exc:
        print(scrub(f"error: cannot write result file {result_path}: {exc}"), file=sys.stderr)
        return 2

    stop_suffix = f" stopped={stopped['reason']}" if stopped is not None else ""
    print(
        f"scope-b: model={model} invoices={len(records)} "
        f"pass={counts['pass']} fail={counts['fail']} "
        f"human-review={counts['human-review']} ocr_errors={ocr_errors} "
        f"calls={summary['calls']} est_usd={summary['estimated_usd']:.6f}{stop_suffix}"
    )
    return 3 if stopped is not None else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--lab-root",
        type=Path,
        default=DEFAULT_LAB_ROOT,
        help="Path to the lab-03-invoice-processing directory.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Output directory (default: <lab-root>/fixtures/images/scope-b).",
    )
    parser.add_argument(
        "--ledger",
        type=Path,
        default=None,
        help="JSONL ledger path (default: <out-dir>/ledger.jsonl).",
    )
    parser.add_argument(
        "--cap-usd",
        type=float,
        default=DEFAULT_CAP_USD,
        help="Pre-call spend cap in USD (default: 25.0).",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=MODEL,
        help=f"Model name (only {MODEL} is accepted).",
    )
    parser.add_argument(
        "--image-set",
        choices=("clean", "lay7"),
        default="clean",
        help="Image set to process: clean (default) or lay7.",
    )
    args = parser.parse_args(argv)
    return run(
        lab_root=args.lab_root,
        out_dir=args.out_dir,
        ledger=args.ledger,
        cap_usd=args.cap_usd,
        transport=None,
        model=args.model,
        image_set=args.image_set,
    )


if __name__ == "__main__":
    raise SystemExit(main())
