"""Rank single-line snippets from the manifest-listed local corpus."""

import re

from corpus import source_lines


STOP_WORDS = frozenset("""
a an and are as at be by did do does for from had has have how in is it its
of on or s that the this to was were what when where which who with
""".split())


def content_words(text):
    return set(re.findall(r"[^\W_]+", text.lower())) - STOP_WORDS


class FakeSearch:
    def __init__(self, corpus):
        self.lines = {
            name: source_lines(corpus.read(name))
            for name in sorted(corpus.hashes)
        }

    def search(self, query):
        words = content_words(query)
        hits = []
        for name, lines in self.lines.items():
            for number, line in enumerate(lines, 1):
                score = len(words & content_words(line))
                if score:
                    hits.append(dict(source=name, start_line=number, end_line=number,
                                     score=score, text=line))
        hits.sort(key=lambda hit: (-hit["score"], hit["source"], hit["start_line"]))
        return hits[:10]
