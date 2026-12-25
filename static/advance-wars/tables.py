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
SHOP, SHOP_ITEMS = 0x2E7B80, 80   # 24 bytes: picture, name, price, condition, flag setter, argument
ICONS = "\t " + "".join(map(chr, range(0x80, 0xA0)))   # leading picture byte of a name
MAP_DATA = 0x2873F0       # map table seen from its data pointers, map 0 first
# the setter says which flag array an item uses, the condition when the shop offers it
ARRAYS = {0x803EF14: "officer", 0x803EEB4: "map", 0x803EEE8: "case", 0x803EF6C: "mode"}
CONDITIONS = {0x803EA60: "nell", 0x803EA98: "grit", 0x803EAD0: "kanbei", 0x803EAFC: "sonja", 0x803EB6C: "eagle",
              0x803EB34: "drake", 0x803EBA4: "sturm", 0x803E9BC: "case 2", 0x803E98C: "case 7",
              0x803E9EC: "case 3", 0x803E95C: "case 5", 0x803E92C: "open a", 0x803E944: "open b",
              0x803EA48: "open case", 0x803EA1C: "advance"}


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
    map_of = {word(MAP_DATA + 60 * n): n for n in range(1, 176)}
    shop = []
    for n in range(SHOP_ITEMS):
        _, name, price, condition, setter, argument = struct.unpack_from("<6I", rom, SHOP + 24 * n)
        array = ARRAYS[setter & ~1]
        shop.append({"name": text(SHOP + 24 * n + 4).lstrip(ICONS).strip(), "price": price, "condition": CONDITIONS[condition & ~1],
                     "array": array, "id": map_of[argument] if array == "map" else argument})
    out = {"shop": shop, "rom_sha256": hashlib.sha256(rom).hexdigest(),
           "officers": {n: text(OFFICERS + n * 0x124) for n in range(12)},
           "units": units, "tiles": rom[TERRAIN:TERRAIN + 512].hex(), "maps": maps}
    (HERE / "data/tables.json").write_text(json.dumps(out, separators=(",", ":")) + "\n")
    print(f"{len(units)} unit types, {len(maps)} maps")


if __name__ == "__main__":
    main()
