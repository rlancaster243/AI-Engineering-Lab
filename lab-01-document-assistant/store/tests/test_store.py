"""Contract tests for lab-01-document-assistant/store/store.py (WP-3).

Written from docs/engineering/lab01-wp3-contract.md only, without reading the
implementation.  Standard library only.
"""

import sys
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parents[2]
_STORE_DIR = _LAB_DIR / "store"
if str(_STORE_DIR) not in sys.path:
    sys.path.insert(0, str(_STORE_DIR))

import store  # noqa: E402  (import after sys.path setup)

import copy  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import unittest  # noqa: E402
from unittest import mock  # noqa: E402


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
RECORD_KEYS = CHUNK_KEYS + ("tokens", "vector")
MANIFEST_KEYS = {
    "format",
    "write_complete",
    "record_count",
    "records_sha256",
    "vector_dim",
    "embedder",
    "max_tokens_observed",
    "source_ids",
    "failed_inputs",
}


def _sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _unit_vector(dim, seed="seed"):
    raw = []
    counter = 0
    while len(raw) < dim:
        block = hashlib.sha256(
            f"{seed}\x00{counter}".encode("utf-8")
        ).digest()
        for offset in range(0, len(block), 2):
            if len(raw) >= dim:
                break
            raw.append(int.from_bytes(block[offset : offset + 2], "big") / 32767.5 - 1.0)
        counter += 1
    norm = math.sqrt(sum(value * value for value in raw))
    if norm == 0.0:
        raw = [1.0] * dim
        norm = math.sqrt(dim)
    return [value / norm for value in raw]


def _make_embedder_info(dim=8, max_tokens=100):
    return {
        "model_id": "test/fake-embedder",
        "revision": "0" * 40,
        "dim": dim,
        "max_tokens": max_tokens,
        "pooling": "mean",
        "normalized": True,
        "weights_sha256": "a" * 64,
        "tokenizer_sha256": "b" * 64,
    }


def _make_record(
    source_id="doc",
    source="corpus/doc.txt",
    number=1,
    title="CHAPTER I",
    ordinal=1,
    line_start=1,
    line_end=1,
    text="Alpha beta",
    tokens=None,
    dim=8,
    vector=None,
):
    if tokens is None:
        tokens = len(text.split())
    if vector is None:
        vector = _unit_vector(dim, f"{source_id}:{number:02d}:{ordinal:03d}:{text}")
    return {
        "id": f"{source_id}:{number:02d}:{ordinal:03d}",
        "source_id": source_id,
        "source": source,
        "section": {"number": number, "title": title},
        "ordinal": ordinal,
        "line_start": line_start,
        "line_end": line_end,
        "text": text,
        "text_sha256": _sha256_text(text),
        "word_count": len(text.split()),
        "tokens": tokens,
        "vector": vector,
    }


def _assert_invalid(testcase, record, dim=8, max_tokens=100, label=""):
    problems = store.validate_record(record, dim, max_tokens)
    testcase.assertIsInstance(
        problems,
        list,
        msg=f"{label}: validate_record must return a list of problem strings",
    )
    testcase.assertTrue(
        problems,
        msg=f"{label}: record must be reported invalid",
    )
    testcase.assertTrue(
        all(isinstance(problem, str) and problem for problem in problems),
        msg=f"{label}: every problem must be a non-empty string, got {problems!r}",
    )
    return problems


def _leftover_temps(parent, store_name):
    prefix = f".{store_name}.tmp-"
    return sorted(
        entry.name for entry in Path(parent).iterdir() if entry.name.startswith(prefix)
    )


def _write_manifest(out_dir, manifest):
    (Path(out_dir) / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _create_store(tmp_path, records=None, info=None, name="store"):
    out_dir = Path(tmp_path) / name
    if records is None:
        records = [
            _make_record(source_id="doc-a", source="corpus/a.txt", text="Alpha beta"),
            _make_record(
                source_id="doc-a",
                source="corpus/a.txt",
                ordinal=2,
                line_start=3,
                line_end=3,
                text="Second paragraph.",
            ),
            _make_record(
                source_id="doc-b",
                source="corpus/b.txt",
                number=2,
                text="Another paragraph.",
            ),
        ]
    if info is None:
        info = _make_embedder_info()
    manifest = store.write_store(str(out_dir), records, info)
    return out_dir, manifest, records, info


_REFUSAL_CHILD_SCRIPT = r"""
import hashlib
import json
import sys

store_dir, out_dir = sys.argv[1], sys.argv[2]
sys.path.insert(0, store_dir)
import store

text = "Alpha beta"
record = {
    "id": "doc:01:001",
    "source_id": "doc",
    "source": "doc.txt",
    "section": {"number": 1, "title": "SECTION ONE"},
    "ordinal": 1,
    "line_start": 1,
    "line_end": 1,
    "text": text,
    "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
    "word_count": 2,
    "tokens": 2,
    "vector": [1.0, 0.0, 0.0, 0.0],
}
info = {
    "model_id": "test/fake-embedder",
    "revision": "0" * 40,
    "dim": 4,
    "max_tokens": 100,
    "pooling": "mean",
    "normalized": True,
    "weights_sha256": "a" * 64,
    "tokenizer_sha256": "b" * 64,
}
try:
    store.write_store(out_dir, [record], info)
except store.StoreError as exc:
    result = {"outcome": "StoreError", "message": str(exc)}
except BaseException as exc:
    result = {"outcome": type(exc).__name__, "message": str(exc)}
else:
    result = {"outcome": "returned"}
sys.stdout.write(json.dumps(result) + "\n")
"""


def _run_refusal_in_subprocess(testcase, out_dir, cwd):
    proc = subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            _REFUSAL_CHILD_SCRIPT,
            str(_STORE_DIR),
            str(out_dir),
        ],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    testcase.assertEqual(
        proc.returncode,
        0,
        msg=f"the isolated write_store refusal probe failed: "
            f"returncode={proc.returncode} stdout={proc.stdout!r} stderr={proc.stderr!r}",
    )
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    testcase.assertTrue(
        lines,
        msg=f"the isolated write_store probe printed no result; "
            f"stderr={proc.stderr!r}",
    )
    try:
        return json.loads(lines[-1])
    except json.JSONDecodeError as exc:
        testcase.fail(
            f"cannot parse the isolated write_store probe result {lines[-1]!r}: "
            f"{exc}; stderr={proc.stderr!r}"
        )


def _tree_state(root):
    root = str(root)
    entries = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames.sort()
        filenames.sort()
        relative_dir = os.path.relpath(dirpath, root)
        if relative_dir != ".":
            entries.append((relative_dir.replace(os.sep, "/"), "dir"))
        for name in filenames:
            path = os.path.join(dirpath, name)
            relative = os.path.relpath(path, root).replace(os.sep, "/")
            if os.path.islink(path):
                entries.append((relative, "symlink", os.readlink(path)))
            else:
                entries.append((relative, "file", Path(path).read_bytes()))
    entries.sort(key=lambda item: item[0])
    return entries


class DumpsRecordTests(unittest.TestCase):
    def test_dumps_record_uses_sorted_keys_ensure_ascii_false_and_no_newline(self):
        record = _make_record(text="Alpha “quoted” beta")
        blob = store.dumps_record(record)
        self.assertIsInstance(blob, str, msg="dumps_record must return a str")
        self.assertFalse(
            blob.endswith("\n"),
            msg="dumps_record must not include a trailing newline",
        )
        self.assertEqual(
            blob,
            json.dumps(record, sort_keys=True, ensure_ascii=False),
            msg="dumps_record must equal json.dumps(record, sort_keys=True, "
                "ensure_ascii=False)",
        )
        self.assertIn(
            "“quoted”",
            blob,
            msg="dumps_record must keep non-ASCII text raw (ensure_ascii=False)",
        )
        self.assertEqual(
            json.loads(blob),
            record,
            msg="dumps_record output must parse back to the same record",
        )


