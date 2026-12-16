"""Tests for candidates/run_wp2b.py (WP-2b; DEV-34 ruling 1).

The required parity test: on the committed 151 WP-2 chunks, line-range gold
equals sha256 gold for all 76 scored questions (46 seen, 30 fresh). The rest
use synthetic fixtures. No model, no network, no scoring of the real store.
"""
import argparse
import json
import os
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parents[2]
_CANDIDATES_DIR = _LAB_DIR / "candidates"
if str(_CANDIDATES_DIR) not in sys.path:
    sys.path.insert(0, str(_CANDIDATES_DIR))

import run_wp2b  # noqa: E402

SRC = "lab-01-document-assistant/tests/corpus/pg43-chapters-1-5.txt"


def unit(uid, start, end, source=SRC):
    return {"id": uid, "source": source, "line_start": start, "line_end": end}


def gold(start, end, text="x", file=SRC):
    return {"file": file, "line_start": start, "line_end": end, "text": text}


class ParityTests(unittest.TestCase):
    def test_line_range_gold_equals_sha256_gold_on_151_chunks_for_76_questions(self):
        chunks = run_wp2b.read_jsonl(run_wp2b.WP2_CHUNKS)
        self.assertEqual(len(chunks), 151)
        items = run_wp2b.load_questions(str(_LAB_DIR))
        self.assertEqual(len(items), 76)
        self.assertEqual(sum(1 for i in items if i["set"] == "seen"), 46)
        self.assertEqual(sum(1 for i in items if i["set"] == "fresh"), 30)
        for item in items:
            with self.subTest(question=item["id"]):
                by_range = run_wp2b.line_range_gold(chunks, item["gold"])
                by_hash = run_wp2b.sha256_gold(chunks, item["gold"])
                self.assertEqual(len(by_range), 1)
                self.assertEqual(by_range, by_hash)
        self.assertEqual(run_wp2b.parity_problems(chunks, items), [])

    def test_parity_command_exit_zero(self):
        self.assertEqual(run_wp2b.cmd_parity(argparse.Namespace()), 0)


class LineRangeTests(unittest.TestCase):
    def test_merged_unit_contains_member_gold(self):
        units = [unit("u1", 1, 10), unit("u2", 12, 30)]
        self.assertEqual(run_wp2b.line_range_gold(units, gold(14, 16)), ["u2"])
        self.assertEqual(run_wp2b.line_range_gold(units, gold(12, 30)), ["u2"])

    def test_partial_overlap_and_other_file_do_not_match(self):
        units = [unit("u1", 1, 10), unit("u2", 12, 30, source="other.txt")]
        self.assertEqual(run_wp2b.line_range_gold(units, gold(9, 12)), [])
        self.assertEqual(run_wp2b.line_range_gold(units, gold(14, 16)), [])

    def test_gold_map_refuses_zero_or_many(self):
        items = [{"id": "X", "gold": gold(5, 6)}]
        with self.assertRaises(run_wp2b.DriverError):
            run_wp2b.gold_map([unit("u1", 10, 20)], items)
        with self.assertRaises(run_wp2b.DriverError):
            run_wp2b.gold_map([unit("u1", 1, 20), unit("u2", 4, 8)], items)
        self.assertEqual(run_wp2b.gold_map([unit("u1", 1, 20)], items), {"X": "u1"})

    def test_sha256_gold_matches_text_hash(self):
        import hashlib
        chunks = [{"id": "c1", "text_sha256": hashlib.sha256(b"abc").hexdigest()}, {"id": "c2", "text_sha256": "0"}]
        self.assertEqual(run_wp2b.sha256_gold(chunks, gold(1, 1, text="abc")), ["c1"])


class FakeRetriever:
    def __init__(self, rankings):
        self.rankings = rankings

    def retrieve(self, question, k=4):
        return [
            {"rank": n + 1, "id": uid, "score": 1.0 / (n + 1), "own_score": 0.5}
            for n, uid in enumerate(self.rankings[question][:k])
        ]


