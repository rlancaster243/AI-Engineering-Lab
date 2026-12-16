#!/usr/bin/env python3
"""Download and verify one candidate's pinned files (interface I5).

Usage:
    python3 candidates/fetch_candidate.py --candidate {d1,d2} --dest DIR

For every file listed in the candidate manifest, the file is fetched from
``https://huggingface.co/<model_id>/resolve/<revision>/<path>`` with urllib
(standard library only, no token is used or printed):

* a file present and verified is skipped;
* a file with a non-null manifest sha256 is checked by size (when pinned) and
  sha256;
* a file with a null sha256 is checked by size and git blob id when those are
  pinned, and its computed sha256 is reported and written to the fetch report;
* a file that fails verification is deleted;
* a stale present file that fails verification is deleted and re-downloaded.

Two optional flags exist for tests and are not needed by the normal command:
``--manifest PATH`` selects a manifest file and ``--base-url URL`` replaces the
Hugging Face host (the tests serve synthetic files from a local http.server on
127.0.0.1).  The fetch report is written to ``DIR/fetch-report.json``.

Exit codes: 0 ok, 1 download/verification/manifest error, 2 usage.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from typing import Any, Callable

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import onnx_candidate  # noqa: E402

LAB_DIR = os.path.dirname(_HERE)
MANIFESTS_DIR = os.path.join(_HERE, "manifests")
CANDIDATE_MANIFESTS = {
    "d1": "d1-nomic-embed-text-v1.5.json",
    "d2": "d2-bge-m3.json",
}
HF_BASE_URL = "https://huggingface.co"
REPORT_NAME = "fetch-report.json"
REPORT_FORMAT = "lab01-fetch-report/1"


class FetchError(Exception):
    """A fetch step failed (manifest, network or verification error)."""


def _remove_if_exists(path: str) -> None:
    try:
        if os.path.isfile(path) or os.path.islink(path):
            os.remove(path)
    except OSError:
        pass


def _remove_stale_temp_files(directory: str, basename: str) -> None:
    """Remove .<basename>.tmp-* files left by an interrupted download."""
    prefix = f".{basename}.tmp-"
    try:
        entries = os.listdir(directory)
    except OSError:
        return
    for entry in entries:
        if entry.startswith(prefix):
            _remove_if_exists(os.path.join(directory, entry))


def _write_report(dest_dir: str, report: dict) -> None:
    path = os.path.join(dest_dir, REPORT_NAME)
    temp_path = os.path.join(dest_dir, f".{REPORT_NAME}.tmp-{os.getpid()}")
    try:
        with open(temp_path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(
                json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
            )
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
    finally:
        _remove_if_exists(temp_path)


def _check_fetched_file(path: str, entry: dict) -> tuple[bool, str, dict]:
    """Verify a file on disk; return (ok, error_reason, details)."""
    details: dict[str, Any] = {
        "bytes": None,
        "sha256": None,
        "git_blob_computed": None,
        "git_blob_verified": None,
    }
    if not os.path.isfile(path):
        return False, "file is missing", details
    try:
        actual_size = os.path.getsize(path)
        computed_sha = onnx_candidate.sha256_file(path)
    except OSError as exc:
        return False, f"cannot read file: {exc}", details
    details["bytes"] = actual_size
    details["sha256"] = computed_sha

    expected_sha = entry.get("sha256")
    expected_size = entry.get("bytes")
    expected_blob = entry.get("git_blob")

    if expected_size is not None and actual_size != expected_size:
        return (
            False,
            f"size mismatch: expected {expected_size}, got {actual_size}",
            details,
        )
    if expected_sha is not None:
        if computed_sha != expected_sha:
            return (
                False,
                f"sha256 mismatch: expected {expected_sha}, got {computed_sha}",
                details,
            )
        return True, "", details
    if expected_blob is not None:
        try:
            computed_blob = onnx_candidate.git_blob_sha1_file(path, actual_size)
        except OSError as exc:
            return False, f"cannot compute git blob id: {exc}", details
        details["git_blob_computed"] = computed_blob
        if computed_blob != expected_blob:
            return (
                False,
                f"git blob id mismatch: expected {expected_blob}, got {computed_blob}",
                details,
            )
        details["git_blob_verified"] = True
    # No content pin yet (for example 1_Pooling/config.json before the
    # integrator fills its sha256): size was checked if pinned and the computed
    # sha256 is reported so the integrator can fill the manifest.
    return True, "", details


def _download(url: str, temp_path: str, opener: Callable[..., Any] | None) -> None:
    open_url = opener if opener is not None else urllib.request.urlopen
    response = open_url(url)
    try:
        with open(temp_path, "wb") as handle:
            while True:
                block = response.read(1024 * 1024)
                if not block:
                    break
                handle.write(block)
    finally:
        close = getattr(response, "close", None)
        if callable(close):
            close()


def _file_report_entry(
    name: str,
    entry: dict,
    url: str,
    status: str,
    details: dict,
) -> dict:
    return {
        "path": name,
        "status": status,
        "url": url,
        "bytes": details.get("bytes"),
        "sha256": details.get("sha256"),
        "expected_sha256": entry.get("sha256"),
        "git_blob": entry.get("git_blob"),
        "git_blob_computed": details.get("git_blob_computed"),
        "git_blob_verified": details.get("git_blob_verified"),
    }


def fetch_candidate(
    candidate: str,
    dest_dir: str | os.PathLike,
    *,
    manifest_path: str | os.PathLike | None = None,
    base_url: str = HF_BASE_URL,
    opener: Callable[..., Any] | None = None,
) -> int:
    """Download and verify every manifest file into ``dest_dir``.

    Returns the process exit code (0 ok, 1 error).  The report is written to
    ``dest_dir/fetch-report.json`` on success and on a per-file failure.
    """
    if candidate not in CANDIDATE_MANIFESTS:
        raise FetchError(f"unknown candidate {candidate!r}")
    manifest_file = (
        os.fspath(manifest_path)
        if manifest_path is not None
        else os.path.join(MANIFESTS_DIR, CANDIDATE_MANIFESTS[candidate])
    )
    manifest = onnx_candidate.load_manifest(manifest_file)

    dest = os.fspath(dest_dir)
    try:
        os.makedirs(dest, exist_ok=True)
    except OSError as exc:
        raise FetchError(f"cannot create destination directory {dest}: {exc}") from exc
    if not os.path.isdir(dest):
        raise FetchError(f"destination is not a directory: {dest}")

    model_id = manifest["model_id"]
    revision = manifest["revision"]
    report: dict[str, Any] = {
        "format": REPORT_FORMAT,
        "candidate": candidate,
        "manifest": manifest_file,
        "model_id": model_id,
        "revision": revision,
        "base_url": base_url,
        "status": "OK",
        "files": [],
    }

    base = base_url.rstrip("/")
    for name, entry in manifest["files"].items():
        relative_url = (
            f"{model_id}/resolve/{revision}/"
            f"{urllib.parse.quote(name, safe='/')}"
        )
        url = f"{base}/{relative_url}"
        target = os.path.join(dest, name)
        parent = os.path.dirname(target)
        if parent:
            try:
                os.makedirs(parent, exist_ok=True)
            except OSError as exc:
                report["status"] = "FAILED"
                report["error"] = f"cannot create directory {parent}: {exc}"
                _write_report(dest, report)
                print(f"ERROR {name}: {exc}", file=sys.stderr)
                return 1

        _remove_stale_temp_files(
            parent or dest, os.path.basename(name)
        )

        # A present file with a valid pin is skipped; a stale/bad one is
        # deleted before downloading again.
        if os.path.isfile(target):
            ok, reason, details = _check_fetched_file(target, entry)
            if ok:
                report["files"].append(
                    _file_report_entry(name, entry, url, "skipped", details)
                )
                if entry.get("sha256") is None:
                    print(f"SHA256 {name} {details['sha256']}")
                print(f"SKIP {name}: already present and verified")
                continue
            print(f"REMOVE {name}: present file failed verification ({reason})")
            _remove_if_exists(target)
        elif os.path.lexists(target):
            report["status"] = "FAILED"
            report["error"] = f"target exists and is not a regular file: {target}"
            report["files"].append(
                _file_report_entry(name, entry, url, "failed", {})
            )
            _write_report(dest, report)
            print(f"ERROR {name}: target exists and is not a regular file", file=sys.stderr)
            return 1

        temp_path = os.path.join(
            parent or dest, f".{os.path.basename(name)}.tmp-{os.getpid()}"
        )
        try:
            print(f"FETCH {name} from {url}")
            _download(url, temp_path, opener)
            ok, reason, details = _check_fetched_file(temp_path, entry)
            if not ok:
                raise FetchError(reason)
            os.replace(temp_path, target)
        except Exception as exc:
            _remove_if_exists(temp_path)
            # Never keep a file that failed verification.
            if os.path.isfile(target):
                _remove_if_exists(target)
            failed_entry = _file_report_entry(name, entry, url, "failed", {})
            failed_entry["error"] = str(exc)
            report["files"].append(failed_entry)
            report["status"] = "FAILED"
            report["error"] = f"{name}: {exc}"
            try:
                _write_report(dest, report)
            except OSError:
                pass
            print(f"ERROR {name}: {exc}", file=sys.stderr)
            return 1

        report["files"].append(
            _file_report_entry(name, entry, url, "downloaded", details)
        )
        if entry.get("sha256") is None:
            print(f"SHA256 {name} {details['sha256']}")
        print(
            f"OK {name}: sha256 {details['sha256']}, {details['bytes']} bytes"
        )

    _write_report(dest, report)
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fetch_candidate.py",
        description="Download and verify a WP-4c candidate's pinned files.",
    )
    parser.add_argument(
        "--candidate",
        required=True,
        choices=sorted(CANDIDATE_MANIFESTS),
        help="candidate code (d1 or d2)",
    )
    parser.add_argument("--dest", required=True, help="destination directory")
    parser.add_argument(
        "--manifest",
        default=None,
        help="optional manifest path override (test seam)",
    )
    parser.add_argument(
        "--base-url",
        default=HF_BASE_URL,
        help="optional model host override (test seam; default huggingface.co)",
    )
    return parser


def main(
    argv: list[str] | None = None,
    *,
    opener: Callable[..., Any] | None = None,
) -> int:
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = exc.code
        if code is None:
            return 0
        return code if isinstance(code, int) else 2
    try:
        return fetch_candidate(
            args.candidate,
            args.dest,
            manifest_path=args.manifest,
            base_url=args.base_url,
            opener=opener,
        )
    except FetchError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
