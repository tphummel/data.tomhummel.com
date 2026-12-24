"""Decode an Aria of Sorrow cartridge save to data/save.json.

Usage: uv run decode.py [input/aos.sav] [--rom /path/to/aos.gba]

Everything needed from the ROM is cached in names.json; --rom rebuilds it.
"""
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from report import bit, grid_cells, grid_edges, play_time, visited_cells  # noqa: E402

FLAGS = json.loads((HERE / "flags.json").read_text())
BUTTONS = {1: "A", 2: "B", 0x100: "R", 0x200: "L"}
ROM_SHA1 = "abd71fe01ebb201bcc133074db1dd8c5253776c7"  # US release
FIRST_SLOT, SLOT_SIZE = 0x10, 0x47C
# A slot is three blocks, written in this order by the game's save routine:
PLAYER, SUMMARY, STATE = 0, 0x190, 0x1B0
# Player offsets: decompiled address minus 0x1325C. State: working-memory address minus 0x020000B4.
BOSSES = {0: "Graham", 1: "Death", 2: "Julius", 4: "Headhunter", 5: "Legion", 6: "Balore", 7: "Chaos",
          10: "Manticore", 11: "Creaking Skull", 12: "Big Golem", 15: "Great Armor"}
# ROM addresses (file offsets).
TEXT, ENEMIES, ENEMY_COUNT, AREA_ROOMS, MAP, EDGES = 0x506B38, 0xE9644, 113, 0x50EF08, 0x116650, 0x117DD0
MAP_SQUARES = 848  # squares that make up 100.0%, from the game's code
SOUL_GROUPS = (("red", 0x0E3, 55), ("blue", 0x11B, 24), ("yellow", 0x133, 35), ("ability", 0x156, 6))


class Rom:
    def __init__(self, path):
        self.data = Path(path).read_bytes()
        if hashlib.sha1(self.data).hexdigest() != ROM_SHA1:
            sys.exit("not the US Aria of Sorrow ROM")
        self.items = [self.text(0x5B + i) for i in range(136)]
        self.consumables, self.weapons, self.armor = self.items[:32], self.items[32:91], self.items[91:]
        self.souls = {k: [self.text(at + i) for i in range(n)] for k, at, n in SOUL_GROUPS}
        self.areas = [self.text(0x3B7 + i) for i in range(12)]
        self.cells = grid_cells(self.data, MAP, 40)
        self.edges = grid_edges(self.data, EDGES, self.cells)
        self.pickups = self.find_pickups()

    def u16(self, o):
        return struct.unpack_from("<H", self.data, o)[0]

    def ptr(self, o):
        return struct.unpack_from("<I", self.data, o)[0] - 0x08000000

    def text(self, i):
        start = self.ptr(TEXT + 4 * i) + 2
        return self.data[start:self.data.index(6, start)].decode("cp1252").strip()

    def enemy(self, i):
        at = ENEMIES + 0x24 * i
        drop0, drop1, hp, mp, exp = struct.unpack_from("<5H", self.data, at + 8)
        kind, soul = self.data[at + 23], self.data[at + 24]
        item = lambda d: self.items[d - 1] if d else ""
        return {"id": i, "name": self.text(0x25D + i), "hp": hp, "mp": mp, "exp": exp,
                "attack": self.data[at + 19], "defense": self.data[at + 20],
                "soul": self.souls[SOUL_GROUPS[kind][0]][soul - 1] if soul else "",
                "drop1": item(drop0), "drop2": item(drop1)}

    def find_pickups(self):
        """Every one-off pickup placed in a room, keyed by its collected-flag number."""
        found = {}
        starts = [self.ptr(AREA_ROOMS + 4 * a) for a in range(12)] + [AREA_ROOMS]
        for area in range(12):
            for number, at in enumerate(range(starts[area], starts[area + 1], 4)):
                room = self.ptr(at)
                pos = self.u16(room + 0x22)
                map_x, map_y = pos & 127, pos >> 7 & 127
                while True:
                    rec = self.ptr(room + 0x14)
                    while 0 <= rec < len(self.data) and self.u16(rec) != 0x7FFF:
                        x, y, _, kind, what, _, flag, sub = struct.unpack_from("<hhBBBBHH", self.data, rec)
                        if kind in (4, 5, 6):
                            found[flag] = {
                                "flag": flag, "what": self.pickup_name(what, sub),
                                "where": f"{self.areas[area]}, room {number}",
                                "x": map_x + max(x, 0) // 240, "y": map_y + max(y, 0) // 160,
                                "needs": {4: "", 5: "Hard mode", 6: "full soul set"}[kind]}
                        rec += 12
                    if self.u16(room + 2) == 0xFFFF:
                        break
                    room = self.ptr(room + 4)
        return [found[k] for k in sorted(found)]

    def pickup_name(self, category, index):
        if category >= 5:
            return self.souls[SOUL_GROUPS[category - 5][0]][index - 1] + " (soul)"
        if category == 1:
            return "gold"
        return {2: self.consumables, 3: self.weapons, 4: self.armor}[category][index]

    def reference(self):
        return {"consumables": self.consumables, "weapons": self.weapons, "armor": self.armor, "souls": self.souls,
                "areas": self.areas,
                "enemies": [self.enemy(i) for i in range(ENEMY_COUNT)], "pickups": self.pickups,
                "cells": [[x, y, v] for (x, y), v in self.cells.items()], "edges": self.edges}


def load_reference():
    """The names, figures and layouts cached from the ROM."""
    ref = json.loads((HERE / "names.json").read_text())
    ref["cells"] = {(x, y): v for x, y, v in ref["cells"]}
    return SimpleNamespace(**ref)


