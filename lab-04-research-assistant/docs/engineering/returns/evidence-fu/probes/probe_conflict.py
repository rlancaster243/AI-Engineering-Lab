import json, sys
from pathlib import Path
lab = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(lab / "src"))
from corpus import Corpus
import drafter
from verify_wp3 import verify_draft
corpus = Corpus(lab / "corpus")
names = ["charter.txt", "council.txt", "memoir.txt"]
docs = [corpus.fetch(n) for n in names]
def make_log(ident, query):
    out = [dict(question_id=ident, sequence=1, event="search", query=query,
                results=[dict(source=n, start_line=1, end_line=len(d.lines), score=1, text=d.lines[0]) for n, d in zip(names, docs)])]
    for i, (n, d) in enumerate(zip(names, docs)):
        out.append(dict(question_id=ident, sequence=i + 2, event="fetch", source=n, sha256=d.sha256, manifest_ok=True))
    return out
drafts = {d["id"]: d for d in json.load(open(lab / "outputs/wp4-drafts.json"))}
pos_log = [json.loads(l) for l in open(lab / "outputs/wp4-search-fetch-log.jsonl")]
base_q = None
for row in pos_log:
    if row.get("event") == "search" and "first librarian" in row.get("query", "") and row["question_id"] in drafts:
        base_q = row["question_id"]; break
print("baseline librarian question:", base_q, json.dumps([r["query"] for r in pos_log if r.get("event")=="search" and r["question_id"]==base_q]))
cd = dict(drafts[base_q]); cd["id"] = "probe-ext"
print("outside conflict draft status:", cd["status"], "sides:", [s["value"] for c in cd["conflicts"] for s in c["sides"]])
for label, query in (("positive", "Who was the first librarian?"), ("negated", "Who was not the first librarian?")):
    d = drafter.draft("probe", query, docs)
    s, rows = verify_draft(d, corpus, make_log("probe", query))
    print(f"[{label}] drafter status={d['status']} | verifier defects={s['conflicts']['defects']} complete={s['conflicts']['complete']} present={s['conflicts']['present']}")
    e = dict(cd)
    s2, rows2 = verify_draft(e, corpus, make_log("probe-ext", query))
    print(f"[{label}] outside conflict draft | supported={s2['supported']}/{s2['total']} verdicts={[r['verdict'] for r in rows2]} defects={s2['conflicts']['defects']} complete={s2['conflicts']['complete']}")
