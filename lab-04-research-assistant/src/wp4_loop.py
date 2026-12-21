"""Run the WP-4 question-only search, fetch, and draft loop with error handling."""

import json

from corpus import Corpus, FetchError
from drafter import draft
from search_adapter import DEFAULT_ADAPTER, safe_search, select_adapter
from wp2_loop import read_questions


DRAFTS_FILE = "wp4-drafts.json"
LOG_FILE = "wp4-search-fetch-log.jsonl"


def wp3_log_view(log):
    """Return a WP-3-compatible view without adapter fields or search_error events."""
    return [
        {key: value for key, value in row.items() if key != "adapter"}
        for row in log
        if row.get("event") != "search_error"
    ]


def write_log(path, rows):
    with path.open("w", encoding="utf-8", newline="\n") as log:
        for row in rows:
            log.write(json.dumps(row, ensure_ascii=False) + "\n")


def run_questions(questions, corpus, adapter, start_sequence=0):
    """Run (id, text) pairs through safe_search, Corpus.fetch, and unchanged drafter."""
    drafts = []
    rows = []
    sequence = start_sequence
    manifest_sources = set(corpus.hashes)

    def record(ident, event, **fields):
        nonlocal sequence
        sequence += 1
        rows.append(dict(
            adapter=adapter.name,
            question_id=ident,
            sequence=sequence,
            event=event,
            **fields,
        ))

    for ident, query in questions:
        hits, error = safe_search(adapter, query, manifest_sources)
        if error is not None:
            record(ident, "search_error", query=query, reason=error)
            drafts.append(draft(ident, query, []))
            continue
        record(ident, "search", query=query, results=hits)
        fetched = []
        for name in dict.fromkeys(hit["source"] for hit in hits):
            try:
                source = corpus.fetch(name)
            except FetchError as exc:
                record(ident, "fetch", source=name, sha256=exc.digest,
                       manifest_ok=False, reason=str(exc))
                continue
            record(ident, "fetch", source=name, sha256=source.sha256, manifest_ok=True)
            fetched.append(source)
        drafts.append(draft(ident, query, fetched))

    return drafts, rows


def run_loop(question_path, corpus_dir, output_dir, *, adapter=None, adapter_name=DEFAULT_ADAPTER):
    """Run WP-4 loop from a question file and write drafts and JSONL log."""
    questions = read_questions(question_path)
    corpus = Corpus(corpus_dir)
    if adapter is None:
        adapter = select_adapter(adapter_name, corpus)
        if isinstance(adapter, dict):
            raise ValueError(adapter["reason"])
    output_dir.mkdir(parents=True, exist_ok=True)
    drafts, rows = run_questions(questions, corpus, adapter)
    write_log(output_dir / LOG_FILE, rows)
    (output_dir / DRAFTS_FILE).write_text(
        json.dumps(drafts, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return drafts, rows
