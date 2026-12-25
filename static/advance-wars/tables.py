#!/usr/bin/env python3
"""Read names, unit figures and every map out of the ROM and cache them in data/tables.json.

Usage: uv run tables.py --rom GAME.gba
"""
import argparse, hashlib, json, struct
from pathlib import Path

HERE = Path(__file__).parent
MAP_NAMES = 0x287404      # 60-byte entries; each map's data pointer sits 20 bytes before its name pointer
UNITS = 0x282FCC          # 0x70-byte records, id 0 first
OFFICERS = 0x284980       # 0x124-byte records, id 0 first
TERRAIN = 0x0E39C8        # one terrain code per map tile number
MAPS = range(1, 164)      # versus, War Room, Field Training and Campaign maps


def lz77(rom, at):
    assert rom[at] == 0x10, hex(at)
    size = int.from_bytes(rom[at + 1:at + 4], "little")
    at, out = at + 4, bytearray()
    while len(out) < size:
        flags, at = rom[at], at + 1
        for bit in range(8):
            if len(out) >= size:
                break
            if flags & (0x80 >> bit):
                length, back = (rom[at] >> 4) + 3, ((rom[at] & 15) << 8 | rom[at + 1]) + 1
                at += 2
                for _ in range(length):
                    out.append(out[-back])
            else:
                out.append(rom[at])
                at += 1
    return bytes(out)


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--rom", required=True)
    rom = Path(args.parse_args().rom).read_bytes()
    word = lambda at: struct.unpack_from("<I", rom, at)[0]

    def text(at):
        start = word(at) - 0x8000000
        if not 0 <= start < len(rom):
            return None
        return rom[start:rom.index(b"\0", start)].decode("latin1")

    units = {}
    for n in range(1, 25):
        at = UNITS + n * 0x70
        name = text(at)
        if name and name.isprintable() and name.strip():
            units[n] = {"name": name, "ammo": rom[at + 0x0D], "fuel": rom[at + 0x12],
                        "cost": struct.unpack_from("<H", rom, at + 0x18)[0] * 10}
    maps = {}
    for n in MAPS:
        at = MAP_NAMES + 60 * n
        data = lz77(rom, word(at - 20) - 0x8000000)
        width, height = struct.unpack_from("<HH", data)
        tiles = struct.unpack_from(f"<{width * height}H", data, 4)
        maps[n] = {"name": text(at), "width": width, "height": height,
                   "terrain": bytes(rom[TERRAIN + t] for t in tiles).hex()}
    out = {"rom_sha256": hashlib.sha256(rom).hexdigest(),
           "officers": {n: text(OFFICERS + n * 0x124) for n in range(12)},
           "units": units, "tiles": rom[TERRAIN:TERRAIN + 512].hex(), "maps": maps}
    (HERE / "data/tables.json").write_text(json.dumps(out, separators=(",", ":")) + "\n")
    print(f"{len(units)} unit types, {len(maps)} maps")


if __name__ == "__main__":
    main()
