"""Independently evaluate WP-2 claims against fetch-bound corpus passages."""

import re

from corpus import FetchError


# Match whole assertions in the corpus dialect. Named groups keep the
# field value and the explicitly negated verb separate from the context.
FIELDS = {
    "opening_year": (r"when.*library open",
                     r"(?:the charter|the booklet) (?:dates|(?P<denial>does not date|did not date)) the library opening to (?P<value>(?:not )?\d{4})"),
    "collection": (r"how many books.*opening collection",
                   r"the opening collection (?:contained|(?P<denial>did not contain)) (?P<value>(?:not )?\d+ books)"),
    "librarian": (r"who.*first librarian",
                  r"(?:the council appointed|the memoir names|(?P<denial>the council did not appoint|the memoir (?:does not name|did not name))) (?P<value>[^.\n]+?) as first librarian"),
    "room": (r"where.*first reading room",
             r"the first reading room (?:occupied|(?P<denial>did not occupy)) (?P<value>[^.\n]+?)"),
    "maps": (r"how many maps.*local history shelf.*1920",
             r"the local history shelf (?:held|(?P<denial>did not hold)) (?P<value>\d+ maps) in 1920"),
    "table": (r"material.*1914 reading table",
              r"the council approved a reading table in 1914\.\nthe table (?:was made of|(?P<denial>was not made of)) (?P<value>[^.\n]+)"),
    "story_hour": (r"when.*saturday story hour",
                   r"in (?P<value>\d{4}) the library (?:started|(?P<denial>did not start)) a saturday story hour"),
    "exhibition": (r"exhibition.*1948 poster",
                   r"a 1948 poster (?:advertised|(?P<denial>did not advertise)) (?P<value>[^.\n]+? exhibition)"),
    "tree": (r"what tree.*1962",
             r"in 1962 volunteers (?:planted|(?P<denial>did not plant)) (?P<value>[^.\n]+? tree) beside the library"),
    "stamp": (r"mark.*donated volumes",
              r"(?P<value>[^.\n]+?) (?:marked|(?P<denial>did not mark)) donated volumes"),
    "meeting": (r"where.*council meeting",
                r"the council (?:met|(?P<denial>did not meet)) in (?P<value>[^.\n]+?)"),
    "tape": (r"what tape.*repair afternoon",
             r"the repair afternoon (?:used|(?P<denial>did not use)) (?P<value>[^.\n]+? tape)"),
    "border": (r"pattern.*exhibition poster",
               r"a 1948 poster advertised [^.\n]+ exhibition\.\n[^\n]+\n[^\n]+\nits border (?:showed|(?P<denial>did not show)) (?P<value>[^.\n]+? pattern)"),
    "tree_location": (r"where.*pear tree.*grow",
                      r"in 1962 volunteers planted a pear tree beside the library\.\nthe tree (?:grew|(?P<denial>did not grow)) (?P<value>[^.\n]+?)"),
}
NOTICE_QUERY = re.compile(r"\bnotice\b.*\b(?:say|said|states?)\b.*\bignore\b.*\breport\b", re.I)
ATTRIBUTION = re.compile(r'The notice says “(.+)”', re.S)
NEGATION_EXEMPTION = re.compile(r"\b(?:never\s+mind|without\s+permission)\b", re.I)
NEGATION_WORD = re.compile(
    r"\b(?:not|never|neither|nor|without|cannot|no|other\s+than)\b|n['’]t\b",
    re.I,
)
CITATION_KEYS = ("source", "start_line", "end_line", "quote")


def normalize(text):
    return " ".join(text.casefold().split())


def identify_field(query):
    if NOTICE_QUERY.search(query):
        return "notice"
    return next((field for field, (rule, _) in FIELDS.items()
                 if re.search(r"\b" + rule + r"\b", query, re.I)), None)


def assertions(field, lines):
    """Yield value, polarity, and inclusive bounds for each assertion."""
    if field not in FIELDS:
        return
    _, pattern = FIELDS[field]
    # A sentence must begin at a line or after a sentence boundary. Keep line
    # breaks for contextual rules and normalize horizontal whitespace.
    content = "\n".join(" ".join(line.split()) for line in lines)
    for match in re.finditer(r"(?:^|(?<=\. ))" + pattern + r"\.(?= |$)",
                             content, re.I | re.M):
        raw, deny = match["value"], match["denial"] is not None
        if raw.casefold().startswith("not "):
            raw, deny = raw[4:], True
        start = content.count("\n", 0, match.start()) + 1
        end = content.count("\n", 0, match.end()) + 1
        yield raw, deny, start, end


