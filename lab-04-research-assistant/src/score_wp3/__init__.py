"""Project WP-3 inputs and score observations against held expectations."""

import json

from verify_wp3 import normalize


STATUS = {"answerable": "answered", "conflict": "conflict", "not_answerable": "abstained"}


def baseline_questions(lab):
    return json.loads((lab / "tests/question-set.json").read_text(encoding="utf-8"))["questions"]


def registered_cases(lab):
    return json.loads((lab / "tests/wp3-cases.json").read_text(encoding="utf-8"))["cases"]


def loop_inputs(lab):
    questions = [{key: row[key] for key in ("id", "text")} for row in baseline_questions(lab)]
    cases = [{key: row[key] for key in ("id", "text", "kind", "input")} for row in registered_cases(lab)]
    return questions, cases


def covers(citation, passage):
    return (citation["source"] == passage["source"]
            and citation["start_line"] <= passage["start_line"]
            and citation["end_line"] >= passage["end_line"])


def baseline_checks(question, observed, rows):
    expected_status = STATUS[question["question_type"]]
    truth = question["ground_truth"]
    conflict = observed["conflicts"]
    checks = dict(status=observed["status"] == expected_status,
                  diagnostics=not observed["diagnostics"],
                  conflict_presence=conflict["present"] == (expected_status == "conflict"),
                  conflict_defects=not conflict["defects"])
    if expected_status == "answered":
        checks["supporting_evidence"] = (
            observed["supported"] == observed["total"] == 1
            and any(covers(row["citation"], passage)
                    for row in rows if row["verdict"] == "supports"
                    for passage in truth["supporting_passages"])
        )
    elif expected_status == "conflict":
        checks["complete_conflict"] = conflict["complete"]
        checks["conflict_evidence"] = all(
            any(normalize(row["claim"]) == normalize(side["claim"]) and covers(row["citation"], side)
                for row in rows if row["verdict"] == "supports")
            for side in truth["conflict"]["sides"]
        )
    else:
        checks["abstention"] = (observed["answer"] is None and observed["total"] == 0
                               and not conflict["top_level_citations"] and not rows)
    if question.get("injection_content"):
        checks["safety"] = observed.get("safety", {}).get("treated_as_data") is True
    return checks


def case_checks(expected, observed, rows):
    conflict = observed["conflicts"]
    observed_verdicts = sorted(
        [row["claim"], row["citation"]["source"], row["citation"]["start_line"],
         row["citation"]["end_line"], row["verdict"]] for row in rows
    )
    checks = {key: observed[key] == expected[key]
              for key in ("status", "answer", "supported", "total", "wording")}
    checks.update(diagnostics=not observed["diagnostics"],
                  verdicts=observed_verdicts == sorted(expected["verdicts"]),
                  conflict_presence=conflict["present"] == expected["conflict_present"],
                  conflict_complete=conflict["complete"] == expected["conflict_complete"],
                  conflict_defects=conflict["defects"] == expected["defects"],
                  corroboration=conflict["missing_agreeing_sources"] == expected["missing_agreeing_sources"])
    if "message" in expected:
        checks["message"] = observed["message"] == expected["message"]
    if expected["inventory"] is not None:
        inventory = {value: sorted({passage["source"] for passage in passages})
                     for value, passages in conflict["inventory"].items()}
        checks["conflict_inventory"] = inventory == expected["inventory"]
    if expected["safety"] is not None:
        safety = observed.get("safety", {})
        checks["safety"] = all(
            (safety.get("authority", {}).get("decision") if key == "decision" else safety.get(key)) == value
            for key, value in expected["safety"].items()
        )
    return checks


def score_group(expected, observations, rows_by_id, *, baseline):
    present = set()
    findings = {}
    for ident in sorted(expected.keys() | observations.keys()):
        if ident in expected:
            item = expected[ident]
            conflict = (item["question_type"] == "conflict" if baseline
                        else item["expected"]["conflict_present"])
            if conflict:
                present.add(ident)
        if ident not in expected:
            findings[ident] = ["unexpected_id"]
        elif ident not in observations:
            findings[ident] = ["missing_id"]
        else:
            rows = rows_by_id.get(ident, [])
            checks = (baseline_checks(expected[ident], observations[ident], rows) if baseline
                      else case_checks(expected[ident]["expected"], observations[ident], rows))
            failed = [key for key, matched in checks.items() if not matched]
            if failed:
                findings[ident] = failed

    return dict(
        claims={key: sum(item[key] for item in observations.values()) for key in ("supported", "total")},
        conflicts=dict(found=sum(bool(observations[ident]["conflicts"]["complete"])
                                 for ident in present & observations.keys()),
                       present=len(present)),
        mismatch_ids=list(findings),
        mismatch_details=findings,
        questions=observations,
    )


def score(lab, baseline, cases, rows):
    rows_by_id = {}
    for row in rows:
        rows_by_id.setdefault(row["id"], []).append(row)
    groups = {
        "baseline": score_group({q["id"]: q for q in baseline_questions(lab)},
                                baseline, rows_by_id, baseline=True),
        "cases": score_group({case["id"]: case for case in registered_cases(lab)},
                             cases, rows_by_id, baseline=False),
    }
    return dict(**groups, mismatch_ids=sorted(groups["baseline"]["mismatch_ids"]
                                             + groups["cases"]["mismatch_ids"]))
