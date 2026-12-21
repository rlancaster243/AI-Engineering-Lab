"""Compare saved WP-2 drafts and their fetch provenance with WP-1 fixtures."""

import argparse
import json
from pathlib import Path
import re

from corpus import Corpus
from drafter import NO_ANSWER, render_conflict_message
from fake_search import FakeSearch
from wp2_loop import DRAFTS_FILE, LOG_FILE


CANONICAL_QUESTION_IDS = frozenset(f"L04-Q{number:02d}" for number in range(1, 19))
LOG_FIELDS = {"question_id", "sequence", "event"}
LOG_EVENT_FIELDS = {
    "search": LOG_FIELDS | {"query", "results"},
    "fetch": LOG_FIELDS | {"source", "sha256", "manifest_ok"},
}


def default_fixture(lab):
    return lab / "tests/question-set.json"


def rows_by_id(rows):
    indexed = {}
    for row in rows:
        if row["id"] in indexed:
            raise ValueError(f'Duplicate id: {row["id"]}')
        indexed[row["id"]] = row
    return indexed


def load_questions(path):
    return rows_by_id(json.loads(path.read_text(encoding="utf-8"))["questions"])


def load_drafts(path):
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise ValueError("Drafts must be a list")
    for number, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f"Draft entry {number} must be an object")
        if not isinstance(row.get("id"), str):
            raise ValueError(f"Draft entry {number} must have a string id")
    return rows_by_id(rows)


def require_question_ids(label, actual, expected):
    missing = expected - actual
    extra = actual - expected
    if missing or extra:
        details = []
        if missing:
            details.append("missing ids: " + ", ".join(sorted(missing)))
        if extra:
            details.append("extra ids: " + ", ".join(sorted(extra)))
        raise ValueError(f"{label} must cover all {len(expected)} WP-1 question ids "
                         f"({'; '.join(details)})")


def load_canonical_questions(path):
    questions = load_questions(path)
    require_question_ids("Canonical fixture", questions.keys(), CANONICAL_QUESTION_IDS)
    return questions


def covers(citation, passage):
    return (citation["source"] == passage["source"]
            and citation["start_line"] <= passage["start_line"]
            and citation["end_line"] >= passage["end_line"])


def overlaps(citation, passage):
    return (citation["source"] == passage["source"]
            and citation["start_line"] <= passage["end_line"]
            and passage["start_line"] <= citation["end_line"])


def valid_source_range(record, documents):
    if not isinstance(record, dict):
        return False
    name = record.get("source")
    start, end = record.get("start_line"), record.get("end_line")
    return (isinstance(name, str) and name in documents
            and type(start) is int and type(end) is int
            and 1 <= start <= end <= len(documents[name].lines))


def citation_error(citation, verified, documents):
    if not isinstance(citation, dict):
        return "citation entry must be an object"
    name = citation.get("source")
    if not isinstance(name, str) or name not in verified:
        return f"citation lacks a verified fetch: {name}"
    start, end = citation.get("start_line"), citation.get("end_line")
    if not valid_source_range(citation, documents):
        return f"citation line range outside source: {name}"
    lines = documents[name].lines
    if citation.get("quote") != "\n".join(lines[start - 1:end]):
        return f"citation quote differs from fetched lines: {name}"
    return None


