#!/usr/bin/env python3
"""WP-8 PR-size and blob checker (pre-registration 7.4 hard checks).

(1) added lines in ``git diff --numstat BASE...HEAD`` plus staged changes <= 7,500 (warn > 6,500);
(2) no staged / new file larger than 200 KB;
(3) no blob larger than 1 MB in ``git rev-list --objects BASE..HEAD`` (branch history).
Exit 1 on any failure.  Works on any git repo (``--repo``), so the can-fail suite uses a scratch tree.
Read-only git commands only.
"""
from __future__ import annotations

import argparse
import subprocess
import sys

LINE_CAP, LINE_WARN = 7500, 6500
FILE_CAP = 200 * 1024
BLOB_CAP = 1024 * 1024


def git(repo, *args, stdin=None):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, input=stdin)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {r.stderr.strip()}")
    return r.stdout


def numstat_added(text: str) -> int:
    total = 0
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) >= 3 and parts[0].isdigit():  # binary files show '-'
            total += int(parts[0])
    return total


def check(repo: str, base: str) -> dict:
    problems, warns = [], []
    committed = numstat_added(git(repo, "diff", "--numstat", f"{base}...HEAD"))
    staged = numstat_added(git(repo, "diff", "--numstat", "--cached"))
    added = committed + staged
    if added > LINE_CAP:
        problems.append(f"added lines {added} > {LINE_CAP}")
    elif added > LINE_WARN:
        warns.append(f"added lines {added} > {LINE_WARN}: stop adding evidence")
    # (2) staged or new (untracked, not ignored) files, and files added on the branch
    paths = set(git(repo, "diff", "--name-only", "--diff-filter=AM", "--cached").splitlines())
    paths |= set(git(repo, "ls-files", "--others", "--exclude-standard").splitlines())
    paths |= set(git(repo, "diff", "--name-only", "--diff-filter=AM", f"{base}...HEAD").splitlines())
    big_files = []
    import os
    for p in sorted(paths):
        fp = os.path.join(repo, p)
        if os.path.isfile(fp) and os.path.getsize(fp) > FILE_CAP:
            big_files.append((p, os.path.getsize(fp)))
    for p, s in big_files:
        problems.append(f"file {p} is {s} B > {FILE_CAP}")
    # (3) blobs in branch history
    objs = git(repo, "rev-list", "--objects", f"{base}..HEAD")
    shas = [ln.split(" ", 1)[0] for ln in objs.splitlines() if ln.strip()]
    big_blobs = []
    if shas:
        out = git(repo, "cat-file", "--batch-check=%(objecttype) %(objectname) %(objectsize)",
                  stdin="\n".join(shas) + "\n")
        names = {ln.split(" ", 1)[0]: (ln.split(" ", 1)[1] if " " in ln else "") for ln in objs.splitlines()}
        for ln in out.splitlines():
            typ, sha, size = ln.split()
            if typ == "blob" and int(size) > BLOB_CAP:
                big_blobs.append((sha, int(size), names.get(sha, "")))
    for sha, size, name in big_blobs:
        problems.append(f"blob {sha[:12]} {name} is {size} B > {BLOB_CAP}")
    return {"added_lines": added, "committed": committed, "staged": staged, "big_files": big_files,
            "big_blobs": big_blobs, "warnings": warns, "problems": problems, "ok": not problems}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--base", default="origin/main")
    a = ap.parse_args(argv)
    res = check(a.repo, a.base)
    print(f"added_lines={res['added_lines']} (committed {res['committed']} + staged {res['staged']}) cap={LINE_CAP}")
    for w in res["warnings"]:
        print("WARN:", w)
    for p in res["problems"]:
        print("FAIL:", p)
    print("check_pr_size:", "OK" if res["ok"] else "FAILED")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
