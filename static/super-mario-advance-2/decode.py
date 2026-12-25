#!/usr/bin/env python3
"""Decode a Super Mario Advance 2 cartridge save into data/save.json.

Usage: uv run decode.py [input/super-mario-advance-2.sav]

The save is an 8 KiB EEPROM dump. Each 8-byte block is stored back to front; reversed,
it holds the structures the game keeps in work memory.
"""
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).parent
SIZE = 0x2000
HEADER = (0x010, 0x020)       # which of four places each block currently lives in
# Block offsets in EEPROM blocks of 8 bytes: [placement][copy] and [placement][file].
GLOBAL_AT = [(0x10, 0x18), (0x10, 0x18), (0x150, 0x158), (0x290, 0x298)]
FILE_AT = [[(0x20, 0x50), (0x80, 0xB0), (0xE0, 0x110)],
           [(0x20, 0x50), (0x80, 0xB0), (0xE0, 0x110)],
           [(0x160, 0x190), (0x1C0, 0x1F0), (0x220, 0x250)],
           [(0x2A0, 0x2D0), (0x300, 0x330), (0x360, 0x390)]]
GLOBAL_SIZE, FILE_SIZE = 0x18, 0xF0
LETTERS = "ABC"
POWER = ["small", "Super", "Cape", "Fire"]
RESERVE = ["empty", "Super Mushroom", "Fire Flower", "Starman", "Cape Feather"]
YOSHI = {4: "yellow", 6: "blue", 8: "red", 10: "green"}
SUBMAPS = ["main map", "Yoshi's Island", "Vanilla Dome", "Forest of Illusion",
           "Valley of Bowser", "Special Zone", "Star World"]
PALACES = [("Yellow", 6), ("Green", 7), ("Red", 4), ("Blue", 5)]
BABY_YOSHIS = [("yellow", 0), ("blue", 1), ("red", 2), ("green", 3)]


def reorder(data):
    """Undo (or redo) the back-to-front order of each 8-byte EEPROM block."""
    return b"".join(data[i:i + 8][::-1] for i in range(0, len(data), 8))


def file_checksum(block):
    zeroed = block[:4] + b"\0\0" + block[6:]
    return sum(struct.unpack(f"<{len(zeroed) // 2}H", zeroed)) & 0xFFFF


def global_checksum(block):
    return sum(block[:8] + b"\0\0" + block[10:]) & 0xFFFF


def placements(data):
    """The four placement numbers (global, file A, B, C) from either header copy."""
    for at in HEADER:
        head = data[at:at + 8]
        magic, check = struct.unpack("<H4xH", head)
        if magic == 0xDA69 and check == 0xFFFF - sum(head[:6]):
            values = list(head[2:6])
            assert all(v < 4 for v in values), "bad placement numbers"
            return values
    raise AssertionError("no Super Mario Advance 2 header")


def pick(data, pair, size, magic, checksum, at):
    """(block, copies_ok) for the first good copy of a structure."""
    copies = [data[o * 8:o * 8 + size] for o in pair]
    ok = [c.startswith(magic) and struct.unpack_from("<H", c, at)[0] == checksum(c) for c in copies]
    return next((c for c, good in zip(copies, ok) if good), None), ok


