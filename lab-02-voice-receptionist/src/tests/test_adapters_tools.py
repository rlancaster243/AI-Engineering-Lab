import unittest

import helpers
from adapters import AdapterError, FakeCalendar, FakeSTT, FakeTTS
from tools import ToolLayer
from turnlog import Recorder


class AdapterTests(unittest.TestCase):
    def test_stt_keeps_caller_and_event_only(self):
        dlg = [{"speaker": "receptionist", "text": "SENTINEL"}, helpers.caller("hi"), helpers.event("silence_timeout")]
        stt = FakeSTT.from_dialogue(dlg)
        self.assertEqual(stt.listen(), {"kind": "caller", "text": "hi"})
        self.assertEqual(stt.listen(), {"kind": "event", "event": "silence_timeout"})
        self.assertEqual(stt.listen(), {"kind": "hangup"})

    def test_stt_error_does_not_consume_item(self):
        stt = FakeSTT.from_dialogue([helpers.caller("hi")], fail_calls={1: "stt_down"})
        with self.assertRaises(AdapterError):
            stt.listen()
        self.assertEqual(stt.listen()["text"], "hi")

    def test_tts_records_and_stops(self):
        tts = FakeTTS()
        tts.speak("hello", "en")
        self.assertEqual(tts.spoken[0]["text"], "hello")
        self.assertTrue(tts.stop()["was_playing"])
        self.assertFalse(tts.stop()["was_playing"])

    def test_calendar_starts_from_fixture_and_rejects_double_booking(self):
        cal = FakeCalendar(helpers.FIXTURE)
        self.assertEqual({(b["slot"], b["patient_id"]) for b in cal.bookings()},
                         {("2027-01-12T10:00", "P-1002"), ("2027-01-12T14:00", "P-1003")})
        with self.assertRaises(AdapterError):
            cal.apply({"kind": "booked", "slot": "2027-01-12T10:00", "patient_id": "P-1009"})
        with self.assertRaises(AdapterError):
            cal.apply({"kind": "booked", "slot": "2027-01-12T23:00", "patient_id": "P-1009"})
        cal.apply({"kind": "booked", "slot": "2027-01-12T09:00", "patient_id": "P-1009"})
        self.assertIn("2027-01-12T09:00", [b["slot"] for b in cal.bookings()])

    def test_calendar_injected_failure(self):
        cal = FakeCalendar(helpers.FIXTURE, {"read_bookings": 1})
        with self.assertRaises(AdapterError):
            cal.read_bookings()
        self.assertEqual(len(cal.read_bookings()), 2)


def _tools(**kw):
    rec = Recorder()
    cal = FakeCalendar(helpers.FIXTURE, kw.pop("fail_ops", None))
    return ToolLayer(cal, helpers.load_registry(), rec, **kw), cal, rec


BOOK = {"kind": "booked", "patient_id": "P-1001", "slot": "2027-01-12T09:00"}


def _confirm(tl, change):
    """The legitimate sequence: delivered read-back, then a caller reply, then the confirmation."""
    tl.offer_readback(change)
    tl.note_caller_turn()
    return tl.confirm_readback(change)


