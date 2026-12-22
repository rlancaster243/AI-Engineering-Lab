#!/usr/bin/env python3
"""Offline unit tests for Lab 03 LAY-7 degraded images and hardening (L03-LAY7-IMAGES).

Covers:
1. LAY-7 renderer determinism, --check, --seed mismatch, and --check-disk.
2. F1 fail-closed ledger reading and refusal in src/gemini_client.py.
3. F2 defense-in-depth secret scrubbing in src/gemini_client.py.
4. F3 runner image sha256 guard in clean and LAY-7 modes.
5. F4 render_fixtures.py --check-disk vs --check.
6. Runner & compare_lay7_images.py in LAY-7 mode (mocked, offline).
7. Runtime sys.addaudithook check for zero ground-truth opens and zero sockets.
"""

import base64
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

LAB_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = LAB_ROOT / "src"
TESTS_DIR = LAB_ROOT / "tests"
for _p in (SRC_DIR, TESTS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import compare_lay7_images
import gemini_client
import render_fixtures
import render_lay7_images
import run_scope_b_ocr

TEST_PLANTED_KEY = "TEST_PLANTED_SECRET_KEY_99999"

_AUDIT_EVENTS: list[tuple[str, tuple]] = []
_AUDIT_INSTALLED = False


def _ensure_audit_hook() -> None:
    global _AUDIT_INSTALLED
    if _AUDIT_INSTALLED:
        return

    def _hook(event: str, args: tuple) -> None:
        if event == "open" or event in ("socket.connect", "socket.create_connection"):
            _AUDIT_EVENTS.append((event, args))

    sys.addaudithook(_hook)
    _AUDIT_INSTALLED = True


def _snapshot_tree(root: Path) -> dict[str, tuple[int, int]]:
    snap: dict[str, tuple[int, int]] = {}
    for p in sorted(root.rglob("*")):
        st = p.stat()
        rel = p.relative_to(root).as_posix()
        snap[rel] = (st.st_size, st.st_mtime_ns)
    return snap


def _copy_lab_skeleton(dst: Path) -> Path:
    shutil.copytree(LAB_ROOT / "corpus", dst / "corpus")
    shutil.copytree(LAB_ROOT / "tests", dst / "tests")
    (dst / "fixtures").mkdir(parents=True, exist_ok=True)
    shutil.copy2(LAB_ROOT / "fixtures" / "manifest.json", dst / "fixtures" / "manifest.json")
    shutil.copy2(LAB_ROOT / "fixtures" / "lay7-manifest.json", dst / "fixtures" / "lay7-manifest.json")
    return dst


def _canned_response(
    text: str,
    model_version: str = "gemini-helium",
    prompt_tokens: int = 100,
    cached_tokens: int = 20,
    cand_tokens: int = 50,
    thought_tokens: int = 10,
) -> dict:
    return {
        "modelVersion": model_version,
        "candidates": [{"content": {"parts": [{"text": text}]}}],
        "usageMetadata": {
            "promptTokenCount": prompt_tokens,
            "cachedContentTokenCount": cached_tokens,
            "candidatesTokenCount": cand_tokens,
            "thoughtsTokenCount": thought_tokens,
        },
    }


def _flip_middle_byte(path: Path) -> None:
    data = bytearray(path.read_bytes())
    idx = len(data) // 2
    data[idx] ^= 0xFF
    path.write_bytes(bytes(data))


_MOD_TMP: tempfile.TemporaryDirectory | None = None
_MOD_CLEAN_DIR: Path | None = None
_MOD_LAY7_DIR: Path | None = None
_MOD_LAY7_MANIFEST: dict | None = None
_MOD_LAY7_SHA: str | None = None


def setUpModule() -> None:
    global _MOD_TMP, _MOD_CLEAN_DIR, _MOD_LAY7_DIR, _MOD_LAY7_MANIFEST, _MOD_LAY7_SHA
    _MOD_TMP = tempfile.TemporaryDirectory()
    root = Path(_MOD_TMP.name)
    _MOD_CLEAN_DIR = root / "clean"
    _MOD_LAY7_DIR = root / "lay7"
    render_fixtures.render_all(LAB_ROOT, _MOD_CLEAN_DIR)
    _MOD_LAY7_MANIFEST, _MOD_LAY7_SHA = render_lay7_images.render_all(
        LAB_ROOT, _MOD_LAY7_DIR, seed=render_lay7_images.DEFAULT_SEED
    )


def tearDownModule() -> None:
    global _MOD_TMP
    if _MOD_TMP is not None:
        _MOD_TMP.cleanup()
        _MOD_TMP = None


class TestLay7Renderer(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        cls.tmp_path = Path(cls._tmp.name)
        assert _MOD_LAY7_DIR is not None and _MOD_LAY7_MANIFEST is not None and _MOD_LAY7_SHA is not None
        cls.render1_dir = _MOD_LAY7_DIR
        cls.manifest1 = _MOD_LAY7_MANIFEST
        cls.sha1 = _MOD_LAY7_SHA
        cls.render2_dir = cls.tmp_path / "render2"
        cls.manifest2, cls.sha2 = render_lay7_images.render_all(
            LAB_ROOT, cls.render2_dir, seed=render_lay7_images.DEFAULT_SEED
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def _make_lab_with_lay7(self, dst: Path) -> Path:
        _copy_lab_skeleton(dst)
        lay7_dir = dst / "fixtures" / "images" / "lay7"
        shutil.copytree(self.render1_dir, lay7_dir)
        return dst

    def test_two_renders_default_seed_byte_identical_96(self) -> None:
        files1 = sorted(p.name for p in self.render1_dir.iterdir() if p.suffix == ".png")
        files2 = sorted(p.name for p in self.render2_dir.iterdir() if p.suffix == ".png")
        self.assertEqual(len(files1), 96)
        self.assertEqual(files1, files2)
        self.assertEqual(self.sha1, self.sha2)
        for name in files1:
            self.assertEqual(
                (self.render1_dir / name).read_bytes(),
                (self.render2_dir / name).read_bytes(),
                f"PNG bytes differed for {name}",
            )

    def test_check_agrees_96_of_96(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = render_lay7_images.main(["--lab-root", str(LAB_ROOT), "--check"])
        self.assertEqual(code, 0, buf.getvalue())
        self.assertIn("images=96 match=96", buf.getvalue())
        self.assertIn("two_renders_identical=yes", buf.getvalue())

    def test_different_seed_fails_check(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = render_lay7_images.main(
                ["--lab-root", str(LAB_ROOT), "--seed", "12345678", "--check"]
            )
        self.assertEqual(code, 1, buf.getvalue())
        self.assertIn("seed_match=no", buf.getvalue())

    def test_check_disk_intact_no_write_and_detects_tampering(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = self._make_lab_with_lay7(Path(tmp) / "lab")
            before = _snapshot_tree(lab)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code_ok = render_lay7_images.main(["--lab-root", str(lab), "--check-disk"])
            after = _snapshot_tree(lab)
            self.assertEqual(code_ok, 0, buf.getvalue())
            self.assertIn("images=96 match=96", buf.getvalue())
            self.assertEqual(before, after, "--check-disk must not write or modify files")

            target = lab / "fixtures" / "images" / "lay7" / "INV-005__rotated.png"
            orig_bytes = target.read_bytes()

            # Changed byte
            _flip_middle_byte(target)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code_flip = render_lay7_images.main(["--lab-root", str(lab), "--check-disk"])
            self.assertEqual(code_flip, 1, buf.getvalue())
            self.assertIn("INV-005__rotated", buf.getvalue())

            # Truncated PNG
            target.write_bytes(orig_bytes[:40])
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code_trunc = render_lay7_images.main(["--lab-root", str(lab), "--check-disk"])
            self.assertEqual(code_trunc, 1, buf.getvalue())
            self.assertIn("INV-005__rotated", buf.getvalue())

            # Missing PNG
            target.unlink()
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code_miss = render_lay7_images.main(["--lab-root", str(lab), "--check-disk"])
            self.assertEqual(code_miss, 1, buf.getvalue())
            self.assertIn("INV-005__rotated", buf.getvalue())


class TestF1FailClosedLedger(unittest.TestCase):
    def test_absent_ledger_returns_zero_spent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / 'does_not_exist.jsonl'
            client = gemini_client.GeminiClient(ledger_path=ledger, cap_usd=25.0)
            self.assertEqual(client.spent(), 0.0)

    def test_intact_ledger_at_cap_stops_with_zero_calls(self) -> None:
        calls = 0

        def transport(_url, _body_bytes, _headers):
            nonlocal calls
            calls += 1
            return 200, _canned_response('never')

        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / 'ledger.jsonl'
            rows = [
                json.dumps({'event': 'call', 'ok': True, 'estimated_usd': 1.0})
                for _ in range(25)
            ]
            ledger.write_text(chr(10).join(rows) + chr(10), encoding='utf-8')
            client = gemini_client.GeminiClient(
                ledger_path=ledger, cap_usd=25.0, transport=transport
            )
            self.assertAlmostEqual(client.spent(), 25.0, places=8)
            body = gemini_client.build_ocr_body(bytes([0x89, 80, 78, 71, 13, 10, 0x1A, 10]))
            with mock.patch.dict(os.environ, {'GEMINI_API_KEY': TEST_PLANTED_KEY}, clear=True):
                res = client.generate(body, 'INV-001')
            self.assertEqual(calls, 0)
            self.assertFalse(res['ok'])
            self.assertTrue(res['cap_stopped'])
            self.assertFalse(res['ledger_damaged'])

    def test_damaged_ledgers_fail_closed_and_record_refusal(self) -> None:
        nl = chr(10)
        cases = [
            ('malformed_json', ('{not valid json' + nl).encode('utf-8')),
            ('invalid_utf8', bytes([0xFF, 0xFE, 0x00, 0x80, 0x0A])),
            ('non_dict_json', ('[1, 2, 3]' + nl).encode('utf-8')),
            ('missing_estimated_usd', (json.dumps({'event': 'call', 'ok': True}) + nl).encode('utf-8')),
            ('string_estimated_usd', (json.dumps({'event': 'call', 'estimated_usd': '1.00'}) + nl).encode('utf-8')),
            ('bool_estimated_usd', (json.dumps({'event': 'call', 'estimated_usd': True}) + nl).encode('utf-8')),
            ('negative_estimated_usd', (json.dumps({'event': 'call', 'estimated_usd': -0.5}) + nl).encode('utf-8')),
            ('nan_estimated_usd', (json.dumps({'event': 'call', 'estimated_usd': float('nan')}) + nl).encode('utf-8')),
            ('infinity_estimated_usd', (json.dumps({'event': 'call', 'estimated_usd': float('inf')}) + nl).encode('utf-8')),
            ('truncated_no_lf', b'{"event": "call", "estimated_usd": '),
            ('huge_int_estimated_usd', (f'{{"event": "call", "estimated_usd": {10**400}}}' + nl).encode('utf-8')),
        ]
        body = gemini_client.build_ocr_body(bytes([0x89, 80, 78, 71, 13, 10, 0x1A, 10]))
        for name, payload in cases:
            with self.subTest(case=name):
                calls = 0

                def transport(_url, _body_bytes, _headers):
                    nonlocal calls
                    calls += 1
                    return 200, _canned_response('never')

                with tempfile.TemporaryDirectory() as tmp:
                    ledger = Path(tmp) / 'ledger.jsonl'
                    ledger.write_bytes(payload)
                    client = gemini_client.GeminiClient(
                        ledger_path=ledger, cap_usd=25.0, transport=transport
                    )
                    with self.assertRaises(gemini_client.LedgerCorruptedError):
                        client.spent()
                    with self.assertRaises(gemini_client.LedgerCorruptedError):
                        gemini_client.ledger_summary(ledger)
                    with mock.patch.dict(os.environ, {'GEMINI_API_KEY': TEST_PLANTED_KEY}, clear=True):
                        res = client.generate(body, 'INV-001')
                    self.assertEqual(calls, 0, name)
                    self.assertFalse(res['ok'])
                    self.assertTrue(res['ledger_damaged'])
                    self.assertFalse(res['cap_stopped'])
                    self.assertNotIn(TEST_PLANTED_KEY, res['error'])
                    raw_after = ledger.read_bytes()
                    if name in ('invalid_utf8', 'non_dict_json'):
                        self.assertEqual(raw_after, payload, name)
                        continue
                    self.assertTrue(raw_after.endswith(b'\n'), name)
                    lines_after = raw_after.decode('utf-8', errors='replace').splitlines()
                    if name == 'truncated_no_lf':
                        self.assertEqual(len(lines_after), 2)
                    last_line = lines_after[-1]
                    rec = json.loads(last_line)
                    self.assertEqual(rec['event'], 'ledger_damaged')
                    self.assertFalse(rec['ok'])
                    self.assertEqual(rec['invoice_id'], 'INV-001')
                    self.assertNotIn(TEST_PLANTED_KEY, last_line)


class TestF2DefenseInDepthScrubbing(unittest.TestCase):
    def test_model_mismatch_echoing_key_is_scrubbed(self) -> None:
        def transport(_url, _body_bytes, _headers):
            return 200, _canned_response(
                'hello', model_version=f'gemini-bad-{TEST_PLANTED_KEY}'
            )

        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / 'ledger.jsonl'
            client = gemini_client.GeminiClient(ledger_path=ledger, transport=transport)
            body = gemini_client.build_ocr_body(bytes([0x89, 80, 78, 71, 13, 10, 0x1A, 10]))
            with mock.patch.dict(os.environ, {'GEMINI_API_KEY': TEST_PLANTED_KEY}, clear=True):
                res = client.generate(body, 'INV-001')
            self.assertFalse(res['ok'])
            self.assertTrue(res['model_mismatch'])
            self.assertNotIn(TEST_PLANTED_KEY, res['error'])
            self.assertNotIn(TEST_PLANTED_KEY, res['response_model'])
            self.assertIn('[REDACTED]', res['response_model'])
            self.assertNotIn(TEST_PLANTED_KEY, ledger.read_text(encoding='utf-8'))

    def test_success_200_echoing_key_in_text_and_error_response_model_scrubbed(self) -> None:
        def transport_ok(_url, _body_bytes, _headers):
            return 200, _canned_response(
                f'INVOICE echo {TEST_PLANTED_KEY} end',
                model_version='gemini-helium',
            )

        def transport_400_model(_url, _body_bytes, _headers):
            return 400, {
                'modelVersion': f'model-{TEST_PLANTED_KEY}',
                'error': {'message': f'oops {TEST_PLANTED_KEY}'},
            }

        with tempfile.TemporaryDirectory() as tmp:
            l_ok = Path(tmp) / 'ok.jsonl'
            l_err = Path(tmp) / 'err.jsonl'
            body = gemini_client.build_ocr_body(bytes([0x89, 80, 78, 71, 13, 10, 0x1A, 10]))
            with mock.patch.dict(os.environ, {'GEMINI_API_KEY': TEST_PLANTED_KEY}, clear=True):
                res_ok = gemini_client.GeminiClient(l_ok, transport=transport_ok).generate(
                    body, 'INV-001'
                )
                res_err = gemini_client.GeminiClient(l_err, transport=transport_400_model).generate(
                    body, 'INV-001'
                )
            self.assertTrue(res_ok['ok'])
            self.assertNotIn(TEST_PLANTED_KEY, res_ok['text'])
            self.assertIn('[REDACTED]', res_ok['text'])
            self.assertNotIn(TEST_PLANTED_KEY, res_ok['response_model'])
            self.assertNotIn(TEST_PLANTED_KEY, l_ok.read_text(encoding='utf-8'))
            self.assertFalse(res_err['ok'])
            self.assertNotIn(TEST_PLANTED_KEY, res_err['error'])
            self.assertNotIn(TEST_PLANTED_KEY, res_err['response_model'])
            self.assertIn('[REDACTED]', res_err['response_model'])
            self.assertNotIn(TEST_PLANTED_KEY, l_err.read_text(encoding='utf-8'))


class TestF3AndF4ImageIntegrityGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert _MOD_CLEAN_DIR is not None and _MOD_LAY7_DIR is not None
        cls.clean_dir = _MOD_CLEAN_DIR
        cls.lay7_dir = _MOD_LAY7_DIR

    def _make_lab(self, dst: Path, clean: bool = False, lay7: bool = False) -> Path:
        _copy_lab_skeleton(dst)
        if clean:
            shutil.copytree(self.clean_dir, dst / 'fixtures' / 'images')
        if lay7:
            (dst / 'fixtures' / 'images').mkdir(parents=True, exist_ok=True)
            shutil.copytree(self.lay7_dir, dst / 'fixtures' / 'images' / 'lay7')
        return dst

    def test_f3_clean_mode_flipped_byte_exits_2_zero_calls(self) -> None:
        calls = 0

        def transport(_url, _body_bytes, _headers):
            nonlocal calls
            calls += 1
            return 200, _canned_response('never')

        with tempfile.TemporaryDirectory() as tmp:
            lab = self._make_lab(Path(tmp) / 'lab', clean=True)
            _flip_middle_byte(lab / 'fixtures' / 'images' / 'INV-005.png')
            err = io.StringIO()
            with mock.patch.dict(os.environ, {'GEMINI_API_KEY': TEST_PLANTED_KEY}, clear=True):
                with contextlib.redirect_stderr(err):
                    code = run_scope_b_ocr.run(
                        lab,
                        out_dir=lab / 'fixtures' / 'images' / 'scope-b',
                        transport=transport,
                        image_set='clean',
                    )
            self.assertEqual(code, 2, err.getvalue())
            self.assertEqual(calls, 0)
            self.assertIn('INV-005', err.getvalue())

    def test_f3_lay7_mode_flipped_byte_exits_2_zero_calls(self) -> None:
        calls = 0

        def transport(_url, _body_bytes, _headers):
            nonlocal calls
            calls += 1
            return 200, _canned_response('never')

        with tempfile.TemporaryDirectory() as tmp:
            lab = self._make_lab(Path(tmp) / 'lab', lay7=True)
            _flip_middle_byte(lab / 'fixtures' / 'images' / 'lay7' / 'INV-005__rotated.png')
            err = io.StringIO()
            with mock.patch.dict(os.environ, {'GEMINI_API_KEY': TEST_PLANTED_KEY}, clear=True):
                with contextlib.redirect_stderr(err):
                    code = run_scope_b_ocr.run(
                        lab,
                        out_dir=lab / 'fixtures' / 'images' / 'lay7-run',
                        transport=transport,
                        image_set='lay7',
                    )
            self.assertEqual(code, 2, err.getvalue())
            self.assertEqual(calls, 0)
            self.assertIn('INV-005__rotated', err.getvalue())

    def test_f4_render_fixtures_check_disk_and_check_behavior(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = self._make_lab(Path(tmp) / 'lab', clean=True)
            before = _snapshot_tree(lab)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code_ok = render_fixtures.main(['--lab-root', str(lab), '--check-disk'])
            after = _snapshot_tree(lab)
            self.assertEqual(code_ok, 0, buf.getvalue())
            self.assertIn('images=32 match=32', buf.getvalue())
            self.assertEqual(before, after, '--check-disk must write no file')

            target = lab / 'fixtures' / 'images' / 'INV-005.png'
            orig_bytes = target.read_bytes()

            _flip_middle_byte(target)
            buf_disk = io.StringIO()
            with contextlib.redirect_stdout(buf_disk):
                code_flip_disk = render_fixtures.main(['--lab-root', str(lab), '--check-disk'])
            self.assertNotEqual(code_flip_disk, 0, buf_disk.getvalue())
            self.assertIn('INV-005', buf_disk.getvalue())

            buf_chk = io.StringIO()
            with contextlib.redirect_stdout(buf_chk):
                code_flip_chk = render_fixtures.main(['--lab-root', str(lab), '--check'])
            self.assertEqual(code_flip_chk, 0, buf_chk.getvalue())

            target.write_bytes(orig_bytes[:32])
            buf_trunc = io.StringIO()
            with contextlib.redirect_stdout(buf_trunc):
                code_trunc = render_fixtures.main(['--lab-root', str(lab), '--check-disk'])
            self.assertNotEqual(code_trunc, 0, buf_trunc.getvalue())

            target.unlink()
            buf_del = io.StringIO()
            with contextlib.redirect_stdout(buf_del):
                code_del = render_fixtures.main(['--lab-root', str(lab), '--check-disk'])
            self.assertNotEqual(code_del, 0, buf_del.getvalue())


class TestLay7RunnerCompareAndAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert _MOD_CLEAN_DIR is not None and _MOD_LAY7_DIR is not None
        cls.clean_dir = _MOD_CLEAN_DIR
        cls.lay7_dir = _MOD_LAY7_DIR

    def _make_lab(self, dst: Path) -> Path:
        _copy_lab_skeleton(dst)
        shutil.copytree(self.clean_dir, dst / 'fixtures' / 'images')
        shutil.copytree(self.lay7_dir, dst / 'fixtures' / 'images' / 'lay7')
        return dst

    def _build_sha_to_text(self, lab: Path) -> dict[str, tuple[str, str]]:
        manifest = json.loads((lab / 'fixtures' / 'lay7-manifest.json').read_text(encoding='utf-8'))
        mapping: dict[str, tuple[str, str]] = {}
        for entry in manifest['images']:
            inv_text = (lab / entry['text_file']).read_text(encoding='utf-8')
            mapping[entry['image_sha256']] = (entry['image_id'], inv_text)
        return mapping

    def test_unset_key_exits_2_and_writes_no_output_clean_and_lay7(self) -> None:
        env = {k: v for k, v in os.environ.items() if k != 'GEMINI_API_KEY'}
        with tempfile.TemporaryDirectory() as tmp:
            for image_set in ('clean', 'lay7'):
                out_dir = Path(tmp) / f'out_{image_set}'
                proc = subprocess.run(
                    [
                        sys.executable,
                        '-B',
                        str(SRC_DIR / 'run_scope_b_ocr.py'),
                        '--lab-root',
                        str(LAB_ROOT),
                        '--image-set',
                        image_set,
                        '--out-dir',
                        str(out_dir),
                    ],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 2, proc.stderr)
                self.assertIn('GEMINI_API_KEY is not set', proc.stderr)
                self.assertFalse(out_dir.exists())

    def test_cap_below_one_call_stops_lay7_with_zero_calls(self) -> None:
        calls = 0

        def transport(_url, _body_bytes, _headers):
            nonlocal calls
            calls += 1
            return 200, _canned_response('never')

        with tempfile.TemporaryDirectory() as tmp:
            lab = self._make_lab(Path(tmp) / 'lab')
            out_dir = lab / 'fixtures' / 'images' / 'lay7-cap'
            with mock.patch.dict(os.environ, {'GEMINI_API_KEY': TEST_PLANTED_KEY}, clear=True):
                with contextlib.redirect_stdout(io.StringIO()):
                    code = run_scope_b_ocr.run(
                        lab,
                        out_dir=out_dir,
                        cap_usd=0.01,
                        transport=transport,
                        image_set='lay7',
                    )
            self.assertEqual(code, 3)
            self.assertEqual(calls, 0)
            result = json.loads((out_dir / 'lay7-result.json').read_text(encoding='utf-8'))
            self.assertEqual(result['stopped']['reason'], 'cap_stop')
            self.assertEqual(result['summary']['calls'], 0)
            self.assertEqual(result['summary']['cap_stops'], 1)

    def test_end_to_end_lay7_and_compare_exact_and_planted_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = self._make_lab(Path(tmp) / 'lab')
            sha_to_text = self._build_sha_to_text(lab)

            def make_transport(wrong_id: str | None = None):
                def _transport(_url, body_bytes, _headers):
                    req = json.loads(body_bytes.decode('utf-8'))
                    b64 = req['contents'][0]['parts'][1]['inlineData']['data']
                    raw = base64.b64decode(b64)
                    sha = hashlib.sha256(raw).hexdigest()
                    img_id, text = sha_to_text[sha]
                    if wrong_id is not None and img_id == wrong_id:
                        text = text.replace('Total:', 'WRONG_TOTAL:')
                    return 200, _canned_response(text)
                return _transport

            out_exact = lab / 'fixtures' / 'images' / 'lay7-exact'
            with mock.patch.dict(os.environ, {'GEMINI_API_KEY': TEST_PLANTED_KEY}, clear=True):
                with contextlib.redirect_stdout(io.StringIO()):
                    code = run_scope_b_ocr.run(
                        lab,
                        out_dir=out_exact,
                        transport=make_transport(),
                        image_set='lay7',
                    )
            self.assertEqual(code, 0)

            cmp_out = Path(tmp) / 'lay7-comparison.json'
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                ccode = compare_lay7_images.main(
                    [
                        '--lab-root', str(lab),
                        '--run-dir', str(out_exact),
                        '--ledger', str(out_exact / 'ledger.jsonl'),
                        '--out', str(cmp_out),
                    ]
                )
            self.assertEqual(ccode, 0, buf.getvalue())
            m = json.loads(cmp_out.read_text(encoding='utf-8'))
            self.assertIsNone(m['bar'])
            self.assertIsNone(m['routing_threshold'])
            self.assertEqual(m['image_sha256_verified'], 96)
            self.assertEqual(m['fake_ocr']['invoices'], 32)
            self.assertEqual(m['fake_ocr']['transcript_exact']['count'], 32)
            self.assertEqual(m['fake_ocr']['all_fields_match']['count'], 32)
            self.assertEqual(m['overall']['images'], 96)
            self.assertEqual(m['overall']['transcript_exact']['count'], 96)
            self.assertEqual(m['overall']['all_fields_match']['count'], 96)
            self.assertEqual(
                m['overall']['routing']['counts'],
                {'pass': 72, 'fail': 24, 'human-review': 0},
            )
            self.assertEqual(m['overall']['routing']['wrong_route'], 0)
            self.assertEqual(m['overall']['mismatch_image_ids'], [])
            w95 = m['overall']['transcript_exact']['wilson_95']
            self.assertIsInstance(w95, list)
            self.assertEqual(len(w95), 2)
            self.assertGreater(w95[0], 0.9)
            self.assertLessEqual(w95[1], 1.0)
            for variant in ('rotated', 'low_contrast', 'light_noise'):
                self.assertEqual(m['per_variant'][variant]['transcript_exact']['count'], 32)
                self.assertEqual(m['per_variant'][variant]['all_fields_match']['count'], 32)

            bad_id = 'INV-001__low_contrast'
            out_bad = lab / 'fixtures' / 'images' / 'lay7-bad'
            with mock.patch.dict(os.environ, {'GEMINI_API_KEY': TEST_PLANTED_KEY}, clear=True):
                with contextlib.redirect_stdout(io.StringIO()):
                    code2 = run_scope_b_ocr.run(
                        lab,
                        out_dir=out_bad,
                        transport=make_transport(wrong_id=bad_id),
                        image_set='lay7',
                    )
            self.assertEqual(code2, 0)

            cmp_bad_out = Path(tmp) / 'lay7-comparison-bad.json'
            with contextlib.redirect_stdout(io.StringIO()):
                ccode2 = compare_lay7_images.main(
                    [
                        '--lab-root', str(lab),
                        '--run-dir', str(out_bad),
                        '--ledger', str(out_bad / 'ledger.jsonl'),
                        '--out', str(cmp_bad_out),
                    ]
                )
            self.assertEqual(ccode2, 0)
            mb = json.loads(cmp_bad_out.read_text(encoding='utf-8'))
            self.assertEqual(mb['overall']['transcript_exact']['count'], 95)
            self.assertIn(bad_id, mb['overall']['mismatch_image_ids'])
            self.assertIn(bad_id, mb['overall']['transcript_mismatch_image_ids'])
            self.assertEqual(mb['per_variant']['low_contrast']['transcript_exact']['count'], 31)
            self.assertEqual(mb['per_variant']['rotated']['transcript_exact']['count'], 32)
            self.assertEqual(mb['per_variant']['light_noise']['transcript_exact']['count'], 32)

    def test_audit_hook_no_ground_truth_and_no_socket_connect(self) -> None:
        _ensure_audit_hook()

        def _assert_clean_events(events: list[tuple[str, tuple]], label: str) -> None:
            for ev, args in events:
                if ev in ('socket.connect', 'socket.create_connection'):
                    self.fail(f'{label}: unexpected socket event {ev} {args!r}')
                elif ev == 'open' and args:
                    path_str = str(args[0])
                    if 'ground-truth' in path_str or 'ground_truth' in path_str:
                        self.fail(f'{label}: forbidden ground-truth open: {path_str}')

        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab_skeleton(Path(tmp) / 'lab')
            shutil.copytree(self.clean_dir, lab / 'fixtures' / 'images')
            sha_to_text = self._build_sha_to_text(lab)

            def transport(_url, body_bytes, _headers):
                req = json.loads(body_bytes.decode('utf-8'))
                b64 = req['contents'][0]['parts'][1]['inlineData']['data']
                sha = hashlib.sha256(base64.b64decode(b64)).hexdigest()
                return 200, _canned_response(sha_to_text[sha][1])

            s1 = len(_AUDIT_EVENTS)
            render_lay7_images.render_all(
                lab, lab / 'fixtures' / 'images' / 'lay7', seed=render_lay7_images.DEFAULT_SEED
            )
            _assert_clean_events(_AUDIT_EVENTS[s1:], 'lay7_render')

            s2 = len(_AUDIT_EVENTS)
            with contextlib.redirect_stdout(io.StringIO()):
                c2 = render_lay7_images.main(['--lab-root', str(lab), '--check-disk'])
            self.assertEqual(c2, 0)
            _assert_clean_events(_AUDIT_EVENTS[s2:], 'lay7_check_disk')

            s3 = len(_AUDIT_EVENTS)
            with contextlib.redirect_stdout(io.StringIO()):
                c3 = render_fixtures.main(['--lab-root', str(lab), '--check-disk'])
            self.assertEqual(c3, 0)
            _assert_clean_events(_AUDIT_EVENTS[s3:], 'render_fixtures_check_disk')

            s4 = len(_AUDIT_EVENTS)
            with mock.patch.dict(os.environ, {'GEMINI_API_KEY': TEST_PLANTED_KEY}, clear=True):
                with contextlib.redirect_stdout(io.StringIO()):
                    c4 = run_scope_b_ocr.run(
                        lab,
                        out_dir=lab / 'fixtures' / 'images' / 'lay7-audit',
                        transport=transport,
                        image_set='lay7',
                    )
            self.assertEqual(c4, 0)
            _assert_clean_events(_AUDIT_EVENTS[s4:], 'lay7_runner')


    def test_damaged_ledger_stops_cleanly_clean_and_lay7(self) -> None:
        for image_set, result_name in (
            ('clean', 'scope-b-result.json'),
            ('lay7', 'lay7-result.json'),
        ):
            for label, payload in (
                ('malformed', b'{not valid json\n'),
                ('truncated_no_lf', b'{"event": "call", "estimated_usd": '),
            ):
                with self.subTest(image_set=image_set, ledger_case=label):
                    calls = 0

                    def transport(_url, _body_bytes, _headers):
                        nonlocal calls
                        calls += 1
                        return 200, _canned_response('never')

                    with tempfile.TemporaryDirectory() as tmp:
                        lab = self._make_lab(Path(tmp) / 'lab')
                        out_dir = lab / 'fixtures' / 'images' / f'damaged-{image_set}-{label}'
                        out_dir.mkdir(parents=True, exist_ok=True)
                        ledger = out_dir / 'ledger.jsonl'
                        ledger.write_bytes(payload)
                        stdout_buf = io.StringIO()
                        stderr_buf = io.StringIO()
                        with mock.patch.dict(os.environ, {'GEMINI_API_KEY': TEST_PLANTED_KEY}, clear=True):
                            with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
                                code = run_scope_b_ocr.run(
                                    lab,
                                    out_dir=out_dir,
                                    ledger=ledger,
                                    transport=transport,
                                    image_set=image_set,
                                )
                        self.assertEqual(code, 3, stderr_buf.getvalue())
                        self.assertEqual(calls, 0)
                        res_text = (out_dir / result_name).read_text(encoding='utf-8')
                        self.assertNotIn(TEST_PLANTED_KEY, res_text)
                        self.assertNotIn(TEST_PLANTED_KEY, stdout_buf.getvalue())
                        self.assertNotIn(TEST_PLANTED_KEY, stderr_buf.getvalue())
                        res = json.loads(res_text)
                        self.assertEqual(res['stopped']['reason'], 'ledger_damaged')
                        summary = res['summary'] if image_set == 'lay7' else res['ledger']['summary']
                        self.assertTrue(summary.get('ledger_damaged'))
                        self.assertEqual(summary['calls'], 0)
                        last_line = ledger.read_text(encoding='utf-8', errors='replace').splitlines()[-1]
                        self.assertEqual(json.loads(last_line)['event'], 'ledger_damaged')

    def test_lay7_stops_on_model_mismatch_and_billing_error(self) -> None:
        cases = (
            ('model_mismatch', lambda: (200, _canned_response('ok', model_version='gemini-other'))),
            ('billing_error', lambda: (402, {'error': {'message': 'payment required'}})),
        )
        for reason, respond in cases:
            with self.subTest(reason=reason):
                calls = 0

                def transport(_url, _body_bytes, _headers):
                    nonlocal calls
                    calls += 1
                    return respond()

                with tempfile.TemporaryDirectory() as tmp:
                    lab = self._make_lab(Path(tmp) / 'lab')
                    out_dir = lab / 'fixtures' / 'images' / f'lay7-{reason}'
                    with mock.patch.dict(os.environ, {'GEMINI_API_KEY': TEST_PLANTED_KEY}, clear=True):
                        with contextlib.redirect_stdout(io.StringIO()):
                            code = run_scope_b_ocr.run(
                                lab,
                                out_dir=out_dir,
                                transport=transport,
                                image_set='lay7',
                            )
                    self.assertEqual(code, 3)
                    self.assertEqual(calls, 1)
                    res = json.loads((out_dir / 'lay7-result.json').read_text(encoding='utf-8'))
                    self.assertEqual(res['stopped']['reason'], reason)
                    self.assertEqual(len(res['items']), 1)

    def test_lay7_partial_missing_no_overwrite_guard(self) -> None:
        calls = 0

        def transport(_url, _body_bytes, _headers):
            nonlocal calls
            calls += 1
            return 200, _canned_response('never')

        with tempfile.TemporaryDirectory() as tmp:
            lab = self._make_lab(Path(tmp) / 'lab')
            lay7_dir = lab / 'fixtures' / 'images' / 'lay7'
            missing_png = lay7_dir / 'INV-001__rotated.png'
            modified_png = lay7_dir / 'INV-005__low_contrast.png'
            missing_png.unlink()
            _flip_middle_byte(modified_png)
            modified_bytes = modified_png.read_bytes()

            err = io.StringIO()
            with mock.patch.dict(os.environ, {'GEMINI_API_KEY': TEST_PLANTED_KEY}, clear=True):
                with contextlib.redirect_stderr(err):
                    code = run_scope_b_ocr.run(
                        lab,
                        out_dir=lab / 'fixtures' / 'images' / 'lay7-partial',
                        transport=transport,
                        image_set='lay7',
                    )
            self.assertEqual(code, 2, err.getvalue())
            self.assertEqual(calls, 0)
            self.assertTrue(missing_png.is_file(), 'missing PNG should have been rendered')
            self.assertEqual(modified_png.read_bytes(), modified_bytes, 'modified PNG must not be overwritten')
            self.assertIn('INV-005__low_contrast', err.getvalue())

    def test_lay7_rejects_unsafe_out_dir_and_ledger_paths(self) -> None:
        calls = 0

        def transport(_url, _body_bytes, _headers):
            nonlocal calls
            calls += 1
            return 200, _canned_response('never')

        with tempfile.TemporaryDirectory() as tmp:
            lab = self._make_lab(Path(tmp) / 'lab')
            safe_out = lab / 'fixtures' / 'images' / 'lay7-safe'
            unsafe_out = lab / 'outputs' / 'lay7-unsafe'
            unsafe_ledger = lab / 'outputs' / 'ledger.jsonl'
            with mock.patch.dict(os.environ, {'GEMINI_API_KEY': TEST_PLANTED_KEY}, clear=True):
                err1 = io.StringIO()
                with contextlib.redirect_stderr(err1):
                    c1 = run_scope_b_ocr.run(
                        lab, out_dir=unsafe_out, transport=transport, image_set='lay7'
                    )
                self.assertEqual(c1, 2)
                self.assertIn('refusing --out-dir', err1.getvalue())
                self.assertFalse(unsafe_out.exists())

                err2 = io.StringIO()
                with contextlib.redirect_stderr(err2):
                    c2 = run_scope_b_ocr.run(
                        lab,
                        out_dir=safe_out,
                        ledger=unsafe_ledger,
                        transport=transport,
                        image_set='lay7',
                    )
                self.assertEqual(c2, 2)
                self.assertIn('refusing --ledger', err2.getvalue())
                self.assertFalse(unsafe_ledger.exists())
            self.assertEqual(calls, 0)

    def test_lay7_manifest_and_symlink_and_extra_compare_guards(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = self._make_lab(Path(tmp) / 'lab')
            manifest_path = lab / 'fixtures' / 'lay7-manifest.json'
            orig_manifest = json.loads(manifest_path.read_text(encoding='utf-8'))

            # bool seed rejected
            bad_seed = dict(orig_manifest, seed=True)
            manifest_path.write_text(json.dumps(bad_seed), encoding='utf-8')
            _m, _s, err = run_scope_b_ocr._load_lay7_manifest(lab)
            self.assertIsNotNone(err)
            self.assertIn('invalid seed', err)

            # duplicate image_id rejected
            dup_images = list(orig_manifest['images'])
            dup_images[1] = dict(dup_images[0])
            manifest_path.write_text(json.dumps(dict(orig_manifest, images=dup_images)), encoding='utf-8')
            _m, _s, err = run_scope_b_ocr._load_lay7_manifest(lab)
            self.assertIsNotNone(err)
            self.assertIn('duplicate image_id', err)

            # restore valid manifest and test symlink rejection
            manifest_path.write_text(json.dumps(orig_manifest), encoding='utf-8')
            target_png = lab / 'fixtures' / 'images' / 'lay7' / 'INV-001__rotated.png'
            real_copy = Path(tmp) / 'real.png'
            real_copy.write_bytes(target_png.read_bytes())
            target_png.unlink()
            target_png.symlink_to(real_copy)
            _v, img_err = run_scope_b_ocr._ensure_and_verify_lay7_images(lab, orig_manifest)
            self.assertIsNotNone(img_err)
            self.assertIn('symlink', img_err)

            # compare_lay7_images rejects unexpected extra item
            run_dir = lab / 'fixtures' / 'images' / 'lay7-extra'
            run_dir.mkdir(parents=True, exist_ok=True)
            items = [
                {'image_id': e['image_id'], 'image_sha256': e['image_sha256']}
                for e in orig_manifest['images']
            ]
            items.append({'image_id': 'INV-999__extra', 'image_sha256': '0' * 64})
            (run_dir / 'lay7-result.json').write_text(
                json.dumps({'image_set': 'lay7', 'items': items}), encoding='utf-8'
            )
            (run_dir / 'ledger.jsonl').write_text('', encoding='utf-8')
            with self.assertRaises(compare_lay7_images.InputError) as ctx:
                compare_lay7_images.compare(lab, run_dir, run_dir / 'ledger.jsonl')
            self.assertIn('extra', str(ctx.exception))

if __name__ == '__main__':
    unittest.main()
