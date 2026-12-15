#!/usr/bin/env python3
"""One-time manual downloader for the pinned local embedding model (WP-3).

Usage:
    python3 fetch_model.py DEST_DIR

Standard library only (urllib). No test calls the network; this tool is meant
to be run manually once on the machine that runs ingest. It downloads every
file listed in ``model-manifest.json`` from the pinned model revision, verifies
each file's sha256 and byte size, skips files already present with the right
hash, and deletes a file that fails verification.
"""

from __future__ import annotations

import hashlib
import os
import sys
import urllib.request

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from embedder import ModelUnavailableError, load_manifest  # noqa: E402

USAGE = "usage: python3 fetch_model.py DEST_DIR"


class _VerificationError(Exception):
    """A downloaded file failed its manifest verification."""


def sha256_file(path: str | os.PathLike) -> str:
    """Return the lowercase hex sha256 digest of the file at ``path``."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_file(path: str | os.PathLike, sha256: str, size: int) -> bool:
    """Return True if ``path`` exists, has ``size`` bytes and ``sha256`` digest."""
    try:
        if not os.path.isfile(path):
            return False
        if os.path.getsize(path) != size:
            return False
        return sha256_file(path) == sha256
    except (OSError, TypeError, ValueError):
        return False


def _download(url: str, dest_path: str) -> None:
    response = urllib.request.urlopen(url)
    try:
        with open(dest_path, "wb") as handle:
            while True:
                block = response.read(1024 * 1024)
                if not block:
                    break
                handle.write(block)
    finally:
        close = getattr(response, "close", None)
        if close is not None:
            close()


def _remove_if_exists(path: str) -> None:
    try:
        if os.path.isfile(path) or os.path.islink(path):
            os.remove(path)
    except OSError:
        pass


def main(argv: list[str] | None = None) -> int:
    """Download and verify the manifest files into argv[0]; return exit code."""
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        print(USAGE, file=sys.stderr)
        return 2

    dest_dir = argv[0]
    try:
        manifest = load_manifest()
    except ModelUnavailableError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    try:
        os.makedirs(dest_dir, exist_ok=True)
    except OSError as exc:
        print(f"ERROR {dest_dir}: {exc}", file=sys.stderr)
        return 1
    if not os.path.isdir(dest_dir):
        print(f"ERROR {dest_dir}: not a directory", file=sys.stderr)
        return 1

    model_id = manifest["model_id"]
    revision = manifest["revision"]
    files = manifest["files"]

    for name, entry in files.items():
        if os.path.basename(name) != name or name in (".", ".."):
            print(f"ERROR: invalid file name in manifest: {name!r}", file=sys.stderr)
            return 1
        expected_hash = entry["sha256"]
        expected_size = entry["bytes"]
        target = os.path.join(dest_dir, name)

        if os.path.isfile(target) and verify_file(
            target, expected_hash, expected_size
        ):
            print(f"SKIP {name}: already present with matching sha256 and size")
            continue

        url = f"https://huggingface.co/{model_id}/resolve/{revision}/{name}"
        temp_path = os.path.join(dest_dir, f".{name}.tmp-{os.getpid()}")
        try:
            print(f"FETCH {name} from {url}")
            _download(url, temp_path)
            if not verify_file(temp_path, expected_hash, expected_size):
                raise _VerificationError(
                    f"downloaded file failed verification "
                    f"(expected sha256 {expected_hash}, {expected_size} bytes)"
                )
            os.replace(temp_path, target)
            print(f"OK {name}: sha256 {expected_hash}, {expected_size} bytes")
        except Exception as exc:
            _remove_if_exists(temp_path)
            # Refuse to keep a file that fails verification, including a stale
            # bad copy that was already present at the target path.
            if os.path.isfile(target) and not verify_file(
                target, expected_hash, expected_size
            ):
                _remove_if_exists(target)
            print(f"ERROR {name}: {exc}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
