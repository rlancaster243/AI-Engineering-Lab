import json
import os
import subprocess
import sys
import tempfile
import unittest

import testsupport as ts
import run_lab05_wp2 as cmd
import validate

SCRIPT = os.path.join(ts.SRC, "run_lab05_wp2.py")
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")


def run(out, *extra, cwd=None):
    return subprocess.run([sys.executable, "-B", SCRIPT, "--out", out] + list(extra),
                          capture_output=True, text=True, env=ENV, cwd=cwd)


def read(path, mode="rb"):
    with open(path, mode) as f:
        return f.read()


def snapshot(d):
    return {n: read(os.path.join(d, n)) for n in sorted(os.listdir(d))}


class Command(unittest.TestCase):
    def test_refuses_when_check_frozen_fails(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as out:
            ts.make_frozen(root, {"a.txt": b"one\n"})
            with open(os.path.join(root, "a.txt"), "wb") as f:  # change a file after the manifest
                f.write(b"two\n")
            p = run(out, "--frozen-root", root)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("REFUSING", p.stderr)
            self.assertEqual(os.listdir(out), [])

    def test_refuses_another_tree_with_its_own_matching_manifest(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as out:
            ts.make_frozen(root, {"a.txt": b"one\n"})  # consistent tree, check_frozen passes on it, manifest differs
            p = run(out, "--frozen-root", root)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("REFUSING", p.stderr)
            self.assertIn("pinned", p.stderr)
            self.assertEqual(os.listdir(out), [])

    def test_pinned_manifest_sha256_matches_committed_manifest(self):
        self.assertEqual(cmd.PINNED_MANIFEST_SHA256, ts.evidence.Evidence().manifest_sha256)

    def test_refuses_on_missing_frozen_file(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as out:
            ts.make_frozen(root, {"a.txt": b"one\n"})
            os.remove(os.path.join(root, "a.txt"))
            p = run(out, "--frozen-root", root)
            self.assertNotEqual(p.returncode, 0)
            self.assertEqual(os.listdir(out), [])

    def test_refuses_when_a_scored_file_is_changed_in_a_frozen_copy(self):
        # Real frozen tree copied to scratch, one byte changed in the scored rank file.
        import shutil
        with tempfile.TemporaryDirectory() as scratch, tempfile.TemporaryDirectory() as out:
            root = os.path.join(scratch, "lab-01")
            shutil.copytree(os.path.join(ts.LAB, "frozen", "lab-01"), root)
            p = os.path.join(root, "wp8", "output", "rank.opt1.jsonl")
            b = bytearray(read(p))
            b[b.index(b'"gold_rank":1') + 12] = ord("2")
            with open(p, "wb") as f:
                f.write(bytes(b))
            r = run(out, "--frozen-root", root)
            self.assertNotEqual(r.returncode, 0)
            self.assertEqual(os.listdir(out), [])

    def test_check_frozen_gate_refuses_a_changed_unscored_file(self):
        # Real frozen tree copied to scratch, manifest unchanged, one manifest-listed
        # file the scorers never read is changed. The pin passes; only check_frozen can refuse.
        import shutil
        with tempfile.TemporaryDirectory() as scratch, tempfile.TemporaryDirectory() as out:
            root = os.path.join(scratch, "lab-01")
            shutil.copytree(os.path.join(ts.LAB, "frozen", "lab-01"), root)
            p = os.path.join(root, "wp8", "output", "rank.A6.jsonl")
            with open(p, "ab") as f:
                f.write(b"\n")
            r = run(out, "--frozen-root", root)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("check_frozen.py exit", r.stderr)
            self.assertNotIn("pinned", r.stderr)
            self.assertEqual(os.listdir(out), [])

    def test_full_run_is_deterministic_and_valid(self):
        with tempfile.TemporaryDirectory() as o1, tempfile.TemporaryDirectory() as o2, tempfile.TemporaryDirectory() as elsewhere:
            a = run(o1)
            b = run(o2, cwd=elsewhere)  # runs from another working directory
            self.assertEqual(a.returncode, 0, a.stderr)
            self.assertEqual(b.returncode, 0, b.stderr)
            s1, s2 = snapshot(o1), snapshot(o2)
            self.assertEqual(s1, s2)
            self.assertEqual(len(s1), 5)
            self.assertEqual(validate.main([os.path.join(o1, n) for n in s1 if n.startswith("diff-")]), 0)
            for data in s1.values():
                text = data.decode()
                self.assertNotIn(o1, text)
                self.assertNotIn(ts.LAB, text)
            self.assertNotIn("blended", a.stdout.lower())

    def test_default_baseline_records_agree_with_frozen_counts(self):
        with tempfile.TemporaryDirectory() as o:
            self.assertEqual(run(o).returncode, 0)
            base = json.loads(read(os.path.join(o, "run-lab01-wp8-retrieval-best-arm.json")))
            self.assertEqual(base["per_dimension_counts"], {"retrieval_hit": {"hit": 45, "miss": 31, "n": 76}})
            q = [r for r in base["results"] if r["subset"] == "Q"]
            self.assertEqual((sum(r["value"] == "hit" for r in q), len(q)), (10, 16))
            grd = json.loads(read(os.path.join(o, "run-lab01-wp6-generator-grounding.json")))
            self.assertEqual(sorted(grd["per_dimension_counts"]), ["citation_valid", "grounding"])
            d = json.loads(read(os.path.join(o, "diff-lab05-wp2-lab01-frozen-best-arm-vs-lab01-wp8-retrieval-best-arm.json")))
            self.assertEqual(d["per_dimension"]["retrieval_hit"]["unchanged"], 76)

    def test_other_subject_shows_changes(self):
        with tempfile.TemporaryDirectory() as o:
            r = run(o, "--subject-rank", "wp8/output/rank.A0.jsonl")
            self.assertEqual(r.returncode, 0, r.stderr)
            name = [n for n in os.listdir(o) if n.startswith("diff-") and "retrieval" in n][0]
            d = json.loads(read(os.path.join(o, name)))
            c = d["per_dimension"]["retrieval_hit"]
            self.assertGreater(c["improved"] + c["regressed"], 0)
            self.assertEqual(sum(c.values()), 76)
            self.assertEqual(validate.main([os.path.join(o, n) for n in os.listdir(o) if n.startswith("diff-")]), 0)

    def test_unlisted_subject_is_refused(self):
        with tempfile.TemporaryDirectory() as o:
            r = run(o, "--subject-rank", "wp8/output/not-in-manifest.jsonl")
            self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
