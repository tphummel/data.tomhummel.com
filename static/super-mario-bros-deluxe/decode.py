#!/usr/bin/env python3
"""Decode a Super Mario Bros. Deluxe cartridge save into data/save.json.

Usage: uv run decode.py [SAVE.sav]

Offsets are file offsets: cartridge address minus 0xA000. Block layouts follow the save and
load routines in KarisaAdvynia/smbdx-disasm (bank 07).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
SIZE = 0x2000
FILES = ["Original file 1", "Original file 2", "Original file 3", "For Super Players"]
CAPTIONS, CAPTION_SIZE, CAPTION_COUNT = 0x425, 108, 44
# Blocks with a checksum: name, start, bytes summed, offset of the "written" flag (must be 1), offset of the sum.
BLOCKS = [(f"file{n}", 0x100 + 0x40 * n, 0x19, 0x118 + 0x40 * n, 0x119 + 0x40 * n) for n in range(4)] + [
    ("records", 0x200, 0xAB, 0x2AA, 0x2AB),
    ("challenge", 0x2AD, 0xC1, 0x36D, 0x36E),
    ("unlocks", 0x370, 0x50, 0x3BE, 0x3C0),
    ("boo", 0x3F2, 0x31, 0x422, 0x423)]
COLOURS = {4: "white", 5: "red", 6: "green", 7: "blue"}
BOO_COLOURS = ["white", "green", "pink", "black"]
AWARD_BITS = 31  # pictures in the album; the 32nd flag marks the album as complete


class NotASave(ValueError):
    pass


def word(data, at, size=2):
    return int.from_bytes(data[at:at + size], "little")


def level(n):
    return f"{n // 4 + 1}-{n % 4 + 1}"


def check(data, block):
    name, start, length, flag, at = block
    return data[flag] == 1 and sum(data[start:start + length]) == word(data, at)


def name_text(data):
    """Ranking names are (colour, tile) pairs; A is tile 0xDA, 0 is 0xD0, space is 0xF4."""
    out = ""
    for tile in data[1::2]:
        if 0xDA <= tile <= 0xF3:
            out += chr(ord("A") + tile - 0xDA)
        elif 0xD0 <= tile <= 0xD9:
            out += chr(ord("0") + tile - 0xD0)
        else:
            out += " " if tile == 0xF4 else "?"
    return out.rstrip()


def caption(data):
    """A caption is three lines of 18 (character, attribute) pairs."""
    table = {0: " ", 0xAE: "-", 0xC8: "'", 0xCA: "!", 0xCF: "."}
    table.update({1 + i: str(i) for i in range(10)})
    table.update({0x0B + i: chr(65 + i) for i in range(26)})
    table.update({0x25 + i: chr(97 + i) for i in range(26)})
    text = "".join(table.get(c, "?") for c in data[::2])
    return " ".join(part for part in (text[i:i + 18].strip() for i in range(0, 54, 18)) if part)


def bits(data, at):
    """Album flags, highest bit of the first byte first."""
    return [bool(data[at + i // 8] >> (7 - i % 8) & 1) for i in range(32)]


def game_file(data, n, ok):
    at = 0x100 + 0x40 * n
    e = data[at:at + 0x40]
    if not ok:
        return {"slot": n, "kind": FILES[n], "present": False}
    cleared = [level(4 * world + stage) for world in range(8) for stage in range(4) if e[0x11 + stage] >> world & 1]
    return {"slot": n, "kind": FILES[n], "present": True,
            "level": level(e[0]), "hard_mode": bool(e[1]), "lives": e[6],
            "clear_state": e[7], "cleared_levels": cleared,
            "super_players_high_score": word(e, 0x15, 3) * 10 if n == 3 else None,
            # Written by the game, zeroed when the file is loaded.
            "ignored": {"score": word(e, 2, 3) * 10, "coins": e[5], "furthest_screen": e[9],
                        "size": e[0x0F], "fire": e[0x10], "vine_room_bytes": list(e[0x0A:0x0F])}}


def decode(data, tables):
    data = bytes(data)
    if len(data) < SIZE or len(data) > 4 * SIZE or data[0x16C5:0x16CA] != b"XAHYE":
        raise NotASave("This is not a Super Mario Bros. Deluxe cartridge save.")
    data = data[:SIZE]
    checks = {block[0]: check(data, block) for block in BLOCKS}
    if not any(checks.values()):
        raise NotASave("No block in this save has a valid checksum.")
    save = {"checks": checks, "files": [game_file(data, n, checks[f"file{n}"]) for n in range(4)]}

    save["ranking"] = []
    if checks["records"]:
        for i in range(10):
            name = data[0x200 + 12 * i:0x20C + 12 * i]
            entry = {"place": i + 1, "name": name_text(name), "colour": COLOURS.get(name[0] & 7, "?"),
                     "score": word(data, 0x278 + 3 * i, 3) * 10, "level": level(data[0x296 + i]),
                     "hard_mode": bool(data[0x2A0 + i])}
            entry["from_factory"] = any(all(entry[k] == d[k] for k in ("name", "score", "level"))
                                        for d in tables["ranking_defaults"])
            save["ranking"].append(entry)

    save["challenge"] = []
    if checks["challenge"]:
        for i in range(32):
            score, target = word(data, 0x2AD + 3 * i, 3) * 10, tables["targets"][i]
            save["challenge"].append({"level": level(i), "score": score, "target": target,
                                      "red_coins": data[0x30D + i], "egg_medal": bool(data[0x32D + i]),
                                      "score_medal": bool(data[0x34D + i])})

    if checks["unlocks"]:
        album, seen = bits(data, 0x37C), bits(data, 0x380)
        save["unlocks"] = {
            "challenge_levels": [level(4 * world + stage) for world in range(8) for stage in range(4)
                                 if data[0x370 + stage] >> world & 1],
            "challenge_total": word(data, 0x374, 3) * 10,
            "super_players": bool(data[0x37B] & 1), "you_vs_boo": bool(data[0x37B] & 2),
            "title_picture": data[0x3BF]}
        save["album"] = [{"number": i, "unlocked": album[i], "viewed": seen[i]} for i in range(AWARD_BITS)]
    else:
        save["unlocks"], save["album"] = None, []

    save["races"] = []
    if checks["boo"]:
        for i in range(8):
            frames = word(data, 0x402 + 2 * i)
            default = tables["race_times"][i]
            colour = data[0x412 + 2 * i]
            save["races"].append({"level": level(i), "frames": frames, "default_frames": default,
                                  "seconds": round(frames / tables["frames_per_second"], 2),
                                  "beaten": frames != default,
                                  "boo": BOO_COLOURS[colour] if colour < 4 else "?",
                                  "goal_x": word(data, 0x3F2 + 2 * i),
                                  "next_frames": tables["boo_limits"][i][colour] if colour < 3 else None,
                                  "next_boo": BOO_COLOURS[colour + 1] if colour < 3 else None})

    captions = [caption(data[CAPTIONS + CAPTION_SIZE * i:CAPTIONS + CAPTION_SIZE * (i + 1)])
                for i in range(CAPTION_COUNT)]
    save["captions_edited"] = [i for i, (a, b) in enumerate(zip(captions, tables["captions"])) if a != b]
    for entry in save["album"]:
        number = entry["number"]
        # Pages 1 to 3 have a caption each; the two Bowser pages share one per page.
        entry["caption"] = captions[number if number < 23 else 23 + (number - 23) // 4]

    save["calendar"] = []
    for i in range(14):
        year = data[0x384 + 4 * i] << 8 | data[0x385 + 4 * i]
        if not year:
            continue
        month, day = data[0x386 + 4 * i], data[0x387 + 4 * i]
        date = f"{year:04}-{month:02}-{day:02}"
        save["calendar"].append({"date": date, "title": captions[30 + i], "mark": data[0x16B7 + i],
                                 "from_factory": date in tables["calendar_defaults"]})
    return save


def load_tables():
    return json.loads((HERE / "data/tables.json").read_text())


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/smbdx.sav"
    save = decode(path.read_bytes(), load_tables())
    (HERE / "data/save.json").write_text(json.dumps(save, indent=1) + "\n")
    print("checksums:", save["checks"])


if __name__ == "__main__":
    main()
