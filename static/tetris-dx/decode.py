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


def decode(data, source="save"):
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
    first = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/cart1.sav"
    save = decode(first.read_bytes(), first.name)
    second = HERE / "input/cart2.sav"
    save["second_cartridge"] = examine_unformatted(second.read_bytes())
    (HERE / "data/save.json").write_text(json.dumps(save, indent=1) + "\n")
    print("wrote data/save.json")


if __name__ == "__main__":
    main()
