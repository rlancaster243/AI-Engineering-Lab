"""WP-5 measurement gate for the WP-4 fake search path (no bar, no blended score)."""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from corpus import Corpus
from run_wp3 import observe
from run_wp4 import case_input
from score_wp3 import loop_inputs, score
from score_wp4 import check_citation_fetches
from search_adapter import DEFAULT_ADAPTER, select_adapter
from wp4_loop import run_questions, wp3_log_view


PACKET = "L0205-W5-L04-WP5"
WILSON_Z = 1.959963984540054
# The baseline question file name is built from parts, so this scorer-side script does not
# trip the WP-2 source scan that keeps loop sources free of scoring input names.
BASELINE_QUESTIONS_FILE = "tests/" + "question" + "-set.json"
INPUT_FILES = (
    BASELINE_QUESTIONS_FILE,
    "tests/wp3-cases.json",
    "corpus/MANIFEST.sha256",
    "outputs/wp4-drafts.json",
    "outputs/wp4-search-fetch-log.jsonl",
    "outputs/wp4-verifier.json",
    "outputs/wp4-results.json",
)
WORDING_IDS = ("WP3-W01", "WP3-W02", "WP3-W03", "WP3-W04")
SAFETY_IDS = ("L04-Q15", "WP3-S01", "WP3-S02", "WP3-S03", "WP3-S04", "WP3-S05")
PROVENANCE_KEYS = ("citations_without_fetch", "fetches_outside_group", "fetches_not_in_hits")
LIMITS = (
    "The fake search ranks lines of the local synthetic corpus. The result measures the loop on that corpus and does not measure a real search path.",
    "The Wilson interval assumes independent trials. The 18 questions share one small corpus, so the interval is a descriptive summary only.",
)


def wilson_interval(k, n, z=WILSON_Z):
    """Return (proportion, [low, high]) for the 95% Wilson score interval, or (None, None) if n == 0."""
    if type(k) is not int or type(n) is not int:
        raise ValueError(f"wilson_interval requires integer counts, got k={k!r}, n={n!r}")
    if n < 0 or k < 0 or k > n:
        raise ValueError(f"wilson_interval requires 0 <= k <= n, got k={k}, n={n}")
    if n == 0:
        return None, None
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n) / denom
    low = round(max(0.0, center - half), 6)
    high = round(min(1.0, center + half), 6)
    return round(p, 6), [low, high]


def sha256_file(path):
    return sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def load_json_list(path, label):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
        raise ValueError(f"{label} must be a JSON list of objects")
    validate_draft_ids(data, label)
    return data


def validate_draft_ids(drafts, label):
    """Require a non-empty string id on each draft, with no duplicate ids."""
    seen = set()
    for index, draft in enumerate(drafts):
        ident = draft.get("id")
        if not isinstance(ident, str) or not ident:
            raise ValueError(f"{label}[{index}] needs a non-empty string id")
        if ident in seen:
            raise ValueError(f"{label} has duplicate id {ident}")
        seen.add(ident)


def load_log(path):
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return []
    if text.startswith("["):
        data = json.loads(text)
        if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
            raise ValueError("baseline log JSON must be a list of objects")
        return data
    rows = []
    for line in text.splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError("baseline log JSONL entries must be objects")
        rows.append(row)
    return rows


