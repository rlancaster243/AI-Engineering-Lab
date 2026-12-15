"""Contract tests for lab-01-document-assistant/store/ingest.py (WP-3).

Written from docs/engineering/lab01-wp3-contract.md only, without reading the
implementation.  Standard library only; the CLI model-unavailable cases work
without onnxruntime because they use a missing directory or wrong-hash files.
"""

import sys
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parents[2]
for _subdir in ("store", "chunker", "embedder"):
    _path = str(_LAB_DIR / _subdir)
    if _path not in sys.path:
        sys.path.insert(0, _path)

import chunker  # noqa: E402  (import after sys.path setup)
import embedder  # noqa: E402
import ingest  # noqa: E402
import store  # noqa: E402

import dataclasses  # noqa: E402
import hashlib  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import unittest  # noqa: E402


STORE_DIR = _LAB_DIR / "store"
INGEST_PATH = STORE_DIR / "ingest.py"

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

SAMPLE_TEXT = (
    "Title Block\n"
    "\n"
    "FIRST SECTION\n"
    "\n"
    "Alpha paragraph one.\n"
    "\n"
    "Beta paragraph two\n"
    "with a hard wrap.\n"
    "\n"
    "SECOND SECTION\n"
    "\n"
    "Gamma paragraph three.\n"
)

GOOD_ONE_TEXT = (
    "GOOD ONE SECTION\n"
    "\n"
    "First good paragraph.\n"
    "\n"
    "Second good paragraph.\n"
)

GOOD_TWO_TEXT = (
    "GOOD TWO SECTION\n"
    "\n"
    "Only good two paragraph.\n"
)

NO_SECTION_TEXT = "Title Block\n"


def _sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _token_limit_error(module, offenders, limit):
    """Build TokenLimitError without assuming its constructor signature."""
    message = (
        f"token limit {limit} exceeded by "
        + ", ".join(f"{chunk_id}={count}" for chunk_id, count in offenders)
    )
    error = module.TokenLimitError.__new__(module.TokenLimitError)
    Exception.__init__(error, message)
    error.offenders = list(offenders)
    error.limit = limit
    return error


