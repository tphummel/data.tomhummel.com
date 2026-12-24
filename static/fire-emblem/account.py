#!/usr/bin/env python3
"""Account for every byte of the save and write data/coverage.json.

Usage: uv run account.py [SAVE.sav]

A byte counts if it is neither 0x00 nor 0xFF. Offsets follow struct SaveBlocks in the
decompilation, and the block table the save carries.
"""
import json, sys
from pathlib import Path

import game
from decode import block_info

HERE = Path(__file__).parent
KINDS = {"progress": "Progress, decoded in this report",
         "check": "Text markers, block table and checksums",
         "suspend": "Suspended battle: only its chapter, turn and clock are read",
         "state": "Named, but not progress (options, cursor, link play)",
         "leftover": "Left over: the game no longer treats it as valid",
         "unknown": "Not identified"}


def regions(data):
    """(start, length, kind, name), without overlaps."""
    out = [(0x00, 0x0E, "check", "Header: name and magic numbers"), (0x0E, 0x01, "progress", "Header: games cleared"),
           (0x0F, 0x05, "state", "Header: link and ending flags"), (0x14, 0x0C, "progress", "Header: finished playthroughs"),
           (0x20, 0x20, "progress", "Header: support conversations seen"), (0x40, 0x20, "progress", "Header: characters met"),
           (0x60, 0x02, "check", "Header: checksum"), (0x62, 0x02, "state", "Header: last file and suspend used"),
           (0x64, 0x70, "check", "Block table")]
    for n in range(2):
        info = block_info(data, 3 + n)
        offset, size = 0xD4 + n * (0x1F2C if game.NODES is None else 0x1F78), 0x1F2C if game.NODES is None else 0x1F78
        kind = "suspend" if info["checksum_ok"] else "leftover"
        out.append((offset, size, kind, f"Suspended battle, copy {n + 1}"))
    for n in range(3):
        info = block_info(data, n)
        if not info["checksum_ok"]:
            continue
        base, label = info["offset"], f"File {n + 1}: "
        for name, at, size in game.GAME_BLOCKS:
            if name == "playst":
                out += [(base, 0x20, "progress", label + "clock, gold, chapter, route"),
                        (base + 0x20, 0x0B, "progress", label + "tactician name"),
                        (base + 0x2B, 0x05, "state", label + "profile and menu state"),
                        (base + 0x30, 0x04, "progress", label + "funds total"),
                        (base + 0x34, size - 0x34, "state", label + "running ranks and options")]
            elif name == "monster":
                out.append((base + at, size, "state", label + "world map monster seed"))
            else:
                words = {"units": "units", "convoy": "convoy", "records": "battle records", "chapters": "chapter log",
                         "flags": "story and chest flags", "bonus": "bonus items claimed", "world": "world map",
                         "dungeons": "tower and ruins records"}
                out.append((base + at, size, "progress", label + words[name]))
    rank = game.RANKINGS
    out += [(rank, 0x90, "progress", "Ranking tables"), (rank + 0x90, 0x04, "check", "Ranking tables: marker"),
            (game.SOUND_ROOM, 0x20, "progress", "Sound room tracks"), (game.SOUND_ROOM + 0x20, 0x04, "check", "Sound room: marker"),
            *((game.ARENA + 200 * n, 200, "progress", "Link arena teams") for n in range(10)),
            (game.ARENA + 2000, 0x874 - 2000, "state", "Link arena score table and settings"),
            (0x73A0, 0x04, "check", "Memory test text") if game.NODES else (0x73B8, 0x04, "check", "Memory test text")]
    if game.NODES:
        out += [(0x7248, 0x14, "state", "Link arena settings"), (0x725C, 0x144, "state", "Bonus item list")]
    else:
        out += [(0x70D8, 0x24, "state", "Link with Fire Emblem: The Binding Blade"), (0x7120, 0x14, "state", "Link arena settings"),
                (0x7134, 0x144, "state", "Bonus item list")]
    return out


def tally(data):
    kind, name = ["unknown"] * len(data), ["Not identified"] * len(data)
    taken = [False] * len(data)
    for start, length, k, n in regions(data):
        for i in range(start, start + length):
            assert not taken[i], (hex(i), n)
            taken[i], kind[i], name[i] = True, k, n
    totals, rows, unknown = dict.fromkeys(KINDS, 0), {}, []
    for i, value in enumerate(data):
        if value not in (0, 0xFF):
            totals[kind[i]] += 1
            key = (name[i], kind[i])
            rows[key] = rows.get(key, 0) + 1
            if kind[i] == "unknown":
                unknown.append(i)
    return {"kinds": KINDS, "totals": totals, "unknown_offsets": [f"0x{i:04X}" for i in unknown],
            "regions": [{"name": n, "kind": k, "bytes": b}
                        for (n, k), b in sorted(rows.items(), key=lambda r: (list(KINDS).index(r[0][1]), -r[1]))]}


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input" / game.SAVE_FILE
    out = tally(path.read_bytes())
    (HERE / "data/coverage.json").write_text(json.dumps(out, indent=1) + "\n")
    print(out["totals"])
    print("unknown at", out["unknown_offsets"][:60])


if __name__ == "__main__":
    main()