def decode_slot(s, number, rom):
    u16 = lambda o: struct.unpack_from("<H", s, o)[0]
    u32 = lambda o: struct.unpack_from("<I", s, o)[0]
    counts = lambda names, at: {n: s[at + i] for i, n in enumerate(names)}
    nibbles = lambda names, at, spare: {
        n: (s[at + i // 2] >> 4 * (i % 2) & 15) + (s[at + spare + i // 2] >> 4 * (i % 2) & 15 if spare else 0)
        for i, n in enumerate(names)}

    def soul(i, group):
        return rom.souls[group][i - 1] if i else "none"

    def item(i, group):
        names = getattr(rom, group)
        return names[i] if i < len(names) else f"id {i}"

    visited = visited_cells(s[STATE:], pair=1) & set(rom.cells)
    state = lambda address: s[STATE + address - 0xB4:]
    flags = lambda at, i: bool(bit(s[at:], i))
    bestiary = []
    for i in range(ENEMY_COUNT):
        bestiary.append(rom.enemies[i] | {"defeated": flags(0x144, i), "got1": flags(0x154, i),
                                        "got2": flags(0x164, i)})

    def recent(at, group, first=0):
        names = rom.souls[group] if group in rom.souls else getattr(rom, group)
        return [names[i - first] for i in s[at:at + 4] if i != 0xFF]

    boss_bits = u16(STATE + 0x2CA)
    mode = s[SUMMARY + 0x0D]
    return {
        "file": number,
        "name": "".join(chr(63 + b) for b in s[SUMMARY:SUMMARY + 8] if 2 <= b <= 27),
        "character": "Julius" if s[0x0A] else "Soma",
        "hard_mode": bool(mode >> 4),
        "play_time": play_time(u32(SUMMARY + 0x18)),
        "completion": u16(SUMMARY + 0x12) / 10,
        "level": s[0x1D],
        "hp": u16(0x22), "mp": u16(0x24),
        "str": u16(0x26), "con": u16(0x28), "int": u16(0x2A), "lck": u16(0x2C),
        "exp": u32(0x30),
        "gold": u32(0x34),
        "souls_total": u16(0x08),
        "equipped": {"Weapon": item(s[0x0C], "weapons"), "Armor": item(s[0x10], "armor"),
                     "Accessory": item(s[0x11], "armor"), "Bullet soul": soul(s[0x0D], "red"),
                     "Guardian soul": soul(s[0x0E], "blue"), "Enchanted soul": soul(s[0x0F], "yellow")},
        "consumables": counts(rom.consumables, 0x38),
        "weapons": counts(rom.weapons, 0x58),
        "armor": counts(rom.armor, 0x93),
        "red": nibbles(rom.souls["red"], 0xC0, 0x1C),
        "blue": nibbles(rom.souls["blue"], 0xF8, 0x0D),
        "yellow": nibbles(rom.souls["yellow"], 0x112, 0x12),
        "ability": nibbles(rom.souls["ability"], 0x136, 0),
        "bosses": {n: bool(boss_bits >> b & 1) for b, n in BOSSES.items()},
        "visited": sorted(visited),
        "map_tenths_counted": len(visited) * 1000 // MAP_SQUARES,
        "bestiary": bestiary,
        "pickups_missing": [p for p in rom.pickups if not bit(state(0x360), p["flag"])],
        "pickups_total": len(rom.pickups),
        "warps_open": bin(struct.unpack_from("<I", state(0x378))[0]).count("1"),
        "walls_broken": sum(bit(state(0x33C), i) for i in range(13)),
        "walls": {name: bool(bit(state(0x33C), int(n))) for n, name in FLAGS["walls"].items()},
        "story": {name: bool(bit(state(0x33C), int(n))) for n, name in FLAGS["story"].items()},
        "areas_seen": [a for i, a in enumerate(rom.areas) if bit(state(0x37C), i)],
        "abilities_on": [n for i, n in enumerate(rom.souls["ability"]) if bit(s[0x13A:], i)],
        "buttons": {n: BUTTONS.get(u16(0x13C + 2 * i), "?") for i, n in
                    enumerate(("Attack", "Jump", "Ability", "Guardian soul"))},
        # The four most recently equipped of each kind (the menu's shortcuts).
        "recent": {"Weapons": recent(0x174, "weapons"), "Armor": recent(0x178, "armor"),
                   "Accessories": recent(0x17C, "armor"), "Bullet souls": recent(0x180, "red", 1),
                   "Guardian souls": recent(0x184, "blue", 1), "Enchanted souls": recent(0x188, "yellow", 1)},
        "boss_rush_frames": struct.unpack_from("<I", s, SUMMARY + 0x1C)[0],
    }


def decode(raw, rom):
    if not raw.startswith(b"CASTLEVANIA2"):
        sys.exit("not an Aria of Sorrow save")
    # Three files, each a pair of slots: the save and, it appears, the suspend copy.
    files, suspends = [], []
    for n in range(6):
        s = raw[FIRST_SLOT + n * SLOT_SIZE:FIRST_SLOT + (n + 1) * SLOT_SIZE]
        if any(s):
            (suspends if n % 2 else files).append(decode_slot(s, n // 2 + 1, rom))
    return {"files": files, "suspends": suspends,
            "map": {"cells": [[x, y, v] for (x, y), v in rom.cells.items()], "edges": rom.edges}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("save", nargs="?", default=HERE / "input/aos.sav")
    ap.add_argument("--rom", help="rebuild names.json from the ROM first")
    args = ap.parse_args()
    if args.rom:
        (HERE / "names.json").write_text(json.dumps(Rom(args.rom).reference(), ensure_ascii=False) + "\n")
    out = HERE / "data/save.json"
    out.write_text(json.dumps(decode(Path(args.save).read_bytes(), load_reference())) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
