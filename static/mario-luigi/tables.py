#!/usr/bin/env python3
"""Read names and tables from the ROM into data/tables.json, so nothing else needs the ROM.

Usage: uv run tables.py --rom GAME.gba --randomizer /path/to/Archipelago

Addresses are the ones named in https://github.com/jellees/mlss. Block and event names are
those of the Mario & Luigi world in https://github.com/ArchipelagoMW/Archipelago, whose
source is parsed, never run.
"""
import argparse, ast, json, struct
from pathlib import Path

HERE = Path(__file__).parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", required=True)
    ap.add_argument("--randomizer", required=True)
    args = ap.parse_args()
    rom = Path(args.rom).read_bytes()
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
    for key, at, count in (("badges", 0x3BD844, 44), ("pants", 0x3BE67C, 46)):
        t[key] = [{"name": name(o), "stats": [[rom[o + a], u16(o + a + 2)] for a in (6, 10)
                                              if 100 <= rom[o + a] <= 103]}
                  for o in (at + i * 20 for i in range(count))]
    t["accessories"] = [name(0x3BEBB8 + i * 8) for i in range(7)]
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
            names.setdefault(ref, label)
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            target = node.targets[0] if isinstance(node, ast.Assign) else node.target
            if target.id in ("roomCount", "nonBlock", "beanstones"):
                constants[target.id] = ast.literal_eval(node.value)
    contents = {}
    for node in ast.walk(ast.parse((world / "Items.py").read_text())):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "ItemData":
            values = [a.value if isinstance(a, ast.Constant) else None for a in node.args]
            contents.setdefault(values[3], values[1])

    moved = {v: k for k, v in constants["beanstones"].items()}
    t["blocks"] = []
    for room, count in constants["roomCount"].items():
        start = ptr(0x51FA00 + (room - 1) * 4)
        start += 9 + (2 if rom[start] else 0)
        for k in range(count):
            at = start + 8 * k
            item = rom[at]
            t["blocks"].append({"room": room, "name": names.get(at) or names.get(moved.get(at)),
                                "holds": "Coins" if item <= 5 else contents.get(item, f"item {item:#x}")})
    # The randomizer watches these as bytes of work RAM. The saved flags start at 0x42F8.
    t["events"] = [{"flag": (address - 0x42F8) * 8 + bit, "name": names[ref]}
                   for address, mask, ref in constants["nonBlock"]
                   if address < 0x42F8 + 0x36C and ref in names
                   for bit in [mask.bit_length() - 1]]
    (HERE / "data/tables.json").write_text(json.dumps(t, indent=1) + "\n")
    print({k: len(v) for k, v in t.items()})


if __name__ == "__main__":
    main()
