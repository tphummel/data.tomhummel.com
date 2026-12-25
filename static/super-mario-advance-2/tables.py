#!/usr/bin/env python3
"""Read level names, exits and dragon coin flags from the ROM into data/tables.json.

Usage: uv run tables.py GAME.gba

Addresses are for the US release (AA2E), from the KarisaAdvynia disassembly and its
documentation spreadsheet.
"""
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).parent
EXIT_TABLE = 0x0F2008     # per level: exit number of its normal exit; secret is +1
NAME_INDEX = 0x0F6312     # per level: 16-bit index into the names
NAMES = 0x0F7054          # 19 tiles each; bit 15 marks the last letter
CASTLES = 0x10AC78        # level numbers of the seven castles, in order
LEVEL_PARAMS = 0x12D81C   # 4 bytes per level; byte 1 high nibble F = no dragon coins
RESULTS = 0x12D9B4        # the status screen's rows: world, kind and level
KINDS = {0: None, 1: "exit", 2: "exit", 3: "switch", 4: "castle"}
WORLDS = ["Yoshi's Island", "Donut Plains", "Vanilla Dome", "Twin Bridges", "Forest of Illusion",
          "Chocolate Island", "Valley of Bowser", "Star World", "Special Zone"]


def letter(value):
    c = value & 0xFF
    marks = {0x1F: " ", 0x5A: "#", 0x5D: "-", 0x6B: "'"}
    if c in marks:
        return marks[c]
    if c < 26:
        return chr(65 + c)
    return str(c - 0x63) if 0x64 <= c <= 0x6A else "~"


def name(rom, level):
    index = struct.unpack_from("<H", rom, NAME_INDEX + 2 * level)[0]
    if not 0 < index < 0x4E:
        return ""
    text = ""
    for value in struct.unpack_from("<19H", rom, NAMES + 38 * index):
        if value:
            text += letter(value)
        if value & 0x8000:
            break
    text = " ".join(text.split())
    # "YELLOW" and "ILLUSI" are drawn with narrow tiles of their own.
    if text.startswith("~~~~~ SWITCH"):
        text = "YELLOW" + text[5:]
    text = text.replace("OF~~~~~~ON", "OF ILLUSION").replace("CHOCO~", "CHOCO-")
    assert "~" not in text, (level, text)
    return text


def main():
    rom = Path(sys.argv[1]).read_bytes()
    assert rom[0xAC:0xB0] == b"AA2E", "not the US Super Mario Advance 2 ROM"
    rows = [rom[RESULTS + i:RESULTS + i + 4] for i in range(0, 0x1D0, 4)]
    levels = {}
    for place, (a, b, level, _) in enumerate(rows):
        if level == 0xFF:
            continue
        entry = levels.setdefault(level, {
            "id": level, "name": name(rom, level), "world": a >> 4, "order": (a >> 4, b >> 1 & 15, place),
            "kind": "other", "exits": [],
            "dragon": rom[LEVEL_PARAMS + 4 * level + 1] >> 4 != 0xF})
        kind = KINDS[b >> 5]
        if kind:
            # A level's second row is the right-hand box on the status screen, shown here as the
            # secret exit. Donut Ghost House is the one level whose rows are not in bit order.
            entry["exits"].append({"secret": bool(entry["exits"]), "bit": rom[EXIT_TABLE + level] + (b & 1)})
            entry["kind"] = kind
    tables = {"worlds": WORLDS, "castles": list(rom[CASTLES:CASTLES + 7]),
              "levels": sorted(levels.values(), key=lambda v: v["order"])}
    exits = [e["bit"] for v in tables["levels"] for e in v["exits"]]
    assert len(exits) == len(set(exits)) == 96, len(exits)
    assert sum(v["dragon"] for v in tables["levels"]) == 68
    (HERE / "data/tables.json").write_text(json.dumps(tables, indent=1) + "\n")
    print(f"{len(tables['levels'])} levels, {len(exits)} exits")


if __name__ == "__main__":
    main()
