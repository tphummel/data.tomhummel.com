#!/usr/bin/env python3
"""Decode a Tetris DX save (8 KiB of cartridge RAM).

Usage: uv run decode.py            # input/cart1.sav and cart2.sav -> data/save.json

Offsets below are file offsets; add 0xA000 for the address on the Game Boy.
"""
import hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).parent
MAGIC = b"TETRISDXCOLOR200"
SIZE = 0x2000
CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ. !?/-"   # 0x80..0x9F; 0xA0..0xA9 are digits
BLANK = 0x7F
PIECES = "ITZSJLO"
TILES = {0x80: "O", 0x88: "L", 0x90: "J", 0x98: "T", 0xA0: "Z", 0xA8: "S",
         0xB0: "I", 0xB1: "I", 0xB2: "I", 0xB3: "I"}
MODES = ["Marathon", "Ultra", "40 Lines", "VS. COM"]
CLEARS = ["single", "double", "triple", "tetris"]
TICK = 64 / 59.7275   # the game's clock counts units of 64 frames

PROFILES = [0x1C80 + 0x80 * i for i in range(4)]     # three profiles and the guest
VS_RECORDS = [0x1E80 + 0x20 * i for i in range(6)]   # three local, three received
TABLE_BASE = {"Marathon": 0x1000, "Ultra": 0x1180}
FORTY_BASE = 0x1300                                  # + 0x180 per height
ENTRY = 38


def word(d, o):
    return d[o] | d[o + 1] << 8


def bcd(bs):
    """Big-endian packed decimal; None if a digit is out of range."""
    text = bytes(bs).hex()
    return int(text) if text.isdigit() else None


def char(c):
    if c == BLANK:
        return " "
    if 0x80 <= c <= 0x9F:
        return CHARS[c - 0x80]
    if 0xA0 <= c <= 0xA9:
        return str(c - 0xA0)
    return "?"


def name(bs):
    return "".join(map(char, bs)).strip()


def sealed(d, o, size):
    """A block is [sum][0xCB][data]; the sum covers everything after itself."""
    return d[o + 1] == 0xCB and sum(d[o + 1:o + size]) & 0xFF == d[o]


def seconds(ticks):
    return round(ticks * TICK, 1)


def stats(d, o):
    """The ten words kept for a game: clear counts, when each last happened, pieces, time."""
    w = [word(d, o + 2 * i) for i in range(10)]
    return {"clears": dict(zip(CLEARS, w[:4])), "last_clear_ticks": dict(zip(CLEARS, w[4:8])),
            "pieces": w[8], "ticks": w[9], "seconds": seconds(w[9])}


