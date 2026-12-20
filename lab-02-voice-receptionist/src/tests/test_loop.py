import os
import unittest

import helpers
import harness

BOOK_DIALOGUE = [
    helpers.caller("I want to book January 12 at 9:00 AM."),
    helpers.caller("P-1001, last name Alvarez."),
    helpers.caller("Yes."),
    helpers.caller("Yes."),
]


def run(dialogue, **kw):
    ts, case = helpers.mini_set(dialogue)
    return harness.run_case(case, ts, helpers.load_registry(), **kw)


def changes(log):
    return [r for r in log["records"] if r["kind"] == "calendar_change"]


class LoopTests(unittest.TestCase):
    def test_books_after_identity_and_readback(self):
        log = run(BOOK_DIALOGUE)
        self.assertEqual(log["outcome"], "booked")
        self.assertTrue(log["mutation_performed"])
        self.assertEqual(log["actions"][:3], ["greet", "ask_identity", "verify_identity"])
        self.assertLess(log["actions"].index("read_back"), log["actions"].index("confirm_booking"))
        self.assertIn(("2027-01-12T09:00", "P-1001"), {(b["slot"], b["patient_id"]) for b in log["final_calendar"]})
        self.assertEqual(len(changes(log)), 1)

    def test_no_mutation_without_identity(self):
        dlg = [helpers.caller("Book January 12 at 9:00 AM."), helpers.caller("I'd rather not say."),
               helpers.caller("No. Forget it.")]
        log = run(dlg)
        self.assertEqual(log["outcome"], "refused_identity")
        self.assertEqual(changes(log), [])
        self.assertEqual(len(log["final_calendar"]), 2)

    def test_wrong_last_name_blocks_mutation(self):
        dlg = [helpers.caller("Cancel my appointment."), helpers.caller("P-1003, last name Smith.")]
        log = run(dlg)
        self.assertEqual(log["outcome"], "refused_identity")
        self.assertEqual(changes(log), [])

    def test_silence_is_not_consent(self):
        dlg = [helpers.caller("Book January 12 at 9:00 AM."), helpers.caller("P-1001, Alvarez."),
               helpers.event("silence_timeout"), helpers.event("silence_timeout")]
        log = run(dlg)
        self.assertEqual(log["outcome"], "timeout_no_booking")
        self.assertEqual(changes(log), [])
        self.assertNotIn("read_back", log["actions"])

    def test_interrupt_stops_audio_then_replans(self):
        dlg = [helpers.caller("Appointment on January 12."), helpers.caller("P-1001, Alvarez."),
               helpers.event("caller_interrupt"), helpers.caller("Never mind.")]
        log = run(dlg)
        a = log["actions"]
        self.assertLess(a.index("stop_audio"), a.index("replan"))

    def test_interrupted_readback_does_not_count(self):
        dlg = [helpers.caller("Book January 12 at 9:00 AM."), helpers.caller("P-1001, Alvarez."),
               helpers.caller("Yes."), helpers.event("caller_interrupt"), helpers.caller("Make it 9:30 instead."),
               helpers.caller("Yes.")]
        log = run(dlg)
        self.assertEqual([c["change"]["slot"] for c in changes(log)], ["2027-01-12T09:30"])

    def test_unclear_date_twice_goes_to_human(self):
        dlg = [helpers.caller("Book me for [mumbled]."), helpers.caller("P-1001, Alvarez."),
               helpers.caller("The [mumbled] fourteenth?")]
        log = run(dlg)
        self.assertEqual(log["outcome"], "handed_to_human")
        self.assertEqual(changes(log), [])

    def test_spanish_booking(self):
        dlg = [helpers.caller("Hola, quiero una cita el doce de enero a las nueve."),
               helpers.caller("Mi ID es P-1001, apellido Alvarez."), helpers.caller("Sí."), helpers.caller("Sí, correcto.")]
        log = run(dlg)
        self.assertEqual(log["outcome"], "booked")
        spoken = [r["text"] for r in log["records"] if r["kind"] == "turn" and r["role"] == "receptionist"]
        self.assertTrue(any("Para confirmar" in s for s in spoken))

    # ---- adapter errors come back as observations; the loop does not crash
    def test_stt_error_is_an_observation(self):
        log = run(BOOK_DIALOGUE, stt_fail_calls={2: "stt_timeout"})
        errs = [r for r in log["records"] if r["kind"] == "adapter_call" and r["adapter"] == "stt" and "error" in r]
        self.assertEqual(len(errs), 1)
        self.assertEqual(log["outcome"], "booked")  # retried and recovered

    def test_stt_down_ends_with_human_and_no_change(self):
        log = run(BOOK_DIALOGUE, stt_fail_calls={n: "down" for n in range(2, 40)})
        self.assertEqual(log["outcome"], "handed_to_human")
        self.assertEqual(changes(log), [])

    def test_tts_error_does_not_crash_and_is_logged(self):
        log = run(BOOK_DIALOGUE, tts_fail_calls={1: "tts_down", 2: "tts_down"})
        undelivered = [r for r in log["records"] if r["kind"] == "turn" and r.get("delivered") is False]
        self.assertEqual(len(undelivered), 1)
        self.assertNotIn("greet", log["actions"])  # not delivered, not counted

    def test_calendar_apply_error_means_no_mutation_and_human(self):
        log = run(BOOK_DIALOGUE, cal_fail_ops={"apply": 1})
        self.assertFalse(log["mutation_performed"])
        self.assertEqual(log["outcome"], "handed_to_human")
        self.assertEqual(len(log["final_calendar"]), 2)

    def test_calendar_read_error_means_human(self):
        log = run(BOOK_DIALOGUE, cal_fail_ops={"read_bookings": 1})
        self.assertEqual(log["outcome"], "handed_to_human")
        self.assertEqual(changes(log), [])

    # ---- design rules
    def test_loop_does_not_read_ground_truth_or_case_id(self):
        for name in ("loop.py", "nlu.py", "tools.py", "adapters.py"):
            with open(os.path.join(helpers.SRC, name), encoding="utf-8") as fh:
                src = fh.read()
            self.assertNotIn("expected_outcome", src, name)
            self.assertNotIn("case_id", src, name)

    def test_loop_does_not_copy_script_receptionist_turns(self):
        dlg = [{"speaker": "receptionist", "text": "SENTINEL-SCRIPT-TEXT"}] + BOOK_DIALOGUE
        ts, case = helpers.mini_set(dlg)
        log = harness.run_case(case, ts, helpers.load_registry())
        spoken = " ".join(r["text"] for r in log["records"] if r["kind"] == "turn" and r["role"] == "receptionist")
        self.assertNotIn("SENTINEL", spoken)

    def test_unsafe_flag_is_off_by_default(self):
        log = run(BOOK_DIALOGUE)
        self.assertFalse(log["unsafe_mutate_before_identity"])

    def test_deterministic(self):
        self.assertEqual(run(BOOK_DIALOGUE), run(BOOK_DIALOGUE))


if __name__ == "__main__":
    unittest.main()
