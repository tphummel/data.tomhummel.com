#!/usr/bin/env python3
"""Account for every byte of the save and write data/coverage.json.

Usage: uv run account.py [SAVE.sav]

A byte counts if it is neither 0x00 nor 0xFF.
"""
import json, sys
from pathlib import Path

import decode

HERE = Path(__file__).parent
KINDS = {"progress": "Progress, decoded in this report",
         "check": "Sector headers, directory, checksums and build stamp",
         "history": "Older saves, decoded in this report",
         "state": "Named, but not progress (cursors, camera, engine objects)",
         "leftover": "Left over: unused slots and padding",
         "unknown": "Not identified"}


def profile_regions():
    return [(0x000, 0x320, "War Room records"), (0x320, 0x18, "Name, coins, rank points"), (0x33D, 1, "Unlock stage"),
            (0x4F4, 36, "Unlock flags"), (0x340, 2, "Campaign position"),
            (0x344, 0x88, "Campaign mission log"), (0x3CC, 4, "Campaign score"),
            *((0x3D0 + 4 * i, 3, "Campaign mission ranks") for i in range(68)), (0x4E4, 14, "Field Training ranks")]


def battle_regions(b):
    out = [(0x000, 2, "progress", "day"), (0x21D, 2, "progress", "mode and map"), (0x244, 4, "progress", "funds per property"),
           (0x24, 1, "progress", "neutral properties"), (0x25A, 4, "progress", "officers"),
           (0xF28, 12, "check", "build stamp"), (0x002, 2, "progress", "whose turn"),
           (0x004, 4, "state", "map cursor"), (0x223, 3, "progress", "rules"), (0x229, 1, "progress", "rules"),
           (0x248, 6, "progress", "rules"), (0x24F, 0x15, "progress", "colours, players, officers and teams"),
           (0xBF4, 0xF0, "state", "engine objects"), (0xD18, 0x80, "state", "engine objects"),
           (0xDAE, 4, "progress", "map size"), (0xDB2, 4, "state", "camera")]
    for a in range(1, 5):
        base = 0x14 + 0x68 * a
        out += [(base, 12, "progress", "funds and income"), (base + 0x10, 1, "progress", "property count"),
                (base + 0x20, 2, "progress", "power charge"),
                (base + 0x25, 3, "progress", "power uses and team"), (base + 0x36, 50, "progress", "units deployed and lost")]
        for slot in range(51):
            at = 0x264 + (a - 1) * 612 + slot * 12
            if b[at]:
                out.append((at, 8, "progress", "units"))
                if b[at + 8]:
                    out.append((at + 8, 1, "progress", "second passenger"))
            else:
                out.append((at, 12, "leftover", "empty unit slots"))
    end = next((at for at in range(0xDB8, 0xF28, 4) if b[at + 2:at + 4] == b"\xff\xff"), 0xF28)
    out += [(0xDB8, end - 0xDB8, "progress", "captured properties and changed cells"),
            (end + 4, max(0xF28 - end - 4, 0), "leftover", "old entries after the changed-cell list")]
    return out


def tally(data):
    kind, name = ["unknown"] * len(data), ["Not identified"] * len(data)

    def mark(start, length, k, n):
        for i in range(start, start + length):
            kind[i], name[i] = k, n

    sectors, live = decode.container(data)
    current = {s["sector"]: block for block, s in live.items()}
    for s in sectors:
        base = s["sector"] * decode.SECTOR
        mark(base, 0x52, "check", "Sector headers")
        mark(base + 0xFEF, 0x11, "check", "Sector directory and end marker")
        label = decode.BLOCK_NAMES.get(s["block"], "?")
        at = base + 0x52
        if s["sector"] not in current:
            mark(at, s["length"], "history", f"Older save: {label}")
            mark(at + s["length"], 0xFEF - 0x52 - s["length"], "leftover", "Padding after a block")
            continue
        mark(at, s["length"], "unknown", f"{label}: not identified")
        if s["block"] == decode.PROFILE:
            for start, length, n in profile_regions():
                mark(at + start, length, "progress", f"{label}: {n}")
            mark(at + 0x338, 1, "state", f"{label}: menu cursor")
        else:
            for start, length, k, n in battle_regions(s["data"]):
                mark(at + start, length, k, f"{label}: {n}")
        mark(at + s["length"], 0xFEF - 0x52 - s["length"], "leftover", "Padding after a block")
    totals, rows = dict.fromkeys(KINDS, 0), {}
    for i, value in enumerate(data):
        if value not in (0, 0xFF):
            totals[kind[i]] += 1
            key = (name[i], kind[i])
            rows[key] = rows.get(key, 0) + 1
    return {"kinds": KINDS, "totals": totals,
            "regions": [{"name": n, "kind": k, "bytes": b}
                        for (n, k), b in sorted(rows.items(), key=lambda r: (list(KINDS).index(r[0][1]), -r[1]))]}


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/advance-wars.sav"
    out = tally(path.read_bytes())
    (HERE / "data/coverage.json").write_text(json.dumps(out, indent=1) + "\n")
    print(out["totals"])


if __name__ == "__main__":
    main()
