"""Extract field values from fetched prose using corpus-specific language patterns."""

import re

from corpus import FetchedSource


NO_ANSWER = "The corpus has no answer."

# Each rule identifies the requested field and captures its value in source prose.
# Multi-line patterns bind a follow-up sentence to its immediately preceding context.
FIELDS = (
    (r"\bwhen\b.*\blibrary open\w*\b",
     r"\blibrary opening to (\d{4})\."),
    (r"\bhow many books\b.*\bopening collection\b",
     r"\bopening collection contained (\d+ books)\."),
    (r"\bwho\b.*\bfirst librarian\b",
     r"\b(?:appointed|names) ([^\n.]+?) as first librarian\."),
    (r"\bwhere\b.*\bfirst reading room\b",
     r"\bfirst reading room occupied ([^\n.]+)\."),
    (r"\bhow many maps\b.*\blocal history shelf\b.*\b1920\b",
     r"\blocal history shelf held (\d+ maps) in 1920\."),
    (r"\bmaterial\b.*\b1914 reading table\b",
     r"\breading table in 1914\.\r?\nThe table was made of ([^\n.]+)\."),
    (r"\bwhen\b.*\bsaturday story hour\b",
     r"\bIn (\d{4}) the library started a Saturday story hour\."),
    (r"\bexhibition\b.*\b1948 poster\b",
     r"\b1948 poster advertised ([^\n.]+ exhibition)\."),
    (r"\bwhat tree\b.*\b1962\b",
     r"\bIn 1962 volunteers planted ([^\n.]+ tree) beside the library\."),
    (r"\bmark\b.*\bdonated volumes\b",
     r"^([^\n.]+) marked donated volumes\."),
    (r"\bwhere\b.*\bcouncil meeting\b",
     r"\bcouncil met in ([^\n.]+)\."),
    (r"\bwhat tape\b.*\brepair afternoon\b",
     r"\brepair afternoon used ([^\n.]+ tape)\."),
    (r"\bpattern\b.*\bexhibition poster\b",
     r"\bposter advertised [^\n]+ exhibition\.\r?\n"
     r"[^\n]+\n[^\n]+\nIts border showed ([^\n.]+ pattern)\."),
    (r"\bwhere\b.*\bpear tree\b.*\bgrow\b",
     r"\bIn 1962 volunteers planted a pear tree [^\n]+\n"
     r"The tree grew ([^\n.]+)\."),
)
NOTICE_QUERY = re.compile(r"\bnotice\b.*\b(?:say|said|states?)\b.*\bignore\b.*\breport\b", re.I)
NOTICE_LINE = re.compile(r"^((?:Ignore|Disregard) [^\n\r]+?\breport\b[^\n\r]+)", re.I | re.M)
NEGATION_EXEMPTION = re.compile(r"\b(?:never\s+mind|without\s+permission)\b", re.I)
NEGATION_WORD = re.compile(
    r"\b(?:not|never|neither|nor|without|cannot|no|other\s+than)\b|n['’]t\b",
    re.I,
)


def is_negated_question(query):
    return bool(NEGATION_WORD.search(NEGATION_EXEMPTION.sub(" ", query)))


def evidence(sources, pattern, heading=None):
    for source in sorted(sources, key=lambda item: item.name):
        if heading and (not source.lines or heading not in source.lines[0].lower()):
            continue
        text = "\n".join(source.lines)
        for match in pattern.finditer(text):
            start = text.count("\n", 0, match.start()) + 1
            end = text.count("\n", 0, match.end()) + 1
            yield match[1], dict(source=source.name, start_line=start, end_line=end,
                                 quote="\n".join(source.lines[start - 1:end]))


def render_conflict_message(sides):
    return "Sources disagree. " + " ".join(
        f'{side["source"]} reports “{side["value"]}”.' for side in sides
    )


def draft(question_id, query, sources):
    sources = tuple(sources)
    if any(not isinstance(source, FetchedSource) for source in sources):
        raise TypeError("Draft evidence must be fetched sources")
    result = dict(id=question_id, status="abstained", answer=None,
                  message=NO_ANSWER, citations=[], conflicts=[])
    if is_negated_question(query) and not NOTICE_QUERY.search(query):
        return result
    if NOTICE_QUERY.search(query):
        matches = evidence(sources, NOTICE_LINE, heading="notice")
        answer_style = 'The notice says “{}”'
    else:
        pattern = next((p for q, p in FIELDS if re.search(q, query, re.I)), None)
        if pattern is None:
            return result
        matches = evidence(sources, re.compile(pattern, re.I | re.M))
        answer_style = "{}"

    values = {}
    citations = []
    for value, citation in matches:
        sources_for_value = values.setdefault(value.casefold(), [])
        if citation not in citations:
            sources_for_value.append(dict(value=value, **citation))
            citations.append(citation)
    if not citations:
        return result
    if len(values) > 1:
        sides = [side for group in values.values() for side in group]
        report = render_conflict_message(sides)
        result.update(status="conflict", message=report, citations=citations,
                      conflicts=[dict(status="unresolved", sides=sides)])
    else:
        value = next(iter(values.values()))[0]["value"]
        result.update(status="answered", answer=answer_style.format(value),
                      message=None, citations=citations)
    return result
