"""Compare saved WP-2 drafts and their fetch provenance with WP-1 fixtures."""

import argparse
import json
from pathlib import Path

from corpus import Corpus
from drafter import NO_ANSWER
from wp2_loop import DRAFTS_FILE, LOG_FILE


def default_fixture(lab):
    return lab / "tests/question-set.json"


def rows_by_id(rows):
    indexed = {}
    for row in rows:
        if row["id"] in indexed:
            raise ValueError(f'Duplicate id: {row["id"]}')
        indexed[row["id"]] = row
    return indexed


def overlaps(citation, passage):
    return (citation["source"] == passage["source"]
            and citation["start_line"] <= passage["end_line"]
            and passage["start_line"] <= citation["end_line"])


def citation_error(citation, verified, documents):
    name = citation.get("source")
    if not isinstance(name, str) or name not in verified:
        return f"citation lacks a verified fetch: {name}"
    start, end = citation.get("start_line"), citation.get("end_line")
    lines = documents[name].lines
    if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(lines):
        return f"citation line range outside source: {name}"
    if citation.get("quote") != "\n".join(lines[start - 1:end]):
        return f"citation quote differs from fetched lines: {name}"
    return None


def check_log(events, questions, documents, problems):
    searched = set()
    returned = {ident: set() for ident in questions}
    verified = {ident: set() for ident in questions}
    for number, event in enumerate(events, 1):
        ident = event["question_id"]
        if ident not in questions:
            raise ValueError(f"Log references an unknown id: {ident}")
        if type(event["sequence"]) is not int or event["sequence"] != number:
            problems[ident].append("out-of-order log sequence")
        if event["event"] == "search":
            if event.get("query") == questions[ident]["text"] and isinstance(event.get("results"), list):
                searched.add(ident)
                returned[ident].update(hit["source"] for hit in event["results"])
            else:
                problems[ident].append("invalid search record")
        elif event["event"] == "fetch":
            source = event.get("source")
            if (source in returned[ident] and source in documents
                    and event.get("manifest_ok") is True
                    and event.get("sha256") == documents[source].sha256):
                verified[ident].add(source)
            else:
                problems[ident].append(f"invalid fetch record: {source}")
        else:
            problems[ident].append("unknown log event")
    for ident in questions:
        if ident not in searched:
            problems[ident].append("missing search record")
        for source in sorted(returned[ident] - verified[ident]):
            problems[ident].append(f"missing verified fetch for search result: {source}")
    return verified


def check_draft(draft, question, citations, problems):
    expected = {"conflict": "conflict", "answerable": "answered",
                "not_answerable": "abstained"}[question["question_type"]]
    if draft["status"] != expected:
        problems.append(f"expected status {expected}")
    truth = question["ground_truth"]
    if expected == "conflict":
        reports = draft["conflicts"]
        if (not reports or any(report.get("status") != "unresolved" for report in reports)
                or draft["answer"] is not None):
            problems.append("missing unresolved conflict report")
        if not all(any(overlaps(citation, side) for citation in citations)
                   for side in truth["conflict"]["sides"]):
            problems.append("missing citation for a conflict side")
    elif expected == "answered":
        if not isinstance(draft["answer"], str) or not draft["answer"].strip():
            problems.append("missing answer claim")
        if not any(overlaps(citation, passage) for citation in citations
                   for passage in truth["supporting_passages"]):
            problems.append("answer claim lacks a verified supporting citation")
    elif draft["citations"] or draft["answer"] is not None or draft["message"] != NO_ANSWER or draft["conflicts"]:
        problems.append("abstention contains a claim or lacks the no-answer statement")


def compare(question_path, corpus_dir, output_dir):
    questions = rows_by_id(json.loads(question_path.read_text(encoding="utf-8"))["questions"])
    drafts = rows_by_id(json.loads((output_dir / DRAFTS_FILE).read_text(encoding="utf-8")))
    if drafts.keys() - questions.keys():
        raise ValueError("Drafts contain unknown question ids")
    corpus = Corpus(corpus_dir)
    documents = {name: corpus.fetch(name) for name in sorted(corpus.hashes)}
    problems = {ident: [] for ident in sorted(questions)}
    with (output_dir / LOG_FILE).open(encoding="utf-8") as log:
        verified = check_log(map(json.loads, log), questions, documents, problems)

    counts = dict(drafts=len(drafts), matches=0, mismatches=0, citations=0,
                  citation_checks=0, citation_checks_passed=0, conflict_reports=0, abstentions=0)
    for ident in problems:
        if ident not in drafts:
            problems[ident].append("missing draft")
            continue
        draft = drafts[ident]
        counts["conflict_reports"] += draft["status"] == "conflict"
        counts["abstentions"] += draft["status"] == "abstained"
        valid = []
        for citation in draft["citations"]:
            counts["citations"] += 1
            counts["citation_checks"] += 1
            error = citation_error(citation, verified[ident], documents)
            if error:
                problems[ident].append(error)
            elif citation in valid:
                problems[ident].append("duplicate citation")
            else:
                valid.append(citation)
                counts["citation_checks_passed"] += 1
        check_draft(draft, questions[ident], valid, problems[ident])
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
    print(json.dumps(compare(args.questions or default_fixture(lab), lab / "corpus",
                             args.output_dir or lab / "outputs"), indent=2))


if __name__ == "__main__":
    main()