class ValidateRecordTests(unittest.TestCase):
    def test_valid_record_has_no_problems(self):
        record = _make_record()
        problems = store.validate_record(record, 8, 100)
        self.assertIsInstance(problems, list)
        self.assertEqual(
            problems,
            [],
            msg="a valid record must produce an empty problem list",
        )

    def test_accepts_boundary_tokens_and_vectors_within_norm_tolerance(self):
        info = _make_embedder_info(dim=8, max_tokens=100)
        base = _unit_vector(8)
        slightly_scaled = [value * (1.0 + 5e-5) for value in base]
        valid_records = [
            _make_record(tokens=1),
            _make_record(tokens=info["max_tokens"]),
            _make_record(dim=8, vector=slightly_scaled, tokens=2),
        ]
        for index, record in enumerate(valid_records):
            with self.subTest(case=index):
                problems = store.validate_record(record, 8, info["max_tokens"])
                self.assertEqual(
                    problems,
                    [],
                    msg=f"valid boundary record {index} must be accepted: {problems!r}",
                )

    def test_rejects_non_dict_records(self):
        for bad in ([], "record", 12, None):
            with self.subTest(bad_type=type(bad).__name__):
                _assert_invalid(self, bad, label="non-dict")

    def test_rejects_each_missing_record_key(self):
        for key in RECORD_KEYS:
            with self.subTest(missing_key=key):
                record = copy.deepcopy(_make_record())
                del record[key]
                _assert_invalid(self, record, label=f"missing {key}")

    def test_rejects_missing_section_keys(self):
        for key in ("number", "title"):
            with self.subTest(missing_section_key=key):
                record = copy.deepcopy(_make_record())
                del record["section"][key]
                _assert_invalid(self, record, label=f"missing section.{key}")

    def test_rejects_wrong_types(self):
        cases = (
            ("id", 123),
            ("source_id", 123),
            ("source", 123),
            ("section", "not an object"),
            ("ordinal", "1"),
            ("line_start", "1"),
            ("line_end", None),
            ("text", 123),
            ("text_sha256", 123),
            ("word_count", "2"),
            ("tokens", "2"),
            ("tokens", 2.0),
            ("vector", "not a list"),
            ("vector", {"0": 1.0}),
        )
        for key, bad_value in cases:
            with self.subTest(key=key, value_type=type(bad_value).__name__):
                record = copy.deepcopy(_make_record())
                record[key] = bad_value
                _assert_invalid(self, record, label=f"{key} wrong type")

        for key, bad_value in (("number", "1"), ("title", 123)):
            with self.subTest(section_key=key):
                record = copy.deepcopy(_make_record())
                record["section"][key] = bad_value
                _assert_invalid(self, record, label=f"section.{key} wrong type")

    def test_rejects_bool_where_int_is_required(self):
        fields = ("ordinal", "line_start", "line_end", "word_count", "tokens")
        for field in fields:
            with self.subTest(field=field):
                record = copy.deepcopy(_make_record())
                record[field] = True
                _assert_invalid(self, record, label=f"{field} bool")

        record = copy.deepcopy(_make_record())
        record["section"]["number"] = True
        _assert_invalid(self, record, label="section.number bool")

    def test_rejects_empty_and_whitespace_strings(self):
        for value in ("", "   ", "\t"):
            with self.subTest(field="source", value=value):
                record = _make_record(source=value, tokens=1)
                _assert_invalid(self, record, label=f"source={value!r}")

            with self.subTest(field="source_id", value=value):
                record = _make_record(source_id=value, tokens=1)
                _assert_invalid(self, record, label=f"source_id={value!r}")

            with self.subTest(field="section.title", value=value):
                record = _make_record(title=value, tokens=1)
                _assert_invalid(self, record, label=f"title={value!r}")

            with self.subTest(field="text", value=value):
                record = _make_record(text=value, tokens=1)
                _assert_invalid(self, record, label=f"text={value!r}")

    def test_rejects_invalid_section_number_ordinal_and_line_ranges(self):
        cases = (
            ("section.number 0", _make_record(number=0, tokens=2), "number 0"),
            ("section.number negative", _make_record(number=-1, tokens=2), "number neg"),
            ("ordinal 0", _make_record(ordinal=0, tokens=2), "ordinal 0"),
            (
                "line_start 0",
                _make_record(line_start=0, line_end=5, tokens=2),
                "line_start 0",
            ),
            (
                "line_end 0",
                _make_record(line_start=1, line_end=0, tokens=2),
                "line_end 0",
            ),
            (
                "line_start after line_end",
                _make_record(line_start=5, line_end=4, tokens=2),
                "line_start > line_end",
            ),
        )
        for label, record, _ in cases:
            with self.subTest(case=label):
                _assert_invalid(self, record, label=label)

    def test_rejects_bad_text_sha256(self):
        original = _make_record()
        uppercase = original["text_sha256"].upper()
        self.assertNotEqual(original["text_sha256"], uppercase)
        for label, bad_hash in (
            ("wrong digest", "0" * 64),
            ("uppercase digest", uppercase),
            ("empty digest", ""),
        ):
            with self.subTest(case=label):
                record = copy.deepcopy(original)
                record["text_sha256"] = bad_hash
                _assert_invalid(self, record, label=label)

    def test_rejects_wrong_word_count(self):
        record = copy.deepcopy(_make_record(text="Alpha beta gamma"))
        record["word_count"] = record["word_count"] + 1
        _assert_invalid(self, record, label="wrong word_count")

        record = copy.deepcopy(_make_record(text="Alpha beta gamma"))
        record["word_count"] = 0
        _assert_invalid(self, record, label="zero word_count")

    def test_rejects_bad_id_formula(self):
        bad_ids = (
            "",
            "doc:1:001",
            "doc:01:1",
            "doc:01:0001",
            "doc:00:001",
            "other:01:001",
            "doc:01:999",
        )
        for bad_id in bad_ids:
            with self.subTest(bad_id=bad_id):
                record = copy.deepcopy(_make_record())
                record["id"] = bad_id
                _assert_invalid(self, record, label=f"id={bad_id!r}")

    def test_tokens_must_be_int_in_range(self):
        record = _make_record(tokens=1)
        self.assertEqual(
            store.validate_record(record, 8, 100),
            [],
            msg="tokens=1 must be accepted",
        )
        record = _make_record(tokens=100)
        self.assertEqual(
            store.validate_record(record, 8, 100),
            [],
            msg="tokens=max_tokens must be accepted",
        )

        for bad_tokens in (0, -1, 101):
            with self.subTest(tokens=bad_tokens):
                record = _make_record(tokens=bad_tokens)
                _assert_invalid(self, record, dim=8, max_tokens=100, label="tokens range")

        record = _make_record(tokens=11)
        _assert_invalid(self, record, dim=8, max_tokens=10, label="tokens over limit")
        self.assertEqual(
            store.validate_record(record, 8, 11),
            [],
            msg="the max_tokens argument must control the upper bound",
        )

    def test_vector_checks_length_finiteness_type_and_norm(self):
        dim = 8
        base = _unit_vector(dim)

        for label, bad_vector in (
            ("too short", base[:-1]),
            ("too long", base + [0.0]),
            ("empty", []),
        ):
            with self.subTest(case=label):
                record = _make_record(dim=dim, vector=bad_vector)
                _assert_invalid(self, record, dim=dim, label=label)

        for label, bad_value in (
            ("nan", float("nan")),
            ("inf", float("inf")),
            ("-inf", float("-inf")),
        ):
            with self.subTest(case=label):
                vector = list(base)
                vector[0] = bad_value
                record = _make_record(dim=dim, vector=vector)
                _assert_invalid(self, record, dim=dim, label=label)

        true_vector = [True] + [0.0] * (dim - 1)
        record = _make_record(dim=dim, vector=true_vector)
        _assert_invalid(self, record, dim=dim, label="vector bool True")

        false_vector = [False] + [1.0 / math.sqrt(dim - 1)] * (dim - 1)
        record = _make_record(dim=dim, vector=false_vector)
        _assert_invalid(self, record, dim=dim, label="vector bool False")

        string_vector = list(base)
        string_vector[0] = str(base[0])
        record = _make_record(dim=dim, vector=string_vector)
        _assert_invalid(self, record, dim=dim, label="vector string element")

        none_vector = list(base)
        none_vector[0] = None
        record = _make_record(dim=dim, vector=none_vector)
        _assert_invalid(self, record, dim=dim, label="vector None element")

        for label, scale in (
            ("all zero", None),
            ("norm 2", 2.0),
            ("norm 1.01", 1.01),
            ("norm 0.99", 0.99),
        ):
            with self.subTest(case=label):
                if scale is None:
                    vector = [0.0] * dim
                else:
                    vector = [value * scale for value in base]
                record = _make_record(dim=dim, vector=vector)
                _assert_invalid(self, record, dim=dim, label=label)

        record = _make_record(dim=4, vector=_unit_vector(4))
        self.assertEqual(
            store.validate_record(record, 4, 100),
            [],
            msg="a vector of exactly dim elements must be accepted",
        )
        _assert_invalid(
            self,
            record,
            dim=8,
            label="dim argument must control the vector length",
        )


    def test_vector_components_must_have_exact_float_type(self):
        dim = 8
        float_vector = [0.0] * dim
        float_vector[0] = 1.0
        self.assertEqual(
            store.validate_record(
                _make_record(dim=dim, vector=float_vector), dim, 100
            ),
            [],
            msg="a unit vector of float components must be accepted",
        )

        int_first = [0.0] * dim
        int_first[0] = 1
        int_zero = [1.0] + [0] * (dim - 1)
        bool_true = [0.0] * dim
        bool_true[0] = True
        bool_false = [1.0, False] + [0.0] * (dim - 2)
        cases = (
            ("int 1 component (norm 1 if accepted)", int_first),
            ("int 0 components (norm 1 if accepted)", int_zero),
            ("bool True component (norm 1 if accepted)", bool_true),
            ("bool False component (norm 1 if accepted)", bool_false),
        )
        for label, vector in cases:
            with self.subTest(case=label):
                record = _make_record(dim=dim, vector=vector)
                _assert_invalid(
                    self,
                    record,
                    dim=dim,
                    max_tokens=100,
                    label=label,
                )


    def test_rejects_lone_surrogate_text_without_raising(self):
        # Clarification 20: text that cannot be encoded as UTF-8 must be
        # reported as a problem string, never crash with UnicodeEncodeError.
        text = "Lone surrogate \ud800 in the text."
        record = _make_record(text="Placeholder text.")
        record["text"] = text
        record["text_sha256"] = hashlib.sha256(
            text.encode("utf-8", errors="surrogatepass")
        ).hexdigest()
        record["word_count"] = len(text.split())
        _assert_invalid(
            self,
            record,
            dim=8,
            max_tokens=100,
            label="lone surrogate in text",
        )


