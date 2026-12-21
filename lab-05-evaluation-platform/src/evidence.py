"""Read frozen Lab 01 evidence only through MANIFEST.sha256, hash-checked.

Never opens lab-01-document-assistant/. Each read verifies the sha256 of the
bytes it parses, so a file changed after check_frozen.py is still caught.
"""
import hashlib
import json
import os

LAB_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_ROOT = os.path.join(LAB_DIR, "frozen", "lab-01")
CHECK_SCRIPT = os.path.join(LAB_DIR, "frozen", "check_frozen.py")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


class EvidenceError(Exception):
    pass


class Evidence:
    def __init__(self, root=DEFAULT_ROOT):
        self.root = root
        mpath = os.path.join(root, "MANIFEST.sha256")
        try:
            with open(mpath, "rb") as f:
                mbytes = f.read()
            text = mbytes.decode("utf-8")
        except (OSError, UnicodeDecodeError) as e:
            raise EvidenceError("manifest unreadable: %s" % e)
        self.manifest_sha256 = sha256_bytes(mbytes)
        self.listed = {}
        for line in text.split("\n"):
            if not line:
                continue
            head, _, _src = line.partition("\t")
            sha, _, rel = head.partition("  ")
            if len(sha) != 64 or not rel:
                raise EvidenceError("malformed manifest line")
            self.listed[rel] = sha
        self._used = {}

    def read(self, rel):
        if rel not in self.listed:
            raise EvidenceError("not in manifest, not evidence: %s" % rel)
        try:
            with open(os.path.join(self.root, *rel.split("/")), "rb") as f:
                data = f.read()
        except OSError as e:
            raise EvidenceError("evidence unreadable: %s: %s" % (rel, e))
        actual = sha256_bytes(data)
        if actual != self.listed[rel]:
            raise EvidenceError("sha256 differs from manifest: %s" % rel)
        self._used[rel] = actual
        return data

    def json(self, rel):
        return json.loads(self.read(rel).decode("utf-8"))

    def jsonl(self, rel):
        out = []
        for line in self.read(rel).decode("utf-8").split("\n"):
            if line.strip():
                out.append(json.loads(line))
        return out

    def sha_of(self, rel):
        if rel not in self._used:
            self.read(rel)
        return self._used[rel]