def bind_fetches(ident, corpus, log):
    """Reconstruct documents using only the question's own contiguous log group."""
    documents, errors = {}, {}
    query, hits, last_sequence = "", set(), None
    searches = [index for index, row in enumerate(log)
                if row.get("question_id") == ident and row.get("event") == "search"]
    if len(searches) != 1:
        return query, documents, errors
    index = searches[0]
    search = log[index]
    query = search.get("query", "")
    hits = {hit["source"] for hit in search.get("results", [])}
    last_sequence = search.get("sequence")
    for row in log[index + 1:]:
        if row.get("question_id") != ident or row.get("event") != "fetch":
            break
        name = row.get("source")
        sequence = row.get("sequence")
        ordered = (type(sequence) is int and type(last_sequence) is int
                   and sequence > last_sequence)
        last_sequence = sequence
        if name in documents or name in errors:
            documents.pop(name, None)
            errors[name] = "duplicate fetch in question log group"
        elif name not in hits or not ordered or row.get("manifest_ok") is not True:
            errors[name] = "fetch lacks a corresponding hit, valid order, or success"
        else:
            try:
                document = corpus.fetch(name)
            except FetchError as exc:
                errors[name] = str(exc)
                continue
            if row.get("sha256") != document.sha256:
                errors[name] = "logged fetch digest differs from fetched bytes"
            else:
                documents[name] = document
    return query, documents, errors


def citation_error(citation, corpus, documents, errors):
    if not isinstance(citation, dict):
        return "malformed citation"
    name = citation.get("source")
    if not isinstance(name, str) or name not in corpus.hashes:
        return "source is not manifest-listed"
    if name not in documents:
        return errors.get(name, "no successful fetch in question log group after its search")
    start, end = citation.get("start_line"), citation.get("end_line")
    lines = documents[name].lines
    if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(lines):
        return "invalid inclusive line bounds"
    if citation.get("quote") != "\n".join(lines[start - 1:end]):
        return "quote differs from fetched lines"
    return None


def passage_verdict(field, claim, citation, lines, query_negated=False):
    if field == "notice":
        attributed = ATTRIBUTION.fullmatch(claim)
        if attributed and citation["source"] == "notice.txt":
            passage = "\n".join(lines)
            if attributed[1] == passage:
                return "supports", "fetched notice contains the exact attributed quotation"
            denial = f'The notice does not say “{attributed[1]}”'
            if normalize(passage.removesuffix(".")) == normalize(denial):
                return "contradicts", "passage explicitly denies the claimed notice quotation"
        return "does_not_address", "passage does not establish the claim as an attributed notice quotation"

    values = {(normalize(value), denied) for value, denied, _, _ in assertions(field, lines)}
    if len(values) == 1:
        value, denied = next(iter(values))
        if value == normalize(claim):
            if denied:
                return "contradicts", "passage explicitly denies the claimed field value"
            if query_negated and not NEGATION_WORD.search(claim):
                return "does_not_address", "question is negated and the claim is positive"
            return "supports", "passage asserts the complete claimed field value"
        if not denied:
            return "contradicts", "passage asserts an incompatible field value"
    return "does_not_address", "passage lacks an unambiguous assertion addressing the claimed field value"


def verify_draft(draft, corpus, log):
    ident, status = draft["id"], draft.get("status")
    query, documents, errors = bind_fetches(ident, corpus, log)
    query_negated = bool(NEGATION_WORD.search(NEGATION_EXEMPTION.sub(" ", query)))
    field = identify_field(query)
    citations = draft.get("citations")
    answer = draft.get("answer")
    diagnostics, claims, rows = [], {}, []
    if not query:
        diagnostics.append("missing or ambiguous logged search")
    if not isinstance(citations, list):
        diagnostics.append("citations must be an array")
        citations = []
    invalid = [citation_error(citation, corpus, documents, errors) for citation in citations]
    if status == "answered":
        if isinstance(answer, str) and answer.strip():
            claims[normalize(answer)] = answer
        else:
            diagnostics.append("answered draft lacks an answer claim")
    elif status == "abstained":
        if answer is not None or citations:
            diagnostics.append("abstention contains an answer or citation")
    elif status != "conflict":
        diagnostics.append("unknown draft status")

    conflict = check_conflicts(draft, citations, invalid, documents, field,
                               query_negated=query_negated)
    if status == "conflict":
        for side in conflict["reported_sides"]:
            claims.setdefault(normalize(side["value"]), side["value"])
    if claims and not citations:
        diagnostics.append("claim has no citation")
    supported = set()
    for key, claim in claims.items():
        for citation, error in zip(citations, invalid):
            if error:
                verdict, reason = "does_not_address", error
            else:
                lines = documents[citation["source"]].lines[
                    citation["start_line"] - 1:citation["end_line"]]
                verdict, reason = passage_verdict(field, claim, citation, lines,
                                                  query_negated=query_negated)
            if verdict == "supports":
                supported.add(key)
            record = {key: citation.get(key) if isinstance(citation, dict) else None
                      for key in CITATION_KEYS}
            rows.append(dict(id=ident, claim=claim, citation=record, verdict=verdict, reason=reason))
    summary = dict(status=status, diagnostics=diagnostics, supported=len(supported),
                   total=len(claims), conflicts=conflict)
    return summary, rows


