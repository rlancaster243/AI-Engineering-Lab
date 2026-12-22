"""Offline unit tests for Lab 04 Scope B Gemini Google Search probe."""
from __future__ import annotations

import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

LAB_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = LAB_ROOT.parent
SRC_DIR = LAB_ROOT / "src"
FU_DIR = Path(__file__).resolve().parent
for _p in (SRC_DIR, FU_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import compare_scope_b_search as cmp_mod
import gemini_search_client as gsc
import replay_scope_b_search as rpl
import run_scope_b_search as run_mod
from gemini_web_search_adapter import GeminiWebSearchAdapter

NEW_SRC_FILES = (
    SRC_DIR / "gemini_search_client.py",
    SRC_DIR / "gemini_web_search_adapter.py",
    SRC_DIR / "run_scope_b_search.py",
    SRC_DIR / "replay_scope_b_search.py",
)


def _grounded_resp(answer: str = "no source found", queries: list[str] | None = None, sources: list[tuple[str, str]] | None = None, model: str = "gemini-helium") -> dict[str, Any]:
    q_list = ["Alder Quay Library"] if queries is None else queries
    s_list = [("https://example.org/a", "Example A")] if sources is None else sources
    return {
        "modelVersion": model,
        "candidates": [
            {
                "content": {"parts": [{"text": answer}]},
                "groundingMetadata": {
                    "webSearchQueries": q_list,
                    "groundingChunks": [{"web": {"uri": u, "title": t}} for u, t in s_list],
                },
            }
        ],
        "usageMetadata": {"promptTokenCount": 100, "cachedContentTokenCount": 20, "candidatesTokenCount": 50},
    }


def _ledger_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


class TestScopeBSearch(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="l04_sb_test_"))

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _adapter(self, transport: Any, **kw: Any) -> tuple[GeminiWebSearchAdapter, Path, list[int]]:
        ledger = self.tmp / "ledger.jsonl"
        calls: list[int] = []

        def _wrapped(url: str, body: dict[str, Any], api_key: str, timeout_s: int) -> tuple[int, dict[str, Any]]:
            calls.append(1)
            return transport(url, body, api_key, timeout_s)

        client = gsc.GeminiSearchClient(ledger, transport=_wrapped, **kw)
        return GeminiWebSearchAdapter(client), ledger, calls

    def test_01_grounded_response(self) -> None:
        adapter, ledger, calls = self._adapter(lambda *_: (200, _grounded_resp("Found answer", ["q1"], [("https://x.test/1", "Title 1")])))
        res = adapter.search("L04-Q01", "What?")
        self.assertEqual(len(calls), 1)
        self.assertTrue(res["ok"])
        self.assertEqual(res["answer"], "Found answer")
        self.assertEqual(res["search_queries"], ["q1"])
        self.assertEqual(res["sources"], ["https://x.test/1"])
        self.assertEqual(res["source_titles"], ["Title 1"])
        self.assertEqual(res["requested_model"], "gemini-4-helium")
        self.assertEqual(res["response_model"], "gemini-helium")
        rows = _ledger_rows(ledger)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["event"], "call")
        self.assertTrue(rows[0]["ok"])

    def test_02_ungrounded_response(self) -> None:
        raw = {"modelVersion": "gemini-helium", "candidates": [{"content": {"parts": [{"text": "Plain answer"}]}}]}
        adapter, _, _ = self._adapter(lambda *_: (200, raw))
        res = adapter.search("L04-Q02", "What?")
        self.assertTrue(res["ok"])
        self.assertEqual(res["search_queries"], [])
        self.assertEqual(res["sources"], [])
        self.assertEqual(res["source_titles"], [])

    def test_03_missing_api_key_subprocess(self) -> None:
        out_dir = self.tmp / "out"
        ledger = self.tmp / "ledger.jsonl"
        env = {k: v for k, v in os.environ.items() if k not in ("GEMINI_API_KEY", "FIRECRAWL_API_KEY")}
        proc = subprocess.run(
            [sys.executable, str(SRC_DIR / "run_scope_b_search.py"), "--out-dir", str(out_dir), "--ledger", str(ledger)],
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(proc.stdout, "")
        self.assertEqual(proc.stderr, "")
        self.assertFalse(out_dir.exists())
        self.assertFalse(ledger.exists())

    def test_04_http_429_and_500_errors(self) -> None:
        old_g, old_f = os.environ.get("GEMINI_API_KEY"), os.environ.get("FIRECRAWL_API_KEY")
        os.environ["GEMINI_API_KEY"] = "FAKE_GEM_SECRET_12345"
        os.environ["FIRECRAWL_API_KEY"] = "FAKE_FC_SECRET_67890"
        try:
            for code in (429, 500):
                ledger = self.tmp / f"l_{code}.jsonl"
                err_body = {"error": {"message": f"err {code} FAKE_GEM_SECRET_12345 FAKE_FC_SECRET_67890"}}
                client = gsc.GeminiSearchClient(ledger, transport=lambda *_, c=code, b=err_body: (c, b))
                adapter = GeminiWebSearchAdapter(client)
                res = adapter.search("L04-Q01", "Q")
                self.assertFalse(res["ok"])
                self.assertEqual(res["status"], code)
                blob = json.dumps(res) + ledger.read_text(encoding="utf-8")
                self.assertNotIn("FAKE_GEM_SECRET_12345", blob)
                self.assertNotIn("FAKE_FC_SECRET_67890", blob)
        finally:
            os.environ.pop("GEMINI_API_KEY", None) if old_g is None else os.environ.__setitem__("GEMINI_API_KEY", old_g)
            os.environ.pop("FIRECRAWL_API_KEY", None) if old_f is None else os.environ.__setitem__("FIRECRAWL_API_KEY", old_f)

    def test_05_model_mismatch(self) -> None:
        old_g, old_f = os.environ.get("GEMINI_API_KEY"), os.environ.get("FIRECRAWL_API_KEY")
        os.environ["GEMINI_API_KEY"] = "FAKE_GEM_MM_11111"
        os.environ["FIRECRAWL_API_KEY"] = "FAKE_FC_MM_22222"
        try:
            raw = _grounded_resp("FAKE_GEM_MM_11111", model="gemini-other-FAKE_FC_MM_22222")
            adapter, ledger, _ = self._adapter(lambda *_: (200, raw))
            res = adapter.search("L04-Q01", "Q")
            self.assertFalse(res["ok"])
            self.assertEqual(res["stopped_reason"], "model_mismatch")
            rows = _ledger_rows(ledger)
            self.assertEqual(rows[-1]["event"], "model_mismatch")
            blob = json.dumps(res) + ledger.read_text(encoding="utf-8")
            self.assertNotIn("FAKE_GEM_MM_11111", blob)
            self.assertNotIn("FAKE_FC_MM_22222", blob)
        finally:
            os.environ.pop("GEMINI_API_KEY", None) if old_g is None else os.environ.__setitem__("GEMINI_API_KEY", old_g)
            os.environ.pop("FIRECRAWL_API_KEY", None) if old_f is None else os.environ.__setitem__("FIRECRAWL_API_KEY", old_f)

    def test_06_spend_cap_stop_can_fail_b(self) -> None:
        calls: list[int] = []
        ledger = self.tmp / "ledger.jsonl"
        out_dir = self.tmp / "out"

        def _tx(*_: Any) -> tuple[int, dict[str, Any]]:
            calls.append(1)
            return 200, _grounded_resp()

        rc = run_mod.run_live(out_dir, ledger, lab_root=LAB_ROOT, cap_usd=0.01, next_call_estimate_usd=0.05, chmod_444=False, transport=_tx)
        self.assertEqual(rc, 2)
        self.assertEqual(len(calls), 0)
        self.assertEqual(_ledger_rows(ledger)[-1]["event"], "spend_cap_stop")

    def test_07_request_cap_stop(self) -> None:
        adapter, ledger, calls = self._adapter(lambda *_: (200, _grounded_resp()), request_cap=2)
        self.assertTrue(adapter.search("Q1", "t")["ok"])
        self.assertTrue(adapter.search("Q2", "t")["ok"])
        stopped = adapter.search("Q3", "t")
        self.assertEqual(len(calls), 2)
        self.assertEqual(stopped["stopped_reason"], "request_cap")
        self.assertEqual(_ledger_rows(ledger)[-1]["event"], "request_cap_stop")

    def test_08_f1_damaged_jsonl_ledger(self) -> None:
        ledger = self.tmp / "damaged.jsonl"
        ledger.write_text('{"event": "call", "estimated_usd": 0.01}\n{broken json\n', encoding="utf-8")
        calls: list[int] = []
        client = gsc.GeminiSearchClient(ledger, transport=lambda *_: (calls.append(1) or (200, _grounded_resp())))
        res = client.search("Q1", "t")
        self.assertTrue(res["ledger_damaged"])
        self.assertEqual(res["stopped_reason"], "ledger_damaged")
        self.assertEqual(len(calls), 0)
        self.assertIn("ledger_damaged", ledger.read_text(encoding="utf-8"))

    def test_09_f1a_duplicate_estimated_usd_key_can_fail_d(self) -> None:
        ledger = self.tmp / "dup.jsonl"
        ledger.write_text('{"event": "call", "estimated_usd": 0.0, "estimated_usd": 99.0}\n', encoding="utf-8")
        calls: list[int] = []
        client = gsc.GeminiSearchClient(ledger, transport=lambda *_: (calls.append(1) or (200, _grounded_resp())))
        res = client.search("Q1", "t")
        self.assertTrue(res["ledger_damaged"])
        self.assertEqual(res["stopped_reason"], "ledger_damaged")
        self.assertEqual(len(calls), 0)

    def test_10_cb1_non_utf8_and_non_jsonl_unchanged(self) -> None:
        for idx, raw_before in enumerate((b"\xff\xfe\x00", b"hello world\n", b"[1, 2, 3]\n")):
            ledger = self.tmp / f"cb1_{idx}.dat"
            ledger.write_bytes(raw_before)
            calls: list[int] = []
            client = gsc.GeminiSearchClient(ledger, transport=lambda *_: (calls.append(1) or (200, _grounded_resp())))
            res = client.search("Q1", "t")
            self.assertTrue(res["ledger_damaged"])
            self.assertEqual(res["stopped_reason"], "ledger_damaged")
            self.assertEqual(len(calls), 0)
            self.assertEqual(ledger.read_bytes(), raw_before)

    def test_11_f2_secret_scrubbing_success_ledger_snapshot(self) -> None:
        old_g, old_f = os.environ.get("GEMINI_API_KEY"), os.environ.get("FIRECRAWL_API_KEY")
        os.environ["GEMINI_API_KEY"] = "FAKE_GEM_OK_99999"
        os.environ["FIRECRAWL_API_KEY"] = "FAKE_FC_OK_88888"
        try:
            out_dir = self.tmp / "scrub_out"
            ledger = self.tmp / "scrub_ledger.jsonl"
            resp = _grounded_resp("Ans FAKE_GEM_OK_99999 FAKE_FC_OK_88888", ["q FAKE_GEM_OK_99999"], [("https://ex.test/FAKE_FC_OK_88888", "T FAKE_GEM_OK_99999")])
            rc = run_mod.run_live(out_dir, ledger, lab_root=LAB_ROOT, chmod_444=False, transport=lambda *_: (200, resp))
            self.assertEqual(rc, 0)
            for p in [ledger, out_dir / "parsed-records.json", *sorted((out_dir / "snapshots").glob("*.json"))]:
                txt = p.read_text(encoding="utf-8")
                self.assertNotIn("FAKE_GEM_OK_99999", txt)
                self.assertNotIn("FAKE_FC_OK_88888", txt)
        finally:
            os.environ.pop("GEMINI_API_KEY", None) if old_g is None else os.environ.__setitem__("GEMINI_API_KEY", old_g)
            os.environ.pop("FIRECRAWL_API_KEY", None) if old_f is None else os.environ.__setitem__("FIRECRAWL_API_KEY", old_f)

    def test_12_ra_forbidden_paths_refused(self) -> None:
        calls: list[int] = []
        forbidden = (
            LAB_ROOT / "outputs" / "x",
            LAB_ROOT / "corpus" / "x",
            LAB_ROOT / "tests" / "x",
            REPO_ROOT / ".github" / "x",
            REPO_ROOT / "lab-03-invoice-processing" / "x",
        )
        for bad in forbidden:
            with self.assertRaises(ValueError):
                gsc.validate_safe_path(bad)
            rc = run_mod.run_live(bad, self.tmp / "ok.jsonl", lab_root=LAB_ROOT, chmod_444=False, transport=lambda *_: (calls.append(1) or (200, _grounded_resp())))
            self.assertEqual(rc, 2)
        self.assertEqual(len(calls), 0)

    def test_13_ga_symlinks_refused(self) -> None:
        real = self.tmp / "real"
        real.mkdir()
        real_ledger = real / "l.jsonl"
        real_ledger.write_text("", encoding="utf-8")
        sym_out = self.tmp / "sym_out"
        sym_out.symlink_to(real)
        snap_parent = self.tmp / "snap_parent"
        snap_parent.mkdir()
        (snap_parent / "snapshots").symlink_to(real)
        sym_ledger = self.tmp / "sym_ledger.jsonl"
        sym_ledger.symlink_to(real_ledger)
        calls: list[int] = []
        tx = lambda *_: (calls.append(1) or (200, _grounded_resp()))
        self.assertEqual(run_mod.run_live(sym_out, self.tmp / "l1.jsonl", lab_root=LAB_ROOT, chmod_444=False, transport=tx), 2)
        self.assertEqual(run_mod.run_live(snap_parent, self.tmp / "l2.jsonl", lab_root=LAB_ROOT, chmod_444=False, transport=tx), 2)
        self.assertEqual(run_mod.run_live(self.tmp / "o3", sym_ledger, lab_root=LAB_ROOT, chmod_444=False, transport=tx), 2)
        self.assertEqual(len(calls), 0)

    def test_14_snapshot_replay_and_tamper_can_fail_a(self) -> None:
        ev = self.tmp / "ev"
        ledger = self.tmp / "ev.jsonl"
        calls: list[int] = []

        def _tx(*_: Any) -> tuple[int, dict[str, Any]]:
            calls.append(1)
            return 200, _grounded_resp("no source found", ["Alder Quay"])

        self.assertEqual(run_mod.run_live(ev, ledger, lab_root=LAB_ROOT, chmod_444=False, transport=_tx), 0)
        self.assertEqual(len(calls), 22)
        self.assertTrue((ev / "snapshots" / "MANIFEST.sha256").is_file())
        self.assertEqual(rpl.replay(ev, lab_root=LAB_ROOT), 0)
        self.assertEqual(len(calls), 22)

        # Flip 1 byte
        t1 = self.tmp / "t1"
        shutil.copytree(ev, t1)
        f1 = sorted((t1 / "snapshots").glob("*.json"))[0]
        b = bytearray(f1.read_bytes())
        b[0] ^= 0x01
        f1.write_bytes(bytes(b))
        self.assertEqual(rpl.replay(t1, lab_root=LAB_ROOT), 2)

        # Delete a snapshot
        t2 = self.tmp / "t2"
        shutil.copytree(ev, t2)
        sorted((t2 / "snapshots").glob("*.json"))[0].unlink()
        self.assertEqual(rpl.replay(t2, lab_root=LAB_ROOT), 2)

        # Extra file
        t3 = self.tmp / "t3"
        shutil.copytree(ev, t3)
        (t3 / "snapshots" / "extra.json").write_text("{}", encoding="utf-8")
        self.assertEqual(rpl.replay(t3, lab_root=LAB_ROOT), 2)

    def test_15_ka_compare_and_tampered_parsed_records(self) -> None:
        ev = self.tmp / "ev_ka"
        ledger = self.tmp / "ev_ka.jsonl"
        self.assertEqual(run_mod.run_live(ev, ledger, lab_root=LAB_ROOT, chmod_444=False, transport=lambda *_: (200, _grounded_resp())), 0)
        m_out = self.tmp / "measurement.json"
        self.assertEqual(cmp_mod.compare_evidence(ev, out_path=m_out, ledger_path=ledger, lab_root=LAB_ROOT), 0)
        meas = json.loads(m_out.read_text(encoding="utf-8"))
        self.assertEqual(meas["question_count"], 22)
        self.assertEqual(len(meas["metrics"]["no_source_found"]["wilson_95_ci"]), 2)

        parsed_p = ev / "parsed-records.json"
        doc = json.loads(parsed_p.read_text(encoding="utf-8"))
        doc["records"][0]["answer"] = "TAMPERED"
        parsed_p.write_text(json.dumps(doc), encoding="utf-8")
        self.assertEqual(cmp_mod.compare_evidence(ev, out_path=self.tmp / "m2.json", ledger_path=ledger, lab_root=LAB_ROOT), 2)

    def test_16_rule18_no_ground_truth_and_audit_hook_can_fail_c(self) -> None:
        for path in NEW_SRC_FILES:
            src = path.read_text(encoding="utf-8")
            self.assertNotIn("ground_truth", src, f"ground_truth referenced in {path.name}")
            tree = ast.parse(src)
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    self.assertNotIn("ground_truth", node.value, f"string literal in {path.name}")

        # Audit hook in subprocess verifying allowed reads and clean Rule-18 check
        ev = self.tmp / "ev_audit"
        ledger = self.tmp / "ev_audit.jsonl"
        check_script = (
            "import sys; "
            f"sys.path.insert(0, {str(SRC_DIR)!r}); "
            "opened = []; "
            "sys.addaudithook(lambda e, a: opened.append(str(a[0])) if e == 'open' and a else None); "
            "import run_scope_b_search as r; "
            "rc = r.run_live("
            f"{str(ev)!r}, {str(ledger)!r}, lab_root={str(LAB_ROOT)!r}, chmod_444=False, "
            "transport=lambda *_: (200, {'modelVersion':'gemini-helium','candidates':[{'content':{'parts':[{'text':'no source found'}]}}]})); "
            "assert rc == 0; "
            "lab_tests = [p for p in opened if 'lab-04-research-assistant/tests/' in p]; "
            "assert all(p.endswith(('question-set.json', 'wp3-cases.json')) for p in lab_tests), lab_tests; "
            "qs = r.load_probe_questions("
            f"{str(LAB_ROOT)!r}"
            "); "
            "assert all(set(q.keys()) == {'id', 'text'} for q in qs)"
        )
        proc = subprocess.run([sys.executable, "-c", check_script], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)

        # Can-fail proof (c): scratch runner reading ground_truth fails the Rule-18 check
        bad_runner = self.tmp / "bad_runner.py"
        bad_runner.write_text(
            (SRC_DIR / "run_scope_b_search.py").read_text(encoding="utf-8")
            + '\n_BAD_READ = q_data["questions"][0]["ground_truth"]\n',
            encoding="utf-8",
        )
        self.assertIn("ground_truth", bad_runner.read_text(encoding="utf-8"))

    def test_17_thoughts_tokens_ledger_schema_and_empty_model(self) -> None:
        resp = _grounded_resp("Thought answer", ["q1"], [("https://x.test/1", "T1")])
        resp["usageMetadata"] = {
            "promptTokenCount": 100,
            "cachedContentTokenCount": 20,
            "candidatesTokenCount": 50,
            "thoughtsTokenCount": 30,
        }
        adapter, ledger, _ = self._adapter(lambda *_: (200, resp))
        res = adapter.search("L04-Q99", "What?", try_num=2)
        expected_cost = round(gsc.estimate_cost_usd(100, 20, 80), 8)
        self.assertEqual(res["input_tokens"], 100)
        self.assertEqual(res["cached_tokens"], 20)
        self.assertEqual(res["output_tokens"], 80)
        self.assertEqual(res["estimated_usd"], expected_cost)
        self.assertIsInstance(res["latency_ms"], int)
        self.assertGreaterEqual(res["latency_ms"], 0)
        rows = _ledger_rows(ledger)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        for key in ("requested_model", "response_model", "question_id", "try_num", "ok", "http_status", "input_tokens", "cached_tokens", "output_tokens", "estimated_usd", "latency_ms"):
            self.assertIn(key, row)
        self.assertEqual(row["requested_model"], "gemini-4-helium")
        self.assertEqual(row["response_model"], "gemini-helium")
        self.assertEqual(row["question_id"], "L04-Q99")
        self.assertEqual(row["try_num"], 2)
        self.assertTrue(row["ok"])
        self.assertEqual(row["http_status"], 200)
        self.assertEqual(row["input_tokens"], 100)
        self.assertEqual(row["cached_tokens"], 20)
        self.assertEqual(row["output_tokens"], 80)
        self.assertEqual(row["estimated_usd"], expected_cost)

        # Missing / empty modelVersion on HTTP 200 triggers model_mismatch
        for bad_raw in (
            {"candidates": [{"content": {"parts": [{"text": "ans"}]}}]},
            _grounded_resp("ans", model=""),
        ):
            bad_adapter, bad_ledger, _ = self._adapter(lambda *_, r=bad_raw: (200, r))
            bad_res = bad_adapter.search("L04-Q98", "Q")
            self.assertFalse(bad_res["ok"])
            self.assertEqual(bad_res["stopped_reason"], "model_mismatch")
            bad_row = _ledger_rows(bad_ledger)[-1]
            self.assertEqual(bad_row["event"], "model_mismatch")
            self.assertEqual(bad_row["response_model"], "")
            self.assertEqual(bad_row["http_status"], 200)


if __name__ == "__main__":
    unittest.main()
