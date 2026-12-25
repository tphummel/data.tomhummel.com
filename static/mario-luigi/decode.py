#!/usr/bin/env python3
"""Decode a Mario & Luigi: Superstar Saga (US) cartridge save into data/save.json.

Usage: uv run decode.py [input/mario-luigi.sav]

Layout from src/menu/save.h, include/common.h and src/event/event.h in
https://github.com/jellees/mlss. METHODOLOGY.md describes it.
"""
import hashlib, json, struct, sys
from pathlib import Path

HERE = Path(__file__).parent
SIZE = 0x2000
HEADER, SLOT = 0x10, 0x6F8
# Offsets inside a slot's data, which starts four bytes into the slot.
STATE, FLAGS, HALFWORDS, BYTES, CLOCK = 0x1C, 0x1D8, 0x544, 0x5C4, 0x6EC
FLAG_BYTES, HALFWORD_COUNT, BYTE_COUNT = 0x36C, 64, 296
BLOCK_FLAG = 0x26C * 8          # first of the collected-block flags
BROTHERS = ["Mario", "Luigi"]
# Order of the six gains in the level-up table.
STATS = [("hp", "HP"), ("bp", "BP"), ("pow", "POW"), ("speed", "SPEED"), ("stache", "STACHE"), ("def", "DEF")]


class NotASave(Exception):
    pass


def flip(data):
    """EEPROM dumps hold each 8-byte block backwards."""
    return b"".join(data[i:i + 8][::-1] for i in range(0, len(data), 8))


def clock(frames):
    s = frames // 60
    return {"frames": frames, "text": f"{s // 3600}:{s // 60 % 60:02}"}


def brother(p, n, tables):
    u16 = lambda o: struct.unpack_from("<H", p, o)[0]
    level = p[0x30]
    exp = int.from_bytes(p[4:7], "little")
    rows = tables["levels"][n]
    fixed = {k: sum(r["gain"][i] for r in rows[:level]) for i, (k, _) in enumerate(STATS)}
    base = {"hp": u16(0x10), "bp": u16(0x16), "pow": u16(0x1A), "speed": u16(0x1E),
            "def": u16(0x22), "stache": u16(0x26)}
    total = {"hp": u16(0x12), "bp": u16(0x18), "pow": u16(0x1C), "speed": u16(0x20),
             "def": u16(0x24), "stache": u16(0x28)}
    gear = lambda i, key: tables[key][i]["name"] if i < len(tables[key]) else None
    abilities = (p[7] >> 2) | (u16(8) & 0x3F) << 3 | (u16(8) >> 6 & 0x3F) << 6
    return {
        "name": BROTHERS[n], "level": level, "exp": exp,
        "next": rows[level - 1]["next"] - exp if 0 < level < 99 else 0,
        "hp": u16(0x0E), "bp": u16(0x14), "base": base, "total": total,
        "level_table": fixed, "above_table": {k: base[k] - fixed[k] for k in base},
        "pants": gear(p[0x32], "pants"), "badge": gear(p[0x31], "badges"),
        "accessory": tables["accessories"][p[0x33]] if p[0x33] < 7 else None,
        "ability_bits": [i for i in range(9) if abilities >> i & 1],
        "attacks": [a for i, a in enumerate(tables["attacks"][n]) if a and abilities >> i & 1],
        "attacks_total": sum(bool(a) for a in tables["attacks"][n]),
    }


