#!/usr/bin/env python3
"""Read the level names from your own ROM into data/tables.json.

Usage: uv run tables.py GAME.gba
"""
import hashlib, json, struct, sys
from pathlib import Path

HERE = Path(__file__).parent
ROM_SHA256 = "a8bb331a6f0ff7af4387df9ac8566ae395863c2f79a5a597528a64c8bff57941"
NAME_POINTERS = 0x2F9888   # LevelNamePtrs, one per level ID

# The part of the game's text encoding that level names use.
CHARS = {0xA0 + i: c for i, c in enumerate("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ")}
CHARS.update({0xD8 + i: c for i, c in enumerate("abcdefghijklmnopqrstuvwxyz")})
CHARS.update({0xD0: " ", 0x0A: "/", 0x26: ":", 0x2B: "'", 0x3F: ".", 0xC6: "?", 0xC7: "!", 0xC9: "-", 0xCF: ", ",
              0x37: ",", 0xF3: ".", 0xCC: "..."})
# Narrow forms of some letters, used to fit long lines.
CHARS.update(dict(zip(range(0x38, 0x3F), "eitrhfn")))


def text(rom, at):
    """A level name: FE x y starts a line, FD ends the name."""
    out = []
    while rom[at] != 0xFD:
        if rom[at] == 0xFE:
            out.append(" ")
            at += 3
            continue
        out.append(CHARS[rom[at]])
        at += 1
    return " ".join("".join(out).split())


def main():
    rom = Path(sys.argv[1]).read_bytes()
    assert hashlib.sha256(rom).hexdigest() == ROM_SHA256, "not the USA release this was written for"
    names = [text(rom, p - 0x08000000) for p in struct.unpack_from("<72I", rom, NAME_POINTERS)]
    (HERE / "data/tables.json").write_text(json.dumps({"level_names": names}, indent=1) + "\n")
    print(len(names), "names")


if __name__ == "__main__":
    main()
