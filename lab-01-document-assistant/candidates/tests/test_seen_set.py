#!/usr/bin/env python3
"""Tests for candidates/seen_set.py (interface I4)."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

_TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
_CANDIDATES_DIR = os.path.dirname(_TESTS_DIR)
_LAB_DIR = os.path.dirname(_CANDIDATES_DIR)
if _CANDIDATES_DIR not in sys.path:
    sys.path.insert(0, _CANDIDATES_DIR)

import seen_set  # noqa: E402


class SeenSetTests(unittest.TestCase):
    def test_load_seen_set_has_16_answerable_then_30_heldout(self):
        loaded = seen_set.load_seen_set(_LAB_DIR)
        self.assertEqual(loaded["test_set_id"], "lab01-seen46-wp4c")
        questions = loaded["questions"]
        self.assertEqual(len(questions), 46)
        self.assertEqual(
            [question["id"] for question in questions[:16]],
            [f"Q{index:02d}" for index in range(1, 17)],
        )
        self.assertEqual(
            [question["id"] for question in questions[16:]],
            [f"H{index:02d}" for index in range(1, 31)],
        )
        self.assertEqual(len({q["id"] for q in questions}), 46)
        self.assertTrue(all(q["answerable"] is True for q in questions))
        # The unanswerable Q17..Q20 are excluded.
        self.assertNotIn("Q17", {q["id"] for q in questions})
        self.assertNotIn("Q20", {q["id"] for q in questions})
        # Each question dict is unchanged from its source file.
        with open(os.path.join(_LAB_DIR, "tests", "test-set.json"), encoding="utf-8") as f:
            source_seen = json.load(f)
        with open(
            os.path.join(_LAB_DIR, "tests", "test-set-heldout.json"), encoding="utf-8"
        ) as f:
            source_heldout = json.load(f)
        source_seen_by_id = {q["id"]: q for q in source_seen["questions"]}
        source_heldout_by_id = {q["id"]: q for q in source_heldout["questions"]}
        for question in questions[:16]:
            self.assertEqual(question, source_seen_by_id[question["id"]])
        for question in questions[16:]:
            self.assertEqual(question, source_heldout_by_id[question["id"]])

    def test_load_seen_set_rejects_wrong_seen_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            tests_dir = os.path.join(tmp, "tests")
            os.makedirs(tests_dir)
            with open(os.path.join(_LAB_DIR, "tests", "test-set.json"), "rb") as f:
                raw = f.read()
            corrupted = raw[:-1] + (b"X" if raw[-1:] != b"X" else b"Y")
            with open(os.path.join(tests_dir, "test-set.json"), "wb") as f:
                f.write(corrupted)
            shutil.copyfile(
                os.path.join(_LAB_DIR, "tests", "test-set-heldout.json"),
                os.path.join(tests_dir, "test-set-heldout.json"),
            )
            with self.assertRaises(ValueError) as ctx:
                seen_set.load_seen_set(tmp)
            self.assertIn("sha256 mismatch", str(ctx.exception))

    def test_load_seen_set_rejects_wrong_heldout_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            tests_dir = os.path.join(tmp, "tests")
            os.makedirs(tests_dir)
            shutil.copyfile(
                os.path.join(_LAB_DIR, "tests", "test-set.json"),
                os.path.join(tests_dir, "test-set.json"),
            )
            with open(os.path.join(_LAB_DIR, "tests", "test-set-heldout.json"), "rb") as f:
                raw = f.read()
            corrupted = raw[:-1] + (b"X" if raw[-1:] != b"X" else b"Y")
            with open(os.path.join(tests_dir, "test-set-heldout.json"), "wb") as f:
                f.write(corrupted)
            with self.assertRaises(ValueError) as ctx:
                seen_set.load_seen_set(tmp)
            self.assertIn("sha256 mismatch", str(ctx.exception))

    def test_load_seen_set_rejects_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                seen_set.load_seen_set(tmp)

    def test_load_fresh_set_checks_hash_before_parsing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tests_dir = os.path.join(tmp, "tests")
            os.makedirs(tests_dir)
            # Invalid JSON, but the wrong hash must be reported before JSON
            # parsing is ever attempted.  This synthetic file is not the real
            # tested test-set-fresh.json.
            with open(os.path.join(tests_dir, "test-set-fresh.json"), "wb") as f:
                f.write(b"this is not json")
            with self.assertRaises(ValueError) as ctx:
                seen_set.load_fresh_set(tmp)
            self.assertIn("sha256 mismatch", str(ctx.exception))

    def test_load_fresh_set_success_path_with_patched_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            tests_dir = os.path.join(tmp, "tests")
            os.makedirs(tests_dir)
            payload = json.dumps(
                {
                    "test_set_id": "synthetic-fresh",
                    "questions": [
                        {"id": "F01", "question": "synthetic", "answerable": True}
                    ],
                }
            ).encode("utf-8")
            with open(os.path.join(tests_dir, "test-set-fresh.json"), "wb") as f:
                f.write(payload)
            synthetic_hash = hashlib.sha256(payload).hexdigest()
            with mock.patch.object(
                seen_set, "FRESH_TEST_SET_SHA256", synthetic_hash
            ):
                loaded = seen_set.load_fresh_set(tmp)
            self.assertEqual(loaded["test_set_id"], "synthetic-fresh")
            self.assertEqual(loaded["questions"][0]["id"], "F01")

    def test_store_corpus_hashes_preserves_order(self):
        records = [
            {"id": "a", "text_sha256": "hash-a"},
            {"id": "b", "text_sha256": "hash-b"},
        ]
        self.assertEqual(
            seen_set.store_corpus_hashes(records), ["hash-a", "hash-b"]
        )
        with self.assertRaises(ValueError):
            seen_set.store_corpus_hashes([{"id": "a"}])


if __name__ == "__main__":
    unittest.main()
