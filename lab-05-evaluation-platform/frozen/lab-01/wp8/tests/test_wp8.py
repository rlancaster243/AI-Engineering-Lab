"""WP-8 unit tests (stdlib unittest; pure logic on fixtures; no model, no network, no benchmark data)."""
import importlib.util
import os
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
WP8 = os.path.dirname(HERE)
sys.path.insert(0, WP8)
sys.path.insert(0, os.path.join(os.path.dirname(WP8), "wp7"))
import scale_harness  # noqa: E402,F401  (keeps eval/harness.py as 'harness')
import check_pr_size  # noqa: E402
import rerank as R  # noqa: E402
import variants as V  # noqa: E402

_spec = importlib.util.spec_from_file_location("wp8_harness", os.path.join(WP8, "harness.py"))
H = importlib.util.module_from_spec(_spec)
sys.modules["wp8_harness"] = H
_spec.loader.exec_module(H)
_spec2 = importlib.util.spec_from_file_location("wp8_canfail", os.path.join(WP8, "canfail_suite.py"))
CF = importlib.util.module_from_spec(_spec2)
sys.modules["wp8_canfail"] = CF
_spec2.loader.exec_module(CF)


class DecisionRule(unittest.TestCase):
    def test_cases(self):
        for counts, label, change in CF.C11_CASES:
            d = H.decide(*counts)
            self.assertEqual((d["label"], d["chosen_change"]), (label, change), counts)

    def test_all_zero_is_stats(self):
        self.assertEqual(H.decide(0, 0, 0)["chosen_change"], "H-S")

    def test_swapped_order_changes_a_case(self):
        self.assertNotEqual(H.decide(6, 6, 0)["chosen_change"], H.decide(6, 6, 0, tie_order=("GAP", "DIL", "STATS"))["chosen_change"])


class TieBreak(unittest.TestCase):
    pool = [f"c{n:02d}" for n in range(1, 6)]

    def test_negative_logits_numeric(self):
        out = R.rerank_ids(self.pool, [-3.2, -0.5, -10.0, -1.2345671, -1.2345674])
        self.assertEqual(out, ["c02", "c04", "c05", "c01", "c03"])

    def test_rounded_key_is_float(self):
        self.assertIsInstance(R.rounded_key(-1.2345671), float)
        self.assertEqual(R.rounded_key(-1.2345671), R.rounded_key(-1.2345674))

    def test_id_breaks_final_tie_only_after_rank(self):
        self.assertEqual(R.default_key(1.0, 3, "a"), (-1.0, 3, "a"))

    def test_below_pool_unchanged(self):
        ids = [f"c{n:02d}" for n in range(1, 31)]
        out = R.rerank_ids(ids, [float(n) for n in range(20)])
        self.assertEqual(out[20:], ids[20:])
        self.assertEqual(sorted(out[:20]), sorted(ids[:20]))

    def test_pool_size_mismatch(self):
        with self.assertRaises(R.RerankError):
            R.rerank_ids(self.pool, [1.0])

    def test_off_identity_and_bad_mode(self):
        self.assertEqual(R.rerank("off", self.pool, {}, "q", None)[0], self.pool)
        with self.assertRaises(R.RerankError):
            R.rerank("maybe", self.pool, {}, "q", None)

    def test_digest_detects_noise(self):
        a = [[0.5, 1.0]]
        self.assertEqual(R.logits_digest(a), R.logits_digest([[0.5, 1.0]]))
        self.assertNotEqual(R.logits_digest(a), R.logits_digest([[0.5, 1.000001]]))


class Classes(unittest.TestCase):
    def test_gain_harm_precedence(self):
        self.assertEqual(H.classify(0.08, 0.02, 0.14, 0.01, 0.15, 10)["class"], "GAIN")
        self.assertEqual(H.classify(-0.08, -0.14, -0.02, -0.15, -0.01, 10)["class"], "HARM")

    def test_small_d_is_cant_tell(self):
        r = H.classify(5 / 76, 0.013, 0.13, 0.002, 0.13, 5)
        self.assertEqual((r["class"], r["cant_tell"]), ("POSSIBLE GAIN", True))

    def test_null_and_equivalence_margin(self):
        r = H.classify(0.0, -0.04, 0.04, -0.05, 0.05, 8)
        self.assertEqual((r["class"], r["cant_tell"], r["equivalence_words_allowed"]), ("NO DELTA", True, True))
        self.assertFalse(H.classify(0.0, -0.06, 0.04, -0.06, 0.05, 8)["equivalence_words_allowed"])

    def test_verdict_rows(self):
        self.assertEqual([H.verdict_row(x) for x in (57, 56, 54, 53, 41, 40)], ["A:>=57", "B:54-56", "B:54-56", "C:41-53", "C:41-53", "D:<=40"])

    def test_best_arm_tiebreak(self):
        arms = [{"name": "1+2", "hits": 50, "lost": 1}, {"name": "2-alone", "hits": 50, "lost": 1}, {"name": "1-alone", "hits": 50, "lost": 2}]
        self.assertEqual(H.best_arm(arms)["name"], "2-alone")

    def test_status(self):
        g = lambda r, d: {"gold_rank": r, "gold_rank_display": d}  # noqa: E731
        self.assertEqual(H.status_of(g(None, 7), g(2, 2)), "GAINED")
        self.assertEqual(H.status_of(g(2, 2), g(None, 9)), "LOST")
        self.assertEqual(H.status_of(g(3, 3), g(1, 1)), "UP")
        self.assertEqual(H.status_of(g(None, 9), g(None, 6)), "DISPLAY-UP")
        self.assertEqual(H.status_of(g(None, None), g(None, None)), "SAME")