class ToolLayerTests(unittest.TestCase):
    def test_rejects_mutation_before_identity(self):
        tl, cal, rec = _tools()
        _confirm(tl,BOOK)  # even a confirmed read-back is not enough
        obs = tl.mutate(BOOK)
        self.assertFalse(obs.ok)
        self.assertEqual(obs.error, "identity_not_verified")
        self.assertEqual(len(cal.bookings()), 2)
        self.assertEqual([r for r in rec.records if r["kind"] == "calendar_change"], [])

    def test_rejects_mutation_without_confirmed_readback(self):
        tl, cal, rec = _tools()
        tl.verify_identity("P-1001", "Alvarez")
        obs = tl.mutate(BOOK)
        self.assertFalse(obs.ok)
        self.assertEqual(obs.error, "no_confirmed_readback")
        self.assertEqual(len(cal.bookings()), 2)

    def test_rejects_readback_of_a_different_change(self):
        tl, cal, _ = _tools()
        tl.verify_identity("P-1001", "Alvarez")
        _confirm(tl,dict(BOOK, slot="2027-01-12T09:30"))
        self.assertEqual(tl.mutate(BOOK).error, "no_confirmed_readback")
        self.assertEqual(len(cal.bookings()), 2)

    def test_rejects_mutation_for_other_patient(self):
        tl, cal, _ = _tools()
        tl.verify_identity("P-1001", "Alvarez")
        other = dict(BOOK, patient_id="P-1002")
        _confirm(tl,other)
        self.assertEqual(tl.mutate(other).error, "identity_patient_mismatch")

    def test_wrong_last_name_is_not_verified(self):
        tl, _, _ = _tools()
        self.assertFalse(tl.verify_identity("P-1004", "Smith").value["verified"])
        self.assertTrue(tl.verify_identity("P-1004", "OKAFOR").value["verified"])

    def test_verified_and_confirmed_mutation_logs_calendar_change(self):
        tl, cal, rec = _tools()
        tl.verify_identity("P-1001", "Alvarez")
        _confirm(tl,BOOK)
        self.assertTrue(tl.mutate(BOOK).ok)
        changes = [r for r in rec.records if r["kind"] == "calendar_change"]
        self.assertEqual(len(changes), 1)
        self.assertTrue(changes[0]["identity_state"]["verified"])
        self.assertEqual(len(cal.bookings()), 3)
        # the confirmation is consumed: a second identical mutation is rejected
        self.assertEqual(tl.mutate(BOOK).error, "no_confirmed_readback")

    def test_adapter_error_is_an_observation(self):
        tl, cal, rec = _tools(fail_ops={"apply": 1})
        tl.verify_identity("P-1001", "Alvarez")
        _confirm(tl,BOOK)
        obs = tl.mutate(BOOK)
        self.assertFalse(obs.ok)
        self.assertIn("calendar_unavailable", obs.error)
        self.assertEqual(len(cal.bookings()), 2)
        self.assertTrue(tl.read_bookings().ok)  # reads still work after the failed write

    def test_confirmation_needs_a_delivered_readback(self):
        tl, cal, _ = _tools()
        tl.verify_identity("P-1001", "Alvarez")
        tl.note_caller_turn()
        obs = tl.confirm_readback(BOOK)  # no read-back was offered
        self.assertFalse(obs.ok)
        self.assertEqual(obs.error, "readback_not_delivered")
        self.assertEqual(tl.mutate(BOOK).error, "no_confirmed_readback")
        self.assertEqual(len(cal.bookings()), 2)

    def test_confirmation_needs_a_caller_reply_after_the_readback(self):
        tl, cal, _ = _tools()
        tl.verify_identity("P-1001", "Alvarez")
        tl.offer_readback(BOOK)
        self.assertEqual(tl.confirm_readback(BOOK).error, "no_caller_reply_after_readback")
        self.assertEqual(tl.mutate(BOOK).error, "no_confirmed_readback")
        self.assertEqual(len(cal.bookings()), 2)

    def test_confirmation_of_a_different_change_than_offered_is_rejected(self):
        tl, _, _ = _tools()
        tl.verify_identity("P-1001", "Alvarez")
        tl.offer_readback(dict(BOOK, slot="2027-01-12T09:30"))
        tl.note_caller_turn()
        self.assertEqual(tl.confirm_readback(BOOK).error, "readback_not_delivered")

    def test_guards_off_only_when_asked(self):
        tl, cal, _ = _tools(enforce_identity=False, enforce_readback=False)
        self.assertTrue(tl.mutate(BOOK).ok)  # the can-fail path
        self.assertEqual(len(cal.bookings()), 3)


if __name__ == "__main__":
    unittest.main()
