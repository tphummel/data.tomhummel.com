#!/usr/bin/env python3
"""Replace other people's names in the Mixed Rankings with GUEST 1, GUEST 2, ...

Usage: uv run sanitize.py ORIGINAL.sav input/fzero.sav

A name is kept only if one of the cartridge's own files has it. Checksums are
recomputed in both copies. Nothing else changes.
"""
import struct
import sys
from pathlib import Path

from savefile import *


def main():
    data = bytearray(Path(sys.argv[1]).read_bytes())
    own = {name(data, NAMES + 6 * i) for i in range(3)} | {""}
    guests = {}
    spots = [MIXED_NAMES + 6 * i for i in range(COURSES * PLACES)] + [MIXED_LAP_NAMES + 6 * i for i in range(COURSES)]
    for base in (0, COPY):
        for at in spots:
            who = name(data, base + at)
            if who not in own and not who.startswith("GUEST "):
                alias = guests.setdefault(who, f"GUEST {len(guests) + 1}")
                data[base + at:base + at + 6] = pack_name(alias)
        struct.pack_into("<II", data, base + GLOBAL + 8, *checksums(data, base + GLOBAL, base + GLOBAL_END))
        struct.pack_into("<II", data, base + COMMIT + 8, *commit_checksums(data, base))
    Path(sys.argv[2]).write_bytes(data)
    print(f"replaced {len(guests)} names")


if __name__ == "__main__":
    main()
