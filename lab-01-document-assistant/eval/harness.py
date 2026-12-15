#!/usr/bin/env python3
"""WP-4 retrieval measurement harness.

Standard library only. This module never imports retriever, store, embedder,
chunker or anything else in the repository: a retriever is any object with
``retrieve(question: str, k: int) -> list[dict]`` where each hit dict has at
least ``rank``, ``id``, ``score`` and ``text_sha256`` (and optionally ``text``,
``section``, ``ordinal``, ``line_start``, ``line_end``).

The measured definitions (HIT on the first k entries only, gold matched by the
sha256 of its text, hit_rate@k, MRR@k, the 12-of-16 pass line) are fixed in
``docs/engineering/wp4-measurement-protocol.md`` and must not be tuned.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys

K = 4
DISPLAY_K = 20
BAR_HITS = 12
BAR_OF = 16
RESULTS_FORMAT = "lab01-wp4-results/1"


class HarnessError(Exception):
    """Raised when the test set, retriever output or results are invalid."""


def load_test_set(path):
    """Load the WP-1 test-set JSON file."""
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def gold_hash(passage):
    """sha256 hex of the UTF-8 bytes of ``passage["text"]``."""
    if not isinstance(passage, dict) or not isinstance(passage.get("text"), str):
        raise HarnessError("gold passage must be an object with a string 'text'")
    return hashlib.sha256(passage["text"].encode("utf-8")).hexdigest()


def _round9(value):
    return float(f"{value:.9g}")


def _validate_hits(hits, requested, qid, which):
    if not isinstance(hits, list):
        raise HarnessError(f"{qid}: {which} result is not a list")
    if len(hits) > requested:
        raise HarnessError(
            f"{qid}: {which} returned {len(hits)} hits, more than requested {requested}"
        )
    seen_ids = set()
    seen_hashes = set()
    previous_score = None
    for index, hit in enumerate(hits, 1):
        if not isinstance(hit, dict):
            raise HarnessError(f"{qid}: {which} hit {index} is not an object")
        for key in ("rank", "id", "score", "text_sha256"):
            if key not in hit:
                raise HarnessError(f"{qid}: {which} hit {index} is missing {key!r}")
        rank = hit["rank"]
        if isinstance(rank, bool) or not isinstance(rank, int) or rank != index:
            raise HarnessError(
                f"{qid}: {which} hit {index} has rank {rank!r}; ranks must be 1..n"
            )
        hit_id = hit["id"]
        if not isinstance(hit_id, str):
            raise HarnessError(f"{qid}: {which} hit {index} id is not a string")
        if hit_id in seen_ids:
            raise HarnessError(f"{qid}: {which} duplicate id {hit_id!r}")
        seen_ids.add(hit_id)
        sha = hit["text_sha256"]
        if not isinstance(sha, str):
            raise HarnessError(f"{qid}: {which} hit {index} text_sha256 is not a string")
        if sha in seen_hashes:
            raise HarnessError(f"{qid}: {which} duplicate text_sha256 {sha!r}")
        seen_hashes.add(sha)
        score = hit["score"]
        if (
            isinstance(score, bool)
            or not isinstance(score, (int, float))
            or not math.isfinite(score)
        ):
            raise HarnessError(
                f"{qid}: {which} hit {index} score is not a finite number: {score!r}"
            )
        if previous_score is not None and score > previous_score:
            raise HarnessError(f"{qid}: {which} scores are not non-increasing at rank {index}")
        previous_score = score
        if "text" in hit:
            text = hit["text"]
            if not isinstance(text, str):
                raise HarnessError(f"{qid}: {which} hit {index} text is not a string")
            actual = hashlib.sha256(text.encode("utf-8")).hexdigest()
            if actual != sha:
                raise HarnessError(
                    f"{qid}: {which} hit {index} text sha256 does not match text_sha256"
                )


def _recompute_question(question, k):
    ranking = question.get("ranking")
    if not isinstance(ranking, list):
        raise HarnessError("ranking is not a list")
    answerable = question.get("answerable")
    gold_sha = None
    if answerable is True:
        gold = question.get("gold")
        if not isinstance(gold, dict) or not isinstance(gold.get("text_sha256"), str):
            raise HarnessError("answerable question has no gold text_sha256")
        gold_sha = gold["text_sha256"]
    gold_rank = None
    gold_rank_display = None
    for index, entry in enumerate(ranking, 1):
        if not isinstance(entry, dict):
            raise HarnessError(f"ranking entry {index} is not an object")
        if answerable is True and entry.get("text_sha256") == gold_sha:
            if gold_rank_display is None:
                gold_rank_display = index
            if index <= k and gold_rank is None:
                gold_rank = index
            break
    hit = (gold_rank is not None) if answerable is True else None
    rr = (1.0 / gold_rank) if (answerable is True and gold_rank is not None) else 0.0
    updated = dict(question)
    updated["hit"] = hit
    updated["gold_rank"] = gold_rank
    updated["gold_rank_display"] = gold_rank_display
    updated["rr"] = rr
    return updated


def _tally_from_questions(questions):
    answerable = [q for q in questions if q.get("answerable") is True]
    hits = sum(1 for q in answerable if q.get("hit") is True)
    hit_rate = _round9(hits / BAR_OF)
    rrs = []
    display_rrs = []
    per_question = {}
    for q in answerable:
        rr = q.get("rr", 0.0)
        if isinstance(rr, bool) or not isinstance(rr, (int, float)):
            rr = 0.0
        rrs.append(rr)
        rank_display = q.get("gold_rank_display")
        if (
            isinstance(rank_display, int)
            and not isinstance(rank_display, bool)
            and rank_display > 0
        ):
            display_rrs.append(1.0 / rank_display)
        else:
            display_rrs.append(0.0)
        per_question[q.get("id")] = bool(q.get("hit"))
    count = len(answerable)
    mrr_raw = math.fsum(rrs) / count if count else 0.0
    mrr_display_raw = math.fsum(display_rrs) / count if count else 0.0
    return {
        "answerable": count,
        "hits": hits,
        "hit_rate_at_k": hit_rate,
        "mrr_at_k": _round9(mrr_raw),
        "mrr_within_display_k_informational": _round9(mrr_display_raw),
        "bar_hits": BAR_HITS,
        "bar_of": BAR_OF,
        "verdict": "PASS" if hits >= BAR_HITS else "FAIL",
        "per_question": per_question,
    }


def evaluate(test_set, retriever, corpus_hashes, k=K, display_k=DISPLAY_K, meta=None):
    """Measure a retriever on the test set and return the results dict.

    ``corpus_hashes`` holds the ``text_sha256`` of every chunk in the corpus,
    in any order, with duplicates kept. Only the first ``k`` entries of each
    ranking are scored; the full ranking up to ``display_k`` is recorded for
    the informational display rank and report.
    """
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise HarnessError(f"k must be a positive int, got {k!r}")
    if isinstance(display_k, bool) or not isinstance(display_k, int) or display_k < k:
        raise HarnessError(f"display_k must be an int >= k ({k}), got {display_k!r}")
    if not isinstance(test_set, dict):
        raise HarnessError("test set must be a JSON object")
    questions = test_set.get("questions")
    if not isinstance(questions, list):
        raise HarnessError("test set questions must be a list")
    if not isinstance(corpus_hashes, (list, tuple)):
        raise HarnessError("corpus_hashes must be a list")
    corpus_list = list(corpus_hashes)

    basics = []
    answerable_count = 0
    for index, question in enumerate(questions, 1):
        if not isinstance(question, dict):
            raise HarnessError(f"question {index} is not an object")
        qid = question.get("id")
        if not isinstance(qid, str):
            raise HarnessError(f"question {index} has no string id")
        question_text = question.get("question")
        if not isinstance(question_text, str):
            raise HarnessError(f"{qid}: question is not a string")
        answerable = question.get("answerable")
        if not isinstance(answerable, bool):
            raise HarnessError(f"{qid}: answerable is not a boolean")
        if answerable:
            answerable_count += 1
        basics.append((qid, answerable, question_text, question))
    if answerable_count != BAR_OF:
        raise HarnessError(
            "the bar is defined for 16 answerable questions; the gold set must be "
            "redone first, CF-3/CF-4"
        )

    prepared = []
    for qid, answerable, question_text, question in basics:
        if answerable:
            gold_passage = question.get("gold_passage")
            if not isinstance(gold_passage, dict):
                raise HarnessError(f"{qid}: answerable question has no gold_passage object")
            try:
                gold_sha = gold_hash(gold_passage)
            except HarnessError as exc:
                raise HarnessError(f"{qid}: {exc}") from exc
            count = sum(1 for item in corpus_list if item == gold_sha)
            if count != 1:
                raise HarnessError(
                    f"{qid}: gold text_sha256 {gold_sha} appears {count} times in "
                    f"corpus_hashes; expected exactly once"
                )
            gold_entry = {
                "text_sha256": gold_sha,
                "chapter": gold_passage.get("chapter"),
                "paragraph_in_chapter": gold_passage.get("paragraph_in_chapter"),
                "line_start": gold_passage.get("line_start"),
                "line_end": gold_passage.get("line_end"),
            }
        else:
            if question.get("gold_passage") is not None:
                raise HarnessError(f"{qid}: unanswerable question must have gold_passage null")
            gold_entry = None
        prepared.append((qid, answerable, question_text, gold_entry))

    result_questions = []
    for qid, answerable, question_text, gold_entry in prepared:
        display_hits = retriever.retrieve(question_text, display_k)
        short_hits = retriever.retrieve(question_text, k)
        _validate_hits(display_hits, display_k, qid, "display")
        _validate_hits(short_hits, k, qid, "top-k")
        display_top = display_hits[:k]
        if len(short_hits) != len(display_top):
            raise HarnessError(
                f"{qid}: retrieve(question, {k}) returned {len(short_hits)} hits but "
                f"retrieve(question, {display_k}) first {k} has {len(display_top)}"
            )
        for position, (short_hit, display_hit) in enumerate(
            zip(short_hits, display_top), 1
        ):
            if (
                short_hit["id"] != display_hit["id"]
                or short_hit["score"] != display_hit["score"]
            ):
                raise HarnessError(
                    f"{qid}: retrieve(question, {k}) does not equal the first {k} "
                    f"entries of retrieve(question, {display_k}) at rank {position}"
                )
        ranking = []
        for hit in display_hits:
            ranking.append(
                {
                    "rank": hit["rank"],
                    "id": hit["id"],
                    "score": hit["score"],
                    "text_sha256": hit["text_sha256"],
                    "line_start": hit.get("line_start"),
                    "line_end": hit.get("line_end"),
                }
            )
        gold_sha = gold_entry["text_sha256"] if gold_entry is not None else None
        gold_rank = None
        gold_rank_display = None
        if answerable:
            for entry in ranking[:k]:
                if entry["text_sha256"] == gold_sha:
                    gold_rank = entry["rank"]
                    break
            for entry in ranking:
                if entry["text_sha256"] == gold_sha:
                    gold_rank_display = entry["rank"]
                    break
        hit_flag = (gold_rank is not None) if answerable else None
        rr = (1.0 / gold_rank) if (answerable and gold_rank is not None) else 0.0
        result_questions.append(
            {
                "id": qid,
                "answerable": answerable,
                "question": question_text,
                "gold": gold_entry,
                "ranking": ranking,
                "hit": hit_flag,
                "gold_rank": gold_rank if answerable else None,
                "gold_rank_display": gold_rank_display if answerable else None,
                "rr": rr if answerable else 0.0,
            }
        )

    results = {
        "format": RESULTS_FORMAT,
        "meta": dict(meta) if meta else {},
        "test_set_id": test_set.get("test_set_id"),
        "k": k,
        "display_k": display_k,
        "bar": {"hits": BAR_HITS, "of": BAR_OF},
        "questions": result_questions,
        "tally": _tally_from_questions(result_questions),
    }
    return results


def retally(results):
    """Recompute hit / gold_rank / rr / tally from gold hashes and rankings."""
    if not isinstance(results, dict):
        raise HarnessError("results must be a JSON object")
    k = results.get("k")
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise HarnessError(f"invalid k in results: {k!r}")
    questions = results.get("questions")
    if not isinstance(questions, list):
        raise HarnessError("results questions must be a list")
    new_questions = []
    for index, question in enumerate(questions, 1):
        if not isinstance(question, dict):
            raise HarnessError(f"question {index} is not an object")
        try:
            new_questions.append(_recompute_question(question, k))
        except HarnessError as exc:
            raise HarnessError(f"question {index}: {exc}") from exc
    new_results = dict(results)
    new_results["questions"] = new_questions
    new_results["tally"] = _tally_from_questions(new_questions)
    return new_results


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


def check_consistent(results):
    """Return a list of consistency problems (empty means consistent)."""
    if not isinstance(results, dict):
        return ["results is not a JSON object"]
    problems = []
    if results.get("format") != RESULTS_FORMAT:
        problems.append(
            f"wrong format: {results.get('format')!r} (expected {RESULTS_FORMAT!r})"
        )
    k = results.get("k")
    k_valid = isinstance(k, int) and not isinstance(k, bool) and k >= 1
    if not k_valid:
        problems.append(f"invalid k: {k!r}")
    questions = results.get("questions")
    if not isinstance(questions, list):
        problems.append("questions is not a list")
        return problems

    recomputed = []
    can_recompute_all = True
    for index, question in enumerate(questions, 1):
        if not isinstance(question, dict):
            problems.append(f"question {index} is not an object")
            can_recompute_all = False
            continue
        qid = question.get("id")
        label = qid if isinstance(qid, str) else f"question {index}"
        ranking = question.get("ranking")
        if not isinstance(ranking, list):
            problems.append(f"{label}: ranking is not a list")
            can_recompute_all = False
            continue
        seen_ids = set()
        for position, entry in enumerate(ranking, 1):
            if not isinstance(entry, dict):
                problems.append(f"{label}: ranking entry {position} is not an object")
                continue
            rank = entry.get("rank")
            if (
                isinstance(rank, bool)
                or not isinstance(rank, int)
                or rank != position
            ):
                problems.append(
                    f"{label}: ranking rank at position {position} is {rank!r}; "
                    f"ranks must be 1..{len(ranking)}"
                )
            entry_id = entry.get("id")
            if entry_id in seen_ids:
                problems.append(f"{label}: duplicate id {entry_id!r} in ranking")
            else:
                seen_ids.add(entry_id)
        try:
            recomputed_question = _recompute_question(
                question, k if k_valid else K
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
                    f"{label}: {field} is {stored_value!r}, recomputed {new_value!r}"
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


def compare_results(committed, fresh, score_tol=1e-4):
    """Return differences between committed and fresh results (empty = same)."""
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
        q.get("id") if isinstance(q, dict) else None for q in committed_questions
    ]
    fresh_ids = [
        q.get("id") if isinstance(q, dict) else None for q in fresh_questions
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
    k = committed.get("k", K)
    for question in committed_questions:
        if not isinstance(question, dict):
            continue
        qid = question.get("id")
        fresh_question = fresh_by_id.get(qid)
        if fresh_question is None:
            continue
        committed_ranking = question.get("ranking")
        fresh_ranking = fresh_question.get("ranking")
        committed_top = (
            committed_ranking[:k] if isinstance(committed_ranking, list) else []
        )
        fresh_top = fresh_ranking[:k] if isinstance(fresh_ranking, list) else []
        committed_top_ids = [
            hit.get("id") if isinstance(hit, dict) else None for hit in committed_top
        ]
        fresh_top_ids = [
            hit.get("id") if isinstance(hit, dict) else None for hit in fresh_top
        ]
        if committed_top_ids != fresh_top_ids:
            problems.append(
                f"{qid}: top-{k} id sequence differs: committed "
                f"{committed_top_ids!r}, fresh {fresh_top_ids!r}"
            )
        for position in range(min(len(committed_top), len(fresh_top))):
            committed_hit = committed_top[position]
            fresh_hit = fresh_top[position]
            if not isinstance(committed_hit, dict) or not isinstance(fresh_hit, dict):
                continue
            committed_score = committed_hit.get("score")
            fresh_score = fresh_hit.get("score")
            try:
                difference = abs(float(committed_score) - float(fresh_score))
            except (TypeError, ValueError):
                problems.append(
                    f"{qid}: rank {position + 1} score is missing or non-numeric: "
                    f"committed {committed_score!r}, fresh {fresh_score!r}"
                )
                continue
            if not math.isfinite(difference) or difference > score_tol:
                problems.append(
                    f"{qid}: rank {position + 1} score differs by {difference!r} "
                    f"(committed {committed_score!r}, fresh {fresh_score!r}, "
                    f"tolerance {score_tol!r})"
                )
        if _values_differ(question.get("hit"), fresh_question.get("hit")):
            problems.append(
                f"{qid}: hit differs: committed {question.get('hit')!r}, "
                f"fresh {fresh_question.get('hit')!r}"
            )

    committed_tally = committed.get("tally")
    fresh_tally = fresh.get("tally")
    if not isinstance(committed_tally, dict):
        committed_tally = {}
    if not isinstance(fresh_tally, dict):
        fresh_tally = {}
    if committed_tally.get("hits") != fresh_tally.get("hits"):
        problems.append(
            f"tally hits differ: committed {committed_tally.get('hits')!r}, "
            f"fresh {fresh_tally.get('hits')!r}"
        )
    if committed_tally.get("verdict") != fresh_tally.get("verdict"):
        problems.append(
            f"tally verdict differs: committed {committed_tally.get('verdict')!r}, "
            f"fresh {fresh_tally.get('verdict')!r}"
        )
    committed_meta = committed.get("meta")
    fresh_meta = fresh.get("meta")
    if not isinstance(committed_meta, dict):
        committed_meta = {}
    if not isinstance(fresh_meta, dict):
        fresh_meta = {}
    for key in (
        "test_set_sha256",
        "store_records_sha256",
        "embedder_weights_sha256",
    ):
        if key in committed_meta and key in fresh_meta:
            if committed_meta[key] != fresh_meta[key]:
                problems.append(
                    f"meta.{key} differs: committed {committed_meta[key]!r}, "
                    f"fresh {fresh_meta[key]!r}"
                )
    return problems


class ShuffledRanking:
    """A deliberately broken retriever for the can-fail record.

    It retrieves a large pool from ``retriever``, shuffles it deterministically
    with ``random.Random(f"{seed}:{q}")``, re-assigns ranks 1..n and re-assigns
    the original scores in descending order so the output is still a valid
    ranking list. The ranking is wrong on purpose.
    """

    def __init__(self, retriever, seed, pool=1000):
        self.inner = retriever
        self.retriever = retriever
        self.seed = seed
        self.pool = pool

    def retrieve(self, q, k):
        if isinstance(k, bool) or not isinstance(k, int):
            raise HarnessError(f"k must be an int, got {k!r}")
        if k <= 0:
            return []
        hits = self.inner.retrieve(q, self.pool)
        if not isinstance(hits, list):
            raise HarnessError("inner retriever did not return a list")
        items = []
        scores = []
        for hit in hits:
            if not isinstance(hit, dict):
                raise HarnessError("inner retriever returned a non-object hit")
            item = dict(hit)
            items.append(item)
            scores.append(item.get("score"))
        try:
            scores.sort(reverse=True)
        except TypeError as exc:
            raise HarnessError(f"inner retriever returned non-comparable scores: {exc}") from exc
        rng = random.Random(f"{self.seed}:{q}")
        rng.shuffle(items)
        for rank, (item, score) in enumerate(zip(items, scores), 1):
            item["rank"] = rank
            item["score"] = score
        return items[:k]


def render_tally(results):
    """Render the fixed human-readable tally text, newline-terminated."""
    if not isinstance(results, dict):
        raise HarnessError("results must be a JSON object")
    tally = results.get("tally")
    if not isinstance(tally, dict):
        raise HarnessError("results has no tally object")
    test_set_id = results.get("test_set_id")
    k = results.get("k")
    display_k = results.get("display_k")
    lines = [
        "WP-4 retrieval measurement tally",
        f"test set id: {test_set_id}",
        f"method: k={k}, display_k={display_k}; gold chunk matched by text sha256; "
        "HIT = gold chunk in top-k; MRR@k as defined in wp4-measurement-protocol.md",
        f"hits: {tally.get('hits')}/{BAR_OF}",
        f"hit_rate@4: {tally.get('hit_rate_at_k')}",
        f"MRR@4: {tally.get('mrr_at_k')}",
        f"MRR within display k={display_k} (informational, not the reported MRR): "
        f"{tally.get('mrr_within_display_k_informational')}",
        f"bar: at least {BAR_HITS} of {BAR_OF}",
        f"VERDICT: {tally.get('verdict')}",
    ]
    questions = results.get("questions")
    unanswerable = []
    if isinstance(questions, list):
        for question in questions:
            if not isinstance(question, dict):
                continue
            qid = question.get("id")
            if question.get("answerable") is True:
                result = "HIT" if question.get("hit") is True else "MISS"
                gold_rank = question.get("gold_rank")
                display_rank = question.get("gold_rank_display")
                gold_text = "-" if gold_rank is None else str(gold_rank)
                display_text = "-" if display_rank is None else str(display_rank)
                lines.append(
                    f"{qid}: {result} gold_rank={gold_text} "
                    f"gold_rank_display={display_text}"
                )
            elif question.get("answerable") is False:
                unanswerable.append(qid)
    for qid in unanswerable:
        lines.append(f"{qid}: not scored")
    return "\n".join(lines) + "\n"


def dump_results(results):
    """Serialize results as deterministic UTF-8 JSON text (newline-terminated)."""
    return json.dumps(results, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def load_results(path):
    """Load a results JSON file."""
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="harness.py", description="WP-4 retrieval measurement harness"
    )
    subparsers = parser.add_subparsers(dest="command")
    retally_parser = subparsers.add_parser(
        "retally", help="check and render a results JSON file"
    )
    retally_parser.add_argument("results_json", help="path to the results JSON file")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = exc.code
        if code is None:
            return 0
        return code if isinstance(code, int) else 2
    if args.command != "retally":
        parser.print_usage(sys.stderr)
        return 2
    try:
        results = load_results(args.results_json)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot read {args.results_json}: {exc}", file=sys.stderr)
        return 2
    try:
        problems = check_consistent(results)
    except Exception as exc:
        problems = [f"check_consistent failed: {exc}"]
    for problem in problems:
        print(problem)
    try:
        text = render_tally(results)
    except Exception as exc:
        if problems:
            print(f"cannot render tally: {exc}")
            return 3
        print(f"error: cannot render tally: {exc}", file=sys.stderr)
        return 2
    sys.stdout.write(text)
    return 3 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
