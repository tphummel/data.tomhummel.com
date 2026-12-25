#!/usr/bin/env python3
"""Account for every byte of the save and write data/coverage.json.

Usage: uv run account.py [SAVE.sav]
"""
import json
import sys
from pathlib import Path

import decode

HERE = Path(__file__).parent
KINDS = {"progress": "Progress and records, decoded in this report",
         "check": "Checksums, written flags and the game's name",
         "default": "Text or values the game copies from its ROM, unchanged",
         "ignored": "Written when the game saves, ignored or zeroed when it loads",
         "unused": "Cleared or never written by the game",
         "unknown": "Read back by the game, meaning not established"}


def regions():
    """(start, length, kind, name), covering all 8 KiB with no overlaps."""
    out = [(0x000, 0x100, "unused", "Before the first file")]
    for n, name in enumerate(decode.FILES):
        at = 0x100 + 0x40 * n
        out += [(at, 2, "progress", f"{name}: level and hard mode"), (at + 2, 4, "ignored", f"{name}: score and coins"),
                (at + 6, 3, "progress", f"{name}: lives, clear state, furthest hard level"),
                (at + 9, 8, "ignored", f"{name}: screen, vine room bytes, size, fire"),
                (at + 0x11, 4, "progress", f"{name}: cleared levels"),
                (at + 0x15, 3, "progress" if n == 3 else "default", f"{name}: Super Players high score"),
                (at + 0x18, 3, "check", f"{name}: written flag and checksum"), (at + 0x1B, 0x25, "unused", f"{name}: padding")]
    out += [(0x200, 0xAA, "progress", "Ranking: names, scores, levels, hard mode"),
            (0x2AA, 3, "check", "Ranking: written flag and checksum"),
            (0x2AD, 0xC0, "progress", "Challenge: scores, red coins, medals"),
            (0x36D, 3, "check", "Challenge: written flag and checksum"),
            (0x370, 7, "progress", "Challenge levels open and total score"), (0x377, 4, "unused", "Unlocks: unused"),
            (0x37B, 9, "progress", "Modes open and album pictures"), (0x384, 56, "progress", "Calendar dates"),
            (0x3BC, 2, "unused", "Unlocks: unused"), (0x3BE, 1, "check", "Unlocks: written flag"),
            (0x3BF, 1, "progress", "Title screen picture"), (0x3C0, 2, "check", "Unlocks: checksum"),
            (0x3C2, 0x30, "unused", "Link error log, empty"),
            (0x3F2, 0x10, "unknown", "You vs. Boo: player position at each record"),
            (0x402, 0x20, "progress", "You vs. Boo: best times and Boo colours"),
            (0x422, 3, "check", "You vs. Boo: written flag and checksum")]
    for i in range(decode.CAPTION_COUNT):
        out.append((decode.CAPTIONS + 108 * i, 108, "progress" if i == 34 else "default", f"Caption {i}"))
    out += [(0x16B5, 1, "check", "Captions: written flag"), (0x16B6, 1, "unused", "After the captions"),
            (0x16B7, 14, "progress", "Calendar marks"), (0x16C5, 5, "check", "The text XAHYE"),
            (0x16CA, 0x2000 - 0x16CA, "unused", "Never written")]
    return out


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/smbdx.sav"
    data = path.read_bytes()
    spans = sorted(regions())
    at = 0
    for start, length, _, name in spans:
        assert start == at, f"gap or overlap before {name}: {at:#x} to {start:#x}"
        at += length
    assert at == decode.SIZE
    rows = [{"offset": s, "length": n, "kind": k, "name": name,
             "non_blank": sum(b not in (0, 0xFF) for b in data[s:s + n])} for s, n, k, name in spans]
    totals = {k: {"bytes": sum(r["length"] for r in rows if r["kind"] == k),
                  "non_blank": sum(r["non_blank"] for r in rows if r["kind"] == k)} for k in KINDS}
    (HERE / "data/coverage.json").write_text(json.dumps({"kinds": KINDS, "totals": totals, "regions": rows},
                                                        indent=1) + "\n")
    for k, v in totals.items():
        print(f"{k:9} {v['bytes']:5} bytes, {v['non_blank']:5} non-blank")


if __name__ == "__main__":
    main()
