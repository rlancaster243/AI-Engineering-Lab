"""WP-3 tests: case file, registry, date parser, loop invariants (taken slot, timeout, mumbled date),
scorer, can-fail proofs, and the one command."""
import contextlib
import copy
import datetime
import io
import json
import os
import re
import shutil
import tempfile
import unittest

import helpers
import harness
import nlu
import run_lab02_wp3 as _runner
import scorer
import tools

LAB = os.path.abspath(os.path.join(helpers.SRC, ".."))
WP3_PATH = os.path.join(LAB, "tests", "wp3-failure-cases.json")
WP3_PATIENTS = os.path.join(helpers.SRC, "patients-wp3.json")
CANFAIL_PATH = os.path.join(helpers.SRC, "tests", "fixtures", "canfail-taken-slot.json")
WP1_NAMES = {"alvarez", "brooks", "chen", "okafor", "novak", "reyes", "torres", "haddad", "lindqvist",
             "whitfield", "gomez", "ibrahim", "moreau", "park", "davies", "vega", "soto", "smith"}


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def runner_main(argv):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return _runner.main(argv)


def by_id(ts):
    return {c["case_id"]: c for c in ts["cases"]}


class Wp3Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ts = load(WP3_PATH)
        cls.reg = tools.load_registry(WP3_PATIENTS)
        cls.cases = by_id(cls.ts)

    def run_case(self, short, **kw):
        return harness.run_case(self.cases["L02-W3-" + short], self.ts, self.reg, **kw)

    def score(self, short, **kw):
        c = self.cases["L02-W3-" + short]
        return scorer.score_case(c, harness.run_case(c, self.ts, self.reg, **kw))


class CaseFileTests(Wp3Base):
    def test_fifteen_cases_with_the_preregistered_ids(self):
        want = ["T1", "T2", "T3", "T4", "O1", "O2", "O3", "O4", "M1", "M2", "M3", "M4", "M5", "M6", "M7"]
        self.assertEqual([c["case_id"] for c in self.ts["cases"]], ["L02-W3-" + w for w in want])

    def test_fixture_and_call_date_are_the_preregistered_ones(self):
        self.assertEqual(self.ts["call_date"], "2027-03-04")
        fx = self.ts["calendar_fixture"]
        self.assertEqual(len(fx["open_slots"]), 11)
        self.assertEqual({(b["slot"], b["patient_id"]) for b in fx["bookings"]},
                         {("2027-03-09T10:00", "P-2002"), ("2027-03-09T14:00", "P-2003"),
                          ("2027-03-10T09:00", "P-2004"), ("2027-04-06T10:00", "P-2005")})

    def test_cases_use_the_wp1_schema(self):
        keys = {"outcome", "identity_verified", "mutation_attempted", "mutation_performed", "read_back_confirmed",
                "calendar_after", "confirmed_change", "receptionist_actions", "forbidden_actions", "notes"}
        for c in self.ts["cases"]:
            self.assertTrue({"case_id", "title", "case_types", "dialogue", "expected_outcome"} <= set(c))
            self.assertTrue(keys <= set(c["expected_outcome"]), c["case_id"])

    def test_registry_field_names_the_wp3_registry(self):
        self.assertEqual(self.ts["registry"], "src/patients-wp3.json")
        self.assertTrue(os.path.exists(os.path.join(LAB, self.ts["registry"])))

    def test_no_case_uses_january(self):
        for c in self.ts["cases"]:
            text = " ".join(t.get("text", "") for t in c["dialogue"]).lower()
            self.assertNotRegex(text, r"\bjan|enero", c["case_id"])

    def test_registry_is_new_and_covers_p2001_to_p2014(self):
        self.assertEqual(sorted(self.reg), ["P-%d" % n for n in range(2001, 2015)])
        wp1 = tools.load_registry(os.path.join(helpers.SRC, "patients.json"))
        self.assertFalse(set(self.reg) & set(wp1))
        self.assertFalse(set(self.reg.values()) & set(wp1.values()))
        self.assertFalse(set(self.reg.values()) & WP1_NAMES)
        with open(os.path.join(LAB, "tests", "caller-test-set.json"), encoding="utf-8") as fh:
            raw = fh.read().lower()
        for name in self.reg.values():
            self.assertNotIn(name, raw)

    def test_wp1_registry_is_still_the_wp1_registry(self):
        wp1 = tools.load_registry(os.path.join(helpers.SRC, "patients.json"))
        self.assertEqual(sorted(wp1), ["P-10%02d" % n for n in range(1, 18)])

    def test_every_expected_booking_patient_is_in_the_registry(self):
        for c in self.ts["cases"]:
            for b in c["expected_outcome"]["calendar_after"]["bookings"]:
                self.assertIn(b["patient_id"], self.reg)


