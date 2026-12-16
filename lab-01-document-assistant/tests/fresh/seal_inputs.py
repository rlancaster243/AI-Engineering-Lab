#!/usr/bin/env python3
"""Seal (and later list) the inputs of the fresh-set writer and auditor sessions (WP-4c, step 1).

  seal_inputs.py seal  --root ROOT --lab LAB_DIR --assignments FILE --role writer|auditor --out MANIFEST
      For every session listed in FILE with the given role: hash every file in ROOT/<label>/ (outside out/),
      require that each one is byte-identical to a committed repository file (table below), and write MANIFEST
      (canonical JSON). Fails if a session directory holds any file the table does not know, or an unexpected entry.
  seal_inputs.py final --root ROOT --out FILE
      After the sessions: list every file under every ROOT/<label>/ (including out/) with size and sha256, and the
      entries of ROOT itself, for the isolation audit.

Reads only the files named above. Never reads a retrieval result. Standard library only.
"""
import argparse, hashlib, json, os, sys
from pathlib import Path

FORMAT = "lab01-wp4c-inputs-v1"
CORPUS = "tests/corpus/pg43-chapters-1-5.txt"
SOURCES = {
    "writer": {
        "RULES.md": "tests/fresh/WRITER-RULES.md",
        "EXCLUDE.txt": "tests/fresh/EXCLUDE.txt",
        "paras.py": "tests/fresh/paras.py",
        "corpus/pg43-chapters-1-5.txt": CORPUS,
    },
    "auditor": {
        "RULES.md": "tests/fresh/AUDIT-RULES.md",
        "paras.py": "tests/fresh/paras.py",
        "corpus/pg43-chapters-1-5.txt": CORPUS,
        "questions.json": "tests/fresh/audit-inputs/{label}-questions.json",
    },
}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 16), b""):
            h.update(block)
    return h.hexdigest()


def walk(base):
    """Relative file paths under base (sorted, forward slashes); symlinks are refused."""
    out = []
    for dirpath, dirnames, filenames in os.walk(base):
        for name in dirnames + filenames:
            if os.path.islink(os.path.join(dirpath, name)):
                raise SystemExit("symlink found: " + os.path.join(dirpath, name))
        for name in filenames:
            out.append(os.path.relpath(os.path.join(dirpath, name), base).replace(os.sep, "/"))
    return sorted(out)


def seal(args):
    lab = Path(args.lab)
    spec = json.load(open(args.assignments, encoding="utf-8"))
    sessions = []
    for s in spec["sessions"]:
        if s["role"] != args.role:
            continue
        d = Path(args.root) / s["label"]
        if not d.is_dir():
            raise SystemExit("missing session directory " + str(d))
        table = {k: v.format(label=s["label"]) for k, v in SOURCES[args.role].items()}
        files = [f for f in walk(d) if not f.startswith("out/")]
        entries = sorted(p.name for p in d.iterdir())
        if sorted(set(e.split("/")[0] for e in files + ["out/x"])) != entries:
            raise SystemExit("unexpected entries in " + str(d) + ": " + str(entries))
        if sorted(files) != sorted(table):
            raise SystemExit("files in %s differ from the table: %s" % (d, files))
        listed = []
        for rel in files:
            repo = lab / table[rel]
            digest = sha256_file(d / rel)
            if digest != sha256_file(repo):
                raise SystemExit("%s/%s differs from repository file %s" % (d, rel, table[rel]))
            listed.append({"path": rel, "bytes": (d / rel).stat().st_size, "sha256": digest, "repo_source": table[rel]})
        sessions.append({"label": s["label"], "role": s["role"], "dir": str(d), "assignment": {k: v for k, v in s.items() if k not in ("label", "role")}, "files": listed, "out_dir_files_at_seal": sorted(f for f in walk(d) if f.startswith("out/"))})
    canary = Path(args.root) / "CANARY.txt"
    manifest = {
        "format": FORMAT,
        "role": args.role,
        "root": str(args.root),
        "root_entries_at_seal": sorted(p.name for p in Path(args.root).iterdir()),
        "canary": {"path": str(canary), "token": spec["canary_token"], "file_sha256": sha256_file(canary)},
        "sessions": sessions,
    }
    Path(args.out).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("sealed %d %s sessions into %s" % (len(sessions), args.role, args.out))


def final(args):
    root = Path(args.root)
    out = {"format": FORMAT + "-final", "root": str(root), "root_entries": sorted(p.name for p in root.iterdir()), "dirs": {}}
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        out["dirs"][d.name] = [{"path": f, "bytes": (d / f).stat().st_size, "sha256": sha256_file(d / f)} for f in walk(d)]
    Path(args.out).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("listed %d directories into %s" % (len(out["dirs"]), args.out))


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("seal")
    a.add_argument("--root", required=True); a.add_argument("--lab", required=True)
    a.add_argument("--assignments", required=True); a.add_argument("--role", choices=("writer", "auditor"), required=True)
    a.add_argument("--out", required=True)
    b = sub.add_parser("final")
    b.add_argument("--root", required=True); b.add_argument("--out", required=True)
    args = p.parse_args(argv)
    {"seal": seal, "final": final}[args.cmd](args)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
