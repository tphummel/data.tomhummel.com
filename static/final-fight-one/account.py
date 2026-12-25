#!/usr/bin/env python3
"""Account for every byte of the save and write data/coverage.json.

Offsets are within one 256-byte copy, after the 8-byte units are put back in order.
"""
import json, sys
from pathlib import Path

from decode import COPY, reorder

HERE = Path(__file__).parent
KINDS = {"progress": "Progress and settings, decoded in this report", "check": "Marker, checksum and counter",
         "copy": "Backup of a value above", "zero": "Zero, no use found",
         "filler": "Filler (0xE5), never used by the game"}
SPANS = [
    (0x00, 2, "check", "Write counter"), (0x02, 2, "progress", "Opponents defeated"),
    (0x04, 0x50, "progress", "Ranking table"), (0x54, 0x0F, "progress", "Options"),
    (0x63, 8, "progress", "Last game: score"), (0x6B, 4, "progress", "Last game: stage, continues, character, lives"),
    (0x6F, 1, "zero", "Unused"), (0x70, 4, "copy", "Opponents defeated, backup"),
    (0x74, 0x88, "filler", "Filler"), (0xFC, 2, "check", "Marker"), (0xFE, 2, "check", "Checksum"),
]


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/final-fight-one.sav"
    image = reorder(path.read_bytes())
    assert [s[0] for s in SPANS[1:]] == [a + n for a, n, _, _ in SPANS[:-1]] and sum(s[1] for s in SPANS) == COPY
    assert all(set(image[c + a:c + a + n]) <= {0xE5 if k == "filler" else 0}
               for c in (0, COPY) for a, n, k, _ in SPANS if k in ("filler", "zero"))
    totals = dict.fromkeys(KINDS, 0)
    for _, n, kind, _ in SPANS:
        totals[kind] += 2 * n
    out = {"kinds": KINDS, "totals": totals,
           "regions": [{"offset": f"0x{a:02X}", "name": name, "kind": k, "bytes": n} for a, n, k, name in SPANS],
           "differs": [f"0x{i:02X}" for i in range(COPY) if image[i] != image[COPY + i]]}
    (HERE / "data/coverage.json").write_text(json.dumps(out, indent=1) + "\n")
    print(totals)


if __name__ == "__main__":
    main()
