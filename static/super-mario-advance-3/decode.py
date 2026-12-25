#!/usr/bin/env python3
"""Decode a Super Mario Advance 3 save (8 KiB EEPROM) into data/save.json.

Usage: uv run decode.py [input/sma3.sav]

Layout from the save routines in KarisaAdvynia/sma3-disasm (asm/GameMode03.asm).
"""
import hashlib, json, struct, sys
from pathlib import Path

HERE = Path(__file__).parent
SIZE = 0x2000
# Offsets once each 8-byte block is put back in memory order. Each record has a copy 0x180 later.
HEADER, GLOBAL, FILES = (0x10, 0x20), 0x80, (0x100, 0x400, 0x700)
GLOBAL_SIZE, GLOBAL_BACKUP, FILE_SIZE, FILE_BACKUP = 0x18, 0x40, 0xF0, 0x180
ITEMS = {1: "+10 Stars", 2: "+20 Stars", 3: "POW Block", 4: "Full Eggs", 5: "Magnifying Glass",
         6: "Winged Cloud", 7: "Green Watermelon", 8: "Blue Watermelon", 9: "Red Watermelon"}
EGGS = {0x22: "flashing egg", 0x23: "red egg", 0x24: "yellow egg", 0x25: "green egg", 0x26: "giant red egg",
        0x27: "key", 0x28: "baby Huffin Puffin"}
# Slot within a world's twelve level IDs.
KINDS = ["level"] * 8 + ["secret", "extra", "bonus", "controls"]
INTRO = 11   # level ID of the introduction, which sits in world 1's "controls" slot


def unscramble(data):
    """EEPROM is dumped with each 8-byte block reversed."""
    return b"".join(data[i:i + 8][::-1] for i in range(0, len(data), 8))


def header(mem, at):
    """A record of which location each save record currently lives in."""
    block = mem[at:at + 8]
    magic, = struct.unpack_from("<H", block)
    check, = struct.unpack_from("<H", block, 6)
    return {"ok": magic == 0xD969 and check == 0xFFFF - sum(block[:6]), "where": list(block[2:6])}


def global_record(mem, at):
    r = mem[at:at + GLOBAL_SIZE]
    stored, = struct.unpack_from("<H", r, 8)
    ok = r[:8] == b"SMA3MWE0" and stored == (sum(r[:8]) + sum(r[10:])) & 0xFFFF
    high, = struct.unpack_from("<I", r, 0x0C)
    phase, flags, last, spare, stars = r[0x10:0x15]
    deaths, = struct.unpack_from("<H", r, 0x16)
    return {"ok": ok, "mario_bros": {"high_score": high, "best_phase": phase},
            "sleep": {"basic": bool(flags & 1), "auto": bool(flags & 2)}, "last_file": "ABC"[last] if last < 3 else None, "unnamed": spare,
            "best_stars": [w + 1 for w in range(6) if stars >> w & 1], "best_death_count": deaths}


def checksum(r):
    words = struct.unpack("<120H", r)
    return (sum(words) - words[2]) & 0xFFFF


def level(r, number, names):
    score, flags = r[0x2E + 2 * number], r[0x2F + 2 * number]
    world, slot = divmod(number, 12)
    return {"id": number, "world": world + 1, "kind": "intro" if number == INTRO else KINDS[slot],
            "name": names[number], "label": f"{world + 1}-{slot + 1}" if slot < 8 else KINDS[slot].capitalize(),
            "score": score, "flags": flags, "unlocked": bool(flags), "cleared": bool(flags & 0x0F)}