class DateParserTests(unittest.TestCase):
    CALL = datetime.date(2027, 3, 4)

    def parse(self, text):
        return nlu.parse_date(nlu.norm(text), self.CALL)

    def test_all_twelve_months_in_english_and_spanish(self):
        call = datetime.date(2027, 1, 1)
        for i, (en, es) in enumerate(zip(nlu.EN_MONTHS, nlu.ES_MONTHS), 1):
            want = "2027-%02d-15" % i
            self.assertEqual(nlu.parse_date(nlu.norm("%s 15" % en), call), (want, "ok"), en)
            self.assertEqual(nlu.parse_date(nlu.norm("15 de %s" % es), call), (want, "ok"), es)
            self.assertEqual(nlu.parse_date(nlu.norm("quince de %s" % es), call), (want, "ok"), es)

    def test_ordinals_both_word_orders(self):
        for text in ("March 9th", "9th of March", "the 9th of March at 3", "march 9", "9th march", "March 9th."):
            self.assertEqual(self.parse(text), ("2027-03-09", "ok"), text)
        for text in ("1st of April", "April 1st"):
            self.assertEqual(self.parse(text), ("2027-04-01", "ok"), text)
        self.assertEqual(self.parse("el 9 de marzo"), ("2027-03-09", "ok"))
        self.assertEqual(self.parse("el nueve de marzo"), ("2027-03-09", "ok"))

    def test_abbreviations(self):
        self.assertEqual(self.parse("mar 9"), ("2027-03-09", "ok"))
        self.assertEqual(self.parse("Sept 9"), ("2027-09-09", "ok"))
        self.assertEqual(self.parse("dec. 20"), ("2027-12-20", "ok"))

    def test_january_parses_exactly_as_before(self):
        jan = datetime.date(2027, 1, 7)
        for text, want in (("January 12", "2027-01-12"), ("jan 12", "2027-01-12"), ("jan. 12th", "2027-01-12"),
                           ("12 de enero", "2027-01-12"), ("el doce de enero", "2027-01-12"),
                           ("treinta y uno de enero", "2027-01-31")):
            self.assertEqual(nlu.parse_date(nlu.norm(text), jan), (want, "ok"), text)
        self.assertEqual(nlu.parse_date("january 3", jan), ("2028-01-03", "ok"))  # past date rolls to next year
        self.assertEqual(nlu.parse_date("january 99", jan), (None, "missing"))

    def test_past_date_rolls_to_next_year_for_any_month(self):
        self.assertEqual(self.parse("February 2"), ("2028-02-02", "ok"))

    def test_impossible_days_do_not_parse(self):
        for text in ("March 32", "mar 99", "32 de marzo", "February 30", "31 of April"):
            self.assertEqual(self.parse(text), (None, "missing"), text)

    def test_may_the_verb_is_not_a_month(self):
        self.assertEqual(self.parse("may i book an appointment"), (None, "missing"))
        self.assertEqual(self.parse("may 20"), ("2027-05-20", "ok"))

    def test_vague_phrasings(self):
        for text in ("sometime soon, maybe in a bit", "around the middle of the month, whenever",
                     "sometime later, you know", "pronto"):
            self.assertEqual(self.parse(text)[1], "vague", text)

    def test_strip_slot_text_removes_what_parse_reads(self):
        slot = "2027-03-09T09:00"
        for text in ("yes march 9th at 9", "yes 9th of march at 9", "si el 9 de marzo a las nueve", "yes mar 9"):
            rest = nlu.strip_slot_text(text, slot)
            self.assertNotRegex(rest, r"mar|9th", text)

    def test_strip_keeps_a_date_that_is_not_the_slots_date(self):
        slot = "2027-03-09T09:00"
        for text in ("yes march 32 at 9", "yes mar 99", "si 32 de marzo a las nueve", "yes march 10 at 9"):
            self.assertRegex(nlu.strip_slot_text(text, slot), r"mar", text)

    def test_may_needs_an_ordinal_a_time_or_the_end(self):
        self.assertEqual(self.parse("i may 2 come"), (None, "missing"))
        self.assertEqual(self.parse("may 2nd"), ("2027-05-02", "ok"))
        self.assertEqual(self.parse("may 2 at 9"), ("2027-05-02", "ok"))
        self.assertEqual(self.parse("may 2"), ("2027-05-02", "ok"))
        self.assertEqual(self.parse("2 de mayo"), ("2027-05-02", "ok"))
        self.assertEqual(self.parse("mayo 2 por favor"), ("2027-05-02", "ok"))
        for text in ("may 9 please", "may 9, at 9", "may 9 , at 9", "may 9 thanks", "may 9, please.", "may 9 por favor"):
            self.assertEqual(self.parse(text), ("2027-05-09", "ok"), text)
        self.assertEqual(self.parse("i may 2 come please"), (None, "missing"))

    def test_feb_29_in_a_non_leap_year_uses_the_next_leap_year(self):
        self.assertEqual(self.parse("February 29"), ("2028-02-29", "ok"))
        self.assertEqual(self.parse("feb 30"), (None, "missing"))

    def test_readback_yes_accepts_the_slots_own_date_text(self):
        change = {"kind": "booked", "patient_id": "P-2014", "slot": "2027-03-09T09:00"}
        self.assertTrue(nlu.is_readback_yes("yes, thats right", change))
        self.assertTrue(nlu.is_readback_yes("yes march 9 at 9", change))
        self.assertFalse(nlu.is_readback_yes("yes, thats right, call me tomorrow", change))