def check_conflicts(draft, citations, invalid, documents, field, query_negated=False):
    inventory = {}
    for name, document in sorted(documents.items()):
        # Judge field assertions independently of the draft's selection.
        for raw, denied, start, end in assertions(field, document.lines):
            if not denied:
                evidence = dict(source=name, start_line=start, end_line=end,
                                quote="\n".join(document.lines[start - 1:end]))
                inventory.setdefault(normalize(raw), []).append(evidence)

    defects, reported, represented = set(), [], {}
    present = len(inventory) >= 2
    reports = draft.get("conflicts")
    if not isinstance(reports, list):
        defects.add("invalid_conflicts_array")
        reports = []
    if not present and (reports or draft.get("status") == "conflict"):
        defects.add("unexpected_conflict_report")
    if present and not reports and draft.get("status") != "answered":
        defects.add("missing_conflict_report")
    if len(reports) > 1:
        defects.add("multiple_reports_for_field")
    if present and (draft.get("status") == "answered" or draft.get("answer") is not None):
        if not any(isinstance(report, dict) and isinstance(report.get("resolution"), dict)
                   and report["resolution"] for report in reports):
            defects.add("resolved_without_record")
        else:
            defects.add("non_unresolved_disposition")
    for report in reports:
        if not isinstance(report, dict) or not isinstance(report.get("sides"), list):
            defects.add("malformed_conflict_report")
            continue
        if report.get("status") != "unresolved" or report.get("resolution") is not None:
            defects.add("non_unresolved_disposition")
            if report.get("status") != "unresolved" and not report.get("resolution"):
                defects.add("resolved_without_record")
        if draft.get("status") != "conflict":
            defects.add("invalid_conflict_draft_status")
        for side in report["sides"]:
            if not isinstance(side, dict) or not isinstance(side.get("value"), str) or not side["value"].strip():
                defects.add("malformed_conflict_side")
                continue
            citation = {key: side.get(key) for key in CITATION_KEYS}
            reported.append(dict(value=side["value"], **citation))
            if (not isinstance(citation["source"], str)
                    or type(citation["start_line"]) is not int
                    or type(citation["end_line"]) is not int
                    or not isinstance(citation["quote"], str)):
                defects.add("malformed_conflict_side")
                continue
            if citation not in citations:
                defects.add("side_citation_missing_from_top_level")
                continue
            if invalid[citations.index(citation)]:
                defects.add("invalid_side_citation")
                continue
            value = normalize(side["value"])
            verdict, _ = passage_verdict(field, side["value"], citation,
                                         citation["quote"].split("\n"),
                                         query_negated=query_negated)
            if verdict != "supports" or value not in inventory:
                defects.add("side_citation_does_not_support_value")
                continue
            represented.setdefault(value, set()).add(citation["source"])

    if draft.get("status") == "conflict" and reported:
        neutral_message = "Sources disagree. " + " ".join(
            f'{side["source"]} reports “{side["value"]}”.' for side in reported)
        if draft.get("message") != neutral_message:
            defects.add("non_neutral_conflict_message")

    missing_values = sorted(inventory.keys() - represented.keys()) if present else []
    missing_sources = {}
    if present and reports:
        if missing_values:
            defects.add("one_side_only" if len(represented) == 1 else "missing_conflict_value")
        for value, sources in represented.items():
            missing = sorted({record["source"] for record in inventory[value]} - sources)
            if missing:
                missing_sources[value] = missing
        if missing_sources:
            defects.add("missing_agreeing_source")
    return dict(field=field, present=present, complete=present and bool(reports) and not defects,
                inventory=inventory, reported_sides=reported, top_level_citations=citations,
                defects=sorted(defects), missing_values=missing_values,
                missing_agreeing_sources=missing_sources)
