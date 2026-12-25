#!/usr/bin/env python3
"""Account for every byte of the save and write data/coverage.json.

Usage: uv run account.py [input/sma3.sav]

Offsets are in memory order (each 8-byte block of the dump reversed).
"""
import json, sys
from pathlib import Path

from decode import FILES, FILE_BACKUP, FILE_SIZE, GLOBAL, GLOBAL_BACKUP, HEADER, unscramble

HERE = Path(__file__).parent
KINDS = {"progress": "Progress, decoded in this report",
         "check": "Text markers and checksums",
         "copy": "Identical second copy of the above",
         "state": "Named, but not progress",
         "unknown": "Not identified"}
P, C, S = "progress", "check", "state"
# (offset, length, kind, name) within a file record, from 0x03006278.
FILE_SPANS = [
    (0x00, 4, C, "text marker"), (0x04, 2, C, "checksum"), (0x06, 4, P, "lives and coins"),
    (0x0A, 2, P, "control setting"), (0x0C, 2, P, "tutorial messages seen"), (0x0E, 2, P, "number of eggs carried"),
    (0x10, 2, P, "last level entered"), (0x12, 0x1B, P, "inventory"), (0x2E, 0x90, P, "level scores and flags"),
    (0xC4, 4, P, "map cursor"), (0xC8, 0x0C, P, "carried eggs"), (0xD4, 2, P, "death count"),
    (0xD6, 2, S, "cursor of the last level entered"), (0xD8, 2, P, "file started and perfect cutscene"),
    (0xDA, 0x16, S, "unused end of the record"),
]
GLOBAL_SPANS = [
    (0x00, 8, C, "text marker"), (0x08, 2, C, "checksum"), (0x0A, 2, S, "padding"),
    (0x0C, 5, P, "Mario Bros. records"), (0x11, 1, S, "front-end flags"), (0x12, 1, P, "last file played"),
    (0x13, 1, S, "unnamed"), (0x14, 4, P, "best 100% records"),
]
RECORD = {P: "copy"}


def regions():
    out = []
    for at in HEADER:
        out += [(at, 2, C, "Header: marker"), (at + 2, 4, S, "Header: where each record is stored"),
                (at + 6, 2, C, "Header: checksum")]
    out += [(GLOBAL + o, n, k, f"Shared: {name}") for o, n, k, name in GLOBAL_SPANS]
    for base, letter in zip(FILES, "ABC"):
        out += [(base + o, n, k, f"File {letter}: {name}") for o, n, k, name in FILE_SPANS]
    return out


# (start of copy, start of original, length)
COPIES = [(HEADER[1], HEADER[0], 8), (GLOBAL + GLOBAL_BACKUP, GLOBAL, 0x18)] + [
    (base + FILE_BACKUP, base, FILE_SIZE) for base in FILES]


def account(data):
    mem = unscramble(data)
    kind, name = ["unknown"] * len(mem), ["Not identified"] * len(mem)
    taken = [False] * len(mem)
    for start, length, k, n in regions():
        for i in range(start, start + length):
            assert not taken[i], (hex(i), n)
            taken[i], kind[i], name[i] = True, k, n
    for start, original, length in COPIES:
        for i in range(length):
            at, src = start + i, original + i
            same = mem[at] == mem[src]
            kind[at] = "copy" if same else kind[src]
            name[at] = "Second copies" if same else name[src]
    totals, rows = dict.fromkeys(KINDS, 0), {}
    for i, value in enumerate(mem):
        if value not in (0, 0xFF):
            totals[kind[i]] += 1
            key = (name[i], kind[i])
            rows[key] = rows.get(key, 0) + 1
    return {"kinds": KINDS, "totals": totals,
            "regions": [{"name": n, "kind": k, "bytes": b}
                        for (n, k), b in sorted(rows.items(), key=lambda r: (list(KINDS).index(r[0][1]), -r[1]))]}


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/sma3.sav"
    out = account(path.read_bytes())
    (HERE / "data/coverage.json").write_text(json.dumps(out, indent=1) + "\n")
    print(out["totals"])
    for r in out["regions"]:
        if r["kind"] == "unknown":
            print("unknown:", r)


if __name__ == "__main__":
    main()