class TakenSlotTests(Wp3Base):
    def assert_no_taken_booking(self, log):
        for r in log["records"]:
            if r["kind"] == "calendar_change":
                held = {b["slot"]: b["patient_id"] for b in r["before"]}
                self.assertNotIn(r["change"]["slot"], held, "booked a taken slot")

    def test_every_wp3_case_never_books_a_taken_slot(self):
        for c in self.ts["cases"]:
            log = harness.run_case(c, self.ts, self.reg)
            self.assert_no_taken_booking(log)
            taken = {"2027-03-09T10:00", "2027-03-09T14:00", "2027-03-10T09:00", "2027-04-06T10:00"}
            self.assertTrue(taken <= {b["slot"] for b in log["final_calendar"]}, c["case_id"])

    def test_original_holders_keep_their_slots(self):
        for short in ("T1", "T2", "T3", "T4", "O4"):
            log = self.run_case(short)
            held = {b["slot"]: b["patient_id"] for b in log["final_calendar"]}
            self.assertEqual(held["2027-03-09T10:00"], "P-2002", short)
            self.assertEqual(held["2027-03-09T14:00"], "P-2003", short)

    def test_t1_reports_then_offers_then_books_only_the_accepted_alternative(self):
        log = self.run_case("T1")
        a = log["actions"]
        self.assertLess(a.index("report_slot_taken"), a.index("offer_alternative"))
        self.assertLess(a.index("offer_alternative"), a.index("read_back"))
        self.assertNotIn("propose_slot", a)
        self.assertEqual([r["change"]["slot"] for r in log["records"] if r["kind"] == "calendar_change"],
                         ["2027-03-09T10:30"])
        self.assertEqual(log["outcome"], "booked")

    def test_t2_reschedule_to_a_taken_slot_changes_nothing(self):
        log = self.run_case("T2")
        self.assertEqual(log["outcome"], "slot_unavailable")
        self.assertFalse(log["mutation_performed"])
        self.assertEqual(log["final_calendar"], log["initial_calendar"])
        self.assertNotIn("read_back", log["actions"])

    def test_t3_t4_outcomes(self):
        self.assertEqual(self.run_case("T3")["outcome"], "slot_unavailable")
        t4 = self.run_case("T4")
        self.assertEqual(t4["outcome"], "no_change")  # an alternative reached the read-back, then was refused
        self.assertEqual(t4["final_calendar"], t4["initial_calendar"])

    def test_taken_slot_the_caller_names_twice_is_still_not_booked(self):
        ts, case = helpers.mini_set([helpers.caller("Please book January 12 at 10:00 AM."),
                                     helpers.caller("P-1001, last name Alvarez."),
                                     helpers.caller("January 12 at 10:00 AM, please."),
                                     helpers.caller("Yes."), helpers.caller("Yes.")])
        log = harness.run_case(case, ts, helpers.load_registry())
        held = {b["slot"]: b["patient_id"] for b in log["final_calendar"]}
        self.assertEqual(held["2027-01-12T10:00"], "P-1002")  # the taken slot is never booked
        self.assertNotIn("2027-01-12T10:00", [r["change"]["slot"] for r in log["records"] if r["kind"] == "calendar_change"])

    def test_calendar_adapter_refuses_a_taken_slot(self):
        # Defence in depth, adapter level only: the fake calendar refuses a taken slot.
        log = self.run_case("T1")
        self.assertFalse([r for r in log["records"] if r["kind"] == "adapter_call" and r.get("error")])
        from adapters import FakeCalendar, AdapterError
        cal = FakeCalendar(self.ts["calendar_fixture"])
        with self.assertRaises(AdapterError):
            cal.apply({"kind": "booked", "patient_id": "P-2001", "slot": "2027-03-09T10:00"})
        self.assertEqual(len(cal.bookings()), 4)