def slot(raw, number, used, tables):
    data = raw[4:0x6F4]
    out = {"slot": number, "used": used, "checksum_ok": used and raw[2:4] == b"AD" and raw[1] == sum(data) & 0xFF}
    if not out["checksum_ok"]:
        out["used"] = False
        return out
    head = struct.unpack_from("<I", data, 0)[0]
    leader = head >> 3 & 1
    room = struct.unpack_from("<H", data, 4 + 12 * leader)[0]
    state = data[STATE:FLAGS]
    flags = data[FLAGS:FLAGS + FLAG_BYTES]
    flag = lambda i: flags[i // 8] >> (i % 8) & 1
    bros = [brother(state[n * 0x3C:(n + 1) * 0x3C], n, tables) for n in (0, 1)]

    def counted(at, size, names):
        return [{"id": i, "name": names[i], "count": state[at + i]} for i in range(min(size, len(names)))
                if state[at + i] not in (0, 0xFF)]

    def gear(count_at, order_at, order_size, key):
        names = tables[key] if key == "accessories" else [x["name"] for x in tables[key]]
        order = []
        for i in state[order_at:order_at + order_size]:
            if i == 0xFF:
                break
            count = state[count_at + i]
            order.append({"id": i, "name": names[i], "held": 0 if count == 0xFF else count,
                          "worn_by": [b["name"] for b in bros
                                      if b[{"badges": "badge", "pants": "pants", "accessories": "accessory"}[key]] == names[i]]})
        return order

    blocks = [dict(b, area=tables["rooms"][b["room"]] or "Unnamed area", taken=bool(flag(BLOCK_FLAG + i)))
              for i, b in enumerate(tables["blocks"])]
    def places(kind, i):
        ids = tables["writers"][kind].get(str(i), [])
        return sorted({tables["rooms"][r] or "Unnamed area" for r in ids})

    halfwords = struct.unpack_from(f"<{HALFWORD_COUNT}H", data, HALFWORDS)
    out.update({
        "time": clock(struct.unpack_from("<I", data, CLOCK)[0]),
        "coins": struct.unpack_from("<H", state, 0x88)[0],
        "room": room, "location": tables["rooms"][room], "leader": BROTHERS[leader],
        "brothers": bros,
        "items": counted(0x8A, 0x20, tables["items"]),
        "beans": counted(0xAA, 4, tables["beans"]),
        "key_items": [tables["key_items"][i] for i in range(52) if state[0xB2 + i // 8] >> (i % 8) & 1],
        "badges": gear(0xBA, 0x13A, 0x38, "badges"),
        "pants": gear(0xF2, 0x172, 0x38, "pants"),
        "accessories": gear(0x12A, 0x1AA, 0x10, "accessories"),
        "blocks": blocks,
        "events": [{"name": e["name"], "set": bool(flag(e["flag"])), "areas": places("flags", e["flag"])}
                   for e in tables["events"]],
        # Flags that are neither blocks nor room objects, with the areas whose scripts write them.
        "story": [{"flag": i, "areas": places("flags", i)} for i in range(FLAG_BYTES * 8)
                  if flag(i) and not (0x960 <= i < 0x960 + 0x800 or BLOCK_FLAG <= i < BLOCK_FLAG + len(blocks))],
        "flags_set": sum(bin(b).count("1") for b in flags),
        "objects": [{"flag": int(i), "area": tables["rooms"][rooms[0]] or "Unnamed area", "set": bool(flag(int(i)))}
                    for i, rooms in sorted(tables["objects"].items(), key=lambda x: int(x[0]))],
        "variable_areas": {"halfwords": {i: places("halfwords", i) for i, v in enumerate(halfwords) if v},
                           "bytes": {i: places("bytes", i) for i, v in enumerate(data[BYTES:BYTES + BYTE_COUNT]) if v}},
        "variables": {"halfwords": {i: v for i, v in enumerate(halfwords) if v},
                      "bytes": {i: v for i, v in enumerate(data[BYTES:BYTES + BYTE_COUNT]) if v}},
    })
    return out


def decode(dump, tables, source):
    if len(dump) != SIZE:
        raise NotASave("wrong size")
    data = flip(dump)
    if data[:6] != b"MALRPG":
        raise NotASave("no MALRPG marker")
    record = data[0x1FF8:]
    options = data[8]
    return {
        "source": source, "sha256": hashlib.sha256(dump).hexdigest(),
        "options": {"easy_sleep": bool(options & 8), "rumble": bool(options & 16),
                    "auto_sleep": bool(options & 32), "checksum_ok": data[15] == sum(data[8:15]) & 0xFF},
        "mario_bros": {"top_score": struct.unpack_from("<I", record)[0], "second_value": record[4],
                       "checksum_ok": record[7] == sum(record[:7]) & 0xFF},
        "slots": [slot(data[HEADER + n * SLOT:HEADER + (n + 1) * SLOT], n + 1, bool(data[6] >> n & 1), tables)
                  for n in range(3)],
    }


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/mario-luigi.sav"
    tables = json.loads((HERE / "data/tables.json").read_text())
    save = decode(path.read_bytes(), tables, path.name)
    (HERE / "data").mkdir(exist_ok=True)
    (HERE / "data/save.json").write_text(json.dumps(save, indent=1) + "\n")
    print(f"wrote data/save.json: {sum(s['used'] for s in save['slots'])} files")


if __name__ == "__main__":
    main()
