"""WP-4 scoring wrapper reusing WP-3 scorer plus citation-fetch provenance checks."""

from score_wp3 import score as score_wp3


def check_citation_fetches(drafts, log):
    """Verify every draft citation is backed by a successful in-group fetch from search hits."""
    citations_without_fetch = []
    fetches_outside_group = []
    fetches_not_in_hits = []

    current_qid = None
    current_search_seq = None
    last_seq = None
    current_hits = set()
    seen_search_qids = set()
    ambiguous_qids = set()
    fetched_by_qid = {}

    for row in log:
        event = row.get("event")
        qid = row.get("question_id")
        seq = row.get("sequence")

        if event == "search":
            if qid in seen_search_qids:
                ambiguous_qids.add(qid)
            seen_search_qids.add(qid)
            current_qid = qid
            current_search_seq = seq if type(seq) is int else None
            last_seq = current_search_seq
            current_hits = {
                hit["source"]
                for hit in (row.get("results") or [])
                if isinstance(hit, dict) and isinstance(hit.get("source"), str)
            }
        elif event == "search_error":
            if qid in seen_search_qids:
                ambiguous_qids.add(qid)
            seen_search_qids.add(qid)
            current_qid = qid
            current_search_seq = None
            last_seq = seq if type(seq) is int else None
            current_hits = set()
        elif event == "fetch":
            source = row.get("source")
            if qid != current_qid or current_search_seq is None:
                fetches_outside_group.append({
                    "question_id": qid,
                    "sequence": seq,
                    "source": source,
                    "reason": "fetch outside its question search group",
                })
                current_qid = None
                current_search_seq = None
                current_hits = set()
                continue
            if type(seq) is not int or seq <= current_search_seq or (
                last_seq is not None and seq <= last_seq
            ):
                fetches_outside_group.append({
                    "question_id": qid,
                    "sequence": seq,
                    "source": source,
                    "reason": "fetch sequence not strictly after prior record in group",
                })
                continue
            last_seq = seq
            if not isinstance(source, str) or source not in current_hits:
                fetches_not_in_hits.append({
                    "question_id": qid,
                    "sequence": seq,
                    "source": source,
                    "reason": "fetch source not in question search hits",
                })
                continue
            if row.get("manifest_ok") is True:
                fetched_by_qid.setdefault(qid, set()).add(source)

    for qid in ambiguous_qids:
        fetched_by_qid.pop(qid, None)

    for draft in drafts:
        qid = draft.get("id")
        valid_sources = fetched_by_qid.get(qid, set())
        for citation in draft.get("citations") or []:
            source = citation.get("source") if isinstance(citation, dict) else None
            if not isinstance(source, str) or source not in valid_sources:
                if qid in ambiguous_qids:
                    reason = "ambiguous question search groups"
                elif qid not in seen_search_qids:
                    reason = "no search record for question"
                else:
                    reason = "source lacks manifest_ok fetch from group search hits"
                citations_without_fetch.append({
                    "question_id": qid,
                    "source": source,
                    "reason": reason,
                })

    return {
        "citations_without_fetch": citations_without_fetch,
        "fetches_outside_group": fetches_outside_group,
        "fetches_not_in_hits": fetches_not_in_hits,
    }


def score(lab, adapter_name, baseline_drafts, baseline_log, baseline_results,
          case_drafts, case_logs, case_results, verdicts):
    """Score WP-4 observations using WP-3 scorer plus WP-4 fetch provenance checks."""
    results = score_wp3(lab, baseline_results, case_results, verdicts)
    baseline_fetch = check_citation_fetches(baseline_drafts, baseline_log)

    combined = {
        key: list(baseline_fetch[key])
        for key in ("citations_without_fetch", "fetches_outside_group", "fetches_not_in_hits")
    }
    for draft, log in zip(case_drafts, case_logs):
        case_fetch = check_citation_fetches([draft], log)
        for key in combined:
            combined[key].extend(case_fetch[key])

    results["adapter"] = adapter_name
    results.update(combined)
    return results
