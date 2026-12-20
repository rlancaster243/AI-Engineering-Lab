#!/usr/bin/env python3
"""Check the frozen Lab 01 evidence copy against MANIFEST.sha256 (stdlib only).

Exit 0: every listed file is present and matches, no unlisted file present.
Exit 1: a listed file is missing, a sha256 differs, a manifest line is
        malformed (including a carriage return) or the manifest has no entries,
        an unlisted file or a symlink is present, or a --source-ref mismatch.
Exit 2: the manifest is missing or unreadable, or --source-ref is invalid.

Manifest line: <sha256><two spaces><frozen path><TAB><source path at base commit>
The script never reads lab-01-document-assistant/ from disk. With --source-ref
it compares each copy with `git cat-file blob <ref>:<source path>`.
"""
import argparse
import hashlib
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
REF_RE = re.compile(r"^[0-9a-f]{7,40}$")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=os.path.join(HERE, "lab-01"),
                    help="directory holding the frozen copy (default: frozen/lab-01 next to this script)")
    ap.add_argument("--manifest", default=None,
                    help="manifest path (default: <root>/MANIFEST.sha256)")
    ap.add_argument("--source-ref", default=None,
                    help="git ref; also compare each copy with git cat-file blob <ref>:<source path> (hex commit id, 7-40 chars)")
    ap.add_argument("--repo", default=None,
                    help="git working directory for --source-ref (default: this script's directory)")
    args = ap.parse_args()
    if args.source_ref is not None and not REF_RE.match(args.source_ref):
        print(f"ERROR invalid --source-ref (need ^[0-9a-f]{{7,40}}$): {args.source_ref}")
        return 2

    root = args.root
    manifest = args.manifest or os.path.join(root, "MANIFEST.sha256")
    try:
        with open(manifest, "r", encoding="utf-8", newline="") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        print(f"ERROR manifest unreadable: {manifest}: {e}")
        return 2

    problems = 0
    listed = set()
    entries = []
    for n, line in enumerate(text.split("\n"), 1):
        if line == "":
            continue
        if "\r" in line:
            print(f"MALFORMED manifest line {n}: carriage return")
            problems += 1
            continue
        head, sep, src = line.partition("\t")
        sha, sep2, rel = head.partition("  ")
        if not sep or not sep2 or not SHA_RE.match(sha) or not rel or not src or rel.startswith("/") or ".." in rel.split("/"):
            print(f"MALFORMED manifest line {n}")
            problems += 1
            continue
        if rel in listed:
            print(f"MALFORMED manifest line {n}: duplicate path {rel}")
            problems += 1
            continue
        if src != "lab-01-document-assistant/" + rel:
            print(f"MALFORMED manifest line {n}: source path")
            problems += 1
            continue
        listed.add(rel)
        entries.append((sha, rel, src))

    if not entries:
        print("EMPTY manifest: no entries")
        problems += 1

    for sha, rel, src in entries:
        path = os.path.join(root, rel)
        parts = rel.split("/")
        link = next(("/".join(parts[:i + 1]) for i in range(len(parts))
                     if os.path.islink(os.path.join(root, *parts[:i + 1]))), None)
        if link is not None:
            print(f"SYMLINK {link}")
            problems += 1
            continue
        if not os.path.isfile(path):
            print(f"MISSING {rel}")
            problems += 1
            continue
        actual = sha256_file(path)
        if actual != sha:
            print(f"MISMATCH {rel} manifest={sha} actual={actual}")
            problems += 1
        if args.source_ref:
            r = subprocess.run(["git", "cat-file", "blob", f"{args.source_ref}:{src}"],
                               capture_output=True, cwd=args.repo or HERE)
            if r.returncode != 0:
                print(f"SOURCE-UNREADABLE {src} at {args.source_ref}")
                problems += 1
            elif hashlib.sha256(r.stdout).hexdigest() != sha:
                print(f"SOURCE-MISMATCH {rel} vs {args.source_ref}:{src}")
                problems += 1

    manifest_abs = os.path.abspath(manifest)

    def walk_error(e):
        nonlocal problems
        print(f"WALK-ERROR {e}")
        problems += 1

    for dirpath, dirs, files in os.walk(root, onerror=walk_error):
        for d in dirs:
            full = os.path.join(dirpath, d)
            if os.path.islink(full):
                print(f"SYMLINK {os.path.relpath(full, root).replace(os.sep, '/')}")
                problems += 1
        for name in files:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            if os.path.islink(full):
                if rel in listed:
                    continue  # already reported above
                print(f"SYMLINK {rel}")
                problems += 1
                continue
            if os.path.abspath(full) == manifest_abs:
                continue
            if rel not in listed:
                print(f"UNLISTED {rel}")
                problems += 1

    status = "OK" if problems == 0 else "FAIL"
    print(f"{status}: {len(entries)} listed files, {problems} problem(s)")
    return 0 if problems == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
