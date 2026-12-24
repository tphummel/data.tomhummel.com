#!/usr/bin/env python3
"""Rebuild data/maps.json: the game's full area maps, from your own ROM and the decompilation.

Usage: uv run maps.py --rom GAME.gba --decomp PATH/TO/DECOMP

The decompilation supplies the addresses (database.json) and room counts (src/data/rooms_data.c).
The ROM supplies the map layouts, map tile graphics, colours and each room's position on the map.
"""
import argparse, base64, json, re, struct
from pathlib import Path

HERE = Path(__file__).parent
ROOM_SIZE = 60                        # struct RoomEntryRom
MAP_X, MAP_Y = 53, 54
VRAM_TILES = 0x3800                   # size of the map tile graphics
# Per area: the decompilation's name for the map layout, and for the room list.
AREAS = [("main_deck_minimap", "sMainDeckRoomEntries"),
         ("sector_1_minimap", "sSector1RoomEntries"),
         ("sector_2_minimap", "sSector2RoomEntries"),
         ("sector_3_minimap", "sSector3RoomEntries"),
         ("sector_4_minimap", "sSector4RoomEntries"),
         ("sector_5_minimap", "sSector5RoomEntries"),
         ("sector_6_minimap", "sSector6RoomEntries")]


def lz77(data, at):
    """GBA BIOS LZ77 (type 0x10)."""
    assert data[at] == 0x10
    size = int.from_bytes(data[at + 1:at + 4], "little")
    out, at = bytearray(), at + 4
    while len(out) < size:
        flags, at = data[at], at + 1
        for bit in range(7, -1, -1):
            if len(out) >= size:
                break
            if flags >> bit & 1:
                length, back = (data[at] >> 4) + 3, ((data[at] & 15) << 8 | data[at + 1]) + 1
                at += 2
                for _ in range(length):
                    out.append(out[-back])
            else:
                out.append(data[at])
                at += 1
    return bytes(out)


def room_tables(rom, counts):
    """Find the game's table of per-area room lists: consecutive ROM pointers whose gaps fit the counts."""
    words = struct.unpack(f"<{len(rom) // 4}I", rom)
    order = None
    for i in range(len(words) - len(counts)):
        p = words[i:i + len(counts)]
        if not all(0x08000000 <= x < 0x08000000 + len(rom) for x in p):
            continue
        ranked = sorted(range(len(p)), key=p.__getitem__)
        if all(p[b] - p[a] == counts[a] * ROOM_SIZE for a, b in zip(ranked, ranked[1:])):
            assert order is None or order == p, "more than one table fits"
            order = p
    assert order, "room table not found"
    return [x - 0x08000000 for x in order]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", required=True)
    ap.add_argument("--decomp", required=True)
    args = ap.parse_args()
    rom, decomp = Path(args.rom).read_bytes(), Path(args.decomp)
    database = {Path(e["path"]).name: e for e in json.loads((decomp / "database.json").read_text())}
    address = lambda name: int(database[name]["addr"]["us"], 16)
    length = lambda name: int(database[name]["count"], 16) * database[name]["size"]
    source = (decomp / "src/data/rooms_data.c").read_text()
    counts = [int(re.search(rf"RoomEntryRom {rooms}\[(\d+)\]", source)[1]) for _, rooms in AREAS]
    tables = room_tables(rom, counts)

    areas = []
    for (minimap, _), start, count in zip(AREAS, tables, counts):
        name = next(n for n in database if n.startswith(minimap + "."))
        layout = lz77(rom, address(name))
        assert len(layout) == 0x800
        areas.append({"tiles": base64.b64encode(layout).decode(),
                      "rooms": [[rom[start + n * ROOM_SIZE + MAP_X], rom[start + n * ROOM_SIZE + MAP_Y]]
                                for n in range(count)]})
    gfx, pal = address("minimap_tiles.gfx"), address("minimap_tiles.pal")
    # The Main Deck has a second layout, used once the restricted laboratory has detached.
    after = lz77(rom, address("main_deck_no_lab_minimap.tm.lz"))
    areas.append({"tiles": base64.b64encode(after).decode(), "rooms": areas[0]["rooms"]})
    out = {"gfx": base64.b64encode(rom[gfx:gfx + VRAM_TILES]).decode(),
           "palette": base64.b64encode(rom[pal:pal + length("minimap_tiles.pal")]).decode(),
           "areas": areas}
    (HERE / "data/maps.json").write_text(json.dumps(out) + "\n")
    print("wrote data/maps.json:", ", ".join(f"{c} rooms" for c in counts))


if __name__ == "__main__":
    main()
