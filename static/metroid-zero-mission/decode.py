#!/usr/bin/env python3
"""Decode a Metroid: Zero Mission (USA) cartridge save into data/save.json.

Usage: uv run decode.py [input/zero-mission.sav]

Layout from include/structs/save_file.h in https://github.com/metroidret/mzm.
"""
import hashlib, json, struct, sys
from pathlib import Path

HERE = Path(__file__).parent
SIZE = 0x1220                 # one file slot
BASE = {"main": 0x80, "backup": 0x80 + 3 * SIZE}
MAGIC = b"ZERO_MISSION_010"
WORLD = 0x300                 # exploration data inside a slot
LANGUAGES = ["Japanese", "Japanese (hiragana)", "English", "German", "French", "Italian", "Spanish"]
DIFFICULTIES = ["Easy", "Normal", "Hard"]
BEAMS = {0x01: "Long Beam", 0x02: "Ice Beam", 0x04: "Wave Beam", 0x08: "Plasma Beam",
         0x10: "Charge Beam", 0x80: "Bombs"}
SUITS = {0x40: "Morph Ball", 0x80: "Power Grip", 0x01: "Hi-Jump", 0x02: "Speed Booster",
         0x04: "Space Jump", 0x08: "Screw Attack", 0x10: "Varia Suit", 0x20: "Gravity Suit"}
ITEMS = {1: "missile", 2: "energy", 3: "superMissile", 4: "powerBomb"}
# Gained per tank on Easy, Normal and Hard (sTankIncreaseAmount).
PER_TANK = {"energy": [100, 100, 50], "missile": [5, 5, 2],
            "superMissile": [2, 2, 1], "powerBomb": [2, 2, 1]}
BOSSES = ["Kraid", "Mother Brain", "Ruins Test", "Mecha Ridley"]


def checksum_ok(block, at=0):
    words = list(struct.unpack(f"<{len(block) // 4}I", block))
    stored, inverse = words[at], words[at + 1]
    words[at], words[at + 1] = 0, 0xFFFFFFFF
    return sum(words) & 0xFFFFFFFF == stored and stored ^ inverse == 0xFFFFFFFF


def igt(b):
    """An in-game timer: hours, minutes, seconds, frames. All FF means unset."""
    if b == b"\xff" * 4:
        return None
    h, m, s, f = b
    return {"text": f"{h}:{m:02}:{s:02}", "frames": ((h * 60 + m) * 60 + s) * 60 + f}


def bits(value, names):
    return [name for bit, name in names.items() if value & bit]


