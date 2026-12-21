"""WP-6: committed base copies used by proof (a) match the pinned sha256 and, when a repository
holds the base commit, the git blobs."""
import hashlib
import os
import subprocess
import unittest

import testsupport  # noqa: F401
import canfail_lab05_wp6 as cf

BASE = "c9e108bc20bfd83a5a5761248265b3b7c836916f"


class BaseCopies(unittest.TestCase):
    def test_sha_pinned(self):
        for rel, sha in cf.BASE_SHA.items():
            p = os.path.join(cf.LAB, *cf.BASE_DIR.split("/"), os.path.basename(rel) + ".base")
            with open(p, "rb") as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(), sha)

    def test_match_git_blob_when_available(self):
        for rel in cf.BASE_SHA:
            g = subprocess.run(["git", "show", "%s:./%s" % (BASE, rel)], capture_output=True, cwd=cf.LAB)
            if g.returncode != 0:
                self.skipTest("no repository holds the base commit")
            p = os.path.join(cf.LAB, *cf.BASE_DIR.split("/"), os.path.basename(rel) + ".base")
            with open(p, "rb") as f:
                self.assertEqual(f.read(), g.stdout)

    def test_proof_a_needs_no_git(self):
        import inspect
        self.assertNotIn("git", inspect.getsource(cf.proof_a).replace("git show", ""))


if __name__ == "__main__":
    unittest.main()
