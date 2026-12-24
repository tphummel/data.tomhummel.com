"""Decode a Circle of the Moon cartridge save to data/save.json.

Usage: uv run decode.py [input/cotm.sav] [--rom /path/to/cotm.gba]

Everything needed from the ROM is cached in names.json; --rom rebuilds it.
"""
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from report import bit, play_time, popcount  # noqa: E402

NAMES = json.loads((HERE / "names.json").read_text())
LOCATIONS = json.loads((HERE / "locations.json").read_text())  # "rom" is where the placed item is defined
ROM_SHA1 = "d661b01eb94186435723ac03344792c11c20c522"  # US release
BONUSES = 0x0E0970  # ROM: STR, DEF, INT, LCK changes per equipment id, 4 x s16
# The ROM's own letter codes, for equipment names (space is 0x27).
TEXT_CHARS = dict(zip(bytes.fromhex("3e4d44454e564f40436b665f4252674b99464147606e496d536f293c3332283a39312d623d30362e2b38612c2f2a343f37573b6527"),
                      "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz "))
EQUIPMENT_TEXT = "5f28292a31282c273e2c362b2c"  # "Leather Armor", the first of the names
ENEMY_DROPS = 0x0CB2C4  # ROM: 20 bytes an enemy: item, chance, item, chance
LAYOUT = 0x0D9B3C  # ROM: 64 bytes a row; high nibble 1 room, 2 save, 3 warp; low: right and bottom walls
BREAKABLES = 0x0DAB3C  # ROM: the breakable walls, 4 bytes each
ROOM_CELLS = 0x66EB08  # ROM: a pointer per area to the map square of each room
MAP_SQUARES = 980  # the game divides by this for its percentage
FIRST_SLOT, SLOT_SIZE, SLOTS = 0x10, 0x3D0, 8
# Offsets are within a slot: working-memory address minus 0x02025368.
CLASSES = ["Vampire Killer", "Shooter", "Magician", "Fighter", "Thief"]
WARPS = ["Audience Room (west)", "Audience Room (east)", "Eternal Corridor", "Chapel Tower", "Observation Tower"]
AREAS = ["Sealed Room", "Catacomb", "Abyss Stairway", "Audience Room", "Triumph Hallway", "Machine Tower",
         "Eternal Corridor", "Chapel Tower", "Underground Warehouse", "Underground Gallery",
         "Underground Waterway", "Outer Wall", "Observation Tower", "Ceremonial Room", "Battle Arena"]
BOSSES = {0xB3: "Cerberus", 0xB4: "Necromancer", 0xB5: "Iron Golem", 0xB6: "Adramelech", 0xB7: "Zombie Dragons",
          0xB8: "Death", 0xB9: "Camilla", 0xBA: "Hugh", 0xBB: "Dracula (first form)", 0xBC: "Dracula (final form)"}
ARENA_FLAG = 0xB2
SUBWEAPONS = ["none", "Dagger", "Axe", "Boomerang", "Holy Water", "Cross", "Stopwatch"]


