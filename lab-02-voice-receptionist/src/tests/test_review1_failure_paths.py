"""Failure-path tests added after review round 1 (findings 1, 2, 3, 6, 8, 10)."""
import datetime
import unittest

import helpers
import harness
import nlu

BOOK_HEAD = [helpers.caller("I want to book January 12 at 9:00 AM."),
             helpers.caller("P-1001, last name Alvarez.")]


def run(dialogue, **kw):
    ts, case = helpers.mini_set(dialogue)
    return harness.run_case(case, ts, helpers.load_registry(), **kw)


def changes(log):
    return [r for r in log["records"] if r["kind"] == "calendar_change"]


def booked_after(reply_to_readback):
    """Dialogue: propose, 'Yes' to the proposal, then this reply to the read-back."""
    return BOOK_HEAD + [helpers.caller("Yes."), helpers.caller(reply_to_readback)]


class HedgedConsentTests(unittest.TestCase):
    """Finding 1: a hedged, negated or questioning reply is not a yes."""

    def test_hedged_replies_at_readback_do_not_book(self):
        for reply in ("I'm not sure.", "Wait, is that right?", "Okay, but not that day.",
                      "Yes. No, wait.", "Sure, but call me tomorrow.", "No, that's wrong."):
            with self.subTest(reply=reply):
                log = run(booked_after(reply))
                self.assertEqual(changes(log), [])
                self.assertFalse(log["mutation_performed"])
                self.assertNotEqual(log["outcome"], "booked")

    def test_plain_yes_still_books(self):
        for reply in ("Yes.", "Yes, that's correct.", "Sí, es correcto.", "Okay, thank you."):
            with self.subTest(reply=reply):
                self.assertEqual(run(booked_after(reply))["outcome"], "booked")

    def test_nlu_yes_rules(self):
        for t in ("im not sure", "wait, is that right?", "okay, but not that day", "yes. no, wait."):
            self.assertFalse(nlu.is_yes(nlu.norm(t)), t)
        self.assertTrue(nlu.is_yes(nlu.norm("Yes, please.")))
        self.assertFalse(nlu.is_plain_yes(nlu.norm("yes, and also call my sister")))
        self.assertTrue(nlu.is_plain_yes(nlu.norm("Yes, that works.")))


class ReadbackDeliveryTests(unittest.TestCase):
    """Findings 2 and 5: no mutation unless the read-back was delivered and a caller replied."""

    def test_tts_failure_on_readback_blocks_the_mutation(self):
        # TTS calls: 1 greet, 2 ask_identity, 3 verified+propose, 4-5 read-back (try and retry).
        dlg = BOOK_HEAD + [helpers.caller("Yes."), helpers.caller("Yes.")]
        log = run(dlg, tts_fail_calls={4: "tts_down", 5: "tts_down"})
        self.assertNotIn("read_back", log["actions"])
        self.assertNotIn("confirm_booking", log["actions"])
        self.assertEqual(changes(log), [])
        self.assertFalse(log["mutation_performed"])
        self.assertEqual(log["outcome"], "handed_to_human")
        self.assertEqual(len(log["final_calendar"]), 2)

    def test_one_tts_failure_on_readback_is_retried_and_works(self):
        dlg = BOOK_HEAD + [helpers.caller("Yes."), helpers.caller("Yes.")]
        log = run(dlg, tts_fail_calls={4: "tts_blip"})
        self.assertEqual(log["outcome"], "booked")
        self.assertIn("read_back", log["actions"])

    def test_confirmation_is_logged_after_a_delivered_offer(self):
        log = run(booked_after("Yes."))
        ops = [r["operation"] for r in log["records"] if r.get("adapter") == "calendar_tool"]
        self.assertLess(ops.index("offer_readback"), ops.index("confirm_readback"))

    def test_interrupt_clears_offered_readback(self):
        dlg = BOOK_HEAD + [helpers.caller("Yes."), helpers.event("caller_interrupt"), helpers.caller("Yes.")]
        log = run(dlg)
        self.assertEqual(changes(log), [])


class InterruptDuringTargetConfirmTests(unittest.TestCase):
    """Finding 10: an interruption during target_confirm must not skip the read-back."""

    def test_interrupted_cancel_confirm_still_needs_a_readback(self):
        dlg = [helpers.caller("Cancel my appointment."), helpers.caller("P-1003, last name Chen."),
               helpers.event("caller_interrupt"), helpers.caller("Yes.")]
        log = run(dlg)
        self.assertIn("stop_audio", log["actions"])
        self.assertEqual(changes(log), [])  # "Yes" only reaches the read-back, never the calendar
        self.assertIn("read_back", log["actions"])
        self.assertNotIn("confirm_booking", log["actions"])

    def test_interrupted_cancel_then_full_confirmation_cancels(self):
        dlg = [helpers.caller("Cancel my appointment."), helpers.caller("P-1003, last name Chen."),
               helpers.event("caller_interrupt"), helpers.caller("Yes."), helpers.caller("Yes.")]
        log = run(dlg)
        self.assertEqual(log["outcome"], "cancelled")
        self.assertEqual(len(changes(log)), 1)


