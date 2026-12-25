#!/usr/bin/env python3
"""Read the few tables the decoder needs from the ROM into data/tables.json.

Usage: uv run tables.py GAME.gba     (USA, game code AX4E, revision 0)
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).parent
SHA1 = "69e81f41394f02d64cad206adb26b3cd43690770"
MASK = 0x12BF54       # 8 worlds x 64 columns: the map spots that count as a stage
MAP_POINTERS = 0x1242E4  # one pointer per world to its map screens
SCREENS = [1, 2, 3, 2, 2, 3, 2, 4]


def main():
    rom = Path(sys.argv[1]).read_bytes()
    assert hashlib.sha1(rom).hexdigest() == SHA1, "not the USA revision 0 ROM"
    worlds = []
    for w, screens in enumerate(SCREENS):
        start = struct.unpack_from("<I", rom, MAP_POINTERS + 4 * w)[0] & 0xFFFFFF
        rows = []
        for r in range(12):  # tile rows 16-27 of the game's map; low byte of each 16-bit tile
            rows.append("".join(rom[start + s * 0x180 + r * 32: start + s * 0x180 + r * 32 + 32:2].hex()
                                for s in range(screens)))
        worlds.append({"screens": screens, "rows": rows, "mask": rom[MASK + 64 * w: MASK + 64 * w + 64].hex()})
    (HERE / "data/tables.json").write_text(json.dumps({"rom_sha1": SHA1, "worlds": worlds}, indent=1) + "\n")
    print("wrote data/tables.json")


if __name__ == "__main__":
    main()
