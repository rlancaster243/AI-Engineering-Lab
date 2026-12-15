#!/usr/bin/env python3
"""Read-only checks for the WP-1 test set, excerpt, and full cleaned book.

Usage:
  python3 verify_test_set.py [REPO_LAB_DIR] [RAW_PG43_PATH] [--heldout PATH] [--fresh PATH]

--heldout PATH (anywhere in the argument list) also checks the WP-4b held-out set at PATH
(see tests/harness/README.md); without it the output is unchanged. --fresh PATH (also
anywhere in the argument list) additionally checks the WP-4c fresh set at PATH against the
held-out rules adapted for WP-4c, and checks the fresh file's sha256 against the line in
docs/engineering/lab01-wp4c-fresh-set.md; without it the output is unchanged.

Default REPO_LAB_DIR is the lab-01-document-assistant folder two levels above this
script. A relative REPO_LAB_DIR is resolved against the current directory, falling
back to the repository root (three levels above this script's folder) if the cwd
path does not exist. Prints one PASS/FAIL line per check and a final
"SUMMARY: <p> PASS, <f> FAIL" line; exits 0 only when every check passes and 1 on
any failure. Never writes a file.
"""
import hashlib, json, re, sys
from pathlib import Path
HEADINGS = ["STORY OF THE DOOR", "SEARCH FOR MR. HYDE", "DR. JEKYLL WAS QUITE AT EASE",
            "THE CAREW MURDER CASE", "INCIDENT OF THE LETTER"]
START_RE = re.compile(r"\*\*\*\s*START OF (?:THE |THIS )?PROJECT GUTENBERG EBOOK.*?\*\*\*", re.I | re.S)
END_RE = re.compile(r"\*\*\*\s*END OF (?:THE |THIS )?PROJECT GUTENBERG EBOOK.*?\*\*\*", re.I | re.S)


def is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


class Checks:
    def __init__(self):
        self.passes = 0
        self.fails = 0
        self.prefix = ""

    def check(self, ok, name, detail=""):
        if ok:
            self.passes += 1
            print(self.prefix + "PASS " + name)
        else:
            self.fails += 1
            detail = str(detail).replace("\n", "\\n")
            print(self.prefix + "FAIL " + name + (" -- " + detail if detail else ""))

    def summary(self):
        print(f"SUMMARY: {self.passes} PASS, {self.fails} FAIL")


def clean_raw(raw):
    lines = raw.replace("\r\n", "\n").split("\n")
    for pat, cut_after in ((START_RE, True), (END_RE, False)):
        for i, line in enumerate(lines):
            if pat.search(line):
                lines = lines[i + 1:] if cut_after else lines[:i]
                break
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines).strip())


def chapter_paragraphs(lines, hi, total):
    end = next((i for i in range(hi + 1, total) if lines[i] in HEADINGS), total)
    paras, start = [], None
    for i in range(hi + 1, end):
        if lines[i].strip():
            if start is None:
                start = i + 1
        elif start is not None:
            paras.append((start, i))
            start = None
    if start is not None:
        paras.append((start, end))
    return paras


def check_passage(ch, corpus, lines, total, qid, kind, p):
    if not isinstance(p, dict):
        ch.check(False, f"{qid} {kind}", f"expected JSON object, got {type(p).__name__}")
        return
    errs = []
    ls, le, txt = p.get("line_start"), p.get("line_end"), p.get("text")
    if not (is_int(ls) and is_int(le) and 1 <= ls <= le <= total):
        ch.check(False, f"{qid} {kind}", f"invalid line range {ls}..{le}")
        return
    if txt != "\n".join(lines[ls - 1:le]):
        errs.append("text != corpus lines joined with \\n")
    tlines = txt.split("\n") if isinstance(txt, str) else []
    bounded = (ls == 1 or not lines[ls - 2].strip()) and (le == total or not lines[le].strip())
    if not (tlines and all(x.strip() for x in tlines) and bounded):
        errs.append("not exactly one blank-line-delimited paragraph")
    if not isinstance(txt, str) or corpus.count(txt) != 1:
        errs.append("text does not occur exactly once in corpus")
    hi = next((i for i in range(ls - 2, -1, -1) if lines[i] in HEADINGS), None)
    if hi is None:
        errs.append("no preceding chapter heading")
    else:
        exp_num, exp_title = HEADINGS.index(lines[hi]) + 1, lines[hi]
        chap, ptitle = p.get("chapter"), p.get("chapter_title")
        if not is_int(chap) or chap != exp_num or ptitle != exp_title:
            errs.append(f"chapter/title mismatch (expected {exp_num} {exp_title!r})")
        paras = chapter_paragraphs(lines, hi, total)
        pnum = next((n for n, (s, e) in enumerate(paras, 1) if s <= ls <= e), None)
        pfield = p.get("paragraph_in_chapter")
        if not is_int(pfield) or pfield != pnum:
            errs.append(f"paragraph_in_chapter mismatch (expected {pnum})")
    name = f"{qid} {kind} lines {ls}-{le}: verbatim, one paragraph, unique, chapter, paragraph"
    ch.check(not errs, name, "; ".join(errs))


def check_gold_in_full(ch, qid, p, full_text):
    name = f"{qid} gold_passage text occurs exactly once in full book"
    if not isinstance(p, dict) or not isinstance(p.get("text"), str):
        ch.check(False, name, "gold_passage text unavailable")
        return
    if not isinstance(full_text, str):
        ch.check(False, name, "full cleaned book unavailable")
        return
    n = full_text.count(p["text"])
    ch.check(n == 1, name, f"found {n} occurrences")


def preceding_whitespace_word(text, start):
    prefix = text[:start]
    stripped = prefix.rstrip()
    if not stripped:
        return ""
    return stripped.rsplit(None, 1)[-1]


