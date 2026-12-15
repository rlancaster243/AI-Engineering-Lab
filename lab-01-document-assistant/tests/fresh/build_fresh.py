#!/usr/bin/env python3
"""Build tests/test-set-fresh.json from the six writer drafts (tests/fresh/drafts/w01..w06.json) (WP-4c, step 1).

The gold blocks (text, line range, chapter title) and the gold chunk ids come from the corpus and the committed
chunker output, never from a writer. Reads only the corpus excerpt, the original test set and the held-out set (for
the corpus block and the gold paragraphs to stay clear of), the chunker output, tests/fresh/assignments.json, the
drafts and tests/fresh/edits.json (the integrator's recorded edits after the audits: reworded question or note, or a
dropped question; each with the auditor's finding). Never reads any retrieval result.
Usage: python3 -B build_fresh.py [LAB_DIR]   (default: two levels up)
"""
import hashlib, json, re, sys
from pathlib import Path

HEADINGS = ["STORY OF THE DOOR", "SEARCH FOR MR. HYDE", "DR. JEKYLL WAS QUITE AT EASE",
            "THE CAREW MURDER CASE", "INCIDENT OF THE LETTER"]
KINDS = ("character", "event", "setting", "dialogue")
KEYS = {"chapter", "paragraph_in_chapter", "question", "kind", "reference_answer_note", "uniqueness_check"}
MIN_WORDS = 20


def norm(s):
    return re.sub(r"\s+", " ", s.lower()).strip()


def paragraphs(text):
    lines = text.split("\n")
    total = len(lines)
    while total and lines[total - 1] == "":
        total -= 1
    lines = lines[:total]
    heads = [i for i, l in enumerate(lines) if l in HEADINGS]
    out = {}
    for ch, hi in enumerate(heads, 1):
        end = next((i for i in range(hi + 1, total) if lines[i] in HEADINGS), total)
        start = None
        spans = []
        for i in range(hi + 1, end):
            if lines[i].strip():
                if start is None:
                    start = i + 1
            elif start is not None:
                spans.append((start, i)); start = None
        if start is not None:
            spans.append((start, end))
        for n, (a, b) in enumerate(spans, 1):
            out[(ch, n)] = (a, b, "\n".join(lines[a - 1:b]))
    return out


def main(argv):
    lab = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parents[2]
    corpus_text = (lab / "tests/corpus/pg43-chapters-1-5.txt").read_text(encoding="utf-8")
    paras = paragraphs(corpus_text)
    orig = json.loads((lab / "tests/test-set.json").read_text(encoding="utf-8"))
    held = json.loads((lab / "tests/test-set-heldout.json").read_text(encoding="utf-8"))
    used, texts = set(), set()
    for ts in (orig, held):
        for q in ts["questions"]:
            texts.add(norm(q["question"]))
            if q.get("gold_passage"):
                used.add((q["gold_passage"]["chapter"], q["gold_passage"]["paragraph_in_chapter"]))
    chunks = {}
    for line in (lab / "chunker/output/pg43-chapters-1-5.chunks.jsonl").read_text(encoding="utf-8").splitlines():
        c = json.loads(line)
        chunks[c["id"]] = c
    spec = json.loads((lab / "tests/fresh/assignments.json").read_text(encoding="utf-8"))
    edits = json.loads((lab / "tests/fresh/edits.json").read_text(encoding="utf-8")) if (lab / "tests/fresh/edits.json").exists() else {"edits": []}
    by_key = {}
    for e in edits["edits"]:
        by_key[e["draft"]] = e
    used_edits = set()
    items = []
    for s in spec["sessions"]:
        if s["role"] != "writer":
            continue
        draft = json.loads((lab / ("tests/fresh/drafts/%s.json" % s["label"])).read_text(encoding="utf-8"))
        if not isinstance(draft, list) or not 1 <= len(draft) <= s["n"]:
            raise SystemExit("%s: draft must be a list of 1..%d" % (s["label"], s["n"]))
        for k, d in enumerate(draft, 1):
            if set(d) != KEYS:
                raise SystemExit("%s: draft keys are %s" % (s["label"], sorted(d)))
            if d["chapter"] != s["chapter"] or not s["para_lo"] <= d["paragraph_in_chapter"] <= s["para_hi"]:
                raise SystemExit("%s: question %d outside the assigned range" % (s["label"], k))
            e = by_key.get("%s:%d" % (s["label"], k))
            d = dict(d)
            d["origin"] = "%s:%d" % (s["label"], k)
            if e:
                used_edits.add(e["draft"])
                if e.get("drop"):
                    continue
                for f in ("question", "reference_answer_note", "kind"):
                    if f in e:
                        d[f] = e[f]
            items.append(d)
    if used_edits != set(by_key):
        raise SystemExit("edits refer to unknown drafts: %s" % sorted(set(by_key) - used_edits))
    items.sort(key=lambda d: (d["chapter"], d["paragraph_in_chapter"]))
    questions, seen = [], set()
    for i, d in enumerate(items, 1):
        key = (d["chapter"], d["paragraph_in_chapter"])
        if key not in paras:
            raise SystemExit("no such paragraph %s" % (key,))
        if key in used or key in seen:
            raise SystemExit("paragraph %s already used" % (key,))
        seen.add(key)
        if d["kind"] not in KINDS:
            raise SystemExit("bad kind %s" % d["kind"])
        if norm(d["question"]) in texts:
            raise SystemExit("question text equals an earlier question: %s" % (key,))
        texts.add(norm(d["question"]))
        a, b, text = paras[key]
        if len(text.split()) < MIN_WORDS:
            raise SystemExit("paragraph %s has fewer than %d words" % (key, MIN_WORDS))
        cid = "pg43-chapters-1-5:%02d:%03d" % key
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != chunks[cid]["text_sha256"]:
            raise SystemExit("gold text hash differs from chunk %s" % cid)
        questions.append({
            "id": "F%02d" % i,
            "answerable": True,
            "question": d["question"],
            "kind": d["kind"],
            "reference_answer_note": d["reference_answer_note"],
            "gold_passage": {
                "book": orig["corpus"]["title"],
                "gutenberg_id": 43,
                "chapter": d["chapter"],
                "chapter_title": HEADINGS[d["chapter"] - 1],
                "paragraph_in_chapter": d["paragraph_in_chapter"],
                "file": orig["corpus"]["excerpt"]["file"],
                "line_start": a,
                "line_end": b,
                "text": text,
            },
            "gold_chunk_id": cid,
        })
    out = {
        "test_set_id": "lab01-fresh-1",
        "work_packet": "WP-4c",
        "status": "FRESH AND SEALED, written from the corpus only (see tests/fresh/README.md); not part of test-set.json or test-set-heldout.json; nobody scores it before WP-4c step 5",
        "corpus": orig["corpus"],
        "passage_granularity": orig["passage_granularity"],
        "counts": {"total": len(questions), "answerable": len(questions), "unanswerable": 0},
        "questions": questions,
    }
    path = lab / "tests/test-set-fresh.json"
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote %s with %d questions" % (path, len(questions)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
