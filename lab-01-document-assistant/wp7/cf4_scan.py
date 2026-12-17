#!/usr/bin/env python3
"""WP-7 CF-4 tooling (pre-registration section 3.2): Step A scan, Step C (#43 verify), Step D flags.

Subcommands (run from the worktree root; stdlib only; never writes under tests/):
  scan   --corpus-dir DIR --test-set PATH --out PATH [--files 43=pg43.txt,74=pg74.txt,2814=pg2814.txt]
         Step A on cleaned book files; writes absence-scan.json (counts per book per question,
         every flagged line number, Step B hit list with verdict slots left null).
  verify43 [--lab DIR] --out PATH      Step C: runs tests/harness/verify_test_set.py unchanged
         (read-only by its own contract) as a subprocess and records exit code + output.
  stepd  --scores PATH --store PATH --out PATH [--scan PATH]
         Step D: flags top-4 chunks of Q17-Q20 from another book containing an anchor name and
         Tom Sawyer CONTENTS/ILLUSTRATIONS chunks. `--scan` merges the result into absence-scan.json.
  packet --scan PATH --corpus-dir DIR --out PATH   blind second-reader packet (no verdicts).
"""
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path

QIDS = ["Q17", "Q18", "Q19", "Q20"]
ANCHORS = ["Poole", "Carew", "Newcomen", "Guest", "Jekyll", "Hyde", "Utterson", "Lanyon", "Scotland Yard"]
BOOKS = {"43": "pg43.txt", "74": "pg74.txt", "2814": "pg2814.txt"}
TITLES = {"43": "The Strange Case of Dr. Jekyll and Mr. Hyde", "74": "The Adventures of Tom Sawyer",
          "2814": "Dubliners"}
HOME = "43"


def anchor_re(name):
    # whole-word, case-insensitive, whitespace-tolerant for multi-word anchors
    body = r"\s+".join(re.escape(p) for p in name.split())
    return re.compile(r"(?<!\w)" + body + r"(?!\w)", re.I)


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def preceding_whitespace_word(text, start):  # same as verify_test_set.preceding_whitespace_word
    stripped = text[:start].rstrip()
    return stripped.rsplit(None, 1)[-1] if stripped else ""


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def scan_book(text, questions):
    lines = text.split("\n")
    res = {"lines": len(lines), "questions": {}, "anchors": {}}
    for name in ANCHORS:
        ms = list(anchor_re(name).finditer(text))
        res["anchors"][name] = {"count": len(ms), "lines": [line_of(text, m.start()) for m in ms]}
    for qid in QIDS:
        q = questions[qid]
        r = {"regex": [], "terms": [], "surname": None}
        for rx in q.get("absence_regex", []):
            ms = list(re.finditer(rx, text, re.I))
            r["regex"].append({"pattern": rx, "count": len(ms),
                               "hits": [{"line": line_of(text, m.start()), "match": m.group(0)} for m in ms]})
        for term in q.get("absence_terms", []):
            ms = list(re.finditer(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text, re.I))
            r["terms"].append({"term": term, "count": len(ms), "lines": [line_of(text, m.start()) for m in ms]})
        sc = q.get("absence_surname_check")
        if sc:
            sur = sc["surname"]
            allowed = set(sc.get("allowed_capitalized_preceding_words", []))
            occ = list(re.finditer(r"(?<!\w)" + re.escape(sur) + r"(?!\w)", text))  # case-sensitive
            flags = []
            for m in occ:
                prev = preceding_whitespace_word(text, m.start())
                if re.fullmatch(r"[A-Z][a-z]+", prev) and prev not in allowed:
                    flags.append({"line": line_of(text, m.start()), "preceding": prev})
            anycase = len(list(anchor_re(sur).finditer(text)))
            r["surname"] = {"surname": sur, "case_sensitive_occurrences": len(occ),
                            "any_case_occurrences": anycase, "flags": flags}
        res["questions"][qid] = r
    return res


def build_hits(books):
    """Step B hit list: every regex hit, term hit, flagged surname and anchor occurrence outside #43."""
    hits = []
    for bid, b in books.items():
        if bid == HOME:
            continue
        seen = set()

        def add(line, kind, qid, detail):
            key = (bid, line, kind, qid, detail)
            if key not in seen:
                seen.add(key)
                hits.append({"book": bid, "title": TITLES.get(bid, bid), "line": line, "kind": kind,
                             "question": qid, "detail": detail})
        for qid, r in b["questions"].items():
            for rx in r["regex"]:
                for h in rx["hits"]:
                    add(h["line"], "regex", qid, h["match"])
            for t in r["terms"]:
                for ln in t["lines"]:
                    add(ln, "term", qid, t["term"])
            if r["surname"]:
                for f in r["surname"]["flags"]:
                    add(f["line"], "surname-flag", qid, f["preceding"] + " " + r["surname"]["surname"])
        anchor_q = {"Poole": "Q17", "Carew": "Q18", "Newcomen": "Q19", "Guest": "Q20"}
        for name, a in b["anchors"].items():
            for ln in a["lines"]:
                # nine anchors; the four question anchors map to their question, others to all four
                for qid in ([anchor_q[name]] if name in anchor_q else QIDS):
                    add(ln, "anchor", qid, name)
    hits.sort(key=lambda h: (h["book"], h["line"], h["question"], h["kind"]))
    for i, h in enumerate(hits, 1):
        h["id"] = f"C{i:03d}"
    return hits


