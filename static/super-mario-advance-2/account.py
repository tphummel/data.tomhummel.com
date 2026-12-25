#!/usr/bin/env python3
"""Account for every byte of the save and write data/coverage.json.

Usage: uv run account.py [input/super-mario-advance-2.sav]

Offsets are into the save with each 8-byte block turned the right way round (see decode.py).
"""
import json
import sys
from pathlib import Path

from decode import FILE_AT, GLOBAL_AT, decode, placements, reorder

HERE = Path(__file__).parent
KINDS = {"progress": "Progress, decoded in this report",
         "check": "Text markers, placement numbers and checksums",
         "copy": "Second copies",
         "state": "Named, but not progress (position, pose, last level)",
         "unknown": "Not identified"}
GLOBAL_FIELDS = [(0x00, 8, "check", "Marker SMA2MWE0"), (0x08, 2, "check", "Checksum"),
                 (0x0C, 4, "progress", "Super Mario World top score"),
                 (0x10, 4, "progress", "Mario Bros. top score"),
                 (0x14, 1, "progress", "Mario Bros. best phase")]
FILE_FIELDS = [
    (0x00, 4, "check", "Marker AWE0"), (0x04, 2, "check", "Checksum"),
    (0x06, 0x60, "progress", "Level flags"), (0x68, 4, "progress", "Score"),
    (0x6C, 0x20, "progress", "Special Zone scores"), (0x8C, 0x10, "state", "Player positions on the map"),
    (0x9C, 2, "progress", "Lives"), (0x9E, 2, "progress", "Clock: whole days, hours / 24"),
    (0xA0, 2, "state", "Last level"), (0xA2, 0x0E, "progress", "Castle destruction counts"),
    (0xB0, 2, "progress", "Times Bowser has been beaten"), (0xB2, 0x10, "progress", "Exit flags"),
    (0xC2, 0x10, "progress", "Exit flags found by Luigi"), (0xD2, 2, "state", "Map poses"),
    (0xD4, 1, "progress", "Switch palaces"), (0xD5, 1, "progress", "Exit count"),
    (0xD6, 1, "progress", "Dragon coin sets"), (0xD7, 1, "progress", "Yoshis rescued"),
    (0xD8, 4, "progress", "Clock: total hours, minutes, seconds, hundredths"), (0xDC, 1, "progress", "Character"),
    (0xDD, 1, "progress", "Goal stars"), (0xDE, 1, "state", "Map region"),
    (0xDF, 4, "progress", "Coins, power, reserve item, riding Yoshi"),
    (0xE3, 1, "progress", "Yoshi colour"), (0xE4, 1, "state", "Set on every file (sprites enabled)"),
    (0xE6, 2, "progress", "Exits by Mario and by Luigi"), (0xE8, 1, "progress", "Special Zone scores by Luigi"),
    (0xE9, 1, "state", "Opening scene still to play"),
    (0xEA, 2, "progress", "All-goals and all-dragon-coin scenes")]


def account(raw):
    data = reorder(raw)
    where = placements(data)
    kind, name = ["unknown"] * len(data), ["Not identified"] * len(data)

    def mark(at, length, k, n):
        kind[at:at + length] = [k] * length
        name[at:at + length] = [n] * length

    mark(0x10, 8, "check", "Placement numbers")
    mark(0x20, 8, "copy", "Placement numbers, second copy")
    pairs = [(GLOBAL_AT[where[0]], GLOBAL_FIELDS, 0x18, "Shared")]
    pairs += [(FILE_AT[where[i + 1]][i], FILE_FIELDS, 0xF0, f"File {l}") for i, l in enumerate("ABC")]
    for (first, second), fields, size, label in pairs:
        for at, length, k, n in fields:
            mark(first * 8 + at, length, k, f"{label}: {n}")
        first, second = first * 8, second * 8
        same = data[first:first + size] == data[second:second + size]
        mark(second, size, "copy" if same else "unknown", f"{label}: second copy")
    totals, rows, blank = dict.fromkeys(KINDS, 0), {}, 0
    for i, value in enumerate(data):
        if value in (0, 0xFF):
            blank += 1
            continue
        totals[kind[i]] += 1
        rows.setdefault((name[i], kind[i]), []).append(i)
    return {"size": len(data), "blank": blank, "totals": totals,
            "regions": [{"name": n, "kind": k, "bytes": len(v), "first": f"0x{v[0]:04X}"}
                        for (n, k), v in rows.items()],
            "unknown": [{"at": f"0x{i:04X}", "value": data[i]}
                        for i, v in enumerate(data) if v not in (0, 0xFF) and kind[i] == "unknown"]}


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/super-mario-advance-2.sav"
    result = account(path.read_bytes())
    (HERE / "data/coverage.json").write_text(json.dumps(result, indent=1) + "\n")
    print(result["totals"], "unknown:", result["unknown"][:40])
