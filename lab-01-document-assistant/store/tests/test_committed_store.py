"""Checks for the committed WP-3 store (runs in CI without the model runtime).

All paths are located relative to this test file: the lab folder is two levels
above store/tests and the repository root is three levels above store/tests.
Written from docs/engineering/lab01-wp3-contract.md only.
"""

import sys
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parents[2]
_REPO_ROOT = _LAB_DIR.parent
for _subdir in ("store", "chunker"):
    _path = str(_LAB_DIR / _subdir)
    if _path not in sys.path:
        sys.path.insert(0, _path)

import chunker  # noqa: E402  (import after sys.path setup)
import store  # noqa: E402

import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import unittest  # noqa: E402


LAB_DIR = _LAB_DIR
REPO_ROOT = _REPO_ROOT
STORE_DIR = LAB_DIR / "store" / "output" / "pg43-chapters-1-5.store"
RECORDS_PATH = STORE_DIR / "records.jsonl"
CORPUS_PATH = LAB_DIR / "tests" / "corpus" / "pg43-chapters-1-5.txt"
MODEL_MANIFEST_PATH = LAB_DIR / "embedder" / "model-manifest.json"

EXCERPT_SOURCE_NAME = "lab-01-document-assistant/tests/corpus/pg43-chapters-1-5.txt"
EXCERPT_SOURCE_ID = "pg43-chapters-1-5"
EXCERPT_CHUNK_COUNT = 151
LARGEST_ID = "pg43-chapters-1-5:01:008"
LARGEST_TOKENS = 1042

CHUNK_KEYS = (
    "id",
    "source_id",
    "source",
    "section",
    "ordinal",
    "line_start",
    "line_end",
    "text",
    "text_sha256",
    "word_count",
)