def slot(f, tables):
    u16 = lambda o: struct.unpack_from("<H", f, o)[0]
    difficulty = f[0x3C]
    e = 0x19C
    beams, beams_on, suits, suits_on = f[e + 12:e + 16]
    maximum = {"energy": u16(e), "missile": u16(e + 2), "superMissile": f[e + 4], "powerBomb": f[e + 5]}
    current = {"energy": u16(e + 6), "missile": u16(e + 8), "superMissile": f[e + 10], "powerBomb": f[e + 11]}
    tanks = {k: (v - (99 if k == "energy" else 0)) // PER_TANK[k][difficulty] for k, v in maximum.items()}
    abilities = bin(suits).count("1") + bin(beams & 0x9F).count("1")

    # Collected items are stored area after area, four bytes each: room, type, x, y.
    counts = list(f[0x47:0x4F])
    at = WORLD + 0xC00
    areas = []
    broken = WORLD + 0x400
    for i, name in enumerate(tables["areas"]):
        items = []
        for _ in range(counts[i]):
            room, kind, x, y = f[at:at + 4]
            items.append({"room": room, "type": ITEMS.get(kind, "ability"), "x": x, "y": y})
            at += 4
        rows = struct.unpack_from("<32I", f, WORLD + 128 * i)
        # Broken blocks are x, y pairs. A pair starting with 0 names the room of those that follow.
        blocks, room = [], None
        for _ in range(f[0x3F + i]):
            x, y = f[broken:broken + 2]
            broken += 2
            if x == 0:
                room = y
            elif x != 0xFF:
                blocks.append({"room": room, "x": x, "y": y})
        areas.append({
            "name": name,
            "items": items,
            "tanks": {k: sum(it["type"] == k for it in items) for k in PER_TANK},
            "tank_totals": tables["tanks"][i],
            "map_tiles": sum(bin(r).count("1") for r in rows),
            "map_rows": [f"{r:08x}" for r in rows],
            # A hatch's bit starts at 1 and is cleared when the hatch is opened.
            "hatches_opened": sum(32 - bin(w).count("1")
                                  for w in struct.unpack_from("<8I", f, WORLD + 0xE00 + 32 * i)),
            "blocks": blocks,
            "map_downloaded": bool(f[e + 16] >> i & 1),
        })

    flags = struct.unpack_from("<8I", f, WORLD + 0xF00)
    events = [{"id": n, "name": name, "set": bool(flags[n // 32] >> (n % 32) & 1)}
              for n, name in enumerate(tables["events"]) if n]
    completed = f[0x18]
    best = []
    for i in range(12):
        t = igt(f[0x200 + 4 * i:0x204 + 4 * i])
        if t:
            best.append({"category": "100%" if i >= 6 else "any%",
                         "language": "English or European" if i % 6 >= 3 else "Japanese",
                         "difficulty": DIFFICULTIES[i % 3], "time": t["text"]})
    return {
        "difficulty": DIFFICULTIES[difficulty],
        "language": LANGUAGES[f[0x1A]],
        "time": igt(f[0x1FC:0x200]),
        "cleared_on": [f"{DIFFICULTIES[i % 3]}{' (hiragana)' if i > 2 else ''}"
                       for i in range(6) if completed >> i & 1],
        "time_attack_file": bool(f[0x3E]),
        "area": tables["areas"][f[0x1D]],
        "room": f[0x1E],
        "map_position": [f[0x20], f[0x21]],
        "maximum": maximum,
        "current": current,
        "tanks": tanks,
        "abilities": abilities,
        "percentage": abilities + sum(tanks.values()),
        "beams": [{"name": n, "on": bool(beams_on & b)} for b, n in BEAMS.items() if beams & b],
        "suit_items": [{"name": n, "on": bool(suits_on & b)} for b, n in SUITS.items() if suits & b],
        "suit": ["Power Suit", "Fully powered", "Suitless"][f[e + 18]],
        "areas": areas,
        "events": events,
        "boss_times": [{"boss": n, "time": t["text"]} for i, n in enumerate(BOSSES)
                       if (t := igt(f[0x230 + 4 * i:0x234 + 4 * i])) and t["frames"]],
        "best_times": best,
    }


def decode(data, tables, source="save"):
    assert len(data) == 0x8000, "a Zero Mission save is 32 KiB"
    assert b"ZeroMissionUSAver" in data[:0x80], "not a Zero Mission (USA) save"
    slots = []
    for n, letter in enumerate("ABC"):
        copies = {}
        for name, base in BASE.items():
            f = data[base + n * SIZE:][:SIZE]
            copies[name] = f if f[:16] == MAGIC and checksum_ok(f, 4) else None
        f = copies["main"] or copies["backup"]
        entry = {"slot": letter, "used": f is not None,
                 "copies_ok": {k: v is not None for k, v in copies.items()},
                 "copies_identical": copies["main"] == copies["backup"]}
        if f:
            entry.update(slot(f, tables))
        slots.append(entry)
    head = data[:0x40]
    last = data[0x6D80 + 0x16]
    return {
        "game": "Metroid: Zero Mission (USA)",
        "source": source,
        "sha256": hashlib.sha256(data).hexdigest(),
        "options": {
            "checksum_ok": checksum_ok(head),
            "gallery_pictures": [i for i in range(16) if struct.unpack_from("<H", head, 0x0C)[0] >> i & 1],
            "cleared_difficulties": [d for i, d in enumerate(DIFFICULTIES) if head[0x0E] >> i & 1],
            "time_attack_unlocked": bool(struct.unpack_from("<I", head, 0x18)[0] & 1),
            "fusion_link_pictures": bin(struct.unpack_from("<H", head, 0x14)[0]).count("1"),
        },
        "last_file": "ABC"[last] if last < 3 else None,
        "slots": slots,
    }


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/zero-mission.sav"
    tables = json.loads((HERE / "data/tables.json").read_text())
    out = decode(path.read_bytes(), tables, path.name)
    (HERE / "data/save.json").write_text(json.dumps(out, indent=1) + "\n")
    for s in out["slots"]:
        print(s["slot"], s.get("difficulty"), s.get("time", {}).get("text"),
              f"{s.get('percentage')}%", s.get("area"), s.get("cleared_on"))
    print(out["options"])


if __name__ == "__main__":
    main()