class ScoringTests(unittest.TestCase):
    def test_rank_rows_hit_rank_display_and_words(self):
        items = [
            {"id": "F01", "set": "fresh", "question": "q1", "gold": gold(1, 2)},
            {"id": "F02", "set": "fresh", "question": "q2", "gold": gold(3, 4)},
            {"id": "F03", "set": "fresh", "question": "q3", "gold": gold(5, 6)},
        ]
        order = ["a", "b", "c", "d", "e", "f"]
        retriever = FakeRetriever({"q1": order, "q2": ["e", "a", "b", "c", "d", "f"], "q3": order})
        golds = {"F01": "c", "F02": "e", "F03": "f"}
        words = {"a": 10, "b": 20, "c": 30, "d": 40, "e": 50, "f": 60}
        rows = run_wp2b.rank_rows(retriever, items, golds, words)
        self.assertEqual([r["gold_rank"] for r in rows], [3, 1, None])
        self.assertEqual([r["gold_rank_display"] for r in rows], [3, 1, 6])
        self.assertEqual([r["hit"] for r in rows], [True, True, False])
        self.assertEqual(rows[0]["words_top4"], 100)
        self.assertEqual(rows[1]["words_top4"], 110)
        t = run_wp2b.tally(rows, ["F01", "F02", "F03"])
        mrr = (Fraction(1, 3) + 1) / 3
        self.assertEqual(t["hits"], 2)
        self.assertEqual(t["mrr_fraction"], f"{mrr.numerator}/{mrr.denominator}")
        self.assertEqual(t["mean_words_top4"], run_wp2b.round9((100 + 110 + 100) / 3))

    def test_set_members(self):
        items = [{"id": i, "set": "seen"} for i in ("Q01", "H01", "H02")] + [{"id": "F01", "set": "fresh"}]
        m = run_wp2b.set_members(items)
        self.assertEqual(m["seen46"], ["Q01", "H01", "H02"])
        self.assertEqual(m["heldout30"], ["H01", "H02"])
        self.assertEqual(m["q16"], ["Q01"])
        self.assertEqual(m["fresh30"], ["F01"])

    def test_wp2_budget_uses_151_chunks(self):
        items = run_wp2b.load_questions(str(_LAB_DIR))
        budget = run_wp2b.wp2_budget(items)
        self.assertEqual(budget["n_units"], 151)
        self.assertEqual(budget["chance_rate_4_over_n"], "4/151")
        self.assertEqual(budget["sets"]["seen46"]["hits"], 35)
        self.assertEqual(budget["sets"]["fresh30"]["hits"], 19)
        self.assertEqual(budget["sets"]["heldout30"]["hits"], 23)


class Session:
    def __init__(self, intra=1, inter=1, providers=("CPUExecutionProvider",)):
        self.intra, self.inter, self.providers = intra, inter, list(providers)

    def run(self, names, feeds):
        return None

    def get_session_options(self):
        return argparse.Namespace(intra_op_num_threads=self.intra, inter_op_num_threads=self.inter)

    def get_providers(self):
        return self.providers


class Tensor:
    def __init__(self, shape):
        self.shape = shape


class RunPinTests(unittest.TestCase):
    def test_readback_from_feed_and_options(self):
        s = run_wp2b.RecordingSession(Session())
        s.run(None, {"input_ids": Tensor((1, 7))})
        info = run_wp2b.runtime_readback(s)
        self.assertEqual((info["batch_size"], info["intra_op_num_threads"], info["inter_op_num_threads"]), (1, 1, 1))

    def test_readback_refuses_violations(self):
        for session, shape in ((Session(), (2, 7)), (Session(intra=2), (1, 7)), (Session(providers=("X",)), (1, 3))):
            s = run_wp2b.RecordingSession(session)
            s.run(None, {"input_ids": Tensor(shape)})
            with self.assertRaises(run_wp2b.DriverError):
                run_wp2b.runtime_readback(s)
        with self.assertRaises(run_wp2b.DriverError):
            run_wp2b.runtime_readback(run_wp2b.RecordingSession(Session()))


