#!/usr/bin/env python3
"""Rebuild data/tables.json from the Metroid Fusion decompilation.

Usage: uv run tables.py PATH/TO/mf   (a clone of https://github.com/metroidret/mf)

The decompilation is only read as text. Only names and counts are kept.
"""
import json, re, sys
from pathlib import Path

AREAS = ["Main Deck", "Sector 1 (SRX)", "Sector 2 (TRO)", "Sector 3 (PYR)", "Sector 4 (AQA)",
         "Sector 5 (ARC)", "Sector 6 (NOC)"]


def main(src):
    src = Path(src)
    events = (src / "include/constants/event.h").read_text()
    body = events[events.index("enum Event {"):events.index("EVENT_END\n")]
    names = re.findall(r"^\s*EVENT_(\w+),", body, re.M)
    data = (src / "src/data/event_data.c").read_text()
    part = data[data.index("sNumberOfTanksPerArea"):data.index("sObtainItemEvents")]
    values = [int(x) for x in re.findall(r"\[TANK_NUM_(?:ENERGY|MISSILE|POWER_BOMB)\] = (\d+)", part)]
    keys = ("energy", "missile", "powerBomb")
    tanks = [dict(zip(keys, values[i:i + 3])) for i in range(0, len(values), 3)][:len(AREAS)]
    assert len(tanks) == len(AREAS)
    path = Path(__file__).with_name("data") / "tables.json"
    path.write_text(json.dumps({"areas": AREAS, "tanks": tanks, "events": names}, indent=1) + "\n")
    print(f"wrote {path}: {len(names)} events")


if __name__ == "__main__":
    main(sys.argv[1])
