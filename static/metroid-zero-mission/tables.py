#!/usr/bin/env python3
"""Rebuild data/tables.json from the Zero Mission decompilation.

Usage: uv run tables.py PATH/TO/mzm   (a clone of https://github.com/metroidret/mzm)

The decompilation is only read as text. Only names and counts are kept.
"""
import json, re, sys
from pathlib import Path

AREAS = ["Brinstar", "Kraid", "Norfair", "Ridley", "Tourian", "Crateria", "Chozodia"]


def main(src):
    src = Path(src)
    events = (src / "include/constants/event.h").read_text()
    body = events[events.index("Event) {"):events.index("EVENT_COUNT")]
    names = re.findall(r"^\s*EVENT_(\w+),", body, re.M)
    blocks = (src / "src/data/block_data.c").read_text()
    part = blocks[blocks.index("sNumberOfTanksPerArea"):blocks.index("Total number of tanks")]
    keys = ("energy", "missile", "superMissile", "powerBomb")
    values = [int(x) for x in re.findall(r"\.(?:energy|missile|superMissile|powerBomb) = (\d+)", part)]
    tanks = [dict(zip(keys, values[i:i + 4])) for i in range(0, len(values), 4)]
    assert len(tanks) == len(AREAS)
    out = {"areas": AREAS, "tanks": tanks, "events": names}
    path = Path(__file__).with_name("data") / "tables.json"
    path.write_text(json.dumps(out, indent=1) + "\n")
    print(f"wrote {path}: {len(names)} events")


if __name__ == "__main__":
    main(sys.argv[1])