def flower_range(score):
    """Flowers are worth 10 each (5 a level); stars give at most 30 and red coins 20."""
    return max(0, (score - 50 + 9) // 10), min(5, score // 10)


def game_file(mem, index, names):
    at = FILES[index]
    r, copy = mem[at:at + FILE_SIZE], mem[at + FILE_BACKUP:at + FILE_BACKUP + FILE_SIZE]
    half = lambda offset: struct.unpack_from("<H", r, offset)[0]
    ok = lambda x: x[:4] == b"AYE0" and struct.unpack_from("<H", x, 4)[0] == checksum(x)
    out = {"slot": "ABC"[index], "used": False, "copies_ok": {"main": ok(r), "backup": ok(copy)},
           "copies_identical": r == copy, "checksum": f"0x{half(4):04X}"}
    if not out["copies_ok"]["main"]:
        if not out["copies_ok"]["backup"]:
            return out
        r = copy
    worlds = []
    for w in range(6):
        levels = [level(r, w * 12 + s, names) for s in range(12)]
        for entry in levels:
            if entry["cleared"] and entry["kind"] in ("level", "secret", "extra"):
                entry["flowers_between"] = list(flower_range(entry["score"]))
        worlds.append({"number": w + 1, "total": sum(e["score"] for e in levels[:10]), "levels": levels})
    items = [b for b in r[0x12:0x2D] if b]
    eggs = [half(0xC8 + 2 * i) for i in range(min(half(0x0E) // 2, 6))]
    out.update({
        "used": bool(r[0xD8]), "lives": half(0x06), "coins": half(0x08),
        "controls": "Hasty" if half(0x0A) else "Patient",
        "tutorial_messages": {"grab Baby Mario": bool(half(0x0C) & 0x80), "first flower": bool(half(0x0C) & 0x40),
                              "first checkpoint": bool(half(0x0C) & 0x20)},
        "inventory": [ITEMS.get(b & 0x0F, f"item {b}") for b in items],
        "eggs_carried": [EGGS.get(e, f"sprite {e:#x}") for e in eggs],
        "deaths": half(0xD4), "perfect_cutscene_seen": bool(r[0xD9]),
        "last_level": names[half(0x10)] if half(0x10) < 72 else None,
        "map_cursor": {"world": half(0xC4) // 2 + 1, "position": half(0xC6) // 2 + 1},
        "intro_cleared": bool(r[0x2F + 2 * INTRO] & 0x0F),
        "worlds": worlds,
    })
    playable = [e for w in worlds for e in w["levels"] if e["kind"] in ("level", "secret", "extra")]
    out["cleared_counts"] = {k: sum(e["cleared"] for e in playable if e["kind"] == k)
                             for k in ("level", "secret", "extra")}
    out["perfect_levels"] = sum(e["score"] == 100 for e in playable)
    out["total_points"] = sum(w["total"] for w in worlds)
    return out


def decode(data, tables, source="save"):
    assert len(data) == SIZE, "not an 8 KiB save"
    mem = unscramble(data)
    headers = [header(mem, at) for at in HEADER]
    assert any(h["ok"] for h in headers), "no save header"
    status = next(h["where"] for h in headers if h["ok"])
    # 1 is the normal location; the game moves a record only when writing it fails.
    assert all(w in (0, 1) for w in status), "a record has been moved to a spare location"
    copies = [global_record(mem, GLOBAL), global_record(mem, GLOBAL + GLOBAL_BACKUP)]
    best = copies[0] if copies[0]["ok"] else copies[1]
    return {"source": source, "sha256": hashlib.sha256(data).hexdigest(),
            "header": {"copies_ok": [h["ok"] for h in headers], "record_location": status},
            "global": dict(best, copies_ok=[c["ok"] for c in copies],
                           copies_identical=mem[GLOBAL:GLOBAL + GLOBAL_SIZE]
                           == mem[GLOBAL + GLOBAL_BACKUP:GLOBAL + GLOBAL_BACKUP + GLOBAL_SIZE]),
            "slots": [game_file(mem, i, tables["level_names"]) for i in range(3)]}


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/sma3.sav"
    tables = json.loads((HERE / "data/tables.json").read_text())
    save = decode(path.read_bytes(), tables, path.name)
    (HERE / "data/save.json").write_text(json.dumps(save, indent=1) + "\n")
    for s in save["slots"]:
        print(s["slot"], {k: s.get(k) for k in ("used", "total_points", "lives", "coins", "deaths")})
    print(save["global"])


if __name__ == "__main__":
    main()