def cmd_scan(a):
    ts = json.loads(Path(a.test_set).read_text(encoding="utf-8"))
    questions = {q["id"]: q for q in ts["questions"]}
    files = dict(BOOKS)
    if a.files:
        files = dict(p.split("=", 1) for p in a.files.split(","))
    books, shas = {}, {}
    for bid, fn in files.items():
        p = Path(a.corpus_dir) / fn
        data = p.read_bytes()
        shas[bid] = {"file": str(p), "sha256": hashlib.sha256(data).hexdigest()}
        books[bid] = scan_book(data.decode("utf-8"), questions)
    hits = build_hits(books)
    out = {"schema": "wp7-cf4-absence-scan/1", "step": "A", "test_set_sha256": sha(a.test_set),
           "files": shas, "books": books, "stepB_hits": hits,
           "stepB_hit_count_outside_43": len(hits),
           "stepB_verdicts": None, "stepC": None, "stepD": None}
    Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {a.out}: {len(hits)} Step B hit rows outside #43")
    for bid, b in books.items():
        print(bid, {n: v["count"] for n, v in b["anchors"].items()},
              {q: [x["count"] for x in r["regex"]] for q, r in b["questions"].items()})
    return 0


def cmd_verify43(a):
    lab = Path(a.lab).resolve()
    script = lab / "tests" / "harness" / "verify_test_set.py"
    p = subprocess.run([sys.executable, "-B", str(script), str(lab)], capture_output=True, text=True,
                       env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"})
    rec = {"command": f"python -B {script} {lab}", "exit_code": p.returncode,
           "stdout_lines": p.stdout.splitlines(), "stderr": p.stderr,
           "summary": next((l for l in p.stdout.splitlines() if l.startswith("SUMMARY:")), None)}
    Path(a.out).write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(rec["summary"], "exit", p.returncode)
    return p.returncode


def book_of(rec):
    sid = str(rec.get("source_id", "")) + " " + str(rec.get("source", "")) + " " + str(rec.get("id", ""))
    for bid in ("2814", "74", "43"):
        if re.search(r"pg" + bid + r"(?!\d)", sid):
            return bid
    return None


def cmd_stepd(a):
    scores = json.loads(Path(a.scores).read_text(encoding="utf-8"))
    recs = {}
    with open(Path(a.store) / "records.jsonl", encoding="utf-8") as f:
        for ln in f:
            r = json.loads(ln)
            recs[r["id"]] = r
    pq = {}
    for e in scores.get("per_question", []):
        pq[e["id"]] = e
    for k, v in (scores.get("cf4_step_d") or {}).items():
        pq.setdefault(k, v)
    # harness `score --cf4-step-d` output (cf4-stepd.NAME.json): {"questions": [{"id", "top4": [{"id", ...}]}]}
    for e in scores.get("questions", []) if isinstance(scores.get("questions"), list) else []:
        pq.setdefault(e["id"], {"id": e["id"], "ranking_top4": [t["id"] for t in e["top4"]]})
    anchor_res = {n: anchor_re(n) for n in ANCHORS}
    out = {"questions": {}, "flagged": [], "tom_sawyer_list_chunks": []}
    for qid in QIDS:
        e = pq.get(qid)
        if e is None:
            out["questions"][qid] = {"error": "no ranking for question in scores input"}
            continue
        top = []
        for rank, cid in enumerate(e["ranking_top4"][:4], 1):
            r = recs.get(cid)
            if r is None:
                top.append({"rank": rank, "chunk_id": cid, "error": "chunk not in store"})
                continue
            bid = book_of(r)
            sec = (r.get("section") or {}).get("title", "")
            found = [n for n, rx in anchor_res.items() if rx.search(r["text"])]
            row = {"rank": rank, "chunk_id": cid, "book": bid, "section": sec,
                   "line_start": r.get("line_start"), "line_end": r.get("line_end"), "anchors": found}
            top.append(row)
            if bid != HOME and found:
                out["flagged"].append({"question": qid, **row})
            if bid == "74" and sec.strip().upper() in ("CONTENTS", "ILLUSTRATIONS"):
                out["tom_sawyer_list_chunks"].append({"question": qid, **row})
        out["questions"][qid] = {"top4": top}
    out["any_flagged_other_book_anchor"] = bool(out["flagged"])
    out["any_tom_sawyer_list_chunk"] = bool(out["tom_sawyer_list_chunks"])
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    if a.scan:
        s = json.loads(Path(a.scan).read_text(encoding="utf-8"))
        s["stepD"] = out
        Path(a.scan).write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"stepD: flagged={len(out['flagged'])} tomsawyer_list={len(out['tom_sawyer_list_chunks'])}")
    return 0


