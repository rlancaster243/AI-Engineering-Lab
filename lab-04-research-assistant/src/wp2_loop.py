"""Run the question-only search, fetch, and draft pipeline."""

import json

from corpus import Corpus, FetchError
from drafter import draft
from fake_search import FakeSearch


DRAFTS_FILE = "wp2-drafts.json"
LOG_FILE = "wp2-search-fetch-log.jsonl"


def read_questions(path):
    rows = json.loads(path.read_text(encoding="utf-8"))["questions"]
    questions = [(row["id"], row["text"]) for row in rows]
    if not questions or len({ident for ident, _ in questions}) != len(questions):
        raise ValueError("Questions must have unique ids and cannot be empty")
    if any(not isinstance(value, str) or not value.strip()
           for question in questions for value in question):
        raise ValueError("Question ids and text must be non-empty strings")
    return sorted(questions)


def run_loop(question_path, corpus_dir, output_dir):
    questions = read_questions(question_path)
    corpus = Corpus(corpus_dir)
    search = FakeSearch(corpus)
    output_dir.mkdir(parents=True, exist_ok=True)
    drafts = []
    sequence = 0
    with (output_dir / LOG_FILE).open("w", encoding="utf-8", newline="\n") as log:
        def record(ident, event, **fields):
            nonlocal sequence
            sequence += 1
            row = dict(question_id=ident, sequence=sequence, event=event, **fields)
            log.write(json.dumps(row, ensure_ascii=False) + "\n")

        for ident, query in questions:
            hits = search.search(query)
            record(ident, "search", query=query, results=hits)
            fetched = []
            for name in dict.fromkeys(hit["source"] for hit in hits):
                try:
                    source = corpus.fetch(name)
                except FetchError as exc:
                    record(ident, "fetch", source=name, sha256=exc.digest, manifest_ok=False)
                    raise
                record(ident, "fetch", source=name, sha256=source.sha256, manifest_ok=True)
                fetched.append(source)
            drafts.append(draft(ident, query, fetched))

    (output_dir / DRAFTS_FILE).write_text(
        json.dumps(drafts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
