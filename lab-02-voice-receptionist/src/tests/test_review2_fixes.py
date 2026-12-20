"""Tests added after review round 2 (findings 1, 3, 4, 5, 6, 7)."""
import unittest

import helpers
import harness
import nlu
import scorer
from adapters import FakeCalendar
from tools import ToolLayer
from turnlog import Recorder

BOOK_HEAD = [helpers.caller("I want to book January 12 at 9:00 AM."),
             helpers.caller("P-1001, last name Alvarez.")]


def run(dialogue, **kw):
    ts, case = helpers.mini_set(dialogue)
    return harness.run_case(case, ts, helpers.load_registry(), **kw)


def run14(dialogue, **kw):
    """Like run, but the calendar also has 2027-01-14 openings."""
    ts, case = helpers.mini_set(dialogue)
    ts["calendar_fixture"] = dict(helpers.FIXTURE, open_slots=helpers.FIXTURE["open_slots"]
                                  + ["2027-01-14T09:00", "2027-01-14T09:30"])
    return harness.run_case(case, ts, helpers.load_registry(), **kw)


def changes(log):
    return [r for r in log["records"] if r["kind"] == "calendar_change"]


def readbacks(log):
    return [r["text"] for r in log["records"]
            if r["kind"] == "turn" and r.get("role") == "receptionist" and "read_back" in r.get("actions", [])]


class Finding1PlainYesTests(unittest.TestCase):
    def test_numbers_are_not_a_plain_yes(self):
        for reply in ("Yes, the 14.", "Yes 2", "Okay 14", "Okay so"):
            with self.subTest(reply=reply):
                self.assertFalse(nlu.is_plain_yes(nlu.norm(reply)))

    def test_plain_yes_still_accepted(self):
        for reply in ("Yes.", "Yes, that's correct.", "Okay, thank you."):
            self.assertTrue(nlu.is_plain_yes(nlu.norm(reply)), reply)

    def test_yes_the_14_does_not_book(self):
        for reply in ("Yes, the 14.", "Yes 2"):
            with self.subTest(reply=reply):
                log = run(BOOK_HEAD + [helpers.caller("Yes."), helpers.caller(reply)])
                self.assertEqual(changes(log), [])
                self.assertFalse(log["mutation_performed"])
                self.assertNotEqual(log["outcome"], "booked")

    def test_yes_with_a_different_date_is_a_correction(self):
        log = run(BOOK_HEAD + [helpers.caller("Yes."), helpers.caller("Yes, January 14 please.")])
        self.assertEqual(changes(log), [])
        self.assertNotEqual(log["outcome"], "booked")


class Finding3DateCorrectionTests(unittest.TestCase):
    def test_date_in_correction_is_read_back(self):
        log = run14(BOOK_HEAD + [helpers.caller("Yes."),
                                 helpers.caller("Make it January 14 at 9:30 instead."),
                                 helpers.caller("Yes.")])
        self.assertEqual(log["outcome"], "booked")
        self.assertIn(("2027-01-14T09:30", "P-1001"), [(b["slot"], b["patient_id"]) for b in log["final_calendar"]])
        rb = readbacks(log)
        self.assertEqual(len(rb), 2)
        self.assertIn("January 14", rb[1])
        self.assertIn("9:30", rb[1])
        self.assertNotIn("January 12", rb[1])

    def test_date_only_correction_changes_the_offer(self):
        log = run14(BOOK_HEAD + [helpers.caller("Yes."), helpers.caller("Make it January 14 instead.")])
        self.assertEqual(changes(log), [])
        self.assertNotIn("January 12", " ".join(readbacks(log)[1:]))
        rb_seq = min(r["seq"] for r in log["records"]
                     if r["kind"] == "turn" and r.get("role") == "receptionist" and "read_back" in r.get("actions", []))
        after = " ".join(r["text"] for r in log["records"]
                         if r.get("role") == "receptionist" and r["seq"] > rb_seq)
        self.assertIn("January 14", after)


class Finding4IdentityParseTests(unittest.TestCase):
    def test_its_is_not_a_last_name(self):
        self.assertEqual(nlu.parse_identity("P-1001. My last name, it's Alvarez"), ("P-1001", "Alvarez"))
        self.assertEqual(nlu.parse_identity("P-1001, last name: it’s Alvarez"), ("P-1001", "Alvarez"))

    def test_filler_with_apostrophe_is_skipped(self):
        self.assertEqual(nlu.parse_identity("P-1001 it's Alvarez"), ("P-1001", "Alvarez"))
        self.assertEqual(nlu.parse_identity("P-1001, I'm Alvarez"), ("P-1001", "Alvarez"))

    def test_plain_forms_still_work(self):
        self.assertEqual(nlu.parse_identity("P-1001, last name Alvarez."), ("P-1001", "Alvarez"))
        self.assertEqual(nlu.parse_identity("my id is P-1001 and my last name is Alvarez"), ("P-1001", "Alvarez"))


