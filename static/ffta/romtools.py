#!/usr/bin/env python3
"""Searches of the ROM's code used in the analysis.

Usage: uv run romtools.py GAME.gba callers c9574 13ae80   routines' call sites
       uv run romtools.py GAME.gba flags                  constant flag and variable numbers
       uv run romtools.py GAME.gba fields                 the unit field getter's table

Offsets are file offsets in hex. Code is searched up to 0x14C000.
"""
import collections
import struct
import sys
from pathlib import Path

END = 0x14C000
ACCESSORS = {0xC95D8: "test flag in a buffer", 0xC960C: "set flag in a buffer", 0xC9540: "test flag",
             0xC9574: "set flag", 0xC95A8: "read variable", 0xC95C0: "write variable"}
GETTER, TABLE = 0xC7EA4, 0xC7EC0


def call_target(rom, at):
    """Destination of a Thumb BL at this offset, or None."""
    a, b = struct.unpack_from("<HH", rom, at)
    if a & 0xF800 != 0xF000 or b & 0xF800 != 0xF800:
        return None
    off = ((a & 0x7FF) << 12) | ((b & 0x7FF) << 1)
    return at + 4 + off - (0x800000 if off & 0x400000 else 0)


def call_sites(rom, target):
    return [i for i in range(0, END, 2) if call_target(rom, i) == target]


def first_argument(rom, at):
    """The constant put in r0 shortly before a call, if it can be seen."""
    for k in range(2, 16, 2):
        h, after = struct.unpack_from("<HH", rom, at - k)
        if h & 0xFF00 == 0x2000:  # movs r0, #n, possibly followed by a shift
            return (h & 255) << ((after >> 6) & 31) if after & 0xF83F == 0 else h & 255
        if h & 0xFF00 == 0x4800:  # ldr r0, =constant
            return struct.unpack_from("<I", rom, ((at - k + 4) & ~3) + (h & 255) * 4)[0]
    return None


def main():
    rom = Path(sys.argv[1]).read_bytes()
    command = sys.argv[2]
    if command == "callers":
        for arg in sys.argv[3:]:
            sites = call_sites(rom, int(arg, 16))
            print(arg, len(sites), " ".join(f"{s:x}" for s in sites[:40]))
    elif command == "flags":
        for target, label in ACCESSORS.items():
            numbers = collections.Counter()
            sites = call_sites(rom, target)
            for s in sites:
                n = first_argument(rom, s)
                if n is not None and n <= 0x600:
                    numbers[n] += 1
            print(f"{label} ({target:x}): {len(sites)} calls, {len(numbers)} constant numbers")
            print("  " + " ".join(f"{n:x}:{c}" for n, c in sorted(numbers.items())))
    elif command == "fields":
        for field in range(0x45):
            entry = struct.unpack_from("<I", rom, TABLE + 4 * field)[0] - 0x08000000
            print(f"field {field:2} -> {entry:x}   (uv run disasm.py GAME.gba {entry:x} {entry + 12:x})")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