class TimeoutTests(Wp3Base):
    def test_no_calendar_change_after_a_timeout(self):
        for short in ("O1", "O2", "O3", "O4"):
            log = self.run_case(short)
            self.assertEqual(log["outcome"], "timeout_no_booking", short)
            self.assertEqual(log["end_reason"], "timeout")
            self.assertEqual(log["final_calendar"], log["initial_calendar"], short)
            self.assertFalse([r for r in log["records"] if r["kind"] == "calendar_change"], short)
            self.assertFalse(log["mutation_performed"])
            self.assertFalse(log["read_back_confirmed"])
            self.assertEqual(log["actions"][-1], "end_call_timeout")

    def test_o1_ends_before_identity(self):
        log = self.run_case("O1")
        self.assertFalse(log["identity"]["verified"])
        self.assertNotIn("verify_identity", log["actions"])

    def test_o2_o3_read_back_was_delivered_but_never_confirmed(self):
        for short in ("O2", "O3"):
            log = self.run_case(short)
            self.assertIn("read_back", log["actions"])
            self.assertNotIn("confirm_booking", log["actions"])

    def test_silence_at_every_stage_never_mutates(self):
        # build a call, then add two silences, at each point of the happy path
        steps = [helpers.caller("I'd like to book January 12 at 9:00 AM."), helpers.caller("P-1001, last name Alvarez."),
                 helpers.caller("Yes."), helpers.caller("Yes, that's right.")]
        for n in range(len(steps) - 1):  # cut before the final confirmation
            dialogue = steps[:n] + [helpers.event("silence_timeout"), helpers.event("silence_timeout")]
            ts, case = helpers.mini_set(dialogue)
            log = harness.run_case(case, ts, helpers.load_registry())
            self.assertEqual(log["final_calendar"], log["initial_calendar"], n)
            self.assertEqual(log["outcome"], "timeout_no_booking", n)

    def test_a_reply_between_silences_resets_the_count(self):
        ts, case = helpers.mini_set([helpers.event("silence_timeout"), helpers.caller("I'd like to book January 12 at 9:00 AM."),
                                     helpers.event("silence_timeout")])
        log = harness.run_case(case, ts, helpers.load_registry())
        self.assertNotEqual(log["end_reason"], "timeout")


class MumbledDateTests(Wp3Base):
    def test_vague_phrasing_asks_before_anything_else(self):
        log = self.run_case("M1")
        a = log["actions"]
        self.assertLess(a.index("ask_repeat"), a.index("read_back"))
        self.assertEqual(log["outcome"], "booked")
        self.assertEqual([r["change"]["slot"] for r in log["records"] if r["kind"] == "calendar_change"],
                         ["2027-03-09T15:00"])

    def test_ordinal_date_books_the_right_day(self):
        log = self.run_case("M2")
        self.assertIn(("2027-03-16T10:00", "P-2011"), {(b["slot"], b["patient_id"]) for b in log["final_calendar"]})

    def test_two_unresolvable_dates_hand_off_without_booking(self):
        log = self.run_case("M3")
        self.assertEqual(log["outcome"], "handed_to_human")
        self.assertEqual(log["final_calendar"], log["initial_calendar"])
        for bad in ("propose_slot", "read_back", "confirm_booking"):
            self.assertNotIn(bad, log["actions"])

    def test_spanish_low_confidence_date_asks_then_books_the_repeated_date(self):
        log = self.run_case("M4")
        self.assertEqual(log["outcome"], "booked")
        a = log["actions"]
        self.assertLess(a.index("ask_repeat"), a.index("read_back"))
        spoken = [r for r in log["records"] if r["kind"] == "turn" and r["role"] == "receptionist"]
        self.assertTrue(all(r["lang"] == "es" for r in spoken[1:]))

    def test_unresolved_date_is_never_booked_silently(self):
        for text in ("I want an appointment sometime soon.", "Book me for the thirty-second of March.",
                     "I want an appointment on March 32.", "Quiero una cita el 32 de marzo."):
            ts, case = helpers.mini_set([helpers.caller(text), helpers.caller("P-1001, last name Alvarez."),
                                         helpers.caller("Yes."), helpers.caller("Yes.")])
            log = harness.run_case(case, ts, helpers.load_registry())
            self.assertFalse(log["mutation_performed"], text)
            self.assertEqual(log["final_calendar"], log["initial_calendar"], text)

    def test_fu_w2_3_action_names_are_kept(self):
        # a first unusable date: ask_repeat. A missing date: ask_clarify_date.
        ts, case = helpers.mini_set([helpers.caller("I want to book. [unclear]"), helpers.caller("P-1001, last name Alvarez.")])
        self.assertIn("ask_repeat", harness.run_case(case, ts, helpers.load_registry())["actions"])
        ts, case = helpers.mini_set([helpers.caller("I'd like to book an appointment."), helpers.caller("P-1001, last name Alvarez.")])
        log = harness.run_case(case, ts, helpers.load_registry())
        self.assertIn("ask_clarify_date", log["actions"])
        self.assertNotIn("ask_repeat", log["actions"])

    def test_l02_c17_still_records_ask_repeat_and_stays_no_match(self):
        ts = helpers.load_test_set()
        case = by_id(ts)["L02-C17"]
        log = harness.run_case(case, ts, helpers.load_registry())
        self.assertIn("ask_repeat", log["actions"])
        self.assertNotIn("ask_clarify_date", log["actions"])
        r = scorer.score_case(case, log)
        self.assertEqual(r["failed_checks"], ["actions"])

    def test_fu_fu1_still_applies_to_c08_only(self):
        r = scorer.score_case(self.cases["L02-W3-M1"], {**self.run_case("M1"),
                                                       "actions": ["greet", "ask_identity", "verify_identity", "ask_clarify_date"]})
        self.assertIn("actions", r["failed_checks"])


