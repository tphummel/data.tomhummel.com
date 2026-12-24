"""Decode a Harmony of Dissonance cartridge save to data/save.json.

Usage: uv run decode.py [input/hod.sav] [--rom /path/to/hod.gba]

Everything needed from the ROM is cached in names.json; --rom rebuilds it.
"""
import argparse
import hashlib
import json
import struct
import sys
import unicodedata
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from report import bit, grid_cells, grid_edges, play_time, visited_cells  # noqa: E402

FLAGS = json.loads((HERE / "flags.json").read_text())  # event flag number -> name
LOCATIONS = json.loads((HERE / "locations.json").read_text())
ROM_SHA1 = "b90da0d9be0b3a0893cd9e2c399056bcf9579e21"  # US release
# ROM addresses (file offsets), most from DSVEdit.
TEXT, CHARS, ENEMIES, MAP, EDGES = 0x495500, 0x0C5508, 0x0C7E38, 0x0DAD94, 0x0DC194
ENEMY_COUNT = 100
# Text ids of the item names, in inventory order.
ITEM_GROUPS = (("items", 28), ("whip", 9), ("equipment", 128), ("spellbooks", 5), ("relics", 12), ("furniture", 31))
DROP_TYPES = {3: "items", 4: "whip", 5: "equipment", 6: "spellbooks", 7: "relics", 8: "furniture"}
FIRST_SLOT, SLOT_SIZE, SLOTS = 0x10, 0x3F8, 3
# Offsets are within a slot. Player values: working-memory address minus 0x02018770.
# Map, flags and boss values: offset within working memory (address minus 0x02000000) plus 0x9C.
SUBWEAPONS = ["none", "Knife", "Axe", "Cross", "Holy Water", "Holy Book", "Sacred Fist", "Shuriken"]
BOSSES = ["Giant Bat", "Skull Knight", "Living Armor", "Golem", "Minotaur", "Devil", "Giant Merman", "Max Slimer",
          "Peeping Big", "Legion (saint)", "Shadow", "Minotaur Lv2", "Legion (corpse)", "Talos", "Death",
          "Cyclops", "Talos (chase)", "Pazuzu"]  # flag bits 1..18


class Rom:
    def __init__(self, path):
        self.data = Path(path).read_bytes()
        if hashlib.sha1(self.data).hexdigest() != ROM_SHA1:
            sys.exit("not the US Harmony of Dissonance ROM")
        self.names, at = {}, 0x22
        for group, n in ITEM_GROUPS:
            self.names[group] = [self.text(at + i) for i in range(n)]
            at += n
        enemies = [self.text(0x1CC + i) for i in range(ENEMY_COUNT)]
        # Death and Dracula Wraith each have two entries; number them so names stay unique.
        self.enemies = [f"{n} ({enemies[:i + 1].count(n)})" if enemies.count(n) > 1 else n
                        for i, n in enumerate(enemies)]
        self.cells = grid_cells(self.data, MAP, 40)
        self.edges = grid_edges(self.data, EDGES, self.cells)

    def text(self, i):
        """Two-byte Shift-JIS; codes from 0x8540 go through the game's own table."""
        at = struct.unpack_from("<I", self.data, TEXT + 4 * i)[0] - 0x08000000 + 2
        out = ""
        while True:
            c = struct.unpack_from("<H", self.data, at)[0]
            at += 2
            if c >> 8 == 0xF0:
                out = unicodedata.normalize("NFKC", out).replace(" \u2212 ", "-").replace("\u2212", "-")
                return out.replace("\u2019", "'").strip()
            if 0x8540 <= c < 0x8600:
                c = struct.unpack_from("<H", self.data, CHARS + 4 * (c - 0x8540))[0]
            out += c.to_bytes(2, "big").decode("shift_jis")

    def enemy(self, i):
        at = ENEMIES + 0x24 * i
        d1, t1, d2, t2, hp, exp, level, defense, _, _, attack = struct.unpack_from("<BBBBHHBBBBH", self.data, at + 8)
        drop = lambda d, t: self.names[DROP_TYPES[t]][d] if t in DROP_TYPES else ""
        return {"id": i, "name": self.enemies[i], "level": level, "hp": hp, "exp": exp, "attack": attack,
                "defense": defense, "drop1": drop(d1, t1), "drop2": drop(d2, t2)}

    def reference(self):
        return {"names": self.names, "enemies": [self.enemy(i) for i in range(ENEMY_COUNT)],
                "cells": [[x, y, v] for (x, y), v in self.cells.items()], "edges": self.edges}


def load_reference():
    """The names, figures and layouts cached from the ROM."""
    ref = json.loads((HERE / "names.json").read_text())
    ref["cells"] = {(x, y): v for x, y, v in ref["cells"]}
    return SimpleNamespace(**ref)