def check_log(log, questions, documents, search, problems):
    expected_hits = {ident: search.search(question["text"])
                     for ident, question in questions.items()}
    logged = set()
    searched = set()
    returned = {ident: set() for ident in questions}
    verified = {ident: set() for ident in questions}
    active_question = None
    for number, line in enumerate(log, 1):
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Log line {number} is not valid JSON: {exc.msg}") from exc
        if not isinstance(event, dict):
            raise ValueError(f"Log line {number} must contain a JSON object")
        ident = event.get("question_id")
        kind = event.get("event")
        if not isinstance(ident, str):
            # The runner starts each question's log group with its search.
            if kind == "search":
                candidates = [qid for qid, question in questions.items()
                              if question["text"] == event.get("query")]
                active_question = candidates[0] if len(candidates) == 1 else None
            if active_question is None:
                raise ValueError(f"Log record {number} has an invalid question_id")
            logged.add(active_question)
            problems[active_question].append("invalid log question_id")
            continue
        if ident not in questions:
            raise ValueError(f"Log references an unknown id: {ident}")
        logged.add(ident)
        if isinstance(kind, str) and kind in LOG_EVENT_FIELDS:
            unknown = event.keys() - LOG_EVENT_FIELDS[kind]
            if unknown:
                problems[ident].append(f"{kind} log record unknown fields: "
                                       + ", ".join(sorted(unknown)))
        if type(event.get("sequence")) is not int or event["sequence"] != number:
            problems[ident].append("out-of-order log sequence")
        if kind == "search":
            active_question = ident
            hits = event.get("results")
            if event.get("query") == questions[ident]["text"] and isinstance(hits, list):
                searched.add(ident)
                if hits != expected_hits[ident]:
                    problems[ident].append("logged search results differ from deterministic search")
                for hit in hits:
                    if isinstance(hit, dict):
                        unknown = hit.keys() - {"source", "start_line", "end_line", "score", "text"}
                        if unknown:
                            problems[ident].append("search result unknown fields: "
                                                   + ", ".join(sorted(unknown)))
                    if (valid_source_range(hit, documents)
                            and type(hit.get("score")) is int and hit["score"] > 0):
                        returned[ident].add(hit["source"])
                    else:
                        problems[ident].append("invalid search result")
            else:
                problems[ident].append("invalid search record")
        elif kind == "fetch":
            source = event.get("source")
            if (isinstance(source, str) and source in returned[ident] and source in documents
                    and event.get("manifest_ok") is True
                    and event.get("sha256") == documents[source].sha256):
                verified[ident].add(source)
            else:
                problems[ident].append(f"invalid fetch record: {source}")
        else:
            problems[ident].append("unknown log event")
    require_question_ids("Log", logged, questions.keys())
    for ident in questions:
        if ident not in searched:
            problems[ident].append("missing search record")
        expected_sources = {hit["source"] for hit in expected_hits[ident]}
        for source in sorted(expected_sources - verified[ident]):
            problems[ident].append(f"missing verified fetch for search result: {source}")
    return verified


def normalize(text):
    return " ".join(text.casefold().split())


def conflict_report_key(report, documents):
    sides = report.get("sides")
    if not isinstance(sides, list) or not sides:
        return None
    contents = set()
    for side in sides:
        if not valid_source_range(side, documents) or not isinstance(side.get("value"), str):
            return None
        contents.add((side["source"], normalize(side["value"])))
    return frozenset(contents)


def check_conflict_report(report, message, truth_sides, citations, documents, problems):
    sides = report.get("sides")
    if not isinstance(sides, list) or not sides:
        problems.append("missing conflict report sides")
        return
    verified_sides = []
    side_values = set()
    side_passages = set()
    side_source_values = set()
    for side in sides:
        if not valid_source_range(side, documents):
            problems.append("invalid conflict report side source or line range")
            continue
        unknown = side.keys() - {"source", "start_line", "end_line", "quote", "value", "claim"}
        if unknown:
            problems.append("conflict side unknown fields: " + ", ".join(sorted(unknown)))
        passage = (side["source"], side["start_line"], side["end_line"])
        if passage in side_passages:
            problems.append("duplicate conflict report side passage")
        side_passages.add(passage)
        quote = side.get("quote")
        if not any(citation["source"] == side["source"]
                   and citation["start_line"] == side["start_line"]
                   and citation["end_line"] == side["end_line"]
                   and citation["quote"] == quote for citation in citations):
            problems.append("conflict report side lacks a matching verified citation")
            continue
        value = side.get("value")
        normalized_value = normalize(value) if isinstance(value, str) else ""
        if not normalized_value or not re.search(
            r"(?<!\w)" + re.escape(normalized_value) + r"(?!\w)", normalize(quote)
        ):
            problems.append("conflict side value absent from its quote")
            continue
        if "claim" in side and side["claim"] != value:
            problems.append("conflict side claim differs from its value")
            continue
        source_value = (side["source"], normalized_value)
        if source_value in side_source_values:
            problems.append("duplicate conflict report side source and value")
        side_source_values.add(source_value)
        side_values.add(normalized_value)
        verified_sides.append(side)
    if len(side_values) < 2:
        problems.append("conflict report requires at least two sides with different values")
    truth_values = {normalize(side["claim"]) for side in truth_sides}
    if side_values - truth_values:
        problems.append("conflict report includes a value outside the ground-truth claims")
    if len(verified_sides) == len(sides) and message != render_conflict_message(verified_sides):
        problems.append("conflict message differs from the rendered report sides")
    if (len({side["source"] for side in verified_sides}) < 2
            or not all(any(overlaps(side, expected)
                           and normalize(side["value"]) == normalize(expected["claim"])
                           for side in verified_sides)
                       for expected in truth_sides)):
        problems.append("conflict report does not cover the ground-truth sides")