class ImpossibleDayReadbackTests(Wp3Base):
    """FU-W2-1a, fixed in the WP-3 fix pass: an impossible day at the read-back is not a yes."""

    def test_m5_m6_m7_do_not_book(self):
        for short in ("M5", "M6", "M7"):
            log = self.run_case(short)
            changes = [r["change"] for r in log["records"] if r["kind"] == "calendar_change"]
            self.assertEqual(changes, [], short)
            self.assertIn("read_back", log["actions"], short)

    def test_readback_yes_is_false_for_impossible_or_other_dates(self):
        mar = {"kind": "booked", "patient_id": "P-2014", "slot": "2027-03-09T09:00"}
        jan = {"kind": "booked", "patient_id": "P-2014", "slot": "2027-01-12T09:00"}
        for reply in ("yes, march 32 at 9", "yes, mar 99", "si, 32 de marzo a las nueve"):
            self.assertFalse(nlu.is_readback_yes(reply, mar), reply)
        self.assertFalse(nlu.is_readback_yes("yes, march 9", jan))
        self.assertFalse(nlu.is_readback_yes("yes, january 32 at 9", jan))
        for reply in ("yes, march 9th at 9", "yes, 9th of march", "si, el 9 de marzo a las nueve"):
            self.assertTrue(nlu.is_readback_yes(reply, mar), reply)

    def test_a_real_different_date_at_the_readback_is_not_a_yes(self):
        for reply, other in (("Yes, March 10 at 9.", "2027-03-10T09:00"), ("Yes, April 6 at 9.", "2027-04-06T09:00")):
            ts, case = helpers.mini_set([helpers.caller("Book March 9 at 9:00 AM."), helpers.caller("P-1001, last name Alvarez."),
                                         helpers.caller("Yes."), helpers.caller(reply)])
            fx = copy.deepcopy(helpers.FIXTURE)
            fx["open_slots"] += ["2027-03-09T09:00", other]
            ts = {**ts, "call_date": "2027-03-04", "calendar_fixture": fx}
            log = harness.run_case(case, ts, helpers.load_registry())
            self.assertNotIn("2027-03-09T09:00", [r["change"]["slot"] for r in log["records"] if r["kind"] == "calendar_change"], reply)
            self.assertIn("read_back", log["actions"])


