"""Reusable adapter contract tests and validation/selector unit tests for WP-4."""

from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

SRC_DIR = Path(__file__).resolve().parents[2] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from corpus import Corpus
from search_adapter import (
    DEFAULT_ADAPTER,
    HIT_KEYS,
    MAX_HITS,
    FakeAdapter,
    safe_search,
    select_adapter,
    validate_hits,
)


def make_temp_corpus(root, files):
    """Write files and MANIFEST.sha256 in root and return Corpus."""
    manifest_lines = []
    for name in sorted(files):
        raw = files[name].encode("utf-8")
        (root / name).write_bytes(raw)
        manifest_lines.append(f"{sha256(raw).hexdigest()}  {name}")
    (root / "MANIFEST.sha256").write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")
    return Corpus(root)


class AdapterContractMixin:
    """Reusable contract test mixin that every shipped adapter must pass."""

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

    def test_adapter_name_and_hit_contract(self):
        with TemporaryDirectory() as tmp:
            corpus = self._build_corpus(Path(tmp))
            adapter = self.make_adapter(corpus)
            self.assertIsInstance(adapter.name, str)
            self.assertTrue(adapter.name.strip())

            hits = adapter.search(self.query)
            self.assertIsInstance(hits, list)
            self.assertGreaterEqual(len(hits), 1)
            self.assertLessEqual(len(hits), MAX_HITS)
            self.assertIsNone(validate_hits(hits, set(corpus.hashes)))
            for hit in hits:
                self.assertEqual(set(hit.keys()), HIT_KEYS)
                self.assertIn(hit["source"], corpus.hashes)
                self.assertIs(type(hit["start_line"]), int)
                self.assertIs(type(hit["end_line"]), int)
                self.assertTrue(1 <= hit["start_line"] <= hit["end_line"])

    def test_hit_order_and_stability(self):
        with TemporaryDirectory() as tmp:
            corpus = self._build_corpus(Path(tmp))
            adapter = self.make_adapter(corpus)
            first = adapter.search(self.query)
            second = adapter.search(self.query)
            self.assertGreaterEqual(len(first), 2)
            self.assertEqual(first, second)
            keys = [(-h["score"], h["source"], h["start_line"]) for h in first]
            self.assertEqual(keys, sorted(keys))

    def test_safe_search_succeeds(self):
        with TemporaryDirectory() as tmp:
            corpus = self._build_corpus(Path(tmp))
            adapter = self.make_adapter(corpus)
            hits, error = safe_search(adapter, self.query, set(corpus.hashes))
            self.assertIsNone(error)
            self.assertGreaterEqual(len(hits), 1)

    def test_empty_query_returns_valid_list(self):
        with TemporaryDirectory() as tmp:
            corpus = self._build_corpus(Path(tmp))
            adapter = self.make_adapter(corpus)
            hits, error = safe_search(adapter, "", set(corpus.hashes))
            self.assertIsNone(error)
            self.assertIsInstance(hits, list)
            self.assertLessEqual(len(hits), MAX_HITS)


class TestFakeAdapterContract(AdapterContractMixin, unittest.TestCase):
    def make_adapter(self, corpus):
        return FakeAdapter(corpus)


class StubAdapter:
    name = "stub"

    def __init__(self, result=None, exc=None):
        self._result = result
        self._exc = exc

    def search(self, query):
        if self._exc is not None:
            raise self._exc
        return self._result


class TestSafeSearchAndSelector(unittest.TestCase):
    def _valid_hit(self, **overrides):
        hit = dict(source="a.txt", start_line=1, end_line=1, score=2, text="sample")
        hit.update(overrides)
        return hit

    def test_safe_search_catches_exception(self):
        adapter = StubAdapter(exc=RuntimeError("boom"))
        hits, error = safe_search(adapter, "q", {"a.txt"})
        self.assertEqual(hits, [])
        self.assertIn("RuntimeError", error)
        self.assertIn("boom", error)

    def test_safe_search_rejects_malformed_results(self):
        manifest = {"a.txt", "b.txt"}
        cases = [
            ("not a list", ("tuple",)),
            ("more than 10", [self._valid_hit(start_line=i, end_line=i) for i in range(1, 12)]),
            ("missing key", [{k: v for k, v in self._valid_hit().items() if k != "text"}]),
            ("extra key", [self._valid_hit(extra=1)]),
            ("unlisted source", [self._valid_hit(source="evil.txt")]),
            ("zero line", [self._valid_hit(start_line=0, end_line=1)]),
            ("reversed bounds", [self._valid_hit(start_line=3, end_line=2)]),
            ("bool line", [self._valid_hit(start_line=True, end_line=1)]),
            ("non-number score", [self._valid_hit(score="2")]),
            ("bool score", [self._valid_hit(score=True)]),
            ("nan score", [self._valid_hit(score=float("nan"))]),
            ("non-string text", [self._valid_hit(text=123)]),
            ("out of order hits", [
                self._valid_hit(start_line=1, end_line=1, score=1),
                self._valid_hit(start_line=2, end_line=2, score=2),
            ]),
            ("equal scores, source descending", [
                self._valid_hit(source="b.txt", start_line=1, end_line=1, score=2),
                self._valid_hit(source="a.txt", start_line=1, end_line=1, score=2),
            ]),
            ("equal scores and source, start_line descending", [
                self._valid_hit(start_line=2, end_line=2, score=2),
                self._valid_hit(start_line=1, end_line=1, score=2),
            ]),
        ]
        for label, bad in cases:
            with self.subTest(label=label):
                hits, error = safe_search(StubAdapter(result=bad), "q", manifest)
                self.assertEqual(hits, [])
                self.assertIsInstance(error, str)
                self.assertTrue(error)

    def test_select_adapter_default_and_unknown(self):
        with TemporaryDirectory() as tmp:
            corpus = make_temp_corpus(Path(tmp), {"a.txt": "hello world\n"})
            adapter = select_adapter(DEFAULT_ADAPTER, corpus)
            self.assertEqual(adapter.name, "fake")
            self.assertTrue(callable(adapter.search))

            error = select_adapter("missing-adapter", corpus)
            self.assertIsInstance(error, dict)
            self.assertEqual(error["adapter"], "missing-adapter")
            self.assertIn("reason", error)


if __name__ == "__main__":
    unittest.main()
