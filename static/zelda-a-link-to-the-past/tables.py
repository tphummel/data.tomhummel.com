#!/usr/bin/env python3
"""Read the SNES ROM (not included) once and cache the location tables in data/tables.json.

Usage: uv run tables.py ROM.sfc
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).parent
CHESTS = 0x01E96C + 2     # 168 records of room, item (bit 15 of the room: big chest)
ITEM_NAMES = {0x06: "Red Shield", 0x07: "Fire Rod", 0x08: "Ice Rod", 0x09: "Hammer", 0x0A: "Hookshot",
              0x0B: "Bow", 0x0C: "Boomerang", 0x12: "Lamp", 0x13: "Shovel", 0x15: "Cane of Somaria",
              0x16: "Bottle", 0x17: "Piece of Heart", 0x18: "Cane of Byrna", 0x19: "Magic Cape",
              0x1B: "Power Glove", 0x1C: "Titan's Mitt", 0x1F: "Moon Pearl", 0x22: "Blue Mail", 0x23: "Red Mail",
              0x24: "Small key", 0x25: "Compass", 0x27: "1 bomb", 0x28: "3 bombs", 0x2A: "Red boomerang",
              0x32: "Big key", 0x33: "Dungeon map", 0x34: "1 rupee", 0x35: "5 rupees", 0x36: "20 rupees",
              0x3E: "Heart Container", 0x40: "100 rupees", 0x41: "50 rupees", 0x43: "1 arrow",
              0x44: "10 arrows", 0x46: "300 rupees"}
# Pieces of Heart that are not in a chest: names as in input/locations.json
HEART_ITEMS = {"Lost Woods Hideout", "Lumberjack Tree", "Spectacle Rock Cave", "Cave 45", "Graveyard Cave",
               "Checkerboard Cave", "Chest Game", "Peg Cave", "Sunken Treasure", "Zora's Ledge",
               "Lake Hylia Island", "Maze Race", "Desert Ledge", "Spectacle Rock", "Pyramid", "Digging Game",
               "Bumper Cave Ledge", "Floating Island"}


def main():
    rom = Path(sys.argv[1]).read_bytes()
    at = lambda a: ((a >> 16) & 0x7F) * 0x8000 + (a & 0x7FFF)
    chests = {}
    start = at(0x81E96E)
    for i in range(168):
        r = rom[start + 3 * i:start + 3 * i + 3]
        room = r[0] | r[1] << 8
        chests.setdefault(room & 0x7FFF, []).append((r[2], bool(room & 0x8000)))
    known = json.loads((HERE / "input/locations.json").read_text())
    locations = []
    for name, (room, mask) in known["uw"].items():
        if "Pot Key" in name or "Key Drop" in name:
            continue
        loc = {"name": name, "room": room, "mask": mask}
        order = {0x10 << i: i for i in range(5)}.get(mask)
        if mask == 0x800:
            loc.update(kind="boss", item="Heart Container")
        elif order is not None and order < len(chests.get(room, [])):
            item, big = chests[room][order]
            loc.update(kind="big chest" if big else "chest", item=ITEM_NAMES.get(item, f"item {item:02X}"))
        else:
            loc.update(kind="item", item="Piece of Heart" if name in HEART_ITEMS else "")
        locations.append(loc)
    listed_at = {(x["room"], x["mask"]) for x in locations}
    for room, records in chests.items():
        for order, (item, big) in enumerate(records):
            if (room, 0x10 << order) not in listed_at:
                locations.append({"name": f"Unlisted chest, room {room}", "room": room, "mask": 0x10 << order,
                                  "kind": "big chest" if big else "chest", "item": ITEM_NAMES.get(item, f"item {item:02X}")})
    for name, screen in known["ow"].items():
        locations.append({"name": name, "screen": screen, "mask": 0x40, "kind": "overworld",
                          "item": "Piece of Heart" if name in HEART_ITEMS else ""})
    hearts = sum(x["item"] == "Piece of Heart" for x in locations)
    assert hearts == 24, hearts
    rooms = json.loads((HERE / "input/rooms.json").read_text())
    out = {"locations": locations, "rooms": rooms, "chest_records": sum(map(len, chests.values()))}
    (HERE / "data/tables.json").write_text(json.dumps(out, indent=1))
    listed = sum(x["kind"].endswith("chest") for x in locations)
    print(f"{len(locations)} locations, {listed} chests of {out['chest_records']} records, {hearts} heart pieces")


if __name__ == "__main__":
    main()
