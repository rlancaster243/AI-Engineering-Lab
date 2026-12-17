"""Unit tests for wp8/run_options.py pure helpers (no model, no benchmark data)."""
import importlib.util
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
WP8 = os.path.dirname(HERE)
sys.path.insert(0, WP8)
sys.path.insert(0, os.path.join(os.path.dirname(WP8), "wp7"))
import scale_harness  # noqa: E402,F401
import rerank as R  # noqa: E402

_spec = importlib.util.spec_from_file_location("wp8_run_options", os.path.join(WP8, "run_options.py"))
RO = importlib.util.module_from_spec(_spec)
sys.modules["wp8_run_options"] = RO
_spec.loader.exec_module(RO)


class Helpers(unittest.TestCase):
    def test_wording_classes(self):
        self.assertIn("+3 hits, can't tell", RO.wording("POSSIBLE GAIN", 3, True))
        self.assertIn("-2 hits", RO.wording("NO GAIN / LOSS", 2, True))
        self.assertTrue(RO.wording("NO DELTA", 0, True).endswith("can't tell"))
        self.assertEqual(RO.wording("HARM", 5, False), "harm distinguishable from 0")

    def test_same_rows_detects_any_difference(self):
        a = [{"id": "Q01", "gold_rank": 1, "gold_rank_display": 1, "gold_full_rank": 1, "top20": ["a", "b"]}]
        b = [dict(a[0], top20=["b", "a"])]
        self.assertTrue(RO.same_rows(a, [dict(a[0])]))
        self.assertFalse(RO.same_rows(a, b))

    def test_track_flags_truncation_and_replay(self):
        class Inner:
            truncated = 0

            def score(self, q, t):
                self.truncated += len(t) > 3
                return 1.0

        tr = RO.Track(Inner())
        tr.score("q", "ab"), tr.score("q", "abcd")
        self.assertEqual(tr.flags, [False, True])
        self.assertEqual(RO.ReplayScorer({("q", "t"): 2.5}).score("q", "t"), 2.5)

    def test_top20_digest_order_sensitive(self):
        self.assertNotEqual(RO.top20_digest([{"top20": ["a", "b"]}]), RO.top20_digest([{"top20": ["b", "a"]}]))

    def test_hex_roundtrip_exact(self):
        import struct
        v = R.logits_hex([-1.2345671, 3.0])
        back = struct.unpack(">2f", bytes.fromhex("".join(v)))
        self.assertEqual(R.logits_hex(list(back)), v)


if __name__ == "__main__":
    unittest.main()