def check_draft(draft, question, citations, documents, problems):
    expected = {"conflict": "conflict", "answerable": "answered",
                "not_answerable": "abstained"}[question["question_type"]]
    if draft.get("status") != expected:
        problems.append(f"expected status {expected}")
    truth = question["ground_truth"]
    answer = draft.get("answer")
    reports = draft.get("conflicts")
    if expected != "conflict" and reports != []:
        problems.append(f"{expected} draft requires an empty conflicts list")
    if expected == "conflict":
        truth_sides = truth["conflict"]["sides"]
        if not isinstance(reports, list):
            reports = []
        unresolved = (bool(reports) and answer is None
                      and all(isinstance(report, dict) and report.get("status") == "unresolved"
                              for report in reports))
        if not unresolved:
            problems.append("missing unresolved conflict report")
        message = draft.get("message")
        seen_reports = set()
        for report in reports:
            if not isinstance(report, dict):
                continue
            unknown = report.keys() - {"status", "sides"}
            if unknown:
                problems.append("conflict report unknown fields: " + ", ".join(sorted(unknown)))
            key = conflict_report_key(report, documents)
            if key is not None:
                if key in seen_reports:
                    problems.append("duplicate conflict report")
                seen_reports.add(key)
            if unresolved:
                check_conflict_report(report, message, truth_sides, citations, documents, problems)
        if not all(any(overlaps(citation, side) for citation in citations)
                   for side in truth_sides):
            problems.append("missing citation for a conflict side")
    elif expected == "answered":
        if not isinstance(answer, str) or not answer.strip():
            problems.append("missing answer claim")
        if not any(covers(citation, passage) for citation in citations
                   for passage in truth["supporting_passages"]):
            problems.append("answer claim lacks a verified supporting citation")
    elif draft.get("citations", []) or answer is not None or draft.get("message") != NO_ANSWER:
        problems.append("abstention contains a claim or lacks the no-answer statement")


def compare(question_path, corpus_dir, output_dir, *, loop_question_path=None):
    questions = load_canonical_questions(question_path)
    loop_questions = questions
    if loop_question_path is not None:
        loop_questions = load_questions(loop_question_path)
        require_question_ids("Comparison input", loop_questions.keys(), questions.keys())
    drafts = load_drafts(output_dir / DRAFTS_FILE)
    require_question_ids("Drafts", drafts.keys(), questions.keys())
    corpus = Corpus(corpus_dir)
    documents = {name: corpus.fetch(name) for name in sorted(corpus.hashes)}
    problems = {ident: [] for ident in sorted(questions)}
    with (output_dir / LOG_FILE).open(encoding="utf-8") as log:
        verified = check_log(log, loop_questions, documents, FakeSearch(corpus), problems)

    counts = dict(drafts=len(drafts), matches=0, mismatches=0, citations=0,
                  citation_checks=0, citation_checks_passed=0, conflict_reports=0, abstentions=0)
    for ident in problems:
        draft = drafts[ident]
        missing = {"status", "answer", "message", "citations"} - draft.keys()
        if missing:
            problems[ident].append("draft missing fields: " + ", ".join(sorted(missing)))
        unknown = draft.keys() - {"id", "status", "answer", "message", "citations", "conflicts"}
        if unknown:
            problems[ident].append("draft unknown fields: " + ", ".join(sorted(unknown)))
        status = draft.get("status")
        reports = draft.get("conflicts")
        if isinstance(reports, list):
            counts["conflict_reports"] += sum(isinstance(report, dict) for report in reports)
        counts["abstentions"] += status == "abstained"
        citations = draft.get("citations", [])
        if not isinstance(citations, list):
            problems[ident].append("draft citations must be a list")
            citations = []
        message = draft.get("message")
        if message is not None and not isinstance(message, str):
            problems[ident].append("draft message must be a string or null")
        valid = []
        cited_ranges = set()
        for citation in citations:
            counts["citations"] += 1
            counts["citation_checks"] += 1
            error = citation_error(citation, verified[ident], documents)
            if error:
                problems[ident].append(error)
                continue
            span = (citation["source"], citation["start_line"], citation["end_line"])
            unknown = citation.keys() - {"source", "start_line", "end_line", "quote"}
            if unknown:
                problems[ident].append("citation unknown fields: " + ", ".join(sorted(unknown)))
            if span in cited_ranges:
                problems[ident].append("duplicate citation")
            else:
                cited_ranges.add(span)
                if not unknown:
                    valid.append(citation)
                    counts["citation_checks_passed"] += 1
        check_draft(draft, questions[ident], valid, documents, problems[ident])
    failures = {ident: messages for ident, messages in problems.items() if messages}
    counts.update(matches=len(questions) - len(failures), mismatches=len(failures),
                  mismatch_ids=list(failures), mismatch_details=failures)
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo_root", type=Path, nargs="?", default=Path("."))
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--questions", type=Path)
    args = parser.parse_args()
    lab = args.repo_root / "lab-04-research-assistant"
    fixture = default_fixture(lab)
    try:
        result = compare(fixture, lab / "corpus", args.output_dir or lab / "outputs",
                         loop_question_path=args.questions)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: error: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