def _hash_vector(text, dim):
    raw = []
    counter = 0
    while len(raw) < dim:
        block = hashlib.sha256(
            f"{text}\x00{counter}".encode("utf-8")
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
    return raw, norm


def _fake_vector(text, dim):
    raw, norm = _hash_vector(text, dim)
    return [float(f"{value / norm:.9g}") for value in raw]


class FakeEmbedder:
    """Deterministic embedder with a whitespace token counter."""

    def __init__(
        self,
        max_tokens=100,
        dim=8,
        model_id="test/fake-embedder",
        revision="0" * 40,
        unavailable_after=None,
    ):
        self.model_id = model_id
        self.revision = revision
        self.dim = dim
        self.max_tokens = max_tokens
        self.unavailable_after = unavailable_after
        self.embed_calls = []

    def info(self):
        return {
            "model_id": self.model_id,
            "revision": self.revision,
            "dim": self.dim,
            "max_tokens": self.max_tokens,
            "pooling": "mean",
            "normalized": True,
            "weights_sha256": "a" * 64,
            "tokenizer_sha256": "b" * 64,
        }

    def count_tokens(self, text):
        return len(text.split())

    def embed(self, text):
        count = self.count_tokens(text)
        if count > self.max_tokens:
            raise _token_limit_error(
                embedder, [("<text>", count)], self.max_tokens
            )
        self.embed_calls.append(text)
        if (
            self.unavailable_after is not None
            and len(self.embed_calls) > self.unavailable_after
        ):
            raise embedder.ModelUnavailableError("fake model files are unavailable")
        return _fake_vector(text, self.dim)


def _expected_chunks(path, source_id=None):
    source_name = str(path).replace("\\", "/")
    return chunker.chunk_file(
        str(path), source_name=source_name, source_id=source_id
    )


def _leftover_temps(parent, store_name):
    prefix = f".{store_name}.tmp-"
    return sorted(
        entry.name for entry in Path(parent).iterdir() if entry.name.startswith(prefix)
    )


def _summary_pattern(files, chunks, stored, dropped, errors):
    return re.compile(
        rf"^SUMMARY: files={files} chunks={chunks} stored={stored} "
        rf"max_tokens=\d+ dropped={dropped} errors={errors}$"
    )


def _create_non_utf8_named_file(directory, content):
    """Create a file whose name contains a byte that is not valid UTF-8.

    Returns (bytes_path, str_path, None) on success, or (None, None, reason)
    when the filesystem rejects such a name.
    """
    directory_bytes = os.fsencode(str(directory))
    name_bytes = b"bad-\xff-name.txt"
    path_bytes = os.path.join(directory_bytes, name_bytes)
    try:
        fd = os.open(path_bytes, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except (OSError, UnicodeError) as exc:
        return None, None, str(exc)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
    except BaseException:
        try:
            os.unlink(path_bytes)
        except OSError:
            pass
        raise
    path_str = os.fsdecode(path_bytes)
    if os.fsencode(path_str) != path_bytes:
        try:
            os.unlink(path_bytes)
        except OSError:
            pass
        return None, None, "filesystem does not preserve the raw name bytes"
    try:
        path_str.encode("utf-8")
    except UnicodeEncodeError:
        return path_bytes, path_str, None
    try:
        os.unlink(path_bytes)
    except OSError:
        pass
    return None, None, "the created name decoded as valid UTF-8"


def _unlink_quietly(path):
    try:
        os.unlink(path)
    except OSError:
        pass


def _run_cli(args, cwd=None):
    command = [sys.executable, "-B", str(INGEST_PATH)] + [str(arg) for arg in args]
    return subprocess.run(
        command,
        cwd=str(cwd) if cwd is not None else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


_FAKE_CLI_EMBEDDER_SCRIPT = r"""
import runpy
import sys
import types

mod = types.ModuleType("embedder")


class ModelUnavailableError(Exception):
    pass


class TokenLimitError(Exception):
    def __init__(self, offenders=(), limit=0):
        self.offenders = list(offenders)
        self.limit = limit
        super().__init__(
            f"token limit exceeded (limit={self.limit}): {self.offenders}"
        )


def check_token_limits(chunks, embedder):
    counts = []
    offenders = []
    limit = embedder.max_tokens
    for chunk in chunks:
        count = embedder.count_tokens(chunk["text"])
        counts.append(count)
        if limit <= 0 or count > limit:
            offenders.append((chunk["id"], count))
    if offenders:
        raise TokenLimitError(offenders, limit)
    return counts


class LocalOnnxEmbedder:
    def __init__(self, model_dir, manifest_path=None, verify_hashes=True):
        self.model_id = "test/fake-cli-embedder"
        self.revision = "0" * 40
        self.dim = 4
        self.max_tokens = 100

    def info(self):
        return {
            "model_id": self.model_id,
            "revision": self.revision,
            "dim": self.dim,
            "max_tokens": self.max_tokens,
            "pooling": "mean",
            "normalized": True,
            "weights_sha256": "a" * 64,
            "tokenizer_sha256": "b" * 64,
        }

    def count_tokens(self, text):
        return len(text.split())

    def embed(self, text):
        count = self.count_tokens(text)
        if self.max_tokens <= 0 or count > self.max_tokens:
            raise TokenLimitError([("<text>", count)], self.max_tokens)
        return [0.5, 0.5, 0.5, 0.5]


mod.ModelUnavailableError = ModelUnavailableError
mod.TokenLimitError = TokenLimitError
mod.check_token_limits = check_token_limits
mod.LocalOnnxEmbedder = LocalOnnxEmbedder
"""


def _run_cli_with_fake_embedder(args, cwd=None):
    """Run the real ingest.py CLI in a subprocess with a stdlib-only fake embedder."""
    script = _FAKE_CLI_EMBEDDER_SCRIPT + (
        "\nINGEST_PATH = " + repr(str(INGEST_PATH)) + "\n"
        "STORE_DIR = " + repr(str(STORE_DIR)) + "\n"
        "CLI_ARGS = " + repr([str(arg) for arg in args]) + "\n"
        "sys.path.insert(0, STORE_DIR)\n"
        "sys.modules['embedder'] = mod\n"
        "sys.argv = [INGEST_PATH] + CLI_ARGS\n"
        "runpy.run_path(INGEST_PATH, run_name='__main__')\n"
    )
    return subprocess.run(
        [sys.executable, "-B", "-c", script],
        cwd=str(cwd) if cwd is not None else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def _assert_records_match_chunks(testcase, records, chunks, fake):
    testcase.assertEqual(len(records), len(chunks))
    testcase.assertTrue(chunks, msg="chunk list must not be empty")
    for record, chunk in zip(records, chunks):
        with testcase.subTest(chunk_id=chunk["id"]):
            testcase.assertEqual(
                set(record.keys()),
                set(chunk.keys()) | {"tokens", "vector"},
                msg="a store record must have every chunker key unchanged plus "
                    "tokens and vector",
            )
            for key in CHUNK_KEYS:
                testcase.assertEqual(
                    record[key],
                    chunk[key],
                    msg=f"record {key!r} must equal the chunker record",
                )
            testcase.assertEqual(record["id"], chunk["id"])
            testcase.assertTrue(record["source"], msg="source must be non-empty")
            testcase.assertTrue(
                record["source_id"], msg="source_id must be non-empty"
            )
            testcase.assertTrue(
                record["section"]["title"], msg="section.title must be non-empty"
            )
            testcase.assertTrue(record["text"], msg="text must be non-empty")
            testcase.assertGreaterEqual(record["section"]["number"], 1)
            testcase.assertGreaterEqual(record["ordinal"], 1)
            testcase.assertGreaterEqual(record["line_start"], 1)
            testcase.assertGreaterEqual(record["line_end"], record["line_start"])
            testcase.assertEqual(
                record["text_sha256"], _sha256_text(record["text"])
            )
            testcase.assertEqual(
                record["word_count"], len(record["text"].split())
            )
            testcase.assertEqual(
                record["tokens"],
                fake.count_tokens(record["text"]),
                msg="tokens must be embedder.count_tokens(text)",
            )
            testcase.assertGreaterEqual(record["tokens"], 1)
            testcase.assertLessEqual(record["tokens"], fake.max_tokens)
            testcase.assertEqual(
                record["vector"],
                _fake_vector(record["text"], fake.dim),
                msg="vector must be embedder.embed(text)",
            )
            testcase.assertEqual(len(record["vector"]), fake.dim)
            testcase.assertEqual(
                store.validate_record(record, fake.dim, fake.max_tokens),
                [],
                msg="every stored record must pass validate_record",
            )


class IngestSuccessTests(unittest.TestCase):
    def test_success_stores_chunks_with_provenance_and_unchanged_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sample = tmp_path / "sample.txt"
            sample.write_text(SAMPLE_TEXT, encoding="utf-8")
            out_dir = tmp_path / "store"

            expected_chunks, skipped, dropped = _expected_chunks(sample)
            self.assertEqual(
                len(expected_chunks), 3, msg="sample corpus must yield 3 chunks"
            )
            self.assertEqual(
                skipped, [(1, 1)], msg="sample front matter must be skipped"
            )
            self.assertEqual(dropped, [], msg="sample must have no dropped chunks")

            fake = FakeEmbedder(max_tokens=100)
            logs = []
            result = ingest.ingest(
                [str(sample)], str(out_dir), fake, log=logs.append
            )

            self.assertIsInstance(result, ingest.IngestResult)
            self.assertTrue(
                dataclasses.is_dataclass(result),
                msg="IngestResult must be a dataclass",
            )
            field_names = {field.name for field in dataclasses.fields(result)}
            self.assertTrue(
                {
                    "code",
                    "chunks",
                    "stored",
                    "max_tokens",
                    "failed_inputs",
                    "dropped",
                    "skipped_paragraphs",
                }.issubset(field_names),
                msg=f"IngestResult is missing fields: {field_names!r}",
            )

            self.assertEqual(result.code, 0)
            self.assertEqual(result.chunks, len(expected_chunks))
            self.assertEqual(result.stored, len(expected_chunks))
            self.assertEqual(result.dropped, 0)
            self.assertEqual(result.skipped_paragraphs, len(skipped))
            self.assertEqual(result.failed_inputs, [])

            observed = max(
                fake.count_tokens(chunk["text"]) for chunk in expected_chunks
            )
            self.assertIsInstance(result.max_tokens, int)
            self.assertNotIsInstance(result.max_tokens, bool)
            self.assertGreaterEqual(
                result.max_tokens,
                observed,
                msg="IngestResult.max_tokens must be an int at least the largest "
                    "observed token count",
            )
            self.assertEqual(
                fake.embed_calls,
                [chunk["text"] for chunk in expected_chunks],
                msg="every chunk must be embedded once in chunk order",
            )

            manifest, records = store.read_store(str(out_dir))
            self.assertEqual(manifest["format"], "lab01-store/1")
            self.assertIs(manifest["write_complete"], True)
            self.assertEqual(manifest["record_count"], len(expected_chunks))
            self.assertEqual(
                manifest["records_sha256"],
                hashlib.sha256(
                    (out_dir / "records.jsonl").read_bytes()
                ).hexdigest(),
            )
            self.assertEqual(manifest["vector_dim"], fake.dim)
            self.assertEqual(manifest["embedder"], fake.info())
            self.assertEqual(manifest["max_tokens_observed"], observed)
            self.assertEqual(manifest["source_ids"], ["sample"])
            self.assertEqual(manifest["failed_inputs"], [])

            _assert_records_match_chunks(self, records, expected_chunks, fake)
            self.assertEqual(
                [record["id"] for record in records],
                [chunk["id"] for chunk in expected_chunks],
                msg="record ids and order must be unchanged from the chunker",
            )

            self.assertTrue(logs, msg="ingest must log lines through the log callable")
            self.assertTrue(all(isinstance(line, str) for line in logs))
            source_name = str(sample).replace("\\", "/")
            for start, end in skipped:
                self.assertIn(
                    f"SKIP {source_name} lines {start}-{end}: no section",
                    logs,
                    msg="SKIP lines must use the chunker's text format",
                )
            self.assertRegex(
                logs[-1],
                _summary_pattern(1, len(expected_chunks), len(records), 0, 0),
                msg="the final log line must be the exact SUMMARY line format",
            )
            self.assertEqual(_leftover_temps(tmp_path, out_dir.name), [])

    def test_explicit_source_id_is_used_for_ids_and_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sample = tmp_path / "sample.txt"
            sample.write_text(SAMPLE_TEXT, encoding="utf-8")
            out_dir = tmp_path / "store"

            expected_chunks, _skipped, dropped = _expected_chunks(
                sample, source_id="custom-doc"
            )
            self.assertEqual(dropped, [])
            self.assertTrue(expected_chunks, msg="expected chunks must not be empty")
            self.assertTrue(
                all(chunk["id"].startswith("custom-doc:") for chunk in expected_chunks)
            )

            fake = FakeEmbedder(max_tokens=100)
            logs = []
            result = ingest.ingest(
                [str(sample)],
                str(out_dir),
                fake,
                source_id="custom-doc",
                log=logs.append,
            )
            self.assertEqual(result.code, 0, msg=f"logs={logs!r}")
            manifest, records = store.read_store(str(out_dir))
            self.assertEqual(manifest["source_ids"], ["custom-doc"])
            self.assertEqual(
                [record["id"] for record in records],
                [chunk["id"] for chunk in expected_chunks],
            )
            _assert_records_match_chunks(self, records, expected_chunks, fake)

    def test_rebuild_twice_and_into_another_out_dir_is_byte_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sample = tmp_path / "sample.txt"
            sample.write_text(SAMPLE_TEXT, encoding="utf-8")
            out_one = tmp_path / "store-one"

            first = ingest.ingest(
                [str(sample)],
                str(out_one),
                FakeEmbedder(max_tokens=100),
                log=lambda message: None,
            )
            self.assertEqual(first.code, 0)
            records_first = (out_one / "records.jsonl").read_bytes()
            manifest_first = (out_one / "manifest.json").read_bytes()
            self.assertTrue(records_first, msg="records.jsonl must not be empty")
            self.assertTrue(manifest_first, msg="manifest.json must not be empty")

            second = ingest.ingest(
                [str(sample)],
                str(out_one),
                FakeEmbedder(max_tokens=100),
                log=lambda message: None,
            )
            self.assertEqual(second.code, 0)
            self.assertEqual(
                (out_one / "records.jsonl").read_bytes(),
                records_first,
                msg="rebuilding the same store must give byte-identical records.jsonl",
            )
            self.assertEqual(
                (out_one / "manifest.json").read_bytes(),
                manifest_first,
                msg="rebuilding the same store must give byte-identical manifest.json",
            )

            out_two = tmp_path / "store-two"
            third = ingest.ingest(
                [str(sample)],
                str(out_two),
                FakeEmbedder(max_tokens=100),
                log=lambda message: None,
            )
            self.assertEqual(third.code, 0)
            self.assertEqual(
                (out_two / "records.jsonl").read_bytes(),
                records_first,
                msg="the same inputs and model into another directory must give "
                    "byte-identical records.jsonl",
            )
            self.assertEqual(
                (out_two / "manifest.json").read_bytes(),
                manifest_first,
                msg="the same inputs and model into another directory must give "
                    "byte-identical manifest.json",
            )
            self.assertEqual(_leftover_temps(tmp_path, out_one.name), [])
            self.assertEqual(_leftover_temps(tmp_path, out_two.name), [])


class IngestFailureTests(unittest.TestCase):
    def _make_existing_store(self, tmp_path, sample):
        out_dir = tmp_path / "existing-store"
        result = ingest.ingest(
            [str(sample)],
            str(out_dir),
            FakeEmbedder(max_tokens=100),
            log=lambda message: None,
        )
        self.assertEqual(result.code, 0, msg="existing store fixture must succeed")
        records_bytes = (out_dir / "records.jsonl").read_bytes()
        manifest_bytes = (out_dir / "manifest.json").read_bytes()
        self.assertTrue(records_bytes)
        self.assertTrue(manifest_bytes)
        return out_dir, records_bytes, manifest_bytes

    def test_over_limit_chunk_gives_code_4_writes_nothing_and_keeps_existing_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sample = tmp_path / "sample.txt"
            sample.write_text(SAMPLE_TEXT, encoding="utf-8")

            out_new = tmp_path / "new-store"
            over_limit = FakeEmbedder(max_tokens=2)
            logs = []
            result = ingest.ingest(
                [str(sample)], str(out_new), over_limit, log=logs.append
            )
            self.assertEqual(
                result.code,
                4,
                msg=f"an over-limit chunk must give code 4; logs={logs!r}",
            )
            self.assertFalse(
                out_new.exists(),
                msg="a code 4 failure must not create a store",
            )
            self.assertEqual(
                over_limit.embed_calls,
                [],
                msg="check_token_limits must run on ALL chunks before any embedding",
            )
            self.assertTrue(logs, msg="the token-limit error must be logged")
            self.assertTrue(all(isinstance(line, str) for line in logs))
            self.assertTrue(
                any("sample:01:001" in line for line in logs),
                msg="the logged TokenLimitError message must list offending chunk ids",
            )
            self.assertEqual(_leftover_temps(tmp_path, out_new.name), [])

            out_existing, records_before, manifest_before = self._make_existing_store(
                tmp_path, sample
            )
            over_limit_again = FakeEmbedder(max_tokens=2)
            logs_again = []
            result_again = ingest.ingest(
                [str(sample)],
                str(out_existing),
                over_limit_again,
                log=logs_again.append,
            )
            self.assertEqual(result_again.code, 4)
            self.assertEqual(
                (out_existing / "records.jsonl").read_bytes(),
                records_before,
                msg="code 4 must keep an existing store's records.jsonl untouched",
            )
            self.assertEqual(
                (out_existing / "manifest.json").read_bytes(),
                manifest_before,
                msg="code 4 must keep an existing store's manifest.json untouched",
            )
            manifest, records = store.read_store(str(out_existing))
            self.assertEqual(manifest["record_count"], len(records))
            self.assertEqual(_leftover_temps(tmp_path, out_existing.name), [])

    def test_model_unavailable_gives_code_3_and_keeps_existing_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sample = tmp_path / "sample.txt"
            sample.write_text(SAMPLE_TEXT, encoding="utf-8")

            out_new = tmp_path / "new-store"
            failing = FakeEmbedder(max_tokens=100, unavailable_after=1)
            logs = []
            result = ingest.ingest(
                [str(sample)], str(out_new), failing, log=logs.append
            )
            self.assertEqual(
                result.code,
                3,
                msg=f"ModelUnavailableError must give code 3; logs={logs!r}",
            )
            self.assertFalse(
                out_new.exists(),
                msg="a code 3 failure must not create a store",
            )
            self.assertEqual(
                len(failing.embed_calls),
                2,
                msg="the failure must happen after the first chunk was embedded, "
                    "with no partial store presented as complete",
            )
            self.assertTrue(logs, msg="the model-unavailable failure must be logged")
            self.assertTrue(all(isinstance(line, str) for line in logs))
            self.assertEqual(_leftover_temps(tmp_path, out_new.name), [])

            out_existing, records_before, manifest_before = self._make_existing_store(
                tmp_path, sample
            )
            failing_again = FakeEmbedder(max_tokens=100, unavailable_after=1)
            logs_again = []
            result_again = ingest.ingest(
                [str(sample)],
                str(out_existing),
                failing_again,
                log=logs_again.append,
            )
            self.assertEqual(result_again.code, 3)
            self.assertEqual(
                (out_existing / "records.jsonl").read_bytes(),
                records_before,
                msg="code 3 must keep an existing store's records.jsonl untouched",
            )
            self.assertEqual(
                (out_existing / "manifest.json").read_bytes(),
                manifest_before,
                msg="code 3 must keep an existing store's manifest.json untouched",
            )
            manifest, records = store.read_store(str(out_existing))
            self.assertEqual(manifest["record_count"], len(records))
            self.assertEqual(_leftover_temps(tmp_path, out_existing.name), [])

    def test_store_write_failure_missing_parent_gives_code_5_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sample = tmp_path / "sample.txt"
            sample.write_text(SAMPLE_TEXT, encoding="utf-8")
            expected_chunks, _skipped, _dropped = _expected_chunks(sample)
            self.assertTrue(expected_chunks, msg="sample chunks must not be empty")
            missing_parent = tmp_path / "missing-parent"
            out_dir = missing_parent / "store"
            self.assertFalse(missing_parent.exists())

            fake = FakeEmbedder(max_tokens=100)
            logs = []
            result = ingest.ingest(
                [str(sample)], str(out_dir), fake, log=logs.append
            )

            self.assertEqual(
                result.code,
                5,
                msg=f"a store write failure must give code 5; logs={logs!r}",
            )
            self.assertEqual(result.stored, 0)
            self.assertEqual(result.chunks, len(expected_chunks))
            self.assertEqual(result.failed_inputs, [])
            self.assertEqual(
                fake.embed_calls,
                [chunk["text"] for chunk in expected_chunks],
                msg="the write failure happens after embedding the chunks",
            )
            self.assertFalse(
                missing_parent.exists(),
                msg="a code 5 failure must not create the missing parent directory",
            )
            self.assertFalse(
                out_dir.exists(), msg="a code 5 failure must not create a store"
            )
            self.assertEqual(_leftover_temps(tmp_path, out_dir.name), [])

            prefix = "ERROR: store not written: "
            error_lines = [line for line in logs if line.startswith(prefix)]
            self.assertEqual(
                len(error_lines),
                1,
                msg=f"one 'ERROR: store not written: <reason>' line expected, "
                    f"got {logs!r}",
            )
            self.assertTrue(
                error_lines[0][len(prefix) :].strip(),
                msg="the store-not-written log line must include a reason",
            )
            self.assertTrue(logs, msg="ingest must log the failure and summary")
            self.assertRegex(
                logs[-1],
                _summary_pattern(1, len(expected_chunks), 0, 0, 0),
                msg=f"last log line must be SUMMARY with stored=0; got {logs[-1]!r}",
            )

    def test_store_write_failure_unwritable_parent_keeps_existing_store_code_5(self):
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest("chmod-based unwritable directory test needs a non-root user")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sample = tmp_path / "sample.txt"
            sample.write_text(SAMPLE_TEXT, encoding="utf-8")
            expected_chunks, _skipped, _dropped = _expected_chunks(sample)
            self.assertTrue(expected_chunks, msg="sample chunks must not be empty")
            arena = tmp_path / "arena"
            arena.mkdir()
            out_dir = arena / "existing-store"
            setup = ingest.ingest(
                [str(sample)],
                str(out_dir),
                FakeEmbedder(max_tokens=100),
                log=lambda message: None,
            )
            self.assertEqual(setup.code, 0, msg="existing store fixture must succeed")
            records_before = (out_dir / "records.jsonl").read_bytes()
            manifest_before = (out_dir / "manifest.json").read_bytes()
            self.assertTrue(records_before)
            self.assertTrue(manifest_before)

            os.chmod(arena, 0o555)
            try:
                fake = FakeEmbedder(max_tokens=100)
                logs = []
                result = ingest.ingest(
                    [str(sample)], str(out_dir), fake, log=logs.append
                )
            finally:
                os.chmod(arena, 0o755)

            self.assertEqual(
                result.code,
                5,
                msg=f"an unwritable store parent must give code 5; logs={logs!r}",
            )
            self.assertEqual(result.stored, 0)
            self.assertEqual(result.chunks, len(expected_chunks))
            self.assertEqual(result.failed_inputs, [])
            self.assertEqual(
                (out_dir / "records.jsonl").read_bytes(),
                records_before,
                msg="code 5 must keep an existing store's records.jsonl untouched",
            )
            self.assertEqual(
                (out_dir / "manifest.json").read_bytes(),
                manifest_before,
                msg="code 5 must keep an existing store's manifest.json untouched",
            )
            self.assertEqual(
                sorted(entry.name for entry in arena.iterdir()),
                ["existing-store"],
                msg="no temporary or backup directory may be left next to the "
                    "existing store",
            )
            prefix = "ERROR: store not written: "
            error_lines = [line for line in logs if line.startswith(prefix)]
            self.assertEqual(len(error_lines), 1, msg=f"logs={logs!r}")
            self.assertTrue(error_lines[0][len(prefix) :].strip())
            self.assertRegex(
                logs[-1],
                _summary_pattern(1, len(expected_chunks), 0, 0, 0),
                msg=f"last log line must be SUMMARY with stored=0; got {logs[-1]!r}",
            )

    def test_unreadable_file_gives_code_1_stores_others_and_records_failed_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            good_one = tmp_path / "good-one.txt"
            good_one.write_text(GOOD_ONE_TEXT, encoding="utf-8")
            missing = tmp_path / "missing-file.txt"
            bad_encoding = tmp_path / "bad-encoding.txt"
            bad_encoding.write_bytes(b"\xff\xfe\x00not valid utf-8 \x80")
            good_two = tmp_path / "good-two.txt"
            good_two.write_text(GOOD_TWO_TEXT, encoding="utf-8")

            expected_one, _s1, d1 = _expected_chunks(good_one)
            expected_two, _s2, d2 = _expected_chunks(good_two)
            self.assertEqual(d1, [])
            self.assertEqual(d2, [])
            expected_all = expected_one + expected_two
            self.assertEqual(
                len(expected_all), 3, msg="the two readable files must yield 3 chunks"
            )

            out_dir = tmp_path / "store"
            fake = FakeEmbedder(max_tokens=100)
            logs = []
            result = ingest.ingest(
                [
                    str(good_one),
                    str(missing),
                    str(bad_encoding),
                    str(good_two),
                ],
                str(out_dir),
                fake,
                log=logs.append,
            )

            self.assertEqual(
                result.code,
                1,
                msg=f"an unreadable input must give code 1; logs={logs!r}",
            )
            self.assertEqual(result.chunks, len(expected_all))
            self.assertEqual(result.stored, len(expected_all))
            self.assertEqual(result.dropped, 0)
            self.assertEqual(result.skipped_paragraphs, 0)
            self.assertEqual(len(result.failed_inputs), 2)
            self.assertEqual(
                [entry["path"] for entry in result.failed_inputs],
                [str(missing), str(bad_encoding)],
                msg="failed_inputs must be in input order",
            )
            for entry in result.failed_inputs:
                with self.subTest(path=entry.get("path")):
                    self.assertEqual(set(entry.keys()), {"path", "reason"})
                    self.assertIsInstance(entry["path"], str)
                    self.assertIsInstance(entry["reason"], str)
                    self.assertTrue(entry["reason"].strip())

            observed = max(
                fake.count_tokens(chunk["text"]) for chunk in expected_all
            )
            self.assertIsInstance(result.max_tokens, int)
            self.assertNotIsInstance(result.max_tokens, bool)
            self.assertGreaterEqual(result.max_tokens, observed)
            self.assertEqual(
                fake.embed_calls,
                [chunk["text"] for chunk in expected_all],
                msg="the readable files' chunks must be embedded in order",
            )

            manifest, records = store.read_store(str(out_dir))
            self.assertEqual(manifest["record_count"], len(expected_all))
            self.assertEqual(manifest["failed_inputs"], result.failed_inputs)
            self.assertEqual(manifest["max_tokens_observed"], observed)
            self.assertEqual(manifest["source_ids"], ["good-one", "good-two"])
            _assert_records_match_chunks(self, records, expected_all, fake)

            error_lines = [line for line in logs if line.startswith("ERROR ")]
            self.assertEqual(
                len(error_lines),
                2,
                msg=f"one ERROR line per unreadable input expected, got {error_lines!r}",
            )
            for line, path in zip(error_lines, (missing, bad_encoding)):
                with self.subTest(error_path=str(path)):
                    prefix = f"ERROR {path}: "
                    self.assertTrue(
                        line.startswith(prefix),
                        msg=f"expected ERROR line {prefix!r}..., got {line!r}",
                    )
                    self.assertTrue(
                        line[len(prefix) :].strip(),
                        msg="the ERROR line must include a reason",
                    )
            self.assertRegex(
                logs[-1],
                _summary_pattern(4, len(expected_all), len(expected_all), 0, 2),
                msg=f"last log line must be SUMMARY; got {logs[-1]!r}",
            )
            self.assertEqual(_leftover_temps(tmp_path, out_dir.name), [])

    def test_non_utf8_input_file_name_gives_code_5_with_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            path_bytes, path_str, reason = _create_non_utf8_named_file(
                tmp_path, GOOD_TWO_TEXT.encode("utf-8")
            )
            if path_bytes is None:
                self.skipTest(
                    f"filesystem rejects non-UTF-8 file names: {reason}"
                )
            try:
                expected_chunks, _skipped, _dropped = _expected_chunks(path_str)
                self.assertGreater(
                    len(expected_chunks),
                    0,
                    msg="the non-UTF-8-named file must yield a chunk for "
                        "chunker to pass to write_store",
                )

                out_dir = tmp_path / "store"
                fake = FakeEmbedder(max_tokens=100)
                logs = []
                result = ingest.ingest(
                    [path_str], str(out_dir), fake, log=logs.append
                )
                self.assertEqual(
                    result.code,
                    5,
                    msg=f"a non-UTF-8 file name must give code 5; logs={logs!r}",
                )
                self.assertEqual(result.chunks, len(expected_chunks))
                self.assertEqual(result.stored, 0)
                self.assertEqual(result.failed_inputs, [])
                self.assertEqual(
                    fake.embed_calls,
                    [chunk["text"] for chunk in expected_chunks],
                    msg="embedding must succeed before write_store refuses the "
                        "unencodable record text/source",
                )
                self.assertFalse(
                    out_dir.exists(),
                    msg="code 5 must not create a store",
                )
                prefix = "ERROR: store not written: "
                error_lines = [
                    line for line in logs if line.startswith(prefix)
                ]
                self.assertEqual(
                    len(error_lines),
                    1,
                    msg=f"one store-not-written line expected; logs={logs!r}",
                )
                self.assertTrue(
                    error_lines[0][len(prefix) :].strip(),
                    msg="the store-not-written line must include a reason",
                )
                self.assertRegex(
                    logs[-1],
                    _summary_pattern(1, len(expected_chunks), 0, 0, 0),
                    msg=f"last log line must be SUMMARY with stored=0; "
                        f"got {logs[-1]!r}",
                )
                self.assertEqual(_leftover_temps(tmp_path, out_dir.name), [])

                # The same failure must leave an existing complete store
                # untouched.
                good = tmp_path / "good.txt"
                good.write_text(GOOD_ONE_TEXT, encoding="utf-8")
                existing = tmp_path / "existing-store"
                setup = ingest.ingest(
                    [str(good)],
                    str(existing),
                    FakeEmbedder(max_tokens=100),
                    log=lambda message: None,
                )
                self.assertEqual(setup.code, 0)
                existing_records = (existing / "records.jsonl").read_bytes()
                existing_manifest = (existing / "manifest.json").read_bytes()
                logs_again = []
                result_again = ingest.ingest(
                    [path_str],
                    str(existing),
                    FakeEmbedder(max_tokens=100),
                    log=logs_again.append,
                )
                self.assertEqual(result_again.code, 5)
                self.assertEqual(
                    (existing / "records.jsonl").read_bytes(),
                    existing_records,
                    msg="code 5 must keep existing records.jsonl untouched",
                )
                self.assertEqual(
                    (existing / "manifest.json").read_bytes(),
                    existing_manifest,
                    msg="code 5 must keep existing manifest.json untouched",
                )
                self.assertRegex(
                    logs_again[-1],
                    _summary_pattern(1, len(expected_chunks), 0, 0, 0),
                    msg=f"last log line must be SUMMARY; got {logs_again[-1]!r}",
                )
            finally:
                _unlink_quietly(path_bytes)

    def test_input_path_with_lone_surrogate_is_skipped_next_to_good_file(self):
        # Clarification 23: a path that chunker/open cannot handle
        # (UnicodeEncodeError for a lone surrogate passed through the Python
        # API) is treated like an unreadable input (BC-1), logged and recorded
        # in failed_inputs with its path escaped using backslashreplace, and
        # ingestion continues.
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            good = tmp_path / "good.txt"
            good.write_text(GOOD_ONE_TEXT, encoding="utf-8")
            bad_path = os.path.join(str(tmp_path), "\ud800bad.txt")
            expected_bad_path = bad_path.encode(
                "utf-8", "backslashreplace"
            ).decode("utf-8")
            self.assertIn("\\ud800", expected_bad_path)
            self.assertEqual(
                expected_bad_path.encode("utf-8").decode("utf-8"),
                expected_bad_path,
            )

            expected_chunks, _skipped, dropped = _expected_chunks(good)
            self.assertGreater(
                len(expected_chunks), 0, msg="the good file must yield chunks"
            )
            self.assertEqual(dropped, [])

            out_dir = tmp_path / "store"
            fake = FakeEmbedder(max_tokens=100)
            logs = []
            result = ingest.ingest(
                [str(good), bad_path], str(out_dir), fake, log=logs.append
            )

            self.assertEqual(
                result.code,
                1,
                msg=f"a lone-surrogate input next to a good file must give "
                    f"code 1; logs={logs!r}",
            )
            self.assertEqual(result.chunks, len(expected_chunks))
            self.assertEqual(result.stored, len(expected_chunks))
            self.assertEqual(result.dropped, 0)
            self.assertEqual(result.skipped_paragraphs, 0)
            self.assertEqual(
                len(result.failed_inputs),
                1,
                msg=f"failed_inputs must list the bad path; got "
                    f"{result.failed_inputs!r}",
            )
            entry = result.failed_inputs[0]
            self.assertEqual(set(entry.keys()), {"path", "reason"})
            self.assertEqual(entry["path"], expected_bad_path)
            self.assertIsInstance(entry["reason"], str)
            self.assertTrue(entry["reason"].strip())
            self.assertEqual(
                fake.embed_calls,
                [chunk["text"] for chunk in expected_chunks],
                msg="the good file's chunks must still be embedded in order",
            )
            self.assertFalse(
                any("Traceback" in line for line in logs),
                msg=f"ingest must log the failure, not a traceback; logs={logs!r}",
            )
            error_lines = [
                line for line in logs if line.startswith("ERROR ")
            ]
            self.assertEqual(
                len(error_lines),
                1,
                msg=f"one ERROR line expected for the bad path; logs={logs!r}",
            )
            error_prefix = f"ERROR {expected_bad_path}: "
            self.assertTrue(
                error_lines[0].startswith(error_prefix),
                msg=f"expected ERROR line starting {error_prefix!r}, got "
                    f"{error_lines[0]!r}",
            )
            self.assertTrue(error_lines[0][len(error_prefix) :].strip())
            self.assertRegex(
                logs[-1],
                _summary_pattern(
                    2, len(expected_chunks), len(expected_chunks), 0, 1
                ),
                msg=f"last log line must be SUMMARY; got {logs[-1]!r}",
            )

            manifest, records = store.read_store(str(out_dir))
            self.assertEqual(manifest["record_count"], len(expected_chunks))
            self.assertEqual(manifest["failed_inputs"], result.failed_inputs)
            self.assertEqual(manifest["source_ids"], ["good"])
            _assert_records_match_chunks(self, records, expected_chunks, fake)
            self.assertEqual(_leftover_temps(tmp_path, out_dir.name), [])

    def test_only_lone_surrogate_input_gives_code_1_no_chunks_and_no_store(self):
        # Clarification 23 with no good input: the bad path is recorded and
        # logged, there are no chunks at all, so code 1 and no store.
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            bad_path = os.path.join(str(tmp_path), "\ud800bad.txt")
            expected_bad_path = bad_path.encode(
                "utf-8", "backslashreplace"
            ).decode("utf-8")
            self.assertIn("\\ud800", expected_bad_path)

            out_dir = tmp_path / "store"
            fake = FakeEmbedder(max_tokens=100)
            logs = []
            result = ingest.ingest(
                [bad_path], str(out_dir), fake, log=logs.append
            )

            self.assertEqual(
                result.code,
                1,
                msg=f"only a bad lone-surrogate path means no chunks, which "
                    f"must give code 1; logs={logs!r}",
            )
            self.assertEqual(result.chunks, 0)
            self.assertEqual(result.stored, 0)
            self.assertEqual(result.dropped, 0)
            self.assertEqual(result.skipped_paragraphs, 0)
            self.assertEqual(len(result.failed_inputs), 1)
            entry = result.failed_inputs[0]
            self.assertEqual(set(entry.keys()), {"path", "reason"})
            self.assertEqual(entry["path"], expected_bad_path)
            self.assertIsInstance(entry["reason"], str)
            self.assertTrue(entry["reason"].strip())
            self.assertEqual(
                fake.embed_calls, [], msg="no chunk means no embedding call"
            )
            self.assertFalse(
                out_dir.exists(), msg="no chunks means no store is written"
            )
            self.assertEqual(_leftover_temps(tmp_path, out_dir.name), [])
            self.assertFalse(
                any("Traceback" in line for line in logs),
                msg=f"ingest must log the failure, not a traceback; logs={logs!r}",
            )
            error_lines = [
                line for line in logs if line.startswith("ERROR ")
            ]
            self.assertEqual(
                len(error_lines),
                1,
                msg=f"one ERROR line expected for the bad path; logs={logs!r}",
            )
            error_prefix = f"ERROR {expected_bad_path}: "
            self.assertTrue(
                error_lines[0].startswith(error_prefix),
                msg=f"expected ERROR line starting {error_prefix!r}, got "
                    f"{error_lines[0]!r}",
            )
            self.assertRegex(
                logs[-1],
                _summary_pattern(1, 0, 0, 0, 1),
                msg=f"last log line must be SUMMARY; got {logs[-1]!r}",
            )

    def test_no_chunk_at_all_gives_code_1_and_writes_no_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            no_section = tmp_path / "no-section.txt"
            no_section.write_text(NO_SECTION_TEXT, encoding="utf-8")
            out_dir = tmp_path / "store"
            fake = FakeEmbedder(max_tokens=100)
            logs = []
            result = ingest.ingest(
                [str(no_section)], str(out_dir), fake, log=logs.append
            )

            self.assertEqual(
                result.code,
                1,
                msg=f"no chunks at all must give code 1; logs={logs!r}",
            )
            self.assertEqual(result.chunks, 0)
            self.assertEqual(result.stored, 0)
            self.assertEqual(result.dropped, 0)
            self.assertEqual(result.skipped_paragraphs, 1)
            self.assertEqual(result.failed_inputs, [])
            self.assertFalse(
                out_dir.exists(), msg="no chunks means no store is written"
            )
            self.assertEqual(
                fake.embed_calls, [], msg="no chunk means no embedding call"
            )
            self.assertEqual(_leftover_temps(tmp_path, out_dir.name), [])
            self.assertTrue(logs, msg="the no-chunk failure must be logged")
            self.assertTrue(all(isinstance(line, str) for line in logs))
            source_name = str(no_section).replace("\\", "/")
            self.assertIn(
                f"SKIP {source_name} lines 1-1: no section",
                logs,
                msg="skipped front matter must be logged in the chunker format",
            )


class CliTests(unittest.TestCase):
    def _sample(self, tmp_path, name="sample.txt"):
        path = Path(tmp_path) / name
        path.write_text(SAMPLE_TEXT, encoding="utf-8")
        return path

    def test_missing_model_dir_option_is_usage_error_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sample = self._sample(tmp_path)
            out_dir = tmp_path / "store"
            proc = _run_cli(["--out", str(out_dir), str(sample)], cwd=tmp_path)
            self.assertEqual(
                proc.returncode,
                2,
                msg=f"missing --model-dir must be usage error 2; "
                    f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
            )
            self.assertFalse(out_dir.exists())
            self.assertEqual(_leftover_temps(tmp_path, out_dir.name), [])

    def test_no_input_file_is_usage_error_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_dir = tmp_path / "store"
            model_dir = tmp_path / "does-not-exist-model"
            proc = _run_cli(
                ["--model-dir", str(model_dir), "--out", str(out_dir)],
                cwd=tmp_path,
            )
            self.assertEqual(
                proc.returncode,
                2,
                msg=f"no FILE must be usage error 2; "
                    f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
            )
            self.assertFalse(out_dir.exists())

    def test_source_id_with_two_files_is_usage_error_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            one = self._sample(tmp_path, "one.txt")
            two = self._sample(tmp_path, "two.txt")
            out_dir = tmp_path / "store"
            model_dir = tmp_path / "does-not-exist-model"
            proc = _run_cli(
                [
                    "--model-dir",
                    str(model_dir),
                    "--out",
                    str(out_dir),
                    "--source-id",
                    "only-one",
                    str(one),
                    str(two),
                ],
                cwd=tmp_path,
            )
            self.assertEqual(
                proc.returncode,
                2,
                msg=f"--source-id with two FILEs must be usage error 2; "
                    f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
            )
            self.assertFalse(out_dir.exists())

    def test_duplicate_source_ids_is_usage_error_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            first_dir = tmp_path / "a"
            second_dir = tmp_path / "b"
            first_dir.mkdir()
            second_dir.mkdir()
            first = self._sample(first_dir, "same.txt")
            second = self._sample(second_dir, "same.txt")
            out_dir = tmp_path / "store"
            model_dir = tmp_path / "does-not-exist-model"
            proc = _run_cli(
                [
                    "--model-dir",
                    str(model_dir),
                    "--out",
                    str(out_dir),
                    str(first),
                    str(second),
                ],
                cwd=tmp_path,
            )
            self.assertEqual(
                proc.returncode,
                2,
                msg=f"duplicate source ids must be usage error 2; "
                    f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
            )
            self.assertFalse(out_dir.exists())

    def test_missing_model_directory_exits_3_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sample = self._sample(tmp_path)
            out_dir = tmp_path / "store"
            model_dir = tmp_path / "does-not-exist-model"
            proc = _run_cli(
                [
                    "--model-dir",
                    str(model_dir),
                    "--out",
                    str(out_dir),
                    str(sample),
                ],
                cwd=tmp_path,
            )
            self.assertEqual(
                proc.returncode,
                3,
                msg=f"a missing model directory must exit 3 (even without "
                    f"onnxruntime); stdout={proc.stdout!r} stderr={proc.stderr!r}",
            )
            self.assertFalse(
                out_dir.exists(),
                msg="a model-unavailable failure must not write a store",
            )
            self.assertTrue(
                proc.stderr.strip(),
                msg="the model-unavailable failure must be logged to stderr",
            )
            self.assertEqual(_leftover_temps(tmp_path, out_dir.name), [])

    def test_wrong_hash_model_files_exit_3_and_write_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sample = self._sample(tmp_path)
            model_dir = tmp_path / "model"
            model_dir.mkdir()
            (model_dir / "model.onnx").write_bytes(b"not the real model weights")
            (model_dir / "tokenizer.json").write_bytes(b"not the real tokenizer")
            out_dir = tmp_path / "store"
            proc = _run_cli(
                [
                    "--model-dir",
                    str(model_dir),
                    "--out",
                    str(out_dir),
                    str(sample),
                ],
                cwd=tmp_path,
            )
            self.assertEqual(
                proc.returncode,
                3,
                msg=f"wrong-hash model files must exit 3; "
                    f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
            )
            self.assertFalse(out_dir.exists())
            self.assertTrue(proc.stderr.strip())
            self.assertEqual(_leftover_temps(tmp_path, out_dir.name), [])

    def test_store_write_failure_missing_parent_exits_5_via_cli_subprocess(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sample = self._sample(tmp_path)
            expected_chunks, _skipped, _dropped = _expected_chunks(sample)
            self.assertTrue(expected_chunks, msg="sample chunks must not be empty")
            missing_parent = tmp_path / "missing-parent"
            out_dir = missing_parent / "store"

            proc = _run_cli_with_fake_embedder(
                [
                    "--model-dir",
                    str(tmp_path / "ignored-model-dir"),
                    "--out",
                    str(out_dir),
                    str(sample),
                ],
                cwd=tmp_path,
            )
            self.assertEqual(
                proc.returncode,
                5,
                msg=f"the CLI must exit 5 when write_store fails; "
                    f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
            )
            self.assertFalse(
                missing_parent.exists(),
                msg="a CLI exit 5 must not create the missing parent directory",
            )
            self.assertFalse(
                out_dir.exists(), msg="a CLI exit 5 must not create a store"
            )
            prefix = "ERROR: store not written: "
            error_lines = [
                line for line in proc.stderr.splitlines() if line.startswith(prefix)
            ]
            self.assertEqual(
                len(error_lines),
                1,
                msg=f"expected one store-not-written line in stderr; "
                    f"stderr={proc.stderr!r}",
            )
            self.assertTrue(error_lines[0][len(prefix) :].strip())
            summary_lines = [
                line for line in proc.stderr.splitlines() if line.startswith("SUMMARY: ")
            ]
            self.assertEqual(
                len(summary_lines),
                1,
                msg=f"expected one SUMMARY line in stderr; stderr={proc.stderr!r}",
            )
            self.assertRegex(
                summary_lines[0],
                _summary_pattern(1, len(expected_chunks), 0, 0, 0),
                msg=f"the CLI SUMMARY must report stored=0; got {summary_lines[0]!r}",
            )

    def test_store_write_failure_unwritable_parent_exits_5_and_keeps_existing_store(self):
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest("chmod-based unwritable directory test needs a non-root user")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sample = self._sample(tmp_path)
            expected_chunks, _skipped, _dropped = _expected_chunks(sample)
            self.assertTrue(expected_chunks, msg="sample chunks must not be empty")
            arena = tmp_path / "arena"
            arena.mkdir()
            out_dir = arena / "existing-store"
            setup = ingest.ingest(
                [str(sample)],
                str(out_dir),
                FakeEmbedder(max_tokens=100),
                log=lambda message: None,
            )
            self.assertEqual(setup.code, 0, msg="existing store fixture must succeed")
            records_before = (out_dir / "records.jsonl").read_bytes()
            manifest_before = (out_dir / "manifest.json").read_bytes()
            self.assertTrue(records_before)
            self.assertTrue(manifest_before)

            os.chmod(arena, 0o555)
            try:
                proc = _run_cli_with_fake_embedder(
                    [
                        "--model-dir",
                        str(tmp_path / "ignored-model-dir"),
                        "--out",
                        str(out_dir),
                        str(sample),
                    ],
                    cwd=tmp_path,
                )
            finally:
                os.chmod(arena, 0o755)

            self.assertEqual(
                proc.returncode,
                5,
                msg=f"the CLI must exit 5 when write_store fails; "
                    f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
            )
            self.assertEqual(
                (out_dir / "records.jsonl").read_bytes(),
                records_before,
                msg="CLI exit 5 must keep an existing store's records.jsonl untouched",
            )
            self.assertEqual(
                (out_dir / "manifest.json").read_bytes(),
                manifest_before,
                msg="CLI exit 5 must keep an existing store's manifest.json untouched",
            )
            self.assertEqual(
                sorted(entry.name for entry in arena.iterdir()),
                ["existing-store"],
                msg="no temporary or backup directory may be left next to the "
                    "existing store",
            )
            prefix = "ERROR: store not written: "
            error_lines = [
                line for line in proc.stderr.splitlines() if line.startswith(prefix)
            ]
            self.assertEqual(
                len(error_lines),
                1,
                msg=f"expected one store-not-written line in stderr; "
                    f"stderr={proc.stderr!r}",
            )
            self.assertTrue(error_lines[0][len(prefix) :].strip())
            summary_lines = [
                line for line in proc.stderr.splitlines() if line.startswith("SUMMARY: ")
            ]
            self.assertEqual(len(summary_lines), 1, msg=f"stderr={proc.stderr!r}")
            self.assertRegex(
                summary_lines[0],
                _summary_pattern(1, len(expected_chunks), 0, 0, 0),
                msg=f"the CLI SUMMARY must report stored=0; got {summary_lines[0]!r}",
            )


    def test_non_utf8_input_file_name_exits_5_with_summary_via_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            path_bytes, path_str, reason = _create_non_utf8_named_file(
                tmp_path, GOOD_ONE_TEXT.encode("utf-8")
            )
            if path_bytes is None:
                self.skipTest(
                    f"filesystem rejects non-UTF-8 file names: {reason}"
                )
            try:
                expected_chunks, _skipped, _dropped = _expected_chunks(path_str)
                self.assertGreater(len(expected_chunks), 0)
                out_dir = tmp_path / "store"
                proc = _run_cli_with_fake_embedder(
                    [
                        "--model-dir",
                        str(tmp_path / "ignored-model-dir"),
                        "--out",
                        str(out_dir),
                        path_str,
                    ],
                    cwd=tmp_path,
                )
                self.assertEqual(
                    proc.returncode,
                    5,
                    msg="the CLI must exit 5 for a non-UTF-8 input file name; "
                        f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
                )
                self.assertFalse(
                    out_dir.exists(),
                    msg="an exit 5 CLI failure must not create a store",
                )
                stderr_lines = proc.stderr.splitlines()
                prefix = "ERROR: store not written: "
                error_lines = [
                    line for line in stderr_lines if line.startswith(prefix)
                ]
                self.assertEqual(
                    len(error_lines),
                    1,
                    msg=f"expected one store-not-written line in stderr; "
                        f"stderr={proc.stderr!r}",
                )
                self.assertTrue(error_lines[0][len(prefix) :].strip())
                summary_lines = [
                    line
                    for line in stderr_lines
                    if line.startswith("SUMMARY: ")
                ]
                self.assertEqual(
                    len(summary_lines),
                    1,
                    msg=f"expected one SUMMARY line in stderr; "
                        f"stderr={proc.stderr!r}",
                )
                self.assertRegex(
                    summary_lines[0],
                    _summary_pattern(
                        1, len(expected_chunks), 0, 0, 0
                    ),
                    msg=f"the CLI SUMMARY must report stored=0; "
                        f"got {summary_lines[0]!r}",
                )
            finally:
                _unlink_quietly(path_bytes)


if __name__ == "__main__":
    unittest.main()
