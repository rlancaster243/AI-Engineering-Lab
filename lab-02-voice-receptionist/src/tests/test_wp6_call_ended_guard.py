"""WP-6 (L02-2) unit tests for ToolLayer call_ended guard and TurnLoop end hooks."""
import datetime
import json
import os
import unittest

import helpers
import harness
import loop as loop_mod
import tools
from adapters import FakeCalendar, FakeSTT, FakeTTS
from turnlog import Recorder

LAB = os.path.abspath(os.path.join(helpers.SRC, ".."))
WP3_PATH = os.path.join(LAB, "tests", "wp3-failure-cases.json")
WP3_PATIENTS = os.path.join(helpers.SRC, "patients-wp3.json")

END_REASONS = (
    "done",
    "timeout",
    "handoff",
    "refused",
    "declined",
    "no_appointment",
    "unverified_change",
)


def _make_layer(enforce_identity=True, enforce_readback=True):
    cal = FakeCalendar(helpers.FIXTURE)
    rec = Recorder()
    reg = helpers.load_registry()
    layer = tools.ToolLayer(
        cal, reg, rec,
        enforce_identity=enforce_identity,
        enforce_readback=enforce_readback,
    )
    return layer, cal, rec


def _prepare_confirmed_change(layer):
    change = {"kind": "booked", "patient_id": "P-1001", "slot": "2027-01-12T09:00"}
    assert layer.verify_identity("P-1001", "Alvarez").value["verified"]
    layer.offer_readback(change)
    layer.note_caller_turn()
    assert layer.confirm_readback(change).ok
    return change


def _has_call_ended_rejection(records):
    return any(
        r.get("kind") == "adapter_call"
        and r.get("adapter") == "calendar_tool"
        and r.get("operation") == "mutate"
        and r.get("error") == "call_ended"
        for r in records
    )


class CallEndedGuardUnitTests(unittest.TestCase):
    def test_mutation_during_open_call_still_applies(self):
        layer, cal, _ = _make_layer(enforce_identity=True, enforce_readback=True)
        self.assertFalse(layer.call_ended)
        change = _prepare_confirmed_change(layer)
        obs = layer.mutate(change)
        self.assertTrue(obs.ok)
        self.assertIn({"slot": "2027-01-12T09:00", "patient_id": "P-1001"}, cal.snapshot())

    def test_mutation_after_end_rejected_with_readback_true_and_false(self):
        for enforce_readback in (True, False):
            layer, cal, rec = _make_layer(enforce_identity=True, enforce_readback=enforce_readback)
            change = _prepare_confirmed_change(layer)
            before = cal.snapshot()
            layer.mark_call_ended()
            self.assertTrue(layer.call_ended)
            obs = layer.mutate(change)
            self.assertFalse(obs.ok)
            self.assertEqual(obs.error, "call_ended")
            self.assertEqual(cal.snapshot(), before)
            self.assertTrue(_has_call_ended_rejection(rec.records))

    def test_mutation_after_end_rejected_with_both_guards_off(self):
        layer, cal, rec = _make_layer(enforce_identity=False, enforce_readback=False)
        change = {"kind": "booked", "patient_id": "UNVERIFIED", "slot": "2027-01-12T09:00"}
        before = cal.snapshot()
        layer.mark_call_ended()
        obs = layer.mutate(change)
        self.assertFalse(obs.ok)
        self.assertEqual(obs.error, "call_ended")
        self.assertEqual(cal.snapshot(), before)
        self.assertTrue(_has_call_ended_rejection(rec.records))

    def test_watch_stt_marks_call_ended_on_hangup(self):
        layer, _, _ = _make_layer()
        stt = FakeSTT([])
        watched = layer.watch_stt(stt)
        item = watched.listen()
        self.assertEqual(item.get("kind"), "hangup")
        self.assertTrue(layer.call_ended)


class CallEndedLoopIntegrationTests(unittest.TestCase):
    def test_wp3_o2_and_o3_unsafe_after_timeout_rejected_by_guard(self):
        with open(WP3_PATH, encoding="utf-8") as fh:
            ts = json.load(fh)
        reg = tools.load_registry(WP3_PATIENTS)
        cases = {c["case_id"]: c for c in ts["cases"]}
        for short in ("O2", "O3"):
            cid = "L02-W3-" + short
            log = harness.run_case(cases[cid], ts, reg, unsafe_mutate_after_timeout=True)
            self.assertTrue(_has_call_ended_rejection(log["records"]), cid)
            self.assertEqual(log["final_calendar"], log["initial_calendar"], cid)
            self.assertFalse(log["mutation_performed"], cid)

    def test_hangup_ends_call_and_blocks_later_mutation(self):
        layer, cal, rec = _make_layer(enforce_identity=True, enforce_readback=False)
        dialogue = [
            helpers.caller("I'd like to book January 12 at 9:00 AM."),
            helpers.caller("P-1001, last name Alvarez."),
            helpers.caller("Yes."),
        ]
        stt = layer.watch_stt(FakeSTT.from_dialogue(dialogue))
        loop = loop_mod.TurnLoop(stt, FakeTTS(), layer, datetime.date(2027, 1, 7), rec)
        res = loop.run()
        self.assertIsNone(res["end_reason"])
        self.assertTrue(layer.call_ended)
        self.assertFalse(res["mutation_performed"])
        self.assertTrue(layer.verify_identity("P-1001", "Alvarez").value["verified"])
        change = {"kind": "booked", "patient_id": "P-1001", "slot": "2027-01-12T09:00"}
        before = cal.snapshot()
        obs = layer.mutate(change)
        self.assertFalse(obs.ok)
        self.assertEqual(obs.error, "call_ended")
        self.assertEqual(cal.snapshot(), before)

    def test_each_end_reason_marks_call_ended(self):
        for reason in END_REASONS:
            layer, _, rec = _make_layer()
            loop = loop_mod.TurnLoop(
                FakeSTT([]), FakeTTS(), layer, datetime.date(2027, 1, 7), rec
            )
            loop.end(reason)
            self.assertTrue(loop.ended, reason)
            self.assertEqual(loop.end_reason, reason)
            self.assertTrue(layer.call_ended, reason)

    def test_step_limit_marks_call_ended(self):
        layer, cal, rec = _make_layer()

        class _EndlessSTT:
            def listen(self):
                return {"kind": "event", "event": "stt_low_confidence"}

        loop = loop_mod.TurnLoop(
            _EndlessSTT(), FakeTTS(), layer, datetime.date(2027, 1, 7), rec
        )
        orig = loop_mod.MAX_STEPS
        try:
            loop_mod.MAX_STEPS = 2
            res = loop.run()
        finally:
            loop_mod.MAX_STEPS = orig
        self.assertIsNone(res["end_reason"])
        self.assertTrue(layer.call_ended)
        change = _prepare_confirmed_change(layer)
        before = cal.snapshot()
        obs = layer.mutate(change)
        self.assertFalse(obs.ok)
        self.assertEqual(obs.error, "call_ended")
        self.assertEqual(cal.snapshot(), before)

    def test_exception_leaving_run_still_marks_call_ended(self):
        layer, _, rec = _make_layer()
        loop = loop_mod.TurnLoop(
            FakeSTT([]), FakeTTS(), layer, datetime.date(2027, 1, 7), rec
        )
        loop._adapter = lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("boom"))
        with self.assertRaises(RuntimeError):
            loop.run()
        self.assertTrue(layer.call_ended)


if __name__ == "__main__":
    unittest.main()
