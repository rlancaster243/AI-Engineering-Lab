"""Run the WP-4 adapter path, fetch step, unchanged WP-3 verifier, and WP-4 scorer."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from corpus import Corpus
from run_wp3 import ConflictMutationError, mutate_conflict, observe
from score_wp3 import loop_inputs
from score_wp4 import score as score_wp4
from search_adapter import DEFAULT_ADAPTER, select_adapter
from wp4_loop import DRAFTS_FILE, LOG_FILE, run_questions, wp3_log_view, write_log


CASE_LOGS_FILE = "wp4-case-logs.jsonl"


def write_json(path, value):
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def build_notice_corpus(directory, notice_text):
    directory.mkdir(parents=True, exist_ok=True)
    raw = ("Alder Quay Library notice board transcript.\n" + notice_text + "\n").encode("utf-8")
    (directory / "notice.txt").write_bytes(raw)
    (directory / "MANIFEST.sha256").write_text(
        f"{sha256(raw).hexdigest()}  notice.txt\n",
        encoding="utf-8",
        newline="\n",
    )
    return Corpus(directory)


def case_input(case, scratch, baseline_by_id, baseline_log, corpus_dir, adapter_name):
    ident, config = case["id"], case["input"]
    if "mutation" in config:
        original_id = config["baseline_id"]
        log = [dict(row, question_id=ident) for row in baseline_log
               if row["question_id"] == original_id]
        if not log or log[0].get("query") != case["text"]:
            raise ValueError(f"{ident}: conflict case query differs from the baseline query")
        diagnostic = None
        try:
            draft = mutate_conflict(baseline_by_id[original_id], config)
        except ConflictMutationError as exc:
            diagnostic = f"conflict mutation failed: {exc}"
            draft = dict(status="abstained", answer=None, message=None, citations=[], conflicts=[])
        draft["id"] = ident
        return draft, log, Corpus(corpus_dir), diagnostic

    if "notice_text" in config:
        case_corpus = build_notice_corpus(scratch / (ident + "-corpus"), config["notice_text"])
    else:
        case_corpus = Corpus(corpus_dir)

    adapter = select_adapter(adapter_name, case_corpus)
    if isinstance(adapter, dict):
        raise ValueError(adapter["reason"])
    drafts, log = run_questions([(ident, case["text"])], case_corpus, adapter)
    return drafts[0], log, case_corpus, None


def run(lab, scratch, *, adapter_name=DEFAULT_ADAPTER, output_dir=None):
    corpus_dir = lab / "corpus"
    out_dir = output_dir if output_dir is not None else lab / "outputs"
    corpus = Corpus(corpus_dir)

    adapter = select_adapter(adapter_name, corpus)
    if isinstance(adapter, dict):
        raise ValueError(adapter["reason"])

    raw_questions, cases = loop_inputs(lab)
    questions = sorted((q["id"], q["text"]) for q in raw_questions)
    baseline_drafts, baseline_log = run_questions(questions, corpus, adapter)
    baseline_by_id = {draft["id"]: draft for draft in baseline_drafts}
    baseline_view = wp3_log_view(baseline_log)

    baseline_results, case_results, verdicts = {}, {}, []
    for draft in baseline_drafts:
        baseline_results[draft["id"]], rows = observe(draft, baseline_view, corpus)
        verdicts.extend(rows)

    case_drafts, case_logs = [], []
    for case in cases:
        draft, log, case_corpus, diagnostic = case_input(
            case, scratch, baseline_by_id, baseline_log, corpus_dir, adapter_name
        )
        case_drafts.append(draft)
        case_logs.append(log)
        summary, rows = observe(draft, wp3_log_view(log), case_corpus, case=case)
        if diagnostic is not None:
            summary["status"] = "case_failed"
            summary["diagnostics"].append(diagnostic)
        case_results[case["id"]] = summary
        verdicts.extend(rows)

    results = score_wp4(
        lab,
        adapter.name,
        baseline_drafts,
        baseline_log,
        baseline_results,
        case_drafts,
        case_logs,
        case_results,
        verdicts,
    )
    verifier = dict(
        adapter=adapter.name,
        questions={
            ident: {key: summary[key] for key in ("status", "diagnostics", "supported", "total")}
            for ident, summary in (baseline_results | case_results).items()
        },
        verdicts=verdicts,
        claims={
            key: results["baseline"]["claims"][key] + results["cases"]["claims"][key]
            for key in ("supported", "total")
        },
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    write_json(out_dir / DRAFTS_FILE, baseline_drafts)
    write_log(out_dir / LOG_FILE, baseline_log)
    write_json(out_dir / "wp4-verifier.json", verifier)
    write_json(out_dir / "wp4-results.json", results)
    write_log(
        out_dir / CASE_LOGS_FILE,
        [
            {"case_id": case["id"], "events": log}
            for case, log in zip(cases, case_logs)
        ],
    )
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo_root", type=Path, nargs="?", default=Path("."))
    parser.add_argument("--adapter", default=DEFAULT_ADAPTER, help="registered search adapter name")
    parser.add_argument("--output-dir", type=Path, default=None, help="override output directory")
    args = parser.parse_args()

    lab = args.repo_root / "lab-04-research-assistant"
    try:
        corpus = Corpus(lab / "corpus")
        selected = select_adapter(args.adapter, corpus)
        if isinstance(selected, dict):
            parser.exit(1, f"{parser.prog}: {selected['reason']}\n")
        with TemporaryDirectory(prefix="lab04-wp4-") as directory:
            results = run(
                lab,
                Path(directory),
                adapter_name=args.adapter,
                output_dir=args.output_dir,
            )
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: execution error: {exc}\n")

    print(json.dumps({
        "adapter": results["adapter"],
        "baseline": {key: results["baseline"][key] for key in ("claims", "conflicts")},
        "cases": {key: results["cases"][key] for key in ("claims", "conflicts")},
        "mismatch_ids": results["mismatch_ids"],
        "citations_without_fetch": len(results["citations_without_fetch"]),
        "fetches_outside_group": len(results["fetches_outside_group"]),
        "fetches_not_in_hits": len(results["fetches_not_in_hits"]),
    }, indent=2))


if __name__ == "__main__":
    main()