def check_absence(ch, q, qid, full_text):
    scope = q.get("absence_scope")
    ch.check(scope == "full_book", f"{qid} absence_scope is \"full_book\"", f"got {scope!r}")

    raw_terms = q.get("absence_terms")
    raw_regexes = q.get("absence_regex")
    terms_ok = isinstance(raw_terms, list)
    regexes_ok = isinstance(raw_regexes, list)
    ch.check(terms_ok, f"{qid} absence_terms is a JSON array",
             f"got {type(raw_terms).__name__}: {raw_terms!r}")
    ch.check(regexes_ok, f"{qid} absence_regex is a JSON array",
             f"got {type(raw_regexes).__name__}: {raw_regexes!r}")
    terms = raw_terms if terms_ok else []
    regexes = raw_regexes if regexes_ok else []

    if "absence_surname_check" in q:
        raw_sc = q.get("absence_surname_check")
        sc_ok = isinstance(raw_sc, dict)
        ch.check(sc_ok, f"{qid} absence_surname_check is a JSON object",
                 f"got {type(raw_sc).__name__}")
        if sc_ok:
            surname = raw_sc.get("surname")
            allowed = raw_sc.get("allowed_capitalized_preceding_words")
            surname_ok = isinstance(surname, str) and surname != ""
            allowed_ok = isinstance(allowed, list) and all(isinstance(x, str) for x in allowed)
            ch.check(surname_ok, f"{qid} absence_surname_check.surname is a non-empty string",
                     f"got {surname!r}")
            ch.check(allowed_ok,
                     f"{qid} absence_surname_check.allowed_capitalized_preceding_words is a list of strings",
                     f"got {allowed!r}")
        else:
            surname, allowed, surname_ok, allowed_ok = None, None, False, False
        has_surname = sc_ok and surname_ok and allowed_ok
    else:
        raw_sc = None
        surname = allowed = None
        surname_ok = allowed_ok = False
        has_surname = False

    has_terms = any(isinstance(t, str) and t != "" for t in terms)
    has_regex = any(isinstance(r, str) and r != "" for r in regexes)
    ch.check(has_terms or has_regex or has_surname,
             f"{qid} has at least one non-empty absence term, regex, or surname check",
             f"absence_terms={raw_terms!r}, absence_regex={raw_regexes!r}, "
             f"absence_surname_check={raw_sc!r}")

    for term in terms:
        if not isinstance(term, str) or term == "":
            ch.check(False, f"{qid} absence term {term!r}: non-empty string",
                     f"got {type(term).__name__}")
            continue
        name = f"{qid} absence term {term!r}: 0 case-insensitive whole-word matches in full book"
        if not isinstance(full_text, str):
            ch.check(False, name, "full cleaned book unavailable")
            continue
        n = len(re.findall(r"(?<!\w)" + re.escape(term) + r"(?!\w)", full_text, re.I))
        ch.check(n == 0, name, f"found {n}")

    for rx in regexes:
        if not isinstance(rx, str) or rx == "":
            ch.check(False, f"{qid} absence regex {rx!r}: non-empty string",
                     f"got {type(rx).__name__}")
            continue
        name = f"{qid} absence regex {rx!r}: 0 case-insensitive matches in full book"
        if not isinstance(full_text, str):
            ch.check(False, name, "full cleaned book unavailable")
            continue
        try:
            n = len(re.findall(rx, full_text, re.I))
        except re.error as exc:
            ch.check(False, name + " (valid regex)", f"invalid regex: {exc}")
            continue
        ch.check(n == 0, name, f"found {n}")

    if has_surname:
        occ_name = f"{qid} absence surname {surname!r} occurs at least once in full book"
        prev_name = (f"{qid} absence surname {surname!r}: no disallowed bare capitalized "
                     "preceding word in full book")
        if not isinstance(full_text, str):
            ch.check(False, occ_name, "full cleaned book unavailable")
            ch.check(False, prev_name, "full cleaned book unavailable")
        else:
            occ = list(re.finditer(r"(?<!\w)" + re.escape(surname) + r"(?!\w)", full_text))
            ch.check(len(occ) >= 1, occ_name, f"found {len(occ)} occurrences")
            allowed_set = set(allowed)
            violations = []
            for m in occ:
                prev = preceding_whitespace_word(full_text, m.start())
                if re.fullmatch(r"[A-Z][a-z]+", prev) and prev not in allowed_set:
                    line_no = full_text.count("\n", 0, m.start()) + 1
                    violations.append(f"line {line_no}: {prev!r} before {surname!r}")
            if len(occ) == 0:
                detail = "surname does not occur in full book (check would be vacuous)"
            else:
                detail = f"{len(violations)} violation(s): " + "; ".join(violations[:5])
                if len(violations) > 5:
                    detail += f"; ... ({len(violations)} total)"
            ch.check(len(occ) >= 1 and not violations, prev_name, detail)


def check_raw(ch, raw_bytes_data, raw_text, corpus_meta, excerpt_meta, corpus, full_text):
    if not isinstance(corpus_meta, dict):
        ch.check(False, "raw checks skipped: corpus metadata is not a JSON object",
                 f"got {type(corpus_meta).__name__}")
        return
    if not isinstance(excerpt_meta, dict):
        ch.check(False, "raw checks skipped: corpus.excerpt metadata is not a JSON object",
                 f"got {type(excerpt_meta).__name__}")
        return
    raw_sha = hashlib.sha256(raw_bytes_data).hexdigest()
    exp_raw_sha = corpus_meta.get("raw_sha256")
    ch.check(raw_sha == exp_raw_sha, "raw file sha256 equals corpus.raw_sha256",
             f"got {raw_sha}, expected {exp_raw_sha}")
    exp_raw_bytes = corpus_meta.get("raw_bytes")
    ch.check(is_int(exp_raw_bytes) and len(raw_bytes_data) == exp_raw_bytes,
             "raw file byte count equals corpus.raw_bytes",
             f"got {len(raw_bytes_data)}, expected {exp_raw_bytes}")
    cleaned = clean_raw(raw_text)
    csha = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()
    exp_csha = corpus_meta.get("cleaned_text_sha256")
    ch.check(csha == exp_csha, "raw cleaned sha256 equals corpus.cleaned_text_sha256",
             f"got {csha}, expected {exp_csha}")
    clines = cleaned.split("\n")
    exp_clines = corpus_meta.get("cleaned_text_lines")
    ch.check(is_int(exp_clines) and len(clines) == exp_clines,
             "cleaned text line count equals corpus.cleaned_text_lines",
             f"got {len(clines)}, expected {exp_clines}")
    clwords = len(cleaned.split())
    exp_clwords = corpus_meta.get("cleaned_text_words")
    ch.check(is_int(exp_clwords) and clwords == exp_clwords,
             "cleaned text word count equals corpus.cleaned_text_words",
             f"got {clwords}, expected {exp_clwords}")
    s, e = excerpt_meta.get("cleaned_text_line_start"), excerpt_meta.get("cleaned_text_line_end")
    if is_int(s) and is_int(e) and 1 <= s <= e <= len(clines):
        ok_excerpt = corpus == "\n".join(clines[s - 1:e]) + "\n"
    else:
        ok_excerpt = False
    ch.check(ok_excerpt, f"excerpt equals cleaned lines {s}-{e} plus final newline")
    if not isinstance(full_text, str):
        ch.check(False, "raw cleaned text equals committed full cleaned book",
                 "committed full cleaned book unavailable")
    else:
        full_sha = hashlib.sha256(full_text.encode("utf-8")).hexdigest()
        ch.check(cleaned == full_text, "raw cleaned text equals committed full cleaned book",
                 f"cleaned sha256 {csha} vs committed full sha256 {full_sha}")