def decode_file(block, tables):
    u8 = lambda at: block[at]
    u16 = lambda at: struct.unpack_from("<H", block, at)[0]
    u32 = lambda at: struct.unpack_from("<I", block, at)[0]
    bit = lambda at, n: bool(block[at + n // 8] & (0x80 >> n % 8))
    flags = block[6:6 + 0x60]
    levels = []
    for level in tables["levels"]:
        f = flags[level["id"]]
        exits = [{"secret": e["secret"], "bit": e["bit"], "found": bit(0xB2, e["bit"]),
                  "luigi": bit(0xC2, e["bit"])} for e in level["exits"]]
        levels.append({"id": level["id"], "name": level["name"], "world": level["world"],
                       "kind": level["kind"], "exits": exits, "dragon": level["dragon"],
                       "dragon_coins": bool(f & 0x20), "midpoint": bool(f & 0x40),
                       "beaten": bool(f & 0x80), "flags": f})
    by_id = {v["id"]: v for v in levels}
    # Hours are the running total; the day count at 0x9E is only hours // 24.
    seconds = u8(0xD8) * 3600 + u8(0xD9) * 60 + u8(0xDA)
    front_door = bool(flags[0x31] & 0x80)
    zones = [v for v in levels if v["world"] == 8 and v["exits"]]
    return {
        "exits": u8(0xD5), "mario_exits": u8(0xE6), "luigi_exits": u8(0xE7),
        "exit_flags_set": sum(e["found"] for v in levels for e in v["exits"]),
        "clock_days": u16(0x9E),
        "time": {"seconds": seconds, "centiseconds": u8(0xDB),
                 "text": f"{seconds // 3600}:{seconds // 60 % 60:02}:{seconds % 60:02}"},
        "score": u32(0x68) * 10,
        "lives": (u16(0x9C) + 1) & 0xFFFF,
        "coins": u8(0xDF),
        "goal_stars": u8(0xDD),
        "character": "Luigi" if u8(0xDC) else "Mario",
        "power": POWER[u8(0xE0)], "reserve": RESERVE[u8(0xE1)],
        "riding_yoshi": bool(u8(0xE2)), "yoshi_colour": YOSHI.get(u8(0xE3), "none"),
        "dragon_coin_sets": u8(0xD6),
        "switch_palaces": {name: bool(u8(0xD4) & 1 << n) for name, n in PALACES},
        "yoshis_rescued": {name: bool(u8(0xD7) & 1 << n) for name, n in BABY_YOSHIS},
        "castle_clears": [u16(0xA2 + 2 * i) for i in range(7)],
        "bowser_beaten": front_door,
        "bowser_wins": u16(0xB0),
        "perfect_scene_seen": bool(u8(0xEB)),
        "all_exits_scene_seen": bool(u8(0xEA)),
        "special_scores": [{"name": v["name"], "score": u32(0x6C + 4 * i) * 10,
                            "by": "Luigi" if u8(0xE8) & 1 << i else "Mario"}
                           for i, v in enumerate(zones)],
        "map": {"region": u8(0xDE), "region_name": SUBMAPS[u8(0xDE)],
                "level": u16(0xA0), "level_name": by_id.get(u16(0xA0), {}).get("name", ""),
                "mario": [u16(0x8C), u16(0x90)], "luigi": [u16(0x8E), u16(0x92)],
                "mario_square": [u16(0x94), u16(0x98)], "luigi_square": [u16(0x96), u16(0x9A)],
                "pose": [u8(0xD2), u8(0xD3)]},
        "levels": levels,
    }


def decode(raw, tables, name):
    assert len(raw) == SIZE, "not an 8 KiB save"
    data = reorder(raw)
    where = placements(data)
    block, ok = pick(data, GLOBAL_AT[where[0]], GLOBAL_SIZE, b"SMA2MWE0", global_checksum, 8)
    assert block, "no good global block"
    top, bros = struct.unpack_from("<II", block, 0x0C)
    save = {"source": name, "placements": where,
            "global": {"copies_ok": ok, "smw_top_score": top * 10, "bros_top_score": bros,
                       "bros_best_phase": block[0x14],
                       "smw_top_is_default": top == 10000, "bros_is_default": bros == 20000 and block[0x14] == 3},
            "files": []}
    for i, letter in enumerate(LETTERS):
        block, ok = pick(data, FILE_AT[where[i + 1]][i], FILE_SIZE, b"AWE0", file_checksum, 4)
        entry = {"file": letter, "used": block is not None, "copies_ok": ok}
        if block:
            entry.update(decode_file(block, tables))
        save["files"].append(entry)
    return save


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/super-mario-advance-2.sav"
    tables = json.loads((HERE / "data/tables.json").read_text())
    save = decode(path.read_bytes(), tables, path.name)
    (HERE / "data/save.json").write_text(json.dumps(save, indent=1) + "\n")
    for f in save["files"]:
        if f["used"]:
            print(f["file"], f["exits"], "exits", f["time"]["text"], f["score"])


if __name__ == "__main__":
    main()
