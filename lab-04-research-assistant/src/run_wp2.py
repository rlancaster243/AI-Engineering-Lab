"""Generate drafts and compare them with the WP-1 fixtures."""

import argparse
import json
from pathlib import Path

from compare_wp2 import (
    compare, default_fixture, load_canonical_questions, load_questions, require_question_ids,
)
from wp2_loop import run_loop


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo_root", type=Path, nargs="?", default=Path("."))
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--questions", type=Path, help="Override the loop's question input")
    args = parser.parse_args()
    lab = args.repo_root / "lab-04-research-assistant"
    output = args.output_dir or lab / "outputs"
    fixture = default_fixture(lab)
    questions = args.questions or fixture
    try:
        canonical_questions = load_canonical_questions(fixture)
        if args.questions is not None:
            require_question_ids("Loop input", load_questions(questions).keys(),
                                 canonical_questions.keys())
        run_loop(questions, lab / "corpus", output)
        result = compare(fixture, lab / "corpus", output, loop_question_path=args.questions)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: error: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