def run_checks(ch, test_set, excerpt_bytes, excerpt_text, full_bytes, full_text,
               full_error=None):
    if not isinstance(test_set, dict):
        ch.check(False, "test-set.json root is a JSON object", f"got {type(test_set).__name__}")
        return
    corpus = excerpt_text
    lines = corpus.splitlines()
    total = len(lines)
    found = [(i, line) for i, line in enumerate(lines) if line in HEADINGS]
    ok_headings = [line for _, line in found] == HEADINGS
    for i, _ in found:
        if (i > 0 and lines[i - 1].strip()) or (i + 1 < total and lines[i + 1].strip()):
            ok_headings = False
    ch.check(ok_headings, "chapter headings: 5 expected headings, ordered, alone, blank-surrounded")
    corpus_meta = test_set.get("corpus")
    if not isinstance(corpus_meta, dict):
        ch.check(False, "corpus metadata is a JSON object", f"got {type(corpus_meta).__name__}")
        corpus_meta = {}
    excerpt_meta = corpus_meta.get("excerpt")
    if not isinstance(excerpt_meta, dict):
        ch.check(False, "corpus.excerpt metadata is a JSON object", f"got {type(excerpt_meta).__name__}")
        excerpt_meta = {}
    full_meta = corpus_meta.get("full_text")
    if not isinstance(full_meta, dict):
        ch.check(False, "corpus.full_text metadata is a JSON object", f"got {type(full_meta).__name__}")
        full_meta = {}
    sha = hashlib.sha256(excerpt_bytes).hexdigest()
    exp_sha = excerpt_meta.get("sha256")
    ch.check(sha == exp_sha, "corpus sha256 equals corpus.excerpt.sha256", f"got {sha}, expected {exp_sha}")
    words = len(corpus.split())
    exp_words = excerpt_meta.get("words")
    ch.check(is_int(exp_words) and words == exp_words,
             "corpus word count equals corpus.excerpt.words", f"got {words}, expected {exp_words}")
    exp_raw_bytes = corpus_meta.get("raw_bytes")
    ch.check(is_int(exp_raw_bytes) and exp_raw_bytes > 0,
             "corpus.raw_bytes is a positive integer",
             f"got {type(exp_raw_bytes).__name__}: {exp_raw_bytes!r}")
    exp_cleaned_lines = corpus_meta.get("cleaned_text_lines")
    ch.check(is_int(exp_cleaned_lines),
             "corpus.cleaned_text_lines is an integer",
             f"got {type(exp_cleaned_lines).__name__}: {exp_cleaned_lines!r}")
    exp_cleaned_words = corpus_meta.get("cleaned_text_words")
    ch.check(is_int(exp_cleaned_words),
             "corpus.cleaned_text_words is an integer",
             f"got {type(exp_cleaned_words).__name__}: {exp_cleaned_words!r}")

    full_ok = isinstance(full_bytes, (bytes, bytearray)) and isinstance(full_text, str)
    ch.check(full_ok, "full cleaned book file exists and is readable UTF-8",
             full_error or "missing or unreadable full cleaned book")
    if full_ok:
        full_sha = hashlib.sha256(full_bytes).hexdigest()
    else:
        full_sha = None
    exp_cleaned_sha = corpus_meta.get("cleaned_text_sha256")
    exp_full_sha = full_meta.get("sha256")
    ch.check(full_sha is not None and full_sha == exp_cleaned_sha and full_sha == exp_full_sha,
             "full book sha256 equals corpus.cleaned_text_sha256 and corpus.full_text.sha256",
             f"got {full_sha}, corpus.cleaned_text_sha256={exp_cleaned_sha}, "
             f"corpus.full_text.sha256={exp_full_sha}")
    if full_ok:
        exp_bytes = full_meta.get("bytes")
        ch.check(is_int(exp_bytes) and len(full_bytes) == exp_bytes,
                 "full book byte count equals corpus.full_text.bytes",
                 f"got {len(full_bytes)}, expected {exp_bytes}")
        full_words = len(full_text.split())
        exp_full_words = full_meta.get("words")
        ch.check(is_int(exp_full_words) and full_words == exp_full_words,
                 "full book word count equals corpus.full_text.words",
                 f"got {full_words}, expected {exp_full_words}")
        full_lines = full_text.split("\n")
        exp_full_lines = full_meta.get("lines")
        ch.check(is_int(exp_full_lines) and len(full_lines) == exp_full_lines,
                 "full book line count equals corpus.full_text.lines",
                 f"got {len(full_lines)}, expected {exp_full_lines}")
        s, e = excerpt_meta.get("cleaned_text_line_start"), excerpt_meta.get("cleaned_text_line_end")
        if is_int(s) and is_int(e) and 1 <= s <= e <= len(full_lines):
            ok_full_excerpt = corpus == "\n".join(full_lines[s - 1:e]) + "\n"
        else:
            ok_full_excerpt = False
        ch.check(ok_full_excerpt,
                 f"excerpt equals full cleaned book lines {s}-{e} plus final newline",
                 f"line range {s}..{e}, full book has {len(full_lines)} lines")
    else:
        for name in ("full book byte count equals corpus.full_text.bytes",
                     "full book word count equals corpus.full_text.words",
                     "full book line count equals corpus.full_text.lines",
                     "excerpt equals full cleaned book lines "
                     f"{excerpt_meta.get('cleaned_text_line_start')}-"
                     f"{excerpt_meta.get('cleaned_text_line_end')} plus final newline"):
            ch.check(False, name, "full cleaned book unavailable")

    actual_full_lines = len(full_text.split("\n")) if full_ok else None
    actual_full_words = len(full_text.split()) if full_ok else None
    exp_full_lines = full_meta.get("lines")
    ch.check(is_int(exp_cleaned_lines) and is_int(exp_full_lines)
             and exp_cleaned_lines == exp_full_lines
             and actual_full_lines is not None
             and exp_cleaned_lines == actual_full_lines,
             "corpus.cleaned_text_lines equals corpus.full_text.lines and full book line count",
             f"got {exp_cleaned_lines!r}, corpus.full_text.lines={exp_full_lines!r}, "
             f"full book lines={actual_full_lines!r}")
    exp_full_words = full_meta.get("words")
    ch.check(is_int(exp_cleaned_words) and is_int(exp_full_words)
             and exp_cleaned_words == exp_full_words
             and actual_full_words is not None
             and exp_cleaned_words == actual_full_words,
             "corpus.cleaned_text_words equals corpus.full_text.words and full book word count",
             f"got {exp_cleaned_words!r}, corpus.full_text.words={exp_full_words!r}, "
             f"full book words={actual_full_words!r}")

    raw_questions = test_set.get("questions")
    if isinstance(raw_questions, list):
        questions = [q for q in raw_questions if isinstance(q, dict)]
        ch.check(len(questions) == len(raw_questions), "every question is a JSON object",
                 f"{len(raw_questions) - len(questions)} non-object entries")
    else:
        ch.check(False, "questions is a JSON array", f"got {type(raw_questions).__name__}")
        questions = []
    counts = test_set.get("counts")
    if not isinstance(counts, dict):
        ch.check(False, "counts is a JSON object", f"got {type(counts).__name__}")
        counts = {}
    answ = [q for q in questions if q.get("answerable") is True]
    unansw = [q for q in questions if q.get("answerable") is False]
    bad_bool = [q.get("id") for q in questions if not isinstance(q.get("answerable"), bool)]
    ch.check(not bad_bool, "every question answerable is true or false", f"invalid: {bad_bool}")
    for label, actual, expected in (("total", len(questions), 20), ("answerable", len(answ), 16),
                                    ("unanswerable", len(unansw), 4)):
        file_count = counts.get(label)
        ch.check(actual == expected and is_int(file_count) and file_count == expected,
                 f"counts: {label} {expected} in questions and file",
                 f"got {actual}, file {file_count}")
    ids = [q.get("id") for q in questions]
    bad_ids = [q.get("id") for q in questions
               if not isinstance(q.get("id"), str) or re.fullmatch(r"Q\d{2}", q.get("id")) is None]
    ch.check(not bad_ids, "every question id is a Qdd string", f"invalid: {bad_ids}")
    unique_ids = {x for x in ids if isinstance(x, str)}
    ch.check(len(unique_ids) == len(ids),
             "question ids are unique", f"{len(ids)} ids, {len(unique_ids)} unique string ids")
    expected_ids = [f"Q{i:02d}" for i in range(1, 21)]
    ch.check(ids == expected_ids, "question ids are Q01..Q20 in order", f"got {ids}")
    bad_flags = [q.get("id") for i, q in enumerate(questions, 1)
                 if q.get("answerable") is not (i <= 16)]
    ch.check(not bad_flags, "answerable flags: Q01..Q16 true, Q17..Q20 false",
             f"invalid: {bad_flags}")
    qtexts = [q.get("question") for q in questions]
    bad_qtexts = [i for i, q in enumerate(questions, 1)
                  if not isinstance(q.get("question"), str) or not q.get("question").strip()]
    ch.check(not bad_qtexts, "every question has a non-empty string question",
             f"invalid question numbers: {bad_qtexts}")
    unique_qtexts = {x for x in qtexts if isinstance(x, str)}
    ch.check(len(unique_qtexts) == len(qtexts),
             "question strings are unique",
             f"{len(qtexts)} questions, {len(unique_qtexts)} unique string questions")
    bad_a = [q.get("id") for q in answ if not isinstance(q.get("gold_passage"), dict)]
    ch.check(not bad_a, "every answerable question has a gold_passage object", f"missing/non-object: {bad_a}")
    bad_u = [q.get("id") for q in unansw if "gold_passage" not in q or q["gold_passage"] is not None]
    ch.check(not bad_u, "every unanswerable question has gold_passage null", f"non-null/missing: {bad_u}")
    bad_nm = [q.get("id") for q in unansw if not isinstance(q.get("near_miss_passage"), dict)]
    ch.check(not bad_nm, "every unanswerable question has a near_miss_passage object",
             f"missing/non-object: {bad_nm}")
    for q in questions:
        qid = q.get("id")
        for kind in ("gold_passage", "near_miss_passage"):
            if q.get(kind) is not None:
                check_passage(ch, corpus, lines, total, qid, kind, q[kind])
        if q.get("answerable") is True:
            check_gold_in_full(ch, qid, q.get("gold_passage"), full_text)
        if q.get("answerable") is False:
            check_absence(ch, q, qid, full_text)


