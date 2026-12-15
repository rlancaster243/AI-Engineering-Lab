"""Contract tests for lab-01-document-assistant/embedder/embedder.py and fetch_model.py (WP-3).

Written from docs/engineering/lab01-wp3-contract.md only, without reading the
implementations.  Standard library only; no network and no model runtime is
needed.
"""

import sys
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parents[2]
_EMBEDDER_DIR = _LAB_DIR / "embedder"
if str(_EMBEDDER_DIR) not in sys.path:
    sys.path.insert(0, str(_EMBEDDER_DIR))

import embedder  # noqa: E402  (import after sys.path setup)
import fetch_model  # noqa: E402

import ast  # noqa: E402
import contextlib  # noqa: E402
import hashlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import unittest  # noqa: E402
from unittest import mock  # noqa: E402


EMBEDDER_DIR = _EMBEDDER_DIR
MANIFEST_PATH = EMBEDDER_DIR / "model-manifest.json"

MODEL_ID = "jinaai/jina-embeddings-v2-small-en"
REVISION = "44e7d1d6caec8c883c2d4b207588504d519788d0"


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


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

    def __init__(self, max_tokens=10, dim=8):
        self.model_id = "test/fake-embedder"
        self.revision = "0" * 40
        self.dim = dim
        self.max_tokens = max_tokens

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
        return _fake_vector(text, self.dim)


def _chunk(chunk_id, text):
    return {"id": chunk_id, "text": text}


def _words(count):
    return " ".join(f"w{index}" for index in range(count))


class ManifestTests(unittest.TestCase):
    def test_default_manifest_pins_match_the_contract_and_committed_manifest(self):
        manifest = embedder.load_manifest()
        self.assertIsInstance(
            manifest, dict, msg="load_manifest must return a dict"
        )

        self.assertEqual(
            manifest["model_id"],
            MODEL_ID,
            msg="manifest model_id must match the contract",
        )
        self.assertEqual(
            manifest["revision"],
            REVISION,
            msg="manifest revision must match the contract",
        )
        self.assertEqual(
            manifest["dim"], 512, msg="manifest dim must be 512"
        )
        self.assertEqual(
            manifest["max_tokens"],
            8192,
            msg="manifest max_tokens must be 8192",
        )
        self.assertEqual(
            manifest["pooling"], "mean", msg="manifest pooling must be 'mean'"
        )
        self.assertIs(
            manifest["normalized"],
            True,
            msg="manifest normalized must be true",
        )
        self.assertEqual(
            manifest["weights_file"],
            "model.onnx",
            msg="the weights file must be model.onnx",
        )
        self.assertEqual(
            manifest["tokenizer_file"],
            "tokenizer.json",
            msg="the tokenizer file must be tokenizer.json",
        )

        committed = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        for key in (
            "model_id",
            "revision",
            "dim",
            "max_tokens",
            "pooling",
            "normalized",
            "weights_file",
            "tokenizer_file",
        ):
            with self.subTest(key=key):
                self.assertEqual(
                    manifest[key],
                    committed[key],
                    msg=f"load_manifest()['{key}'] must equal the committed "
                        f"model-manifest.json value",
                )

        weights = manifest["files"]["model.onnx"]
        tokenizer = manifest["files"]["tokenizer.json"]
        self.assertEqual(
            weights["sha256"],
            committed["files"]["model.onnx"]["sha256"],
            msg="weights sha256 pin must match the committed manifest",
        )
        self.assertEqual(
            tokenizer["sha256"],
            committed["files"]["tokenizer.json"]["sha256"],
            msg="tokenizer sha256 pin must match the committed manifest",
        )
        self.assertRegex(
            weights["sha256"],
            r"^[0-9a-f]{64}$",
            msg="weights sha256 must be lowercase hex",
        )
        self.assertRegex(
            tokenizer["sha256"],
            r"^[0-9a-f]{64}$",
            msg="tokenizer sha256 must be lowercase hex",
        )

    def test_explicit_manifest_path_is_read(self):
        committed = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        committed["revision"] = "1" * 40
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "custom-manifest.json"
            path.write_text(json.dumps(committed), encoding="utf-8")
            manifest = embedder.load_manifest(str(path))
            self.assertEqual(
                manifest["revision"],
                "1" * 40,
                msg="load_manifest(path) must read the manifest at the given path",
            )

    def test_load_manifest_rejects_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing-manifest.json"
            with self.assertRaises(
                embedder.ModelUnavailableError,
                msg="a missing manifest must raise ModelUnavailableError",
            ):
                embedder.load_manifest(str(missing))

    def test_load_manifest_rejects_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad-manifest.json"
            path.write_text("{not valid json", encoding="utf-8")
            with self.assertRaises(
                embedder.ModelUnavailableError,
                msg="invalid JSON in the manifest must raise ModelUnavailableError",
            ):
                embedder.load_manifest(str(path))

    def test_load_manifest_rejects_json_without_required_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "empty-manifest.json"
            path.write_text("{}", encoding="utf-8")
            with self.assertRaises(
                embedder.ModelUnavailableError,
                msg="a manifest JSON object missing the keys used by the "
                    "embedder must raise ModelUnavailableError",
            ):
                embedder.load_manifest(str(path))

        committed = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        del committed["model_id"]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "no-model-id.json"
            path.write_text(json.dumps(committed), encoding="utf-8")
            with self.assertRaises(
                embedder.ModelUnavailableError,
                msg="a manifest missing model_id must raise ModelUnavailableError",
            ):
                embedder.load_manifest(str(path))