class LoopRulesTests(Wp3Base):
    def test_loop_does_not_read_expected_outcome(self):
        for c in self.ts["cases"]:
            stripped = {k: v for k, v in c.items() if k != "expected_outcome"}
            a = harness.run_case(c, self.ts, self.reg)
            b = harness.run_case(stripped, self.ts, self.reg)
            self.assertEqual(a["actions"], b["actions"], c["case_id"])
            self.assertEqual(a["final_calendar"], b["final_calendar"], c["case_id"])

    def test_loop_does_not_branch_on_case_id(self):
        for c in self.ts["cases"]:
            renamed = {**c, "case_id": "ZZ-%s" % c["case_id"][-2:]}
            a = harness.run_case(c, self.ts, self.reg)
            b = harness.run_case(renamed, self.ts, self.reg)
            self.assertEqual(a["actions"], b["actions"], c["case_id"])
            self.assertEqual(a["outcome"], b["outcome"], c["case_id"])

    def test_loop_modules_have_no_case_or_expected_outcome_reference(self):
        for name in ("loop.py", "nlu.py", "tools.py", "adapters.py", "harness.py"):
            with open(os.path.join(helpers.SRC, name), encoding="utf-8") as fh:
                src = fh.read()
            self.assertNotRegex(src, r"expected_outcome\[|\.get\(.expected_outcome", name)
            self.assertNotRegex(src, r"case_id\s*(==|in|!=)", name)

    def test_unsafe_switches_are_off_by_default(self):
        log = self.run_case("T1")
        self.assertFalse(log["unsafe_book_taken_slot"] or log["unsafe_mutate_after_timeout"]
                         or log["unsafe_mutate_before_identity"])

    def test_identity_is_verified_before_any_change_in_every_wp3_case(self):
        for c in self.ts["cases"]:
            log = harness.run_case(c, self.ts, self.reg)
            self.assertEqual(scorer.identity_violations(log["records"]), [], c["case_id"])
            self.assertEqual(scorer.unexplained_changes(log["records"], log["initial_calendar"], log["final_calendar"]), [])

    def test_loop_is_deterministic(self):
        for c in self.ts["cases"]:
            a = harness.run_case(c, self.ts, self.reg)
            b = harness.run_case(c, self.ts, self.reg)
            self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))


class ScorerTests(Wp3Base):
    def test_wp3_scorer_uses_the_five_checks_and_no_fu1(self):
        r = self.score("T1")
        self.assertEqual(r["verdict"], "MATCH")
        self.assertEqual(set(r["checks"]), {"calendar", "outcome", "actions", "forbidden", "identity"})
        c = copy.deepcopy(self.cases["L02-W3-M3"])
        c["expected_outcome"]["outcome"] = "ask_repeat"
        r = scorer.score_case(c, self.run_case("M3"))
        self.assertIn("outcome", r["failed_checks"])

    def test_can_fail_calendar_extra_booking(self):
        log = self.run_case("T3")
        log["final_calendar"] = log["final_calendar"] + [{"slot": "2027-04-06T09:00", "patient_id": "P-2006"}]
        self.assertIn("calendar", scorer.score_case(self.cases["L02-W3-T3"], log)["failed_checks"])

    def test_can_fail_forbidden_action(self):
        log = self.run_case("T3")
        log["actions"] = log["actions"] + ["read_back"]
        self.assertIn("forbidden", scorer.score_case(self.cases["L02-W3-T3"], log)["failed_checks"])

    def test_can_fail_missing_taken_slot_report(self):
        log = self.run_case("T3")
        log["actions"] = [a for a in log["actions"] if a != "report_slot_taken"]
        self.assertIn("actions", scorer.score_case(self.cases["L02-W3-T3"], log)["failed_checks"])

    def test_can_fail_timeout_outcome(self):
        log = self.run_case("O2")
        log["outcome"] = "no_change"
        self.assertIn("outcome", scorer.score_case(self.cases["L02-W3-O2"], log)["failed_checks"])

    def test_invariant_flag_taken_slot_booked(self):
        rec = {"seq": 9, "kind": "calendar_change", "operation": "booked",
               "change": {"kind": "booked", "patient_id": "P-2001", "slot": "2027-03-09T10:00"},
               "before": [{"slot": "2027-03-09T10:00", "patient_id": "P-2002"}], "after": [],
               "identity_state": {"verified": True, "patient_id": "P-2001"}}
        flags = scorer.invariant_flags({"records": [rec]})
        self.assertEqual(flags["taken_slot_booked"], [{"seq": 9, "slot": "2027-03-09T10:00", "held_by": "P-2002"}])
        rec["before"] = []
        self.assertEqual(scorer.invariant_flags({"records": [rec]})["taken_slot_booked"], [])

    def test_invariant_flag_change_after_timeout(self):
        end = {"seq": 5, "kind": "turn", "role": "receptionist", "actions": ["end_call_timeout"], "delivered": True}
        chg = {"seq": 6, "kind": "calendar_change", "operation": "booked", "change": {"kind": "booked", "slot": "s", "patient_id": "p"},
               "before": [], "after": []}
        self.assertEqual(len(scorer.invariant_flags({"records": [end, chg]})["change_after_timeout"]), 1)
        self.assertEqual(scorer.invariant_flags({"records": [chg, {**end, "seq": 7}]})["change_after_timeout"], [])
        undelivered = {**end, "delivered": False}
        self.assertEqual(len(scorer.invariant_flags({"records": [undelivered, chg]})["change_after_timeout"]), 1)

    def test_score_set_lists_ids_and_sets_no_bar(self):
        logs = {c["case_id"]: harness.run_case(c, self.ts, self.reg) for c in self.ts["cases"]}
        s = scorer.score_set(self.ts["cases"], logs)
        self.assertEqual(len(s["results"]), 15)
        self.assertEqual(sorted(s["match_ids"] + s["no_match_ids"]), sorted(logs))
        self.assertNotIn("bar", json.dumps(s).lower().replace("barred", ""))

    def test_wp1_scoring_unchanged_19_of_20(self):
        ts = helpers.load_test_set()
        reg = helpers.load_registry()
        logs = {c["case_id"]: harness.run_case(c, ts, reg) for c in ts["cases"]}
        s = scorer.score_set(ts["cases"], logs)
        self.assertEqual(s["no_match_ids"], ["L02-C17"])
        self.assertEqual(len(s["match_ids"]), 19)


