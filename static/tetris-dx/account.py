#!/usr/bin/env python3
"""Account for every byte of the save and write data/coverage.json.

Usage: uv run account.py [SAVE.sav]

Every one of the 8,192 bytes is given a kind. Bytes that are 0x00 are counted separately,
so the table shows both where things live and how much of it has ever been written.
"""
import json, sys
from pathlib import Path

import decode

HERE = Path(__file__).parent
KINDS = {"progress": "Records and history, decoded",
         "live": "The last game, decoded",
         "copy": "Text and figures drawn for the menus (a copy of records above)",
         "check": "Header and checksums",
         "state": "Named bookkeeping",
         "unknown": "Working memory, not identified",
         "blank": "Never written (all zero)"}


def regions(d):
    out = [(0x000, 16, "check", "Header text TETRISDXCOLOR200"),
           (0x010, 48, "progress", "Six name slots: three profiles, three received"),
           (0x040, 8, "state", "Name lengths and two counts"),
           (0x8FF, 1, "check", "Resume checksum, copy 1"), (0x9FF, 1, "check", "Resume checksum, copy 2"),
           (0xAFF, 1, "check", "Resume checksum, copy 3"),
           (0xB00, 0xFF, "copy", "Menu text buffer: names and scores as last drawn"),
           (0xC00, 3, "live", "Game clock"), (0xC05, 1, "state", "Resume flag"),
           (0xC08, 8, "live", "Profile, mode, level, height, music, game state"),
           (0xC10, 20, "live", "Clears, when each last happened, pieces, time"),
           (0xC24, 6, "live", "Lines and score"),
           (0xD00, 19 * 16, "live", "Board, with its walls"),
           (0xF00, 0x80, "live", "Piece queue"),
           (0xF80, 8, "live", "Falling piece: position, turn, current and next"),
           (0xF89, 7, "live", "Score and lines as displayed"),
           (0xFB0, 2, "state", "Piece repeat limiter"), (0xFB2, 2, "live", "Soft-drop points")]
    for i, o in enumerate(decode.PROFILES):
        out.append((o, 0x80, "progress", "Guest profile" if i == 3 else f"Profile {i + 1}"))
    for i, o in enumerate(decode.VS_RECORDS):
        out.append((o, 0x20, "progress", f"VS. COM record {i + 1}"))
    for t in decode.tables(d):
        where = f'{t["mode"]} level {t["level"]}' + ("" if t["height"] is None else f', height {t["height"]}')
        out.append((t["offset"], decode.ENTRY, "progress", "Top three: " + where))
    return out


def account(data):
    d = bytes(data)[:decode.SIZE]
    owner = [None] * len(d)
    named = sorted(regions(d))
    for start, length, kind, label in named:
        for i in range(start, start + length):
            assert owner[i] is None, f"overlap at {i:#x}"
            owner[i] = kind, label
    totals = {k: 0 for k in KINDS}
    rows = {}
    for i, b in enumerate(d):
        kind, label = owner[i] or ("unknown", "Unnamed bytes in working memory and between blocks")
        if not b:
            kind_for_total = "blank"
        else:
            kind_for_total = kind
        totals[kind_for_total] += 1
        row = rows.setdefault(label, {"name": label, "kind": kind, "start": f"{i:#06x}", "bytes": 0, "written": 0})
        row["bytes"] += 1
        row["written"] += bool(b)
    return {"kinds": KINDS, "totals": totals,
            "regions": sorted((r for r in rows.values() if r["written"]), key=lambda r: r["start"])}


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/cart1.sav"
    out = account(path.read_bytes())
    (HERE / "data/coverage.json").write_text(json.dumps(out, indent=1) + "\n")
    print(out["totals"])


if __name__ == "__main__":
    main()