class CheckTokenLimitsTests(unittest.TestCase):
    def test_passes_within_limit_and_returns_counts_in_order(self):
        fake = FakeEmbedder(max_tokens=5)
        chunks = [
            _chunk("c1", _words(2)),
            _chunk("c2", _words(3)),
            _chunk("c3", _words(5)),
        ]
        self.assertTrue(chunks, msg="test chunks must not be empty")
        counts = embedder.check_token_limits(chunks, fake)
        self.assertIsInstance(counts, list, msg="counts must be a list")
        self.assertEqual(
            counts,
            [2, 3, 5],
            msg="check_token_limits must return the token counts in chunk order",
        )

    def test_exactly_at_limit_passes_and_limit_plus_one_fails(self):
        fake = FakeEmbedder(max_tokens=5)
        exact = [_chunk("at-limit", _words(5))]
        self.assertEqual(
            embedder.check_token_limits(exact, fake),
            [5],
            msg="a chunk with exactly max_tokens tokens must pass",
        )

        over = [_chunk("over-limit", _words(6))]
        with self.assertRaises(embedder.TokenLimitError) as caught:
            embedder.check_token_limits(over, fake)
        error = caught.exception
        self.assertEqual(
            error.limit, 5, msg="TokenLimitError.limit must be the embedder limit"
        )
        self.assertIsInstance(
            error.offenders, list, msg="offenders must be a list of (id, count)"
        )
        self.assertEqual(
            len(error.offenders),
            1,
            msg="one offending chunk must give one offender",
        )
        self.assertEqual(
            tuple(error.offenders[0]),
            ("over-limit", 6),
            msg="the offender must be (chunk id, token count)",
        )

    def test_lists_all_offenders_in_attributes_and_message(self):
        fake = FakeEmbedder(max_tokens=5)
        chunks = [
            _chunk("off-a", _words(2)),
            _chunk("off-b", _words(6)),
            _chunk("off-c", _words(5)),
            _chunk("off-d", _words(7)),
            _chunk("off-e", _words(9)),
        ]
        expected = {("off-b", 6), ("off-d", 7), ("off-e", 9)}
        with self.assertRaises(embedder.TokenLimitError) as caught:
            embedder.check_token_limits(chunks, fake)
        error = caught.exception

        self.assertEqual(
            error.limit, 5, msg="TokenLimitError.limit must be the embedder limit"
        )
        self.assertIsInstance(error.offenders, list)
        self.assertEqual(
            len(error.offenders),
            len(expected),
            msg=f"all {len(expected)} offenders must be listed, got "
                f"{error.offenders!r}",
        )
        offenders = set()
        for entry in error.offenders:
            self.assertIsInstance(
                entry, tuple, msg="each offender must be an (id, count) tuple"
            )
            self.assertEqual(len(entry), 2)
            chunk_id, count = entry
            self.assertIsInstance(chunk_id, str)
            self.assertIsInstance(count, int)
            self.assertNotIsInstance(count, bool)
            offenders.add((chunk_id, count))
        self.assertEqual(
            offenders,
            expected,
            msg="offenders must contain every over-limit chunk with its count",
        )

        message = str(error)
        for chunk_id, count in sorted(expected):
            self.assertIn(
                chunk_id,
                message,
                msg=f"the error message must name offending chunk {chunk_id!r}",
            )
            self.assertIn(
                str(count),
                message,
                msg=f"the error message must include token count {count}",
            )
        self.assertIn(
            "5",
            message,
            msg="the error message must include the token limit",
        )

    def test_never_shortens_or_truncates_counts_or_chunk_text(self):
        fake = FakeEmbedder(max_tokens=100)
        long_text = _words(77)
        chunks = [
            _chunk("short", _words(1)),
            _chunk("long", long_text),
            _chunk("also-long", _words(55)),
        ]
        before = [dict(chunk) for chunk in chunks]
        counts = embedder.check_token_limits(chunks, fake)
        self.assertEqual(
            counts,
            [1, 77, 55],
            msg="returned counts must be the full counts, not clipped to the limit",
        )
        self.assertEqual(
            chunks,
            before,
            msg="check_token_limits must not modify the chunk text or dicts",
        )

    def test_non_positive_limit_is_an_error_for_every_chunk(self):
        chunks = [
            _chunk("first", _words(1)),
            _chunk("second", _words(4)),
        ]
        for limit in (0, -1, -7):
            with self.subTest(limit=limit):
                fake = FakeEmbedder(max_tokens=limit)
                with self.assertRaises(embedder.TokenLimitError) as caught:
                    embedder.check_token_limits(chunks, fake)
                error = caught.exception
                self.assertEqual(error.limit, limit)
                self.assertEqual(
                    len(error.offenders),
                    len(chunks),
                    msg="a limit <= 0 must report every chunk as an offender",
                )
                self.assertEqual(
                    {tuple(entry) for entry in error.offenders},
                    {("first", 1), ("second", 4)},
                )


