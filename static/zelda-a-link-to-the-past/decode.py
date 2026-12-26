#!/usr/bin/env python3
"""Decode an A Link to the Past save, SNES (.srm) or GBA (.sav), into data/save.json.

Usage: uv run decode.py
"""
import hashlib, json
from pathlib import Path

import layout

HERE = Path(__file__).parent

ITEMS = {  # offset: (name, levels)
    0x340: ("Bow", ["", "Bow", "Bow and arrows", "Silver bow", "Silver bow and arrows"]),
    0x341: ("Boomerang", ["", "Blue boomerang", "Red boomerang"]),
    0x342: ("Hookshot", ["", "Hookshot"]), 0x344: ("Mushroom or powder", ["", "Mushroom", "Magic powder"]),
    0x345: ("Fire Rod", ["", "Fire Rod"]), 0x346: ("Ice Rod", ["", "Ice Rod"]),
    0x347: ("Bombos", ["", "Bombos"]), 0x348: ("Ether", ["", "Ether"]), 0x349: ("Quake", ["", "Quake"]),
    0x34A: ("Lamp", ["", "Lamp"]), 0x34B: ("Hammer", ["", "Magic hammer"]),
    0x34C: ("Shovel or flute", ["", "Shovel", "Flute (silent)", "Flute"]),
    0x34D: ("Bug net", ["", "Bug-catching net"]), 0x34E: ("Book", ["", "Book of Mudora"]),
    0x350: ("Cane of Somaria", ["", "Cane of Somaria"]), 0x351: ("Cane of Byrna", ["", "Cane of Byrna"]),
    0x352: ("Cape", ["", "Magic cape"]), 0x353: ("Mirror", ["", "Letter", "Magic mirror"]),
    0x354: ("Gloves", ["", "Power Glove", "Titan's Mitt"]), 0x355: ("Boots", ["", "Pegasus Boots"]),
    0x356: ("Flippers", ["", "Zora's flippers"]), 0x357: ("Moon Pearl", ["", "Moon Pearl"]),
    0x359: ("Sword", ["", "Fighter's sword", "Master Sword", "Tempered sword", "Golden sword"]),
    0x35A: ("Shield", ["", "Fighter's shield", "Fire shield", "Mirror shield"]),
    0x35B: ("Mail", ["Green mail", "Blue mail", "Red mail"]),
}
BOTTLES = ["none", "mushroom", "empty", "red potion", "green potion", "blue potion", "fairy", "bee", "good bee"]
# (name, byte, bit) for the compass, big key and map bitfields; same order as the death counters
DUNGEONS = [("Sewers", 1, 7), ("Hyrule Castle", 1, 6), ("Eastern Palace", 1, 5), ("Desert Palace", 1, 4),
            ("Castle Tower", 1, 3), ("Swamp Palace", 1, 2), ("Palace of Darkness", 1, 1), ("Misery Mire", 1, 0),
            ("Skull Woods", 0, 7), ("Ice Palace", 0, 6), ("Tower of Hera", 0, 5), ("Thieves' Town", 0, 4),
            ("Turtle Rock", 0, 3), ("Ganon's Tower", 0, 2)]
CRYSTALS = [("Palace of Darkness", 0x02), ("Swamp Palace", 0x10), ("Skull Woods", 0x40), ("Thieves' Town", 0x20),
            ("Ice Palace", 0x04), ("Misery Mire", 0x01), ("Turtle Rock", 0x08)]
PENDANTS = [("Courage (green)", 4), ("Power (blue)", 2), ("Wisdom (red)", 1)]
PROGRESS = ["not yet at Link's uncle", "uncle reached", "Zelda rescued", "Agahnim defeated"]
MAP_ICON = ["save Zelda", "talk to the villagers", "go to the Eastern Palace", "get the pendants",
            "take the Master Sword", "defeat Agahnim", "get the first crystal", "get all seven crystals",
            "climb Ganon's Tower"]


def word(b, at):
    return b[at] | b[at + 1] << 8


def snes_name(b):
    def letter(c):
        if c < 0x10: return chr(65 + c)
        if 0x20 <= c <= 0x29: return "QRSTUVWXYZ"[c - 0x20]
        if 0x2A <= c <= 0x2F: return "abcdef"[c - 0x2A]
        if 0x40 <= c <= 0x4F: return "ghijklmnopqrstuv"[c - 0x40]
        if 0x60 <= c <= 0x63: return "wxyz"[c - 0x60]
        return " " if c in (0xA9, 0x59) else "?"
    return "".join(letter(word(b, 0x3D9 + 2 * i)) for i in range(6)).strip()


