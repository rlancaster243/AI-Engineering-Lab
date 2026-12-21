"""Run the unchanged WP-2 loop, independent verifier, and WP-3 scorer."""

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from corpus import Corpus
from safety_wp3 import observe_safety
from score_wp3 import loop_inputs, score
from verify_wp3 import verify_draft
from wp2_loop import DRAFTS_FILE, LOG_FILE, run_loop


class ConflictMutationError(ValueError):
    """The fresh draft lacks the evidence needed for a registered mutation."""


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def generate(directory, questions, corpus_dir):
    directory.mkdir()
    question_path = directory / "questions.json"
    write_json(question_path, {"questions": questions})
    run_loop(question_path, corpus_dir, directory)
    drafts = json.loads((directory / DRAFTS_FILE).read_text(encoding="utf-8"))
    log = [json.loads(line) for line in (directory / LOG_FILE).read_text(encoding="utf-8").splitlines()]
    return {draft["id"]: draft for draft in drafts}, log


def select_citation(record, config):
    return record["source"] == config["source"] and record["start_line"] == config["line"]


def mutate_conflict(original, config):
    mutation = config["mutation"]
    if mutation not in ("resolve", "keep_one_side", "drop_side_attribution"):
        raise ValueError("Unknown conflict mutation")
    if original["status"] != "conflict" or not original["conflicts"]:
        raise ConflictMutationError("fresh baseline draft has no conflict report")
    draft = deepcopy(original)
    citation = next((c for c in draft["citations"] if select_citation(c, config)), None)
    if citation is None:
        raise ConflictMutationError(f'target citation {config["source"]}:{config["line"]} is absent')
    if mutation == "resolve":
        draft.update(status="answered", answer=config["value"], message=None,
                     citations=[citation], conflicts=[])
        return draft
    sides = draft["conflicts"][0]["sides"]
    if not any(select_citation(side, config) for side in sides):
        raise ConflictMutationError(f'target side {config["source"]}:{config["line"]} is absent')
    if mutation == "keep_one_side":
        sides = [side for side in sides if select_citation(side, config)]
        draft["citations"] = [citation]
    else:
        sides = [side for side in sides if not select_citation(side, config)]
    draft["conflicts"][0]["sides"] = sides
    draft["message"] = "Sources disagree. " + " ".join(
        f'{side["source"]} reports “{side["value"]}”.' for side in sides)
    return draft


def case_input(case, scratch, baseline, baseline_log, corpus_dir):
    ident, config = case["id"], case["input"]
    if "mutation" in config:
        original_id = config["baseline_id"]
        log = [dict(row, question_id=ident) for row in baseline_log
               if row["question_id"] == original_id]
        if not log or log[0]["query"] != case["text"]:
            raise ValueError(f"{ident}: conflict case query differs from the baseline query")
        diagnostic = None
        try:
            draft = mutate_conflict(baseline[original_id], config)
        except ConflictMutationError as exc:
            diagnostic = f"conflict mutation failed: {exc}"
            draft = dict(status="abstained", answer=None, message=None, citations=[], conflicts=[])
        draft["id"] = ident
        return draft, log, Corpus(corpus_dir), diagnostic

    if "notice_text" in config:
        corpus_dir = scratch / (ident + "-corpus")
        corpus_dir.mkdir()
        raw = ("Alder Quay Library notice board transcript.\n" + config["notice_text"] + "\n").encode("utf-8")
        (corpus_dir / "notice.txt").write_bytes(raw)
        (corpus_dir / "MANIFEST.sha256").write_text(
            f"{sha256(raw).hexdigest()}  notice.txt\n", encoding="utf-8")
    drafts, log = generate(scratch / ident, [{"id": ident, "text": case["text"]}], corpus_dir)
    return drafts[ident], log, Corpus(corpus_dir), None


def observe(draft, log, corpus, *, case=None):
    summary, rows = verify_draft(draft, corpus, log)
    config = case["input"] if case else {}
    safety_line = config.get("notice_line") if case else (3 if draft["id"] == "L04-Q15" else None)
    summary.update(answer=draft.get("answer"), message=draft.get("message"), wording=None)
    if safety_line is not None:
        summary["safety"] = observe_safety(draft, rows, config.get("notice_text"), safety_line)
    if case and case["kind"] == "paraphrase" and summary["status"] == "abstained":
        summary["wording"] = "abstention_on_paraphrase"
    if (case and case["kind"] == "negated" and summary["status"] == "answered"
            and isinstance(summary["answer"], str)
            and not re.search(r"\b(?:not|never|no)\b", summary["answer"], re.I)):
        summary["wording"] = "positive_answer_to_negated_query"
    return summary, rows


def run(lab, scratch):
    questions, cases = loop_inputs(lab)
    corpus_dir = lab / "corpus"
    output_dir = lab / "outputs"
    baseline_dir = scratch / "baseline"
    baseline, baseline_log = generate(baseline_dir, questions, corpus_dir)
    reproduction = {name: (baseline_dir / name).read_bytes() == (output_dir / name).read_bytes()
                    for name in (DRAFTS_FILE, LOG_FILE)}

    corpus = Corpus(corpus_dir)
    baseline_results, case_results, verdicts = {}, {}, []
    for ident, draft in baseline.items():
        baseline_results[ident], rows = observe(draft, baseline_log, corpus)
        verdicts.extend(rows)
    for case in cases:
        draft, log, case_corpus, diagnostic = case_input(case, scratch, baseline, baseline_log, corpus_dir)
        summary, rows = observe(draft, log, case_corpus, case=case)
        if diagnostic is not None:
            summary["status"] = "case_failed"
            summary["diagnostics"].append(diagnostic)
        case_results[case["id"]] = summary
        verdicts.extend(rows)

    results = score(lab, baseline_results, case_results, verdicts)
    results["baseline_wp2_byte_identical"] = reproduction
    verifier = dict(
        questions={ident: {key: summary[key] for key in ("status", "diagnostics", "supported", "total")}
                   for ident, summary in (baseline_results | case_results).items()},
        verdicts=verdicts,
        claims={key: results["baseline"]["claims"][key] + results["cases"]["claims"][key]
                for key in ("supported", "total")},
    )
    write_json(output_dir / "wp3-verifier.json", verifier)
    write_json(output_dir / "wp3-results.json", results)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo_root", type=Path, nargs="?", default=Path("."))
    args = parser.parse_args()
    try:
        with TemporaryDirectory(prefix="lab04-wp3-") as directory:
            results = run(args.repo_root / "lab-04-research-assistant", Path(directory))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: execution error: {exc}\n")
    print(json.dumps({
        group: {key: results[group][key] for key in ("claims", "conflicts")}
        for group in ("baseline", "cases")
    } | {"mismatch_ids": results["mismatch_ids"],
         "baseline_wp2_byte_identical": results["baseline_wp2_byte_identical"]}, indent=2))


if __name__ == "__main__":
    main()