class _StubEncoding:
    def __init__(self, ids):
        self.ids = list(ids)
        self.attention_mask = [1] * len(self.ids)


class _StubTokenizer:
    """Whitespace tokenizer stub: one token per word plus special tokens."""

    def __init__(self, special_tokens=2):
        self.special_tokens = special_tokens
        self.calls = []

    def encode(self, text, add_special_tokens=True):
        self.calls.append((text, add_special_tokens))
        word_ids = list(range(1, len(text.split()) + 1))
        if add_special_tokens:
            ids = [0] * self.special_tokens + word_ids
        else:
            ids = word_ids
        return _StubEncoding(ids)


class LocalOnnxEmbedderEmbedLimitTests(unittest.TestCase):
    """embed() must enforce the token limit without loading the real model."""

    def _stub_embedder(self, max_tokens, special_tokens=2):
        instance = object.__new__(embedder.LocalOnnxEmbedder)
        instance.max_tokens = max_tokens
        tokenizer = _StubTokenizer(special_tokens=special_tokens)
        instance._tokenizer = tokenizer
        return instance, tokenizer

    def test_embed_over_limit_raises_token_limit_error_and_never_truncates(self):
        limit = 4
        instance, tokenizer = self._stub_embedder(limit)
        text = _words(5)
        expected_count = 5 + 2
        self.assertGreater(
            expected_count, limit, msg="fixture text must exceed the stub limit"
        )

        with self.assertRaises(
            embedder.TokenLimitError,
            msg="embed() must raise TokenLimitError for text over max_tokens",
        ) as caught:
            instance.embed(text)
        error = caught.exception

        self.assertEqual(
            error.limit, limit, msg="TokenLimitError.limit must be max_tokens"
        )
        self.assertIsInstance(
            error.offenders, list, msg="offenders must be a list of (id, count)"
        )
        self.assertEqual(
            len(error.offenders),
            1,
            msg="one over-limit text must give exactly one offender",
        )
        self.assertEqual(
            tuple(error.offenders[0]),
            ("<text>", expected_count),
            msg="offender must carry the full token count (5 words + 2 special), "
                "never a count clipped to the limit",
        )
        self.assertIn(
            str(expected_count),
            str(error),
            msg="the error message must name the full over-limit token count",
        )
        self.assertIn(
            str(limit),
            str(error),
            msg="the error message must include the token limit",
        )
        self.assertEqual(
            tokenizer.calls,
            [(text, True)],
            msg="embed must encode the whole text once with special tokens, "
                "never a truncated prefix",
        )