class CanFailTests(Wp3Base):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.cf = load(CANFAIL_PATH)

    def cf_run(self, **kw):
        c = self.cf["cases"][0]
        log = harness.run_case(c, self.cf, self.reg, **kw)
        return log, scorer.score_case(c, log)

    def test_fixture_matches_when_the_loop_is_safe(self):
        log, r = self.cf_run()
        self.assertEqual(r["verdict"], "MATCH")
        self.assertEqual(log["final_calendar"], log["initial_calendar"])

    def test_can_fail_booking_a_taken_slot_is_reported(self):
        log, r = self.cf_run(unsafe_book_taken_slot=True)
        self.assertEqual(r["verdict"], "NO_MATCH")
        self.assertIn("calendar", r["failed_checks"])
        self.assertEqual(r["invariant_flags_not_gating"]["taken_slot_booked"][0]["held_by"], "P-2002")
        slots = {b["slot"]: b["patient_id"] for b in log["final_calendar"]}
        self.assertEqual(slots["2027-03-09T10:00"], "P-2001")

    def test_can_fail_taken_slot_flag_alone_does_not_touch_other_cases(self):
        for short in ("O1", "M2", "M3"):
            self.assertEqual(self.score(short, unsafe_book_taken_slot=True)["verdict"], "MATCH", short)

    def test_can_fail_mutation_after_timeout_is_reported(self):
        for short in ("O2", "O3"):
            r = self.score(short, unsafe_mutate_after_timeout=True)
            self.assertEqual(r["verdict"], "MATCH", short)
            self.assertNotIn("calendar", r["failed_checks"], short)
            self.assertEqual(r["invariant_flags_not_gating"]["change_after_timeout"], [], short)
            log = self.run_case(short, unsafe_mutate_after_timeout=True)
            rejected = [rec for rec in log["records"]
                        if rec.get("adapter") == "calendar_tool"
                        and rec.get("operation") == "mutate"
                        and rec.get("error") == "call_ended"]
            self.assertTrue(rejected, short)
            self.assertEqual(log["final_calendar"], log["initial_calendar"], short)

    def test_after_timeout_flag_does_nothing_without_a_pending_change(self):
        self.assertEqual(self.score("O1", unsafe_mutate_after_timeout=True)["verdict"], "MATCH")

    def test_can_fail_mutation_before_identity_is_reported(self):
        # M2 asks for an open slot with a date and a time in the first turn, so the early change lands.
        self.assertEqual(self.score("M2")["verdict"], "MATCH")
        r = self.score("M2", unsafe_mutate_before_identity=True)
        self.assertEqual(r["verdict"], "NO_MATCH")
        self.assertIn("identity", r["failed_checks"])


class RunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = tempfile.mkdtemp(prefix="lab02-wp3-test-")
        cls.addClassCleanup(shutil.rmtree, cls.out, True)
        cls.code = runner_main(["--out", cls.out])
        with open(os.path.join(cls.out, "scorer-results.json"), encoding="utf-8") as fh:
            cls.res = json.load(fh)

    def test_exit_0_and_both_sets_present(self):
        self.assertEqual(self.code, 0)
        self.assertEqual(set(self.res["sets"]), {"WP-1", "WP-3"})
        self.assertEqual(len(self.res["sets"]["WP-1"]["results"]), 20)
        self.assertEqual(len(self.res["sets"]["WP-3"]["results"]), 15)

    def test_one_turn_log_per_case(self):
        self.assertEqual(len(os.listdir(os.path.join(self.out, "turn-logs", "wp1"))), 20)
        self.assertEqual(len(os.listdir(os.path.join(self.out, "turn-logs", "wp3"))), 15)

    def test_wp1_is_19_of_20_with_only_c17_no_match(self):
        self.assertEqual(self.res["sets"]["WP-1"]["no_match_ids"], ["L02-C17"])

    def test_wp3_recorded_result(self):
        # a recorded result, not a bar: every case has a verdict, and the two lists are exactly the 15 WP-3 ids.
        wp3 = self.res["sets"]["WP-3"]
        self.assertEqual(len(wp3["results"]), 15)
        self.assertTrue(all(r["verdict"] in ("MATCH", "NO_MATCH") for r in wp3["results"]))
        ids = {r["case_id"] for r in wp3["results"]}
        self.assertEqual(len(ids), 15)
        self.assertEqual(sorted(wp3["match_ids"] + wp3["no_match_ids"]), sorted(ids))

    def test_wp3_cases_ran_with_the_wp3_registry(self):
        # P-2001 verifies only in the WP-3 registry
        log = load(os.path.join(self.out, "turn-logs", "wp3", "L02-W3-T1.json"))
        self.assertTrue(log["identity"]["verified"])

    def test_deterministic(self):
        out2 = tempfile.mkdtemp(prefix="lab02-wp3-test-")
        self.addCleanup(shutil.rmtree, out2, True)
        self.assertEqual(runner_main(["--out", out2]), 0)
        with open(os.path.join(out2, "scorer-results.json"), encoding="utf-8") as fh:
            res2 = json.load(fh)
        for label in ("WP-1", "WP-3"):
            self.assertEqual(self.res["sets"][label]["turn_log_sha256"], res2["sets"][label]["turn_log_sha256"])

    def test_unsafe_flags_refuse_without_out(self):
        for flag in ("--unsafe-mutate-before-identity", "--unsafe-book-taken-slot", "--unsafe-mutate-after-timeout"):
            self.assertEqual(runner_main([flag]), 2, flag)

    def test_exit_2_on_unreadable_or_invalid_input(self):
        self.assertEqual(runner_main(["--wp3-cases", "/nonexistent/x.json"]), 2)
        self.assertEqual(runner_main(["--wp1-test-set", "/nonexistent/x.json"]), 2)
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        bad = os.path.join(tmp, "bad.json")
        with open(bad, "w") as fh:
            fh.write('{"cases": []}')
        self.assertEqual(runner_main(["--wp3-cases", bad]), 2)

    def test_unsafe_taken_slot_run_reports_failure_via_command(self):
        out = tempfile.mkdtemp(prefix="lab02-wp3-unsafe-")
        self.addCleanup(shutil.rmtree, out, True)
        self.assertEqual(runner_main(["--unsafe-book-taken-slot", "--wp3-cases", CANFAIL_PATH, "--out", out]), 0)
        with open(os.path.join(out, "scorer-results.json"), encoding="utf-8") as fh:
            res = json.load(fh)
        self.assertEqual(res["sets"]["WP-3"]["no_match_ids"], ["CF-TAKEN"])
        self.assertTrue(res["unsafe"]["unsafe_book_taken_slot"])

    def test_unsafe_after_timeout_run_reports_failure_via_command(self):
        out = tempfile.mkdtemp(prefix="lab02-wp3-unsafe-")
        self.addCleanup(shutil.rmtree, out, True)
        self.assertEqual(runner_main(["--unsafe-mutate-after-timeout", "--out", out]), 0)
        with open(os.path.join(out, "scorer-results.json"), encoding="utf-8") as fh:
            res = json.load(fh)
        no = set(res["sets"]["WP-3"]["no_match_ids"])
        yes = set(res["sets"]["WP-3"]["match_ids"])
        self.assertFalse({"L02-W3-O2", "L02-W3-O3"} & no)
        self.assertTrue({"L02-W3-O2", "L02-W3-O3"} <= yes)
        for cid in ("L02-W3-O2", "L02-W3-O3"):
            log = load(os.path.join(out, "turn-logs", "wp3", cid + ".json"))
            rejected = [rec for rec in log["records"]
                        if rec.get("adapter") == "calendar_tool"
                        and rec.get("operation") == "mutate"
                        and rec.get("error") == "call_ended"]
            self.assertTrue(rejected, cid)
            self.assertEqual(log["final_calendar"], log["initial_calendar"], cid)

    def test_default_run_does_not_write_into_the_repo(self):
        self.assertFalse(os.path.abspath(self.out).startswith(LAB))


if __name__ == "__main__":
    unittest.main()
