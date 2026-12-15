#!/usr/bin/env python3
"""Seen-set, fresh-set and corpus-hash helpers for WP-4c steps 4 and 5.

The pre-registration (docs/engineering/wp4c-preregistration.md, section 1)
fixes the seen set as the 16 answerable questions of tests/test-set.json
followed by the 30 questions of tests/test-set-heldout.json, and the fresh set
as tests/test-set-fresh.json with its sealed sha256.  This module verifies the
pinned sha256 of each file BEFORE parsing it; any mismatch raises ValueError.

The fresh set is only loaded by run_step5.py.  This module never reads it at
import time and no helper here opens it unless load_fresh_set is called.

Standard library only.
"""

from __future__ import annotations

import hashlib
import json
import os
from typing import Any

# Full sha256 values fixed in wp4c-preregistration.md section 1.
SEEN_TEST_SET_ID = "lab01-seen46-wp4c"
SEEN_TEST_SET_SHA256 = (
    "5301e8f94a3aafebf290f481ad1364c8d4961c244b80bcdc98466b59f4e7e1d4"
)
HELDOUT_TEST_SET_SHA256 = (
    "9a44ae4f8191e51830bfe0a192208caa6bd8b548efca8a1a0bcabf1789198fad"
)
FRESH_TEST_SET_SHA256 = (
    "f38c932b1ecc72091a5849713e662a5e9a87016597e8e862110dfbc057df7465"
)


def _read_verified_file(path: str, expected_sha256: str, label: str) -> bytes:
    """Read ``path`` and verify its sha256 before any parsing happens.

    Raises ValueError when the file cannot be read, when its sha256 does not
    match the pinned value, or when the pinned value itself is malformed.
    """
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
    except OSError as exc:
        raise ValueError(f"cannot read {label} {path}: {exc}") from exc
    actual = hashlib.sha256(raw).hexdigest()
    if actual != expected_sha256:
        raise ValueError(
            f"sha256 mismatch for {label} {path}: expected {expected_sha256}, "
            f"got {actual}"
        )
    return raw


def _parse_json_object(raw: bytes, path: str, label: str) -> dict:
    """Decode UTF-8 JSON and require a JSON object; raise ValueError otherwise."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{label} {path} is not valid UTF-8: {exc}") from exc
    try:
        parsed: Any = json.loads(text)
    except (json.JSONDecodeError, ValueError) as exc:
        raise ValueError(f"{label} {path} is not valid JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValueError(f"{label} {path} is not a JSON object")
    return parsed


def _questions_of(data: dict, label: str) -> list[dict]:
    """Return the ``questions`` list of a test-set object after basic checks."""
    questions = data.get("questions")
    if not isinstance(questions, list):
        raise ValueError(f"{label} has no questions list")
    for index, question in enumerate(questions):
        if not isinstance(question, dict):
            raise ValueError(f"{label} question {index} is not an object")
        if not isinstance(question.get("id"), str):
            raise ValueError(f"{label} question {index} has no string id")
    return questions


def load_seen_set(lab_dir: str | os.PathLike) -> dict:
    """Load the 46-question seen set: 16 answerable + 30 held-out questions.

    Both source files are verified against the sha256 values pinned in the
    pre-registration before they are parsed.  The 16 answerable questions of
    tests/test-set.json (Q01..Q16; Q17..Q20 are unanswerable and excluded)
    come first, then the 30 questions of tests/test-set-heldout.json.  Each
    question dict is returned exactly as it appears in its source file.

    Returns ``{"test_set_id": "lab01-seen46-wp4c", "questions": [...]}``.
    Raises ValueError for a missing file, hash mismatch, bad JSON, wrong
    counts or duplicate question ids.
    """
    tests_dir = os.path.join(os.fspath(lab_dir), "tests")

    seen_path = os.path.join(tests_dir, "test-set.json")
    seen_raw = _read_verified_file(seen_path, SEEN_TEST_SET_SHA256, "seen test set")
    seen_data = _parse_json_object(seen_raw, seen_path, "seen test set")
    seen_questions = _questions_of(seen_data, "seen test set")
    answerable = [
        question for question in seen_questions if question.get("answerable") is True
    ]
    if len(answerable) != 16:
        raise ValueError(
            f"seen test set has {len(answerable)} answerable questions; expected 16"
        )

    heldout_path = os.path.join(tests_dir, "test-set-heldout.json")
    heldout_raw = _read_verified_file(
        heldout_path, HELDOUT_TEST_SET_SHA256, "held-out test set"
    )
    heldout_data = _parse_json_object(heldout_raw, heldout_path, "held-out test set")
    heldout_questions = _questions_of(heldout_data, "held-out test set")
    if len(heldout_questions) != 30:
        raise ValueError(
            f"held-out test set has {len(heldout_questions)} questions; expected 30"
        )
    for question in heldout_questions:
        if question.get("answerable") is not True:
            raise ValueError(
                f"held-out question {question.get('id')!r} is not answerable"
            )

    questions = answerable + heldout_questions
    seen_ids: set[str] = set()
    for question in questions:
        qid = question["id"]
        if qid in seen_ids:
            raise ValueError(f"duplicate seen-set question id: {qid!r}")
        seen_ids.add(qid)

    return {
        "test_set_id": SEEN_TEST_SET_ID,
        "questions": questions,
    }


def load_fresh_set(lab_dir: str | os.PathLike) -> dict:
    """Load the sealed fresh set after checking its sha256 BEFORE parsing.

    Raises ValueError when the file is missing, when its sha256 differs from
    f38c932b... (the sealed value fixed in the pre-registration), or when the
    verified bytes are not a JSON object.
    """
    path = os.path.join(os.fspath(lab_dir), "tests", "test-set-fresh.json")
    raw = _read_verified_file(path, FRESH_TEST_SET_SHA256, "fresh test set")
    data = _parse_json_object(raw, path, "fresh test set")
    # The 30 questions live under "questions"; check the shape without opening
    # or inspecting any question text here.
    _questions_of(data, "fresh test set")
    return data


def store_corpus_hashes(records: Any) -> list[str]:
    """Return the ``text_sha256`` of every store record, in store order."""
    hashes: list[str] = []
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise ValueError(f"record {index} is not an object")
        text_sha = record.get("text_sha256")
        if not isinstance(text_sha, str):
            raise ValueError(f"record {index} has no string text_sha256")
        hashes.append(text_sha)
    return hashes
