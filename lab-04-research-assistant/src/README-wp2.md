# Lab 04 WP-2

Run from the repository root with Python 3.10 or later.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-04-research-assistant/src/run_wp2.py .
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-04-research-assistant/tests/check_question_set.py
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s lab-04-research-assistant/tests/tests
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s lab-04-research-assistant/tests/wp2
```

The runner writes `outputs/wp2-drafts.json` and `outputs/wp2-search-fetch-log.jsonl`
under the lab directory. Use `--output-dir PATH` to write a scratch copy and
`--questions PATH` to give the loop an alternate JSON input with a `questions`
array containing `id` and `text` for exactly the 18 WP-1 question IDs. The
runner still scores against the WP-1 fixture.

Compare saved artifacts without regenerating them:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-04-research-assistant/src/compare_wp2.py . --output-dir PATH
```

If you generated the artifacts with `--questions PATH`, pass the same
`--questions PATH` to the comparison command.

Search ranks manifest-listed corpus lines by distinct word overlap. Each draft
uses only whole sources fetched from the search results and checked against the
manifest. The drafter uses corpus-specific text patterns to extract field values,
reports conflicting values with their sources, and abstains when it finds no
matching evidence. Citations use inclusive, 1-based lines and exact quotes.
The conflict section is present on every draft.

Comparison measures status, reference overlap, citation integrity, and fetch
provenance. It prints counts and mismatch IDs without a score threshold.
A completed comparison exits 0 even when it reports mismatches. The command
fails if any WP-1 question ID is absent from the drafts or the log.
