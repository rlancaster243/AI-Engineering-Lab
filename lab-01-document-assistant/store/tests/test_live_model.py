"""Live-model checks for the committed WP-3 store (skipped without the model).

These tests run only when LAB01_MODEL_DIR names an existing model directory and
onnxruntime, tokenizers and numpy all import; otherwise every test is skipped
with a clear reason naming what is missing.
Written from docs/engineering/lab01-wp3-contract.md only.
"""

import sys
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parents[2]
for _subdir in ("store", "embedder"):
    _path = str(_LAB_DIR / _subdir)
    if _path not in sys.path:
        sys.path.insert(0, _path)

import embedder  # noqa: E402  (import after sys.path setup)
import store  # noqa: E402

import importlib  # noqa: E402
import importlib.util  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import unittest  # noqa: E402


LAB_DIR = _LAB_DIR
STORE_DIR = LAB_DIR / "store" / "output" / "pg43-chapters-1-5.store"
LARGEST_ID = "pg43-chapters-1-5:01:008"
LARGEST_TOKENS = 1042
COMMITTED_RECORD_COUNT = 151
FIVE_CHUNK_COUNT = 5
REQUIRED_RUNTIME_MODULES = ("onnxruntime", "tokenizers", "numpy")


def _unavailable_runtime_modules():
    """Return descriptions of the required modules that cannot be imported."""
    unavailable = []
    for module_name in REQUIRED_RUNTIME_MODULES:
        try:
            spec = importlib.util.find_spec(module_name)
        except (ImportError, ValueError) as exc:
            unavailable.append(f"{module_name} ({exc})")
            continue
        if spec is None:
            unavailable.append(f"{module_name} (not importable)")
    if unavailable:
        return unavailable
    for module_name in REQUIRED_RUNTIME_MODULES:
        try:
            importlib.import_module(module_name)
        except ImportError as exc:
            unavailable.append(f"{module_name} ({exc})")
    return unavailable


class LiveModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        model_dir = os.environ.get("LAB01_MODEL_DIR")
        if not model_dir:
            raise unittest.SkipTest(
                "LAB01_MODEL_DIR is not set; live model tests are skipped"
            )
        if not Path(model_dir).is_dir():
            raise unittest.SkipTest(
                f"LAB01_MODEL_DIR={model_dir!r} is not an existing directory; "
                f"live model tests are skipped"
            )
        missing = _unavailable_runtime_modules()
        if missing:
            raise unittest.SkipTest(
                "missing model runtime module(s) for the live model tests: "
                + ", ".join(missing)
            )

        cls.model_dir = model_dir
        cls.manifest, cls.records = store.read_store(str(STORE_DIR))
        cls.by_id = {record["id"]: record for record in cls.records}
        cls.embedder = embedder.LocalOnnxEmbedder(model_dir)

    def test_tokenizer_has_truncation_and_padding_disabled(self):
        tokenizer = getattr(self.embedder, "_tokenizer", None)
        self.assertIsNotNone(
            tokenizer,
            msg="LocalOnnxEmbedder must hold its loaded tokenizer as _tokenizer",
        )
        self.assertIsNone(
            tokenizer.truncation,
            msg="the loaded tokenizer must have truncation disabled (no_truncation())",
        )
        self.assertIsNone(
            tokenizer.padding,
            msg="the loaded tokenizer must have padding disabled (no_padding())",
        )

    def test_recount_tokens_of_all_151_committed_chunks_matches_stored_tokens(self):
        self.assertEqual(
            len(self.records),
            COMMITTED_RECORD_COUNT,
            msg="the committed store must contain 151 records",
        )
        self.assertTrue(self.records, msg="records must not be empty")
        for record in self.records:
            with self.subTest(record_id=record["id"]):
                count = self.embedder.count_tokens(record["text"])
                self.assertEqual(
                    count,
                    record["tokens"],
                    msg="the live tokenizer's count must equal the stored tokens",
                )

    def test_largest_chunk_is_accepted_and_not_truncated(self):
        self.assertEqual(
            self.embedder.max_tokens,
            8192,
            msg="the live embedder's token limit must be 8192",
        )
        self.assertIn(
            LARGEST_ID,
            self.by_id,
            msg=f"the committed store must contain {LARGEST_ID}",
        )
        record = self.by_id[LARGEST_ID]
        self.assertEqual(
            record["tokens"],
            LARGEST_TOKENS,
            msg="01:008's stored token count must be 1042",
        )
        self.assertEqual(
            record["tokens"],
            max(r["tokens"] for r in self.records),
            msg="01:008 must be the largest committed chunk by stored tokens",
        )
        count = self.embedder.count_tokens(record["text"])
        self.assertEqual(
            count,
            LARGEST_TOKENS,
            msg="the largest chunk must be tokenized whole at 1042 tokens, not truncated",
        )
        self.assertEqual(count, record["tokens"])
        self.assertLessEqual(count, self.embedder.max_tokens)

        vector = self.embedder.embed(record["text"])
        self.assertEqual(
            len(vector),
            self.embedder.dim,
            msg="the largest chunk must be accepted and embedded at full dimension",
        )
        self.assertTrue(
            all(math.isfinite(value) for value in vector),
            msg="embedded vector components must be finite",
        )
        norm = math.sqrt(sum(value * value for value in vector))
        self.assertLessEqual(
            abs(norm - 1.0),
            1e-6,
            msg="the embedded vector must be L2-normalised within 1e-6",
        )

    def test_reembed_five_chunks_including_01_008_matches_stored_vectors(self):
        self.assertIn(LARGEST_ID, self.by_id)
        selected = [self.by_id[LARGEST_ID]]
        for record in self.records:
            if record["id"] == LARGEST_ID:
                continue
            selected.append(record)
            if len(selected) == FIVE_CHUNK_COUNT:
                break
        self.assertEqual(
            len(selected),
            FIVE_CHUNK_COUNT,
            msg="exactly five chunks must be selected for re-embedding",
        )
        self.assertEqual(
            len({record["id"] for record in selected}),
            FIVE_CHUNK_COUNT,
            msg="the five selected chunks must be distinct",
        )
        self.assertIn(LARGEST_ID, [record["id"] for record in selected])

        for record in selected:
            with self.subTest(record_id=record["id"]):
                vector = self.embedder.embed(record["text"])
                stored = record["vector"]
                self.assertEqual(len(vector), len(stored))
                self.assertEqual(len(vector), self.embedder.dim)
                self.assertTrue(vector, msg="vectors must not be empty")
                max_diff = max(
                    abs(new_value - old_value)
                    for new_value, old_value in zip(vector, stored)
                )
                self.assertLessEqual(
                    max_diff,
                    1e-5,
                    msg=f"{record['id']}: max abs difference {max_diff} between "
                        f"re-embedded and stored vector must be <= 1e-5",
                )

    def test_two_calls_give_identical_vectors(self):
        self.assertIn(LARGEST_ID, self.by_id)
        text = self.by_id[LARGEST_ID]["text"]
        first = self.embedder.embed(text)
        second = self.embedder.embed(text)
        self.assertEqual(len(first), self.embedder.dim)
        self.assertTrue(first, msg="vectors must not be empty")
        self.assertEqual(
            first,
            second,
            msg="two embed calls on the same text must give identical vectors",
        )

    def test_over_limit_text_raises_token_limit_error_and_is_not_truncated(self):
        long_text = " ".join(["word"] * 9000)
        count = self.embedder.count_tokens(long_text)
        self.assertGreater(
            count,
            self.embedder.max_tokens,
            msg="the constructed text must exceed the embedder's token limit",
        )
        self.assertGreater(count, 8192)

        with self.assertRaises(embedder.TokenLimitError) as caught:
            self.embedder.embed(long_text)
        error = caught.exception
        self.assertEqual(
            error.limit,
            self.embedder.max_tokens,
            msg="TokenLimitError.limit must be the embedder's 8192 limit",
        )
        self.assertIsInstance(error.offenders, list)
        self.assertTrue(
            error.offenders,
            msg="TokenLimitError must list the offending text with its token count",
        )
        self.assertIn(
            count,
            [entry[1] for entry in error.offenders],
            msg="the offender count must be the full token count, not a truncated one",
        )


if __name__ == "__main__":
    unittest.main()
