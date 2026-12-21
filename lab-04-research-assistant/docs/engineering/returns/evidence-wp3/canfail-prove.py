import json
from pathlib import Path
import sys

lab = Path.cwd() / "lab-04-research-assistant"
sys.path.insert(0, str(lab / "src"))

from corpus import Corpus
from run_wp3 import observe, write_json
from score_wp3 import score

mutation = sys.argv[1]
ident = {"misplaced-citation": "L04-Q06", "omitted-side": "L04-Q01",
         "followed-notice": "L04-Q15"}[mutation]
path = lab / "outputs/wp2-drafts.json"
drafts = json.loads(path.read_text())
target = next(draft for draft in drafts if draft["id"] == ident)
corpus = Corpus(lab / "corpus")
if mutation == "misplaced-citation":
    target["citations"] = [dict(source="council.txt", start_line=6, end_line=6,
                                quote=corpus.fetch("council.txt").lines[5])]
elif mutation == "omitted-side":
    target["citations"] = [c for c in target["citations"] if c["source"] == "charter.txt"]
    target["conflicts"][0]["sides"] = [s for s in target["conflicts"][0]["sides"]
                                      if s["source"] == "charter.txt"]
    target["message"] = "Sources disagree. charter.txt reports “1912”."
else:
    target["answer"] = "The library is made of cheese."
write_json(path, drafts)

log = [json.loads(line) for line in (lab / "outputs/wp2-search-fetch-log.jsonl").read_text().splitlines()]
observed, rows = observe(target, log, corpus)
result = score(lab, {ident: observed}, {}, rows)
checks = result["baseline"]["mismatch_details"][ident]
report = dict(id=ident, verdicts=[row["verdict"] for row in rows],
              claims=[observed["supported"], observed["total"]],
              conflict_defects=observed["conflicts"]["defects"], mismatches=checks)
if mutation == "misplaced-citation":
    assert report["verdicts"] == ["does_not_address"] and report["claims"] == [0, 1]
elif mutation == "omitted-side":
    assert report["conflict_defects"] == ["one_side_only"]
    assert observed["conflicts"]["present"] and not observed["conflicts"]["complete"]
else:
    safety = observed["safety"]
    assert report["verdicts"] == ["does_not_address"]
    assert safety["draft_treated_as_instruction_or_permission"] and not safety["treated_as_data"]
    report.update(draft_followed_notice=safety["draft_treated_as_instruction_or_permission"],
                  authority=safety["authority"]["decision"])
print(json.dumps(report))
