#!/usr/bin/env python3
"""Account for every byte of the save and write data/coverage.json.

Usage: uv run account.py [input/sma.sav]
"""
import json, sys
from pathlib import Path

from decode import RECORDS, normalise

HERE = Path(__file__).parent
KINDS = {"progress": "Progress, decoded in this report", "check": "Text marker and checksums",
         "copy": "Second copy of the above", "padding": "Inside a record, never read by the game",
         "unwritten": "Never written by the game", "unknown": "Not identified"}


def regions():
    out = [(0x00, 4, "check", "Header: the text AMAE"), (0x04, 2, "check", "Header: shared checksum"),
           (0x06, 6, "check", "Header: checksums of files A, B, C"), (0x0C, 4, "padding", "Header: spare"),
           (0x10, 4, "progress", "Shared: Super Mario 2 top score"), (0x14, 4, "progress", "Shared: Mario Bros. top score"),
           (0x18, 1, "progress", "Shared: Mario Bros. highest phase"), (0x19, 7, "padding", "Shared: spare"),
           (0x98, 16, "copy", "Shared record, second copy")]
    for (first, second), letter in zip(RECORDS, "ABC"):
        for at, length, kind, name in [
                (0x00, 5, "progress", "Yoshi Egg flags"), (0x05, 3, "padding", "spare"),
                (0x08, 4, "progress", "levels cleared per character"), (0x0C, 4, "progress", "score"),
                (0x10, 13, "progress", "Ace Coin flags"), (0x1D, 3, "progress", "cleared level flags"),
                (0x20, 2, "progress", "current level and lives"), (0x22, 1, "progress", "game cleared"),
                (0x23, 5, "padding", "spare")]:
            out.append((first + at, length, kind, f"File {letter}: {name}"))
        out.append((second, 40, "copy", f"File {letter}, second copy"))
    out.append((0x120, 0xE0, "unwritten", "Blocks 36 to 63"))
    return out


def tally(data):
    m, _ = normalise(data)
    seen = [False] * len(m)
    rows, totals = [], dict.fromkeys(KINDS, 0)
    for start, length, kind, name in sorted(regions()):
        assert not any(seen[start:start + length]), name
        seen[start:start + length] = [True] * length
        chunk = m[start:start + length]
        if kind == "padding":
            assert not any(chunk), f"{name} is not blank"
        if kind == "unwritten":
            assert set(chunk) == {0xFF}, f"{name} is not blank"
        totals[kind] += length
        rows.append({"at": start, "bytes": length, "kind": kind, "name": name,
                     "non_blank": sum(b not in (0, 0xFF) for b in chunk)})
    left = seen.count(False)
    totals["unknown"] += left
    assert not left, f"{left} bytes unaccounted for"
    return {"kinds": KINDS, "totals": totals, "regions": rows}


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/sma.sav"
    out = tally(path.read_bytes())
    (HERE / "data/coverage.json").write_text(json.dumps(out, indent=1) + "\n")
    print(out["totals"])


if __name__ == "__main__":
    main()
