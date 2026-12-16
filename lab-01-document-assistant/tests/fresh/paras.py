#!/usr/bin/env python3
"""Corpus-only helper for fresh-set question writers and auditors: lists the paragraphs of the excerpt."""
import re, sys
HEADINGS = ["STORY OF THE DOOR", "SEARCH FOR MR. HYDE", "DR. JEKYLL WAS QUITE AT EASE",
            "THE CAREW MURDER CASE", "INCIDENT OF THE LETTER"]
text = open("corpus/pg43-chapters-1-5.txt", encoding="utf-8").read()
lines = text.split("\n")
total = len(lines)
while total and lines[total - 1] == "":
    total -= 1
lines = lines[:total]
heads = [i for i, l in enumerate(lines) if l in HEADINGS]
def chapter_paragraphs(hi):
    end = next((i for i in range(hi + 1, total) if lines[i] in HEADINGS), total)
    paras, start = [], None
    for i in range(hi + 1, end):
        if lines[i].strip():
            if start is None:
                start = i + 1
        elif start is not None:
            paras.append((start, i)); start = None
    if start is not None:
        paras.append((start, end))
    return paras
allp = []
for ch, hi in enumerate(heads, 1):
    for n, (a, b) in enumerate(chapter_paragraphs(hi), 1):
        allp.append((ch, n, a, b, "\n".join(lines[a - 1:b])))
args = sys.argv[1:]
if args and args[0] == "eligible":
    ch, lo, hi = int(args[1]), int(args[2]), int(args[3])
    excluded = set()
    try:
        for line in open("EXCLUDE.txt", encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#"):
                c, n = line.split()
                excluded.add((int(c), int(n)))
    except FileNotFoundError:
        pass
    for c, n, a, b, t in allp:
        w = len(t.split())
        if c == ch and lo <= n <= hi and (c, n) not in excluded and w >= 20:
            print("CH%d P%d lines %d-%d words %d" % (c, n, a, b, w))
elif args and args[0] == "search":
    words = [w.lower() for w in args[1:]]
    for ch, n, a, b, t in allp:
        tl = t.lower()
        if all(w in tl for w in words):
            i = tl.index(words[0]) if words else 0
            print("CH%d P%d lines %d-%d: ...%s..." % (ch, n, a, b, " ".join(t[max(0, i - 60):i + 100].split())))
elif args:
    ch = int(args[0]); only = int(args[1]) if len(args) > 1 else None
    for c, n, a, b, t in allp:
        if c == ch and (only is None or n == only):
            print("CH%d P%d lines %d-%d words %d:\n%s\n" % (c, n, a, b, len(t.split()), t))
else:
    print(__doc__)
