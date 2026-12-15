#!/usr/bin/env python3
"""Read-only checks for the WP-1 test set and corpus excerpt.
Usage: python3 verify_test_set.py [REPO_LAB_DIR] [RAW_PG43_PATH]
Default REPO_LAB_DIR is the lab-01-document-assistant folder two levels above this
script. Prints one PASS/FAIL line per check and a final "FAILS: n" line; exits 1 on
any failure. Never writes a file.
"""
import hashlib, json, re, sys
from pathlib import Path
HEADINGS = ["STORY OF THE DOOR", "SEARCH FOR MR. HYDE", "DR. JEKYLL WAS QUITE AT EASE",
            "THE CAREW MURDER CASE", "INCIDENT OF THE LETTER"]
START_RE = re.compile(r"\*\*\*\s*START OF (?:THE )?PROJECT GUTENBERG EBOOK.*?\*\*\*", re.I | re.S)
END_RE = re.compile(r"\*\*\*\s*END OF (?:THE )?PROJECT GUTENBERG EBOOK.*?\*\*\*", re.I | re.S)
class Checks:
    def __init__(self):
        self.fails = 0
    def check(self, ok, name, detail=""):
        if ok:
            print("PASS " + name)
        else:
            self.fails += 1
            detail = str(detail).replace("\n", "\\n")
            print("FAIL " + name + (" -- " + detail if detail else ""))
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
    errs = []
    ls, le, txt = p.get("line_start"), p.get("line_end"), p.get("text")
    if not (isinstance(ls, int) and isinstance(le, int) and 1 <= ls <= le <= total):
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
        if p.get("chapter") != exp_num or p.get("chapter_title") != exp_title:
            errs.append(f"chapter/title mismatch (expected {exp_num} {exp_title!r})")
        paras = chapter_paragraphs(lines, hi, total)
        pnum = next((n for n, (s, e) in enumerate(paras, 1) if s <= ls <= e), None)
        if p.get("paragraph_in_chapter") != pnum:
            errs.append(f"paragraph_in_chapter mismatch (expected {pnum})")
    name = f"{qid} {kind} lines {ls}-{le}: verbatim, one paragraph, unique, chapter, paragraph"
    ch.check(not errs, name, "; ".join(errs))
def main(argv):
    if len(argv) > 3:
        print("usage: python3 verify_test_set.py [REPO_LAB_DIR] [RAW_PG43_PATH]", file=sys.stderr)
        return 2
    script = Path(__file__).resolve()
    lab = Path(argv[1]).resolve() if len(argv) >= 2 else script.parents[2]
    raw_arg = argv[2] if len(argv) == 3 else None
    test_set = json.loads((lab / "tests" / "test-set.json").read_text(encoding="utf-8"))
    corpus_bytes = (lab / "tests" / "corpus" / "pg43-chapters-1-5.txt").read_bytes()
    corpus = corpus_bytes.decode("utf-8")
    lines = corpus.splitlines()
    total, ch = len(lines), Checks()
    found = [(i, line) for i, line in enumerate(lines) if line in HEADINGS]
    ok_headings = [line for _, line in found] == HEADINGS
    for i, _ in found:
        if (i > 0 and lines[i - 1].strip()) or (i + 1 < total and lines[i + 1].strip()):
            ok_headings = False
    ch.check(ok_headings, "chapter headings: 5 expected headings, ordered, alone, blank-surrounded")
    sha = hashlib.sha256(corpus_bytes).hexdigest()
    exp_sha = test_set.get("corpus", {}).get("excerpt", {}).get("sha256")
    ch.check(sha == exp_sha, "corpus sha256 equals corpus.excerpt.sha256", f"got {sha}, expected {exp_sha}")
    words = len(corpus.split())
    exp_words = test_set.get("corpus", {}).get("excerpt", {}).get("words")
    ch.check(words == exp_words, "corpus word count equals corpus.excerpt.words", f"got {words}, expected {exp_words}")
    questions, counts = test_set.get("questions", []), test_set.get("counts", {})
    answ = [q for q in questions if q.get("answerable") is True]
    unansw = [q for q in questions if q.get("answerable") is False]
    for label, actual, expected in (("total", len(questions), 20), ("answerable", len(answ), 16),
                                    ("unanswerable", len(unansw), 4)):
        ch.check(actual == expected and counts.get(label) == expected,
                 f"counts: {label} {expected} in questions and file",
                 f"got {actual}, file {counts.get(label)}")
    ids = [q.get("id") for q in questions]
    ch.check(len(ids) == len(set(ids)), "question ids are unique", f"{len(ids)} ids, {len(set(ids))} unique")
    qtexts = [q.get("question") for q in questions]
    ch.check(len(qtexts) == len(set(qtexts)), "question strings are unique",
             f"{len(qtexts)} questions, {len(set(qtexts))} unique")
    bad_a = [q.get("id") for q in answ if not q.get("gold_passage")]
    ch.check(not bad_a, "every answerable question has a gold_passage", f"missing: {bad_a}")
    bad_u = [q.get("id") for q in unansw if "gold_passage" not in q or q["gold_passage"] is not None]
    ch.check(not bad_u, "every unanswerable question has gold_passage null", f"non-null/missing: {bad_u}")
    for q in questions:
        for kind in ("gold_passage", "near_miss_passage"):
            if q.get(kind) is not None:
                check_passage(ch, corpus, lines, total, q.get("id"), kind, q[kind])
        if q.get("answerable") is False:
            for term in q.get("absence_terms", []):
                n = len(re.findall(re.escape(term), corpus, re.I))
                ch.check(n == 0, f"{q.get('id')} absence term {term!r}: 0 case-insensitive matches", f"found {n}")
            for rx in q.get("absence_regex", []):
                try:
                    n = len(re.findall(rx, corpus))
                except re.error as exc:
                    ch.check(False, f"{q.get('id')} absence regex {rx!r}: valid and 0 matches",
                             f"invalid regex: {exc}")
                    continue
                ch.check(n == 0, f"{q.get('id')} absence regex {rx!r}: 0 matches", f"found {n}")
    if raw_arg:
        cleaned = clean_raw(Path(raw_arg).read_bytes().decode("utf-8"))
        csha = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()
        exp_csha = test_set.get("corpus", {}).get("cleaned_text_sha256")
        ch.check(csha == exp_csha, "raw cleaned sha256 equals corpus.cleaned_text_sha256",
                 f"got {csha}, expected {exp_csha}")
        ex, clines = test_set.get("corpus", {}).get("excerpt", {}), cleaned.split("\n")
        s, e = ex.get("cleaned_text_line_start"), ex.get("cleaned_text_line_end")
        if isinstance(s, int) and isinstance(e, int) and 1 <= s <= e <= len(clines):
            ok_excerpt = corpus == "\n".join(clines[s - 1:e]) + "\n"
        else:
            ok_excerpt = False
        ch.check(ok_excerpt, f"excerpt equals cleaned lines {s}-{e} plus final newline")
    print(f"FAILS: {ch.fails}")
    return 1 if ch.fails else 0
if __name__ == "__main__":
    sys.exit(main(sys.argv))
