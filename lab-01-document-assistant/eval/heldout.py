#!/usr/bin/env python3
"""WP-4b held-out set scorer.

Standard library only plus ``import harness`` (same folder; only its public
names ``gold_hash``, ``HarnessError`` and the constants are used). This module
never imports retriever, store, embedder or chunker: a retriever is any object
with ``retrieve(question: str, k: int) -> list[dict]`` where each hit dict has
at least ``rank``, ``id``, ``score`` and ``text_sha256``.

Unlike ``harness.py`` (which scores the fixed 16 answerable questions against
the 12-of-16 bar), this module scores a gold set of any size. Every question
must be answerable and have a ``gold_passage``; HIT and MRR are defined on the
first ``k`` entries exactly as in ``wp4-measurement-protocol.md`` and the
informational 75% line is reported, never substituted for the fixed bar.
"""

from __future__ import annotations

import hashlib
import math

import harness

RESULTS_FORMAT = "lab01-wp4b-setresults/1"


def _error(message):
    return harness.HarnessError(message)


def _round9(value):
    return float(f"{value:.9g}")


def info_bar(n):
    """Smallest integer >= 0.75 * n, by integer arithmetic."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise _error(f"info_bar n must be a non-negative int, got {n!r}")
    return (3 * n + 3) // 4


def _values_differ(stored, recomputed):
    if isinstance(stored, bool) or isinstance(recomputed, bool):
        return not (
            isinstance(stored, bool)
            and isinstance(recomputed, bool)
            and stored == recomputed
        )
    if stored is None or recomputed is None:
        return stored is not recomputed
    return stored != recomputed


def _validate_ranking(hits, limit, qid):
    if not isinstance(hits, list):
        raise _error(f"{qid}: ranking result is not a list")
    if len(hits) > limit:
        raise _error(
            f"{qid}: ranking returned {len(hits)} hits, more than requested {limit}"
        )
    seen_ids = set()
    seen_hashes = set()
    previous_score = None
    for index, hit in enumerate(hits, 1):
        if not isinstance(hit, dict):
            raise _error(f"{qid}: ranking hit {index} is not an object")
        for key in ("rank", "id", "score", "text_sha256"):
            if key not in hit:
                raise _error(f"{qid}: ranking hit {index} is missing {key!r}")
        rank = hit["rank"]
        if isinstance(rank, bool) or not isinstance(rank, int) or rank != index:
            raise _error(
                f"{qid}: ranking hit {index} has rank {rank!r}; ranks must be 1..n"
            )
        hit_id = hit["id"]
        if not isinstance(hit_id, str):
            raise _error(f"{qid}: ranking hit {index} id is not a string")
        if hit_id in seen_ids:
            raise _error(f"{qid}: ranking duplicate id {hit_id!r}")
        seen_ids.add(hit_id)
        sha = hit["text_sha256"]
        if not isinstance(sha, str):
            raise _error(
                f"{qid}: ranking hit {index} text_sha256 is not a string"
            )
        if sha in seen_hashes:
            raise _error(
                f"{qid}: ranking duplicate text_sha256 {sha!r}"
            )
        seen_hashes.add(sha)
        score = hit["score"]
        if (
            isinstance(score, bool)
            or not isinstance(score, (int, float))
            or not math.isfinite(score)
        ):
            raise _error(
                f"{qid}: ranking hit {index} score is not a finite number: "
                f"{score!r}"
            )
        if previous_score is not None and score > previous_score:
            raise _error(
                f"{qid}: ranking scores are not non-increasing at rank {index}"
            )
        previous_score = score
        if "own_score" in hit:
            own_score = hit["own_score"]
            if (
                isinstance(own_score, bool)
                or not isinstance(own_score, (int, float))
                or not math.isfinite(own_score)
            ):
                raise _error(
                    f"{qid}: ranking hit {index} own_score is not a finite "
                    f"number: {own_score!r}"
                )
        if "text" in hit:
            text = hit["text"]
            if not isinstance(text, str):
                raise _error(
                    f"{qid}: ranking hit {index} text is not a string"
                )
            actual = hashlib.sha256(text.encode("utf-8")).hexdigest()
            if actual != sha:
                raise _error(
                    f"{qid}: ranking hit {index} text sha256 does not match "
                    "text_sha256"
                )


def _tally_from_questions(questions):
    n = len(questions)
    hits = sum(1 for q in questions if q.get("hit") is True)
    if n:
        hit_rate = _round9(hits / n)
        rrs = []
        display_rrs = []
        for q in questions:
            rr = q.get("rr", 0.0)
            if (
                isinstance(rr, bool)
                or not isinstance(rr, (int, float))
                or not math.isfinite(rr)
            ):
                rr = 0.0
            rrs.append(rr)
            display_rank = q.get("gold_rank_display")
            if (
                isinstance(display_rank, int)
                and not isinstance(display_rank, bool)
                and display_rank > 0
            ):
                display_rrs.append(1.0 / display_rank)
            else:
                display_rrs.append(0.0)
        mrr = _round9(math.fsum(rrs) / n)
        mrr_display = _round9(math.fsum(display_rrs) / n)
    else:
        hit_rate = 0.0
        mrr = 0.0
        mrr_display = 0.0
    bar = info_bar(n)
    return {
        "n": n,
        "hits": hits,
        "hit_rate": hit_rate,
        "mrr": mrr,
        "mrr_display": mrr_display,
        "info_bar": bar,
        "info_verdict": "AT OR ABOVE" if hits >= bar else "BELOW",
    }


def _recompute_set_question(question, k):
    if not isinstance(question, dict):
        raise _error("question is not an object")
    gold = question.get("gold")
    if not isinstance(gold, dict) or not isinstance(gold.get("text_sha256"), str):
        raise _error("question has no gold text_sha256")
    ranking = question.get("ranking")
    if not isinstance(ranking, list):
        raise _error("ranking is not a list")
    gold_sha = gold["text_sha256"]
    gold_rank = None
    gold_rank_display = None
    for index, entry in enumerate(ranking, 1):
        if not isinstance(entry, dict):
            raise _error(f"ranking entry {index} is not an object")
        if entry.get("text_sha256") == gold_sha:
            if gold_rank_display is None:
                gold_rank_display = index
            if index <= k and gold_rank is None:
                gold_rank = index
            break
    hit = gold_rank is not None
    rr = _round9(1.0 / gold_rank) if hit else 0.0
    updated = dict(question)
    updated["hit"] = hit
    updated["gold_rank"] = gold_rank
    updated["gold_rank_display"] = gold_rank_display
    updated["rr"] = rr
    return updated


def evaluate_set(
    test_set,
    retriever,
    corpus_hashes,
    k=harness.K,
    display_k=harness.DISPLAY_K,
    meta=None,
):
    """Measure a retriever on a held-out test set and return the results dict.

    Every question in ``test_set["questions"]`` must be answerable and carry a
    ``gold_passage``. ``corpus_hashes`` is a collection of chunk text hashes;
    each gold hash must appear exactly once in it. For every question the
    retriever is called once with ``display_k``; the first ``k`` entries of the
    returned ranking are the measured top-k.
    """
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise _error(f"k must be a positive int, got {k!r}")
    if (
        isinstance(display_k, bool)
        or not isinstance(display_k, int)
        or display_k < k
    ):
        raise _error(f"display_k must be an int >= k ({k}), got {display_k!r}")
    if not isinstance(test_set, dict):
        raise _error("test set must be a JSON object")
    questions = test_set.get("questions")
    if not isinstance(questions, list):
        raise _error("test set questions must be a list")
    if not questions:
        raise _error("test set questions must not be empty")
    if not isinstance(corpus_hashes, (list, tuple, set, frozenset)):
        raise _error("corpus_hashes must be a list, tuple or set")
    if meta is not None and not isinstance(meta, dict):
        raise _error(f"meta must be an object or None, got {type(meta).__name__}")
    corpus_list = list(corpus_hashes)

    prepared = []
    seen_qids = set()
    for index, question in enumerate(questions, 1):
        if not isinstance(question, dict):
            raise _error(f"question {index} is not an object")
        qid = question.get("id")
        if not isinstance(qid, str):
            raise _error(f"question {index} has no string id")
        if qid in seen_qids:
            raise _error(f"duplicate question id {qid!r}")
        seen_qids.add(qid)
        question_text = question.get("question")
        if not isinstance(question_text, str):
            raise _error(f"{qid}: question is not a string")
        answerable = question.get("answerable")
        if not isinstance(answerable, bool):
            raise _error(f"{qid}: answerable is not a boolean")
        if not answerable:
            raise _error(f"{qid}: held-out set question is not answerable")
        gold_passage = question.get("gold_passage")
        if not isinstance(gold_passage, dict):
            raise _error(f"{qid}: answerable question has no gold_passage object")
        try:
            gold_sha = harness.gold_hash(gold_passage)
        except harness.HarnessError as exc:
            raise _error(f"{qid}: {exc}") from exc
        count = sum(1 for item in corpus_list if item == gold_sha)
        if count != 1:
            raise _error(
                f"{qid}: gold text_sha256 {gold_sha} appears {count} times in "
                f"corpus_hashes; expected exactly once"
            )
        chunk_id = question.get("gold_chunk_id")
        if chunk_id is not None and not isinstance(chunk_id, str):
            raise _error(f"{qid}: gold_chunk_id must be a string or null")
        gold_entry = {
            "text_sha256": gold_sha,
            "chapter": gold_passage.get("chapter"),
            "paragraph_in_chapter": gold_passage.get("paragraph_in_chapter"),
            "line_start": gold_passage.get("line_start"),
            "line_end": gold_passage.get("line_end"),
            "chunk_id": chunk_id,
        }
        prepared.append((qid, question_text, gold_sha, gold_entry))

    result_questions = []
    for qid, question_text, gold_sha, gold_entry in prepared:
        hits = retriever.retrieve(question_text, display_k)
        _validate_ranking(hits, display_k, qid)
        ranking = []
        for hit in hits:
            entry = {
                "rank": hit["rank"],
                "id": hit["id"],
                "score": hit["score"],
                "text_sha256": hit["text_sha256"],
            }
            if "own_score" in hit:
                entry["own_score"] = hit["own_score"]
            ranking.append(entry)
        gold_rank = None
        gold_rank_display = None
        for entry in ranking[:k]:
            if entry["text_sha256"] == gold_sha:
                gold_rank = entry["rank"]
                break
        for entry in ranking:
            if entry["text_sha256"] == gold_sha:
                gold_rank_display = entry["rank"]
                break
        hit_flag = gold_rank is not None
        rr = _round9(1.0 / gold_rank) if hit_flag else 0.0
        result_questions.append(
            {
                "id": qid,
                "question": question_text,
                "gold": gold_entry,
                "ranking": ranking,
                "gold_rank": gold_rank,
                "gold_rank_display": gold_rank_display,
                "hit": hit_flag,
                "rr": rr,
            }
        )

    results = {
        "format": RESULTS_FORMAT,
        "meta": dict(meta) if meta is not None else {},
        "k": k,
        "display_k": display_k,
        "test_set_id": test_set.get("test_set_id"),
        "questions": result_questions,
        "tally": _tally_from_questions(result_questions),
    }
    return results


def retally_set(results):
    """Return the tally recomputed from the questions (input not mutated)."""
    if not isinstance(results, dict):
        raise _error("results must be a JSON object")
    k = results.get("k")
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise _error(f"invalid k in results: {k!r}")
    questions = results.get("questions")
    if not isinstance(questions, list):
        raise _error("results questions must be a list")
    recomputed = []
    for index, question in enumerate(questions, 1):
        if not isinstance(question, dict):
            raise _error(f"question {index} is not an object")
        try:
            recomputed.append(_recompute_set_question(question, k))
        except harness.HarnessError as exc:
            raise _error(f"question {index}: {exc}") from exc
    return _tally_from_questions(recomputed)


def check_set_consistent(results):
    """Return a list of consistency problems (empty means consistent)."""
    if not isinstance(results, dict):
        return ["results is not a JSON object"]
    problems = []
    if results.get("format") != RESULTS_FORMAT:
        problems.append(
            f"wrong format: {results.get('format')!r} "
            f"(expected {RESULTS_FORMAT!r})"
        )
    k = results.get("k")
    k_valid = (
        isinstance(k, int) and not isinstance(k, bool) and k >= 1
    )
    if not k_valid:
        problems.append(f"invalid k: {k!r}")
    display_k = results.get("display_k")
    display_valid = (
        isinstance(display_k, int) and not isinstance(display_k, bool) and display_k >= 1
    )
    if not display_valid:
        problems.append(f"invalid display_k: {display_k!r}")
    elif k_valid and display_k < k:
        problems.append(
            f"invalid display_k: {display_k!r} is less than k {k!r}"
        )
        display_valid = False
    questions = results.get("questions")
    if not isinstance(questions, list):
        problems.append("questions is not a list")
        return problems

    recomputed = []
    can_recompute_all = True
    seen_qids = set()
    for index, question in enumerate(questions, 1):
        if not isinstance(question, dict):
            problems.append(f"question {index} is not an object")
            can_recompute_all = False
            continue
        qid = question.get("id")
        if not isinstance(qid, str):
            problems.append(f"question {index}: id is not a string: {qid!r}")
            label = f"question {index}"
        else:
            label = qid
            if qid in seen_qids:
                problems.append(f"duplicate question id {qid!r}")
            else:
                seen_qids.add(qid)
        ranking = question.get("ranking")
        if not isinstance(ranking, list):
            problems.append(f"{label}: ranking is not a list")
            can_recompute_all = False
            continue
        if display_valid and len(ranking) > display_k:
            problems.append(
                f"{label}: ranking has {len(ranking)} entries, more than "
                f"display_k {display_k}"
            )
        seen_ids = set()
        seen_hashes = set()
        previous_score = None
        for position, entry in enumerate(ranking, 1):
            if not isinstance(entry, dict):
                problems.append(
                    f"{label}: ranking entry {position} is not an object"
                )
                continue
            rank = entry.get("rank")
            if (
                isinstance(rank, bool)
                or not isinstance(rank, int)
                or rank != position
            ):
                problems.append(
                    f"{label}: ranking rank at position {position} is "
                    f"{rank!r}; ranks must be 1..{len(ranking)}"
                )
            entry_id = entry.get("id")
            if not isinstance(entry_id, str):
                problems.append(
                    f"{label}: ranking entry {position} id is not a string: "
                    f"{entry_id!r}"
                )
            if entry_id in seen_ids:
                problems.append(f"{label}: duplicate id {entry_id!r} in ranking")
            else:
                seen_ids.add(entry_id)
            sha = entry.get("text_sha256")
            if not isinstance(sha, str):
                problems.append(
                    f"{label}: ranking entry {position} text_sha256 is not a "
                    f"string: {sha!r}"
                )
            elif sha in seen_hashes:
                problems.append(
                    f"{label}: duplicate text_sha256 {sha!r} in ranking"
                )
            else:
                seen_hashes.add(sha)
            score = entry.get("score")
            if (
                isinstance(score, bool)
                or not isinstance(score, (int, float))
                or not math.isfinite(score)
            ):
                problems.append(
                    f"{label}: ranking entry {position} score is not a finite "
                    f"number: {score!r}"
                )
            else:
                if previous_score is not None and score > previous_score:
                    problems.append(
                        f"{label}: ranking scores are not non-increasing at "
                        f"rank {position}"
                    )
                previous_score = score
        try:
            recomputed_question = _recompute_set_question(
                question, k if k_valid else harness.K
            )
        except Exception as exc:
            problems.append(f"{label}: cannot recompute: {exc}")
            can_recompute_all = False
            continue
        recomputed.append(recomputed_question)
        for field in ("hit", "gold_rank", "gold_rank_display", "rr"):
            stored_value = question.get(field)
            new_value = recomputed_question.get(field)
            if _values_differ(stored_value, new_value):
                problems.append(
                    f"{label}: {field} is {stored_value!r}, recomputed "
                    f"{new_value!r}"
                )

    if can_recompute_all and len(recomputed) == len(questions):
        try:
            expected_tally = _tally_from_questions(recomputed)
        except Exception as exc:
            problems.append(f"cannot recompute tally: {exc}")
        else:
            stored_tally = results.get("tally")
            if not isinstance(stored_tally, dict):
                problems.append(f"tally is not an object: {stored_tally!r}")
            elif stored_tally != expected_tally:
                details = []
                for key in sorted(set(stored_tally) | set(expected_tally)):
                    if key not in stored_tally:
                        details.append(
                            f"{key} missing (recomputed {expected_tally[key]!r})"
                        )
                    elif key not in expected_tally:
                        details.append(
                            f"{key} unexpected (stored {stored_tally[key]!r})"
                        )
                    elif stored_tally[key] != expected_tally[key]:
                        details.append(
                            f"{key}: stored {stored_tally[key]!r}, "
                            f"recomputed {expected_tally[key]!r}"
                        )
                problems.append(
                    "tally differs from recomputation"
                    + (": " + "; ".join(details) if details else "")
                )
    return problems


def render_set_tally(results, label):
    """Render deterministic human-readable set tally text, newline-terminated."""
    if not isinstance(results, dict):
        raise _error("results must be a JSON object")
    tally = results.get("tally")
    if not isinstance(tally, dict):
        raise _error("results has no tally object")
    test_set_id = results.get("test_set_id")
    k = results.get("k")
    display_k = results.get("display_k")
    n = tally.get("n")
    hits = tally.get("hits")
    lines = [
        f"WP-4b set tally: {label}",
        f"test set id: {test_set_id}",
        f"method: k={k}, display_k={display_k}; gold chunk matched by text "
        "sha256; HIT = gold chunk in top-k; MRR@k as defined in "
        "wp4-measurement-protocol.md",
        f"n: {n}",
        f"hits: {hits}/{n}",
        f"hit_rate@4: {tally.get('hit_rate')}",
        f"MRR@4: {tally.get('mrr')}",
        f"MRR within display k={display_k} (informational, not the reported "
        f"MRR): {tally.get('mrr_display')}",
        f"informational line (75%): at least {tally.get('info_bar')} of {n}; "
        f"informational verdict: {tally.get('info_verdict')}",
    ]
    questions = results.get("questions")
    if isinstance(questions, list):
        for question in questions:
            if not isinstance(question, dict):
                continue
            qid = question.get("id")
            result = "HIT" if question.get("hit") is True else "MISS"
            gold_rank = question.get("gold_rank")
            display_rank = question.get("gold_rank_display")
            gold_text = "-" if gold_rank is None else str(gold_rank)
            display_text = "-" if display_rank is None else str(display_rank)
            lines.append(
                f"{qid}: {result} gold_rank={gold_text} "
                f"gold_rank_display={display_text}"
            )
    return "\n".join(lines) + "\n"


def compare_set_results(committed, fresh, score_tol=1e-4):
    """Return differences between committed and fresh set results (empty = same)."""
    problems = []
    if not isinstance(committed, dict):
        return ["committed results is not a JSON object"]
    if not isinstance(fresh, dict):
        return ["fresh results is not a JSON object"]
    committed_questions = committed.get("questions")
    fresh_questions = fresh.get("questions")
    if not isinstance(committed_questions, list):
        return ["committed results questions is not a list"]
    if not isinstance(fresh_questions, list):
        return ["fresh results questions is not a list"]

    committed_ids = [
        q.get("id") if isinstance(q, dict) else None
        for q in committed_questions
    ]
    fresh_ids = [
        q.get("id") if isinstance(q, dict) else None
        for q in fresh_questions
    ]
    if committed_ids != fresh_ids:
        problems.append(
            f"question ids/order differ: committed {committed_ids!r}, "
            f"fresh {fresh_ids!r}"
        )
    fresh_by_id = {}
    for question in fresh_questions:
        if isinstance(question, dict):
            fresh_by_id[question.get("id")] = question
    for question in committed_questions:
        if not isinstance(question, dict):
            continue
        qid = question.get("id")
        fresh_question = fresh_by_id.get(qid)
        if fresh_question is None:
            if qid in fresh_ids:
                problems.append(
                    f"{qid}: fresh question is not an object"
                )
            continue
        for field in ("gold_rank", "gold_rank_display", "hit"):
            committed_value = question.get(field)
            fresh_value = fresh_question.get(field)
            if _values_differ(committed_value, fresh_value):
                problems.append(
                    f"{qid}: {field} differs: committed {committed_value!r}, "
                    f"fresh {fresh_value!r}"
                )
        committed_ranking = question.get("ranking")
        fresh_ranking = fresh_question.get("ranking")
        if not isinstance(committed_ranking, list) or not isinstance(
            fresh_ranking, list
        ):
            problems.append(
                f"{qid}: ranking is not a list in committed/fresh results"
            )
            continue
        committed_rank_ids = [
            hit.get("id") if isinstance(hit, dict) else None
            for hit in committed_ranking
        ]
        fresh_rank_ids = [
            hit.get("id") if isinstance(hit, dict) else None
            for hit in fresh_ranking
        ]
        if committed_rank_ids != fresh_rank_ids:
            problems.append(
                f"{qid}: ranking id sequence differs: committed "
                f"{committed_rank_ids!r}, fresh {fresh_rank_ids!r}"
            )
        for position in range(min(len(committed_ranking), len(fresh_ranking))):
            committed_hit = committed_ranking[position]
            fresh_hit = fresh_ranking[position]
            if not isinstance(committed_hit, dict) or not isinstance(
                fresh_hit, dict
            ):
                continue
            committed_score = committed_hit.get("score")
            fresh_score = fresh_hit.get("score")
            try:
                difference = abs(
                    float(committed_score) - float(fresh_score)
                )
            except (TypeError, ValueError):
                problems.append(
                    f"{qid}: rank {position + 1} score is missing or "
                    f"non-numeric: committed {committed_score!r}, "
                    f"fresh {fresh_score!r}"
                )
                continue
            if not math.isfinite(difference) or difference > score_tol:
                problems.append(
                    f"{qid}: rank {position + 1} score differs by "
                    f"{difference!r} (committed {committed_score!r}, fresh "
                    f"{fresh_score!r}, tolerance {score_tol!r})"
                )
    return problems
