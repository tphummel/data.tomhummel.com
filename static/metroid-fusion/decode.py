#!/usr/bin/env python3
"""Decode a Metroid Fusion (USA, Australia) cartridge save into data/save.json.

Usage: uv run decode.py [input/fusion.sav]

Layout worked out from the save routines (asm/disasm_0x0807eea4.s) in
https://github.com/metroidret/mf.
"""
import hashlib, json, struct, sys
from pathlib import Path

HERE = Path(__file__).parent
SIZE = 0x1200                  # one copy of one file
FIRST = 0x200                  # each file is stored twice, one copy after the other
MAGIC = b"MetroidEpisode4A"
BEAMS = {0x01: "Charge Beam", 0x02: "Wide Beam", 0x04: "Plasma Beam", 0x08: "Wave Beam", 0x10: "Ice Beam"}
WEAPONS = {0x01: "Missiles", 0x02: "Super Missiles", 0x04: "Ice Missiles", 0x08: "Diffusion Missiles",
           0x10: "Bombs", 0x20: "Power Bombs"}
SUITS = {0x40: "Morph Ball", 0x01: "Hi-Jump", 0x02: "Speed Booster", 0x04: "Space Jump",
         0x08: "Screw Attack", 0x10: "Varia Suit", 0x20: "Gravity Suit", 0x80: "SA-X suit"}
ITEMS = {1: "missile", 2: "energy", 3: "powerBomb"}


def bits(value):
    return bin(value).count("1")


def checksum_ok(block):
    words = list(struct.unpack(f"<{len(block) // 4}I", block))
    stored, inverse = words[4], words[5]
    words[4], words[5] = 0, 0xFFFFFFFF
    return sum(words) & 0xFFFFFFFF == stored and stored ^ inverse == 0xFFFFFFFF


def clock(b):
    h, m, s, f = b
    return {"text": f"{h}:{m:02}:{s:02}", "frames": ((h * 60 + m) * 60 + s) * 60 + f}


def slot(f, tables):
    u16 = lambda o: struct.unpack_from("<H", f, o)[0]
    cur_e, max_e, cur_m, max_m = struct.unpack_from("<4H", f, 0xC4)
    cur_pb, max_pb, beams, weapons, suits, security, maps = f[0xCC:0xD3]
    maximum = {"energy": max_e, "missile": max_m, "powerBomb": max_pb}
    tanks = {"energy": max(0, (max_e - 99) // 100), "missile": max(0, (max_m - 10) // 5),
             "powerBomb": max(0, (max_pb - 10) // 2)}

    # Items are stored area after area, four bytes each: room, type, x, y.
    counts = list(f[0x58:0x60])
    broken = list(f[0x50:0x58])
    at = 0x300 + 0xC80
    areas = []
    block_at = 0x680
    for i, name in enumerate(tables["areas"]):
        items = []
        for _ in range(counts[i]):
            room, kind, x, y = f[at:at + 4]
            items.append({"room": room, "type": ITEMS[kind], "x": x, "y": y})
            at += 4
        rows = struct.unpack_from("<32I", f, 0x300 + 128 * i)
        # Broken blocks are room, x, y. Each area's list is padded to a multiple of four bytes.
        blocks = [{"room": f[o], "x": f[o + 1], "y": f[o + 2]}
                  for o in range(block_at, block_at + 3 * broken[i], 3)]
        block_at += (3 * broken[i] + 3) // 4 * 4
        areas.append({
            "name": name,
            "items": items,
            "tanks": {k: sum(it["type"] == k for it in items) for k in ITEMS.values()},
            "tank_totals": tables["tanks"][i],
            "map_tiles": sum(bits(r) for r in rows),
            "map_rows": [f"{r:08x}" for r in rows],
            "blocks": blocks,
            "map_downloaded": bool(maps >> i & 1),
        })
    reached = f[0x21]
    return {
        "cleared": bool(f[0x18]),
        "time": clock(f[0xE4:0xE8]),
        "area": tables["areas"][f[0x1D]],
        "room": f[0x1E],
        "maximum": maximum,
        "current": {"energy": cur_e, "missile": cur_m, "powerBomb": cur_pb},
        "tanks": tanks,
        "percentage": min(100, sum(tanks.values())),
        "abilities": f[0x20],
        "beams": [n for b, n in BEAMS.items() if beams & b],
        "weapons": [n for b, n in WEAPONS.items() if weapons & b],
        "suit_items": [n for b, n in SUITS.items() if suits & b],
        "security_level": security,
        "areas": areas,
        "story_step": reached,
        "story": [{"id": n, "name": name, "reached": n <= reached}
                  for n, name in enumerate(tables["events"]) if n],
        "station": {
            "atmospheric_stabilisers": bits(u16(0xD8)),
            "missile_gerons": bits(u16(0xDA)),
            "super_missile_gerons": bits(u16(0xDC)),
            "power_bomb_gerons": bits(u16(0xDE)),
            "gadoras": bits(u16(0xE0)),
            "missile_hatch_destroyed": bool(f[0xE2]),
            "water_lowered": bool(f[0xE3]),
        },
    }


def decode(data, tables, source="save"):
    assert len(data) == 0x8000, "a Metroid Fusion save is 32 KiB"
    assert b"MetroidAGB" in data[:0x100], "not a Metroid Fusion save"
    slots = []
    for n, letter in enumerate("ABC"):
        copies = {}
        for i, name in enumerate(("first", "second")):
            f = data[FIRST + (2 * n + i) * SIZE:][:SIZE]
            copies[name] = f if f[:16] == MAGIC and checksum_ok(f) else None
        f = copies["first"] or copies["second"]
        entry = {"slot": letter, "used": f is not None,
                 "copies_ok": {k: v is not None for k, v in copies.items()},
                 "copies_identical": copies["first"] == copies["second"]}
        if f:
            entry.update(slot(f, tables))
        slots.append(entry)
    last = data[0x7016]
    return {"game": "Metroid Fusion (USA, Australia)", "source": source,
            "last_file": "ABC"[last] if last < 3 else None,
            "sha256": hashlib.sha256(data).hexdigest(), "slots": slots}


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/fusion.sav"
    tables = json.loads((HERE / "data/tables.json").read_text())
    out = decode(path.read_bytes(), tables, path.name)
    (HERE / "data/save.json").write_text(json.dumps(out, indent=1) + "\n")
    for s in out["slots"]:
        if s["used"]:
            print(s["slot"], s["time"]["text"], f"{s['percentage']}%", s["area"], s["cleared"],
                  s["story_step"], s["story"][s["story_step"] - 1]["name"], s["station"])


if __name__ == "__main__":
    main()
