import os
import shutil
import tempfile
import unittest

import testsupport as ts
import evidence


class EvidenceRead(unittest.TestCase):
    def test_read_rechecks_sha256_after_construction(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = os.path.join(scratch, "lab-01")
            ts.make_frozen(root, {"a.txt": b"one\n", "b.txt": b"two\n"})
            ev = evidence.Evidence(root)
            self.assertEqual(ev.read("a.txt"), b"one\n")
            with open(os.path.join(root, "b.txt"), "wb") as f:  # changed after the manifest was read
                f.write(b"TWO\n")
            with self.assertRaises(evidence.EvidenceError):
                ev.read("b.txt")
            with self.assertRaises(evidence.EvidenceError):
                ev.read("not-listed.txt")

    def test_real_tree_copy_changed_file_raises(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = os.path.join(scratch, "lab-01")
            shutil.copytree(os.path.join(ts.LAB, "frozen", "lab-01"), root)
            ev = evidence.Evidence(root)
            p = os.path.join(root, "wp8", "output", "rank.opt1.jsonl")
            with open(p, "ab") as f:
                f.write(b" ")
            with self.assertRaises(evidence.EvidenceError):
                ev.read("wp8/output/rank.opt1.jsonl")


if __name__ == "__main__":
    unittest.main()