def decode_slot(s, number, rom):
    u16 = lambda o: struct.unpack_from("<H", s, o)[0]
    u32 = lambda o: struct.unpack_from("<I", s, o)[0]
    flags = lambda names, at: {n: bool(bit(s[at:], i)) for i, n in enumerate(names)}
    counts = lambda names, at: {n: s[at + i] for i, n in enumerate(names)}
    boss_bits = u32(0x3F4)
    enemies = [e["name"] for e in rom.enemies]
    castles = [visited_cells(s[0x128:], pair=p) & set(rom.cells) for p in (0, 1)]
    armor = lambda i: rom.names["equipment"][i] if i < 128 else "none"
    return {
        "file": number,
        "name": "".join(chr(63 + b) for b in s[0x114:0x11C] if 2 <= b <= 27),
        "play_time": play_time(u32(0x124)),
        "completion": u16(0x11E) / 10,
        "level": s[0x0C],
        "exp": u32(0x28),
        "gold": u32(0x2C),
        "hp": u16(0x16), "mp": u16(0x18), "hearts": u16(0x1A),
        "str": u16(0x1C), "def": u16(0x1E), "int": u16(0x20), "lck": u16(0x22),
        "subweapon": SUBWEAPONS[s[0x0E]],
        "spellbook": rom.names["spellbooks"][(s[0x0F] & 0x7F) - 1] if s[0x0F] & 0x7F else "none",
        # The inventory counts leave out whatever is being worn.
        "equipped": [armor(i) for i in s[0x10:0x14]],
        "items": counts(rom.names["items"], 0x30),
        "whip": flags(rom.names["whip"], 0x4C),
        # The stored counts are spares only; add what is being worn.
        "equipment": {n: s[0x4E + i] + sum(worn == i for worn in s[0x10:0x14])
                      for i, n in enumerate(rom.names["equipment"])},
        "spellbooks": flags(rom.names["spellbooks"], 0xCE),
        "relics": flags(rom.names["relics"], 0xCF),
        "furniture_owned": flags(rom.names["furniture"], 0xD3),
        "furniture_placed": flags(rom.names["furniture"], 0xD7),
        "defeated": flags(enemies, 0xE4),
        "drop1": flags(enemies, 0xF4),
        "drop2": flags(enemies, 0x104),
        "bosses": {n: bool(boss_bits >> (i + 1) & 1) for i, n in enumerate(BOSSES)},
        "saved_at": {"castle": "AB"[s[0x3A8] & 1], "x": s[0x3A8] >> 1, "y": s[0x3A9] & 63},
        "whip_tip": rom.names["whip"][s[0x14]] if s[0x14] < len(rom.names["whip"]) else "none",
        "relics_on": [n for i, n in enumerate(rom.names["relics"]) if bit(s[0xD1:], i)],
        "walls_flags": bin(u32(0x3AC)).count("1"),
        "events": {name: bool(bit(s[0x3B0:], int(n))) for n, name in FLAGS.items()},
        "events_unnamed": [n for n in range(96) if bit(s[0x3B0:], n) and str(n) not in FLAGS],
        "castle_a": sorted(castles[0]),
        "castle_b": sorted(castles[1]),
        "completion_counted": sum(len(c) * 1000 // len(rom.cells) for c in castles) / 10,
        "bestiary": [rom.enemies[i] | {"defeated": bool(bit(s[0xE4:], i)), "got1": bool(bit(s[0xF4:], i)),
                                     "got2": bool(bit(s[0x104:], i))} for i in range(ENEMY_COUNT)],
        "pickups_missing": [p for p in LOCATIONS if not bit(s[0x3CC:], p["flag"])],
        "pickups_total": len(LOCATIONS),
    }


def boss_rush(raw):
    """The score screen: five records each for Easy, Normal and Hard. Boss
    counts from 0xBF9 (31 means all of them), times in frames from 0xC08."""
    records = {}
    for k, level in enumerate(("Easy", "Normal", "Hard")):
        records[level] = []
        for rank in range(5):
            i = 5 * k + rank
            count, frames = raw[0xBF9 + i], struct.unpack_from("<I", raw, 0xC08 + 4 * i)[0]
            cs = frames % 60 * 100 // 60
            records[level].append({"rank": rank + 1, "bosses": "all" if count == 31 else count,
                                   "time": f"{frames // 3600:02}:{frames // 60 % 60:02}:{cs:02}" if count else ""})
    return records


def decode(raw, rom):
    if not raw.startswith(b"CASTLEVANIA1"):
        sys.exit("not a Harmony of Dissonance save")
    files = []
    for n in range(SLOTS):
        s = raw[FIRST_SLOT + n * SLOT_SIZE:FIRST_SLOT + (n + 1) * SLOT_SIZE]
        if any(s):
            files.append(decode_slot(s, n + 1, rom))
    return {"files": files, "boss_rush": boss_rush(raw), "map": {"cells": [[x, y, v] for (x, y), v in rom.cells.items()], "edges": rom.edges}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("save", nargs="?", default=HERE / "input/hod.sav")
    ap.add_argument("--rom", help="rebuild names.json from the ROM first")
    args = ap.parse_args()
    if args.rom:
        (HERE / "names.json").write_text(json.dumps(Rom(args.rom).reference(), ensure_ascii=False) + "\n")
    out = HERE / "data/save.json"
    out.write_text(json.dumps(decode(Path(args.save).read_bytes(), load_reference())) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
