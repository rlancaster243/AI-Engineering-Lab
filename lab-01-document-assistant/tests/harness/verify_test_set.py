#!/usr/bin/env python3
"""Read-only checks for the WP-1 test set, excerpt, and full cleaned book.

Usage:
  python3 verify_test_set.py [REPO_LAB_DIR] [RAW_PG43_PATH]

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

    def check(self, ok, name, detail=""):
        if ok:
            self.passes += 1
            print("PASS " + name)
        else:
            self.fails += 1
            detail = str(detail).replace("\n", "\\n")
            print("FAIL " + name + (" -- " + detail if detail else ""))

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


def main(argv):
    ch = Checks()
    if len(argv) > 3:
        print("usage: python3 verify_test_set.py [REPO_LAB_DIR] [RAW_PG43_PATH]", file=sys.stderr)
        ch.check(False, "command-line arguments", "expected at most REPO_LAB_DIR and RAW_PG43_PATH")
        ch.summary()
        return 1
    script = Path(__file__).resolve()
    if len(argv) >= 2:
        arg = Path(argv[1])
        if arg.is_absolute() or arg.exists():
            lab = arg.resolve()
        else:
            candidate = script.parents[3] / arg
            lab = candidate.resolve() if candidate.exists() else arg.resolve()
    else:
        lab = script.parents[2]
    raw_arg = argv[2] if len(argv) == 3 else None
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
    ch.summary()
    return 1 if ch.fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