VALID_HELDOUT_KINDS = ("character", "event", "setting", "dialogue")
HELDOUT_GOLD_FIELDS = ("book", "gutenberg_id", "chapter", "chapter_title",
                       "paragraph_in_chapter", "file", "line_start", "line_end", "text")


def normalize_question(text):
    return re.sub(r"\s+", " ", text.lower()).strip()


def heldout_paragraph_key(passage):
    if not isinstance(passage, dict):
        return None
    chapter = passage.get("chapter")
    paragraph = passage.get("paragraph_in_chapter")
    try:
        hash((chapter, paragraph))
        return (chapter, paragraph)
    except TypeError:
        return (repr(chapter), repr(paragraph))


def load_chunks(lab):
    path = lab / "chunker" / "output" / "pg43-chapters-1-5.chunks.jsonl"
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return {}, f"{type(exc).__name__}: {exc}"
    chunks = {}
    try:
        for line in text.splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            if not isinstance(record, dict):
                return {}, f"non-object JSONL record: {type(record).__name__}"
            cid = record.get("id")
            if isinstance(cid, str):
                chunks.setdefault(cid, []).append(record)
    except json.JSONDecodeError as exc:
        return {}, f"JSONDecodeError: {exc}"
    return chunks, None


def run_heldout_checks(ch, heldout, test_set, corpus, lab):
    if not isinstance(heldout, dict):
        ch.check(False, "held-out root is a JSON object", f"got {type(heldout).__name__}")
        return
    required_top = ("test_set_id", "work_packet", "status", "corpus",
                    "passage_granularity", "counts", "questions")
    missing_top = [key for key in required_top if key not in heldout]
    ch.check(not missing_top, "held-out top-level keys present", f"missing: {missing_top}")
    ch.check(isinstance(heldout.get("test_set_id"), str),
             "held-out test_set_id is a string", f"got {heldout.get('test_set_id')!r}")
    original_corpus = test_set.get("corpus") if isinstance(test_set, dict) else None
    ch.check(heldout.get("corpus") == original_corpus,
             "held-out corpus equals original test-set.json corpus",
             "held-out corpus differs from test-set.json corpus")

    raw_questions = heldout.get("questions")
    if isinstance(raw_questions, list):
        questions = [q for q in raw_questions if isinstance(q, dict)]
        ch.check(len(questions) == len(raw_questions), "every question is a JSON object",
                 f"{len(raw_questions) - len(questions)} non-object entries")
    else:
        ch.check(False, "questions is a JSON array", f"got {type(raw_questions).__name__}")
        questions = []

    raw_counts = heldout.get("counts")
    ch.check(isinstance(raw_counts, dict), "counts is a JSON object",
             f"got {type(raw_counts).__name__}")
    counts = raw_counts if isinstance(raw_counts, dict) else {}
    answ = [q for q in questions if q.get("answerable") is True]
    unansw = [q for q in questions if q.get("answerable") is False]
    for label, actual, expected in (("total", len(questions), 30),
                                    ("answerable", len(answ), 30),
                                    ("unanswerable", len(unansw), 0)):
        file_count = counts.get(label)
        ch.check(actual == expected and is_int(file_count) and file_count == expected,
                 f"counts: {label} {expected} in questions and file",
                 f"got {actual}, file {file_count}")

    ids = [q.get("id") for q in questions]
    bad_ids = [q.get("id") for q in questions
               if not isinstance(q.get("id"), str) or re.fullmatch(r"H\d{2}", q.get("id")) is None]
    ch.check(not bad_ids, "every question id is an Hdd string", f"invalid: {bad_ids}")
    unique_ids = {x for x in ids if isinstance(x, str)}
    ch.check(len(unique_ids) == len(ids), "question ids are unique",
             f"{len(ids)} ids, {len(unique_ids)} unique string ids")
    expected_ids = [f"H{i:02d}" for i in range(1, 31)]
    ch.check(ids == expected_ids, "question ids are H01..H30 in order", f"got {ids}")

    not_true = [q.get("id") for q in questions if q.get("answerable") is not True]
    ch.check(not not_true, "every question answerable is true", f"not true: {not_true}")

    qtexts = [q.get("question") for q in questions]
    bad_qtexts = [q.get("id") for q in questions
                  if not isinstance(q.get("question"), str) or not q.get("question").strip()]
    ch.check(not bad_qtexts, "every question has a non-empty string question",
             f"invalid: {bad_qtexts}")
    bad_notes = [q.get("id") for q in questions
                 if not isinstance(q.get("reference_answer_note"), str)
                 or not q.get("reference_answer_note").strip()]
    ch.check(not bad_notes, "every question has a non-empty string reference_answer_note",
             f"invalid: {bad_notes}")
    norm_qtexts = [normalize_question(text) for text in qtexts if isinstance(text, str)]
    ch.check(len(set(norm_qtexts)) == len(norm_qtexts),
             "held-out question texts are unique (lowercased, whitespace-collapsed)",
             f"{len(norm_qtexts)} questions, {len(set(norm_qtexts))} unique normalized texts")
    original_qtexts = set()
    if isinstance(test_set, dict) and isinstance(test_set.get("questions"), list):
        for oq in test_set["questions"]:
            if isinstance(oq, dict) and isinstance(oq.get("question"), str):
                original_qtexts.add(normalize_question(oq["question"]))
    overlaps_q = sorted({text for text in norm_qtexts if text in original_qtexts})
    ch.check(not overlaps_q,
             "no held-out question text equals an original test-set question text "
             "(lowercased, whitespace-collapsed)",
             f"overlap: {overlaps_q[:5]}")

    bad_kinds = [(q.get("id"), q.get("kind")) for q in questions
                 if q.get("kind") not in VALID_HELDOUT_KINDS]
    ch.check(not bad_kinds, "every question kind is character, event, setting, or dialogue",
             f"invalid: {bad_kinds}")

    chunks, chunks_error = load_chunks(lab)
    if chunks_error:
        ch.check(False, "held-out chunk file is readable UTF-8 JSONL",
                 f"{chunks_error}")
    lines = corpus.splitlines()
    for q in questions:
        qid = q.get("id")
        gold = q.get("gold_passage")
        if isinstance(gold, dict):
            missing_fields = [f for f in HELDOUT_GOLD_FIELDS if f not in gold]
            bad_types = []
            if "book" in gold and not (isinstance(gold.get("book"), str) and gold.get("book")):
                bad_types.append("book")
            if "gutenberg_id" in gold and not is_int(gold.get("gutenberg_id")):
                bad_types.append("gutenberg_id")
            if "chapter" in gold and not is_int(gold.get("chapter")):
                bad_types.append("chapter")
            if "chapter_title" in gold and not isinstance(gold.get("chapter_title"), str):
                bad_types.append("chapter_title")
            if "paragraph_in_chapter" in gold and not is_int(gold.get("paragraph_in_chapter")):
                bad_types.append("paragraph_in_chapter")
            if "file" in gold and not (isinstance(gold.get("file"), str) and gold.get("file")):
                bad_types.append("file")
            if "line_start" in gold and not is_int(gold.get("line_start")):
                bad_types.append("line_start")
            if "line_end" in gold and not is_int(gold.get("line_end")):
                bad_types.append("line_end")
            if "text" in gold and not isinstance(gold.get("text"), str):
                bad_types.append("text")
            ch.check(not missing_fields and not bad_types,
                     f"{qid} gold_passage has all schema fields",
                     f"missing: {missing_fields}; bad types: {bad_types}")
        check_passage(ch, corpus, lines, len(lines), qid, "gold", gold)
        gold_text = gold.get("text") if isinstance(gold, dict) else None
        word_count = len(gold_text.split()) if isinstance(gold_text, str) else None
        ch.check(word_count is not None and word_count >= 25,
                 f"{qid} gold has at least 25 words", f"got {word_count} words")

        chapter = gold.get("chapter") if isinstance(gold, dict) else None
        paragraph = gold.get("paragraph_in_chapter") if isinstance(gold, dict) else None
        if is_int(chapter) and is_int(paragraph):
            expected_chunk_id = f"pg43-chapters-1-5:{chapter:02d}:{paragraph:03d}"
        else:
            expected_chunk_id = None
        actual_chunk_id = q.get("gold_chunk_id")
        ch.check(expected_chunk_id is not None and actual_chunk_id == expected_chunk_id,
                 f"{qid} gold_chunk_id matches chapter/paragraph",
                 f"got {actual_chunk_id!r}, expected {expected_chunk_id!r}")

        gold_sha = (hashlib.sha256(gold_text.encode("utf-8")).hexdigest()
                    if isinstance(gold_text, str) else None)
        record_list = chunks.get(actual_chunk_id) if isinstance(actual_chunk_id, str) else None
        if not record_list:
            chunk_ok = False
            chunk_detail = f"chunk id {actual_chunk_id!r} not found"
        elif len(record_list) != 1:
            chunk_ok = False
            chunk_detail = f"{len(record_list)} chunks with id {actual_chunk_id!r}"
        else:
            got_sha = record_list[0].get("text_sha256")
            chunk_ok = isinstance(got_sha, str) and gold_sha is not None and got_sha == gold_sha
            chunk_detail = f"chunk text_sha256 {got_sha!r}, expected {gold_sha!r}"
        ch.check(chunk_ok, f"{qid} gold_chunk_id chunk text_sha256 matches gold text",
                 chunk_detail if not chunk_ok else "")

    heldout_keys = []
    for q in questions:
        key = heldout_paragraph_key(q.get("gold_passage"))
        if key is not None:
            heldout_keys.append(key)
    seen_keys = {}
    for key in heldout_keys:
        seen_keys[key] = seen_keys.get(key, 0) + 1
    duplicate_keys = [key for key, count in seen_keys.items() if count > 1]
    ch.check(not duplicate_keys, "gold paragraphs are pairwise distinct within held-out file",
             f"duplicates: {duplicate_keys[:5]}")

    original_keys = set()
    if isinstance(test_set, dict) and isinstance(test_set.get("questions"), list):
        for oq in test_set["questions"]:
            if isinstance(oq, dict) and isinstance(oq.get("gold_passage"), dict):
                key = heldout_paragraph_key(oq["gold_passage"])
                if key is not None:
                    original_keys.add(key)
    overlapping_keys = sorted({key for key in heldout_keys if key in original_keys}, key=repr)
    ch.check(not overlapping_keys,
             "no held-out gold paragraph overlaps an original test-set gold paragraph",
             f"overlaps: {overlapping_keys[:5]}")

    chapter_counts = {c: 0 for c in range(1, 6)}
    chapter_kinds = {c: set() for c in range(1, 6)}
    for q in questions:
        gold = q.get("gold_passage")
        chapter = gold.get("chapter") if isinstance(gold, dict) else None
        if is_int(chapter) and chapter in chapter_counts:
            chapter_counts[chapter] += 1
            kind = q.get("kind")
            chapter_kinds[chapter].add(kind if isinstance(kind, str) else repr(kind))
    for chapter in range(1, 6):
        ch.check(chapter_counts[chapter] == 6,
                 f"chapter {chapter} has exactly 6 questions",
                 f"got {chapter_counts[chapter]}")
        ch.check(len(chapter_kinds[chapter]) >= 2,
                 f"chapter {chapter} has at least 2 different kinds",
                 f"got {sorted(chapter_kinds[chapter])}")


