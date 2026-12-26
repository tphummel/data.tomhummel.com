#!/usr/bin/env python3
"""Read names, rooms, items, doors and the area maps from the ROM into data/tables.json.

Usage: uv run tables.py --rom GAME.sfc --disasm PATH/TO/sm_disassembly

The disassembly (github.com/InsaneFirebat/sm_disassembly) supplies the list of room header
addresses and their labels, which become the room names. Everything else comes from the ROM.
"""
import argparse, base64, hashlib, json, re, struct
from pathlib import Path

HERE = Path(__file__).parent
AREAS = ["Crateria", "Brinstar", "Norfair", "Wrecked Ship", "Maridia", "Tourian", "Ceres"]
ITEM_BASE = 0xEED7  # first item PLM; 21 kinds, 4 bytes each, then chozo orb and hidden sets
KINDS = ["Energy Tank", "Missiles", "Super Missiles", "Power Bombs", "Bombs", "Charge Beam", "Ice Beam",
         "Hi-Jump Boots", "Speed Booster", "Wave Beam", "Spazer", "Spring Ball", "Varia Suit", "Gravity Suit",
         "X-Ray Scope", "Plasma Beam", "Grappling Beam", "Space Jump", "Screw Attack", "Morphing Ball",
         "Reserve Tank"]
FORMS = ["in the open", "in a Chozo orb", "hidden in a block"]
DOORS = {**{0xC842 + 6 * i: "grey" for i in range(4)}, **{0xC85A + 6 * i: "yellow" for i in range(4)},
         **{0xC872 + 6 * i: "green" for i in range(4)}, **{0xC88A + 6 * i: "red" for i in range(4)},
         **{a: "eye" for a in (0xDB4C, 0xDB52, 0xDB5A, 0xDB60)}}
SAVE_PLM = 0xB76F
# Condition routine -> number of argument bytes before the 16-bit state pointer (0x8F bank).
CONDITIONS = {0xE5EB: 2, 0xE5FF: 0, 0xE612: 1, 0xE629: 1, 0xE640: 0, 0xE652: 0, 0xE669: 0, 0xE678: 0}
DEFAULT_STATE = 0xE5E6


class Rom:
    def __init__(self, data):
        self.d = data

    def pc(self, address):
        return (address >> 16 & 0x7F) * 0x8000 + (address & 0x7FFF)

    def read(self, address, n):
        at = self.pc(address)
        return self.d[at:at + n]

    def u8(self, address):
        return self.d[self.pc(address)]

    def u16(self, address):
        return struct.unpack("<H", self.read(address, 2))[0]

    def u24(self, address):
        return int.from_bytes(self.read(address, 3), "little")


def states(rom, room):
    """Addresses of every state block of a room header."""
    at, out = 0x8F0000 | room + 11, []
    while True:
        condition = rom.u16(at)
        at += 2
        if condition == DEFAULT_STATE:
            return out + [at]
        at += CONDITIONS[condition]
        out.append(0x8F0000 | rom.u16(at))
        at += 2


def plms(rom, state):
    at = 0x8F0000 | rom.u16(state + 20)
    while (kind := rom.u16(at)) != 0:
        yield kind, rom.u8(at + 2), rom.u8(at + 3), rom.u16(at + 4)
        at += 6


def words(label):
    label = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", label.replace("_", " "))
    fixes = {"Binstar": "Brinstar", "Elev": "Elevator", "E Tank": "Energy Tank", "ETank": "Energy Tank",
             "Save": "Save Station", "Map": "Map Station"}
    for a, b in fixes.items():
        label = re.sub(rf"\b{a}\b", b, label)
    return re.sub(r"\s+", " ", label).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", required=True)
    ap.add_argument("--disasm", required=True)
    args = ap.parse_args()
    data = Path(args.rom).read_bytes()
    rom = Rom(data)
    source = (Path(args.disasm) / "src/bank_8F.asm").read_text()
    headers = re.findall(r"^RoomHeader_(\w+):\s*;8F([0-9A-F]{4});", source, re.M)

    rooms, items, doors, saves = [], {}, {}, []
    for label, address in headers:
        a = int(address, 16)
        index, area, x, y, w, h = rom.read(0x8F0000 | a, 6)
        if area > 6 or "Debug" in label:
            continue
        n = len(rooms)
        rooms.append({"address": a, "name": words(label), "area": area, "x": x, "y": y, "w": w, "h": h})
        for state in states(rom, a):
            for kind, px, py, arg in plms(rom, state):
                cell = [x + px // 16, y + py // 16 + 1]
                k = (kind - ITEM_BASE) // 4
                if kind >= ITEM_BASE and (kind - ITEM_BASE) % 4 == 0 and k < 63:
                    items[arg] = {"bit": arg, "kind": KINDS[k % 21], "form": FORMS[k // 21], "room": n,
                                  "cell": cell}
                elif kind in DOORS and arg != 0xFFFF:
                    bit = arg & 0x1FF
                    doors[bit] = {"bit": bit, "colour": DOORS[kind], "room": n, "cell": cell}
                elif kind == SAVE_PLM and (s := {"area": area, "index": arg & 0xFF, "room": n}) not in saves:
                    saves.append(s)

    # Load stations: where each (area, station) number puts Samus. 14 bytes each.
    by_address = {r["address"]: i for i, r in enumerate(rooms)}
    stations = []
    for area in range(7):
        base = 0x800000 | rom.u16(0x80C4B5 + 2 * area)
        stations.append([by_address.get(rom.u16(base + 14 * i)) for i in range(19)])

    # Which bytes of each area's explored map are kept in the save.
    packing = []
    for area in range(7):
        count = rom.u8(0x818131 + area)
        start = rom.u16(0x818138 + 2 * area)
        offsets = rom.read(0x810000 | rom.u16(0x8182D6 + 2 * area), count)
        packing.append({"packed": start, "offsets": list(offsets)})

    maps = []
    for area in range(6):
        tiles = rom.read(rom.u24(0x82964A + 3 * area), 0x1000)
        station = rom.read(0x820000 | rom.u16(0x829717 + 2 * area), 0x100)
        maps.append({"tiles": base64.b64encode(tiles).decode(), "station": base64.b64encode(station).decode()})

    head = data[0x7FC0:0x7FE0]
    whole = sum(data[:0x200000]) + 2 * sum(data[0x200000:]) if len(data) == 0x300000 else sum(data)
    header = {"title": head[:21].decode("ascii").strip(), "bytes": len(data), "map_mode": head[0x15],
              "save_kib": 1 << head[0x18], "region": head[0x19], "version": head[0x1B],
              "checksum": struct.unpack_from("<H", head, 0x1E)[0], "checksum_computed": whole & 0xFFFF}

    out = {"header": header, "rom_sha256": hashlib.sha256(data).hexdigest(), "areas": AREAS, "rooms": rooms,
           "items": [items[k] for k in sorted(items)], "doors": [doors[k] for k in sorted(doors)],
           "save_stations": saves, "load_stations": stations, "map_packing": packing, "maps": maps,
           "gfx": base64.b64encode(rom.read(0xB68000, 0x4000)).decode(),
           "palette": base64.b64encode(rom.read(0xB6F000, 0x100)).decode()}
    (HERE / "data/tables.json").write_text(json.dumps(out) + "\n")
    print(len(rooms), "rooms", len(items), "items", len(doors), "doors", len(saves), "save stations")
    count = {}
    for i in items.values():
        count[i["kind"]] = count.get(i["kind"], 0) + 1
    print(count)


if __name__ == "__main__":
    main()
