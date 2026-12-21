"""Reusable error-behavior contract mixin for WP-4 search adapters."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

WP4_DIR = Path(__file__).resolve().parent
SRC_DIR = WP4_DIR.parents[1] / "src"
for path in (str(WP4_DIR), str(SRC_DIR)):
    if path not in sys.path:
        sys.path.insert(0, str(path))

from search_adapter import FakeAdapter, safe_search, validate_hits
from test_adapter_contract import make_temp_corpus
import wp4_loop


class _TransformSearchAdapter:
    """Delegate adapter name and call base.search(query) before applying a transform."""

    def __init__(self, base, transform):
        self._base = base
        self._transform = transform
        self.name = base.name
        self.calls = 0
        self.base_hits = None

    def search(self, query):
        self.calls += 1
        hits = self._base.search(query)
        self.base_hits = hits
        return self._transform(hits)


def _raise_boom(hits):
    raise RuntimeError("boom")


class AdapterErrorContractMixin:
    """Reusable error-behavior contract tests that each adapter must pass."""

    query = "library opening charter oak table"

    def make_adapter(self, corpus):
        raise NotImplementedError

    def _build_corpus(self, root):
        files = {
            "alpha.txt": "\n".join(
                f"Library charter line {i} mentions opening and oak table." for i in range(1, 8)
            ) + "\n",
            "beta.txt": "\n".join(
                f"Beta note line {i} mentions library opening charter." for i in range(1, 8)
            ) + "\n",
        }
        return make_temp_corpus(root, files)

    def test_safe_search_succeeds_without_error(self):
        with TemporaryDirectory() as tmp:
            corpus = self._build_corpus(Path(tmp))
            adapter = self.make_adapter(corpus)
            hits, error = safe_search(adapter, self.query, set(corpus.hashes))
            self.assertIsNone(error)
            self.assertIsInstance(hits, list)
            self.assertGreaterEqual(len(hits), 1)

    def test_safe_search_catches_adapter_exception_with_type_name(self):
        with TemporaryDirectory() as tmp:
            corpus = self._build_corpus(Path(tmp))
            manifest = set(corpus.hashes)
            adapter = self.make_adapter(corpus)
            failing = _TransformSearchAdapter(adapter, _raise_boom)
            hits, error = safe_search(failing, self.query, manifest)
            self.assertEqual(failing.calls, 1)
            self.assertIsInstance(failing.base_hits, list)
            self.assertGreaterEqual(len(failing.base_hits), 1)
            self.assertIsNone(validate_hits(failing.base_hits, manifest))
            self.assertEqual(hits, [])
            self.assertIsInstance(error, str)
            self.assertIn("RuntimeError", error)
            self.assertIn("boom", error)

    def test_safe_search_rejects_malformed_hits(self):
        with TemporaryDirectory() as tmp:
            corpus = self._build_corpus(Path(tmp))
            adapter = self.make_adapter(corpus)
            manifest = set(corpus.hashes)
            cases = [
                ("missing key", lambda hits: [{k: v for k, v in h.items() if k != "text"} for h in hits]),
                ("extra key", lambda hits: [{**h, "extra": 1} for h in hits]),
                ("unlisted source", lambda hits: [{**h, "source": "unlisted.txt"} for h in hits]),
                ("bad line bounds", lambda hits: [{**h, "start_line": h["end_line"] + 1, "end_line": h["end_line"]} for h in hits]),
                ("non-number score", lambda hits: [{**h, "score": "two"} for h in hits]),
                ("not a list", lambda hits: tuple(hits)),
                ("out of order", lambda hits: list(reversed(hits))),
            ]
            for label, transform in cases:
                with self.subTest(label=label):
                    wrapped = _TransformSearchAdapter(adapter, transform)
                    hits, error = safe_search(wrapped, self.query, manifest)
                    self.assertEqual(wrapped.calls, 1)
                    self.assertIsInstance(wrapped.base_hits, list)
                    self.assertGreaterEqual(len(wrapped.base_hits), 1)
                    self.assertIsNone(validate_hits(wrapped.base_hits, manifest))
                    if label == "out of order":
                        self.assertGreaterEqual(len(wrapped.base_hits), 2)
                    self.assertEqual(hits, [])
                    self.assertIsInstance(error, str)
                    self.assertTrue(error)

    def test_run_questions_logs_search_error_and_abstains(self):
        with TemporaryDirectory() as tmp:
            corpus = self._build_corpus(Path(tmp))
            manifest = set(corpus.hashes)
            adapter = self.make_adapter(corpus)
            failing = _TransformSearchAdapter(adapter, _raise_boom)
            drafts, rows = wp4_loop.run_questions([("err-1", self.query)], corpus, failing)
            self.assertEqual(failing.calls, 1)
            self.assertIsInstance(failing.base_hits, list)
            self.assertGreaterEqual(len(failing.base_hits), 1)
            self.assertIsNone(validate_hits(failing.base_hits, manifest))
            self.assertEqual(len(rows), 1)
            event = rows[0]
            self.assertEqual(event["event"], "search_error")
            self.assertEqual(event["adapter"], adapter.name)
            self.assertIn("RuntimeError", event["reason"])
            self.assertIn("boom", event["reason"])
            self.assertEqual(len(drafts), 1)
            self.assertEqual(drafts[0]["id"], "err-1")
            self.assertEqual(drafts[0]["status"], "abstained")
            self.assertIsNone(drafts[0]["answer"])
            self.assertEqual(drafts[0]["citations"], [])


class TestFakeAdapterErrorContract(AdapterErrorContractMixin, unittest.TestCase):
    def make_adapter(self, corpus):
        return FakeAdapter(corpus)


class TestErrorContractMixinReusable(unittest.TestCase):
    def test_subclass_can_supply_make_adapter_and_plants_fail(self):
        class GoodSubclass(AdapterErrorContractMixin, unittest.TestCase):
            def make_adapter(self, corpus):
                return FakeAdapter(corpus)

        class RaisingAdapter:
            name = "planted-raising"

            def search(self, query):
                raise ValueError("planted failure")

        class MalformedAdapter:
            name = "planted-malformed"

            def search(self, query):
                return [{"source": "missing.txt"}]

        class RaisingSubclass(AdapterErrorContractMixin, unittest.TestCase):
            def make_adapter(self, corpus):
                return RaisingAdapter()

        class MalformedSubclass(AdapterErrorContractMixin, unittest.TestCase):
            def make_adapter(self, corpus):
                return MalformedAdapter()

        good_result = unittest.TestResult()
        unittest.defaultTestLoader.loadTestsFromTestCase(GoodSubclass).run(good_result)
        self.assertTrue(good_result.wasSuccessful())

        for cls in (RaisingSubclass, MalformedSubclass):
            with self.subTest(cls=cls.__name__):
                result = unittest.TestResult()
                unittest.defaultTestLoader.loadTestsFromTestCase(cls).run(result)
                self.assertGreaterEqual(len(result.failures) + len(result.errors), 1)


if __name__ == "__main__":
    unittest.main()