FRESH_REQUIRED_TOP = ("test_set_id", "work_packet", "status", "corpus",
                      "passage_granularity", "counts", "questions")
FRESH_SEAL_RE = re.compile(
    r"SHA256 \(tests/test-set-fresh\.json\): ([0-9a-f]{64})")
SELF_REFERENCE_RE = re.compile(
    r"\b(?:this|the|above|following|provided|given)\s+(?:passage|paragraph|excerpt)\b"
    r"|\b(?:this|above|following|provided|given)\s+text\b"
    r"|\bparagraph\s+(?:number\s+)?\d+\b"
    r"|\bparagraph\s+number\b"
    r"|\blines?\s+\d+(?:\s*[-\u2013\u2014]\s*\d+)?\b",
    re.I,
)


def load_heldout_for_fresh(lab):
    path = lab / "tests" / "test-set-heldout.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"{type(exc).__name__}: {exc}"
    if not isinstance(data, dict):
        return None, f"root is {type(data).__name__}, not a JSON object"
    if not isinstance(data.get("questions"), list):
        return None, (f"questions is {type(data.get('questions')).__name__}, "
                      "not a JSON array")
    return data, None


def run_fresh_checks(ch, fresh, test_set, corpus, lab, fresh_bytes):
    if not isinstance(fresh, dict):
        ch.check(False, "root is a JSON object", f"got {type(fresh).__name__}")
        return

    missing_top = [key for key in FRESH_REQUIRED_TOP if key not in fresh]
    ch.check(not missing_top, "top-level keys present", f"missing: {missing_top}")
    ch.check(fresh.get("test_set_id") == "lab01-fresh-1",
             'test_set_id is "lab01-fresh-1"',
             f"got {fresh.get('test_set_id')!r}")
    ch.check(fresh.get("work_packet") == "WP-4c",
             'work_packet is "WP-4c"', f"got {fresh.get('work_packet')!r}")
    original_corpus = test_set.get("corpus") if isinstance(test_set, dict) else None
    ch.check(fresh.get("corpus") == original_corpus,
             "corpus equals original test-set.json corpus",
             "fresh corpus differs from test-set.json corpus")

    raw_questions = fresh.get("questions")
    if isinstance(raw_questions, list):
        questions = [q for q in raw_questions if isinstance(q, dict)]
        ch.check(len(questions) == len(raw_questions), "every question is a JSON object",
                 f"{len(raw_questions) - len(questions)} non-object entries")
    else:
        ch.check(False, "questions is a JSON array",
                 f"got {type(raw_questions).__name__}")
        questions = []

    raw_counts = fresh.get("counts")
    ch.check(isinstance(raw_counts, dict), "counts is a JSON object",
             f"got {type(raw_counts).__name__}")
    counts = raw_counts if isinstance(raw_counts, dict) else {}
    answ = [q for q in questions if q.get("answerable") is True]
    unansw = [q for q in questions if q.get("answerable") is False]
    total_count = counts.get("total")
    ch.check(is_int(total_count) and total_count == len(questions),
             "counts: total equals the number of questions",
             f"questions {len(questions)}, file {total_count!r}")
    answ_count = counts.get("answerable")
    ch.check(is_int(answ_count) and answ_count == len(answ),
             "counts: answerable equals the answerable question count",
             f"questions {len(answ)}, file {answ_count!r}")
    unansw_count = counts.get("unanswerable")
    ch.check(is_int(unansw_count) and unansw_count == 0 and len(unansw) == 0,
             "counts: unanswerable is 0 in questions and file",
             f"questions {len(unansw)}, file {unansw_count!r}")
    ch.check(25 <= len(questions) <= 36,
             "total questions between 25 and 36 inclusive",
             f"got {len(questions)}")

    ids = [q.get("id") for q in questions]
    bad_ids = [q.get("id") for q in questions
               if not isinstance(q.get("id"), str)
               or re.fullmatch(r"F\d{2}", q.get("id")) is None]
    ch.check(not bad_ids, "every question id is an Fdd string", f"invalid: {bad_ids}")
    unique_ids = {x for x in ids if isinstance(x, str)}
    ch.check(len(unique_ids) == len(ids), "question ids are unique",
             f"{len(ids)} ids, {len(unique_ids)} unique string ids")
    expected_ids = [f"F{i:02d}" for i in range(1, len(questions) + 1)]
    ch.check(ids == expected_ids,
             f"question ids are F01..F{len(questions):02d} in order", f"got {ids}")

    not_true = [q.get("id") for q in questions if q.get("answerable") is not True]
    ch.check(not not_true, "every question answerable is true", f"not true: {not_true}")

    qtexts = [q.get("question") for q in questions]
    bad_qtexts = [q.get("id") for q in questions
                  if not isinstance(q.get("question"), str)
                  or not q.get("question").strip()]
    ch.check(not bad_qtexts, "every question has a non-empty string question",
             f"invalid: {bad_qtexts}")
    bad_notes = [q.get("id") for q in questions
                 if not isinstance(q.get("reference_answer_note"), str)
                 or not q.get("reference_answer_note").strip()]
    ch.check(not bad_notes,
             "every question has a non-empty string reference_answer_note",
             f"invalid: {bad_notes}")
    norm_qtexts = [normalize_question(text) for text in qtexts if isinstance(text, str)]
    ch.check(len(set(norm_qtexts)) == len(norm_qtexts),
             "fresh question texts are unique (lowercased, whitespace-collapsed)",
             f"{len(norm_qtexts)} questions, "
             f"{len(set(norm_qtexts))} unique normalized texts")
    self_refs = []
    for q in questions:
        text = q.get("question")
        if isinstance(text, str):
            hits = sorted({m.group(0) for m in SELF_REFERENCE_RE.finditer(text)})
            if hits:
                self_refs.append((q.get("id"), hits))
    ch.check(not self_refs, "questions contain no self-reference wording",
             f"self-references: {self_refs[:5]}")
    original_qtexts = set()
    if isinstance(test_set, dict) and isinstance(test_set.get("questions"), list):
        for oq in test_set["questions"]:
            if isinstance(oq, dict) and isinstance(oq.get("question"), str):
                original_qtexts.add(normalize_question(oq["question"]))
    overlaps_original = sorted({text for text in norm_qtexts
                                if text in original_qtexts})
    ch.check(not overlaps_original,
             "no fresh question text equals an original test-set question text "
             "(lowercased, whitespace-collapsed)",
             f"overlap: {overlaps_original[:5]}")
    heldout_data, heldout_error = load_heldout_for_fresh(lab)
    ch.check(heldout_error is None,
             "tests/test-set-heldout.json is readable UTF-8 JSON for freshness checks",
             heldout_error or "")
    heldout_qtexts = set()
    if heldout_data is not None:
        for hq in heldout_data["questions"]:
            if isinstance(hq, dict) and isinstance(hq.get("question"), str):
                heldout_qtexts.add(normalize_question(hq["question"]))
    overlaps_heldout = sorted({text for text in norm_qtexts
                               if text in heldout_qtexts})
    ch.check(heldout_data is not None and not overlaps_heldout,
             "no fresh question text equals a held-out test-set question text "
             "(lowercased, whitespace-collapsed)",
             (f"held-out questions unavailable: {heldout_error}"
              if heldout_data is None else f"overlap: {overlaps_heldout[:5]}"))

    bad_kinds = [(q.get("id"), q.get("kind")) for q in questions
                 if q.get("kind") not in VALID_HELDOUT_KINDS]
    ch.check(not bad_kinds,
             "every question kind is character, event, setting, or dialogue",
             f"invalid: {bad_kinds}")

    chunks, chunks_error = load_chunks(lab)
    if chunks_error:
        ch.check(False, "fresh chunk file is readable UTF-8 JSONL",
                 f"{chunks_error}")
    lines = corpus.splitlines()
    for q in questions:
        qid = q.get("id")
        gold = q.get("gold_passage")
        if isinstance(gold, dict):
            missing_fields = [f for f in HELDOUT_GOLD_FIELDS if f not in gold]
            bad_types = []
            if "book" in gold and not (isinstance(gold.get("book"), str) and gold.get("book")):
                bad_types.append("book")
            if "gutenberg_id" in gold and not is_int(gold.get("gutenberg_id")):
                bad_types.append("gutenberg_id")
            if "chapter" in gold and not is_int(gold.get("chapter")):
                bad_types.append("chapter")
            if "chapter_title" in gold and not isinstance(gold.get("chapter_title"), str):
                bad_types.append("chapter_title")
            if "paragraph_in_chapter" in gold and not is_int(gold.get("paragraph_in_chapter")):
                bad_types.append("paragraph_in_chapter")
            if "file" in gold and not (isinstance(gold.get("file"), str) and gold.get("file")):
                bad_types.append("file")
            if "line_start" in gold and not is_int(gold.get("line_start")):
                bad_types.append("line_start")
            if "line_end" in gold and not is_int(gold.get("line_end")):
                bad_types.append("line_end")
            if "text" in gold and not isinstance(gold.get("text"), str):
                bad_types.append("text")
            ch.check(not missing_fields and not bad_types,
                     f"{qid} gold_passage has all schema fields",
                     f"missing: {missing_fields}; bad types: {bad_types}")
        check_passage(ch, corpus, lines, len(lines), qid, "gold", gold)
        gold_text = gold.get("text") if isinstance(gold, dict) else None
        word_count = len(gold_text.split()) if isinstance(gold_text, str) else None
        ch.check(word_count is not None and word_count >= 20,
                 f"{qid} gold has at least 20 words", f"got {word_count} words")

        chapter = gold.get("chapter") if isinstance(gold, dict) else None
        paragraph = gold.get("paragraph_in_chapter") if isinstance(gold, dict) else None
        if is_int(chapter) and is_int(paragraph):
            expected_chunk_id = f"pg43-chapters-1-5:{chapter:02d}:{paragraph:03d}"
        else:
            expected_chunk_id = None
        actual_chunk_id = q.get("gold_chunk_id")
        ch.check(expected_chunk_id is not None and actual_chunk_id == expected_chunk_id,
                 f"{qid} gold_chunk_id matches chapter/paragraph",
                 f"got {actual_chunk_id!r}, expected {expected_chunk_id!r}")

        gold_sha = (hashlib.sha256(gold_text.encode("utf-8")).hexdigest()
                    if isinstance(gold_text, str) else None)
        record_list = chunks.get(actual_chunk_id) if isinstance(actual_chunk_id, str) else None
        if not record_list:
            chunk_ok = False
            chunk_detail = f"chunk id {actual_chunk_id!r} not found"
        elif len(record_list) != 1:
            chunk_ok = False
            chunk_detail = f"{len(record_list)} chunks with id {actual_chunk_id!r}"
        else:
            got_sha = record_list[0].get("text_sha256")
            chunk_ok = isinstance(got_sha, str) and gold_sha is not None and got_sha == gold_sha
            chunk_detail = f"chunk text_sha256 {got_sha!r}, expected {gold_sha!r}"
        ch.check(chunk_ok, f"{qid} gold_chunk_id chunk text_sha256 matches gold text",
                 chunk_detail if not chunk_ok else "")

    fresh_keys = []
    for q in questions:
        key = heldout_paragraph_key(q.get("gold_passage"))
        if key is not None:
            fresh_keys.append(key)
    seen_keys = {}
    for key in fresh_keys:
        seen_keys[key] = seen_keys.get(key, 0) + 1
    duplicate_keys = [key for key, count in seen_keys.items() if count > 1]
    ch.check(not duplicate_keys, "gold paragraphs are pairwise distinct within fresh file",
             f"duplicates: {duplicate_keys[:5]}")

    original_keys = set()
    if isinstance(test_set, dict) and isinstance(test_set.get("questions"), list):
        for oq in test_set["questions"]:
            if isinstance(oq, dict) and isinstance(oq.get("gold_passage"), dict):
                key = heldout_paragraph_key(oq["gold_passage"])
                if key is not None:
                    original_keys.add(key)
    overlapping_original = sorted({key for key in fresh_keys if key in original_keys},
                                 key=repr)
    ch.check(not overlapping_original,
             "no fresh gold paragraph overlaps an original test-set gold paragraph",
             f"overlaps: {overlapping_original[:5]}")
    heldout_keys = set()
    if heldout_data is not None:
        for hq in heldout_data["questions"]:
            if isinstance(hq, dict) and isinstance(hq.get("gold_passage"), dict):
                key = heldout_paragraph_key(hq["gold_passage"])
                if key is not None:
                    heldout_keys.add(key)
    overlapping_heldout = sorted({key for key in fresh_keys if key in heldout_keys},
                                 key=repr)
    ch.check(heldout_data is not None and not overlapping_heldout,
             "no fresh gold paragraph overlaps a held-out gold paragraph",
             (f"tests/test-set-heldout.json unavailable: {heldout_error}"
              if heldout_data is None else f"overlaps: {overlapping_heldout[:5]}"))

    chapter_counts = {c: 0 for c in range(1, 6)}
    invalid_chapters = []
    for q in questions:
        gold = q.get("gold_passage")
        chapter = gold.get("chapter") if isinstance(gold, dict) else None
        if is_int(chapter) and chapter in chapter_counts:
            chapter_counts[chapter] += 1
        else:
            invalid_chapters.append((q.get("id"), chapter))
    counts_text = ", ".join(f"chapter {c}: {chapter_counts[c]}" for c in range(1, 6))
    ch.check(not invalid_chapters,
             f"chapters present are among 1 to 5; per-chapter question counts: {counts_text}",
             f"invalid chapters: {invalid_chapters[:5]}")

    all_kinds = set()
    for q in questions:
        kind = q.get("kind")
        all_kinds.add(kind if isinstance(kind, str) else repr(kind))
    ch.check(len(all_kinds) >= 2, "whole fresh file has at least 2 different kinds",
             f"got {sorted(all_kinds)}")

    seal_name = ("seal: sha256 of fresh file equals SHA256 line in "
                 "docs/engineering/lab01-wp4c-fresh-set.md")
    actual_sha = hashlib.sha256(fresh_bytes).hexdigest()
    seal_path = lab / "docs" / "engineering" / "lab01-wp4c-fresh-set.md"
    try:
        seal_text = seal_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        ch.check(False, seal_name, f"cannot read seal doc: {type(exc).__name__}: {exc}")
    else:
        matches = []
        for line in seal_text.splitlines():
            m = FRESH_SEAL_RE.fullmatch(line)
            if m:
                matches.append(m.group(1))
        if not matches:
            ch.check(False, seal_name,
                     "no line exactly 'SHA256 (tests/test-set-fresh.json): <64 lowercase hex>'")
        elif len(matches) > 1:
            ch.check(False, seal_name, f"expected one SHA256 line, found {len(matches)}")
        else:
            ch.check(matches[0] == actual_sha, seal_name,
                     f"recorded {matches[0]}, actual {actual_sha}")


