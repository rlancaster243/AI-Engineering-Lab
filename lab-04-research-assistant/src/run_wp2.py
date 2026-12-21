"""Generate drafts and compare them with the WP-1 fixtures."""

import argparse
import json
from pathlib import Path

from compare_wp2 import compare, default_fixture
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
    run_loop(args.questions or fixture, lab / "corpus", output)
    print(json.dumps(compare(fixture, lab / "corpus", output), indent=2))


if __name__ == "__main__":
    main()
