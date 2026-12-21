"""Report verdicts on opposing conflict passages in baseline WP-4 outputs."""

import argparse
import json
from pathlib import Path


LAB_DIR = Path(__file__).resolve().parents[2]
DEFAULT_VERIFIER = LAB_DIR / "outputs" / "wp4-verifier.json"
DEFAULT_RESULTS = LAB_DIR / "outputs" / "wp4-results.json"


def normalize(text):
    return " ".join(text.casefold().split())


def check_opposing(verifier, results):
    baseline_questions = results.get("baseline", {}).get("questions", {})
    conflict_inventories = {}
    for ident, question in baseline_questions.items():
        if question.get("status") != "conflict":
            continue
        inventory = question.get("conflicts", {}).get("inventory", {})
        by_location = {}
        for value, entries in inventory.items():
            norm_value = normalize(value)
            for entry in entries:
                location = (entry.get("source"), entry.get("start_line"))
                by_location.setdefault(location, set()).add(norm_value)
        conflict_inventories[ident] = by_location

    rows = []
    for row in verifier.get("verdicts", []):
        ident = row.get("id")
        if ident not in conflict_inventories:
            continue
        citation = row.get("citation") or {}
        location = (citation.get("source"), citation.get("start_line"))
        passage_values = conflict_inventories[ident].get(location, set())
        claim_norm = normalize(row.get("claim", ""))
        if any(value != claim_norm for value in passage_values):
            rows.append(
                {
                    "id": ident,
                    "claim": row.get("claim"),
                    "source": location[0],
                    "start_line": location[1],
                    "verdict": row.get("verdict"),
                }
            )

    contradicts_count = sum(1 for row in rows if row["verdict"] == "contradicts")
    return {
        "opposing_count": len(rows),
        "contradicts_count": contradicts_count,
        "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verifier", type=Path, default=DEFAULT_VERIFIER)
    parser.add_argument("--results", type=Path, default=DEFAULT_RESULTS)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()

    verifier = json.loads(args.verifier.read_text(encoding="utf-8"))
    results = json.loads(args.results.read_text(encoding="utf-8"))
    report = check_opposing(verifier, results)
    output = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(output, encoding="utf-8", newline="\n")
    print(output, end="")


if __name__ == "__main__":
    main()
