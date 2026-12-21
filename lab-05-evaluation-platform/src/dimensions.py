"""Registry of declared dimensions, their values, and value direction."""
import scorer_retrieval_hit
import scorer_grounding
import scorer_citation_valid

SCORER_MODULES = (scorer_retrieval_hit, scorer_grounding, scorer_citation_valid)
DIMENSIONS = {m.DIMENSION: m for m in SCORER_MODULES}


def values(dimension):
    return list(DIMENSIONS[dimension].VALUES)


def rank(dimension, value):
    """Higher is better (VALUES runs from worst to best)."""
    return DIMENSIONS[dimension].VALUES.index(value)