class LocalOnnxEmbedderConstructionTests(unittest.TestCase):
    def test_missing_directory_raises_model_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "no-such-model-dir"
            self.assertFalse(missing.exists())
            with self.assertRaises(
                embedder.ModelUnavailableError,
                msg="a missing model directory must raise ModelUnavailableError "
                    "before the runtime is imported",
            ):
                embedder.LocalOnnxEmbedder(str(missing))

            with self.assertRaises(
                embedder.ModelUnavailableError,
                msg="a missing model directory must raise ModelUnavailableError "
                    "even with verify_hashes=False",
            ):
                embedder.LocalOnnxEmbedder(str(missing), verify_hashes=False)

    def test_missing_model_files_raise_model_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            model_dir = Path(tmp) / "model"
            model_dir.mkdir()
            with self.assertRaises(
                embedder.ModelUnavailableError,
                msg="a model directory without the manifest's files must raise "
                    "ModelUnavailableError",
            ):
                embedder.LocalOnnxEmbedder(str(model_dir))

            only_weights = Path(tmp) / "only-weights"
            only_weights.mkdir()
            (only_weights / "model.onnx").write_bytes(b"not the real model")
            with self.assertRaises(
                embedder.ModelUnavailableError,
                msg="a missing tokenizer.json must raise ModelUnavailableError",
            ):
                embedder.LocalOnnxEmbedder(str(only_weights))

    def test_wrong_hash_files_raise_model_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            model_dir = Path(tmp) / "model"
            model_dir.mkdir()
            (model_dir / "model.onnx").write_bytes(b"not the real model bytes")
            (model_dir / "tokenizer.json").write_bytes(b"not the real tokenizer")
            with self.assertRaises(
                embedder.ModelUnavailableError,
                msg="files whose sha256 does not match the manifest must raise "
                    "ModelUnavailableError",
            ):
                embedder.LocalOnnxEmbedder(str(model_dir))


class ImportIsolationTests(unittest.TestCase):
    def test_import_embedder_does_not_import_model_runtime(self):
        script = (
            "import sys\n"
            f"sys.path.insert(0, {json.dumps(str(EMBEDDER_DIR))})\n"
            "import embedder\n"
            "leaked = [name for name in "
            "('onnxruntime', 'tokenizers', 'numpy') if name in sys.modules]\n"
            "if leaked:\n"
            "    sys.stderr.write('unexpectedly imported: ' + ', '.join(leaked) + '\\n')\n"
            "    sys.exit(1)\n"
            "sys.stdout.write('ok\\n')\n"
        )
        proc = subprocess.run(
            [sys.executable, "-B", "-c", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(
            proc.returncode,
            0,
            msg=f"import embedder must not import onnxruntime/tokenizers/numpy; "
                f"returncode={proc.returncode} stdout={proc.stdout!r} "
                f"stderr={proc.stderr!r}",
        )
        self.assertEqual(
            proc.stdout.strip(),
            "ok",
            msg="the import-isolation subprocess must have imported embedder",
        )


class SourceNoTruncationTests(unittest.TestCase):
    """Clarification 17(a): the source must disable truncation and padding."""

    def test_embedder_source_explicitly_calls_no_truncation_and_no_padding(self):
        source_path = EMBEDDER_DIR / "embedder.py"
        self.assertTrue(
            source_path.is_file(), msg=f"embedder.py must exist at {source_path}"
        )
        source = source_path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(source_path))
        called_methods = set()
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("no_truncation", "no_padding")
            ):
                called_methods.add(node.func.attr)
        for method in ("no_truncation", "no_padding"):
            with self.subTest(method=method):
                self.assertIn(
                    method,
                    called_methods,
                    msg=f"embedder.py must explicitly call tokenizer.{method}() "
                        f"when loading the tokenizer; found attribute calls "
                        f"{sorted(called_methods)!r}",
                )


