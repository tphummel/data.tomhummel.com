#!/usr/bin/env python3
"""Read names and tables from the ROM into data/tables.json, so nothing else needs the ROM.

Usage: uv run tables.py --rom GAME.gba --randomizer /path/to/Archipelago

Addresses are the ones named in https://github.com/jellees/mlss. Block and event names are
those of the Mario & Luigi world in https://github.com/ArchipelagoMW/Archipelago, whose
source is parsed, never run.
"""
import argparse, ast, json, struct
from pathlib import Path

from scripts import Scripts

HERE = Path(__file__).parent


def treasure(code, t):
    """What a collected record gives. ROM table at 0x520200: two outcomes and the odds of the first."""
    word = struct.unpack_from("<I", treasure.rom, 0x520200 + code * 4)[0]

    def outcome(kind, n):
        if kind in (8, 9, 12):
            coins = n * {8: 1, 9: 5, 12: 10}[kind]
            return "1 coin" if coins == 1 else f"{coins} coins"
        if kind == 3:
            return t["beans"][n]
        if kind == 4:
            return t["items"][n]
        if kind == 0:
            return "quest pickup"
        return t[{1: "badges", 2: "pants", 6: "accessories"}[kind]][n]["name"] if kind in (1, 2) else f"type {kind}, number {n}"

    a, b = outcome(word >> 2 & 15, word >> 6 & 127), outcome(word >> 13 & 15, word >> 17 & 127)
    return a if a == b or word & 3 == 3 else f"{a} or {b}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", required=True)
    ap.add_argument("--randomizer", required=True)
    args = ap.parse_args()
    rom = treasure.rom = Path(args.rom).read_bytes()
    u16 = lambda o: struct.unpack_from("<H", rom, o)[0]
    u32 = lambda o: struct.unpack_from("<I", rom, o)[0]
    ptr = lambda o: u32(o) - 0x8000000

    def text(o):
        """A game string. FF starts a command: 00 is a line break, some take an argument."""
        out = ""
        while rom[o]:
            if rom[o] == 0xFF:
                c = rom[o + 1]
                out += " " if c == 0 else ""
                o += 3 if c == 1 or 0x0B <= c <= 0x11 else 2
                continue
            out += chr(rom[o]) if 0x20 <= rom[o] < 0x7F else ""
            o += 1
        return " ".join(out.split())

    def name(entry):
        """An entry's texts field: pointer to per-language pointers to {name, description}."""
        return text(ptr(ptr(ptr(entry))))

    t = {}
    t["items"] = [name(0x3BBDD0 + i * 16 + 12) for i in range(25)]
    first = next(o for o in range(0x3BBF60, 0x3BD000, 4) if u16(o + 4) == 32967 and u16(o + 16) == 32822)
    t["key_items"] = [name(first + i * 12) for i in range(52)]
    t["beans"] = ["Woo Beans", "Hoo Beans", "Chuckle Beans", "Hee Beans"]
    describe = lambda entry: text(ptr(ptr(ptr(entry)) + 4))
    effects = [name(0x3BF370 + i * 8) for i in range(32)]
    for key, at, count in (("badges", 0x3BD844, 44), ("pants", 0x3BE67C, 46)):
        t[key] = []
        for o in (at + i * 20 for i in range(count)):
            pairs = [(rom[o + a], u16(o + a + 2)) for a in (6, 10)]
            t[key].append({"name": name(o), "text": describe(o), "price": u16(o + 4),
                           "stats": [[c, v] for c, v in pairs if 100 <= c <= 103],
                           "effects": [effects[c] for c, _ in pairs if c < len(effects)]})
    t["accessories"] = [name(0x3BEBB8 + i * 8) for i in range(7)]
    t["accessory_effects"] = [effects[rom[0x3BEBB8 + i * 8 + 4]] for i in range(7)]
    t["accessory_text"] = [describe(0x3BEBB8 + i * 8) for i in range(7)]
    # Bros. attacks, nine ability bits per brother. Unused entries are described as "Temp".
    t["attacks"] = [[None if text(ptr(e + 4)) == "Temp" else name_at
                     for e in (0x4FE470 + 8 * (9 * b + i) for i in range(9))
                     for name_at in [text(ptr(e))]] for b in (0, 1)]
    # Room objects of type 3 keep a saved flag each, 0x960 + the number in their record.
    objects = {}
    for room in range(0x200):
        head = u32(0x3D6C58 + 4 * u16(0x3A78D4 + room * 0x18 + 16)) - 0x8000000
        if not 0 < head < len(rom):
            continue
        for i in range(rom[head + 1] >> 3):
            record = head - u16(head + 6) + 20 * i
            if (rom[record + 0x12] >> 3) & 7 == 3:
                objects.setdefault(0x960 + (u32(record + 12) >> 10 & 0xFFF), []).append(room)
    t["objects"] = objects
    written, t["script_commands"] = Scripts(rom).writers()
    # Flags are 0-7007; saved byte variables follow the 48 unsaved flags; halfwords come last.
    t["writers"] = {
        "flags": {i: sorted(r) for i, r in sorted(written.items()) if i < 7008},
        "bytes": {i - 7056: sorted(r) for i, r in sorted(written.items()) if 7056 <= i < 7352},
        "halfwords": {i - 7384: sorted(r) for i, r in sorted(written.items()) if i >= 7384}}
    t["levels"] = []
    for bro in range(2):
        rows = []
        for level in range(99):
            o = 0x3BAEAC + (bro * 99 + level) * 12
            rows.append({"gain": list(rom[o:o + 6]), "next": u16(o + 6) | rom[o + 8] << 16})
        t["levels"].append(rows)

    def location(index):
        row = (u32(0x3C03E8 + index * 4) - 0x083BFC2C) // 20 if index < 100 else 99
        return text(ptr(0x3BF470 + row * 4)) if 0 <= row < 99 else ""

    t["rooms"] = [location(rom[0x3A78D4 + r * 0x18]) for r in range(0x200)]

    world = Path(args.randomizer) / "worlds/mlss"
    tree = ast.parse((world / "Locations.py").read_text())
    names, constants = {}, {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "LocationData":
            label, ref = (ast.literal_eval(a) for a in node.args[:2])
            if ref is not None:          # one entry, the game's ending, has no address
                names.setdefault(ref, label)
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            target = node.targets[0] if isinstance(node, ast.Assign) else node.target
            if target.id in ("nonBlock", "beanstones"):
                constants[target.id] = ast.literal_eval(node.value)
    moved = {v: k for k, v in constants["beanstones"].items()}     # second copies of some records
    # The game's own list of blocks and bean spots, room by room. A record's place in the whole
    # list is also the number of its "collected" flag.
    blocks = {}
    for room in range(0x200):
        head = u32(0x51FA00 + room * 4) - 0x8000000
        if not 0 < head < len(rom):
            continue
        first, back = u16(head + 1), u16(head + 3)
        for k in range(rom[head]):
            at = head - back + 8 * k
            d = rom[at:at + 8]
            signed = lambda low, sign: low | (~0x1F if sign else 0)
            x = d[1] * 16 + signed((d[3] >> 7) | (d[4] << 1 & 0x1E), d[4] & 8)
            y = d[2] * 16 + signed((d[4] >> 4) | (d[5] << 4 & 0x10), d[5] & 1)
            z = (d[3] & 0x7F) * 8 + signed(d[5] >> 1, d[5] & 0x20)
            # size of the room's largest layer, in pixels
            sizes = [0x754D74 + u32(0x754D74 + 4 * f) for f in
                     (u16(0x3AAE08 + room * 8 + 2 * j) for j in range(3)) if f != 0xFFFF]
            wide, high = max(rom[a] * 240 for a in sizes), max(rom[a + 1] * 160 for a in sizes)
            blocks[first + k] = {
                "outside": not (0 <= x <= wide and 0 <= y - z <= high),
                "room": room, "x": x, "y": y, "height": z,
                "kind": {0x00: "block", 0x10: "hidden block", 0xA0: "bean spot", 0xC0: "hidden bean spot"}[d[0]],
                "holds": treasure(d[6] | d[7] << 8, t), "name": names.get(at + 6) or names.get(moved.get(at + 6))}
    assert sorted(blocks) == list(range(472))
    t["blocks"] = [blocks[i] for i in range(472)]
    # The randomizer watches these as bytes of work RAM. The saved flags start at 0x42F8.
    t["events"] = [{"flag": (address - 0x42F8) * 8 + bit, "name": names[ref]}
                   for address, mask, ref in constants["nonBlock"]
                   if address < 0x42F8 + 0x36C and ref in names
                   for bit in [mask.bit_length() - 1]]
    (HERE / "data/tables.json").write_text(json.dumps(t, indent=1) + "\n")
    print({k: v if isinstance(v, int) else len(v) for k, v in t.items()})


if __name__ == "__main__":
    main()
