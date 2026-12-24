# /// script
# dependencies = ["capstone"]
# ///
"""Disassemble a range of the ROM, to check the code references in METHODOLOGY.md.

Usage: uv run disasm.py GAME.gba 13b9f8 13ba50    (file offsets, hex)
"""
import struct
import sys
from pathlib import Path

import capstone


def main():
    rom = Path(sys.argv[1]).read_bytes()
    at, end = int(sys.argv[2], 16), int(sys.argv[3], 16)
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    pool = set()  # literal words that follow the code which loads them
    while at < end:
        if at in pool:
            at += 4
            continue
        ins = next(md.disasm(rom[at:at + 4], 0x08000000 + at, 1), None)
        if not ins:
            print(f"{at:06x} .short {rom[at:at + 2].hex()}")
            at += 2
            continue
        args = ins.op_str
        if ins.mnemonic == "ldr" and "[pc" in args:
            off = int(args.split("#")[1].rstrip("]"), 0) if "#" in args else 0
            word = ((at + 4) & ~3) + off
            pool.add(word)
            args = f"{args.split(',')[0]}, ={struct.unpack_from('<I', rom, word)[0]:#x}"
        print(f"{at:06x} {ins.mnemonic} {args}")
        at += ins.size


if __name__ == "__main__":
    main()
