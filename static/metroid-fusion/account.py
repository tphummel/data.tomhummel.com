#!/usr/bin/env python3
"""Account for every byte of the save and write data/coverage.json.

Usage: uv run account.py [input/fusion.sav]

Offsets follow the save routines in the decompilation.
"""
import json, sys
from pathlib import Path

from decode import FIRST, SIZE

HERE = Path(__file__).parent
KINDS = {"progress": "Progress, decoded in this report",
         "check": "Text markers and checksums",
         "copy": "Identical second copy of the above",
         "state": "Named, but not progress (camera, pose, animation, sound)",
         "unknown": "Not identified"}


def tally(data, regions, copies):
    """regions: (start, length, kind, name). copies: (start, original start, length)."""
    kind, name = ["unknown"] * len(data), ["Not identified"] * len(data)
    taken = [False] * len(data)
    for start, length, k, n in regions:
        for i in range(start, start + length):
            assert not taken[i], (hex(i), n)
            taken[i], kind[i], name[i] = True, k, n
    for start, original, length in copies:
        for i in range(length):
            at, src = start + i, original + i
            kind[at] = "copy" if data[at] == data[src] else kind[src]
            name[at] = "Second copies" if data[at] == data[src] else name[src]
    totals, rows = dict.fromkeys(KINDS, 0), {}
    for i, value in enumerate(data):
        if value not in (0, 0xFF):
            totals[kind[i]] += 1
            key = (name[i], kind[i])
            rows[key] = rows.get(key, 0) + 1
    return {"kinds": KINDS, "totals": totals,
            "regions": [{"name": n, "kind": k, "bytes": b}
                        for (n, k), b in sorted(rows.items(), key=lambda r: (list(KINDS).index(r[0][1]), -r[1]))]}


def file_regions(base, letter):
    P, C, S = "progress", "check", "state"
    spans = [
        (0x00, 0x10, C, "text marker"), (0x10, 0x8, C, "checksum"), (0x18, 0x2, P, "cleared and intro seen"),
        (0x1C, 0x1, S, "file in use"), (0x1D, 0x2, P, "area and room"), (0x1F, 0x1, S, "last door"),
        (0x20, 0x2, P, "abilities and story step"), (0x22, 0xA, S, "conversations, cutscenes and sounds"),
        (0x2C, 0x14, S, "camera"), (0x40, 0x10, S, "background scroll"), (0x50, 0x10, P, "block and tank counts"),
        (0x60, 0x64, S, "Samus pose, graphics and effects"), (0xC4, 0x10, P, "equipment"),
        (0xD4, 0x4, S, "timers"), (0xD8, 0xC, P, "station changes"), (0xE4, 0x4, P, "clock"),
        (0xE8, 0x8, S, "music"), (0xF0, 0x8, C, "end marker"),
        (0x300, 0x380, P, "visited map squares"), (0x680, 0x900, P, "blocks broken for good"),
        (0xF80, 0x280, P, "collected tanks"),
    ]
    return [(base + at, length, kind, f"File {letter}: {name}") for at, length, kind, name in spans]


def regions():
    out = [(0x00, 0x8, "check", "Header: checksum"), (0x08, 0x2, "check", "Header: marker"),
           (0x0A, 0x2, "state", "Header: settings"), (0x0C, 0x14, "check", "Header: version text")]
    for n, letter in enumerate("ABC"):
        out += file_regions(FIRST + 2 * n * SIZE, letter)
    # The last file used: marker, counter, checksums, text, value, text.
    out += [(0x7000, 0x1, "check", "Last file used: marker"), (0x7001, 0x1, "state", "Last file used: write counter"),
            (0x7002, 0x14, "check", "Last file used: checksum and text"),
            (0x7016, 0x1, "progress", "Last file used"), (0x7017, 0x29, "check", "Last file used: end text"),
            (0x7FE0, 0x10, "check", "Memory test text")]
    return out


COPIES = [(0x80, 0x00, 0x20), (0x7100, 0x00, 0x20)] + [(FIRST + (2 * n + 1) * SIZE, FIRST + 2 * n * SIZE, SIZE)
                                                       for n in range(3)]


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/fusion.sav"
    out = tally(path.read_bytes(), regions(), COPIES)
    (HERE / "data/coverage.json").write_text(json.dumps(out, indent=1) + "\n")
    print(out["totals"])
    for r in out["regions"]:
        if r["kind"] == "unknown":
            print("unknown:", r)


if __name__ == "__main__":
    main()
