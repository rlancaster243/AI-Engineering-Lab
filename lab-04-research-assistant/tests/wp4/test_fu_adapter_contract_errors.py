"""Reusable error-behavior contract mixin for WP-4 search adapters."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

WP4_DIR = Path(__file__).resolve().parent
SRC_DIR = WP4_DIR.parents[1] / "src"
for path in (str(WP4_DIR), str(SRC_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from search_adapter import FakeAdapter, safe_search
from test_adapter_contract import make_temp_corpus


class _OverrideSearchAdapter:
    """Delegate adapter name while forcing search to raise or return a value."""

    def __init__(self, base, *, result=None, exc=None):
        self.name = base.name
        self._result = result
        self._exc = exc

    def search(self, query):
        if self._exc is not None:
            raise self._exc
        return self._result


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

    def _valid_hit(self, source="alpha.txt", **overrides):
        hit = dict(source=source, start_line=1, end_line=1, score=2, text="sample")
        hit.update(overrides)
        return hit

    def test_safe_search_succeeds_without_error(self):
        with TemporaryDirectory() as tmp:
            corpus = self._build_corpus(Path(tmp))
            adapter = self.make_adapter(corpus)
            hits, error = safe_search(adapter, self.query, set(corpus.hashes))
            self.assertIsNone(error)
            self.assertIsInstance(hits, list)

    def test_safe_search_catches_adapter_exception_with_type_name(self):
        with TemporaryDirectory() as tmp:
            corpus = self._build_corpus(Path(tmp))
            adapter = self.make_adapter(corpus)
            failing = _OverrideSearchAdapter(adapter, exc=RuntimeError("boom"))
            hits, error = safe_search(failing, self.query, set(corpus.hashes))
            self.assertEqual(hits, [])
            self.assertIsInstance(error, str)
            self.assertIn("RuntimeError", error)
            self.assertIn("boom", error)

    def test_safe_search_rejects_malformed_hits(self):
        with TemporaryDirectory() as tmp:
            corpus = self._build_corpus(Path(tmp))
            adapter = self.make_adapter(corpus)
            manifest = set(corpus.hashes)
            valid = self._valid_hit()
            cases = [
                ("missing key", [{k: v for k, v in valid.items() if k != "text"}]),
                ("extra key", [self._valid_hit(extra=1)]),
                ("unlisted source", [self._valid_hit(source="unlisted.txt")]),
                ("bad line bounds", [self._valid_hit(start_line=3, end_line=2)]),
                ("non-number score", [self._valid_hit(score="two")]),
                ("not a list", ("not", "a", "list")),
                ("out of order", [
                    self._valid_hit(start_line=1, end_line=1, score=1),
                    self._valid_hit(start_line=2, end_line=2, score=2),
                ]),
            ]
            for label, bad in cases:
                with self.subTest(label=label):
                    wrapped = _OverrideSearchAdapter(adapter, result=bad)
                    hits, error = safe_search(wrapped, self.query, manifest)
                    self.assertEqual(hits, [])
                    self.assertIsInstance(error, str)
                    self.assertTrue(error)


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
                suite = unittest.TestSuite([cls("test_safe_search_succeeds_without_error")])
                result = unittest.TestResult()
                suite.run(result)
                self.assertEqual(len(result.failures), 1)


if __name__ == "__main__":
    unittest.main()
