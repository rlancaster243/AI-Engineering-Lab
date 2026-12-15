"""Pin checks for the model runtime and the CI workflow (WP-4, integrator).

Standard library only; no network. Fails if the runtime pins in requirements.txt,
requirements-lock.txt and embedder/model-manifest.json disagree, if any of them is
not an exact == pin, or if the CI file stops being read-only with no secrets, or
if an action added by WP-4 is not pinned to a full commit sha.
"""

import json
import re
import unittest
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
REPO = LAB.parent
RUNTIME = ("onnxruntime", "tokenizers", "numpy")


def _pins(path):
    pins = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([A-Za-z0-9_.!+-]+)", line)
        if not match:
            raise AssertionError(f"{path.name}: not an exact == pin: {line!r}")
        pins[match.group(1).lower()] = match.group(2)
    return pins


class RuntimePinTests(unittest.TestCase):
    def test_requirements_lock_and_manifest_pin_the_same_versions(self):
        manifest = json.loads(
            (LAB / "embedder" / "model-manifest.json").read_text(encoding="utf-8")
        )["runtime"]
        requirements = _pins(LAB / "embedder" / "requirements.txt")
        lock = _pins(LAB / "embedder" / "requirements-lock.txt")
        for name in RUNTIME:
            with self.subTest(package=name):
                self.assertIn(name, requirements)
                self.assertIn(name, lock)
                self.assertEqual(requirements[name], manifest[name])
                self.assertEqual(lock[name], manifest[name])

    def test_onnxruntime_and_tokenizers_are_exactly_pinned(self):
        lock = _pins(LAB / "embedder" / "requirements-lock.txt")
        self.assertEqual(lock["onnxruntime"], "1.32.0")
        self.assertEqual(lock["tokenizers"], "0.23.3")

    def test_every_lock_entry_is_an_exact_pin(self):
        self.assertGreaterEqual(len(_pins(LAB / "embedder" / "requirements-lock.txt")), 10)


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = (REPO / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")

    def test_read_only_and_no_secrets(self):
        self.assertRegex(self.text, r"(?m)^permissions:\n  contents: read\n")
        self.assertNotIn("secrets.", self.text)
        self.assertNotIn("pull_request_target", self.text)

    def test_only_the_one_workflow_file_exists(self):
        names = sorted(p.name for p in (REPO / ".github" / "workflows").iterdir())
        self.assertEqual(names, ["ci.yml"])

    def test_actions_added_by_wp4_are_pinned_to_full_shas(self):
        start = self.text.index("  pins-and-no-model-checks:")
        uses = re.findall(r"(?m)^\s*(?:-\s+)?uses:\s*(\S+)", self.text[start:])
        self.assertGreaterEqual(len(uses), 4)
        for use in uses:
            with self.subTest(uses=use):
                self.assertRegex(use, r"^[\w.-]+/[\w.-]+@[0-9a-f]{40}$")

    def test_real_model_job_is_conditional_and_caches_by_weights_sha(self):
        job = self.text[self.text.index("  real-model-check:"):]
        self.assertIn("steps.decide.outputs.run == 'true'", job)
        for path in (
            "embedder/model-manifest.json",
            "embedder/requirements.txt",
            "embedder/requirements-lock.txt",
            "store/output/pg43-chapters-1-5.store/manifest.json",
        ):
            self.assertIn(path, job)
        self.assertIn("jina-weights-", job)
        self.assertIn("Verify the weights hashes before use", job)


if __name__ == "__main__":
    unittest.main()
