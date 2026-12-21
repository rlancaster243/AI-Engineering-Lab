"""Follow-up test for FU-W2-1c (L02-6): conflicting verb at the read-back."""
import unittest

import helpers
import harness

BOOK_HEAD = [helpers.caller("I want to book January 12 at 9:00 AM."),
             helpers.caller("P-1001, last name Alvarez.")]


def _run(dialogue):
    ts, case = helpers.mini_set(dialogue)
    return harness.run_case(case, ts, helpers.load_registry())


def _changes(log):
    return [r for r in log["records"] if r["kind"] == "calendar_change"]


class ConflictingVerbAtReadbackTests(unittest.TestCase):
    def _assert_conflicting_reply_at_readback_does_not_book(self, reply):
        log = _run(BOOK_HEAD + [helpers.caller("Yes."), helpers.caller(reply)])
        records = log["records"]

        rb_idx = next(
            (i for i, r in enumerate(records)
             if r["kind"] == "turn" and r.get("role") == "receptionist" and "read_back" in r.get("actions", [])),
            None,
        )
        yes_idx = next(
            (i for i, r in enumerate(records)
             if r["kind"] == "turn" and r.get("role") == "caller" and r.get("text") == "Yes."),
            None,
        )
        reply_idx = next(
            (i for i, r in enumerate(records)
             if r["kind"] == "turn" and r.get("role") == "caller" and r.get("text") == reply),
            None,
        )

        self.assertIsNotNone(rb_idx)
        self.assertIsNotNone(yes_idx)
        self.assertIsNotNone(reply_idx)
        self.assertLess(yes_idx, rb_idx)
        self.assertLess(rb_idx, reply_idx)

        self.assertEqual(_changes(log), [])
        self.assertNotEqual(log["outcome"], "booked")
        self.assertFalse(log["mutation_performed"])

    def test_conflicting_verb_at_readback_does_not_book(self):
        self._assert_conflicting_reply_at_readback_does_not_book("Yes, cancel it.")

    def test_move_verb_at_readback_does_not_book(self):
        self._assert_conflicting_reply_at_readback_does_not_book("Yes, move it.")

    def test_plain_yes_at_readback_still_books(self):
        log = _run(BOOK_HEAD + [helpers.caller("Yes."), helpers.caller("Yes.")])
        self.assertEqual(log["outcome"], "booked")
        self.assertEqual(len(_changes(log)), 1)


if __name__ == "__main__":
    unittest.main()