class SizeChecker(unittest.TestCase):
    def test_numstat(self):
        self.assertEqual(check_pr_size.numstat_added("3\t1\ta\n-\t-\tbin\n10\t0\tb\n"), 13)

    def test_scratch_repo(self):
        with tempfile.TemporaryDirectory() as d:
            g = lambda *a: subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True, text=True, check=True)  # noqa: E731
            g("init", "-q", "-b", "main")
            with open(os.path.join(d, "a"), "w") as f:
                f.write("x\n")
            g("add", "-A")
            g("commit", "-q", "-m", "b")
            g("update-ref", "refs/remotes/origin/main", "HEAD")
            self.assertTrue(check_pr_size.check(d, "origin/main")["ok"])
            with open(os.path.join(d, "big"), "wb") as f:
                f.write(b"x" * 210000)
            self.assertFalse(check_pr_size.check(d, "origin/main")["ok"])


class Switches(unittest.TestCase):
    def setUp(self):
        self.recs, self.small, self.qs, self.cos = CF.fixture()
        self.eng = V.Engine(self.recs, self.small)
        self.dense = CF.StubDense(self.recs, self.cos)

    def rank(self, change, sab=None):
        return [CF.ids20(self.eng.hybrid_rows(change, q, self.dense._raw_cosines(q), sab)) for q in self.qs]

    def test_none_equals_rrf(self):
        c = V.fusion.RrfRetriever(self.dense, V.lexical.Bm25Retriever(self.recs))
        n = V.HybridRetriever(self.eng, self.dense, "none")
        for q in self.qs:
            self.assertEqual(n.retrieve(q, 20), c.retrieve(q, 20))
        self.assertEqual([[r["id"] for r in c.retrieve(q, 20)] for q in self.qs], self.rank("none"))

    def test_each_change_differs_and_sabotage_equals_none(self):
        base = self.rank("none")
        for ch, sab in (("H-S", "global_stats"), ("H-D", "ignore_L"), ("H-G", "ignore_constant")):
            self.assertNotEqual(self.rank(ch), base, ch)
            self.assertEqual(self.rank(ch, sab), base, ch)

    def test_bad_change(self):
        with self.assertRaises(ValueError):
            V.HybridRetriever(self.eng, self.dense, "H-X")

    def test_frozen_stats_equal_small_store_bm25(self):
        eng = V.Engine(self.small, self.small)
        bm = V.lexical.Bm25Retriever(self.small)
        for q in self.qs:
            self.assertEqual(eng.bm25_frozen(q), bm.raw_scores(q))

    def test_arms_restrictions(self):
        for q in self.qs[:10]:
            a = self.eng.arm_rankings(q, self.dense._raw_cosines(q))
            self.assertLessEqual(set(a["A5"]), self.eng.orig)
            self.assertLessEqual(set(a["A5g"]), self.eng.orig)
            self.assertEqual(len(a["A1"]), len(self.recs))

    def test_rerank_stub_switch(self):
        ids = [r["id"] for r in self.recs[:20]]
        texts = {i: i for i in ids}
        on, _ = R.rerank("on", ids, texts, "q", R.list_scorer([float(n) for n in range(20)]))
        self.assertEqual(on, ids[::-1])
        self.assertEqual(R.rerank("off", ids, texts, "q", None)[0], ids)


class ModelGated(unittest.TestCase):
    """3.4 smoke check: graph inputs, output shape [1,1], 5-pair synthetic repeatability (nothing from the benchmark)."""

    PAIRS = [("what is the capital of france", "Paris is the capital and largest city of France."),
             ("what is the capital of france", "Bananas are rich in potassium."),
             ("how do plants make food", "Photosynthesis converts light, water and carbon dioxide into sugar."),
             ("how do plants make food", "The stock market closed lower on Tuesday."),
             ("who wrote hamlet", "Hamlet is a tragedy written by William Shakespeare.")]

    def test_onnx_scorer(self):
        if not os.path.isfile(os.path.join(R.MODEL_DIR, "onnx", "model.onnx")):
            self.skipTest("SKIPPED: model absent")
        try:
            import numpy, onnxruntime, tokenizers  # noqa: F401,E401
        except ImportError as exc:  # the stdlib-only pytest venv: a different condition from "model absent"
            self.skipTest(f"SKIPPED: runtime absent ({exc.name}); run with /workspace/wenv/bin/python")
        sc = R.OnnxCrossEncoder(require_pins=False)  # also checks the model sha256 and the three input names
        self.assertEqual(sorted(sc.input_names), ["attention_mask", "input_ids", "token_type_ids"])
        first = [sc.score(q, t) for q, t in self.PAIRS]  # score() raises on an output shape other than (1, 1)
        second = [sc.score(q, t) for q, t in self.PAIRS]
        self.assertEqual([struct.pack(">f", x) for x in first], [struct.pack(">f", x) for x in second])
        self.assertGreater(first[0], first[1])
        self.assertEqual(sc.truncated, 0)


if __name__ == "__main__":
    unittest.main()
