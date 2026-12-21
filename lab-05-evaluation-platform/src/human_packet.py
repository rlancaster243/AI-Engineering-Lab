#!/usr/bin/env python3
"""Lab 05 WP-4: generate the human review packet from the frozen Layer B packet. Stdlib only.

  python3 -B human_packet.py [--frozen-root DIR] [--out FILE]   (no --out: print to stdout)

Lists the 19 items with question, claim, and passage. It shows no agent label and no
label word, and it leaves an empty 'Human label:' field per item. Deterministic.
"""
import argparse
import sys

import calibration as cal
import evidence as ev

HEADER = """[register: ste-core]
# Lab 05 WP-4: human review packet for Russell (Layer B, 19 items)

Status: OPEN. No human has reviewed these items. The builder leaves every field below empty and does not fill it. This file is generated from the frozen `layer-b-packet.md` (sha256 `%s`) by `src/human_packet.py`. It shows no agent label.

How to review: for each item, read the claim and the passage. Judge whether the passage states or directly implies every part of the claim, without outside knowledge. Write your label and a one-line reason in the fields under the item. The label is one of two words in upper case: SUPPORTED or UNSUPPORTED. Write your name once in the reviewer field. Only a label that a named human reviewer wrote counts as a human-reviewed label. A returned file is one line per item (`I0NN LABEL reason`) under a `Reviewer: <name>` line. The exact format, the file path, and the register step are in `docs/engineering/wp4-human-label-format.md`.

Reviewer name:
"""


def render(packet_text, packet_sha):
    out = [HEADER % packet_sha]
    for iid, q, c, p in cal.parse_packet(packet_text):
        out.append("## %s\n\n**Question** %s\n\n**Claim** %s\n\n**Passage**\n\n%s\n\nHuman label:\n\nReason:\n" % (iid, q, c, p))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate the human review packet")
    ap.add_argument("--frozen-root", default=ev.DEFAULT_ROOT)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    e = ev.Evidence(a.frozen_root)
    text = render(e.read(cal.PACKET).decode("utf-8"), e.sha_of(cal.PACKET))
    if a.out:
        with open(a.out, "wb") as f:
            f.write(text.encode("utf-8"))
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
