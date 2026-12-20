import os
import sys

sys.dont_write_bytecode = True
SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if SRC not in sys.path:
    sys.path.insert(0, SRC)

import json  # noqa: E402

import tools  # noqa: E402

TEST_SET_PATH = os.path.join(SRC, "..", "tests", "caller-test-set.json")
PATIENTS_PATH = os.path.join(SRC, "patients.json")

FIXTURE = {
    "timezone": "America/Chicago",
    "slot_minutes": 30,
    "open_slots": ["2027-01-12T09:00", "2027-01-12T09:30", "2027-01-12T10:00", "2027-01-12T14:00"],
    "bookings": [{"slot": "2027-01-12T10:00", "patient_id": "P-1002"},
                 {"slot": "2027-01-12T14:00", "patient_id": "P-1003"}],
}


def load_test_set():
    with open(TEST_SET_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def load_registry():
    return tools.load_registry(PATIENTS_PATH)


def mini_set(dialogue, case_id="X-01"):
    """A tiny synthetic test set and case, for loop tests."""
    case = {"case_id": case_id, "dialogue": dialogue}
    return {"call_date": "2027-01-07", "calendar_fixture": FIXTURE, "cases": [case]}, case


def caller(text):
    return {"speaker": "caller", "text": text}


def event(name):
    return {"speaker": "event", "event": name}