def resolve_input_path(arg_text, script):
    arg = Path(arg_text)
    if arg.is_absolute() or arg.exists():
        return arg.resolve()
    candidate = script.parents[3] / arg
    return candidate.resolve() if candidate.exists() else arg.resolve()


def main(argv):
    ch = Checks()
    raw_args = list(argv[1:])
    heldout_arg = None
    fresh_arg = None
    fresh_arg_error = False
    positional = []
    arg_error = None
    i = 0
    while i < len(raw_args):
        token = raw_args[i]
        if token == "--heldout":
            if i + 1 >= len(raw_args):
                arg_error = "expected PATH after --heldout"
                break
            heldout_arg = raw_args[i + 1]
            i += 2
        elif token.startswith("--heldout="):
            heldout_arg = token[len("--heldout="):]
            if heldout_arg == "":
                arg_error = "expected PATH after --heldout"
                break
            i += 1
        elif token == "--fresh":
            if i + 1 >= len(raw_args):
                arg_error = "expected PATH after --fresh"
                fresh_arg_error = True
                break
            fresh_arg = raw_args[i + 1]
            i += 2
        elif token.startswith("--fresh="):
            fresh_arg = token[len("--fresh="):]
            if fresh_arg == "":
                arg_error = "expected PATH after --fresh"
                fresh_arg_error = True
                break
            i += 1
        else:
            positional.append(token)
            i += 1
    if arg_error:
        usage = ("usage: python3 verify_test_set.py [REPO_LAB_DIR] [RAW_PG43_PATH] "
                 "[--heldout PATH]")
        if fresh_arg_error:
            usage += " [--fresh PATH]"
        print(usage, file=sys.stderr)
        ch.check(False, "command-line arguments", arg_error)
        ch.summary()
        return 1
    if len(positional) > 2:
        usage = ("usage: python3 verify_test_set.py [REPO_LAB_DIR] [RAW_PG43_PATH]")
        if fresh_arg is not None:
            usage += " [--heldout PATH] [--fresh PATH]"
        print(usage, file=sys.stderr)
        ch.check(False, "command-line arguments", "expected at most REPO_LAB_DIR and RAW_PG43_PATH")
        ch.summary()
        return 1
    script = Path(__file__).resolve()
    if len(positional) >= 1:
        lab = resolve_input_path(positional[0], script)
    else:
        lab = script.parents[2]
    raw_arg = positional[1] if len(positional) == 2 else None
    heldout_path = (resolve_input_path(heldout_arg, script)
                    if heldout_arg is not None else None)
    fresh_path = (resolve_input_path(fresh_arg, script)
                  if fresh_arg is not None else None)
    try:
        test_set_text = (lab / "tests" / "test-set.json").read_text(encoding="utf-8")
        test_set = json.loads(test_set_text)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        ch.check(False, "test-set.json is readable UTF-8 JSON", f"{type(exc).__name__}: {exc}")
        ch.summary()
        return 1
    try:
        corpus_bytes = (lab / "tests" / "corpus" / "pg43-chapters-1-5.txt").read_bytes()
        corpus = corpus_bytes.decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        ch.check(False, "corpus file is readable UTF-8 text", f"{type(exc).__name__}: {exc}")
        ch.summary()
        return 1
    full_bytes = full_text = full_error = None
    try:
        full_bytes = (lab / "tests" / "corpus" / "pg43-cleaned-full.txt").read_bytes()
        full_text = full_bytes.decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        full_bytes = full_text = None
        full_error = f"{type(exc).__name__}: {exc}"
    run_checks(ch, test_set, corpus_bytes, corpus, full_bytes, full_text, full_error=full_error)
    if raw_arg:
        if not isinstance(test_set, dict):
            ch.check(False, "raw checks skipped: test-set.json root is not a JSON object",
                     f"got {type(test_set).__name__}")
        elif not isinstance(test_set.get("corpus"), dict):
            ch.check(False, "raw checks skipped: corpus metadata is not a JSON object",
                     f"got {type(test_set.get('corpus')).__name__}")
        else:
            try:
                raw_bytes_data = Path(raw_arg).read_bytes()
                raw_text = raw_bytes_data.decode("utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                ch.check(False, f"raw file {raw_arg!r} is readable UTF-8",
                         f"{type(exc).__name__}: {exc}")
            else:
                corpus_meta = test_set["corpus"]
                excerpt_meta = corpus_meta.get("excerpt")
                if not isinstance(excerpt_meta, dict):
                    excerpt_meta = {}
                check_raw(ch, raw_bytes_data, raw_text, corpus_meta, excerpt_meta, corpus, full_text)
    if heldout_path is not None:
        ch.prefix = "heldout "
        try:
            heldout = json.loads(heldout_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            ch.check(False, f"held-out file {heldout_arg!r} is readable UTF-8 JSON",
                     f"{type(exc).__name__}: {exc}")
        else:
            run_heldout_checks(ch, heldout, test_set, corpus, lab)
    if fresh_path is not None:
        ch.prefix = "fresh "
        try:
            fresh_bytes = fresh_path.read_bytes()
            fresh_text = fresh_bytes.decode("utf-8")
            fresh = json.loads(fresh_text)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            ch.check(False, f"fresh file {fresh_arg!r} is readable UTF-8 JSON",
                     f"{type(exc).__name__}: {exc}")
        else:
            run_fresh_checks(ch, fresh, test_set, corpus, lab, fresh_bytes)
    ch.summary()
    return 1 if ch.fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
