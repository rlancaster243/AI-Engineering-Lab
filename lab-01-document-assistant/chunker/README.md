# WP-2 chunker

`chunker.py` splits plain-text documents into paragraph-level chunks that carry
source, section and line-range provenance. It uses only the Python 3 standard
library. The full specification (chunk record, rule 1-9 behavior, API and
provenance scanner) is in
`docs/engineering/lab01-wp2-chunker-contract.md`.

## Command line

```
python3 lab-01-document-assistant/chunker/chunker.py [--out PATH] [--show N] [--source-id ID] FILE [FILE ...]
```

- JSONL goes to `--out` when given, otherwise to stdout unless `--show` is used.
  Parent directories of `--out` are not created; an existing file is overwritten.
- `--show N` prints up to `N` evenly spaced chunks in human-readable form on
  stdout (only the rendering when no `--out` is given).
- `--source-id ID` overrides the default file-stem source id and is valid only
  with exactly one input file.
- `SKIP`, `DROP` and `ERROR` diagnostics go to stderr, followed by the final
  `SUMMARY: files=<n> chunks=<n> skipped=<n> dropped=<n> errors=<n>` line.

## Record format

One JSON object per line, UTF-8, keys sorted, `ensure_ascii=False`. A record has
`id`, `source_id`, `source`, `section` (`number`, `title`), `ordinal`,
`line_start`, `line_end`, `text`, `text_sha256`, and `word_count`; there is no
`page` key. See the contract for the exact types and rules.

## Exit codes

- `0`: no errors and no dropped chunks (skipped front matter is fine).
- `1`: at least one unreadable file, at least one dropped chunk, or a failed
  `--out` write.
- `2`: usage error (bad or missing options, no input file, `--source-id` with
  more than one file, or duplicate `source_id` across input files).

## Known limits

- The heading rule is a heuristic built to fit the Project Gutenberg #43 corpus
  text (uppercase short paragraphs); other layouts may need a different rule.
  The trailing-period test ignores trailing whitespace, and headings are
  recognized only as one-line paragraphs.
- The paragraph is the only chunk unit; there is no chunk-size parameter, and
  paragraphs are never split or merged.
- Plain text has no page numbers: the 1-based inclusive line range is the
  locator, together with source, section heading and paragraph ordinal.
- One leading U+FEFF BOM at the very start of the input text is removed before
  lines are formed (so it does not appear in line 1); a BOM anywhere else is
  ordinary text.
- A heading directly followed by another heading (or by the end of the file)
  creates an empty section with no chunks. Section numbers still follow heading
  order, so the emitted chunk ids can skip a section number.