def refresh_reference(rom):
    """Update names.json with what the ROM holds."""
    start = rom.index(bytes.fromhex(EQUIPMENT_TEXT))
    NAMES["equipment"] = ["".join(TEXT_CHARS[c] for c in part)
                          for part in rom[start:].split(b"\0")[:len(NAMES["equipment"])]]
    NAMES["equipment_bonuses"] = [list(struct.unpack_from("<4h", rom, BONUSES + 8 * i))
                                  for i in range(len(NAMES["equipment"]) + 1)]
    NAMES["layout"] = [[i % 64, i // 64, v] for i, v in enumerate(rom[LAYOUT:LAYOUT + 4096]) if v]
    # Map square of each room, by area and room number (32 entries each, more than any area uses).
    NAMES["room_cells"] = []
    for area in range(15):
        at = int.from_bytes(rom[ROOM_CELLS + 4 * area:ROOM_CELLS + 4 * area + 4], "little") - 0x08000000
        NAMES["room_cells"].append([list(rom[at + 2 * n:at + 2 * n + 2]) for n in range(32)])
    NAMES["breakables"], at = [], BREAKABLES
    while rom[at] != 0xFF:  # number, x, y, edge (0 right, 1 bottom)
        NAMES["breakables"].append(list(rom[at:at + 4]))
        at += 4
    NAMES["pickups"] = {str(p["flag"]): pickup_name(rom, p["rom"]) for p in LOCATIONS}
    # Drops: 1-54 are equipment and consumables, 55-74 the DSS cards.
    drops = ["", *NAMES["equipment"], *[c + " card" for c in NAMES["attribute_cards"] + NAMES["action_cards"]]]
    for i, enemy in enumerate(NAMES["enemies"]):
        first, _, second, _ = struct.unpack_from("<4H", rom, ENEMY_DROPS + 20 * i)
        enemy["drop1"], enemy["drop2"] = drops[first], drops[second]
    (HERE / "names.json").write_text(json.dumps(NAMES, ensure_ascii=False) + "\n")


def pickup_name(rom, at):
    kind, index = rom[at], rom[at + 2]
    if kind == 0xE4:
        return ["Heart Max Up", "HP Max Up", "MP Max Up"][index]
    if kind == 0xE8:  # magic items; number 5 is the map, which has no relic slot
        return NAMES["relics"][index if index < 5 else index - 1]
    return "Shinning Armor (Battle Arena reward)"


def squares(data):
    """Mapped room cells: 8 bytes a row, lowest bit leftmost."""
    return {(x, y) for y in range(len(data) // 8) for x in range(64) if bit(data[y * 8:y * 8 + 8], x)}


def decode_slot(s, number, ref):
    u16 = lambda o: struct.unpack_from("<H", s, o)[0]
    u32 = lambda o: struct.unpack_from("<I", s, o)[0]
    flags = s[0x0C:0x24]
    explored = s[0xC0:0xC0 + 320]
    name = "".join(chr(64 + b) for b in s[1:8] if 1 <= b <= 26)
    owned = lambda names, at: [n for i, n in enumerate(names) if s[at + i]]
    item = lambda i: NAMES["equipment"][i - 1] if i else "none"
    # The stored counts are spares only; add what is being worn.
    held = {n: s[0x385 + i] + sum(s[at] == i + 1 for at in (0x306, 0x307, 0x308))
            for i, n in enumerate(NAMES["equipment"])}
    return {
        "file": number,
        "name": name,
        "class": CLASSES[s[0x8C]],
        "play_time": play_time(u32(0x90)),
        "level": s[0x2FC],
        "exp": u32(0x300),
        "checksum_ok": (sum(s) - s[9]) & 0xFF == s[9],
        # [base, with equipment]
        "stats": {n: [u16(at), u16(at + 2)] for n, at in (("STR", 0x2DC), ("DEF", 0x2E4),
                                                          ("INT", 0x2EC), ("LCK", 0x2F4))},
        "equipped": {
            "Armor": item(s[0x306]), "Ring 1": item(s[0x307]), "Ring 2": item(s[0x308]),
            "DSS attribute card": NAMES["attribute_cards"][s[0x304] - 1] if s[0x304] else "none",
            "DSS action card": NAMES["action_cards"][s[0x305] - 1] if s[0x305] else "none",
        },
        "equipment_bonus": [sum(ref["equipment_bonuses"][s[at]][k]
                                for at in (0x306, 0x307, 0x308) if s[at]) for k in range(4)],
        "subweapon": SUBWEAPONS[s[0x2D8]],
        "hp": u16(0x2CA), "mp": u16(0x2D2), "hearts": u16(0x2D6),
        "hp_ups": s[0x3C5], "mp_ups": s[0x3C6], "heart_ups": s[0x3C4],
        "maxup_flags_set": sum(bit(flags, int(i)) for i in NAMES["maxup_flags"]),
        "pickups_missing": [{"what": ref["pickups"][str(p["flag"])], "where": p["where"]}
                            for p in LOCATIONS if not bit(flags, p["flag"])],
        "pickups_total": len(LOCATIONS),
        "squares_stored": u16(0xAC),
        "squares_counted": popcount(explored),
        "visited": sorted(squares(explored)),
        "location": f"{AREAS[s[0x94]]}, room {s[0x95]}",
        "saved_at": ref["room_cells"][s[0x94]][s[0x95]],
        "walls_broken": [i for i, *_ in ref["breakables"] if bit(s[0xB0:], i)],
        "walls_total": len(ref["breakables"]),
        # [action card, attribute card] pairs that have been used
        "combos": [[a, t] for i, a in enumerate(NAMES["action_cards"])
                   for j, t in enumerate(NAMES["attribute_cards"]) if s[0x320 + 10 * i + j]],
        "warps": owned(WARPS, 0x96),
        "areas": owned(AREAS, 0x9B),
        "bosses": {n: bool(bit(flags, f)) for f, n in BOSSES.items()},
        "arena_cleared": bool(bit(flags, ARENA_FLAG)),
        "attribute_cards": owned(NAMES["attribute_cards"], 0x30C),
        "action_cards": owned(NAMES["action_cards"], 0x316),
        "relics": owned(NAMES["relics"], 0x3C7),
        "inventory": {n: v for n, v in held.items() if v},
    }


def decode(raw, ref):
    if not raw.startswith(b"DRACULA AGB"):
        sys.exit("not a Circle of the Moon save")
    files = []
    for n in range(SLOTS):
        s = raw[FIRST_SLOT + n * SLOT_SIZE:FIRST_SLOT + (n + 1) * SLOT_SIZE]
        if any(s):
            files.append(decode_slot(s, n + 1, ref))
    return {"files": files, "map": {"layout": ref["layout"], "breakables": ref["breakables"]}}


def load_reference():
    """names.json: the names, plus the figures cached from the ROM."""
    return NAMES


def load_rom(path):
    rom = Path(path).read_bytes()
    if hashlib.sha1(rom).hexdigest() != ROM_SHA1:
        sys.exit("not the US Circle of the Moon ROM")
    return rom


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("save", nargs="?", default=HERE / "input/cotm.sav")
    ap.add_argument("--rom", help="rebuild names.json from the ROM first")
    args = ap.parse_args()
    if args.rom:
        refresh_reference(load_rom(args.rom))
    out = HERE / "data/save.json"
    out.write_text(json.dumps(decode(Path(args.save).read_bytes(), load_reference())) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