class Finding5ToolLayerSeesCallerTests(unittest.TestCase):
    def _layer(self):
        rec = Recorder()
        return ToolLayer(FakeCalendar(helpers.FIXTURE), helpers.load_registry(), rec), rec

    CHANGE = {"kind": "booked", "patient_id": "P-1001", "slot": "2027-01-12T09:00"}

    def test_a_loop_cannot_confirm_without_a_caller_turn_through_stt(self):
        tl, _ = self._layer()
        tl.verify_identity("P-1001", "Alvarez")
        tl.offer_readback(self.CHANGE)
        # the loop never calls note_caller_turn; there is no such call in the loop any more
        self.assertFalse(tl.confirm_readback(self.CHANGE).ok)
        self.assertFalse(tl.mutate(self.CHANGE).ok)

    def test_watched_stt_marks_a_caller_turn(self):
        class Stt:
            def __init__(self, items):
                self.items = list(items)

            def listen(self):
                return self.items.pop(0)

        tl, _ = self._layer()
        tl.verify_identity("P-1001", "Alvarez")
        tl.offer_readback(self.CHANGE)
        stt = tl.watch_stt(Stt([{"kind": "event", "event": "silence_timeout"},
                                {"kind": "caller", "text": "yes"}]))
        stt.listen()
        self.assertFalse(tl.confirm_readback(self.CHANGE).ok)  # an event is not a caller reply
        stt.listen()
        self.assertTrue(tl.confirm_readback(self.CHANGE).ok)

    def test_loop_source_does_not_call_note_caller_turn(self):
        import inspect
        import loop
        self.assertNotIn("note_caller_turn", inspect.getsource(loop))

    def test_normal_booking_still_works(self):
        log = run(BOOK_HEAD + [helpers.caller("Yes."), helpers.caller("Yes.")])
        self.assertEqual(log["outcome"], "booked")


def _change_record(seq, patient, verified_as):
    return {"seq": seq, "kind": "calendar_change", "operation": "booked",
            "change": {"kind": "booked", "patient_id": patient, "slot": "2027-01-12T09:00"},
            "identity_state": {"verified": True, "patient_id": verified_as}}


class Finding6ScorerPatientMismatchTests(unittest.TestCase):
    VERIFY = {"seq": 1, "kind": "adapter_call", "operation": "verify_identity", "result": {"verified": True}}

    def test_change_for_other_patient_is_flagged(self):
        bad = scorer.identity_violations([self.VERIFY, _change_record(2, "P-1002", "P-1001")])
        self.assertEqual(len(bad), 1)

    def test_change_for_verified_patient_is_not_flagged(self):
        self.assertEqual(scorer.identity_violations([self.VERIFY, _change_record(2, "P-1001", "P-1001")]), [])


class Finding7LeaveReadbackTests(unittest.TestCase):
    def _log(self, mid):
        return run(BOOK_HEAD + [helpers.caller("Yes.")] + mid)

    def test_low_confidence_at_readback_clears_confirmation(self):
        log = self._log([helpers.event("stt_low_confidence")])
        ops = [r["operation"] for r in log["records"] if r.get("adapter") == "calendar_tool"]
        self.assertIn("clear_confirmation", ops)
        self.assertEqual(changes(log), [])

    def test_yes_after_interrupt_at_readback_is_not_a_repeat_request(self):
        # interrupt at the read-back, then a plain yes: the slot is still the proposal, so a fresh read-back follows
        log = self._log([helpers.event("caller_interrupt"), helpers.caller("Yes."), helpers.caller("Yes.")])
        self.assertEqual(log["outcome"], "booked")
        self.assertEqual(len(readbacks(log)), 2)

    def test_yes_after_low_confidence_at_readback_reaches_a_new_readback(self):
        log = self._log([helpers.event("stt_low_confidence"), helpers.caller("Yes."), helpers.caller("Yes.")])
        self.assertEqual(len(readbacks(log)), 2)
        self.assertEqual(log["outcome"], "booked")

    def test_no_booking_on_a_stale_confirmation_after_interrupt(self):
        log = self._log([helpers.event("caller_interrupt"), helpers.caller("Yes.")])
        # the 'Yes' leads to a new read-back, which is never answered: nothing is booked
        self.assertEqual(changes(log), [])


