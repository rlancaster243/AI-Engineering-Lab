#!/usr/bin/env python3
"""Check the ingested frozen copies of Labs 02, 03, and 04 against their manifests (stdlib only).

  python3 -B frozen/check_frozen_ingest.py [--frozen-dir DIR] [--source-ref REF [--repo DIR]]

For each of frozen/lab-02, frozen/lab-03, frozen/lab-04 it reads <lab>/MANIFEST.sha256 and checks
each listed copy against its manifest sha256.
Exit 0: every listed file of the three labs is present and matches, none is unlisted.
Exit 1: a listed file is missing or changed, a manifest line is malformed (including a carriage
        return, a duplicate path, a path outside the lab, or a source path that does not start
        with the lab folder name), a manifest has no entries, an unlisted file or a symlink is
        present, or a --source-ref comparison fails.
Exit 2: a manifest is missing or unreadable, or --source-ref is invalid.

Manifest line: <sha256><two spaces><frozen path under the lab folder><TAB><source path at the base>
The script never reads lab-02-*, lab-03-*, or lab-04-* from disk. With --source-ref it compares
each copy with `git cat-file blob <ref>:<source path>`; run it in a repository that holds the
commit (--repo DIR names that repository; a git archive export has no .git).
frozen/check_frozen.py checks frozen/lab-01 and is not changed.
"""
import argparse
import hashlib
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LABS = {"lab-02": "lab-02-voice-receptionist", "lab-03": "lab-03-invoice-processing",
        "lab-04": "lab-04-research-assistant"}
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
REF_RE = re.compile(r"^[0-9a-f]{7,40}$")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_manifest(text, prefix, out):
    """Return [(sha, frozen rel path, source path)]. Problems go to out (list of strings)."""
    entries, listed = [], set()
    for n, line in enumerate(text.split("\n"), 1):
        if line == "":
            continue
        if "\r" in line:
            out.append("MALFORMED manifest line %d: carriage return" % n)
            continue
        head, sep, src = line.partition("\t")
        sha, sep2, rel = head.partition("  ")
        if not sep or not sep2 or not SHA_RE.match(sha) or not rel or not src or rel.startswith("/") \
                or ".." in rel.split("/"):
            out.append("MALFORMED manifest line %d" % n)
            continue
        if rel in listed:
            out.append("MALFORMED manifest line %d: duplicate path %s" % (n, rel))
            continue
        if src != prefix + "/" + rel:
            out.append("MALFORMED manifest line %d: source path" % n)
            continue
        listed.add(rel)
        entries.append((sha, rel, src))
    return entries


def check_lab(frozen_dir, lab, source_ref=None, repo=None):
    """Check one lab. Returns (problem lines, number of listed files, manifest bytes or None)."""
    root = os.path.join(frozen_dir, lab)
    manifest = os.path.join(root, "MANIFEST.sha256")
    try:
        with open(manifest, "rb") as f:
            mbytes = f.read()
        text = mbytes.decode("utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return ["ERROR manifest unreadable: %s: %s" % (manifest, e)], 0, None
    out = []
    entries = parse_manifest(text, LABS[lab], out)
    if not entries:
        out.append("EMPTY manifest: no entries")
    listed = {rel for _, rel, _ in entries}
    for sha, rel, src in entries:
        parts = rel.split("/")
        link = next(("/".join(parts[:i + 1]) for i in range(len(parts))
                     if os.path.islink(os.path.join(root, *parts[:i + 1]))), None)
        if link is not None:
            out.append("SYMLINK %s" % link)
            continue
        path = os.path.join(root, *parts)
        if not os.path.isfile(path):
            out.append("MISSING %s" % rel)
            continue
        actual = sha256_file(path)
        if actual != sha:
            out.append("MISMATCH %s manifest=%s actual=%s" % (rel, sha, actual))
        if source_ref:
            r = subprocess.run(["git", "cat-file", "blob", "%s:%s" % (source_ref, src)],
                               capture_output=True, cwd=repo or HERE)
            if r.returncode != 0:
                out.append("SOURCE-UNREADABLE %s at %s" % (src, source_ref))
            elif hashlib.sha256(r.stdout).hexdigest() != sha:
                out.append("SOURCE-MISMATCH %s vs %s:%s" % (rel, source_ref, src))
    for dirpath, dirs, files in os.walk(root, onerror=lambda e: out.append("WALK-ERROR %s" % e)):
        for d in dirs:
            full = os.path.join(dirpath, d)
            if os.path.islink(full):
                out.append("SYMLINK %s" % os.path.relpath(full, root).replace(os.sep, "/"))
        for name in files:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            if os.path.islink(full):
                if rel not in listed:
                    out.append("SYMLINK %s" % rel)
            elif rel == "MANIFEST.sha256" and dirpath == root:
                continue
            elif rel not in listed:
                out.append("UNLISTED %s" % rel)
    return out, len(entries), mbytes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--frozen-dir", default=HERE, help="directory holding lab-02, lab-03, lab-04 (default: this script's directory)")
    ap.add_argument("--source-ref", default=None,
                    help="commit id (7-40 hex chars); also compare each copy with git cat-file blob <ref>:<source path>")
    ap.add_argument("--repo", default=None, help="git working directory for --source-ref (default: this script's directory)")
    a = ap.parse_args(argv)
    if a.source_ref is not None and not REF_RE.match(a.source_ref):
        print("ERROR invalid --source-ref (need ^[0-9a-f]{7,40}$): %s" % a.source_ref)
        return 2
    total, problems, unreadable = 0, 0, False
    for lab in sorted(LABS):
        out, n, mbytes = check_lab(a.frozen_dir, lab, a.source_ref, a.repo)
        total += n
        if mbytes is None:
            unreadable = True
        problems += len(out)
        for line in out:
            print("%s: %s" % (lab, line))
    status = "OK" if problems == 0 else "FAIL"
    print("%s: %d listed files in %d labs, %d problem(s)" % (status, total, len(LABS), problems))
    return 2 if unreadable else (0 if problems == 0 else 1)


if __name__ == "__main__":
    sys.exit(main())
