import json, sys
from pathlib import Path
lab = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(lab / "src"))
from corpus import Corpus
import drafter
import verify_wp3
from search_adapter import FakeAdapter
from wp4_loop import run_questions
corpus = Corpus(lab / "corpus")
adapter = FakeAdapter(corpus)
qs = ["Which tape cannot have been used?",
      "What material was the 1914 reading table other than oak?",
      "Who was no longer the first librarian?",
      "When did the library open, never mind the date?",
      "Was the repair tape used without permission?",
      "What tape was used at the repair afternoon without permission?",
      "What tape was used at the repair afternoon?",
      "When did the library open?"]
pairs = [("p%d" % i, q) for i, q in enumerate(qs)]
drafts, log = run_questions(pairs, corpus, adapter)
view = [{k: v for k, v in r.items() if k != "adapter"} for r in log if r.get("event") != "search_error"]
for (ident, q), d in zip(pairs, drafts):
    summ, rows = verify_wp3.verify_draft(d, corpus, view)
    negated = drafter.is_negated_question(q)
    vneg = None
    print(json.dumps({"query": q, "drafter_negated": negated, "status": d["status"], "answer": d["answer"],
                      "verifier_supported": summ["supported"], "verifier_total": summ["total"],
                      "verdicts": [r["verdict"] for r in rows], "conflict_defects": summ["conflicts"]["defects"]}, ensure_ascii=False))