def _sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class CommittedStoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest, cls.records = store.read_store(str(STORE_DIR))
        cls.chunks, cls.skipped, cls.dropped = chunker.chunk_file(
            str(CORPUS_PATH),
            source_name=EXCERPT_SOURCE_NAME,
            source_id=EXCERPT_SOURCE_ID,
        )

    def test_paths_are_resolved_from_the_test_file_location(self):
        self.assertEqual(LAB_DIR, Path(__file__).resolve().parents[2])
        self.assertEqual(
            REPO_ROOT,
            Path(__file__).resolve().parents[3],
            msg="the repository root is three levels above store/tests",
        )
        self.assertEqual(
            CORPUS_PATH.relative_to(REPO_ROOT).as_posix(),
            EXCERPT_SOURCE_NAME,
            msg="the corpus source name must be its repo-relative path",
        )
        self.assertTrue(
            STORE_DIR.is_dir(), msg=f"committed store directory {STORE_DIR} must exist"
        )
        self.assertTrue(CORPUS_PATH.is_file(), msg="excerpt corpus file must exist")
        self.assertTrue(
            MODEL_MANIFEST_PATH.is_file(), msg="model-manifest.json must exist"
        )

    def test_record_count_is_151_and_records_sha256_matches(self):
        self.assertEqual(
            len(self.records),
            EXCERPT_CHUNK_COUNT,
            msg="the committed store must contain 151 records",
        )
        self.assertEqual(self.manifest["record_count"], EXCERPT_CHUNK_COUNT)
        self.assertEqual(self.manifest["format"], "lab01-store/1")
        self.assertIs(self.manifest["write_complete"], True)
        self.assertEqual(
            len(self.chunks),
            EXCERPT_CHUNK_COUNT,
            msg="regenerated chunk count must be 151",
        )
        self.assertEqual(
            self.skipped,
            [],
            msg="the excerpt starts at the first heading and skips no paragraphs",
        )
        self.assertEqual(self.dropped, [], msg="no excerpt chunk may be dropped")
        self.assertEqual(
            self.manifest["records_sha256"],
            hashlib.sha256(RECORDS_PATH.read_bytes()).hexdigest(),
            msg="manifest records_sha256 must equal sha256 of records.jsonl bytes",
        )

    def test_ids_and_chunk_fields_equal_the_regenerated_chunker_records(self):
        self.assertTrue(
            self.records and self.chunks,
            msg="records and regenerated chunks must be non-empty",
        )
        self.assertEqual(len(self.records), len(self.chunks))
        for record, chunk in zip(self.records, self.chunks):
            with self.subTest(record_id=record.get("id")):
                self.assertEqual(
                    set(record.keys()),
                    set(chunk.keys()) | {"tokens", "vector"},
                    msg="record keys must be the chunker keys plus tokens and vector",
                )
                for key in CHUNK_KEYS:
                    self.assertEqual(
                        record[key],
                        chunk[key],
                        msg=f"record {key!r} must equal the regenerated chunk's "
                            f"{key!r}",
                    )
                self.assertEqual(record["id"], chunk["id"])
        self.assertEqual(
            [record["id"] for record in self.records],
            [chunk["id"] for chunk in self.chunks],
            msg="record ids must match the regenerated chunk ids in order",
        )

    def test_tokens_are_within_limit_and_largest_is_01_008(self):
        self.assertTrue(self.records, msg="records must not be empty")
        embedder_info = self.manifest["embedder"]
        max_tokens = embedder_info["max_tokens"]
        self.assertIsInstance(max_tokens, int)
        self.assertNotIsInstance(max_tokens, bool)
        self.assertGreater(max_tokens, 0)

        observed_max = 0
        for record in self.records:
            with self.subTest(record_id=record.get("id")):
                tokens = record["tokens"]
                self.assertIsInstance(tokens, int)
                self.assertNotIsInstance(tokens, bool)
                self.assertGreaterEqual(tokens, 1)
                self.assertLessEqual(
                    tokens,
                    max_tokens,
                    msg="every stored token count must be <= embedder.max_tokens "
                        "(the loud guard on the committed data)",
                )
                observed_max = max(observed_max, tokens)

        matches = [record for record in self.records if record["id"] == LARGEST_ID]
        self.assertEqual(
            len(matches),
            1,
            msg=f"the committed store must contain exactly one record {LARGEST_ID}",
        )
        largest = matches[0]
        self.assertEqual(
            largest["tokens"],
            LARGEST_TOKENS,
            msg="the stored token count of 01:008 must be 1042",
        )
        self.assertEqual(
            largest["tokens"],
            observed_max,
            msg="01:008 must be the record with the largest token count",
        )
        self.assertEqual(
            self.manifest["max_tokens_observed"],
            observed_max,
            msg="manifest max_tokens_observed must equal the largest tokens",
        )
        self.assertEqual(
            self.manifest["max_tokens_observed"],
            largest["tokens"],
            msg="manifest max_tokens_observed must equal 01:008's tokens",
        )

    def test_every_record_text_sha256_is_correct(self):
        self.assertTrue(self.records, msg="records must not be empty")
        for record in self.records:
            with self.subTest(record_id=record.get("id")):
                self.assertEqual(
                    record["text_sha256"],
                    _sha256_text(record["text"]),
                    msg="text_sha256 must equal sha256 of the UTF-8 text",
                )

    def test_vectors_have_right_dimension_and_norm(self):
        self.assertTrue(self.records, msg="records must not be empty")
        dim = self.manifest["vector_dim"]
        self.assertIsInstance(dim, int)
        self.assertNotIsInstance(dim, bool)
        self.assertEqual(
            dim,
            self.manifest["embedder"]["dim"],
            msg="manifest vector_dim must equal embedder.dim",
        )
        self.assertGreater(dim, 0, msg="vector dimension must be positive")
        for record in self.records:
            with self.subTest(record_id=record.get("id")):
                vector = record["vector"]
                self.assertIsInstance(vector, list)
                self.assertEqual(
                    len(vector),
                    dim,
                    msg="every vector must have exactly vector_dim elements",
                )
                total = 0.0
                for value in vector:
                    self.assertIs(
                        type(value),
                        float,
                        msg="vector components must be of type float, got "
                            f"{type(value).__name__}",
                    )
                    self.assertTrue(
                        math.isfinite(value),
                        msg="vector components must be finite floats",
                    )
                    total += value * value
                norm = math.sqrt(total)
                self.assertLessEqual(
                    abs(norm - 1.0),
                    1e-4,
                    msg=f"vector L2 norm {norm} must be within 1e-4 of 1",
                )

    def test_every_stored_vector_component_is_a_formatted_float(self):
        self.assertTrue(self.records, msg="records must not be empty")
        checked = 0
        for record in self.records:
            with self.subTest(record_id=record.get("id")):
                vector = record["vector"]
                self.assertIsInstance(vector, list)
                self.assertTrue(vector, msg="each stored vector must be non-empty")
                for index, value in enumerate(vector):
                    self.assertIs(
                        type(value),
                        float,
                        msg=f"vector component {index} of {record.get('id')} must "
                            f"be of type float, got {type(value).__name__}",
                    )
                    self.assertEqual(
                        value,
                        float(f"{value:.9g}"),
                        msg=f"vector component {index} of {record.get('id')} "
                            f"({value!r}) must equal float(f'{{value:.9g}}') "
                            f"(9 significant digits)",
                    )
                    checked += 1
        self.assertGreater(
            checked, 0, msg="at least one stored vector component must be checked"
        )

    def test_manifest_embedder_pins_equal_model_manifest(self):
        model_manifest = json.loads(
            MODEL_MANIFEST_PATH.read_text(encoding="utf-8")
        )
        expected_pins = {
            "model_id": model_manifest["model_id"],
            "revision": model_manifest["revision"],
            "dim": model_manifest["dim"],
            "max_tokens": model_manifest["max_tokens"],
            "pooling": model_manifest["pooling"],
            "normalized": model_manifest["normalized"],
            "weights_sha256": model_manifest["files"][
                model_manifest["weights_file"]
            ]["sha256"],
            "tokenizer_sha256": model_manifest["files"][
                model_manifest["tokenizer_file"]
            ]["sha256"],
        }
        embedder_info = self.manifest["embedder"]
        self.assertIsInstance(embedder_info, dict)
        for key, expected in expected_pins.items():
            with self.subTest(pin=key):
                self.assertIn(
                    key,
                    embedder_info,
                    msg=f"manifest embedder must contain pin {key!r}",
                )
                self.assertEqual(
                    embedder_info[key],
                    expected,
                    msg=f"manifest embedder pin {key!r} must equal "
                        f"embedder/model-manifest.json",
                )


if __name__ == "__main__":
    unittest.main()
