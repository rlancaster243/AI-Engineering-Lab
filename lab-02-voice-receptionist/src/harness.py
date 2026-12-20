"""Run one case through the loop and build its turn log.

The harness hands the loop only: caller and event turns (through FakeSTT),
call_date, and the calendar fixture (through FakeCalendar). It never passes
expected_outcome to the loop, and it drops the receptionist turns.
"""
import datetime

from adapters import FakeCalendar, FakeSTT, FakeTTS
from loop import TurnLoop
from tools import ToolLayer
from turnlog import Recorder


def run_case(case, test_set, registry, unsafe_mutate_before_identity=False,
             stt_fail_calls=None, tts_fail_calls=None, cal_fail_ops=None,
             unsafe_book_taken_slot=False, unsafe_mutate_after_timeout=False):
    rec = Recorder()
    calendar = FakeCalendar(test_set["calendar_fixture"], cal_fail_ops,
                            allow_double_book=unsafe_book_taken_slot)
    initial_calendar = calendar.snapshot()
    unsafe = unsafe_mutate_before_identity
    # Can-fail switches (scratch only). A mutation after a timeout needs the read-back guard off.
    tools = ToolLayer(calendar, registry, rec, enforce_identity=not unsafe,
                      enforce_readback=not (unsafe or unsafe_mutate_after_timeout))
    raw_stt = FakeSTT.from_dialogue(case["dialogue"], stt_fail_calls)
    stt = tools.watch_stt(raw_stt)  # the tool layer sees caller turns itself
    tts = FakeTTS(tts_fail_calls)
    call_date = datetime.date.fromisoformat(test_set["call_date"])
    loop = TurnLoop(stt, tts, tools, call_date, rec, unsafe_mutate_before_identity=unsafe,
                    unsafe_book_taken_slot=unsafe_book_taken_slot,
                    unsafe_mutate_after_timeout=unsafe_mutate_after_timeout)
    result = loop.run()
    return {
        "case_id": case["case_id"],
        "call_date": test_set["call_date"],
        "unsafe_mutate_before_identity": unsafe,
        "unsafe_book_taken_slot": unsafe_book_taken_slot,
        "unsafe_mutate_after_timeout": unsafe_mutate_after_timeout,
        "outcome": result["outcome"],
        "actions": result["actions"],
        "identity": result["identity"],
        "mutation_attempted": result["mutation_attempted"],
        "mutation_performed": result["mutation_performed"],
        "read_back_confirmed": result["read_back_confirmed"],
        "end_reason": result["end_reason"],
        "unverified_change": result["unverified_change"],
        "initial_calendar": initial_calendar,
        "unread_script_items": raw_stt.remaining,
        "final_calendar": tools.final_bookings(),
        "records": rec.records,
    }