def common(b, tables):
    """Everything both releases keep at (translated) SNES offsets."""
    have = lambda at, byte, bit: bool(b[at + byte] >> bit & 1)
    rooms = [word(b, 2 * i) for i in range(0x140)]
    screens = list(b[0x280:0x302])
    locations = []
    for loc in tables["locations"]:
        value = screens[loc["screen"]] if "screen" in loc else rooms[loc["room"]]
        locations.append(dict(loc, done=bool(value & loc["mask"])))
    return {
        "items": {name: levels[min(b[at], len(levels) - 1)] for at, (name, levels) in ITEMS.items()},
        "item_bytes": {f"{at:03X}": b[at] for at in ITEMS},
        "bottles": [BOTTLES[min(x, 8)] for x in b[0x35C:0x360]],
        "bombs": b[0x343], "arrows": b[0x377], "rupees": word(b, 0x360),
        "bomb_upgrades": b[0x370], "arrow_upgrades": b[0x371], "wishing_rupees": b[0x36A],
        "heart_pieces_held": b[0x36B], "hearts": b[0x36C] // 8, "health": b[0x36D] / 8, "magic": b[0x36E],
        "magic_use": ["normal", "half", "quarter"][min(b[0x37B], 2)],
        "pendants": [n for n, m in PENDANTS if b[0x374] & m],
        "crystals": [n for n, m in CRYSTALS if b[0x37A] & m],
        "dungeons": [{"name": n, "compass": have(0x364, y, x), "big_key": have(0x366, y, x),
                      "map": have(0x368, y, x), "keys": b[0x37C + i]} for i, (n, y, x) in enumerate(DUNGEONS)],
        "rooms": {str(i): v for i, v in enumerate(rooms) if v},
        "screens": {str(i): v for i, v in enumerate(screens) if v},
        "locations": locations,
    }


def snes_file(b, tables, number):
    out = common(b, tables)
    total = word(b, 0x405)
    out.update({
        "slot": number, "name": snes_name(b), "release": "SNES",
        "progress": b[0x3C5], "progress_text": PROGRESS[min(b[0x3C5], 3)],
        "objective": MAP_ICON[min(b[0x3C7], 8)], "flags": b[0x3C6], "flags2": b[0x3C9],
        "start_point": b[0x3C8], "dark_world": bool(b[0x3CA] & 0x40), "follower": b[0x3CC],
        "deaths": {n: word(b, 0x3E7 + 2 * i) for i, (n, _, _) in enumerate(DUNGEONS)},
        "deaths_current": word(b, 0x403), "finished_count": None if total == 0xFFFF else total,
    })
    return out


def decode(data, tables, source):
    """The whole save. Raises ValueError if it is not an A Link to the Past save."""
    save = {"source": source, "sha256": hashlib.sha256(data).hexdigest(), "files": []}
    if len(data) != 0x2000:
        raise ValueError("wrong size")
    swapped = layout.swap8(data)
    if swapped[:32] == b"A LINK TO THE PAST & 4 SWORDS,64":
        save["release"] = "GBA"
        data = swapped
        save["checks"] = []
        for copy in (0, layout.GBA_COPY):
            part = data[copy:copy + 0x1000]
            save["checks"] += [{"block": n, "copy": copy // 0x1000 + 1, "ok": layout.gba_checksum(part, e, s, l)}
                               for n, e, s, l in layout.GBA_BLOCKS if part[e + 4:e + 8] == b"S4FT"]
        save["copies_identical"] = data[:0x1000] == data[0x1000:]
        save["four_swords_record"] = data[0xE4:0xF0].hex(" ")
        for k in range(3):
            head = data[0x580 + 0x500 * k:0x5C0 + 0x500 * k]
            if data[0x74 + 0x20 * k:0x78 + 0x20 * k] != b"S4FT":
                continue
            block = data[0x100 + 0x500 * k:0x600 + 0x500 * k]
            f = common(layout.gba_to_snes(block), tables)
            f.update({"slot": k + 1, "release": "GBA", "name": head[8:14].split(b"\0")[0].decode("ascii", "replace"),
                      "text_speed": head[0x24], "backlight": head[0x25]})
            save["files"].append(f)
    else:
        save["release"] = "SNES"
        save["checks"] = []
        for k in range(3):
            main, mirror = (data[o + 0x500 * k:o + 0x500 * (k + 1)] for o in (0, layout.SNES_MIRROR))
            ok = layout.snes_ok(main), layout.snes_ok(mirror)
            used = [o and word(m, 0x3E5) == 0x55AA for o, m in zip(ok, (main, mirror))]
            if not any(used):
                continue
            save["checks"] += [{"block": f"File {k + 1}", "copy": i + 1, "ok": o} for i, o in enumerate(ok)]
            save.setdefault("copies", {})[str(k + 1)] = main == mirror
            save["files"].append(snes_file(main if used[0] else mirror, tables, k + 1))
    if not save["files"]:
        raise ValueError("no file with a valid checksum")
    return save


def main():
    tables = json.loads((HERE / "data/tables.json").read_text())
    out = {key: decode((HERE / f"input/{name}").read_bytes(), tables, name)
           for key, name in (("snes", "alttp.srm"), ("gba", "alttp-gba.sav"))}
    (HERE / "data/save.json").write_text(json.dumps(out, indent=1))
    print("wrote data/save.json")


if __name__ == "__main__":
    main()