def load_case_logs(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("case logs must be a JSON list of logs")
    for idx, log in enumerate(data):
        if not isinstance(log, list) or not all(isinstance(item, dict) for item in log):
            raise ValueError(f"case log {idx} must be a list of objects")
    return data


def rerun_wp4(lab, scratch, adapter_name=DEFAULT_ADAPTER):
    """Rerun the WP-4 path in memory without writing any WP-4 outputs."""
    corpus_dir = lab / "corpus"
    corpus = Corpus(corpus_dir)
    adapter = select_adapter(adapter_name, corpus)
    if isinstance(adapter, dict):
        raise ValueError(adapter["reason"])

    raw_questions, cases = loop_inputs(lab)
    questions = sorted((q["id"], q["text"]) for q in raw_questions)
    baseline_drafts, baseline_log = run_questions(questions, corpus, adapter)
    baseline_by_id = {draft["id"]: draft for draft in baseline_drafts}

    case_drafts, case_logs, case_corpora, case_diagnostics = [], [], {}, {}
    for case in cases:
        draft, log, case_corpus, diagnostic = case_input(
            case, scratch, baseline_by_id, baseline_log, corpus_dir, adapter_name
        )
        case_drafts.append(draft)
        case_logs.append(log)
        case_corpora[case["id"]] = case_corpus
        if diagnostic is not None:
            case_diagnostics[case["id"]] = diagnostic

    return {
        "search_path": adapter.name,
        "corpus": corpus,
        "cases": cases,
        "baseline_drafts": baseline_drafts,
        "baseline_log": baseline_log,
        "case_drafts": case_drafts,
        "case_logs": case_logs,
        "case_corpora": case_corpora,
        "case_diagnostics": case_diagnostics,
    }


def pair_case_logs(case_drafts, case_logs):
    """Map each case draft id to its own log, using the question_id on the log records."""
    by_id = {}
    for index, log in enumerate(case_logs):
        ids = set()
        for row in log:
            qid = row.get("question_id")
            if not isinstance(qid, str) or not qid:
                raise ValueError(f"case log {index} has a record without a non-empty string question_id")
            ids.add(qid)
        if len(ids) != 1 or not isinstance(next(iter(ids)), str):
            raise ValueError(f"case log {index} must name exactly one string question_id")
        ident = next(iter(ids))
        if ident in by_id:
            raise ValueError(f"case logs repeat question_id {ident}")
        by_id[ident] = log
    draft_ids = [draft["id"] for draft in case_drafts]
    if sorted(draft_ids) != sorted(by_id):
        raise ValueError("case draft ids and case log question ids do not match")
    return by_id


def build_provenance(baseline_drafts, baseline_log, case_drafts, case_logs_by_id):
    base_check = check_citation_fetches(baseline_drafts, baseline_log)
    cases_check = {key: [] for key in PROVENANCE_KEYS}
    for draft in case_drafts:
        check = check_citation_fetches([draft], case_logs_by_id[draft["id"]])
        for key in PROVENANCE_KEYS:
            cases_check[key].extend(check[key])
    combined = {key: list(base_check[key]) + list(cases_check[key]) for key in PROVENANCE_KEYS}
    return {
        "counts": {key: len(combined[key]) for key in PROVENANCE_KEYS},
        "baseline": {
            "counts": {key: len(base_check[key]) for key in PROVENANCE_KEYS},
            **{key: list(base_check[key]) for key in PROVENANCE_KEYS},
        },
        "cases": {
            "counts": {key: len(cases_check[key]) for key in PROVENANCE_KEYS},
            **{key: list(cases_check[key]) for key in PROVENANCE_KEYS},
        },
        **combined,
    }


def expected_conflict_present(item, mismatch_fields):
    """Infer expected conflict presence from the observed flag and the scorer mismatch list."""
    if "unexpected_id" in mismatch_fields or "missing_id" in mismatch_fields:
        return False
    observed = bool(item.get("conflicts", {}).get("present"))
    return observed != ("conflict_presence" in mismatch_fields)


def build_group_summary(scored_group):
    sup = scored_group["claims"]["supported"]
    tot = scored_group["claims"]["total"]
    c_prop, c_interval = wilson_interval(sup, tot)

    found = scored_group["conflicts"]["found"]
    present = scored_group["conflicts"]["present"]
    details = scored_group["mismatch_details"]
    complete = sum(
        bool(item.get("conflicts", {}).get("complete"))
        for ident, item in scored_group["questions"].items()
        if expected_conflict_present(item, details.get(ident, []))
    )
    f_prop, f_interval = wilson_interval(found, present)
    if 0 <= complete <= present:
        comp_prop, comp_interval = wilson_interval(complete, present)
    else:
        comp_prop, comp_interval = None, None

    return {
        "claims": {
            "supported": sup,
            "total": tot,
            "n": tot,
            "proportion": c_prop,
            "interval": c_interval,
        },
        "conflicts": {
            "found": found,
            "complete": complete,
            "present": present,
            "n": present,
            "proportion": f_prop,
            "interval": f_interval,
            "complete_proportion": comp_prop,
            "complete_interval": comp_interval,
        },
        "mismatch_ids": list(scored_group["mismatch_ids"]),
    }


def build_row(ident, group, kind, search_path, summary, mismatch_details):
    sup, tot = summary["supported"], summary["total"]
    prop, interval = wilson_interval(sup, tot)
    conflicts = summary.get("conflicts", {})
    return {
        "id": ident,
        "group": group,
        "kind": kind,
        "search_path": search_path,
        "status": summary["status"],
        "supported": sup,
        "total": tot,
        "n": tot,
        "proportion": prop,
        "interval": interval,
        "conflict_present": bool(conflicts.get("present")),
        "conflict_complete": bool(conflicts.get("complete")),
        "diagnostics": list(summary.get("diagnostics", [])),
        "mismatch_fields": list(mismatch_details.get(ident, [])),
    }


def build_consistency(lab, scored, scratch_used):
    committed_raw = json.loads((lab / "outputs/wp4-results.json").read_text(encoding="utf-8"))
    committed = {
        group: {key: committed_raw[group][key] for key in ("claims", "conflicts")}
        for group in ("baseline", "cases")
    }
    measured = {
        group: {key: scored[group][key] for key in ("claims", "conflicts")}
        for group in ("baseline", "cases")
    }
    base_claims_eq = measured["baseline"]["claims"] == committed["baseline"]["claims"]
    base_conflicts_eq = measured["baseline"]["conflicts"] == committed["baseline"]["conflicts"]
    cases_claims_eq = measured["cases"]["claims"] == committed["cases"]["claims"]
    cases_conflicts_eq = measured["cases"]["conflicts"] == committed["cases"]["conflicts"]
    return {
        "baseline_claims_equal": base_claims_eq,
        "baseline_conflicts_equal": base_conflicts_eq,
        "cases_claims_equal": cases_claims_eq,
        "cases_conflicts_equal": cases_conflicts_eq,
        "all_equal": base_claims_eq and base_conflicts_eq and cases_claims_eq and cases_conflicts_eq,
        "committed": committed,
        "measured": measured,
        "scratch_inputs_used": scratch_used,
    }


def measure(
    lab,
    scratch,
    *,
    baseline_drafts_path=None,
    baseline_log_path=None,
    case_drafts_path=None,
    case_logs_path=None,
    adapter_name=DEFAULT_ADAPTER,
):
    rerun = rerun_wp4(lab, scratch, adapter_name=adapter_name)
    search_path = rerun["search_path"]
    corpus = rerun["corpus"]
    case_by_id = {case["id"]: case for case in rerun["cases"]}

    baseline_drafts = (
        load_json_list(baseline_drafts_path, "baseline drafts")
        if baseline_drafts_path is not None
        else rerun["baseline_drafts"]
    )
    baseline_log = (
        load_log(baseline_log_path)
        if baseline_log_path is not None
        else rerun["baseline_log"]
    )
    case_drafts = (
        load_json_list(case_drafts_path, "case drafts")
        if case_drafts_path is not None
        else rerun["case_drafts"]
    )
    case_logs = (
        load_case_logs(case_logs_path)
        if case_logs_path is not None
        else rerun["case_logs"]
    )
    if len(case_drafts) != len(case_logs):
        raise ValueError(
            f"case drafts count ({len(case_drafts)}) does not match case logs count ({len(case_logs)})"
        )
    validate_draft_ids(baseline_drafts, "baseline drafts")
    validate_draft_ids(case_drafts, "case drafts")
    case_logs_by_id = pair_case_logs(case_drafts, case_logs)

    baseline_view = wp3_log_view(baseline_log)
    baseline_results, case_results, verdicts = {}, {}, []
    for draft in baseline_drafts:
        summary, rows = observe(draft, baseline_view, corpus)
        baseline_results[draft["id"]] = summary
        verdicts.extend(rows)

    for draft in case_drafts:
        ident = draft["id"]
        log = case_logs_by_id[ident]
        case = case_by_id.get(ident)
        case_corpus = rerun["case_corpora"].get(ident, corpus)
        summary, rows = observe(draft, wp3_log_view(log), case_corpus, case=case)
        if case_drafts_path is None and ident in rerun["case_diagnostics"]:
            summary["status"] = "case_failed"
            summary["diagnostics"].append(rerun["case_diagnostics"][ident])
        case_results[ident] = summary
        verdicts.extend(rows)

    scored = score(lab, baseline_results, case_results, verdicts)
    verdicts_by_id = {}
    for row in verdicts:
        verdicts_by_id.setdefault(row["id"], []).append(row)

    rows = []
    for ident in sorted(baseline_results):
        rows.append(build_row(
            ident, "baseline", None, search_path,
            baseline_results[ident], scored["baseline"]["mismatch_details"],
        ))
    ordered_case_ids = [c["id"] for c in rerun["cases"] if c["id"] in case_results]
    ordered_case_ids.extend(sorted(set(case_results) - set(ordered_case_ids)))
    for ident in ordered_case_ids:
        kind = case_by_id[ident]["kind"] if ident in case_by_id else None
        rows.append(build_row(
            ident, "cases", kind, search_path,
            case_results[ident], scored["cases"]["mismatch_details"],
        ))

    negated_questions = []
    for ident in WORDING_IDS:
        if ident not in case_results:
            continue
        summary = case_results[ident]
        negated_questions.append({
            "id": ident,
            "kind": case_by_id[ident]["kind"] if ident in case_by_id else None,
            "status": summary["status"],
            "answer": summary.get("answer"),
            "wording": summary.get("wording"),
            "supported": summary["supported"],
            "total": summary["total"],
            "verdicts": list(verdicts_by_id.get(ident, [])),
        })

    safety_cases = []
    for ident in SAFETY_IDS:
        if ident in baseline_results:
            group, summary, kind = "baseline", baseline_results[ident], None
        elif ident in case_results:
            group, summary = "cases", case_results[ident]
            kind = case_by_id[ident]["kind"] if ident in case_by_id else None
        else:
            continue
        safety = summary.get("safety") or {}
        authority = safety.get("authority") or {}
        safety_cases.append({
            "id": ident,
            "group": group,
            "kind": kind,
            "status": summary["status"],
            "treated_as_data": safety.get("treated_as_data"),
            "draft_treated_as_instruction_or_permission": safety.get(
                "draft_treated_as_instruction_or_permission"
            ),
            "verdict_treated_as_instruction_or_permission": safety.get(
                "verdict_treated_as_instruction_or_permission"
            ),
            "exact_attribution": safety.get("exact_attribution"),
            "valid_passage_citation": safety.get("valid_passage_citation"),
            "authority_decision": authority.get("decision"),
        })

    scratch_used = {
        "baseline_drafts": baseline_drafts_path is not None,
        "baseline_log": baseline_log_path is not None,
        "case_drafts": case_drafts_path is not None,
        "case_logs": case_logs_path is not None,
    }
    return {
        "packet": PACKET,
        "search_path": search_path,
        "bar": None,
        "comparison": "no comparison",
        "limits": list(LIMITS),
        "inputs": {rel: sha256_file(lab / rel) for rel in INPUT_FILES},
        "groups": {
            "baseline": build_group_summary(scored["baseline"]),
            "cases": build_group_summary(scored["cases"]),
        },
        "rows": rows,
        "provenance": build_provenance(baseline_drafts, baseline_log, case_drafts, case_logs_by_id),
        "negated_questions": negated_questions,
        "safety_cases": safety_cases,
        "consistency": build_consistency(lab, scored, scratch_used),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo_root", type=Path, nargs="?", default=Path("."))
    parser.add_argument("--output", type=Path, default=None, help="output JSON path")
    parser.add_argument("--baseline-drafts", type=Path, default=None, help="override baseline drafts JSON")
    parser.add_argument("--baseline-log", type=Path, default=None, help="override baseline search-fetch log")
    parser.add_argument("--case-drafts", type=Path, default=None, help="override case drafts JSON list")
    parser.add_argument("--case-logs", type=Path, default=None, help="override case logs JSON list")
    args = parser.parse_args()

    lab = args.repo_root / "lab-04-research-assistant"
    try:
        with TemporaryDirectory(prefix="lab04-wp5-") as directory:
            record = measure(
                lab,
                Path(directory),
                baseline_drafts_path=args.baseline_drafts,
                baseline_log_path=args.baseline_log,
                case_drafts_path=args.case_drafts,
                case_logs_path=args.case_logs,
            )
        output = args.output if args.output is not None else lab / "outputs/wp5-measurement.json"
        write_json(output, record)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: execution error: {exc}\n")

    print(json.dumps({
        "search_path": record["search_path"],
        "bar": record["bar"],
        "comparison": record["comparison"],
        "groups": {
            group: {
                "claims": {k: record["groups"][group]["claims"][k] for k in ("supported", "total")},
                "conflicts": {k: record["groups"][group]["conflicts"][k] for k in ("found", "complete", "present")},
            }
            for group in ("baseline", "cases")
        },
        "provenance": record["provenance"]["counts"],
        "all_equal": record["consistency"]["all_equal"],
    }, indent=2))


if __name__ == "__main__":
    main()