class WriteReadStoreTests(unittest.TestCase):
    def _sample_records(self):
        return [
            _make_record(
                source_id="doc-a",
                source="corpus/a.txt",
                number=1,
                ordinal=1,
                text="Alpha “one” beta",
            ),
            _make_record(
                source_id="doc-a",
                source="corpus/a.txt",
                number=1,
                ordinal=2,
                line_start=3,
                line_end=4,
                text="Second paragraph",
            ),
            _make_record(
                source_id="doc-b",
                source="corpus/b.txt",
                number=2,
                ordinal=1,
                text="Üünicode text",
            ),
        ]

    def test_round_trip_manifest_fields_and_exact_file_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_dir = tmp_path / "store"
            info = _make_embedder_info(dim=8, max_tokens=100)
            records = self._sample_records()
            self.assertTrue(records, msg="test records must not be empty")

            returned_manifest = store.write_store(
                str(out_dir), records, info
            )

            self.assertTrue(out_dir.is_dir(), msg="write_store must create out_dir")
            names = sorted(entry.name for entry in out_dir.iterdir())
            self.assertEqual(
                names,
                ["manifest.json", "records.jsonl"],
                msg="a store directory must contain records.jsonl and manifest.json",
            )
            self.assertEqual(
                _leftover_temps(tmp_path, out_dir.name),
                [],
                msg="no temporary directory may be left behind",
            )

            expected_records_bytes = "".join(
                json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n"
                for record in records
            ).encode("utf-8")
            actual_records_bytes = (out_dir / "records.jsonl").read_bytes()
            self.assertEqual(
                actual_records_bytes,
                expected_records_bytes,
                msg="records.jsonl must be sorted-key UTF-8 JSONL in chunk order, "
                    "newline terminated, with ensure_ascii=False",
            )
            self.assertEqual(
                store.dumps_record(records[0]) + "\n",
                json.dumps(records[0], sort_keys=True, ensure_ascii=False) + "\n",
            )

            expected_manifest = {
                "format": "lab01-store/1",
                "write_complete": True,
                "record_count": len(records),
                "records_sha256": hashlib.sha256(expected_records_bytes).hexdigest(),
                "vector_dim": info["dim"],
                "embedder": info,
                "max_tokens_observed": max(record["tokens"] for record in records),
                "source_ids": sorted({record["source_id"] for record in records}),
                "failed_inputs": [],
            }
            self.assertEqual(
                set(returned_manifest.keys()),
                MANIFEST_KEYS,
                msg="the manifest must contain exactly the contract's fields",
            )
            self.assertEqual(
                returned_manifest,
                expected_manifest,
                msg="write_store must return the manifest with the contract's fields",
            )

            manifest_bytes = (out_dir / "manifest.json").read_bytes()
            expected_manifest_bytes = (
                json.dumps(expected_manifest, indent=2, sort_keys=True, ensure_ascii=False)
                + "\n"
            ).encode("utf-8")
            self.assertEqual(
                manifest_bytes,
                expected_manifest_bytes,
                msg="manifest.json must be indent=2, sort_keys=True, "
                    "ensure_ascii=False plus a final newline",
            )
            self.assertEqual(
                json.loads(manifest_bytes.decode("utf-8")),
                expected_manifest,
            )

            stored_manifest = json.loads(
                (out_dir / "manifest.json").read_text(encoding="utf-8")
            )
            result = store.read_store(str(out_dir))
            self.assertIsInstance(
                result, tuple, msg="read_store must return a tuple"
            )
            self.assertEqual(
                len(result), 2, msg="read_store must return (manifest, records)"
            )
            read_manifest, read_records = result
            self.assertEqual(
                read_manifest,
                stored_manifest,
                msg="read_store must return manifest.json's content",
            )
            self.assertEqual(
                read_records,
                records,
                msg="read_store must return the stored records in order",
            )

    def test_failed_inputs_are_preserved_in_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_dir = tmp_path / "store"
            records = self._sample_records()
            info = _make_embedder_info()
            failed_inputs = [
                {"path": "missing.txt", "reason": "No such file or directory"},
                {"path": "bad-utf8.txt", "reason": "invalid UTF-8"},
                {"path": "later.txt", "reason": "permission denied"},
            ]
            manifest = store.write_store(
                str(out_dir), records, info, failed_inputs=failed_inputs
            )
            self.assertEqual(
                manifest["failed_inputs"],
                failed_inputs,
                msg="failed_inputs must be stored in input order as "
                    "{'path', 'reason'} objects",
            )
            read_manifest, _read_records = store.read_store(str(out_dir))
            self.assertEqual(read_manifest["failed_inputs"], failed_inputs)

    def test_second_write_is_byte_identical_and_contains_no_absolute_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            info = _make_embedder_info()
            records = self._sample_records()
            self.assertTrue(records, msg="test records must not be empty")

            out_one = tmp_path / "store-one"
            store.write_store(str(out_one), records, info)
            first_records = (out_one / "records.jsonl").read_bytes()
            first_manifest = (out_one / "manifest.json").read_bytes()

            store.write_store(str(out_one), records, info)
            self.assertEqual(
                (out_one / "records.jsonl").read_bytes(),
                first_records,
                msg="rewriting the same store must give byte-identical records.jsonl",
            )
            self.assertEqual(
                (out_one / "manifest.json").read_bytes(),
                first_manifest,
                msg="rewriting the same store must give byte-identical manifest.json",
            )
            self.assertEqual(
                _leftover_temps(tmp_path, out_one.name),
                [],
                msg="no temporary directory may be left behind after rewrites",
            )

            out_two = tmp_path / "store-two"
            store.write_store(str(out_two), records, info)
            self.assertEqual(
                (out_two / "records.jsonl").read_bytes(),
                first_records,
                msg="two stores from the same inputs must have identical "
                    "records.jsonl bytes",
            )
            self.assertEqual(
                (out_two / "manifest.json").read_bytes(),
                first_manifest,
                msg="two stores from the same inputs must have identical "
                    "manifest.json bytes",
            )
            self.assertNotIn(
                str(tmp_path).encode("utf-8"),
                first_manifest,
                msg="manifest.json must not contain the absolute output path",
            )
            self.assertNotIn(
                str(tmp_path).encode("utf-8"),
                first_records,
                msg="records.jsonl must not contain the absolute output path when "
                    "records use relative source names",
            )

    def test_replaces_existing_store_whole(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_dir = tmp_path / "store"
            old_records = [_make_record(text="Old record text.")]
            new_records = [
                _make_record(text="New record one."),
                _make_record(ordinal=2, line_start=3, line_end=3, text="New record two."),
            ]
            info = _make_embedder_info()
            store.write_store(str(out_dir), old_records, info)
            (out_dir / "sentinel.txt").write_text("old store sentinel", encoding="utf-8")

            store.write_store(str(out_dir), new_records, info)
            read_manifest, read_records = store.read_store(str(out_dir))
            self.assertEqual(read_records, new_records)
            self.assertEqual(read_manifest["record_count"], len(new_records))
            self.assertFalse(
                (out_dir / "sentinel.txt").exists(),
                msg="replacing a store must remove the old store directory whole",
            )
            self.assertEqual(_leftover_temps(tmp_path, out_dir.name), [])

    def test_refuses_empty_record_list_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_dir = tmp_path / "empty-store"
            with self.assertRaises(
                store.StoreError,
                msg="write_store must refuse an empty record list with StoreError",
            ):
                store.write_store(str(out_dir), [], _make_embedder_info())
            self.assertFalse(
                out_dir.exists(),
                msg="a refused write_store must not create out_dir",
            )
            self.assertEqual(_leftover_temps(tmp_path, out_dir.name), [])

    def test_refuses_invalid_records_before_writing_anything(self):
        info = _make_embedder_info(dim=8, max_tokens=100)

        def bad_missing_key():
            record = _make_record()
            del record["tokens"]
            return record

        def bad_text_hash():
            record = _make_record()
            record["text_sha256"] = "0" * 64
            return record

        def bad_vector_zero():
            record = _make_record(dim=8)
            record["vector"] = [0.0] * 8
            return record

        def bad_vector_length():
            record = _make_record(dim=8)
            record["vector"] = record["vector"][:-1]
            return record

        def bad_tokens():
            record = _make_record(tokens=101)
            return record

        def bad_source():
            record = _make_record(source="")
            return record

        cases = (
            ("missing key", bad_missing_key),
            ("bad text hash", bad_text_hash),
            ("zero vector", bad_vector_zero),
            ("short vector", bad_vector_length),
            ("tokens over limit", bad_tokens),
            ("empty source", bad_source),
            ("not a dict", lambda: "not a record"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            for index, (label, factory) in enumerate(cases):
                with self.subTest(case=label):
                    out_dir = tmp_path / f"invalid-store-{index}"
                    valid = _make_record(text="A valid record.")
                    invalid = factory()
                    self.assertTrue(valid, msg="valid record fixture must exist")
                    with self.assertRaises(
                        store.StoreError,
                        msg=f"write_store must refuse an invalid record ({label})",
                    ):
                        store.write_store(
                            str(out_dir), [valid, invalid], info
                        )
                    self.assertFalse(
                        out_dir.exists(),
                        msg=f"a refused write_store ({label}) must not create out_dir",
                    )
                    self.assertEqual(
                        _leftover_temps(tmp_path, out_dir.name),
                        [],
                        msg=f"a refused write_store ({label}) must leave no temp dir",
                    )

    def test_refusal_leaves_an_existing_store_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            info = _make_embedder_info()
            out_dir, _manifest, _records, _info = _create_store(tmp_path, info=info)
            records_before = (out_dir / "records.jsonl").read_bytes()
            manifest_before = (out_dir / "manifest.json").read_bytes()

            valid = _make_record(text="Valid replacement record.")
            invalid = _make_record(text="Invalid replacement record.")
            invalid["vector"] = [0.0] * len(invalid["vector"])
            self.assertTrue(valid, msg="valid record fixture must exist")

            with self.assertRaises(store.StoreError):
                store.write_store(str(out_dir), [valid, invalid], info)

            self.assertEqual(
                (out_dir / "records.jsonl").read_bytes(),
                records_before,
                msg="a refused write must leave existing records.jsonl untouched",
            )
            self.assertEqual(
                (out_dir / "manifest.json").read_bytes(),
                manifest_before,
                msg="a refused write must leave existing manifest.json untouched",
            )
            self.assertEqual(_leftover_temps(tmp_path, out_dir.name), [])
            read_manifest, read_records = store.read_store(str(out_dir))
            self.assertEqual(read_manifest, json.loads(manifest_before.decode("utf-8")))
            self.assertEqual(len(read_records), 3)


    def test_write_store_rejects_lone_surrogate_text_with_store_error(self):
        # Clarification 20: never raise UnicodeEncodeError from write_store.
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_dir = tmp_path / "surrogate-store"
            text = "Lone surrogate \ud800 in the text."
            record = _make_record(text="Placeholder text.")
            record["text"] = text
            record["text_sha256"] = hashlib.sha256(
                text.encode("utf-8", errors="surrogatepass")
            ).hexdigest()
            record["word_count"] = len(text.split())

            with self.assertRaises(
                store.StoreError,
                msg="write_store must raise StoreError for a lone surrogate in "
                    "record text, not UnicodeEncodeError",
            ):
                store.write_store(
                    str(out_dir), [record], _make_embedder_info()
                )
            self.assertFalse(
                out_dir.exists(),
                msg="a refused surrogate write must not create out_dir",
            )
            self.assertEqual(
                sorted(entry.name for entry in tmp_path.iterdir()),
                [],
                msg="a refused surrogate write must leave no temporary directory",
            )

    def test_write_store_rejects_lone_surrogate_in_embedder_info(self):
        # Clarification 20: a lone surrogate in embedder_info (not in a record)
        # is converted from UnicodeEncodeError to StoreError, before anything
        # is created.
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_dir = tmp_path / "surrogate-info-store"
            info = _make_embedder_info()
            info["model_id"] = "bad\ud800model"
            record = _make_record(text="Valid record text.")
            with self.assertRaises(
                store.StoreError,
                msg="write_store must raise StoreError for a lone surrogate in "
                    "embedder_info, not UnicodeEncodeError",
            ):
                store.write_store(str(out_dir), [record], info)
            self.assertFalse(
                out_dir.exists(),
                msg="a refused surrogate embedder_info write must not create out_dir",
            )
            self.assertEqual(
                sorted(entry.name for entry in tmp_path.iterdir()),
                [],
                msg="a refused surrogate embedder_info write must leave no "
                    "temporary or holder directory",
            )

    def test_write_store_rejects_lone_surrogate_in_failed_inputs_path(self):
        # Clarification 20: failed_inputs text that cannot be encoded as UTF-8
        # must raise StoreError, never UnicodeEncodeError, and leave nothing.
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_dir = tmp_path / "surrogate-failed-store"
            info = _make_embedder_info()
            record = _make_record(text="Valid record text.")
            failed_inputs = [
                {"path": "bad\ud800path.txt", "reason": "unreadable"}
            ]
            with self.assertRaises(
                store.StoreError,
                msg="write_store must raise StoreError for a lone surrogate in "
                    "a failed_inputs path, not UnicodeEncodeError",
            ):
                store.write_store(
                    str(out_dir),
                    [record],
                    info,
                    failed_inputs=failed_inputs,
                )
            self.assertFalse(
                out_dir.exists(),
                msg="a refused surrogate failed_inputs write must not create out_dir",
            )
            self.assertEqual(
                sorted(entry.name for entry in tmp_path.iterdir()),
                [],
                msg="a refused surrogate failed_inputs write must leave no "
                    "temporary or holder directory",
            )


class WriteStoreReplacementRegressionTests(unittest.TestCase):
    """Clarifications 18 and 19: replacement cleanup and name handling."""

    def test_unremovable_entry_in_old_store_does_not_fail_replacement(self):
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest("read-only directory is not unremovable as root")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_dir = tmp_path / "store"
            info = _make_embedder_info()
            old_records = [_make_record(text="Old record text.")]
            new_records = [
                _make_record(text="New record one."),
                _make_record(
                    ordinal=2,
                    line_start=3,
                    line_end=3,
                    text="New record two.",
                ),
            ]
            store.write_store(str(out_dir), old_records, info)
            locked_dir = out_dir / "unremovable-dir"
            locked_dir.mkdir()
            (locked_dir / "keep.txt").write_bytes(b"cannot be removed\n")
            os.chmod(locked_dir, 0o555)
            try:
                manifest = store.write_store(
                    str(out_dir), new_records, info
                )
                read_manifest, read_records = store.read_store(str(out_dir))
            finally:
                # Restore write permission on any copy left in a leftover
                # holder so TemporaryDirectory cleanup can remove it.
                for dirpath, dirnames, _filenames in os.walk(tmp_path):
                    for dirname in dirnames:
                        if dirname == locked_dir.name:
                            try:
                                os.chmod(
                                    os.path.join(dirpath, dirname), 0o755
                                )
                            except OSError:
                                pass

            self.assertEqual(
                read_records,
                new_records,
                msg="once the new store is installed it must be kept even if "
                    "removing the old holder directory fails",
            )
            self.assertEqual(read_manifest, manifest)
            self.assertEqual(manifest["record_count"], len(new_records))

    def test_failed_second_rename_restores_old_store_byte_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_dir = tmp_path / "store"
            info = _make_embedder_info()
            old_records = [_make_record(text="Old record text.")]
            new_records = [_make_record(text="New record text.")]
            store.write_store(str(out_dir), old_records, info)
            (out_dir / "old-sentinel.txt").write_bytes(b"old store sentinel\n")
            old_manifest = (out_dir / "manifest.json").read_bytes()
            old_records_bytes = (out_dir / "records.jsonl").read_bytes()
            before_tree = _tree_state(out_dir)

            original_rename = os.rename
            rename_calls = []

            def flaky_rename(src, dst, *args, **kwargs):
                rename_calls.append((src, dst))
                if len(rename_calls) == 2:
                    raise OSError("simulated failure on the second rename")
                return original_rename(src, dst, *args, **kwargs)

            with mock.patch.object(
                store.os, "rename", side_effect=flaky_rename
            ):
                with self.assertRaises(
                    store.StoreError,
                    msg="a failure of the second rename must raise StoreError",
                ):
                    store.write_store(str(out_dir), new_records, info)

            self.assertGreaterEqual(
                len(rename_calls),
                2,
                msg="replacement of an existing store must perform renames",
            )
            self.assertEqual(
                (out_dir / "manifest.json").read_bytes(),
                old_manifest,
                msg="a failed second rename must restore the old manifest "
                    "byte-identically",
            )
            self.assertEqual(
                (out_dir / "records.jsonl").read_bytes(),
                old_records_bytes,
                msg="a failed second rename must restore the old records "
                    "byte-identically",
            )
            self.assertEqual(
                _tree_state(out_dir),
                before_tree,
                msg="a failed second rename must leave the whole old store "
                    "untouched",
            )
            read_manifest, read_records = store.read_store(str(out_dir))
            self.assertEqual(read_records, old_records)
            self.assertEqual(
                read_manifest["records_sha256"],
                hashlib.sha256(old_records_bytes).hexdigest(),
            )

    def test_preexisting_tmp_and_old_sibling_directories_survive(self):
        pid = os.getpid()
        for mode in ("fresh", "replace"):
            with self.subTest(mode=mode):
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_path = Path(tmp)
                    out_dir = tmp_path / "store"
                    info = _make_embedder_info()
                    if mode == "replace":
                        store.write_store(
                            str(out_dir),
                            [_make_record(text="Old record text.")],
                            info,
                        )
                    sibling_data = {}
                    for sibling_name in (
                        f".{out_dir.name}.tmp-1",
                        f".{out_dir.name}.old-1",
                        f".{out_dir.name}.tmp-{pid}",
                        f".{out_dir.name}.old-{pid}",
                    ):
                        sibling = tmp_path / sibling_name
                        sibling.mkdir()
                        payload = f"keep sibling {sibling_name}\n".encode("utf-8")
                        (sibling / "keep.txt").write_bytes(payload)
                        sibling_data[sibling_name] = payload

                    new_records = [
                        _make_record(text="Fresh record one."),
                        _make_record(
                            ordinal=2,
                            line_start=3,
                            line_end=3,
                            text="Fresh record two.",
                        ),
                    ]
                    store.write_store(str(out_dir), new_records, info)
                    _manifest, read_records = store.read_store(str(out_dir))
                    self.assertEqual(read_records, new_records)

                    for sibling_name, payload in sibling_data.items():
                        sibling = tmp_path / sibling_name
                        self.assertTrue(
                            sibling.is_dir(),
                            msg=f"{mode}: pre-existing sibling {sibling_name} "
                                "must survive",
                        )
                        self.assertEqual(
                            sorted(entry.name for entry in sibling.iterdir()),
                            ["keep.txt"],
                            msg=f"{mode}: pre-existing sibling {sibling_name} "
                                "must retain only its original file",
                        )
                        self.assertEqual(
                            (sibling / "keep.txt").read_bytes(),
                            payload,
                            msg=f"{mode}: contents of pre-existing sibling "
                                f"{sibling_name} must survive unchanged",
                        )

    def test_basename_255_bytes_ascii_and_61_emoji_work_fresh_and_replace(self):
        # Clarification 22: temp and holder prefixes shorten the basename by
        # encoded bytes, not by characters, and cut only at a character
        # boundary. 255 ASCII bytes and 61 x U+1F600 (244 bytes) must work.
        info = _make_embedder_info()
        old_records = [_make_record(text="Old basename record.")]
        new_records = [
            _make_record(text="New basename record one."),
            _make_record(
                ordinal=2,
                line_start=3,
                line_end=3,
                text="New basename record two.",
            ),
        ]
        names = (
            ("ascii-255", "s" * 255, 255),
            ("emoji-61", "\U0001F600" * 61, 244),
        )
        for label, name, expected_bytes in names:
            with self.subTest(name=label):
                self.assertEqual(
                    len(name.encode("utf-8")),
                    expected_bytes,
                    msg="basename fixture must have the documented byte length",
                )
                for mode in ("fresh", "replace"):
                    with self.subTest(name=label, mode=mode):
                        with tempfile.TemporaryDirectory() as tmp:
                            tmp_path = Path(tmp)
                            out_dir = tmp_path / name
                            if mode == "replace":
                                store.write_store(
                                    str(out_dir), old_records, info
                                )
                                self.assertTrue(
                                    (out_dir / "manifest.json").is_file(),
                                    msg="the existing store fixture must be complete",
                                )
                            manifest = store.write_store(
                                str(out_dir), new_records, info
                            )
                            self.assertEqual(manifest["record_count"], 2)
                            read_manifest, read_records = store.read_store(
                                str(out_dir)
                            )
                            self.assertEqual(read_records, new_records)
                            self.assertEqual(read_manifest, manifest)
                            self.assertEqual(
                                sorted(
                                    entry.name
                                    for entry in tmp_path.iterdir()
                                ),
                                [name],
                                msg=f"{label} {mode}: a {expected_bytes}-byte "
                                    "basename must work and leave no temporary "
                                    "or holder directory behind",
                            )

    def test_basename_longer_than_255_bytes_is_store_error_before_writing(self):
        # Clarification 22: 256 bytes is refused up front with a StoreError
        # whose message says 255 bytes, before any temp directory or rename is
        # attempted (the later rename failure would also be a StoreError, but
        # with a different message and after a temp directory was created).
        info = _make_embedder_info()
        records = [_make_record(text="Overlong basename record.")]
        cases = (
            ("ascii-256", "s" * 256),
            ("emoji-64", "\U0001F600" * 64),
        )
        for label, name in cases:
            with self.subTest(name=label):
                self.assertEqual(
                    len(name.encode("utf-8")),
                    256,
                    msg="overlong basename fixture must be 256 encoded bytes",
                )
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_path = Path(tmp)
                    out_dir = tmp_path / name
                    with mock.patch.object(
                        store.tempfile, "mkdtemp"
                    ) as mkdtemp_mock:
                        mkdtemp_mock.side_effect = AssertionError(
                            "a >255-byte basename must be refused before "
                            "creating a temporary directory"
                        )
                        with mock.patch.object(
                            store.os, "rename"
                        ) as rename_mock:
                            rename_mock.side_effect = AssertionError(
                                "a >255-byte basename must be refused before "
                                "any rename"
                            )
                            with self.assertRaises(
                                store.StoreError,
                                msg="a 256-byte basename must raise "
                                    "StoreError, not OSError",
                            ) as caught:
                                store.write_store(
                                    str(out_dir), records, info
                                )
                    self.assertIn(
                        "255",
                        str(caught.exception),
                        msg="the >255-byte StoreError message must mention "
                            "255 bytes",
                    )
                    self.assertEqual(
                        sorted(
                            entry.name for entry in tmp_path.iterdir()
                        ),
                        [],
                        msg=f"{label}: a refused overly long basename must "
                            "create nothing",
                    )


class WriteStorePathRefusalTests(unittest.TestCase):
    """Clarification 12: write_store never destroys anything that is not a store."""

    def test_refuses_existing_regular_file_and_leaves_it_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            target = tmp_path / "precious-file.txt"
            content = b"precious bytes that must survive\n"
            target.write_bytes(content)

            with self.assertRaises(
                store.StoreError,
                msg="write_store must refuse an out_dir that is a regular file",
            ):
                store.write_store(
                    str(target), [_make_record()], _make_embedder_info()
                )

            self.assertTrue(
                target.is_file(),
                msg="the existing regular file must still be a regular file",
            )
            self.assertEqual(
                target.read_bytes(),
                content,
                msg="the existing regular file's bytes must survive untouched",
            )
            self.assertEqual(
                _leftover_temps(tmp_path, target.name),
                [],
                msg="a refused write_store must leave no temporary directory",
            )

    def test_refuses_non_store_directory_with_a_file_and_leaves_it_untouched(self):
        cases = (
            ("plain file", {"keep.txt": b"keep these bytes untouched\n"}),
            (
                "wrong manifest format",
                {
                    "manifest.json": b'{"format": "some-other/1"}\n',
                    "keep.txt": b"keep these bytes untouched\n",
                },
            ),
            (
                "records only without a manifest",
                {"records.jsonl": b"{}\n", "keep.txt": b"keep these bytes untouched\n"},
            ),
        )
        for index, (label, files) in enumerate(cases):
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_path = Path(tmp)
                    target = tmp_path / f"not-a-store-{index}"
                    target.mkdir()
                    for name, content in files.items():
                        (target / name).write_bytes(content)

                    with self.assertRaises(
                        store.StoreError,
                        msg=f"write_store must refuse a non-store directory ({label})",
                    ):
                        store.write_store(
                            str(target), [_make_record()], _make_embedder_info()
                        )

                    self.assertTrue(
                        target.is_dir(),
                        msg="the non-store directory must still exist",
                    )
                    for name, content in files.items():
                        with self.subTest(file=name):
                            self.assertTrue(
                                (target / name).is_file(),
                                msg=f"{name} must survive the refused write",
                            )
                            self.assertEqual(
                                (target / name).read_bytes(),
                                content,
                                msg=f"{name} must survive untouched",
                            )
                    self.assertEqual(
                        sorted(entry.name for entry in target.iterdir()),
                        sorted(files),
                        msg="the non-store directory must contain only its original files",
                    )
                    self.assertEqual(_leftover_temps(tmp_path, target.name), [])

    def test_refuses_symlink_and_leaves_the_link_and_target_untouched(self):
        if not hasattr(os, "symlink"):
            self.skipTest("this platform has no os.symlink")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            target_dir = tmp_path / "empty-target"
            target_dir.mkdir()
            link = tmp_path / "store-link"
            try:
                os.symlink(str(target_dir), str(link))
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"cannot create symlinks: {exc}")

            with self.assertRaises(
                store.StoreError,
                msg="write_store must refuse an out_dir that is a symlink",
            ):
                store.write_store(str(link), [_make_record()], _make_embedder_info())

            self.assertTrue(
                link.is_symlink(),
                msg="the symlink must still be a symlink after the refused write",
            )
            self.assertEqual(
                os.readlink(str(link)),
                str(target_dir),
                msg="the symlink must still point at its original target",
            )
            self.assertTrue(
                target_dir.is_dir(),
                msg="the symlink's target directory must survive untouched",
            )
            self.assertEqual(
                sorted(entry.name for entry in target_dir.iterdir()),
                [],
                msg="nothing may be written through the symlink into its target",
            )
            self.assertEqual(_leftover_temps(tmp_path, link.name), [])

            dangling_target = tmp_path / "missing-target"
            dangling = tmp_path / "dangling-link"
            try:
                os.symlink(str(dangling_target), str(dangling))
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"cannot create dangling symlink: {exc}")
            with self.assertRaises(
                store.StoreError,
                msg="write_store must refuse a dangling symlink",
            ):
                store.write_store(
                    str(dangling), [_make_record()], _make_embedder_info()
                )
            self.assertTrue(dangling.is_symlink(), msg="the dangling symlink must remain")
            self.assertFalse(
                dangling_target.exists(),
                msg="a refused write must not create the dangling symlink's target",
            )
            self.assertEqual(_leftover_temps(tmp_path, dangling.name), [])

    def test_refuses_missing_parent_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            missing_parent = tmp_path / "missing-parent"
            target = missing_parent / "store"
            self.assertFalse(missing_parent.exists())

            with self.assertRaises(
                store.StoreError,
                msg="write_store must raise StoreError when the parent directory "
                    "does not exist",
            ):
                store.write_store(
                    str(target), [_make_record()], _make_embedder_info()
                )

            self.assertFalse(
                missing_parent.exists(),
                msg="a refused write_store must not create the missing parent",
            )
            self.assertFalse(
                target.exists(), msg="a refused write_store must not create out_dir"
            )
            self.assertEqual(
                sorted(entry.name for entry in tmp_path.iterdir()),
                [],
                msg="a refused write_store must not leave temporary directories",
            )

    def test_refuses_empty_and_whitespace_paths_without_touching_cwd(self):
        for out_dir, label in (
            ("", "empty string"),
            ("   ", "spaces"),
            ("\t", "tab"),
            (" \t ", "mixed whitespace"),
        ):
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_path = Path(tmp)
                    work = tmp_path / "work"
                    work.mkdir()
                    marker = work / "marker.txt"
                    marker.write_bytes(b"must survive\n")
                    before = _tree_state(tmp_path)

                    result = _run_refusal_in_subprocess(self, out_dir, work)
                    after = _tree_state(tmp_path)

                    self.assertEqual(
                        result.get("outcome"),
                        "StoreError",
                        msg=f"write_store({out_dir!r}) must raise StoreError, "
                            f"got {result!r}",
                    )
                    self.assertEqual(
                        after,
                        before,
                        msg=f"write_store({out_dir!r}) must not create, replace or "
                            f"modify anything before refusing",
                    )

    def _assert_special_path_refused(self, out_dir, cwd, root):
        before = _tree_state(root)
        result = _run_refusal_in_subprocess(self, out_dir, cwd)
        after = _tree_state(root)
        self.assertEqual(
            result.get("outcome"),
            "StoreError",
            msg=f"write_store({out_dir!r}) must raise StoreError before writing "
                f"or renaming anything, got {result!r}",
        )
        self.assertEqual(
            after,
            before,
            msg=f"write_store({out_dir!r}) must leave every file and directory "
                f"untouched",
        )

    def test_refuses_dot_dotdot_and_paths_ending_in_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            base = tmp_path / "base"
            work = base / "work"
            work.mkdir(parents=True)
            (work / "marker.txt").write_bytes(b"must survive\n")
            self._assert_special_path_refused(".", work, tmp_path)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            base = tmp_path / "base"
            work = base / "work"
            work.mkdir(parents=True)
            (work / "marker.txt").write_bytes(b"must survive\n")
            self._assert_special_path_refused("..", work, tmp_path)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            base = tmp_path / "base"
            watched = base / "watched"
            watched.mkdir(parents=True)
            (watched / "marker.txt").write_bytes(b"must survive\n")
            self._assert_special_path_refused(
                str(watched) + os.sep + ".", tmp_path, tmp_path
            )

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            base = tmp_path / "base"
            watched = base / "watched"
            watched.mkdir(parents=True)
            (watched / "marker.txt").write_bytes(b"must survive\n")
            self._assert_special_path_refused(
                str(watched) + os.sep + "..", tmp_path, tmp_path
            )

    def test_refuses_filesystem_root(self):
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest("not probing the filesystem root refusal as root")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            work = tmp_path / "work"
            work.mkdir()
            (work / "marker.txt").write_bytes(b"must survive\n")
            self._assert_special_path_refused(
                os.path.abspath(os.sep), work, tmp_path
            )

    def test_existing_empty_directory_is_replaceable(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_dir = tmp_path / "empty-dir-store"
            out_dir.mkdir()
            records = [
                _make_record(text="Replacement record one."),
                _make_record(
                    ordinal=2, line_start=3, line_end=3, text="Replacement record two."
                ),
            ]
            info = _make_embedder_info()
            manifest = store.write_store(str(out_dir), records, info)
            self.assertEqual(manifest["record_count"], len(records))
            read_manifest, read_records = store.read_store(str(out_dir))
            self.assertEqual(read_manifest, manifest)
            self.assertEqual(read_records, records)
            self.assertEqual(
                sorted(entry.name for entry in out_dir.iterdir()),
                ["manifest.json", "records.jsonl"],
                msg="an existing empty directory must be replaceable by a store",
            )
            self.assertEqual(_leftover_temps(tmp_path, out_dir.name), [])

    def test_out_dir_containing_nul_is_store_error(self):
        # Clarification 23: a NUL character in out_dir is a StoreError, never
        # a raw ValueError.
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_dir = str(tmp_path) + os.sep + "bad\x00store"
            info = _make_embedder_info()
            records = [_make_record(text="NUL out_dir record.")]
            with self.assertRaises(
                store.StoreError,
                msg="write_store must raise StoreError for a NUL in out_dir, "
                    "not ValueError",
            ):
                store.write_store(out_dir, records, info)
            self.assertEqual(
                sorted(entry.name for entry in tmp_path.iterdir()),
                [],
                msg="a refused NUL out_dir write must create nothing",
            )


class WriteStoreDuplicateTests(unittest.TestCase):
    """Clarification 13: duplicate ids or provenance triples are StoreError."""

    def test_refuses_duplicate_id_and_duplicate_source_section_ordinal(self):
        first = _make_record(
            source_id="doc-a",
            source="corpus/a.txt",
            number=1,
            title="SECTION ONE",
            ordinal=1,
            text="First record text.",
        )
        cases = (
            ("exact duplicate id", copy.deepcopy(first)),
            (
                "same source_id, section.number, ordinal",
                _make_record(
                    source_id="doc-a",
                    source="corpus/different.txt",
                    number=1,
                    title="DIFFERENT TITLE",
                    ordinal=1,
                    line_start=7,
                    line_end=8,
                    text="Different text with the same provenance triple.",
                ),
            ),
        )
        self.assertEqual(first["id"], cases[1][1]["id"])
        self.assertEqual(
            (first["source_id"], first["section"]["number"], first["ordinal"]),
            (
                cases[1][1]["source_id"],
                cases[1][1]["section"]["number"],
                cases[1][1]["ordinal"],
            ),
            msg="the fixture records must share id and (source_id, section, ordinal)",
        )

        for index, (label, duplicate) in enumerate(cases):
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_path = Path(tmp)
                    out_dir = tmp_path / f"duplicate-store-{index}"
                    with self.assertRaises(
                        store.StoreError,
                        msg=f"write_store must refuse duplicate records ({label})",
                    ):
                        store.write_store(
                            str(out_dir),
                            [first, duplicate],
                            _make_embedder_info(),
                        )
                    self.assertFalse(
                        out_dir.exists(),
                        msg="a refused duplicate write must not create out_dir",
                    )
                    self.assertEqual(_leftover_temps(tmp_path, out_dir.name), [])

    def test_duplicate_refusal_leaves_an_existing_store_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_dir, _manifest, _records, info = _create_store(tmp_path)
            records_before = (out_dir / "records.jsonl").read_bytes()
            manifest_before = (out_dir / "manifest.json").read_bytes()

            with self.assertRaises(store.StoreError):
                store.write_store(
                    str(out_dir),
                    [_make_record(), _make_record()],
                    info,
                )

            self.assertEqual(
                (out_dir / "records.jsonl").read_bytes(),
                records_before,
                msg="a refused duplicate write must leave existing records.jsonl "
                    "untouched",
            )
            self.assertEqual(
                (out_dir / "manifest.json").read_bytes(),
                manifest_before,
                msg="a refused duplicate write must leave existing manifest.json "
                    "untouched",
            )
            self.assertEqual(_leftover_temps(tmp_path, out_dir.name), [])
            store.read_store(str(out_dir))


class ReadStoreRejectionTests(unittest.TestCase):
    def test_rejects_missing_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "does-not-exist"
            with self.assertRaises(
                store.StoreError,
                msg="read_store of a missing directory must raise StoreError",
            ):
                store.read_store(str(missing))

    def test_rejects_missing_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir, _manifest, _records, _info = _create_store(tmp)
            (out_dir / "manifest.json").unlink()
            with self.assertRaises(
                store.StoreError,
                msg="a directory without manifest.json is not a store",
            ):
                store.read_store(str(out_dir))

    def test_rejects_missing_records_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir, _manifest, _records, _info = _create_store(tmp)
            (out_dir / "records.jsonl").unlink()
            with self.assertRaises(
                store.StoreError,
                msg="a store missing records.jsonl must raise StoreError",
            ):
                store.read_store(str(out_dir))

    def test_rejects_invalid_manifest_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir, _manifest, _records, _info = _create_store(tmp)
            (out_dir / "manifest.json").write_text(
                "not valid json\n", encoding="utf-8"
            )
            with self.assertRaises(
                store.StoreError,
                msg="invalid manifest JSON must raise StoreError",
            ):
                store.read_store(str(out_dir))

    def test_rejects_invalid_records_lines(self):
        for label, bad_line in (
            ("malformed json", "not json"),
            ("json array not object", "[1, 2, 3]"),
        ):
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as tmp:
                    out_dir, manifest, records, _info = _create_store(tmp)
                    self.assertTrue(records, msg="store fixture must have records")
                    valid_line = (
                        json.dumps(records[0], sort_keys=True, ensure_ascii=False)
                        + "\n"
                    )
                    raw = (valid_line + bad_line + "\n").encode("utf-8")
                    (out_dir / "records.jsonl").write_bytes(raw)
                    manifest = copy.deepcopy(manifest)
                    manifest["record_count"] = 2
                    manifest["records_sha256"] = hashlib.sha256(raw).hexdigest()
                    _write_manifest(out_dir, manifest)
                    with self.assertRaises(
                        store.StoreError,
                        msg=f"{label}: a records line that is not a JSON object "
                            f"must raise StoreError",
                    ):
                        store.read_store(str(out_dir))

    def test_rejects_write_complete_false(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir, manifest, _records, _info = _create_store(tmp)
            manifest = copy.deepcopy(manifest)
            manifest["write_complete"] = False
            _write_manifest(out_dir, manifest)
            with self.assertRaises(
                store.StoreError,
                msg="write_complete false must raise StoreError",
            ):
                store.read_store(str(out_dir))

    def test_rejects_wrong_record_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir, manifest, records, _info = _create_store(tmp)
            manifest = copy.deepcopy(manifest)
            manifest["record_count"] = len(records) + 1
            _write_manifest(out_dir, manifest)
            with self.assertRaises(
                store.StoreError,
                msg="a record_count differing from the lines count must raise StoreError",
            ):
                store.read_store(str(out_dir))

    def test_rejects_wrong_records_sha256(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir, manifest, _records, _info = _create_store(tmp)
            manifest = copy.deepcopy(manifest)
            manifest["records_sha256"] = "0" * 64
            _write_manifest(out_dir, manifest)
            with self.assertRaises(
                store.StoreError,
                msg="a records_sha256 differing from the file bytes must raise StoreError",
            ):
                store.read_store(str(out_dir))

    def test_rejects_wrong_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir, manifest, _records, _info = _create_store(tmp)
            manifest = copy.deepcopy(manifest)
            manifest["format"] = "lab01-store/2"
            _write_manifest(out_dir, manifest)
            with self.assertRaises(
                store.StoreError,
                msg="a wrong manifest format must raise StoreError",
            ):
                store.read_store(str(out_dir))


    def test_rejects_invalid_utf8_manifest_with_store_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir, manifest, records, _info = _create_store(tmp)
            records_bytes = (out_dir / "records.jsonl").read_bytes()
            self.assertEqual(manifest["format"], "lab01-store/1")
            self.assertIs(manifest["write_complete"], True)
            self.assertEqual(manifest["record_count"], len(records))
            self.assertEqual(
                manifest["records_sha256"],
                hashlib.sha256(records_bytes).hexdigest(),
                msg="fixture manifest must describe the real records file",
            )

            # Build a fully valid manifest, then put one invalid UTF-8 byte
            # inside an otherwise unused string field of the raw bytes.
            # decode(errors="replace") would turn it into valid JSON that
            # passes every other read_store check.
            manifest = copy.deepcopy(manifest)
            manifest["failed_inputs"] = [
                {"path": "unused.txt", "reason": "INVALID_BYTE_GOES_HERE"}
            ]
            raw_manifest = (
                json.dumps(
                    manifest, indent=2, sort_keys=True, ensure_ascii=False
                )
                + "\n"
            ).encode("utf-8")
            marker = b"INVALID_BYTE_GOES_HERE"
            self.assertEqual(
                raw_manifest.count(marker),
                1,
                msg="fixture marker must occur exactly once in the manifest",
            )
            raw_manifest = raw_manifest.replace(marker, b"bad\xffvalue")
            (out_dir / "manifest.json").write_bytes(raw_manifest)

            # Sanity: with replacement decoding this manifest is fully valid.
            relaxed_manifest = json.loads(
                raw_manifest.decode("utf-8", errors="replace")
            )
            self.assertEqual(relaxed_manifest["format"], "lab01-store/1")
            self.assertIs(relaxed_manifest["write_complete"], True)
            self.assertEqual(relaxed_manifest["record_count"], len(records))
            self.assertEqual(
                relaxed_manifest["records_sha256"],
                hashlib.sha256(records_bytes).hexdigest(),
            )

            with self.assertRaises(
                store.StoreError,
                msg="a manifest that is not valid UTF-8 must raise StoreError, "
                    "not UnicodeDecodeError",
            ) as captured:
                store.read_store(str(out_dir))
            self.assertIn(
                "utf-8",
                str(captured.exception).lower(),
                msg="the invalid-UTF-8 StoreError must mention UTF-8, got "
                    f"{str(captured.exception)!r}",
            )

    def test_rejects_invalid_utf8_records_with_store_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir, manifest, _records, _info = _create_store(tmp)
            raw = b'{"id": "doc-a:01:001", "text": "\xff\xfe"}\n'
            (out_dir / "records.jsonl").write_bytes(raw)
            manifest = copy.deepcopy(manifest)
            manifest["record_count"] = 1
            manifest["records_sha256"] = hashlib.sha256(raw).hexdigest()
            _write_manifest(out_dir, manifest)
            with self.assertRaises(
                store.StoreError,
                msg="records.jsonl that is not valid UTF-8 must raise StoreError, "
                    "not UnicodeDecodeError (even when its sha256 matches)",
            ):
                store.read_store(str(out_dir))


if __name__ == "__main__":
    unittest.main()
