#!/usr/bin/env python3
"""Account for every byte of the save and write data/coverage.json.

Usage: uv run account.py [input/mario-luigi.sav]

Offsets are into the save with each 8-byte block put the right way round.
"""
import json, sys
from pathlib import Path

from decode import HEADER, SLOT, flip

HERE = Path(__file__).parent
KINDS = {"progress": "Progress, decoded in this report",
         "check": "Markers and checksums",
         "state": "Named, but not progress (positions, menu copies)",
         "unnamed": "Story flags and script variables with no known name",
         "unknown": "Not identified",
         "other": "Another file, not covered by this report"}


def brother(base, who):
    P, U = "progress", "unknown"
    spans = [(0x00, 4, U, "unidentified word"), (0x04, 3, P, "experience"), (0x07, 3, P, "ability bits"),
             (0x0A, 4, U, "unidentified"), (0x0E, 0x1C, P, "stats"), (0x30, 4, P, "level and gear"),
             (0x34, 4, "state", "copied gear effects"), (0x38, 4, U, "unidentified")]
    return [(base + at, length, kind, f"{who}: {name}") for at, length, kind, name in spans]


def slot_regions(base, number):
    P, S, C = "progress", "state", "check"
    data = base + 4
    state = data + 0x1C
    out = [(base, 4, C, "slot number, checksum, marker"), (data, 4, S, "who leads, and field state"),
           (data + 4, 24, S, "where each brother stands")]
    out += brother(state, "Mario") + brother(state + 0x3C, "Luigi")
    out += [(state + at, length, kind, name) for at, length, kind, name in [
        (0x78, 16, S, "status shown on the file screen"), (0x88, 2, P, "coins"), (0x8A, 32, P, "items"),
        (0xAA, 8, P, "beans"), (0xB2, 8, P, "key items"), (0xBA, 56, P, "badge counts"),
        (0xF2, 56, P, "pants counts"), (0x12A, 16, P, "accessory counts"), (0x13A, 56, P, "badges in order got"),
        (0x172, 56, P, "pants in order got"), (0x1AA, 16, P, "accessories in order got")]]
    flags = data + 0x1D8
    out += [(flags, 0x12C, "unnamed", "story flags"), (flags + 0x12C, 0x100, P, "room object flags"),
            (flags + 0x22C, 0x26C - 0x22C, "unnamed", "story flags"), (flags + 0x26C, 59, P, "block and bean flags"),
            (flags + 0x26C + 59, 0x36C - 0x26C - 59, "unnamed", "story flags"),
            (data + 0x544, 0x1A8, "unnamed", "script variables"), (data + 0x6EC, 4, P, "play time"),
            (base + 0x6F4, 4, C, "slot end padding")]
    return [(a, n, k, f"File {number}: {name}") for a, n, k, name in out]


def regions():
    out = [(0, 6, "check", "Game marker"), (6, 2, "progress", "Which files exist"),
           (8, 1, "progress", "Options"), (9, 6, "unknown", "Header, unused"), (15, 1, "check", "Options checksum")]
    out += slot_regions(HEADER, 1)
    out += [(HEADER + n * SLOT, SLOT, "other", f"File {n + 1}") for n in (1, 2)]
    out += [(0x1FF8, 6, "progress", "Mario Bros. record"), (0x1FFE, 1, "unknown", "Mario Bros. record, unused"),
            (0x1FFF, 1, "check", "Mario Bros. record checksum")]
    return out


def tally(data, spans):
    kind, name = ["unknown"] * len(data), ["Outside every structure"] * len(data)
    for start, length, k, n in spans:
        for i in range(start, start + length):
            assert name[i] == "Outside every structure", (hex(i), n)
            kind[i], name[i] = k, n
    totals, rows = dict.fromkeys(KINDS, 0), {}
    for i, value in enumerate(data):
        if value not in (0, 0xFF):
            totals[kind[i]] += 1
            rows[name[i], kind[i]] = rows.get((name[i], kind[i]), 0) + 1
    return {"kinds": KINDS, "totals": totals,
            "regions": [{"name": n, "kind": k, "bytes": b}
                        for (n, k), b in sorted(rows.items(), key=lambda r: (list(KINDS).index(r[0][1]), -r[1]))]}


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/mario-luigi.sav"
    out = tally(flip(path.read_bytes()), regions())
    (HERE / "data/coverage.json").write_text(json.dumps(out, indent=1) + "\n")
    print(out["totals"])
    for r in out["regions"]:
        if r["kind"] == "unknown":
            print("unknown:", r)


if __name__ == "__main__":
    main()
