"""Synthetic can-pass/can-fail tests for the --fresh mode of verify_test_set.py.

Standard library only. Every fixture is built in a temporary directory; the real
tests/test-set-fresh.json does not exist and is never touched.
"""

import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_HARNESS_DIR = Path(__file__).resolve().parents[1]
VERIFY = _HARNESS_DIR / "verify_test_set.py"
HEADINGS = [
    "STORY OF THE DOOR",
    "SEARCH FOR MR. HYDE",
    "DR. JEKYLL WAS QUITE AT EASE",
    "THE CAREW MURDER CASE",
    "INCIDENT OF THE LETTER",
]
KINDS = ["character", "event", "setting", "dialogue"]
N_PARAS = 20
CHUNK_PREFIX = "pg43-chapters-1-5"


def _sha(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _paragraph_text(chapter, paragraph):
    if (chapter, paragraph) == (1, 15):
        return (
            "Chapter one paragraph fifteen unique marker c1p15 carries a short "
            "gold passage of exactly twenty two words for this fresh synthetic test."
        )
    return (
        f"Chapter {chapter} paragraph {paragraph} begins with a unique marker "
        f"c{chapter}p{paragraph} and continues with enough ordinary words to make "
        f"this synthetic gold passage comfortably longer than the twenty word "
        f"minimum required for a fresh question while staying unique in the book."
    )


def _gold_for(meta):
    return {
        "book": "The Strange Case of Dr. Jekyll and Mr. Hyde",
        "gutenberg_id": 43,
        "chapter": meta["chapter"],
        "chapter_title": meta["chapter_title"],
        "paragraph_in_chapter": meta["paragraph_in_chapter"],
        "file": "tests/corpus/pg43-chapters-1-5.txt",
        "line_start": meta["line_start"],
        "line_end": meta["line_end"],
        "text": meta["text"],
    }


def _qtext(prefix, idx, chapter, paragraph):
    return (
        f"{prefix} question {idx:02d} asks about the unique marker "
        f"c{chapter}p{paragraph}?"
    )


def _fresh_question(paras, idx, chapter, paragraph, qid=None, kind=None):
    meta = paras[(chapter, paragraph)]
    if kind is None:
        kind = KINDS[(idx - 1) % len(KINDS)]
    if qid is None:
        qid = f"F{idx:02d}"
    return {
        "id": qid,
        "answerable": True,
        "question": _qtext("Fresh", idx, chapter, paragraph),
        "kind": kind,
        "reference_answer_note": f"Fresh reference answer note {idx:02d}.",
        "gold_passage": _gold_for(meta),
        "gold_chunk_id": f"{CHUNK_PREFIX}:{chapter:02d}:{paragraph:03d}",
    }


def _heldout_question(paras, idx, chapter, paragraph):
    meta = paras[(chapter, paragraph)]
    return {
        "id": f"H{idx:02d}",
        "answerable": True,
        "question": _qtext("Heldout", idx, chapter, paragraph),
        "kind": KINDS[(idx - 1) % len(KINDS)],
        "reference_answer_note": f"Held-out reference answer note {idx:02d}.",
        "gold_passage": _gold_for(meta),
        "gold_chunk_id": f"{CHUNK_PREFIX}:{chapter:02d}:{paragraph:03d}",
    }


def _original_question(paras, idx, chapter, paragraph):
    meta = paras[(chapter, paragraph)]
    return {
        "id": f"Q{idx:02d}",
        "answerable": True,
        "question": _qtext("Original", idx, chapter, paragraph),
        "kind": KINDS[(idx - 1) % len(KINDS)],
        "reference_answer_note": f"Original reference answer note {idx:02d}.",
        "gold_passage": _gold_for(meta),
    }


def _unanswerable_question(paras, idx, chapter, paragraph):
    meta = paras[(chapter, paragraph)]
    return {
        "id": f"Q{idx:02d}",
        "answerable": False,
        "question": _qtext("Original unanswerable", idx, chapter, paragraph),
        "kind": KINDS[(idx - 1) % len(KINDS)],
        "reference_answer_note": f"Original unanswerable reference note {idx:02d}.",
        "gold_passage": None,
        "near_miss_passage": _gold_for(meta),
        "absence_scope": "full_book",
        "absence_terms": ["Zzzznotinthebook"],
        "absence_regex": [],
    }


def _write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def build_lab(lab):
    """Create a small complete synthetic lab directory; return paths and data."""
    paras = {}
    lines = []
    for chapter in range(1, 6):
        lines.append(HEADINGS[chapter - 1])
        lines.append("")
        for paragraph in range(1, N_PARAS + 1):
            text = _paragraph_text(chapter, paragraph)
            line_no = len(lines) + 1
            lines.append(text)
            lines.append("")
            paras[(chapter, paragraph)] = {
                "chapter": chapter,
                "chapter_title": HEADINGS[chapter - 1],
                "paragraph_in_chapter": paragraph,
                "line_start": line_no,
                "line_end": line_no,
                "text": text,
            }
    excerpt = "\n".join(lines)
    full_text = excerpt[:-1] if excerpt.endswith("\n") else excerpt
    excerpt_bytes = excerpt.encode("utf-8")
    full_bytes = full_text.encode("utf-8")
    full_lines = full_text.split("\n")

    corpus_meta = {
        "corpus_id": "pg43-chapters-1-5",
        "gutenberg_id": 43,
        "title": "The Strange Case of Dr. Jekyll and Mr. Hyde",
        "author": "Robert Louis Stevenson",
        "source_url": "https://www.gutenberg.org/cache/epub/43/pg43.txt",
        "raw_sha256": "0" * 64,
        "raw_bytes": len(full_bytes),
        "catalog": "synthetic",
        "cleaning": "synthetic",
        "cleaned_text_sha256": _sha(full_bytes),
        "cleaned_text_words": len(full_text.split()),
        "cleaned_text_lines": len(full_lines),
        "excerpt": {
            "sha256": _sha(excerpt_bytes),
            "words": len(excerpt.split()),
            "cleaned_text_line_start": 1,
            "cleaned_text_line_end": len(full_lines),
        },
        "full_text": {
            "sha256": _sha(full_bytes),
            "bytes": len(full_bytes),
            "words": len(full_text.split()),
            "lines": len(full_lines),
        },
    }

    (lab / "tests" / "corpus").mkdir(parents=True)
    (lab / "chunker" / "output").mkdir(parents=True)
    (lab / "docs" / "engineering").mkdir(parents=True)
    (lab / "tests" / "corpus" / "pg43-chapters-1-5.txt").write_bytes(excerpt_bytes)
    (lab / "tests" / "corpus" / "pg43-cleaned-full.txt").write_bytes(full_bytes)

    chunk_lines = []
    for chapter in range(1, 6):
        for paragraph in range(1, N_PARAS + 1):
            record = {
                "id": f"{CHUNK_PREFIX}:{chapter:02d}:{paragraph:03d}",
                "text_sha256": _sha(paras[(chapter, paragraph)]["text"]),
            }
            chunk_lines.append(json.dumps(record, ensure_ascii=False))
    chunk_path = lab / "chunker" / "output" / f"{CHUNK_PREFIX}.chunks.jsonl"
    chunk_path.write_text("\n".join(chunk_lines) + "\n", encoding="utf-8")

    orig_keys = [(1, 1), (1, 2), (1, 3), (1, 4),
                 (2, 1), (2, 2), (2, 3),
                 (3, 1), (3, 2), (3, 3),
                 (4, 1), (4, 2), (4, 3),
                 (5, 1), (5, 2), (5, 3)]
    heldout_keys = ([(1, p) for p in range(5, 11)]
                    + [(2, p) for p in range(4, 10)]
                    + [(3, p) for p in range(4, 10)]
                    + [(4, p) for p in range(4, 10)]
                    + [(5, p) for p in range(4, 10)])
    fresh_keys = ([(1, p) for p in range(11, 16)]
                  + [(2, p) for p in range(10, 15)]
                  + [(3, p) for p in range(10, 15)]
                  + [(4, p) for p in range(10, 15)]
                  + [(5, p) for p in range(10, 15)])
    near_miss_keys = [(1, 16), (1, 17), (1, 18), (1, 19)]

    original_questions = [
        _original_question(paras, i, ch, p)
        for i, (ch, p) in enumerate(orig_keys, 1)
    ]
    original_questions += [
        _unanswerable_question(paras, 17 + j, ch, p)
        for j, (ch, p) in enumerate(near_miss_keys)
    ]
    test_set = {
        "test_set_id": "lab01-ts-synthetic",
        "work_packet": "WP-1",
        "status": "synthetic",
        "corpus": corpus_meta,
        "passage_granularity": "paragraph-level",
        "counts": {"total": 20, "answerable": 16, "unanswerable": 4},
        "questions": original_questions,
    }
    _write_json(lab / "tests" / "test-set.json", test_set)

    heldout = {
        "test_set_id": "lab01-heldout-synthetic",
        "work_packet": "WP-4b",
        "status": "synthetic held-out",
        "corpus": copy.deepcopy(corpus_meta),
        "passage_granularity": "paragraph-level",
        "counts": {"total": 30, "answerable": 30, "unanswerable": 0},
        "questions": [
            _heldout_question(paras, i, ch, p)
            for i, (ch, p) in enumerate(heldout_keys, 1)
        ],
    }
    heldout_path = lab / "tests" / "test-set-heldout.json"
    _write_json(heldout_path, heldout)

    fresh = {
        "test_set_id": "lab01-fresh-1",
        "work_packet": "WP-4c",
        "status": "synthetic fresh",
        "corpus": copy.deepcopy(corpus_meta),
        "passage_granularity": "paragraph-level",
        "counts": {"total": 25, "answerable": 25, "unanswerable": 0},
        "questions": [
            _fresh_question(paras, i, ch, p)
            for i, (ch, p) in enumerate(fresh_keys, 1)
        ],
    }
    fresh_path = lab / "tests" / "test-set-fresh.json"
    fresh_bytes = (json.dumps(fresh, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    fresh_path.write_bytes(fresh_bytes)
    doc_path = lab / "docs" / "engineering" / "lab01-wp4c-fresh-set.md"
    doc_path.write_text(
        "# WP-4c fresh set\n\n"
        f"SHA256 (tests/test-set-fresh.json): {_sha(fresh_bytes)}\n",
        encoding="utf-8",
    )
    return {
        "lab": lab,
        "paras": paras,
        "test_set": test_set,
        "heldout": heldout,
        "fresh": fresh,
        "heldout_path": heldout_path,
        "fresh_path": fresh_path,
        "doc_path": doc_path,
        "chunk_path": chunk_path,
    }


def write_fresh(fixture, fresh_data, update_seal=True):
    fresh_bytes = (json.dumps(fresh_data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    fixture["fresh_path"].write_bytes(fresh_bytes)
    if update_seal:
        fixture["doc_path"].write_text(
            "# WP-4c fresh set\n\n"
            f"SHA256 (tests/test-set-fresh.json): {_sha(fresh_bytes)}\n",
            encoding="utf-8",
        )
    return fresh_bytes


def run_verifier(fixture, *extra):
    return subprocess.run(
        [sys.executable, "-B", str(VERIFY), str(fixture["lab"]), *map(str, extra)],
        capture_output=True,
        text=True,
    )


class FreshVerifierTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.fx = build_lab(Path(self._tmp.name) / "lab")

    def mutate(self, change, update_seal=True):
        data = copy.deepcopy(self.fx["fresh"])
        change(data)
        write_fresh(self.fx, data, update_seal=update_seal)
        return data

    def run_fresh(self, expected_fail=None, expected_pass=None):
        proc = run_verifier(self.fx, "--fresh", self.fx["fresh_path"])
        combined = proc.stdout + "\n" + proc.stderr
        self.assertNotIn("Traceback", combined)
        if expected_fail is None:
            self.assertEqual(proc.returncode, 0, combined)
            self.assertEqual(proc.stderr, "", combined)
        else:
            self.assertEqual(proc.returncode, 1, combined)
            lines = [line for line in proc.stdout.splitlines()
                     if line.startswith("fresh FAIL") and expected_fail in line]
            self.assertTrue(lines, combined)
            self.assertIn(" -- ", lines[0])
        if expected_pass is not None:
            self.assertIn(expected_pass, proc.stdout)
        return proc

    # ---- passing case and unchanged-without---fresh ----

    def test_passing_fixture_with_fresh_exits_0(self):
        proc = self.run_fresh(expected_pass="per-chapter question counts")
        lines = proc.stdout.splitlines()
        fresh_lines = [line for line in lines if line.startswith("fresh ")]
        self.assertTrue(fresh_lines)
        self.assertTrue(any(line.startswith("fresh PASS") for line in fresh_lines))
        self.assertFalse(any(line.startswith("fresh FAIL") for line in fresh_lines))
        self.assertIn("chapter 1: 5, chapter 2: 5, chapter 3: 5, "
                      "chapter 4: 5, chapter 5: 5", proc.stdout)
        # The fixture deliberately includes one 22-word fresh gold (< 25, >= 20).
        self.assertEqual(lines[-1].split("SUMMARY: ")[1].split(" PASS")[1],
                         ", 0 FAIL")

    def test_without_fresh_output_unchanged(self):
        plain = run_verifier(self.fx)
        self.assertEqual(plain.returncode, 0, plain.stdout + plain.stderr)
        self.assertEqual(plain.stderr, "")
        plain_lines = plain.stdout.splitlines()
        self.assertFalse(any(line.startswith("fresh ") for line in plain_lines))
        self.assertTrue(plain_lines[-1].startswith("SUMMARY: "))

        held = run_verifier(self.fx, "--heldout", self.fx["heldout_path"])
        self.assertEqual(held.returncode, 0, held.stdout + held.stderr)
        held_lines = held.stdout.splitlines()
        self.assertFalse(any(line.startswith("fresh ") for line in held_lines))
        self.assertEqual(held_lines[:len(plain_lines) - 1], plain_lines[:-1])

        both = run_verifier(self.fx, "--heldout", self.fx["heldout_path"],
                            "--fresh", self.fx["fresh_path"])
        self.assertEqual(both.returncode, 0, both.stdout + both.stderr)
        both_lines = both.stdout.splitlines()
        self.assertEqual(both_lines[:len(held_lines) - 1], held_lines[:-1])
        fresh_section = both_lines[len(held_lines) - 1:-1]
        self.assertTrue(fresh_section)
        self.assertTrue(all(line.startswith("fresh ") for line in fresh_section))
        self.assertTrue(both_lines[-1].startswith("SUMMARY: "))

    # ---- check 1: root/schema/corpus/counts ----

    def test_fail_missing_fresh_file(self):
        self.fx["fresh_path"].unlink()
        self.run_fresh(expected_fail="readable UTF-8 JSON")

    def test_fail_malformed_fresh_file(self):
        self.fx["fresh_path"].write_bytes(b"{not json\n")
        self.run_fresh(expected_fail="readable UTF-8 JSON")

    def test_fail_unreadable_fresh_path_is_directory(self):
        proc = run_verifier(self.fx, "--fresh", self.fx["lab"])
        combined = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 1, combined)
        self.assertNotIn("Traceback", combined)
        self.assertTrue(any(line.startswith("fresh FAIL")
                            and "readable UTF-8 JSON" in line
                            for line in proc.stdout.splitlines()), combined)

    def test_fail_non_object_root(self):
        self.fx["fresh_path"].write_text("[]\n", encoding="utf-8")
        self.run_fresh(expected_fail="root is a JSON object")

    def test_fail_missing_top_level_key(self):
        self.mutate(lambda data: data.pop("status"))
        self.run_fresh(expected_fail="top-level keys present")

    def test_fail_wrong_test_set_id(self):
        self.mutate(lambda data: data.__setitem__("test_set_id", "lab01-heldout-1"))
        self.run_fresh(expected_fail='test_set_id is "lab01-fresh-1"')

    def test_fail_wrong_work_packet(self):
        self.mutate(lambda data: data.__setitem__("work_packet", "WP-4b"))
        self.run_fresh(expected_fail='work_packet is "WP-4c"')

    def test_fail_corpus_differs(self):
        self.mutate(lambda data: data["corpus"].__setitem__("title", "Another book"))
        self.run_fresh(expected_fail="corpus equals original test-set.json corpus")

    def test_fail_questions_not_array(self):
        self.mutate(lambda data: data.__setitem__("questions", {}))
        self.run_fresh(expected_fail="questions is a JSON array")

    def test_fail_counts_total_mismatch(self):
        self.mutate(lambda data: data["counts"].__setitem__("total", 26))
        self.run_fresh(expected_fail="counts: total equals the number of questions")

    def test_fail_counts_answerable_mismatch(self):
        self.mutate(lambda data: data["counts"].__setitem__("answerable", 24))
        self.run_fresh(expected_fail="counts: answerable equals the answerable question count")

    def test_fail_counts_unanswerable_not_zero(self):
        self.mutate(lambda data: data["counts"].__setitem__("unanswerable", 1))
        self.run_fresh(expected_fail="counts: unanswerable is 0 in questions and file")

    # ---- check 2: ids/all answerable/size/chapters ----

    def test_fail_question_ids_not_sequential(self):
        self.mutate(lambda data: data["questions"][-1].__setitem__("id", "F26"))
        self.run_fresh(expected_fail="question ids are F01..F25 in order")

    def test_fail_question_id_wrong_prefix(self):
        self.mutate(lambda data: data["questions"][0].__setitem__("id", "H01"))
        self.run_fresh(expected_fail="every question id is an Fdd string")

    def test_fail_question_not_answerable(self):
        self.mutate(lambda data: data["questions"][-1].__setitem__("answerable", False))
        self.run_fresh(expected_fail="every question answerable is true")

    def test_fail_too_few_questions(self):
        def change(data):
            del data["questions"][-2:]
            data["counts"]["total"] = 23
            data["counts"]["answerable"] = 23
        self.mutate(change)
        self.run_fresh(expected_fail="total questions between 25 and 36 inclusive")

    def test_fail_too_many_questions(self):
        def change(data):
            extra_keys = ([(1, p) for p in range(16, 21)]
                          + [(2, p) for p in range(15, 21)]
                          + [(3, 15)])
            for offset, (ch, p) in enumerate(extra_keys, 26):
                data["questions"].append(
                    _fresh_question(self.fx["paras"], offset, ch, p))
            data["counts"]["total"] = 37
            data["counts"]["answerable"] = 37
        self.mutate(change)
        self.run_fresh(expected_fail="total questions between 25 and 36 inclusive")

    def test_fail_invalid_chapter(self):
        def change(data):
            gold = data["questions"][0]["gold_passage"]
            gold["chapter"] = 6
            gold["chapter_title"] = "NO SUCH CHAPTER"
        self.mutate(change)
        self.run_fresh(expected_fail="chapters present are among 1 to 5")

    # ---- check 3: per-question gold schema/passage/chunk/kind/text ----

    def test_fail_gold_schema_field_missing(self):
        self.mutate(lambda data: data["questions"][0]["gold_passage"].pop("book"))
        self.run_fresh(expected_fail="F01 gold_passage has all schema fields")

    def test_fail_gold_not_verbatim(self):
        def change(data):
            data["questions"][0]["gold_passage"]["text"] += " changed"
        self.mutate(change)
        self.run_fresh(
            expected_fail="verbatim, one paragraph, unique, chapter, paragraph")

    def test_fail_gold_wrong_line_range(self):
        def change(data):
            gold = data["questions"][0]["gold_passage"]
            gold["line_start"] += 1
            gold["line_end"] += 1
        self.mutate(change)
        self.run_fresh(
            expected_fail="verbatim, one paragraph, unique, chapter, paragraph")

    def test_fail_gold_wrong_paragraph_number(self):
        def change(data):
            data["questions"][0]["gold_passage"]["paragraph_in_chapter"] = 2
        self.mutate(change)
        self.run_fresh(expected_fail="paragraph_in_chapter mismatch")

    def test_fail_gold_chunk_id_wrong(self):
        def change(data):
            data["questions"][0]["gold_chunk_id"] = f"{CHUNK_PREFIX}:01:999"
        self.mutate(change)
        self.run_fresh(expected_fail="F01 gold_chunk_id matches chapter/paragraph")

    def test_fail_gold_chunk_hash_mismatch(self):
        records = [json.loads(line) for line in
                   self.fx["chunk_path"].read_text(encoding="utf-8").splitlines()
                   if line.strip()]
        for record in records:
            if record["id"] == f"{CHUNK_PREFIX}:01:011":
                record["text_sha256"] = "0" * 64
        self.fx["chunk_path"].write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n",
            encoding="utf-8")
        self.run_fresh(
            expected_fail="F01 gold_chunk_id chunk text_sha256 matches gold text")

    def test_fail_invalid_kind(self):
        self.mutate(lambda data: data["questions"][0].__setitem__("kind", "mystery"))
        self.run_fresh(
            expected_fail="every question kind is character, event, setting, or dialogue")

    def test_fail_empty_question(self):
        self.mutate(lambda data: data["questions"][0].__setitem__("question", "   "))
        self.run_fresh(expected_fail="every question has a non-empty string question")

    def test_fail_empty_reference_answer_note(self):
        self.mutate(
            lambda data: data["questions"][0].__setitem__("reference_answer_note", " "))
        self.run_fresh(
            expected_fail="every question has a non-empty string reference_answer_note")

    def test_fail_self_reference_question(self):
        self.mutate(
            lambda data: data["questions"][0].__setitem__(
                "question", "In this passage, what is the unique marker c1p11?"))
        self.run_fresh(expected_fail="questions contain no self-reference wording")

    def test_fail_duplicate_question_text_within_fresh(self):
        def change(data):
            first = data["questions"][0]["question"]
            data["questions"][1]["question"] = "  " + first.upper() + " "
        self.mutate(change)
        self.run_fresh(expected_fail="fresh question texts are unique")

    def test_fail_question_overlaps_original(self):
        original_text = self.fx["test_set"]["questions"][0]["question"]
        self.mutate(
            lambda data: data["questions"][0].__setitem__("question", original_text))
        self.run_fresh(
            expected_fail="no fresh question text equals an original test-set question text")

    def test_fail_question_overlaps_heldout(self):
        heldout_text = self.fx["heldout"]["questions"][0]["question"]
        self.mutate(
            lambda data: data["questions"][0].__setitem__("question", heldout_text))
        self.run_fresh(
            expected_fail="no fresh question text equals a held-out test-set question text")

    # ---- check 4: >=20 words, distinct paragraphs, freshness vs both sets ----

    def test_fail_gold_under_20_words(self):
        def change(data):
            data["questions"][0]["gold_passage"]["text"] = " ".join(["word"] * 19)
        self.mutate(change)
        self.run_fresh(expected_fail="F01 gold has at least 20 words")

    def test_fail_duplicate_gold_paragraph_within_fresh(self):
        def change(data):
            data["questions"][0]["gold_passage"] = copy.deepcopy(
                data["questions"][1]["gold_passage"])
            data["questions"][0]["gold_chunk_id"] = data["questions"][1]["gold_chunk_id"]
        self.mutate(change)
        self.run_fresh(
            expected_fail="gold paragraphs are pairwise distinct within fresh file")

    def test_fail_gold_overlaps_original(self):
        original_gold = self.fx["test_set"]["questions"][0]["gold_passage"]
        def change(data):
            data["questions"][0]["gold_passage"] = copy.deepcopy(original_gold)
            data["questions"][0]["gold_chunk_id"] = (
                f"{CHUNK_PREFIX}:{original_gold['chapter']:02d}:"
                f"{original_gold['paragraph_in_chapter']:03d}")
        self.mutate(change)
        self.run_fresh(
            expected_fail="no fresh gold paragraph overlaps an original test-set gold paragraph")

    def test_fail_gold_overlaps_heldout(self):
        heldout_gold = self.fx["heldout"]["questions"][0]["gold_passage"]
        def change(data):
            data["questions"][0]["gold_passage"] = copy.deepcopy(heldout_gold)
            data["questions"][0]["gold_chunk_id"] = (
                f"{CHUNK_PREFIX}:{heldout_gold['chapter']:02d}:"
                f"{heldout_gold['paragraph_in_chapter']:03d}")
        self.mutate(change)
        self.run_fresh(
            expected_fail="no fresh gold paragraph overlaps a held-out gold paragraph")

    def test_fail_missing_heldout_file(self):
        self.fx["heldout_path"].unlink()
        self.run_fresh(
            expected_fail="tests/test-set-heldout.json is readable UTF-8 JSON "
                          "for freshness checks")

    # ---- check 5: kinds across the whole file ----

    def test_fail_only_one_kind_whole_file(self):
        def change(data):
            for q in data["questions"]:
                q["kind"] = "event"
        self.mutate(change)
        self.run_fresh(
            expected_fail="whole fresh file has at least 2 different kinds")

    # ---- check 6: seal ----

    def test_fail_seal_doc_missing(self):
        self.fx["doc_path"].unlink()
        self.run_fresh(
            expected_fail="seal: sha256 of fresh file equals SHA256 line")

    def test_fail_seal_line_missing(self):
        self.fx["doc_path"].write_text("# WP-4c fresh set\n\nNo seal here.\n",
                                       encoding="utf-8")
        self.run_fresh(
            expected_fail="seal: sha256 of fresh file equals SHA256 line")

    def test_fail_seal_line_not_exact_form(self):
        actual = _sha(self.fx["fresh_path"].read_bytes())
        self.fx["doc_path"].write_text(
            f"sha256 (tests/test-set-fresh.json): {actual}\n", encoding="utf-8")
        self.run_fresh(
            expected_fail="seal: sha256 of fresh file equals SHA256 line")

    def test_fail_seal_hash_mismatch(self):
        self.mutate(lambda data: data.__setitem__("status", "changed after seal"),
                    update_seal=False)
        self.run_fresh(
            expected_fail="seal: sha256 of fresh file equals SHA256 line")

    def test_fail_missing_fresh_argument(self):
        proc = subprocess.run(
            [sys.executable, "-B", str(VERIFY), str(self.fx["lab"]), "--fresh"],
            capture_output=True, text=True)
        combined = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 1, combined)
        self.assertNotIn("Traceback", combined)
        self.assertIn("expected PATH after --fresh", combined)
        self.assertTrue(any(line.startswith("FAIL") for line in proc.stdout.splitlines()))


if __name__ == "__main__":
    unittest.main()
