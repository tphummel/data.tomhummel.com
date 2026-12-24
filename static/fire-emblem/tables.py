#!/usr/bin/env python3
"""Copy the names and numbers the report needs out of the ROM into data/tables.json.

Usage: uv run tables.py --rom GAME.gba
"""
import argparse, hashlib, json
from pathlib import Path

import game
from romtext import message, u16, u32

HERE = Path(__file__).parent


def support_data(rom, pointer):
    if not 0x8000000 <= pointer < 0x8000000 + len(rom):
        return []
    o = pointer - 0x8000000
    return list(rom[o:o + rom[o + 21]]) if rom[o + 21] <= 7 else []


def build(rom):
    name = lambda at: message(rom, game, u16(rom, at))
    characters = {}
    for pid in range(1, 0x100):
        c = game.CHARS + 0x34 * (pid - 1)
        if rom[c + 4] != pid:
            continue
        s8 = lambda at: int.from_bytes(rom[at:at + 1], "little", signed=True)
        characters[pid] = {"level": s8(c + 11), "first_class": rom[c + 5], "base": [s8(c + 12 + i) for i in range(7)],
                           "growth": list(rom[c + 28:c + 35]), "name": name(c), "con": int.from_bytes(rom[c + 19:c + 20], "little", signed=True), "affinity": rom[c + 9],
                           "supports": support_data(rom, u32(rom, c + 0x2C))}
    classes = {}
    for jid in range(1, 0x80):
        c = game.CLASSES + 0x54 * jid
        if rom[c + 4] != jid:
            continue
        classes[jid] = {"base": [int.from_bytes(rom[c + 11 + i:c + 12 + i], "little", signed=True) for i in range(6)],
                        "promotion": list(rom[c + 34:c + 40]), "name": name(c), "con": rom[c + 17], "mov": rom[c + 18],
                        "caps": dict(zip(["hp", "pow", "skl", "spd", "def", "res", "con"], rom[c + 19:c + 26]))}
    items = {}
    for iid in range(1, 0x100):
        c = game.ITEMS + 0x24 * iid
        if rom[c + 6] != iid:
            continue
        items[iid] = {"name": name(c), "type": rom[c + 7], "uses": rom[c + 20], "unbreakable": bool(u32(rom, c + 8) & 8)}
    chapters = []
    for i in range(game.CHAPTER_COUNT):
        c = game.CHAPTERS + game.CHAPTER_STRIDE * i
        chapters.append({"title": name(c + 0x70), "alternate": name(c + 0x72)})
    talks = []
    at = game.SUPPORT_TALKS
    while True:
        a, b = (u16(rom, at), u16(rom, at + 2)) if game.SUPPORT_WIDE else (rom[at], rom[at + 1])
        if a in (0, 0xFFFF):
            break
        talks.append([a, b])
        at += game.SUPPORT_STRIDE
    nodes = []
    for i in range(game.NODE_COUNT):
        c = game.NODES + 0x20 * i
        nodes.append(name(c + 0x1C))
    tracks, at = [], game.SOUND_TABLE
    while u32(rom, at) != 0xFFFFFFFF:
        tracks.append({"song": u32(rom, at), "secret": bool(u32(rom, at + 8)), "name": message(rom, game, u32(rom, at + 12))})
        at += 16
    return {"tracks": tracks, "characters": characters, "classes": classes, "items": items, "chapters": chapters,
            "support_talks": talks, "nodes": nodes}


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--rom", required=True)
    rom = Path(args.parse_args().rom).read_bytes()
    assert rom[0xAC:0xB0] == game.ROM_CODE, "not the US release of this game"
    out = build(rom)
    out["rom_sha256"] = hashlib.sha256(rom).hexdigest()
    (HERE / "data").mkdir(exist_ok=True)
    (HERE / "data/tables.json").write_text(json.dumps(out, indent=1) + "\n")
    print({k: len(v) for k, v in out.items() if k != "rom_sha256"})


if __name__ == "__main__":
    main()
