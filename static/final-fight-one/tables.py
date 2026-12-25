#!/usr/bin/env python3
"""Cache the few tables the report needs in data/tables.json. Only this script needs the ROM.

Usage: uv run tables.py GAME.gba
"""
import json, struct, sys
from pathlib import Path

HERE = Path(__file__).parent
DEFAULTS, THRESHOLDS = 0x95004, 0xA1A9C


def main():
    rom = Path(sys.argv[1]).read_bytes()
    defaults = []
    for i in range(5):
        entry = rom[DEFAULTS + 16 * i:DEFAULTS + 16 * i + 16]
        defaults.append({"score": int("".join(map(str, entry[:8]))), "name": entry[8:14].decode().rstrip(),
                         "character": entry[14]})
    assert [d["name"] for d in defaults] == ["CODY", "HAGGAR", "GUY", "A-CODY", "A-GUY"]
    thresholds = list(struct.unpack_from("<6H", rom, THRESHOLDS))
    assert thresholds == sorted(thresholds)
    tables = {
        "default_ranking": defaults,
        "thresholds": thresholds,
        # The names below are as the game's screens show them.
        "unlocks": ["Alpha Guy", "Up to 9 players", "Alpha Cody", "Stage select", "Colour change", "Rapid punch"],
        "characters": {"0": "Guy", "2": "Cody", "4": "Haggar", "6": "Alpha Guy", "8": "Alpha Cody"},
        "difficulties": ["Very Easy", "Easy", "Normal", "Hard", "Very Hard"],
        "extends": ["100000", "200000", "200000 EVR", "None"],
        "actions": ["Jump", "Attack", "(blank)", "Ex Joy"],
        "stages": ["Slum", "Subway", "West Side", "Industrial Area", "Bay Area", "Up Town"],
    }
    (HERE / "data/tables.json").write_text(json.dumps(tables, indent=1) + "\n")
    print("wrote data/tables.json")


if __name__ == "__main__":
    main()