class FetchModelHashHelpersTests(unittest.TestCase):
    def test_sha256_file_matches_hashlib(self):
        data = b"lab01 wp3 fetch_model hash helper test\n\x00\xff"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.bin"
            path.write_bytes(data)
            digest = fetch_model.sha256_file(str(path))
            self.assertEqual(
                digest,
                hashlib.sha256(data).hexdigest(),
                msg="sha256_file must return the lowercase hex sha256 of the file",
            )
            self.assertEqual(
                len(digest), 64, msg="sha256_file must return 64 hex characters"
            )

    def test_verify_file_accepts_exact_hash_and_size_and_rejects_mismatches(self):
        data = b"verify me by hash and size"
        digest = hashlib.sha256(data).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.bin"
            path.write_bytes(data)

            self.assertIs(
                fetch_model.verify_file(str(path), digest, len(data)),
                True,
                msg="verify_file must accept a matching sha256 and byte size",
            )
            self.assertIs(
                fetch_model.verify_file(str(path), "0" * 64, len(data)),
                False,
                msg="verify_file must reject a wrong sha256",
            )
            self.assertIs(
                fetch_model.verify_file(str(path), digest, len(data) + 1),
                False,
                msg="verify_file must reject a wrong byte size",
            )


class _FakeUrlResponse:
    def __init__(self, payload):
        self._payload = payload
        self._offset = 0
        self.closed = False

    def read(self, size=-1):
        if self._offset >= len(self._payload):
            return b""
        if size is None or size < 0:
            chunk = self._payload[self._offset :]
            self._offset = len(self._payload)
            return chunk
        chunk = self._payload[self._offset : self._offset + size]
        self._offset += len(chunk)
        return chunk

    def close(self):
        self.closed = True


def _fake_fetch_manifest(files_payloads):
    return {
        "model_id": "test/fake-model",
        "revision": "a" * 40,
        "files": {
            name: {
                "sha256": hashlib.sha256(payload).hexdigest(),
                "bytes": len(payload),
            }
            for name, payload in files_payloads.items()
        },
    }


