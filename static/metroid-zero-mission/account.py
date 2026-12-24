#!/usr/bin/env python3
"""Account for every byte of the save and write data/coverage.json.

Usage: uv run account.py [input/zero-mission.sav]

Names and offsets follow struct Sram and struct SaveFile in the decompilation.
"""
import json, sys
from pathlib import Path

from decode import BASE, SIZE, WORLD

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
    w = WORLD
    spans = [
        (0x00, 0x10, C, "text marker"), (0x10, 0x8, C, "checksum"), (0x18, 0x3, P, "cleared, intro, language"),
        (0x1C, 0x1, S, "has been saved"), (0x1D, 0x2, P, "area and room"), (0x1F, 0x1, S, "last door"),
        (0x20, 0x2, P, "map position"), (0x24, 0x18, S, "camera and background scroll"),
        (0x3C, 0x1, P, "difficulty"), (0x3D, 0x1, S, "which mother ship door"), (0x3E, 0x1, P, "time attack file"),
        (0x3F, 0x10, P, "block and item counts"), (0x4F, 0x10, C, "text marker"),
        (0x60, 0x13C, S, "Samus pose, weapons and effects"), (0x19C, 0x14, P, "equipment"),
        (0x1B0, 0x4C, S, "hazard and timer state"), (0x1FC, 0x48, P, "clock, best and boss times"),
        (0x244, 0x8, S, "music"), (0x24C, 0x4, S, "cutscene flags"), (0x250, 0x10, C, "text marker"),
        (w, 0x400, P, "visited map squares"), (w + 0x400, 0x800, P, "blocks broken for good"),
        (w + 0xC00, 0x200, P, "collected items"), (w + 0xE00, 0x100, P, "hatches"), (w + 0xF00, 0x20, P, "story flags"),
    ]
    return [(base + at, length, kind, f"File {letter}: {name}") for at, length, kind, name in spans]


def regions():
    out = [(0x00, 0x8, "check", "Shared options: checksum"), (0x08, 0x2, "check", "Shared options: marker"),
           (0x0A, 0x2, "state", "Shared options: write counter"),
           (0x0C, 0x3, "progress", "Shared options: gallery and difficulties cleared"),
           (0x0F, 0x5, "check", "Shared options: region and marker"),
           (0x14, 0x8, "progress", "Shared options: Fusion link and time attack"),
           (0x1C, 0x14, "check", "Shared options: version text")]
    for n, letter in enumerate("ABC"):
        out += file_regions(BASE["main"] + n * SIZE, letter)
    # Small records: marker, counter, checksums, text, value, text.
    for at, name in ((0x6D80, "last file used"), (0x6DC0, "language"), (0x6E40, "sound mode")):
        out += [(at, 0x1, "check", f"Setting, {name}: marker"), (at + 1, 0x1, "state", f"Setting, {name}: write counter"),
                (at + 2, 0x14, "check", f"Setting, {name}: checksum and text"),
                (at + 0x16, 0x1, "progress", f"Setting: {name}"), (at + 0x17, 0x29, "check", f"Setting, {name}: end text")]
    out += [(0x7F70, 0x10, "state", "Debug menu block"), (0x7F80, 0x10, "check", "Memory test text")]
    return out


COPIES = [(0x40, 0x00, 0x40), (BASE["backup"], BASE["main"], 3 * SIZE), (0x6D40, 0x00, 0x40), (0x6E00, 0x6DC0, 0x40)]


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/zero-mission.sav"
    out = tally(path.read_bytes(), regions(), COPIES)
    (HERE / "data/coverage.json").write_text(json.dumps(out, indent=1) + "\n")
    print(out["totals"])
    for r in out["regions"]:
        if r["kind"] == "unknown":
            print("unknown:", r)


if __name__ == "__main__":
    main()
