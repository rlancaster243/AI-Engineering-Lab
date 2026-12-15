"""Unit tests for store_scan.py, the independent WP-3 store oracle.

These tests build synthetic stores in temporary directories only; they never
read the committed store, store.py, embedder.py or chunker.py.
"""

import contextlib
import copy
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

STORE_DIR = Path(__file__).resolve().parent.parent
if str(STORE_DIR) not in sys.path:
    sys.path.insert(0, str(STORE_DIR))

import store_scan  # noqa: E402

SCANNER_PATH = STORE_DIR / "store_scan.py"

MAX_TOKENS = 10
VECTOR_DIM = 4
VECTOR = [0.5, 0.5, 0.5, 0.5]
EXPECTED_CHUNK_FIELDS = (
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


def make_record(
    source_id="doc-a",
    source="corpus/doc-a.txt",
    number=1,
    title="CHAPTER I",
    ordinal=1,
    line_start=1,
    line_end=1,
    text="Alpha beta",
    tokens=2,
    vector=None,
):
    """Build one valid store record with matching id, hash and word count."""
    if vector is None:
        vector = list(VECTOR)
    return {
        "id": f"{source_id}:{number:02d}:{ordinal:03d}",
        "source_id": source_id,
        "source": source,
        "section": {"number": number, "title": title},
        "ordinal": ordinal,
        "line_start": line_start,
        "line_end": line_end,
        "text": text,
        "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "word_count": len(text.split()),
        "tokens": tokens,
        "vector": list(vector),
    }


def jsonl_bytes(records):
    """Serialize records as the store's JSONL bytes, or b'' for no records."""
    if not records:
        return b""
    lines = [
        json.dumps(record, sort_keys=True, ensure_ascii=False)
        for record in records
    ]
    return ("\n".join(lines) + "\n").encode("utf-8")


def escaped_jsonl_bytes(records):
    """Serialize records with ASCII escapes, safe for lone surrogates."""
    if not records:
        return b""
    lines = [
        json.dumps(record, sort_keys=True, ensure_ascii=True)
        for record in records
    ]
    return ("\n".join(lines) + "\n").encode("ascii")


def default_embedder():
    return {
        "model_id": "test-model",
        "revision": "rev",
        "dim": VECTOR_DIM,
        "max_tokens": MAX_TOKENS,
        "pooling": "mean",
        "normalized": True,
        "weights_sha256": "0" * 64,
        "tokenizer_sha256": "0" * 64,
    }


def make_manifest(records, records_bytes=None, **overrides):
    """Build a valid manifest for records, then apply explicit overrides."""
    if records_bytes is None:
        records_bytes = jsonl_bytes(records)
    token_values = []
    source_ids = set()
    for record in records:
        if not isinstance(record, dict):
            continue
        tokens = record.get("tokens")
        if isinstance(tokens, int) and not isinstance(tokens, bool):
            token_values.append(tokens)
        source_id = record.get("source_id")
        if isinstance(source_id, str) and source_id.strip() != "":
            source_ids.add(source_id)
    manifest = {
        "format": "lab01-store/1",
        "write_complete": True,
        "record_count": len(records),
        "records_sha256": hashlib.sha256(records_bytes).hexdigest(),
        "vector_dim": VECTOR_DIM,
        "embedder": default_embedder(),
        "max_tokens_observed": max(token_values) if token_values else 0,
        "source_ids": sorted(source_ids),
        "failed_inputs": [],
    }
    manifest.update(overrides)
    return manifest


def as_chunk(record):
    """Project a store record onto the fields a chunker record carries."""
    return {field: copy.deepcopy(record[field]) for field in EXPECTED_CHUNK_FIELDS}


def sample_records():
    return [
        make_record(
            source_id="doc-a",
            source="corpus/doc-a.txt",
            number=1,
            ordinal=1,
            line_start=1,
            line_end=2,
            text="Alpha beta",
            tokens=2,
        ),
        make_record(
            source_id="doc-a",
            source="corpus/doc-a.txt",
            number=1,
            ordinal=2,
            line_start=4,
            line_end=4,
            text="Gamma delta epsilon",
            tokens=3,
        ),
        make_record(
            source_id="doc-a",
            source="corpus/doc-a.txt",
            number=2,
            ordinal=1,
            line_start=6,
            line_end=7,
            text="Zeta",
            tokens=1,
        ),
    ]


class StoreScanTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def assert_cases(self, cases):
        self.assertTrue(cases, "test case table must not be empty")
        return cases

    def assert_has_problem(self, problems, line, fragment):
        matches = []
        for problem in problems:
            prefix, sep, text = problem.partition(": ")
            if not sep:
                continue
            try:
                problem_line = int(prefix)
            except ValueError:
                continue
            if problem_line == line and fragment.lower() in text.lower():
                matches.append(problem)
        self.assertTrue(
            matches,
            f"expected a problem at line {line} containing {fragment!r}; "
            f"got {problems!r}",
        )
        return matches

    def assert_no_problems_at_line(self, problems, line):
        at_line = [
            problem
            for problem in problems
            if problem.partition(": ")[0] == str(line)
            and problem.partition(": ")[1] == ": "
        ]
        self.assertEqual(at_line, [], f"unexpected problems at line {line}: {at_line!r}")

    def problem_lines(self, problems):
        lines = []
        for problem in problems:
            prefix, sep, _ = problem.partition(": ")
            if not sep:
                continue
            try:
                lines.append(int(prefix))
            except ValueError:
                continue
        return lines

    def write_manifest(self, store, manifest):
        (store / "manifest.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False)
            + "\n",
            encoding="utf-8",
        )

    def write_store(
        self,
        records=None,
        manifest=None,
        *,
        raw_records=None,
        manifest_bytes=None,
        create_manifest=True,
        name="store",
    ):
        store = self.tmp / name
        store.mkdir(exist_ok=True)
        if raw_records is not None:
            (store / "records.jsonl").write_bytes(raw_records)
        elif records is not None:
            (store / "records.jsonl").write_bytes(jsonl_bytes(records))
        if manifest_bytes is not None:
            (store / "manifest.json").write_bytes(manifest_bytes)
        elif manifest is not None:
            self.write_manifest(store, manifest)
        elif create_manifest:
            self.write_manifest(
                store, make_manifest(records if records is not None else [])
            )
        return store

    def make_valid_store(self, records=None, *, name="store"):
        if records is None:
            records = sample_records()
        manifest = make_manifest(records)
        store = self.write_store(
            records=records, manifest=manifest, name=name
        )
        return store, records, manifest

    def rewrite_store(self, store, records, manifest=None, *, raw_records=None):
        if raw_records is not None:
            (store / "records.jsonl").write_bytes(raw_records)
        else:
            (store / "records.jsonl").write_bytes(jsonl_bytes(records))
        if manifest is None:
            manifest = make_manifest(
                records if records is not None else [],
                records_bytes=raw_records,
            )
        self.write_manifest(store, manifest)
        return manifest

    def write_chunks(self, chunks, *, raw=None, name="chunks.jsonl"):
        path = self.tmp / name
        if raw is not None:
            path.write_bytes(raw)
        else:
            path.write_bytes(jsonl_bytes(chunks))
        return path

    def scan(self, store, expect=None):
        count, problems = store_scan.scan_store(store, expect)
        self.assertIsInstance(count, int)
        self.assertIsInstance(problems, list)
        return count, problems

    def scan_mutated_record(self, mutate):
        record = make_record()
        mutate(record)
        store = self.write_store(
            records=[record], manifest=make_manifest([record])
        )
        count, problems = self.scan(store)
        self.assertEqual(count, 1)
        return problems


class TestCaseGuardTests(StoreScanTestCase):
    def test_assert_cases_rejects_empty_table(self):
        with self.assertRaises(AssertionError):
            self.assert_cases([])


class ValidStoreTests(StoreScanTestCase):
    def test_valid_store_has_zero_problems(self):
        records = [
            make_record(
                source_id="doc-a",
                source="corpus/doc-a.txt",
                number=1,
                ordinal=1,
                line_start=1,
                line_end=2,
                text="Alpha beta",
                tokens=2,
            ),
            make_record(
                source_id="doc-a",
                source="corpus/doc-a.txt",
                number=1,
                ordinal=2,
                line_start=4,
                line_end=4,
                text="Gamma delta",
                tokens=3,
            ),
            make_record(
                source_id="doc-b",
                source="corpus/doc-b.txt",
                number=2,
                ordinal=1,
                line_start=1,
                line_end=1,
                text="Zeta",
                tokens=1,
            ),
            make_record(
                source_id="doc-a",
                source="corpus/doc-a.txt",
                number=2,
                ordinal=1,
                line_start=6,
                line_end=7,
                text="Eta theta",
                tokens=2,
            ),
        ]
        store, _, _ = self.make_valid_store(records)
        count, problems = self.scan(store)
        self.assertEqual(count, len(records))
        self.assertGreater(count, 0)
        self.assertEqual(problems, [])
        self.assertEqual(
            make_manifest(records)["source_ids"], ["doc-a", "doc-b"]
        )

    def test_valid_store_allows_first_section_above_one_and_gaps(self):
        records = [
            make_record(number=2, ordinal=1, tokens=1),
            make_record(number=2, ordinal=2, tokens=2),
            make_record(number=5, ordinal=1, tokens=1),
        ]
        store, _, _ = self.make_valid_store(records)
        count, problems = self.scan(store)
        self.assertEqual(count, 3)
        self.assertEqual(problems, [])

    def test_sequences_are_tracked_per_source_and_section(self):
        records = [
            make_record(source_id="a", number=1, ordinal=1, tokens=1),
            make_record(source_id="b", number=1, ordinal=1, tokens=1),
            make_record(source_id="a", number=1, ordinal=2, tokens=1),
            make_record(source_id="a", number=2, ordinal=1, tokens=1),
            make_record(source_id="b", number=1, ordinal=2, tokens=1),
            make_record(source_id="a", number=2, ordinal=2, tokens=1),
        ]
        store, _, _ = self.make_valid_store(records)
        count, problems = self.scan(store)
        self.assertEqual(count, 6)
        self.assertEqual(problems, [])

    def test_vector_norm_tolerance_boundary_is_accepted(self):
        # Norm differs from 1 by about 2.4e-5, inside the 1e-4 tolerance.
        record = make_record()
        record["vector"] = [0.50004, 0.5, 0.5, 0.5]
        store = self.write_store(
            records=[record], manifest=make_manifest([record])
        )
        count, problems = self.scan(store)
        self.assertEqual(count, 1)
        self.assertEqual(problems, [])


class ManifestDefectTests(StoreScanTestCase):
    def test_missing_manifest_is_reported(self):
        store, records, _ = self.make_valid_store()
        (store / "manifest.json").unlink()
        count, problems = self.scan(store)
        self.assertEqual(count, len(records))
        self.assert_has_problem(problems, 0, "manifest")

    def test_manifest_invalid_json_is_reported(self):
        store, _, _ = self.make_valid_store()
        (store / "manifest.json").write_bytes(b"{not json\n")
        count, problems = self.scan(store)
        self.assertEqual(count, 3)
        self.assert_has_problem(problems, 0, "manifest")
        self.assert_has_problem(problems, 0, "json")

    def test_manifest_not_an_object_is_reported(self):
        cases = self.assert_cases((b"[1, 2, 3]\n", b'"text"\n', b"null\n"))
        for index, payload in enumerate(cases):
            with self.subTest(payload=payload):
                store, _, _ = self.make_valid_store(name=f"store-{index}")
                (store / "manifest.json").write_bytes(payload)
                count, problems = self.scan(store)
                self.assertEqual(count, 3)
                self.assert_has_problem(problems, 0, "manifest")
                self.assert_has_problem(problems, 0, "object")

    def test_manifest_invalid_utf8_is_reported(self):
        store, _, _ = self.make_valid_store()
        (store / "manifest.json").write_bytes(b"\xff\xfe\n")
        count, problems = self.scan(store)
        self.assertEqual(count, 3)
        self.assert_has_problem(problems, 0, "manifest")
        self.assert_has_problem(problems, 0, "json")

    def test_wrong_format_is_reported(self):
        cases = self.assert_cases(
            ("lab01-store/2", "", 1, None)
        )
        for index, value in enumerate(cases):
            with self.subTest(value=value):
                store, records, manifest = self.make_valid_store(
                    name=f"store-{index}"
                )
                manifest["format"] = value
                self.write_manifest(store, manifest)
                count, problems = self.scan(store)
                self.assertEqual(count, len(records))
                self.assert_has_problem(problems, 0, "format")

    def test_write_complete_must_be_true(self):
        cases = self.assert_cases((False, 0, 1, "true", None, []))
        for index, value in enumerate(cases):
            with self.subTest(value=value):
                store, records, manifest = self.make_valid_store(
                    name=f"store-{index}"
                )
                manifest["write_complete"] = value
                self.write_manifest(store, manifest)
                count, problems = self.scan(store)
                self.assertEqual(count, len(records))
                self.assert_has_problem(problems, 0, "write_complete")

    def test_missing_manifest_keys_are_reported(self):
        keys = self.assert_cases(
            (
                "format",
                "write_complete",
                "record_count",
                "records_sha256",
                "vector_dim",
                "embedder",
                "max_tokens_observed",
                "source_ids",
            )
        )
        for index, key in enumerate(keys):
            with self.subTest(key=key):
                store, records, manifest = self.make_valid_store(
                    name=f"store-{index}"
                )
                del manifest[key]
                self.write_manifest(store, manifest)
                count, problems = self.scan(store)
                self.assertEqual(count, len(records))
                self.assert_has_problem(problems, 0, "missing")
                self.assert_has_problem(problems, 0, key)

    def test_missing_embedder_subkeys_are_reported(self):
        subkeys = self.assert_cases(("dim", "max_tokens"))
        for index, subkey in enumerate(subkeys):
            with self.subTest(subkey=subkey):
                store, records, manifest = self.make_valid_store(
                    name=f"store-{index}"
                )
                del manifest["embedder"][subkey]
                self.write_manifest(store, manifest)
                count, problems = self.scan(store)
                self.assertEqual(count, len(records))
                self.assert_has_problem(problems, 0, f"embedder.{subkey}")

    def test_embedder_must_be_an_object(self):
        cases = self.assert_cases(([], "embedder", 3, None))
        for index, value in enumerate(cases):
            with self.subTest(value=value):
                store, records, manifest = self.make_valid_store(
                    name=f"store-{index}"
                )
                manifest["embedder"] = value
                self.write_manifest(store, manifest)
                count, problems = self.scan(store)
                self.assertEqual(count, len(records))
                self.assert_has_problem(problems, 0, "embedder")
                self.assert_has_problem(problems, 0, "object")

    def test_record_count_mismatch_is_reported(self):
        cases = self.assert_cases((0, 2, 4, -1))
        for index, value in enumerate(cases):
            with self.subTest(value=value):
                store, records, manifest = self.make_valid_store(
                    name=f"store-{index}"
                )
                self.assertNotEqual(value, len(records))
                manifest["record_count"] = value
                self.write_manifest(store, manifest)
                count, problems = self.scan(store)
                self.assertEqual(count, len(records))
                self.assert_has_problem(problems, 0, "record_count")

    def test_record_count_wrong_type_is_reported(self):
        cases = self.assert_cases(("3", True, 3.0, None))
        for index, value in enumerate(cases):
            with self.subTest(value=value):
                store, _, manifest = self.make_valid_store(
                    name=f"store-{index}"
                )
                manifest["record_count"] = value
                self.write_manifest(store, manifest)
                _, problems = self.scan(store)
                self.assert_has_problem(problems, 0, "record_count")
                self.assert_has_problem(problems, 0, "integer")

    def test_records_sha256_mismatch_is_reported(self):
        store, _, manifest = self.make_valid_store()
        manifest["records_sha256"] = "0" * 64
        self.write_manifest(store, manifest)
        count, problems = self.scan(store)
        self.assertEqual(count, 3)
        self.assert_has_problem(problems, 0, "records_sha256")

    def test_records_sha256_uppercase_is_rejected(self):
        store, _, manifest = self.make_valid_store()
        digest = manifest["records_sha256"]
        self.assertNotEqual(digest.upper(), digest)
        manifest["records_sha256"] = digest.upper()
        self.write_manifest(store, manifest)
        _, problems = self.scan(store)
        self.assert_has_problem(problems, 0, "records_sha256")

    def test_records_sha256_wrong_type_is_reported(self):
        cases = self.assert_cases((123, None, [], {}))
        for index, value in enumerate(cases):
            with self.subTest(value=value):
                store, _, manifest = self.make_valid_store(
                    name=f"store-{index}"
                )
                manifest["records_sha256"] = value
                self.write_manifest(store, manifest)
                _, problems = self.scan(store)
                self.assert_has_problem(problems, 0, "records_sha256")
                self.assert_has_problem(problems, 0, "string")

    def test_vector_dim_and_embedder_dim_must_be_equal_ints(self):
        cases = self.assert_cases(
            (
                ("vector_dim mismatch", lambda m: m.__setitem__("vector_dim", 5)),
                (
                    "embedder.dim mismatch",
                    lambda m: m["embedder"].__setitem__("dim", 6),
                ),
                (
                    "vector_dim string",
                    lambda m: m.__setitem__("vector_dim", "4"),
                ),
                (
                    "vector_dim bool",
                    lambda m: m.__setitem__("vector_dim", True),
                ),
                (
                    "embedder.dim string",
                    lambda m: m["embedder"].__setitem__("dim", "4"),
                ),
                (
                    "embedder.dim bool",
                    lambda m: m["embedder"].__setitem__("dim", True),
                ),
            )
        )
        for index, (label, mutate) in enumerate(cases):
            with self.subTest(case=label):
                store, _, manifest = self.make_valid_store(
                    name=f"store-{index}"
                )
                mutate(manifest)
                self.write_manifest(store, manifest)
                _, problems = self.scan(store)
                self.assert_has_problem(problems, 0, "dim")
                if "bool" in label:
                    self.assert_has_problem(problems, 0, "bool")
                elif "string" in label:
                    self.assert_has_problem(problems, 0, "integer")

    def test_embedder_max_tokens_must_be_an_int(self):
        cases = self.assert_cases(("10", True, 10.0, None, []))
        for index, value in enumerate(cases):
            with self.subTest(value=value):
                store, _, manifest = self.make_valid_store(
                    name=f"store-{index}"
                )
                manifest["embedder"]["max_tokens"] = value
                self.write_manifest(store, manifest)
                _, problems = self.scan(store)
                self.assert_has_problem(
                    problems, 0, "embedder.max_tokens"
                )
                self.assert_has_problem(problems, 0, "integer")

    def test_max_tokens_observed_must_equal_max_record_tokens(self):
        cases = self.assert_cases((4, 12, 0))
        for index, value in enumerate(cases):
            with self.subTest(value=value):
                store, records, manifest = self.make_valid_store(
                    name=f"store-{index}"
                )
                self.assertNotEqual(
                    value, max(record["tokens"] for record in records)
                )
                manifest["max_tokens_observed"] = value
                self.write_manifest(store, manifest)
                _, problems = self.scan(store)
                self.assert_has_problem(
                    problems, 0, "max_tokens_observed"
                )

    def test_max_tokens_observed_wrong_type_is_reported(self):
        cases = self.assert_cases(("3", True, 3.0, None))
        for index, value in enumerate(cases):
            with self.subTest(value=value):
                store, _, manifest = self.make_valid_store(
                    name=f"store-{index}"
                )
                manifest["max_tokens_observed"] = value
                self.write_manifest(store, manifest)
                _, problems = self.scan(store)
                self.assert_has_problem(
                    problems, 0, "max_tokens_observed"
                )
                self.assert_has_problem(problems, 0, "integer")

    def test_max_tokens_observed_above_embedder_max_tokens_is_reported(self):
        record = make_record(tokens=MAX_TOKENS)
        store = self.write_store(
            records=[record], manifest=make_manifest([record])
        )
        manifest = make_manifest([record], max_tokens_observed=MAX_TOKENS + 1)
        self.write_manifest(store, manifest)
        count, problems = self.scan(store)
        self.assertEqual(count, 1)
        self.assert_has_problem(problems, 0, "max_tokens_observed")
        self.assert_has_problem(problems, 0, "exceeds")

    def test_manifest_source_ids_must_equal_sorted_set_found(self):
        records = [
            make_record(source_id="doc-a", number=1, ordinal=1, tokens=1),
            make_record(source_id="doc-b", number=1, ordinal=1, tokens=1),
        ]
        cases = self.assert_cases(
            (
                ["doc-a"],
                ["doc-a", "doc-b", "doc-c"],
                ["doc-b", "doc-a"],
                ["doc-a", "doc-a", "doc-b"],
                "doc-a",
                None,
                1,
                {"doc-a": True},
            )
        )
        for index, mutated in enumerate(cases):
            with self.subTest(value=mutated):
                store, _, manifest = self.make_valid_store(
                    records, name=f"store-{index}"
                )
                manifest["source_ids"] = mutated
                self.write_manifest(store, manifest)
                count, problems = self.scan(store)
                self.assertEqual(count, 2)
                self.assert_has_problem(problems, 0, "source_ids")
                if not isinstance(mutated, list):
                    self.assert_has_problem(problems, 0, "list")

    def test_manifest_source_ids_wrong_type_is_reported(self):
        cases = self.assert_cases(("doc-a", None, 1, {"doc-a": True}))
        for index, value in enumerate(cases):
            with self.subTest(value=value):
                store, _, manifest = self.make_valid_store(
                    name=f"store-{index}"
                )
                manifest["source_ids"] = value
                self.write_manifest(store, manifest)
                _, problems = self.scan(store)
                self.assert_has_problem(problems, 0, "source_ids")
                self.assert_has_problem(problems, 0, "list")


class RecordsFileDefectTests(StoreScanTestCase):
    def test_missing_records_file_is_reported(self):
        store, _, _ = self.make_valid_store()
        (store / "records.jsonl").unlink()
        count, problems = self.scan(store)
        self.assertEqual(count, 0)
        self.assert_has_problem(problems, 0, "records.jsonl")
        self.assert_has_problem(problems, 0, "missing")

    def test_empty_records_file_is_reported(self):
        store = self.write_store(
            raw_records=b"", manifest=make_manifest([], records_bytes=b"")
        )
        count, problems = self.scan(store)
        self.assertEqual(count, 0)
        self.assertEqual(len(problems), 1, problems)
        self.assert_has_problem(problems, 0, "empty")

    def test_blank_line_in_records_is_a_problem(self):
        records = sample_records()[:2]
        lines = [json.dumps(record, sort_keys=True) for record in records]
        raw = (lines[0] + "\n\n" + lines[1] + "\n").encode("utf-8")
        manifest = make_manifest(records, records_bytes=raw)
        store = self.write_store(raw_records=raw, manifest=manifest)
        count, problems = self.scan(store)
        self.assertEqual(count, 2)
        self.assertEqual(len(problems), 1, problems)
        self.assert_has_problem(problems, 2, "blank")

    def test_non_json_line_is_a_problem(self):
        records = sample_records()[:2]
        lines = [json.dumps(record, sort_keys=True) for record in records]
        raw = (lines[0] + "\nthis is not json\n" + lines[1] + "\n").encode(
            "utf-8"
        )
        manifest = make_manifest(records, records_bytes=raw, record_count=3)
        store = self.write_store(raw_records=raw, manifest=manifest)
        count, problems = self.scan(store)
        self.assertEqual(count, 3)
        self.assertEqual(len(problems), 1, problems)
        self.assert_has_problem(problems, 2, "json")

    def test_json_array_line_is_not_a_record_object(self):
        records = sample_records()[:1]
        line = json.dumps(records[0], sort_keys=True)
        raw = (line + "\n[1, 2, 3]\n").encode("utf-8")
        manifest = make_manifest(records, records_bytes=raw, record_count=2)
        store = self.write_store(raw_records=raw, manifest=manifest)
        count, problems = self.scan(store)
        self.assertEqual(count, 2)
        self.assertEqual(len(problems), 1, problems)
        self.assert_has_problem(problems, 2, "object")

    def test_invalid_utf8_line_is_a_problem(self):
        records = sample_records()[:1]
        line = json.dumps(records[0], sort_keys=True).encode("utf-8")
        raw = line + b"\n\xff\xfe\n"
        manifest = make_manifest(records, records_bytes=raw, record_count=2)
        store = self.write_store(raw_records=raw, manifest=manifest)
        count, problems = self.scan(store)
        self.assertEqual(count, 2)
        self.assertEqual(len(problems), 1, problems)
        self.assert_has_problem(problems, 2, "utf-8")

    def test_records_path_that_is_a_directory_is_reported(self):
        store, _, _ = self.make_valid_store()
        (store / "records.jsonl").unlink()
        (store / "records.jsonl").mkdir()
        count, problems = self.scan(store)
        self.assertEqual(count, 0)
        self.assert_has_problem(problems, 0, "records.jsonl")


class RecordDefectTests(StoreScanTestCase):
    def test_missing_each_record_key_in_turn(self):
        keys = self.assert_cases(
            (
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
                "tokens",
                "vector",
            )
        )
        for key in keys:
            with self.subTest(key=key):
                problems = self.scan_mutated_record(
                    lambda record, key=key: record.pop(key)
                )
                self.assert_has_problem(problems, 1, "missing")
                self.assert_has_problem(problems, 1, key)

    def test_missing_each_section_key_in_turn(self):
        subkeys = self.assert_cases(("number", "title"))
        for subkey in subkeys:
            with self.subTest(subkey=subkey):
                problems = self.scan_mutated_record(
                    lambda record, subkey=subkey: record["section"].pop(subkey)
                )
                self.assert_has_problem(problems, 1, "missing")
                self.assert_has_problem(problems, 1, subkey)

    def test_wrong_field_types_are_reported(self):
        cases = self.assert_cases(
            (
                ("id", lambda r: r.__setitem__("id", 123), "id"),
                (
                    "source_id",
                    lambda r: r.__setitem__("source_id", 123),
                    "source_id",
                ),
                (
                    "source",
                    lambda r: r.__setitem__("source", ["x"]),
                    "source",
                ),
                (
                    "section",
                    lambda r: r.__setitem__("section", "not an object"),
                    "section",
                ),
                (
                    "section.number",
                    lambda r: r["section"].__setitem__("number", "1"),
                    "section.number",
                ),
                (
                    "section.title",
                    lambda r: r["section"].__setitem__("title", 42),
                    "section.title",
                ),
                (
                    "ordinal",
                    lambda r: r.__setitem__("ordinal", "1"),
                    "ordinal",
                ),
                (
                    "line_start",
                    lambda r: r.__setitem__("line_start", "1"),
                    "line_start",
                ),
                (
                    "line_end",
                    lambda r: r.__setitem__("line_end", None),
                    "line_end",
                ),
                ("text", lambda r: r.__setitem__("text", 123), "text"),
                (
                    "text_sha256",
                    lambda r: r.__setitem__("text_sha256", 123),
                    "text_sha256",
                ),
                (
                    "word_count",
                    lambda r: r.__setitem__("word_count", "2"),
                    "word_count",
                ),
                ("tokens", lambda r: r.__setitem__("tokens", "2"), "tokens"),
                (
                    "vector",
                    lambda r: r.__setitem__("vector", "[0.5, 0.5, 0.5, 0.5]"),
                    "vector",
                ),
            )
        )
        for label, mutate, fragment in cases:
            with self.subTest(field=label):
                problems = self.scan_mutated_record(mutate)
                self.assert_has_problem(problems, 1, fragment)
                self.assert_has_problem(problems, 1, "must be")

    def test_bool_is_rejected_where_int_is_required(self):
        cases = self.assert_cases(
            (
                (
                    "section.number",
                    lambda r: r["section"].__setitem__("number", True),
                ),
                ("ordinal", lambda r: r.__setitem__("ordinal", True)),
                ("line_start", lambda r: r.__setitem__("line_start", True)),
                ("line_end", lambda r: r.__setitem__("line_end", True)),
                ("word_count", lambda r: r.__setitem__("word_count", True)),
                ("tokens", lambda r: r.__setitem__("tokens", True)),
            )
        )
        for label, mutate in cases:
            with self.subTest(field=label):
                problems = self.scan_mutated_record(mutate)
                self.assert_has_problem(problems, 1, label)
                self.assert_has_problem(problems, 1, "bool")

    def test_required_strings_must_not_be_empty_or_whitespace(self):
        cases = self.assert_cases(
            (
                (
                    "source_id empty",
                    lambda r: r.__setitem__("source_id", ""),
                    "source_id",
                ),
                (
                    "source_id whitespace",
                    lambda r: r.__setitem__("source_id", "   "),
                    "source_id",
                ),
                (
                    "source empty",
                    lambda r: r.__setitem__("source", ""),
                    "source",
                ),
                (
                    "source whitespace",
                    lambda r: r.__setitem__("source", " \t "),
                    "source",
                ),
                (
                    "title empty",
                    lambda r: r["section"].__setitem__("title", ""),
                    "title",
                ),
                (
                    "title whitespace",
                    lambda r: r["section"].__setitem__("title", "   "),
                    "title",
                ),
                ("text empty", lambda r: r.__setitem__("text", ""), "text"),
                (
                    "text whitespace",
                    lambda r: r.__setitem__("text", "  \n\t "),
                    "text",
                ),
            )
        )
        for label, mutate, fragment in cases:
            with self.subTest(case=label):
                record = make_record()
                mutate(record)
                if label.startswith("text "):
                    record["text_sha256"] = hashlib.sha256(
                        record["text"].encode("utf-8")
                    ).hexdigest()
                    record["word_count"] = len(record["text"].split())
                store = self.write_store(
                    records=[record], manifest=make_manifest([record])
                )
                count, problems = self.scan(store)
                self.assertEqual(count, 1)
                self.assert_has_problem(problems, 1, fragment)
                self.assert_has_problem(problems, 1, "empty")

    def test_section_number_must_be_at_least_one(self):
        cases = self.assert_cases((0, -1))
        for value in cases:
            with self.subTest(value=value):
                problems = self.scan_mutated_record(
                    lambda r, value=value: r["section"].__setitem__(
                        "number", value
                    )
                )
                self.assert_has_problem(problems, 1, "section.number")
                self.assert_has_problem(problems, 1, ">= 1")

    def test_ordinal_must_be_at_least_one(self):
        cases = self.assert_cases((0, -1))
        for value in cases:
            with self.subTest(value=value):
                problems = self.scan_mutated_record(
                    lambda r, value=value: r.__setitem__("ordinal", value)
                )
                self.assert_has_problem(problems, 1, "ordinal")
                self.assert_has_problem(problems, 1, ">= 1")

    def test_line_numbers_must_be_at_least_one(self):
        cases = self.assert_cases(
            (
                ("line_start", lambda r: r.__setitem__("line_start", 0), 5),
                ("line_end", lambda r: r.__setitem__("line_end", 0), 1),
            )
        )
        for label, mutate, other in cases:
            with self.subTest(field=label):
                record = make_record()
                if label == "line_start":
                    record["line_start"] = 1
                    record["line_end"] = other
                else:
                    record["line_start"] = other
                    record["line_end"] = 1
                mutate(record)
                store = self.write_store(
                    records=[record], manifest=make_manifest([record])
                )
                count, problems = self.scan(store)
                self.assertEqual(count, 1)
                self.assert_has_problem(problems, 1, label)
                self.assert_has_problem(problems, 1, ">= 1")

    def test_line_start_must_not_exceed_line_end(self):
        problems = self.scan_mutated_record(
            lambda r: (
                r.__setitem__("line_start", 20),
                r.__setitem__("line_end", 10),
            )
        )
        self.assert_has_problem(problems, 1, "line_start")
        self.assert_has_problem(problems, 1, "<= line_end")

    def test_bad_text_sha256_is_reported(self):
        cases = self.assert_cases(
            (
                (
                    "zero digest",
                    lambda r: r.__setitem__("text_sha256", "0" * 64),
                ),
                (
                    "uppercase digest",
                    lambda r: r.__setitem__(
                        "text_sha256", r["text_sha256"].upper()
                    ),
                ),
                (
                    "wrong digest",
                    lambda r: r.__setitem__("text_sha256", "a" * 64),
                ),
            )
        )
        for label, mutate in cases:
            with self.subTest(case=label):
                problems = self.scan_mutated_record(mutate)
                self.assert_has_problem(problems, 1, "text_sha256")

    def test_bad_word_count_is_reported(self):
        cases = self.assert_cases((1, 0, 3))
        for value in cases:
            with self.subTest(value=value):
                problems = self.scan_mutated_record(
                    lambda r, value=value: r.__setitem__("word_count", value)
                )
                self.assert_has_problem(problems, 1, "word_count")

    def test_id_must_match_formula(self):
        problems = self.scan_mutated_record(
            lambda r: r.__setitem__("id", "doc-a:01:999")
        )
        self.assert_has_problem(problems, 1, "id")
        self.assert_has_problem(problems, 1, "formula")

    def test_tokens_must_be_within_one_and_max_tokens(self):
        cases = self.assert_cases(
            (
                ("zero", 0, ">= 1"),
                ("negative", -1, ">= 1"),
                ("above max", MAX_TOKENS + 1, "exceeds"),
            )
        )
        for label, value, fragment in cases:
            with self.subTest(case=label):
                problems = self.scan_mutated_record(
                    lambda r, value=value: r.__setitem__("tokens", value)
                )
                self.assert_has_problem(problems, 1, "tokens")
                self.assert_has_problem(problems, 1, fragment)

    def test_tokens_at_max_tokens_is_accepted(self):
        record = make_record(tokens=MAX_TOKENS)
        store = self.write_store(
            records=[record], manifest=make_manifest([record])
        )
        count, problems = self.scan(store)
        self.assertEqual(count, 1)
        self.assertEqual(problems, [])

    def test_vector_defects_are_reported(self):
        cases = self.assert_cases(
            (
                (
                    "wrong dimension",
                    [1.0, 0.0],
                    "components",
                ),
                (
                    "empty vector",
                    [],
                    "components",
                ),
                (
                    "all zero",
                    [0.0, 0.0, 0.0, 0.0],
                    "all zero",
                ),
                (
                    "bool element",
                    [True, 0.0, 0.0, 0.0],
                    "bool",
                ),
                (
                    "int element",
                    [1, 0.0, 0.0, 0.0],
                    "float",
                ),
                (
                    "string element",
                    ["0.5", 0.0, 0.0, 0.0],
                    "float",
                ),
                (
                    "nan element",
                    [float("nan"), 0.0, 0.0, 0.0],
                    "finite",
                ),
                (
                    "inf element",
                    [float("inf"), 0.0, 0.0, 0.0],
                    "finite",
                ),
                (
                    "norm too small",
                    [0.1, 0.0, 0.0, 0.0],
                    "norm",
                ),
                (
                    "norm too large",
                    [0.6, 0.6, 0.6, 0.6],
                    "norm",
                ),
            )
        )
        for label, vector, fragment in cases:
            with self.subTest(case=label):
                problems = self.scan_mutated_record(
                    lambda r, vector=vector: r.__setitem__(
                        "vector", list(vector)
                    )
                )
                self.assert_has_problem(problems, 1, "vector")
                self.assert_has_problem(problems, 1, fragment)


class CrossRecordDefectTests(StoreScanTestCase):
    def test_duplicate_id_is_reported_on_second_record(self):
        records = [
            make_record(number=1, ordinal=1, text="One.", tokens=1),
            make_record(number=1, ordinal=1, text="Two.", tokens=1),
        ]
        store, _, _ = self.make_valid_store(records)
        count, problems = self.scan(store)
        self.assertEqual(count, 2)
        self.assert_no_problems_at_line(problems, 1)
        self.assert_has_problem(problems, 2, "duplicate id")
        self.assert_has_problem(problems, 2, "ordinal")

    def test_section_numbers_must_not_go_backwards(self):
        records = [
            make_record(number=1, ordinal=1, tokens=1),
            make_record(number=3, ordinal=1, tokens=1),
            make_record(number=2, ordinal=1, tokens=1),
        ]
        store, _, _ = self.make_valid_store(records)
        count, problems = self.scan(store)
        self.assertEqual(count, 3)
        self.assertEqual(len(problems), 1, problems)
        self.assert_has_problem(problems, 3, "backwards")

    def test_section_resync_never_lowers_the_section_number(self):
        records = [
            make_record(number=3, ordinal=1, text="One.", tokens=1),
            make_record(number=2, ordinal=1, text="Two.", tokens=1),
            make_record(number=2, ordinal=2, text="Three.", tokens=1),
        ]
        store, _, _ = self.make_valid_store(records)
        count, problems = self.scan(store)
        self.assertEqual(count, 3)
        self.assert_has_problem(problems, 2, "backwards")
        self.assert_has_problem(problems, 3, "backwards")

    def test_ordinal_must_start_at_one(self):
        records = [make_record(number=1, ordinal=2, tokens=1)]
        store, _, _ = self.make_valid_store(records)
        count, problems = self.scan(store)
        self.assertEqual(count, 1)
        self.assertEqual(len(problems), 1, problems)
        self.assert_has_problem(problems, 1, "ordinal")

    def test_ordinal_gap_is_reported(self):
        records = [
            make_record(number=1, ordinal=1, text="One.", tokens=1),
            make_record(number=1, ordinal=3, text="Three.", tokens=1),
        ]
        store, _, _ = self.make_valid_store(records)
        count, problems = self.scan(store)
        self.assertEqual(count, 2)
        self.assertEqual(len(problems), 1, problems)
        self.assert_has_problem(problems, 2, "ordinal")
        self.assert_has_problem(problems, 2, "gap")

    def test_ordinal_repeat_and_resync_on_repeated_ordinal(self):
        records = [
            make_record(number=1, ordinal=1, text="One.", tokens=1),
            make_record(number=1, ordinal=2, text="Two.", tokens=1),
            make_record(number=1, ordinal=2, text="Three.", tokens=1),
            make_record(number=1, ordinal=3, text="Four.", tokens=1),
        ]
        store, _, _ = self.make_valid_store(records)
        count, problems = self.scan(store)
        self.assertEqual(count, 4)
        self.assertEqual(
            sorted(self.problem_lines(problems)), [3, 3], problems
        )
        self.assert_has_problem(problems, 3, "ordinal")
        self.assert_has_problem(problems, 3, "duplicate id")
        self.assert_no_problems_at_line(problems, 4)

    def test_resync_after_gap_and_out_of_order(self):
        records = [
            make_record(number=1, ordinal=1, text="One.", tokens=1),
            make_record(number=1, ordinal=4, text="Two.", tokens=1),
            make_record(number=1, ordinal=2, text="Three.", tokens=1),
            make_record(number=1, ordinal=3, text="Four.", tokens=1),
        ]
        store, _, _ = self.make_valid_store(records)
        count, problems = self.scan(store)
        self.assertEqual(count, 4)
        self.assertEqual(self.problem_lines(problems), [2, 3], problems)
        self.assert_has_problem(problems, 2, "gap")
        self.assert_has_problem(problems, 3, "ordinal")
        self.assert_no_problems_at_line(problems, 4)

    def test_ordinal_sequences_are_per_source_and_section(self):
        # A repeat in source a does not disturb source b's sequence.
        records = [
            make_record(source_id="a", number=1, ordinal=1, text="A1", tokens=1),
            make_record(source_id="b", number=1, ordinal=1, text="B1", tokens=1),
            make_record(source_id="a", number=1, ordinal=1, text="A1b", tokens=1),
            make_record(source_id="b", number=1, ordinal=2, text="B2", tokens=1),
        ]
        store, _, _ = self.make_valid_store(records)
        count, problems = self.scan(store)
        self.assertEqual(count, 4)
        self.assert_has_problem(problems, 3, "ordinal")
        self.assert_has_problem(problems, 3, "duplicate id")
        self.assert_no_problems_at_line(problems, 4)

    def test_source_ids_use_every_valid_record_even_with_other_defects(self):
        records = [
            make_record(source_id="doc-a", number=1, ordinal=1, tokens=1),
            make_record(source_id="doc-b", number=1, ordinal=1, tokens=1),
        ]
        records[1]["word_count"] += 1
        store = self.write_store(
            records=records, manifest=make_manifest(records)
        )
        count, problems = self.scan(store)
        self.assertEqual(count, 2)
        self.assert_has_problem(problems, 2, "word_count")
        self.assertFalse(
            [problem for problem in problems if "source_ids" in problem]
        )


class ExpectChunksTests(StoreScanTestCase):
    def test_matching_expect_chunks_has_zero_problems(self):
        records = sample_records()
        store, _, _ = self.make_valid_store(records)
        chunks = [as_chunk(record) for record in records]
        chunks_path = self.write_chunks(chunks)
        count, problems = self.scan(store, chunks_path)
        self.assertEqual(count, len(records))
        self.assertEqual(problems, [])

    def test_expect_chunks_ignores_extra_chunk_keys(self):
        records = sample_records()
        store, _, _ = self.make_valid_store(records)
        chunks = [as_chunk(record) for record in records]
        chunks[0]["page"] = 7
        chunks_path = self.write_chunks(chunks)
        count, problems = self.scan(store, chunks_path)
        self.assertEqual(count, len(records))
        self.assertEqual(problems, [])

    def test_expect_chunks_count_mismatch_in_both_directions(self):
        records = sample_records()
        cases = self.assert_cases(
            (
                ("fewer", [as_chunk(record) for record in records[:2]]),
                (
                    "more",
                    [as_chunk(record) for record in records]
                    + [as_chunk(records[0])],
                ),
                ("none", []),
            )
        )
        for index, (label, chunks) in enumerate(cases):
            with self.subTest(case=label):
                store, _, _ = self.make_valid_store(
                    records, name=f"store-{index}"
                )
                chunks_path = self.write_chunks(
                    chunks, name=f"chunks-{index}.jsonl"
                )
                count, problems = self.scan(store, chunks_path)
                self.assertEqual(count, len(records))
                self.assert_has_problem(problems, 0, "chunks")
                self.assert_has_problem(problems, 0, "records")

    def test_expect_chunks_each_compared_field_mismatch(self):
        cases = self.assert_cases(
            (
                (
                    "id",
                    lambda chunk: chunk.__setitem__("id", "doc-a:01:999"),
                ),
                (
                    "source_id",
                    lambda chunk: chunk.__setitem__("source_id", "other-doc"),
                ),
                (
                    "source",
                    lambda chunk: chunk.__setitem__(
                        "source", "corpus/other.txt"
                    ),
                ),
                (
                    "section",
                    lambda chunk: chunk["section"].__setitem__(
                        "title", "OTHER TITLE"
                    ),
                ),
                (
                    "ordinal",
                    lambda chunk: chunk.__setitem__("ordinal", 9),
                ),
                (
                    "line_start",
                    lambda chunk: chunk.__setitem__("line_start", 99),
                ),
                (
                    "line_end",
                    lambda chunk: chunk.__setitem__("line_end", 77),
                ),
                (
                    "text",
                    lambda chunk: (
                        chunk.__setitem__("text", "Different text"),
                        chunk.__setitem__(
                            "text_sha256",
                            hashlib.sha256(b"Different text").hexdigest(),
                        ),
                        chunk.__setitem__("word_count", 2),
                    ),
                ),
                (
                    "text_sha256",
                    lambda chunk: chunk.__setitem__("text_sha256", "f" * 64),
                ),
                (
                    "word_count",
                    lambda chunk: chunk.__setitem__("word_count", 99),
                ),
            )
        )
        for index, (field, mutate) in enumerate(cases):
            with self.subTest(field=field):
                records = sample_records()
                store, _, _ = self.make_valid_store(
                    records, name=f"store-{index}"
                )
                self.assertIn(field, records[0])
                chunks = [as_chunk(record) for record in records]
                mutate(chunks[0])
                chunks_path = self.write_chunks(
                    chunks, name=f"chunks-{index}.jsonl"
                )
                count, problems = self.scan(store, chunks_path)
                self.assertEqual(count, len(records))
                self.assert_has_problem(problems, 1, field)
                self.assert_has_problem(problems, 1, "expected chunk")

    def test_expect_chunks_order_mismatch_is_reported(self):
        records = sample_records()
        store, _, _ = self.make_valid_store(records)
        chunks = [as_chunk(record) for record in records]
        chunks[0], chunks[1] = chunks[1], chunks[0]
        chunks_path = self.write_chunks(chunks)
        count, problems = self.scan(store, chunks_path)
        self.assertEqual(count, len(records))
        self.assert_has_problem(problems, 1, "expected chunk")
        self.assert_has_problem(problems, 2, "expected chunk")

    def test_expect_chunks_record_section_must_match_whole_value(self):
        records = sample_records()
        store, _, _ = self.make_valid_store(records)
        chunks = [as_chunk(record) for record in records]
        chunks[0]["section"] = {"number": 1, "title": "CHAPTER I", "extra": 1}
        chunks_path = self.write_chunks(chunks)
        count, problems = self.scan(store, chunks_path)
        self.assertEqual(count, len(records))
        self.assert_has_problem(problems, 1, "section")

    def test_missing_expect_chunks_when_scan_called_directly_is_reported(self):
        store, _, _ = self.make_valid_store()
        missing = self.tmp / "missing-chunks.jsonl"
        count, problems = self.scan(store, missing)
        self.assertEqual(count, 3)
        self.assert_has_problem(problems, 0, "chunks")

    def test_invalid_utf8_expect_chunks_when_scan_called_directly(self):
        store, _, _ = self.make_valid_store()
        path = self.write_chunks(None, raw=b"\xff\xfe\n")
        count, problems = self.scan(store, path)
        self.assertEqual(count, 3)
        self.assert_has_problem(problems, 0, "utf-8")

    def test_malformed_expect_chunks_lines_are_problems(self):
        cases = self.assert_cases(
            (
                ("blank", b"\n"),
                ("non-json", b"not json\n"),
                ("non-object", b"[1, 2, 3]\n"),
            )
        )
        for index, (label, raw) in enumerate(cases):
            with self.subTest(case=label):
                store, records, _ = self.make_valid_store(
                    name=f"store-{index}"
                )
                path = self.write_chunks(
                    None, raw=raw, name=f"chunks-{index}.jsonl"
                )
                count, problems = self.scan(store, path)
                self.assertEqual(count, len(records))
                self.assertTrue(
                    [problem for problem in problems if problem.startswith("0: ")],
                    problems,
                )
                self.assert_has_problem(
                    problems, 0, "line 1"
                )


class CliTests(StoreScanTestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-B", str(SCANNER_PATH), *[str(a) for a in args]],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_valid_store_exit_zero_and_summary(self):
        records = sample_records()[:2]
        store, _, _ = self.make_valid_store(records)
        result = self.run_cli(store)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(
            result.stdout.strip(),
            "SUMMARY: 2 records, 0 provenance problems",
        )

    def test_defective_store_exit_one_with_problem_lines(self):
        records = sample_records()
        records[1]["word_count"] += 1
        records[2]["text_sha256"] = "0" * 64
        store = self.write_store(
            records=records, manifest=make_manifest(records)
        )
        result = self.run_cli(store)
        self.assertEqual(result.returncode, 1, result.stderr)
        lines = result.stdout.splitlines()
        problem_lines = [line for line in lines if line.startswith("PROBLEM ")]
        self.assertEqual(len(problem_lines), 2, result.stdout)
        self.assertTrue(problem_lines[0].startswith("PROBLEM 2: "))
        self.assertIn("word_count", problem_lines[0])
        self.assertTrue(problem_lines[1].startswith("PROBLEM 3: "))
        self.assertIn("text_sha256", problem_lines[1])
        self.assertEqual(
            lines[-1],
            "SUMMARY: 3 records, 2 provenance problems",
        )

    def test_manifest_problem_is_printed_at_line_zero_and_exits_one(self):
        store, _, manifest = self.make_valid_store()
        manifest["format"] = "wrong-format"
        self.write_manifest(store, manifest)
        result = self.run_cli(store)
        self.assertEqual(result.returncode, 1, result.stderr)
        lines = result.stdout.splitlines()
        problem_lines = [line for line in lines if line.startswith("PROBLEM ")]
        self.assertEqual(len(problem_lines), 1, result.stdout)
        self.assertTrue(problem_lines[0].startswith("PROBLEM 0: "))
        self.assertIn("format", problem_lines[0])
        self.assertEqual(
            lines[-1],
            "SUMMARY: 3 records, 1 provenance problems",
        )

    def test_no_arguments_exit_two(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertIn("usage", result.stderr.lower())
        self.assertNotIn("SUMMARY:", result.stdout)

    def test_extra_positional_exit_two(self):
        store, _, _ = self.make_valid_store()
        result = self.run_cli(store, store)
        self.assertEqual(result.returncode, 2)
        self.assertIn("usage", result.stderr.lower())

    def test_unknown_option_exit_two(self):
        store, _, _ = self.make_valid_store()
        result = self.run_cli("--unknown-option", store)
        self.assertEqual(result.returncode, 2)
        self.assertIn("usage", result.stderr.lower())

    def test_missing_expect_chunks_value_exit_two(self):
        store, _, _ = self.make_valid_store()
        result = self.run_cli(store, "--expect-chunks")
        self.assertEqual(result.returncode, 2)
        self.assertIn("usage", result.stderr.lower())

    def test_duplicate_expect_chunks_option_exit_two(self):
        store, _, _ = self.make_valid_store()
        chunks = self.write_chunks([as_chunk(record) for record in sample_records()])
        result = self.run_cli(
            store, "--expect-chunks", chunks, "--expect-chunks", chunks
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("usage", result.stderr.lower())

    def test_missing_or_unreadable_expect_chunks_exit_two(self):
        store, _, _ = self.make_valid_store()
        bad_utf8 = self.write_chunks(None, raw=b"\xff\xfe\n", name="bad.jsonl")
        directory = self.tmp / "chunks-dir"
        directory.mkdir()
        cases = self.assert_cases(
            (
                ("missing", self.tmp / "missing.jsonl"),
                ("invalid utf8", bad_utf8),
                ("directory", directory),
            )
        )
        for label, path in cases:
            with self.subTest(case=label):
                result = self.run_cli(store, "--expect-chunks", path)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertTrue(result.stderr.strip())
                self.assertNotIn("SUMMARY:", result.stdout)

    def test_expect_chunks_cli_matching_exit_zero(self):
        records = sample_records()
        store, _, _ = self.make_valid_store(records)
        chunks = self.write_chunks([as_chunk(record) for record in records])
        result = self.run_cli(store, "--expect-chunks", chunks)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.strip(),
            "SUMMARY: 3 records, 0 provenance problems",
        )

    def test_expect_chunks_cli_mismatch_exit_one(self):
        records = sample_records()
        store, _, _ = self.make_valid_store(records)
        chunks = [as_chunk(record) for record in records]
        chunks[0]["id"] = "doc-a:01:999"
        chunks_path = self.write_chunks(chunks)
        result = self.run_cli(store, "--expect-chunks", chunks_path)
        self.assertEqual(result.returncode, 1, result.stderr)
        lines = result.stdout.splitlines()
        problem_lines = [line for line in lines if line.startswith("PROBLEM ")]
        self.assertTrue(problem_lines)
        self.assertIn("expected chunk", result.stdout)
        self.assertEqual(
            lines[-1],
            f"SUMMARY: 3 records, {len(problem_lines)} provenance problems",
        )

    def test_missing_store_directory_exit_one_not_usage(self):
        missing = self.tmp / "does-not-exist"
        result = self.run_cli(missing)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("PROBLEM 0:", result.stdout)
        self.assertIn("SUMMARY: 0 records,", result.stdout)

    def test_direct_main_returns_int_exit_codes(self):
        records = sample_records()[:1]
        store, _, manifest = self.make_valid_store(records)

        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = store_scan.main([str(store)])
        self.assertEqual(code, 0)
        self.assertEqual(
            out.getvalue().strip(),
            "SUMMARY: 1 records, 0 provenance problems",
        )
        self.assertEqual(err.getvalue(), "")

        manifest["write_complete"] = False
        self.write_manifest(store, manifest)
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = store_scan.main([str(store)])
        self.assertEqual(code, 1)
        self.assertIn("PROBLEM 0:", out.getvalue())
        self.assertIn("write_complete", out.getvalue())

        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = store_scan.main([])
        self.assertEqual(code, 2)
        self.assertIn("usage", err.getvalue().lower())


class UnicodeEncodeTests(StoreScanTestCase):
    """Clarification 20: a lone surrogate is a problem, never a crash."""

    def make_surrogate_store(self, mutate):
        record = make_record()
        mutate(record)
        raw = escaped_jsonl_bytes([record])
        manifest = make_manifest([record], records_bytes=raw)
        store = self.write_store(records=[record], raw_records=raw, manifest=manifest)
        return store, raw

    def assert_single_utf8_problem(self, problems, line, fragment):
        self.assertEqual(len(problems), 1, problems)
        self.assert_has_problem(problems, line, fragment)
        self.assert_has_problem(problems, line, "utf-8")
        self.assertFalse(
            [p for p in problems if "vector" in p.lower()],
            f"a valid stored vector must not be blamed: {problems!r}",
        )

    def test_lone_surrogate_in_text_is_a_problem_not_an_exception(self):
        def mutate(record):
            record["text"] = "Alpha \ud800 beta"
            record["text_sha256"] = "0" * 64
            record["word_count"] = len(record["text"].split())

        store, _ = self.make_surrogate_store(mutate)
        count, problems = self.scan(store)
        self.assertEqual(count, 1)
        self.assert_single_utf8_problem(problems, 1, "text")

    def test_lone_surrogate_in_source_is_a_problem_not_an_exception(self):
        def mutate(record):
            record["source"] = "corpus/doc-\ud800.txt"

        store, _ = self.make_surrogate_store(mutate)
        count, problems = self.scan(store)
        self.assertEqual(count, 1)
        self.assert_single_utf8_problem(problems, 1, "source")

    def test_lone_surrogate_in_section_title_is_a_problem_not_an_exception(self):
        def mutate(record):
            record["section"]["title"] = "CHAPTER \ud800"

        store, _ = self.make_surrogate_store(mutate)
        count, problems = self.scan(store)
        self.assertEqual(count, 1)
        self.assert_single_utf8_problem(problems, 1, "section.title")

    def test_lone_surrogate_in_manifest_field_is_a_problem_not_an_exception(self):
        record = make_record()
        manifest = make_manifest([record])
        manifest["embedder"]["model_id"] = "model-\ud800"
        manifest_bytes = (
            json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
        ).encode("ascii")
        store = self.write_store(records=[record], manifest_bytes=manifest_bytes)
        count, problems = self.scan(store)
        self.assertEqual(count, 1)
        self.assertEqual(len(problems), 1, problems)
        self.assert_has_problem(problems, 0, "embedder.model_id")
        self.assert_has_problem(problems, 0, "utf-8")

    def test_problem_strings_are_utf8_encodable(self):
        def mutate(record):
            record["id"] = "doc-a:01:001-\ud800"

        store, _ = self.make_surrogate_store(mutate)
        count, problems = self.scan(store)
        self.assertEqual(count, 1)
        self.assertTrue(problems)
        for problem in problems:
            problem.encode("utf-8")

    def test_cli_lone_surrogate_prints_problem_summary_exits_one(self):
        def mutate(record):
            record["text"] = "Alpha \ud800 beta"
            record["text_sha256"] = "0" * 64
            record["word_count"] = len(record["text"].split())

        store, _ = self.make_surrogate_store(mutate)
        result = subprocess.run(
            [sys.executable, "-B", str(SCANNER_PATH), str(store)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        lines = result.stdout.splitlines()
        self.assertTrue(
            any(
                line.startswith("PROBLEM 1: ") and "utf-8" in line.lower()
                for line in lines
            ),
            result.stdout,
        )
        self.assertEqual(
            lines[-1], "SUMMARY: 1 records, 1 provenance problems"
        )


class IndependenceTests(StoreScanTestCase):
    def test_scanner_imports_no_forbidden_modules(self):
        code = (
            "import sys; "
            f"sys.path.insert(0, {str(STORE_DIR)!r}); "
            "import store_scan; "
            "bad = sorted(m for m in ('store', 'embedder', 'chunker', "
            "'ingest') if m in sys.modules); "
            "print(','.join(bad))"
        )
        result = subprocess.run(
            [sys.executable, "-B", "-c", code],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main()