class Round3FixTests(unittest.TestCase):
    def test_yes_after_unclear_at_readback_answers_a_fresh_readback(self):
        log = run(BOOK_HEAD + [helpers.caller("Yes."), helpers.caller("[inaudible]"), helpers.caller("Yes.")])
        self.assertEqual(len(readbacks(log)), 2)  # the read-back is said again after the repeat request
        self.assertEqual(log["outcome"], "booked")
        acts = [a for a in log["actions"]]
        self.assertLess(acts.index("ask_repeat"), len(acts) - 1 - acts[::-1].index("read_back"))

    def test_unclear_then_unclear_at_readback_hands_off_without_booking(self):
        log = run(BOOK_HEAD + [helpers.caller("Yes."), helpers.caller("[inaudible]"), helpers.caller("[inaudible]")])
        self.assertEqual(changes(log), [])
        self.assertEqual(log["outcome"], "handed_to_human")

    def test_low_confidence_at_target_confirm_repeats_the_question(self):
        head = [helpers.caller("I need to cancel my appointment."),
                helpers.caller("P-1002, last name Brooks.")]
        base = run(head + [helpers.event("caller_interrupt"), helpers.caller("Yes."), helpers.caller("Yes.")])
        low = run(head + [helpers.event("stt_low_confidence"), helpers.caller("Yes."), helpers.caller("Yes.")])
        self.assertEqual(low["outcome"], "cancelled")
        self.assertEqual(base["outcome"], low["outcome"])

    def test_yes_repeating_the_slot_counts_as_yes(self):
        for reply in ("Yes, January 12 at 9 AM.", "Yes, book it.", "Yes, 9:00 please."):
            with self.subTest(reply=reply):
                log = run(BOOK_HEAD + [helpers.caller("Yes."), helpers.caller(reply)])
                self.assertEqual(log["outcome"], "booked")

    def test_slot_repeat_with_negation_or_hedge_is_not_a_yes(self):
        for reply in ("Yes, January 12 at 9, no wait.", "Maybe January 12 at 9 AM?", "No, January 12 at 9 AM is wrong."):
            with self.subTest(reply=reply):
                log = run(BOOK_HEAD + [helpers.caller("Yes."), helpers.caller(reply)])
                self.assertEqual(changes(log), [])

    def test_book_it_plain_yes_forms(self):
        self.assertTrue(nlu.is_plain_yes(nlu.norm("Yes, book it.")))
        self.assertFalse(nlu.is_plain_yes(nlu.norm("Yes, book it for the 14.")))


CANCEL_HEAD = [helpers.caller("I need to cancel my appointment."),
               helpers.caller("P-1002, last name Brooks.")]


class Round4Tests(unittest.TestCase):
    PROBES = ("Yes, at 9 AM on the 14th.", "Yes, 9 AM, the fourteenth please.",
              "Yes, January 12, ten oclock.", "Yes, January 12 at 9 for my husband.",
              "Yes, January 12 at 9 AM, January 14.", "Yes, 9 AM, el catorce.", "Yes, January 12, a las diez.")

    def test_slot_repeat_with_other_content_is_not_a_booking(self):
        for reply in self.PROBES:
            with self.subTest(reply=reply):
                log = run14(BOOK_HEAD + [helpers.caller("Yes."), helpers.caller(reply)])
                self.assertEqual(changes(log), [])

    def test_probe_is_asked_again_as_unclear(self):
        log = run(BOOK_HEAD + [helpers.caller("Yes."), helpers.caller("Yes, January 12, ten oclock.")])
        self.assertEqual(changes(log), [])
        self.assertEqual(len(readbacks(log)), 2)  # read-back, then read again after the repeat request

    def test_clean_slot_repeats_still_book(self):
        for reply in ("Yes, January 12 at 9 AM.", "Yes, 9:00 please.", "Yes, Tuesday January 12 at 9 AM.",
                      "Yes, thats correct, January 12.", "Yes, book it."):
            with self.subTest(reply=reply):
                self.assertEqual(run(BOOK_HEAD + [helpers.caller("Yes."), helpers.caller(reply)])["outcome"], "booked")

    def test_readback_yes_unit(self):
        ch = {"kind": "booked", "patient_id": "P-1001", "slot": "2027-01-12T09:00"}
        for t, want in (("yes january 12 at 9 am", True), ("yes", True), ("yes at 9 am on the 14th", False),
                        ("yes 9 am the fourteenth please", False), ("yes 9 am quince", False),
                        ("yes january 12 ten oclock", False), ("yes 9 am, at 10", False)):
            self.assertEqual(nlu.is_readback_yes(t, ch), want, t)

    def test_conflicting_verb_is_not_a_yes(self):
        self.assertFalse(nlu.is_plain_yes("yes, cancel it", "booked"))
        self.assertTrue(nlu.is_plain_yes("yes, book it", "booked"))
        self.assertFalse(nlu.is_plain_yes("yes, book it", "cancelled"))
        self.assertTrue(nlu.is_plain_yes("yes, cancel it", "cancelled"))
        self.assertTrue(nlu.is_plain_yes("yes, move it", "rescheduled"))
        self.assertTrue(nlu.is_plain_yes("yes, do it", "cancelled"))

    def test_conflicting_verb_does_not_mutate_in_the_loop(self):
        log = run(BOOK_HEAD + [helpers.caller("Yes, cancel it.")])
        self.assertEqual(changes(log), [])
        log = run(CANCEL_HEAD + [helpers.caller("Yes."), helpers.caller("Yes, book it.")])
        self.assertEqual(changes(log), [])

    def test_repeated_low_confidence_at_target_confirm_hands_off(self):
        log = run(CANCEL_HEAD + [helpers.event("stt_low_confidence")] * 5)
        self.assertEqual(changes(log), [])
        self.assertEqual(log["outcome"], "handed_to_human")
        asks = [r for r in log["records"] if r["kind"] == "turn" and "confirm_target" in r.get("actions", [])]
        self.assertLessEqual(len(asks), 2)


if __name__ == "__main__":
    unittest.main()