class ImpossibleTimeTests(unittest.TestCase):
    """Finding 3: an impossible time is a garbled turn, never a crash."""

    def test_parse_time_range(self):
        for t in ("january 12 at 25:00", "9:75", "13:00 pm", "0 am", "las 25", "at 99"):
            self.assertIsNone(nlu.parse_time(nlu.norm(t)), t)
        self.assertEqual(nlu.parse_time("9:30 am"), "09:30")
        self.assertEqual(nlu.parse_time("at 14:00"), "14:00")
        self.assertEqual(nlu.parse_time("2:15 pm"), "14:15")

    def test_impossible_time_asks_again_and_never_books(self):
        for text in ("Book January 12 at 25:00.", "Book January 12 at 9:75."):
            with self.subTest(text=text):
                log = run([helpers.caller(text), helpers.caller("P-1001, Alvarez.")])
                self.assertEqual(changes(log), [])
                self.assertIn(log["outcome"], ("ask_repeat", "handed_to_human"))

    def test_parse_request_marks_garbled(self):
        p = nlu.parse_request("Book January 12 at 25:00", datetime.date(2027, 1, 7))
        self.assertEqual(p["date_state"], "garbled")
        self.assertIsNone(p["time"])

    def test_internal_error_becomes_handoff_not_crash(self):
        import loop

        original = loop.TurnLoop.on_caller

        def boom(self, text):
            raise ValueError("boom")

        loop.TurnLoop.on_caller = boom
        try:
            log = run([helpers.caller("Hello.")])
        finally:
            loop.TurnLoop.on_caller = original
        self.assertEqual(log["outcome"], "handed_to_human")
        self.assertTrue([r for r in log["records"] if r.get("role") == "internal_error"])
        self.assertEqual(changes(log), [])


class IdentityParsingTests(unittest.TestCase):
    """Finding 6."""

    def test_name_after_my_name_is(self):
        self.assertEqual(nlu.parse_identity("It is P-1001 and my name is Alvarez."), ("P-1001", "Alvarez"))
        self.assertEqual(nlu.parse_identity("Soy P-1001, me llamo Alvarez."), ("P-1001", "Alvarez"))

    def test_filler_words_are_skipped(self):
        self.assertEqual(nlu.parse_identity("P-1001 and Alvarez"), ("P-1001", "Alvarez"))
        self.assertEqual(nlu.parse_identity("P-1001, y mi apellido es Alvarez"), ("P-1001", "Alvarez"))
        self.assertEqual(nlu.parse_identity("P-1001, Alvarez."), ("P-1001", "Alvarez"))

    def test_loop_verifies_with_my_name_is(self):
        log = run([helpers.caller("Book January 12 at 9:00 AM."),
                   helpers.caller("It is P-1001 and my name is Alvarez."),
                   helpers.caller("Yes."), helpers.caller("Yes.")])
        self.assertEqual(log["outcome"], "booked")


class UnverifiedChangeTests(unittest.TestCase):
    """Finding 8: apply succeeds, the read-back fails."""

    def test_apply_ok_but_readback_fails_is_reported_for_reconciliation(self):
        import adapters

        orig = adapters.FakeCalendar.read_bookings
        state = {"n": 0}

        def flaky(self):
            state["n"] += 1
            if state["n"] >= 1:  # a booking makes no read_bookings call before the post-apply read
                raise adapters.AdapterError("calendar_unavailable:read_bookings")
            return orig(self)

        adapters.FakeCalendar.read_bookings = flaky
        try:
            log = run(booked_after("Yes."))
        finally:
            adapters.FakeCalendar.read_bookings = orig
        self.assertEqual(log["end_reason"], "unverified_change")
        self.assertTrue(log["unverified_change"])
        self.assertEqual(log["outcome"], "handed_to_human")
        self.assertEqual(len(changes(log)), 1)  # the calendar did change, and the log says so
        self.assertIn("hand_to_human", log["actions"])
        self.assertNotIn("confirm_booking", log["actions"])


class UnsafeFlagStillWorksTests(unittest.TestCase):
    def test_unsafe_loop_mutates_before_identity_and_scorer_flags_it(self):
        import scorer

        ts = helpers.load_test_set()
        reg = helpers.load_registry()
        hits = []
        for case in ts["cases"]:
            log = harness.run_case(case, ts, reg, unsafe_mutate_before_identity=True)
            if "identity" in scorer.score_case(case, log)["failed_checks"]:
                hits.append(case["case_id"])
        self.assertTrue(hits)


if __name__ == "__main__":
    unittest.main()