def percentages(games):
    """As the DATA screen shows them: each kind's share of all clears to one decimal,
    rounded up only when the next digit is 6 or more."""
    totals = {k: sum(g["clears"][k] for g in games) for k in CLEARS}
    events = sum(totals.values())
    def share(n):
        v = n * 10000 // events
        return (v // 10 + (v % 10 >= 6)) / 10

    return {k: share(totals[k]) if events else 0.0 for k in CLEARS}


def profile(d, i, names):
    o = PROFILES[i]
    ok = sealed(d, o, 0x80)
    count = min(d[o + 2], 5) if ok else 0
    history = [stats(d, o + 9 + 20 * g) for g in range(count)]
    power = word(d, o + 7) if ok else 0
    return {"slot": "Guest" if i == 3 else str(i + 1), "name": "GUEST" if i == 3 else names[i],
            "checksum_ok": ok, "games_counted": count,
            "total_lines": bcd(d[o + 3:o + 6][::-1]) if ok else 0,
            "power": power, "power_shown": power % 10000,
            "history": history, "percentages": percentages(history)}


def vs_record(d, i, names):
    o = VS_RECORDS[i]
    ok = sealed(d, o, 0x20)
    out = {"slot": i + 1, "kind": "profile" if i < 3 else "received", "checksum_ok": ok,
           "used": ok and any(d[o + 2:o + 0x18]), "name": names[i]}
    if ok:
        out["power"] = word(d, o + 2)
        out["totals"] = stats(d, o + 4)
    return out


def table(d, o, forty):
    if not sealed(d, o, ENTRY):
        return []
    rows = []
    for k in range(3):
        who = name(d[o + 2 + 8 * k:o + 10 + 8 * k])
        raw = d[o + 26 + 4 * k:o + 30 + 4 * k]
        if not any(raw):
            continue
        if forty:     # minutes, seconds, two unused bytes
            rows.append({"name": who, "time": f"{bcd(raw[:1]) or 0}:{bcd(raw[1:2]) or 0:02d}"})
        else:
            rows.append({"name": who, "score": bcd(raw)})
    return rows


def tables(d):
    out = []
    for mode, base in TABLE_BASE.items():
        for level in range(10):
            o = base + ENTRY * level
            out.append({"mode": mode, "level": level, "height": None, "offset": o, "rows": table(d, o, False)})
    for height in range(6):
        for level in range(10):
            o = FORTY_BASE + 0x180 * height + ENTRY * level
            out.append({"mode": "40 Lines", "level": level, "height": height, "offset": o, "rows": table(d, o, True)})
    return out


def queue_start(queue, rom_table):
    """Where in the ROM's piece order the queue begins (None if it does not)."""
    n = len(rom_table)
    for start in range(n):
        head = min(128, n - start)
        if queue[:head] == rom_table[start:start + head]:
            return start
    return None


def last_game(d, rom_table, profiles):
    """The game left in working memory, whether or not it was finished."""
    if not any(d[0xC20:0xC22]) and not any(d[0xC26:0xC2A]):
        return None
    live = stats(d, 0xC10)
    who = d[0xC09] & 0x0F
    score = int.from_bytes(d[0xC26:0xC2A], "little")
    lines = word(d, 0xC24)
    soft = word(d, 0xFB2)
    mode = d[0xC0A]
    level = d[0xC0B]
    by_clear = {k: live["clears"][k] * p * (level + 1) for k, p in zip(CLEARS, (40, 100, 300, 1200))}
    recorded = who < 4 and any(
        (g["pieces"], g["ticks"]) == (live["pieces"], live["ticks"]) for g in profiles[who]["history"])
    board = []
    for row in range(1, 19):   # row 0 is the hidden spawn row
        cells = d[0xD00 + 16 * row + 2:0xD00 + 16 * row + 12]
        board.append("".join(TILES.get(c, ".") for c in cells))
    queue = list(d[0xF00:0xF80])
    checks = d[0x8FF], d[0x9FF], d[0xAFF]
    want = sum(d[0xB00:0x1000]) & 0xFF
    return {
        "by_player": bool(d[0xC09] & 0x80), "profile": "Guest" if who == 3 else str(who + 1),
        "mode": MODES[mode] if mode < 4 else f"mode {mode}", "level": level, "height": d[0xC0C],
        "score": score, "score_shown": bcd(d[0xF89:0xF8D][::-1]), "lines": lines, "soft_drop": soft,
        "clear_points_at_start_level": by_clear,
        "clear_points": score - soft,
        **live,
        "clock_ticks": word(d, 0xC01), "clock_seconds": round((word(d, 0xC01) * 64 + d[0xC00]) / 59.7275, 1),
        "recorded_in_history": recorded,
        "resume_flag": d[0xC05],
        "resume_checksum_ok": bool(d[0xC05]) and set(checks) == {want},
        "current_piece": PIECES[d[0xF85]] if d[0xF85] < 7 else None,
        "next_piece": PIECES[d[0xF84]] if d[0xF84] < 7 else None,
        "board": board,
        "queue": "".join(PIECES[p] if p < 7 else "?" for p in queue),
        "queue_start": queue_start(queue, rom_table),
    }


def decode(data, rom_tables, source="save"):
    d = bytes(data)
    assert len(d) >= SIZE and d[:16] == MAGIC, "no Tetris DX header"
    d = d[:SIZE]
    names = [name(d[0x10 + 8 * i:0x18 + 8 * i]) for i in range(6)]
    profiles = [profile(d, i, names) for i in range(4)]
    return {
        "source": source, "sha256": hashlib.sha256(bytes(data)).hexdigest(), "size": len(data),
        "names": names, "name_lengths": list(d[0x40:0x46]), "leading_empty_profiles": d[0x46],
        "received_profiles": d[0x47],
        "profiles": profiles,
        "vs_records": [vs_record(d, i, names) for i in range(6)],
        "tables": tables(d),
        "last_game": last_game(d, rom_tables["queue_table"], profiles),
    }


def examine_unformatted(data):
    """What can be said about a dump with no header: is anything left in it?"""
    d = bytes(data[:SIZE])
    blocks = ([(o, 0x80) for o in PROFILES] + [(o, 0x20) for o in VS_RECORDS]
              + [(base + ENTRY * i, ENTRY) for base in [*TABLE_BASE.values(), *(FORTY_BASE + 0x180 * h for h in range(6))]
                 for i in range(10)])
    return {
        "sha256": hashlib.sha256(bytes(data)).hexdigest(), "size": len(data),
        "header_present": d[:16] == MAGIC,
        "header_bits_matching": sum(8 - bin(a ^ b).count("1") for a, b in zip(d, MAGIC)),
        "zero_bytes": d.count(0), "distinct_values": len(set(d)),
        "even_bits_set": round(sum(bin(b & 0x55).count("1") for b in d) / (4 * len(d)), 3),
        "odd_bits_set": round(sum(bin(b & 0xAA).count("1") for b in d) / (4 * len(d)), 3),
        "blocks_checked": len(blocks), "blocks_passing": sum(sealed(d, o, n) for o, n in blocks),
    }


def main():
    rom_tables = json.loads((HERE / "data/tables.json").read_text())
    first = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/cart1.sav"
    save = decode(first.read_bytes(), rom_tables, first.name)
    second = HERE / "input/cart2.sav"
    save["second_cartridge"] = examine_unformatted(second.read_bytes())
    (HERE / "data/save.json").write_text(json.dumps(save, indent=1) + "\n")
    print("wrote data/save.json")


if __name__ == "__main__":
    main()
