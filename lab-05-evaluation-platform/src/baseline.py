"""Baseline builder: frozen Lab 01 evidence -> l05-run/1 baseline records."""
import dimensions
import records
import scorer_citation_valid
import scorer_grounding
import scorer_retrieval_hit

RETRIEVAL_ID = "lab01-wp8-retrieval-best-arm"
RETRIEVAL_PATH = "wp8/output/rank.opt1.jsonl"
GROUNDING_ID = "lab01-wp6-generator-grounding"
WP6_PATHS = ["checker/output/wp6/mapping-generate.json", "checker/output/wp6/mapping-descriptive.json"]


def score_retrieval(evidence, rank_path=RETRIEVAL_PATH):
    return scorer_retrieval_hit.score(evidence.jsonl(rank_path))


def wp6_rows(evidence):
    rows = []
    for p in WP6_PATHS:
        rows.extend(evidence.json(p)["rows"])
    return rows


def score_wp6(evidence):
    rows = wp6_rows(evidence)
    return {scorer_grounding.DIMENSION: scorer_grounding.score(rows),
            scorer_citation_valid.DIMENSION: scorer_citation_valid.score(rows)}


def build_retrieval_baseline(evidence, check_frozen_exit):
    scored = {scorer_retrieval_hit.DIMENSION: score_retrieval(evidence)}
    return records.build_run_record(
        RETRIEVAL_ID, "lab01 WP-8 best arm (1-alone, H-S, rerank off), frozen rank.opt1",
        scored, evidence, [RETRIEVAL_PATH], check_frozen_exit)


def build_grounding_baseline(evidence, check_frozen_exit):
    # One baseline id for the WP-6 evidence; it holds grounding and citation_valid
    # (both come from the same per-claim script data).
    return records.build_run_record(
        GROUNDING_ID, "lab01 WP-6 generator claims, script citation check, frozen mapping-*.json",
        score_wp6(evidence), evidence, WP6_PATHS, check_frozen_exit)
