#!/usr/bin/env python3
"""Decode a Super Mario Advance (USA, Europe) cartridge save into data/save.json.

Usage: uv run decode.py [input/sma.sav]

Layout worked out from the game's save routines (0x0802687C to 0x08028764), found
with the help of the disassembly at https://github.com/Normmatt/sma.
"""
import hashlib, json, struct, sys
from pathlib import Path

HERE = Path(__file__).parent
SIZE = 0x200                      # 4 Kbit EEPROM: 64 blocks of 8 bytes
MAGIC = b"AMAE"
SHARED = (0x10, 0x98, 0x10)       # first copy, second copy, length
RECORDS = [(0x20, 0xA8), (0x48, 0xD0), (0x70, 0xF8)]
RECORD = 40
LEVELS = [f"{w}-{n}" for w in range(1, 8) for n in range(1, 4) if (w, n) != (7, 3)]
CHARACTERS = ["Mario", "Peach", "Toad", "Luigi"]   # the game's own numbering
DEFAULTS = {"smb2_top_score": 10000, "mario_bros_top_score": 20000, "mario_bros_highest_phase": 3}


def swap(data):
    """Reverse each 8-byte EEPROM block: the dump's order to the game's, and back."""
    return b"".join(data[i:i + 8][::-1] for i in range(0, len(data), 8))


def normalise(data):
    """The 512 bytes as the game holds them in memory, whichever byte order the dump uses."""
    assert len(data) >= SIZE, "a Super Mario Advance save is 512 bytes"
    data = bytes(data[:SIZE])
    if data[:4] == MAGIC:
        return data, False
    data = swap(data)
    assert data[:4] == MAGIC, "not a Super Mario Advance save"
    return data, True


def pick(m, first, second, length, stored):
    """The copy the game would load: the first whose byte sum matches the header."""
    copies = [m[first:first + length], m[second:second + length]]
    ok = [sum(c) == stored for c in copies]
    block = copies[0] if ok[0] else copies[1] if ok[1] else None
    return block, {"first": ok[0], "second": ok[1], "identical": copies[0] == copies[1]}


def record(r):
    number = lambda o, n: int.from_bytes(r[o:o + n], "little")
    eggs, coins, cleared = number(0, 5), number(0x10, 13), number(0x1D, 3)
    levels = []
    for i, name in enumerate(LEVELS):
        c = coins >> (5 * i) & 0x1F
        levels.append({"name": name, "cleared": bool(cleared >> i & 1),
                       "ace_coins": [n + 1 for n in range(5) if c >> n & 1],
                       "yoshi_eggs": [n + 1 for n in range(2) if eggs >> (2 * i + n) & 1]})
    at = r[0x20]
    return {"current_level": LEVELS[at] if at < len(LEVELS) else str(at),
            "game_cleared": bool(r[0x22]),
            "score": number(0x0C, 4) * 10,
            "lives": r[0x21],
            "levels_cleared": sum(v["cleared"] for v in levels),
            "ace_coins": sum(len(v["ace_coins"]) for v in levels),
            "yoshi_eggs": sum(len(v["yoshi_eggs"]) for v in levels),
            "levels_by_character": {name: r[8 + i] for i, name in enumerate(CHARACTERS)},
            "levels": levels}


def decode(data, source="save"):
    m, swapped = normalise(data)
    sums = struct.unpack_from("<4H", m, 4)
    block, shared_copies = pick(m, *SHARED, sums[0])
    shared = None
    if block:
        top, bros, phase = struct.unpack_from("<IIB", block)
        shared = {"smb2_top_score": top * 10, "mario_bros_top_score": bros, "mario_bros_highest_phase": phase}
    files = []
    for n, letter in enumerate("ABC"):
        block, copies = pick(m, *RECORDS[n], RECORD, sums[n + 1])
        entry = {"file": letter, "valid": block is not None, "used": bool(block and any(block)),
                 "checksum": sums[n + 1], "copies": copies}
        if entry["used"]:
            entry.update(record(block))
        files.append(entry)
    return {"game": "Super Mario Advance (USA, Europe)", "source": source,
            "sha256": hashlib.sha256(bytes(data)).hexdigest(), "size": len(data), "blocks_reversed": swapped,
            "shared": shared, "shared_checksum": sums[0], "shared_copies": shared_copies, "files": files}


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/sma.sav"
    out = decode(path.read_bytes(), path.name)
    (HERE / "data/save.json").write_text(json.dumps(out, indent=1) + "\n")
    print(out["shared"])
    for f in out["files"]:
        print(f["file"], {k: v for k, v in f.items() if k not in ("levels", "file")})


if __name__ == "__main__":
    main()
