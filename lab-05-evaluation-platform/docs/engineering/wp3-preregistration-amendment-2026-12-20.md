[register: ste-core]
# Lab 05 WP-3 pre-registration amendment, 2026-12-20

- **Status:** dated amendment. It is a new file. It does not edit `docs/engineering/wp3-preregistration.md`.
- **Amends:** `docs/engineering/wp3-preregistration.md` (commit `7f87b25`), sections 2, 3, and 4.
- **Brief:** `L0205-W3-L05-WP3`, sha256 `58b93f2cf9543b2daf24bc7eb682477dd65ae7961159bde4984dfdbf4fed6380`.
- **Source:** read-only review rounds 3 and 4 (`claude-opus-5-5`, medium).

## 1. Exit code of the can-fail command

Pre-registration section 4 says that the command exits non-zero when a required case does not match its expected signal. Section 3 says that the self-proof scratch command must exit non-zero. Brief rule 19 says: "If a planted regression does not go red, record it as a grader gap with its case id." Brief acceptance 4 says: "The can-fail command runs and exits 0. A planted regression that does not go red is a recorded grader gap, not a hidden pass." The brief wins over pre-registration sections 3 and 4.

New rule:
1. The command exits 0 when the restore check passed and the suite ran and wrote the record. This holds even if a case is a grader gap.
2. The command exits 1 when the restore check refused (the manifest pin or `check_frozen.py`) or an error stopped the suite. A usage error exits 2.
3. A case that does not match its expected signal, required or probe, has `detected` false and `outcome` `grader_gap`. The record lists its case id in `gap_case_ids`. The command prints `GRADER GAP <case id>`. The gap is recorded, not hidden.
4. `required_cases_all_detected` in the record tells whether every required case matched.
5. The self-proof reads the scratch record. It holds when CF-EV-RH, CF-EV-GR, and CF-EV-CV are not detected, have outcome `grader_gap`, and are listed in `gap_case_ids`, and CF-CTRL stays detected. It does not require a non-zero exit.

## 2. Plant details that differ from the pre-registered wording

The expected signals did not change. These plants are more specific than, or differ from, the pre-registered wording:
1. CF-REC-MISSPAIR: the plant removes one `per_question` row and also decrements its `per_dimension` count. This makes the case stricter, because only the missing-pair check can catch it.
2. CF-EV-GR: the plant sets `script_pass` to false for claim Q02-c1 and also sets its `script_status` to `FAIL_PLANTED`. The `grounding` scorer reads `script_pass` for the value.
3. CF-REC-BASE: the pre-registration says "Change one byte of the baseline record". The first build appended one whitespace byte. Review round 3 found that this adds a byte and does not change the content. The plant now changes one result value in the baseline record (the first `retrieval_hit` value), which changes the content and the sha256.
4. CF-FROZEN: the first build changed one byte of `wp8/output/rank.opt1.jsonl`, which is tracked. Review round 1 found that the pre-registration says "a restored frozen file". The plant now changes one byte of `checker/output/wp6/mapping-generate.json`, which is one of the 7 restored files.

## 3. Record fields

1. Review round 2 found that the labels `GRADER_GAP` and `NOT_AS_EXPECTED` are outside the brief rule 13 set. Every row now has `label` `OBSERVED`. The result is in the separate field `outcome`: `detected`, `grader_gap`, or `rejected_other_reason`.
2. `detected` means that the case matched its expected signal. For CF-CTRL, `detected` means that the control stayed green.
