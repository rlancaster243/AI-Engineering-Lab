#!/usr/bin/env python3
"""Build tests/test-set-heldout.json from the five writer drafts (tests/heldout/drafts/ch1..ch5.json).

The gold blocks (text, line range, chapter title) and the gold chunk ids come from the corpus and the
committed chunker output, never from a writer. Reads only the corpus excerpt, the original test set (for
the corpus block, the original gold paragraphs and question texts), the chunker output and the drafts.
Never reads any retrieval result. Usage: python3 -B build_heldout.py [LAB_DIR]   (default: two levels up)
"""
import hashlib, json, re, sys
from pathlib import Path

HEADINGS = ["STORY OF THE DOOR", "SEARCH FOR MR. HYDE", "DR. JEKYLL WAS QUITE AT EASE",
            "THE CAREW MURDER CASE", "INCIDENT OF THE LETTER"]
KINDS = ("character", "event", "setting", "dialogue")
KEYS = {"chapter", "paragraph_in_chapter", "question", "kind", "reference_answer_note", "uniqueness_check"}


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
        start, n = None, 0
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
    used = {(q["gold_passage"]["chapter"], q["gold_passage"]["paragraph_in_chapter"])
            for q in orig["questions"] if q.get("gold_passage")}
    orig_texts = {norm(q["question"]) for q in orig["questions"]}
    chunks = {}
    for line in (lab / "chunker/output/pg43-chapters-1-5.chunks.jsonl").read_text(encoding="utf-8").splitlines():
        c = json.loads(line)
        chunks[c["id"]] = c
    items = []
    for ch in range(1, 6):
        draft = json.loads((lab / f"tests/heldout/drafts/ch{ch}.json").read_text(encoding="utf-8"))
        if not isinstance(draft, list) or len(draft) != 6:
            raise SystemExit(f"ch{ch}: draft must be a list of 6")
        for d in draft:
            if set(d) != KEYS:
                raise SystemExit(f"ch{ch}: draft keys are {sorted(d)}")
            if d["chapter"] != ch:
                raise SystemExit(f"ch{ch}: wrong chapter {d['chapter']}")
            items.append(d)
    items.sort(key=lambda d: (d["chapter"], d["paragraph_in_chapter"]))
    questions = []
    seen = set()
    for i, d in enumerate(items, 1):
        key = (d["chapter"], d["paragraph_in_chapter"])
        if key not in paras:
            raise SystemExit(f"no such paragraph {key}")
        if key in used or key in seen:
            raise SystemExit(f"paragraph {key} already used")
        seen.add(key)
        if d["kind"] not in KINDS:
            raise SystemExit(f"bad kind {d['kind']}")
        if norm(d["question"]) in orig_texts:
            raise SystemExit(f"question text equals an original question: {key}")
        a, b, text = paras[key]
        if len(text.split()) < 25:
            raise SystemExit(f"paragraph {key} has fewer than 25 words")
        cid = "pg43-chapters-1-5:%02d:%03d" % key
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != chunks[cid]["text_sha256"]:
            raise SystemExit(f"gold text hash differs from chunk {cid}")
        questions.append({
            "id": "H%02d" % i,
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
        "test_set_id": "lab01-heldout-1",
        "work_packet": "WP-4b",
        "status": "HELD-OUT, written from the corpus only (see tests/heldout/README.md); not part of test-set.json",
        "corpus": orig["corpus"],
        "passage_granularity": orig["passage_granularity"],
        "counts": {"total": len(questions), "answerable": len(questions), "unanswerable": 0},
        "questions": questions,
    }
    path = lab / "tests/test-set-heldout.json"
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {path} with {len(questions)} questions")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
