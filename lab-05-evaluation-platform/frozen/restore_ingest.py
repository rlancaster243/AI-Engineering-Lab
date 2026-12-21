#!/usr/bin/env python3
"""Restore the untracked ingest copies of Labs 02, 03, and 04 from the base commit (stdlib only).

  python3 -B frozen/restore_ingest.py [--commit ID] [--repo DIR] [--frozen-dir DIR]

For each manifest line of frozen/lab-02, lab-03, lab-04 it runs
`git show <commit>:<source path>` and writes the bytes (binary-safe) to
frozen/lab-0N/<frozen path>. It reads Labs 02 to 04 only through git at the pinned commit,
never from a live folder. Run it in a repository that holds the commit (a git archive export
has no .git: restore in a repository, then copy the files into the export at the same paths).
Then run `python3 -B frozen/check_frozen_ingest.py`; each copy must match its manifest sha256.
Exit 0 all written, 1 a file could not be read from git, 2 usage or manifest error.
"""
import argparse
import os
import subprocess
import sys

import check_frozen_ingest as chk

BASE_COMMIT = "c9e108bc20bfd83a5a5761248265b3b7c836916f"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--commit", default=BASE_COMMIT)
    ap.add_argument("--repo", default=None, help="git working directory (default: this script's directory)")
    ap.add_argument("--frozen-dir", default=chk.HERE)
    a = ap.parse_args(argv)
    if not chk.REF_RE.match(a.commit):
        print("ERROR invalid --commit")
        return 2
    bad = 0
    for lab in sorted(chk.LABS):
        mpath = os.path.join(a.frozen_dir, lab, "MANIFEST.sha256")
        try:
            with open(mpath, "r", encoding="utf-8", newline="") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError) as e:
            print("ERROR manifest unreadable: %s: %s" % (mpath, e))
            return 2
        probs = []
        entries = chk.parse_manifest(text, chk.LABS[lab], probs)
        if probs:
            print("ERROR %s: %s" % (lab, "; ".join(probs)))
            return 2
        for _sha, rel, src in entries:
            r = subprocess.run(["git", "show", "%s:%s" % (a.commit, src)], capture_output=True, cwd=a.repo or chk.HERE)
            if r.returncode != 0:
                print("UNREADABLE %s at %s" % (src, a.commit))
                bad += 1
                continue
            dest = os.path.join(a.frozen_dir, lab, *rel.split("/"))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "wb") as f:
                f.write(r.stdout)
            print("restored %s/%s" % (lab, rel))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