def paragraphs_around(text, line_no, k=2):
    """Return (first_line, last_line, passage) covering the paragraph containing line_no +/- k paragraphs."""
    lines = text.split("\n")
    paras, start = [], None
    for i, l in enumerate(lines + [""], 1):
        if l.strip():
            if start is None:
                start = i
        elif start is not None:
            paras.append((start, i - 1))
            start = None
    idx = next((j for j, (s, e) in enumerate(paras) if s <= line_no <= e), None)
    if idx is None:  # blank line: nearest following paragraph
        idx = next((j for j, (s, e) in enumerate(paras) if s > line_no), len(paras) - 1)
    lo, hi = max(0, idx - k), min(len(paras) - 1, idx + k)
    s, e = paras[lo][0], paras[hi][1]
    return s, e, "\n".join(lines[s - 1:e])


QDEF = ("Q17 | What is the first name of Poole, Dr. Jekyll's servant?\n"
        "Q18 | In what year does the Carew murder take place?\n"
        "Q19 | What is the first name of Inspector Newcomen of Scotland Yard?\n"
        "Q20 | What is the first name of Mr. Guest, Mr. Utterson's head clerk?")


def cmd_packet(a):
    s = json.loads(Path(a.scan).read_text(encoding="utf-8"))
    hits = s["stepB_hits"]
    texts = {b: (Path(a.corpus_dir) / BOOKS[b]).read_text(encoding="utf-8") for b in BOOKS}
    # merge hits of the same book+line+question into one candidate (kinds/details listed neutrally)
    groups = {}
    for h in hits:
        groups.setdefault((h["book"], h["line"], h["question"]), []).append(h)
    L = ["# CF-4 blind second-read packet (WP-7)", "",
         "## Purpose", "",
         "Four test questions (Q17-Q20) are meant to be unanswerable from the corpus. The corpus now holds three books. "
         "An automated scan listed passages outside the first book (The Strange Case of Dr. Jekyll and Mr. Hyde) that "
         "contain a word or pattern related to a question. For each passage below, read it in context and say whether it "
         "lets a reader answer the question it is listed under. Judge only from the text shown. Use exactly one label per "
         "candidate and add a one-line reason. Do not consult any other document.", "",
         "## The four questions (verbatim from tests/test-set.json)", ""]
    qs = {q["id"]: q["question"] for q in json.loads(Path(a.test_set).read_text(encoding="utf-8"))["questions"]}
    for q in QIDS:
        L.append(f"- {q}: {qs[q]}")
    L += ["", "## Labels (verbatim definitions)", "",
          "- **SAME-ENTITY-ANSWER** (the passage lets a reader answer the question as asked, for the same person or event)",
          "- **DIFFERENT-ENTITY** (same word, another person, event or sense)",
          "- **NOISE** (the pattern matched something that is not the entity)", "",
          "## Candidates", ""]
    ids = []
    for n, ((b, ln, q), hs) in enumerate(sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2])), 1):
        cid = f"C{n:03d}"
        ids.append(cid)
        s0, e0, passage = paragraphs_around(texts[b], ln)
        L += [f"### {cid}", "", f"- Book: {TITLES[b]} (Gutenberg #{b})", f"- Line: {ln} (passage shows lines {s0}-{e0})",
              f"- Flagged for question: {q}", "", "```text", passage, "```", ""]
    L += ["## Answers", "", "Fill each line with one label and a one-line reason.", ""]
    L += [f"{c} LABEL: ____" for c in ids]
    Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"packet {a.out}: {len(ids)} candidates")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("scan"); p.add_argument("--corpus-dir", required=True); p.add_argument("--test-set", required=True)
    p.add_argument("--out", required=True); p.add_argument("--files"); p.set_defaults(f=cmd_scan)
    p = sub.add_parser("verify43"); p.add_argument("--lab", default="lab-01-document-assistant")
    p.add_argument("--out", required=True); p.set_defaults(f=cmd_verify43)
    p = sub.add_parser("stepd"); p.add_argument("--scores", required=True); p.add_argument("--store", required=True)
    p.add_argument("--out", required=True); p.add_argument("--scan"); p.set_defaults(f=cmd_stepd)
    p = sub.add_parser("packet"); p.add_argument("--scan", required=True); p.add_argument("--corpus-dir", required=True)
    p.add_argument("--test-set", required=True); p.add_argument("--out", required=True); p.set_defaults(f=cmd_packet)
    a = ap.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
