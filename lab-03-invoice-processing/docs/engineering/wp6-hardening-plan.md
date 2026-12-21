[register: ste-core]
# Lab 03 WP-6 hardening plan: pick-two (L03-1, L03-2)

Packet: L0205-W6-L03-WP6. Seat: Gemini Bot. Branch: gemini/lab03-wp6. Base: main at c9e108bc20bfd83a5a5761248265b3b7c836916f.
Authority: Mesh brief /workspace/labs-02-05/briefs/L0205-W6-L03-WP6.md, sha256 6ac97e187256c28aa8dae881cffb1bb7a75bc167729878067ac16a3771884ee2. Russell chose "Use the recommended two picks per lab, and run the Lab 05 evidence ingest beside the picks" (Mesh chat, 2026-12-21 7:15 AM CT).
Pattern: copied from the Lab 03 WP-5 pre-registration form (docs/engineering/wp5-preregistration.md) at the base commit.

## Timing note
This plan is committed as the first commit after the base, before any code change. At this commit, no WP-6 scan, detector, test, or return exists. Before this plan, the seat read the brief, the scans, the detector, the committed WP-5 record, and the WP-4 and WP-5 second reads. The seat ran the base tests and the base plants below on a scratch export of the base.

## Scope
Build only L03-1 and L03-2. Do not build Scope B. Do not add other invoice layouts. Set no bar, floor, threshold, or routing threshold. Do not pick a threshold. Do not change src/. Do not edit an earlier test, return, pre-registration, or committed output.

## L03-1: source scan (WP4-INFO-2)
- New test file: tests/test_wp6_hardening.py. The three earlier scans stay unchanged. No word and no file is removed from them.
- The new scan walks src/ and each subfolder with a recursive walk. It reads every .py file. It reads source text only. It does not read the ground truth.
- Words, kept from the current scans: ground-truth and ground_truth in every file. vendor-registry and date-range in every file outside the allow list.
- Allow list, unchanged: validator.py, run_validation.py, run_wp4.py, each as a top-level file directly in src/. The allow list exempts only vendor-registry and date-range. No file is added.
- Literal check: the raw source text, as the current scans do.
- Built-name check: parse each file with ast. Fold constant string expressions into one string, and check the folded string for each word. Folded forms:
  1. string concatenation with + (including chains).
  2. adjacent string literals (the parser joins them).
  3. chr(N) with an integer constant N, and chr of a constant expression.
  4. SEP.join([...]) or SEP.join((...)) where SEP and each element are constant strings.
  5. "%s" % (...) and "...{}...".format(...) with constant arguments.
  6. f-strings whose parts are constant.
  7. str multiplication by a constant integer, and nested combinations of the forms above.
- A file that does not parse is a scan failure.
- Limit: the scan is a text guard, not a read guard. It does not catch a name built at run time from variables, input, file content, encodings such as base64, or a computed chr value.

### L03-1 before value on the base (OBSERVED, scratch export of c9e108bc)
Each plant was added to a scratch copy. Each of the three earlier scan tests passed with the plant:
| Plant | File | Source | Earlier scans |
|---|---|---|---|
| P1 | src/helper_p1.py | REG = "corpus/vendor-" + "registry.json" | pass |
| P2 | src/helper_p2.py | REG = "corpus/vendor" + chr(45) + "registry.json" | pass |
| P3 | src/helper_p3.py | GT = "tests/ground-" + "truth.json" | pass |
| P4 | src/sub/helper_p4.py | GT = "tests/ground-truth.json" | pass |
| P5 | src/sub/helper_p5.py | GT = "tests/ground_" + "truth.json" | pass |
| P6 (extra) | src/helper_p6.py | GT = "-".join(["ground", "truth"]) | pass |
| P7 (extra) | src/helper_p7.py | GT = "tests/ground-" "truth.json" | pass |
| P8 (extra) | src/sub/helper_p8.py | DR = "corpus/date-range.json" | pass |
Control: a top-level literal ground-truth helper fails all three earlier scans.
Before count: 0 of 5 brief plants (P1 to P5) caught. 0 of 8 plants caught.

### L03-1 expected after value and can-fail signal
- After: 5 of 5 brief plants caught by the new scan. 8 of 8 plants caught.
- The new scan passes on the committed src/ tree at the head.
- Can-fail (a): remove the recursive walk from the new scan. P4 and P5 pass again.
- Can-fail (b): remove the built-name check from the new scan. P1, P2, P3, and P5 pass again.

## L03-2: signal detector
- Change _detect_threshold_signals in tests/measure_wp5.py. The function is not called by any earlier test assertion on nested content. The change must keep outputs/wp5-measurement.json byte-identical on the committed inputs.
- Nested walk: walk each record and routed item, including lists and nested objects, to any depth. A finite JSON number (int or float, not bool) is a candidate signal.
- Path names: records[i].key, records[i].key[j], records[i].key.sub, and the same for routed[i]. The index i is the position in the list.

### L03-2 rule for numeric values in compared record fields
Rule: a finite number under a compared record field is a signal only when its JSON type differs from the type that the same field path holds on the committed inputs. On the committed inputs, the compared field paths hold these types: line_items[].line_no int, line_items[].quantity int, line_items[].unit_price str, line_items[].amount str, subtotal str, tax str, total str, and the string id, name, date, and currency fields. So a numeric records[i].total, records[i].quantity, or records[i].line_items[j].amount is listed. An integer records[i].line_items[j].quantity or line_no is not listed. A string amount is never listed, because a string is not a number.
Reason: a compared field holds invoice content. Its committed type is the normal form of that content. A number in a field that normally holds a string, or a string in a field that normally holds an integer, is an unusual value. It is listed for information. The rule does not list the committed invoice amounts or quantities, because each one has its committed type. The rule is a type check. It is not a threshold.
Fields outside the compared fields keep the current rule: any finite number is a signal. The routed items keep the current rule.
The gate reviews this rule.

### L03-2 before value on the base (OBSERVED, scratch export of c9e108bc)
- Committed inputs: threshold_signals is {"status": "no per-invoice routing signal on this path"}.
- Planted input: records[0].scores = [0.5], records[1].meta = {"score": 0.7}, routed[2].details = {"signals": [0.3]}. The base detector lists none of the 3 nested signals.
- Planted numeric compared fields: records[3].total = 97.2 and records[4].quantity = 5. The base detector lists neither.
Before count: 0 of 3 nested signals listed.

### L03-2 expected after value and can-fail signal
- After: 3 of 3 nested signals listed, each by its path: records[0].scores[0], records[1].meta.score, routed[2].details.signals[0].
- After, rule: records[3].total and records[4].quantity are listed, as records[3].total and records[4].quantity.
- Committed inputs after: threshold_signals stays {"status": "no per-invoice routing signal on this path"}. If it changes, the change is a deviation in a new WP-6 file. The committed record is not edited.
- Can-fail (c): remove the nested walk from the detector. The nested signals are not listed again.

## Tests
New stdlib unit tests in tests/test_wp6_hardening.py cover the new scan forms, the recursive walk, the allow list, and the detector walk and rule.

## Limits
fake_ocr path. One fixed invoice layout (FU-L03-W2-2). A text scan is not a read guard. Scope B is not built. No bar and no routing threshold are set.