class FetchModelMainTests(unittest.TestCase):
    """Clarification 17(d): fetch_model.main with urlopen patched, no network."""

    def test_main_downloads_and_verifies_all_manifest_files(self):
        files = {
            "model.onnx": b"fake model bytes for the download test",
            "tokenizer.json": b"fake tokenizer bytes for the download test",
        }
        manifest = _fake_fetch_manifest(files)
        requested_urls = []

        def fake_urlopen(url, *args, **kwargs):
            requested_urls.append(url)
            name = url.rsplit("/", 1)[-1]
            self.assertIn(
                name,
                files,
                msg=f"fetch_model.main requested an unexpected URL {url!r}",
            )
            return _FakeUrlResponse(files[name])

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "model-dest"
            stdout = io.StringIO()
            stderr = io.StringIO()
            with mock.patch.object(
                fetch_model, "load_manifest", return_value=manifest
            ), mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(
                    stderr
                ):
                    code = fetch_model.main([str(dest)])

            self.assertEqual(
                code,
                0,
                msg=f"a verified download must return 0; "
                    f"stdout={stdout.getvalue()!r} stderr={stderr.getvalue()!r}",
            )
            expected_urls = [
                f"https://huggingface.co/{manifest['model_id']}/resolve/"
                f"{manifest['revision']}/{name}"
                for name in files
            ]
            self.assertEqual(
                requested_urls,
                expected_urls,
                msg="fetch_model.main must download each manifest file from its "
                    "pinned huggingface URL",
            )
            self.assertEqual(
                sorted(entry.name for entry in dest.iterdir()),
                sorted(files),
                msg="the destination must contain exactly the verified files "
                    "and no temporary files",
            )
            for name, payload in files.items():
                with self.subTest(name=name):
                    self.assertEqual(
                        (dest / name).read_bytes(),
                        payload,
                        msg="the downloaded file must contain the response bytes",
                    )

    def test_main_does_not_download_an_already_valid_file_again(self):
        files = {
            "model.onnx": b"already present valid model bytes",
            "tokenizer.json": b"missing tokenizer bytes",
        }
        manifest = _fake_fetch_manifest(files)
        requested_urls = []

        def fake_urlopen(url, *args, **kwargs):
            requested_urls.append(url)
            name = url.rsplit("/", 1)[-1]
            return _FakeUrlResponse(files[name])

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "dest"
            dest.mkdir()
            (dest / "model.onnx").write_bytes(files["model.onnx"])
            self.assertNotEqual(
                hashlib.sha256(files["model.onnx"]).hexdigest(),
                hashlib.sha256(files["tokenizer.json"]).hexdigest(),
                msg="the fixture files must have distinct hashes",
            )

            stdout = io.StringIO()
            stderr = io.StringIO()
            with mock.patch.object(
                fetch_model, "load_manifest", return_value=manifest
            ), mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(
                    stderr
                ):
                    code = fetch_model.main([str(dest)])

            self.assertEqual(
                code,
                0,
                msg=f"a valid existing file must be skipped and the run succeed; "
                    f"stdout={stdout.getvalue()!r} stderr={stderr.getvalue()!r}",
            )
            missing_url = (
                f"https://huggingface.co/{manifest['model_id']}/resolve/"
                f"{manifest['revision']}/tokenizer.json"
            )
            self.assertEqual(
                requested_urls,
                [missing_url],
                msg="an already valid file must not be downloaded again; only the "
                    "missing file may be requested",
            )
            self.assertEqual((dest / "model.onnx").read_bytes(), files["model.onnx"])
            self.assertEqual(
                (dest / "tokenizer.json").read_bytes(), files["tokenizer.json"]
            )
            self.assertEqual(
                sorted(entry.name for entry in dest.iterdir()),
                ["model.onnx", "tokenizer.json"],
                msg="no temporary file may be left behind",
            )

    def test_main_deletes_a_download_with_wrong_sha256_and_returns_1(self):
        expected = b"good123"
        corrupted = b"bad1234"
        self.assertEqual(
            len(corrupted),
            len(expected),
            msg="the corrupted payload must have the expected byte size so the "
                "failure is the sha256 check",
        )
        self.assertNotEqual(
            hashlib.sha256(corrupted).hexdigest(),
            hashlib.sha256(expected).hexdigest(),
            msg="the corrupted payload must have a different sha256",
        )
        manifest = _fake_fetch_manifest({"model.onnx": expected})
        requested_urls = []

        def fake_urlopen(url, *args, **kwargs):
            requested_urls.append(url)
            return _FakeUrlResponse(corrupted)

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "dest"
            stdout = io.StringIO()
            stderr = io.StringIO()
            with mock.patch.object(
                fetch_model, "load_manifest", return_value=manifest
            ), mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(
                    stderr
                ):
                    code = fetch_model.main([str(dest)])

            self.assertEqual(
                code,
                1,
                msg=f"a download failing sha256 verification must return 1; "
                    f"stdout={stdout.getvalue()!r} stderr={stderr.getvalue()!r}",
            )
            self.assertEqual(
                len(requested_urls),
                1,
                msg="fetch_model.main must have attempted the download through the "
                    "patched urlopen",
            )
            self.assertFalse(
                (dest / "model.onnx").exists(),
                msg="a downloaded file that fails sha256 verification must be "
                    "deleted, not kept",
            )
            self.assertEqual(
                sorted(entry.name for entry in dest.iterdir()),
                [],
                msg="no downloaded or temporary file may remain after a failed "
                    "verification",
            )


if __name__ == "__main__":
    unittest.main()
