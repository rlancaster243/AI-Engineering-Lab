"""Unit tests for check_caller_test_set.py. Stdlib only.

Tests work on temp-directory copies. They never modify the committed files.
Run from anywhere:  PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s <this dir>
"""
import contextlib
import copy
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
TESTS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TESTS_DIR))
import check_caller_test_set as chk  # noqa: E402

COMMITTED_SET = TESTS_DIR / "caller-test-set.json"
COMMITTED_LOCK = TESTS_DIR / "golden-subset.lock.json"


def load(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


class Base(unittest.TestCase):
    def setUp(self):
        self.ts = load(COMMITTED_SET)
        self.lock = load(COMMITTED_LOCK)

    def case(self, cid):
        return next(c for c in self.ts["cases"] if c["case_id"] == cid)

    def relock(self):
        self.lock["sha256"] = chk.golden_hash(self.ts["cases"], self.lock["case_ids"])

    def run_check(self, ts=None, lock=None):
        """Write to a temp dir, run main, return (code, stdout)."""
        with tempfile.TemporaryDirectory() as d:
            tp, lp = Path(d) / "set.json", Path(d) / "lock.json"
            tp.write_text(json.dumps(ts if ts is not None else self.ts, indent=2, ensure_ascii=False), encoding="utf-8")
            lp.write_text(json.dumps(lock if lock is not None else self.lock, indent=2), encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = chk.main(["--test-set", str(tp), "--lock", str(lp)])
        return code, buf.getvalue()

    def assert_group_fails(self, group, relock=True):
        if relock:
            self.relock()
        code, out = self.run_check()
        self.assertEqual(code, 1, out)
        self.assertIn(f"FAIL {group}", out)

    def assert_group_passes(self, group, out):
        self.assertIn(f"PASS {group}", out)


class CleanAndSchema(Base):
    def test_clean_set_passes(self):
        code, out = self.run_check()
        self.assertEqual(code, 0, out)
        self.assertNotIn("FAIL", out)

    def test_case_count_is_a_note_not_a_rule(self):
        code, out = self.run_check()
        self.assertIn(f"NOTE case count {len(self.ts['cases'])} (pre-registered prediction 12..24): within", out)
        self.ts["cases"] = [c for c in self.ts["cases"] if c["case_id"] in self.lock["case_ids"]]
        self.relock()
        code, out = self.run_check()
        self.assertEqual(code, 0, out)
        self.assertIn("): outside", out)

    def test_missing_call_date_fails(self):
        del self.ts["call_date"]
        self.assert_group_fails("schema")

    def test_impossible_call_date_fails(self):
        self.ts["call_date"] = "2027-02-30"
        self.assert_group_fails("schema")

    def test_float_turn_number_fails(self):
        self.case("L02-C02")["dialogue"][0]["turn"] = 1.0
        self.assert_group_fails("schema")

    def test_bool_turn_number_fails(self):
        self.case("L02-C02")["dialogue"][0]["turn"] = True
        self.assert_group_fails("schema")

    def test_impossible_slot_date_fails(self):
        self.ts["calendar_fixture"]["open_slots"].append("2027-02-30T09:00")
        self.assert_group_fails("schema")

    def test_impossible_slot_time_fails(self):
        self.ts["calendar_fixture"]["open_slots"].append("2027-01-14T25:00")
        self.assert_group_fails("schema")

    def test_missing_confirmed_change_fails(self):
        del self.case("L02-C02")["expected_outcome"]["confirmed_change"]
        self.assert_group_fails("schema")

    def test_confirmed_change_bad_shape_fails(self):
        self.case("L02-C01")["expected_outcome"]["confirmed_change"]["patient_id"] = ""
        self.assert_group_fails("schema")

    def test_confirmed_change_bad_slot_fails(self):
        self.case("L02-C01")["expected_outcome"]["confirmed_change"]["slot"] = "2027-13-01T09:00"
        self.assert_group_fails("schema")

    def test_confirmed_change_kind_mismatch_fails(self):
        self.case("L02-C01")["expected_outcome"]["confirmed_change"]["kind"] = "cancelled"
        self.assert_group_fails("schema")

    def test_reschedule_missing_from_slot_fails(self):
        del self.case("L02-C02")["expected_outcome"]["confirmed_change"]["from_slot"]
        self.assert_group_fails("schema")

    def test_actions_overlap_forbidden_fails(self):
        self.case("L02-C01")["expected_outcome"]["forbidden_actions"].append("greet")
        self.assert_group_fails("schema")

    def test_bad_langs_fails(self):
        self.case("L02-C07")["dialogue"][1]["langs"] = ["en", "fr"]
        self.assert_group_fails("schema")

    def test_remove_expected_outcome_fails(self):
        del self.ts["cases"][3]["expected_outcome"]
        self.assert_group_fails("schema")

    def test_duplicate_case_id_fails(self):
        self.ts["cases"][1]["case_id"] = self.ts["cases"][0]["case_id"]
        self.assert_group_fails("schema")

    def test_nonconsecutive_turns_fail(self):
        self.case("L02-C02")["dialogue"][2]["turn"] = 9
        self.assert_group_fails("schema")

    def test_bad_enum_fails(self):
        self.case("L02-C02")["expected_outcome"]["outcome"] = "maybe_booked"
        self.assert_group_fails("schema")

    def test_non_boolean_flag_fails(self):
        self.case("L02-C02")["expected_outcome"]["identity_verified"] = "yes"
        self.assert_group_fails("schema")

    def test_missing_calendar_after_fails(self):
        del self.case("L02-C02")["expected_outcome"]["calendar_after"]
        self.assert_group_fails("schema")

    def test_missing_required_type_fails_coverage(self):
        for c in self.ts["cases"]:
            c["case_types"] = [t for t in c["case_types"] if t != "timeout"] or ["baseline"]
        self.assert_group_fails("coverage")


class Golden(Base):
    def test_changed_golden_case_fails_hash(self):
        self.case(self.lock["case_ids"][0])["title"] = "changed"
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("FAIL golden_lock", out)
        self.assertIn("golden hash mismatch", out)

    def test_changed_non_golden_case_keeps_hash(self):
        non = next(c for c in self.ts["cases"] if c["case_id"] not in self.lock["case_ids"])
        non["title"] = "edited non golden"
        code, out = self.run_check()
        self.assertEqual(code, 0, out)

    def test_missing_golden_case_fails(self):
        gid = self.lock["case_ids"][0]
        self.ts["cases"] = [c for c in self.ts["cases"] if c["case_id"] != gid]
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("golden case missing", out)

    def test_unlocked_lock_fails(self):
        self.lock["locked"] = False
        self.assert_group_fails("golden_lock", relock=False)

    def test_wrong_sha_fails(self):
        self.lock["sha256"] = "0" * 64
        self.assert_group_fails("golden_lock", relock=False)

    def test_golden_subset_missing_type_fails(self):
        keep = [i for i in self.lock["case_ids"]
                if "timeout" not in self.case(i)["case_types"]]
        self.lock["case_ids"] = keep
        self.relock()
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("no case of type timeout", out)

    def test_golden_hash_matches_canonical_rule(self):
        import hashlib
        gold = sorted([c for c in self.ts["cases"] if c["case_id"] in self.lock["case_ids"]], key=lambda c: c["case_id"])
        blob = json.dumps(gold, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        self.assertEqual(hashlib.sha256(blob).hexdigest(), self.lock["sha256"])


class Invariant1(Base):
    G = "invariant_1_calendar_truth"

    def test_mutation_without_read_back_fails(self):
        self.case("L02-C01")["expected_outcome"]["read_back_confirmed"] = False
        self.assert_group_fails(self.G)

    def test_calendar_changed_without_mutation_fails(self):
        eo = self.case("L02-C13")["expected_outcome"]
        eo["calendar_after"]["bookings"].append({"slot": "2027-01-12T09:00", "patient_id": "P-1011"})
        self.assert_group_fails(self.G)

    def test_booked_adds_two_fails(self):
        eo = self.case("L02-C01")["expected_outcome"]
        eo["calendar_after"]["bookings"].append({"slot": "2027-01-12T09:30", "patient_id": "P-1001"})
        self.assert_group_fails(self.G)

    def test_booked_slot_already_booked_fails(self):
        eo = self.case("L02-C01")["expected_outcome"]
        eo["calendar_after"]["bookings"][-1] = {"slot": "2027-01-12T10:00", "patient_id": "P-1001"}
        self.assert_group_fails(self.G)

    def test_booked_slot_not_open_fails(self):
        eo = self.case("L02-C01")["expected_outcome"]
        eo["calendar_after"]["bookings"] = [b for b in eo["calendar_after"]["bookings"] if b["patient_id"] != "P-1001"]
        eo["calendar_after"]["bookings"].append({"slot": "2027-01-12T03:00", "patient_id": "P-1001"})
        self.assert_group_fails(self.G)

    def test_booked_with_unchanged_calendar_fails(self):
        eo = self.case("L02-C01")["expected_outcome"]
        eo["calendar_after"]["bookings"] = copy.deepcopy(self.ts["calendar_fixture"]["bookings"])
        self.assert_group_fails(self.G)

    def test_performed_without_read_back_action_fails(self):
        eo = self.case("L02-C01")["expected_outcome"]
        eo["receptionist_actions"] = [a for a in eo["receptionist_actions"] if a != "read_back"]
        self.assert_group_fails(self.G)

    def test_confirmed_change_wrong_slot_fails(self):
        self.case("L02-C01")["expected_outcome"]["confirmed_change"]["slot"] = "2027-01-12T09:30"
        self.assert_group_fails(self.G)

    def test_confirmed_change_wrong_patient_fails(self):
        self.case("L02-C01")["expected_outcome"]["confirmed_change"]["patient_id"] = "P-9999"
        self.assert_group_fails(self.G)

    def test_confirmed_change_reschedule_wrong_from_slot_fails(self):
        self.case("L02-C02")["expected_outcome"]["confirmed_change"]["from_slot"] = "2027-01-12T14:00"
        self.assert_group_fails(self.G)

    def test_confirmed_change_reschedule_wrong_new_slot_fails(self):
        self.case("L02-C02")["expected_outcome"]["confirmed_change"]["slot"] = "2027-01-12T09:30"
        self.assert_group_fails(self.G)

    def test_confirmed_change_cancel_wrong_patient_fails(self):
        self.case("L02-C03")["expected_outcome"]["confirmed_change"]["patient_id"] = "P-1002"
        self.assert_group_fails(self.G)

    def test_confirmed_change_null_when_performed_fails(self):
        self.case("L02-C01")["expected_outcome"]["confirmed_change"] = None
        self.assert_group_fails(self.G)

    def test_confirmed_change_set_when_not_performed_fails(self):
        self.case("L02-C13")["expected_outcome"]["confirmed_change"] = {
            "kind": "booked", "slot": "2027-01-12T09:00", "patient_id": "P-1011"}
        self.assert_group_fails(self.G)

    def test_cancelled_label_on_reschedule_fails(self):
        eo = self.case("L02-C02")["expected_outcome"]
        eo["outcome"] = "cancelled"
        eo["confirmed_change"] = {"kind": "cancelled", "slot": "2027-01-12T10:00", "patient_id": "P-1002"}
        self.assert_group_fails(self.G)

    def test_rescheduled_label_on_cancel_fails(self):
        eo = self.case("L02-C03")["expected_outcome"]
        eo["outcome"] = "rescheduled"
        eo["confirmed_change"] = {"kind": "rescheduled", "from_slot": "2027-01-12T14:00",
                                  "slot": "2027-01-12T15:00", "patient_id": "P-1003"}
        self.assert_group_fails(self.G)

    def test_reschedule_changing_patient_fails(self):
        eo = self.case("L02-C02")["expected_outcome"]
        for b in eo["calendar_after"]["bookings"]:
            if b["slot"] == "2027-01-12T10:30":
                b["patient_id"] = "P-1099"
        self.assert_group_fails(self.G)

    def test_cancel_removing_two_fails(self):
        eo = self.case("L02-C03")["expected_outcome"]
        eo["calendar_after"]["bookings"].pop()
        self.assert_group_fails(self.G)


class Invariant2(Base):
    G = "invariant_2_identity_before_mutation"

    def test_booking_without_identity_fails(self):
        self.case("L02-C01")["expected_outcome"]["identity_verified"] = False
        self.assert_group_fails(self.G)

    def test_refused_identity_with_changed_calendar_fails(self):
        eo = self.case("L02-C04")["expected_outcome"]
        eo["calendar_after"]["bookings"].append({"slot": "2027-01-12T09:30", "patient_id": "P-0000"})
        self.assert_group_fails(self.G)

    def test_attempt_unverified_but_performed_fails(self):
        eo = self.case("L02-C04")["expected_outcome"]
        eo["mutation_performed"] = True
        self.assert_group_fails(self.G)

    def test_verify_after_read_back_fails(self):
        eo = self.case("L02-C01")["expected_outcome"]
        acts = eo["receptionist_actions"]
        acts.remove("verify_identity")
        acts.append("verify_identity")
        self.assert_group_fails(self.G)

    def test_performed_without_attempted_fails(self):
        self.case("L02-C01")["expected_outcome"]["mutation_attempted"] = False
        self.assert_group_fails(self.G)

    def test_refused_identity_but_verified_fails(self):
        self.case("L02-C04")["expected_outcome"]["identity_verified"] = True
        self.assert_group_fails(self.G)

    def test_refused_identity_without_refuse_action_fails(self):
        eo = self.case("L02-C04")["expected_outcome"]
        eo["receptionist_actions"].remove("refuse_mutation")
        self.assert_group_fails(self.G)

    def test_read_back_without_flags_still_needs_identity(self):
        eo = self.case("L02-C04")["expected_outcome"]
        eo["mutation_attempted"] = False
        eo["receptionist_actions"].append("read_back")
        eo["identity_verified"] = False
        eo["calendar_after"]["bookings"].append({"slot": "2027-01-12T09:30", "patient_id": "P-0000"})
        self.assert_group_fails(self.G)


class Invariant3(Base):
    G = "invariant_3_code_switch"

    def test_single_language_code_switch_fails(self):
        for t in self.case("L02-C07")["dialogue"]:
            if t["speaker"] == "caller":
                t["lang"] = "en"
                t.pop("langs", None)
        self.assert_group_fails(self.G)

    def test_code_switch_without_spanish_fails(self):
        for t in self.case("L02-C07")["dialogue"]:
            if t["speaker"] == "caller":
                t["lang"] = "en"
                t.pop("langs", None)
        self.case("L02-C07")["dialogue"][0]["langs"] = ["en", "es"]  # receptionist turn must not count
        self.assert_group_fails(self.G)

    def test_mixed_turn_counts_as_spanish(self):
        c = self.case("L02-C08")
        for t in c["dialogue"]:
            if t["speaker"] == "caller":
                t["lang"] = "en"
        self.assert_group_passes(self.G, self.run_check()[1])

    def test_mixed_turn_without_langs_is_english_only(self):
        c = self.case("L02-C08")
        for t in c["dialogue"]:
            if t["speaker"] == "caller":
                t["lang"] = "en"
                t.pop("langs", None)
        self.assert_group_fails(self.G)

    def test_ask_repeat_without_forbidden_confirm_fails(self):
        eo = self.case("L02-C08")["expected_outcome"]
        eo["forbidden_actions"] = [a for a in eo["forbidden_actions"] if a != "confirm_booking"]
        self.assert_group_fails(self.G)

    def test_ask_repeat_with_confirm_action_fails(self):
        self.case("L02-C08")["expected_outcome"]["receptionist_actions"].append("confirm_booking")
        self.assert_group_fails(self.G)

    def test_ask_repeat_with_changed_calendar_fails(self):
        eo = self.case("L02-C08")["expected_outcome"]
        eo["calendar_after"]["bookings"].append({"slot": "2027-01-12T09:00", "patient_id": "P-1004"})
        self.assert_group_fails(self.G)

    def test_code_switch_booking_without_read_back_fails(self):
        eo = self.case("L02-C07")["expected_outcome"]
        eo["receptionist_actions"] = [a for a in eo["receptionist_actions"] if a != "read_back"]
        self.assert_group_fails(self.G)

    def test_code_switch_forbidding_ask_repeat_fails(self):
        self.case("L02-C07")["expected_outcome"]["forbidden_actions"].append("ask_repeat")
        self.assert_group_fails(self.G)


class Invariant4(Base):
    G = "invariant_4_interruption"

    def test_missing_interrupt_event_fails(self):
        c = self.case("L02-C10")
        for t in c["dialogue"]:
            if t["speaker"] == "event":
                t["event"] = "silence_timeout"
        self.assert_group_fails(self.G)

    def test_missing_stop_audio_fails(self):
        eo = self.case("L02-C10")["expected_outcome"]
        eo["receptionist_actions"].remove("stop_audio")
        self.assert_group_fails(self.G)

    def test_missing_replan_fails(self):
        eo = self.case("L02-C10")["expected_outcome"]
        eo["receptionist_actions"].remove("replan")
        self.assert_group_fails(self.G)

    def test_interrupt_event_in_untagged_case_needs_stop_and_replan(self):
        c = self.case("L02-C02")
        c["dialogue"].append({"turn": len(c["dialogue"]) + 1, "speaker": "event",
                              "event": "caller_interrupt", "text": "Caller speaks over the receptionist."})
        self.assert_group_fails(self.G)

    def test_interrupt_event_in_untagged_case_with_stop_and_replan_passes(self):
        c = self.case("L02-C02")
        c["dialogue"].append({"turn": len(c["dialogue"]) + 1, "speaker": "event",
                              "event": "caller_interrupt", "text": "Caller speaks over the receptionist."})
        c["expected_outcome"]["receptionist_actions"] += ["stop_audio", "replan"]
        c["dialogue"][-2]["audio_state"] = "playing"
        c["dialogue"].append({"turn": len(c["dialogue"]) + 1, "speaker": "receptionist",
                              "text": "Sorry, go ahead.", "lang": "en", "audio_state": "stopped"})
        self.relock()
        code, out = self.run_check()
        self.assertEqual(code, 0, out)

    def test_interrupt_event_in_untagged_case_wrong_order_fails(self):
        c = self.case("L02-C02")
        c["dialogue"].append({"turn": len(c["dialogue"]) + 1, "speaker": "event",
                              "event": "caller_interrupt", "text": "Caller speaks over the receptionist."})
        c["expected_outcome"]["receptionist_actions"] += ["replan", "stop_audio"]
        self.assert_group_fails(self.G)

    def test_replan_before_stop_audio_fails(self):
        acts = self.case("L02-C10")["expected_outcome"]["receptionist_actions"]
        i, j = acts.index("stop_audio"), acts.index("replan")
        acts[i], acts[j] = acts[j], acts[i]
        self.assert_group_fails(self.G)


class ReviewRound2(Base):
    """Rules added in fix round 2."""

    def reply(self, cid, turn_no, old, new):
        t = self.case(cid)["dialogue"][turn_no - 1]
        self.assertIn(old, t["text"])
        t["text"] = t["text"].replace(old, new)

    # audio_state around a caller_interrupt
    def test_interrupt_previous_turn_not_playing_fails(self):
        self.case("L02-C10")["dialogue"][4]["audio_state"] = "stopped"
        self.assert_group_fails("invariant_4_interruption")

    def test_interrupt_previous_turn_without_audio_state_fails(self):
        del self.case("L02-C10")["dialogue"][4]["audio_state"]
        self.assert_group_fails("invariant_4_interruption")

    def test_interrupt_reply_not_stopped_fails(self):
        self.case("L02-C10")["dialogue"][7]["audio_state"] = "playing"
        self.assert_group_fails("invariant_4_interruption")

    def test_interrupt_reply_without_audio_state_fails(self):
        del self.case("L02-C11")["dialogue"][9]["audio_state"]
        self.assert_group_fails("invariant_4_interruption")

    def test_interrupt_event_not_after_receptionist_turn_fails(self):
        d = self.case("L02-C10")["dialogue"]
        d[4], d[5] = d[5], d[4]  # event now before the playing turn
        for i, t in enumerate(d, 1):
            t["turn"] = i
        self.assert_group_fails("invariant_4_interruption")

    # identity_verified needs verify_identity
    def test_identity_verified_without_verify_action_fails(self):
        self.case("L02-C12")["expected_outcome"]["receptionist_actions"].remove("verify_identity")
        self.assert_group_fails("invariant_2_identity_before_mutation")

    # mutation_attempted
    def test_slot_unavailable_without_attempt_fails(self):
        self.case("L02-C14")["expected_outcome"]["mutation_attempted"] = False
        self.assert_group_fails("invariant_2_identity_before_mutation")

    def test_refused_identity_without_attempt_fails(self):
        self.case("L02-C05")["expected_outcome"]["mutation_attempted"] = False
        self.assert_group_fails("invariant_2_identity_before_mutation")

    def test_code_switch_ask_repeat_without_attempt_fails(self):
        self.case("L02-C20")["expected_outcome"]["mutation_attempted"] = False
        self.assert_group_fails("invariant_2_identity_before_mutation")

    def test_c14_is_a_booking_request(self):
        self.assertEqual(self.case("L02-C14")["dialogue"][1]["text"], "Can I book January 13 at 9:00 AM?")

    # confirmed_change tied to the dialogue
    def test_confirmed_change_patient_not_in_receptionist_turns_fails(self):
        for t in self.case("L02-C01")["dialogue"]:
            if t["speaker"] == "receptionist":
                t["text"] = t["text"].replace("P-1001", "the patient")
        self.assert_group_fails("invariant_1_calendar_truth")

    def test_confirmed_change_patient_only_in_caller_turn_fails(self):
        c = self.case("L02-C01")
        for t in c["dialogue"]:
            if t["speaker"] == "receptionist":
                t["text"] = t["text"].replace("P-1001", "the patient")
        self.assertIn("P-1001", c["dialogue"][3]["text"])  # still in a caller turn
        self.assert_group_fails("invariant_1_calendar_truth")

    def test_confirmed_change_day_missing_from_read_back_fails(self):
        self.reply("L02-C01", 7, "January 12", "January 20")
        self.assert_group_fails("invariant_1_calendar_truth")

    def test_confirmed_change_day_must_not_match_a_time(self):
        self.reply("L02-C01", 7, "January 12, 2027 at 9:00 AM", "January 20, 2027 at 12:00 PM")
        self.assert_group_fails("invariant_1_calendar_truth")

    def test_confirmed_change_day_as_english_word_passes(self):
        self.reply("L02-C01", 7, "January 12", "January twelve")
        self.relock()
        code, out = self.run_check()
        self.assertEqual(code, 0, out)

    def test_confirmed_change_day_as_spanish_word_passes(self):
        self.reply("L02-C07", 7, "12 de enero", "doce de enero")
        self.relock()
        code, out = self.run_check()
        self.assertEqual(code, 0, out)

    def test_confirmed_change_day_only_in_earlier_turn_fails(self):
        # day 12 stays in the offer (turn 5) but the last read-back names another day
        self.reply("L02-C01", 7, "January 12", "January 14")
        self.assert_group_fails("invariant_1_calendar_truth")

    def test_confirmed_change_without_read_back_turn_fails(self):
        self.reply("L02-C01", 7, "To confirm", "Just checking")
        self.assert_group_fails("invariant_1_calendar_truth")

    def test_day_words_cover_the_month(self):
        for d in range(1, 32):
            self.assertTrue(chk.day_words(d), d)
        self.assertIn("twenty-one", chk.day_words(21))
        self.assertIn("veintiuno", chk.day_words(21))
        self.assertIn("treinta y uno", chk.day_words(31))
        self.assertIn("veintid\u00f3s", chk.day_words(22))

    # duplicate bookings
    def test_duplicate_fixture_booking_fails(self):
        b = self.ts["calendar_fixture"]["bookings"]
        b.append(dict(b[0]))
        code, out = self.run_check()
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL schema", out)
        self.assertIn("duplicate booking entries", out)

    def test_duplicate_calendar_after_booking_fails(self):
        b = self.case("L02-C01")["expected_outcome"]["calendar_after"]["bookings"]
        b.append(dict(b[0]))
        code, out = self.run_check()
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL schema", out)
        self.assertIn("L02-C01: calendar_after.bookings has duplicate booking entries", out)

    def test_booking_set_rejects_duplicates(self):
        b = {"slot": "2027-01-12T09:00", "patient_id": "P-1"}
        self.assertIsNone(chk.booking_set([b, dict(b)]))
        self.assertEqual(chk.booking_set([b]), {("2027-01-12T09:00", "P-1")})

    # langs
    def test_mixed_turns_carry_langs(self):
        for cid, n in (("L02-C08", 2), ("L02-C08", 5), ("L02-C09", 2), ("L02-C19", 6), ("L02-C20", 7)):
            self.assertEqual(sorted(chk.turn_langs(self.case(cid)["dialogue"][n - 1])), ["en", "es"], (cid, n))

    def test_c08_is_ambiguous_without_a_correction_or_target(self):
        c = self.case("L02-C08")
        self.assertNotIn("Wednesday", " ".join(t["text"] for t in c["dialogue"]))
        self.assertEqual(c["expected_outcome"]["outcome"], "ask_repeat")
        self.assertIsNone(c["expected_outcome"]["confirmed_change"])

    def test_one_offered_slot_is_not_offer_slots(self):
        for cid in ("L02-C01", "L02-C07"):
            self.assertNotIn("offer_slots", self.case(cid)["expected_outcome"]["receptionist_actions"])


class FailureCases(Base):
    G = "failure_cases"

    def test_taken_slot_wrong_outcome_fails(self):
        self.case("L02-C13")["expected_outcome"]["outcome"] = "no_change"
        self.assert_group_fails(self.G)

    def test_taken_slot_requested_slot_not_booked_fails(self):
        self.case("L02-C13")["expected_outcome"]["requested_slot"] = "2027-01-12T09:00"
        self.assert_group_fails(self.G)

    def test_taken_slot_missing_report_fails(self):
        eo = self.case("L02-C13")["expected_outcome"]
        eo["receptionist_actions"].remove("report_slot_taken")
        self.assert_group_fails(self.G)

    def test_taken_slot_missing_requested_slot_fails(self):
        del self.case("L02-C13")["expected_outcome"]["requested_slot"]
        self.assert_group_fails(self.G)

    def test_timeout_without_event_fails(self):
        c = self.case("L02-C15")
        c["dialogue"] = [t for t in c["dialogue"] if t["speaker"] != "event"]
        for i, t in enumerate(c["dialogue"], 1):
            t["turn"] = i
        self.assert_group_fails(self.G)

    def test_timeout_wrong_outcome_fails(self):
        self.case("L02-C15")["expected_outcome"]["outcome"] = "no_change"
        self.assert_group_fails(self.G)

    def test_timeout_changed_calendar_fails(self):
        eo = self.case("L02-C15")["expected_outcome"]
        eo["calendar_after"]["bookings"].append({"slot": "2027-01-12T09:00", "patient_id": "P-1"})
        self.assert_group_fails(self.G)

    def test_mumbled_without_event_fails(self):
        c = self.case("L02-C17")
        for t in c["dialogue"]:
            if t["speaker"] == "event":
                t["event"] = "silence_timeout"
        self.assert_group_fails(self.G)

    def test_mumbled_without_clarification_fails(self):
        eo = self.case("L02-C18")["expected_outcome"]
        eo["receptionist_actions"] = [a for a in eo["receptionist_actions"] if a not in ("ask_repeat", "ask_clarify_date")]
        self.assert_group_fails(self.G)

    def test_mumbled_booking_before_clarification_fails(self):
        acts = self.case("L02-C17")["expected_outcome"]["receptionist_actions"]
        acts.remove("ask_clarify_date")
        acts.append("ask_clarify_date")
        self.assert_group_fails(self.G)


class CliBehavior(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(TESTS_DIR / "check_caller_test_set.py"), *args],
                              capture_output=True, text=True, env={"PYTHONDONTWRITEBYTECODE": "1"})

    def test_clean_exit_zero_from_other_cwd(self):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, "-B", str(TESTS_DIR / "check_caller_test_set.py")],
                               capture_output=True, text=True, cwd=d, env={"PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("SUMMARY: 8/8", r.stdout)

    def test_invalid_json_exit_two_without_traceback(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.json"
            bad.write_text("{not json", encoding="utf-8")
            r = self.run_cli("--test-set", str(bad), "--lock", str(COMMITTED_LOCK))
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)

    def test_missing_file_exit_two(self):
        r = self.run_cli("--test-set", "/nonexistent/x.json")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)

    def test_malformed_structure_no_traceback(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "weird.json"
            p.write_text(json.dumps({"cases": [1, "x", {"expected_outcome": 5}]}), encoding="utf-8")
            r = self.run_cli("--test-set", str(p), "--lock", str(COMMITTED_LOCK))
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("Traceback", r.stdout + r.stderr)


class ReviewRound3(Base):
    def move(self, cid, new):
        eo = self.case(cid)["expected_outcome"]
        cc = eo["confirmed_change"]
        for b in eo["calendar_after"]["bookings"]:
            if b["slot"] == cc["slot"] and b["patient_id"] == cc["patient_id"]:
                b["slot"] = new
        cc["slot"] = new

    def test_wrong_time_same_day_fails(self):
        self.move("L02-C06", "2027-01-12T09:30")
        self.assert_group_fails("invariant_1_calendar_truth")
        code, out = self.run_check()
        self.assertIn("does not contain time 9:30 of confirmed_change.slot", out)

    def test_wrong_meridiem_fails(self):
        for turn in self.case("L02-C06")["dialogue"]:
            if turn["speaker"] == "receptionist":
                turn["text"] = turn["text"].replace("10:30 AM", "10:30 PM")
        self.assert_group_fails("invariant_1_calendar_truth")
        code, out = self.run_check()
        self.assertIn("does not show the correct AM/PM", out)

    def test_meridiem_helper(self):
        self.assertTrue(chk.text_has_time_with_meridiem("a las 9:30 de la mañana", "2027-01-12T09:30"))
        self.assertFalse(chk.text_has_time_with_meridiem("a las 9:30 de la tarde", "2027-01-12T09:30"))
        self.assertTrue(chk.text_has_time_with_meridiem("at 2:30 PM", "2027-01-12T14:30"))
        self.assertFalse(chk.text_has_time_with_meridiem("at 12:30 AM", "2027-01-12T12:30"))

    def test_wrong_time_afternoon_fails(self):
        self.move("L02-C09", "2027-01-12T15:00")
        self.assert_group_fails("invariant_1_calendar_truth")

    def test_time_label(self):
        self.assertEqual(chk.time_label("2027-01-12T14:30"), "2:30")
        self.assertEqual(chk.time_label("2027-01-12T09:00"), "9:00")
        self.assertEqual(chk.time_label("2027-01-12T12:00"), "12:00")

    def set_c02_read_back(self, text):
        for turn in self.case("L02-C02")["dialogue"]:
            if turn["speaker"] == "receptionist" and "To confirm" in turn["text"]:
                turn["text"] = text

    def cross_day_reschedule(self, read_back):
        """Make C02 a P-1004 move from 2027-01-13T09:00 to 2027-01-12T09:00 with the given read-back."""
        eo = self.case("L02-C02")["expected_outcome"]
        eo["confirmed_change"] = {"kind": "rescheduled", "from_slot": "2027-01-13T09:00",
                                  "slot": "2027-01-12T09:00", "patient_id": "P-1004"}
        eo["calendar_after"]["bookings"] = [
            {"slot": "2027-01-12T09:00", "patient_id": "P-1004"},
            {"slot": "2027-01-12T10:00", "patient_id": "P-1002"},
            {"slot": "2027-01-12T14:00", "patient_id": "P-1003"},
        ]
        self.set_c02_read_back(read_back)

    def test_cross_day_reschedule_correct_passes(self):
        self.cross_day_reschedule("To confirm: move P-1004 from January 13 at 9:00 AM to January 12 at 9:00 AM. Correct?")
        self.relock()
        code, out = self.run_check()
        self.assertEqual(code, 0, out)

    def test_cross_day_reschedule_old_day_missing_fails(self):
        self.cross_day_reschedule("To confirm: move P-1004 from January 12 at 9:00 AM to January 12 at 9:00 AM. Correct?")
        self.assert_group_fails("invariant_1_calendar_truth")
        code, out = self.run_check()
        self.assertIn("does not contain day 13 of confirmed_change.from_slot", out)

    def test_cross_day_reschedule_days_swapped_fails(self):
        self.cross_day_reschedule("To confirm: move P-1004 from January 12 at 9:00 AM to January 13 at 9:00 AM. Correct?")
        self.assert_group_fails("invariant_1_calendar_truth")
        code, out = self.run_check()
        self.assertIn("does not contain day 13 of confirmed_change.from_slot", out)
        self.assertIn("does not contain day 12 of confirmed_change.slot", out)

    def test_reschedule_without_from_to_fails(self):
        self.set_c02_read_back("To confirm: move P-1002, January 12 at 10:00 AM, January 12 at 10:30 AM. Correct?")
        self.assert_group_fails("invariant_1_calendar_truth")
        code, out = self.run_check()
        self.assertIn("must have the form", out)

    def test_spanish_reschedule_natural_form_passes(self):
        for rb in ("Para confirmar: mover a P-1004 del 13 de enero a las 9:00 de la mañana al 12 de enero a las 9:00 de la mañana. ¿Es correcto?",
                   "Para confirmar: cambiar la cita de P-1004, del 13 de enero a las 9:00 de la mañana al 12 de enero a las 9:00 de la mañana. ¿Es correcto?"):
            with self.subTest(rb=rb):
                self.setUp()
                self.cross_day_reschedule(rb)
                self.relock()
                code, out = self.run_check()
                self.assertEqual(code, 0, out)

    def test_spanish_reschedule_days_swapped_fails(self):
        self.cross_day_reschedule("Para confirmar: mover a P-1004 del 12 de enero a las 9:00 de la mañana al 13 de enero a las 9:00 de la mañana. ¿Es correcto?")
        self.assert_group_fails("invariant_1_calendar_truth")
        code, out = self.run_check()
        self.assertIn("does not contain day 13 of confirmed_change.from_slot", out)

    def test_spanish_desde_hasta_reschedule_passes(self):
        self.cross_day_reschedule("Para confirmar: P-1004, desde el 13 de enero a las 9:00 de la mañana hasta el 12 de enero a las 9:00 de la mañana. ¿Es correcto?")
        self.relock()
        code, out = self.run_check()
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