class GuardTests(unittest.TestCase):
    def test_score_refuses_non_empty_output_before_any_model_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "score"))
            with open(os.path.join(tmp, "score", "started.json"), "w") as handle:
                handle.write("{}")
            args = argparse.Namespace(model_dir="/nonexistent", out=tmp)
            with self.assertRaises(run_wp2b.DriverError):
                run_wp2b.cmd_score(args)

    def test_rechunk_refuses_existing_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "rechunk-run-log.json"), "w") as handle:
                handle.write("{}")
            with self.assertRaises(run_wp2b.DriverError):
                run_wp2b.cmd_rechunk(argparse.Namespace(model_dir="/nonexistent", out=tmp))

    def test_git_head_needs_no_child_process(self):
        head = run_wp2b.git_head()
        self.assertTrue(head is None or len(head) == 40)

    def test_round9(self):
        self.assertEqual(run_wp2b.round9(0.1234567891234), 0.123456789)


class FakeEmbedder:
    """Deterministic stand-in for LocalOnnxEmbedder (no model)."""

    def __init__(self):
        self._session = Session()

    def info(self):
        return {"model_id": "fake", "revision": "0", "dim": 8, "max_tokens": 100000,
                "pooling": "mean", "normalized": True, "weights_sha256": "0" * 64,
                "tokenizer_sha256": "1" * 64}

    def count_tokens(self, text):
        return len(text.split()) + 2

    def embed(self, text):
        import hashlib
        self._session.run(None, {"input_ids": Tensor((1, self.count_tokens(text)))})
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        vector = [(b - 127.5) / 127.5 for b in digest[:8]]
        norm = sum(x * x for x in vector) ** 0.5
        return [x / norm for x in vector]


def _load(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


class EndToEndSmokeTests(unittest.TestCase):
    """rechunk, score and check end to end with a fake embedder, in a temp dir."""

    def test_rechunk_score_check_with_fake_embedder(self):
        import contextlib
        import io
        from unittest import mock

        def fake_recorded(_path):
            emb = FakeEmbedder()
            return {i["question"]: [run_wp2b.round9(x) for x in emb.embed(i["question"])]
                    for i in run_wp2b.load_questions(str(_LAB_DIR))}

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(run_wp2b, "make_embedder", lambda _d: FakeEmbedder()), \
                mock.patch.object(run_wp2b, "recorded_vectors", fake_recorded), \
                contextlib.redirect_stdout(io.StringIO()):
            args = argparse.Namespace(model_dir="/fake", out=tmp)
            self.assertEqual(run_wp2b.cmd_rechunk(args), 0)
            log = _load(os.path.join(tmp, "rechunk-run-log.json"))
            self.assertEqual(log["status"], "RAN")
            self.assertEqual(len(log["gold_units"]), 76)
            self.assertTrue(log["blank_line_join_equal"])
            self.assertEqual(run_wp2b.cmd_score(args), 0)
            score_log = _load(os.path.join(tmp, "score", "run-log.json"))
            self.assertEqual(score_log["status"], "RAN")
            self.assertEqual(score_log["runtime"]["batch_size"], 1)
            self.assertEqual(score_log["runtime"]["session_run_calls"], 76)
            self.assertGreater(score_log["peak_rss_bytes"], 0)
            self.assertEqual(run_wp2b.cmd_check(argparse.Namespace(out=tmp)), 0)
            results = _load(os.path.join(tmp, "score", "results.json"))
            self.assertEqual(len(results["questions"]), 76)
            self.assertEqual(results["tallies"]["seen46"]["n"], 46)
            with self.assertRaises(run_wp2b.DriverError):
                run_wp2b.cmd_score(args)


if __name__ == "__main__":
    unittest.main()
