#!/usr/bin/env python3
"""Reproduce every screenshot from power-on, on both releases.

Usage: uv run screens.py SNES.sfc GBA.gba SNES_EMU SNES9X_CORE.so GBA_EMU
SNES_EMU is emu.c beside this file (libretro); GBA_EMU is an mGBA driver with the same commands
(mGBA is found through LD_LIBRARY_PATH). Both run on copies, in a temporary folder.
"""
import os, shutil, struct, subprocess, sys, tempfile, zlib
from pathlib import Path

import layout

HERE = Path(__file__).parent

SNES_TITLE = ["run 600", "tap START 6 200", "tap START 6 200"]
SNES_HOUSE = SNES_TITLE + ["tap A 6 200", "tap A 6 400", "tap A 6 500"]
SNES = {
    "title": SNES_TITLE,
    "files": SNES_TITLE + ["tap A 6 200"],
    "menu": SNES_TITLE + ["tap A 6 200", "tap A 6 400"],
    "house": SNES_HOUSE,
    "outside": SNES_HOUSE + ["tap DOWN 90 200"],
    "items": SNES_HOUSE + ["tap DOWN 90 200", "tap START 6 200"],
    "map": SNES_HOUSE + ["tap DOWN 90 200", "tap X 6 300"],
}
GBA_START = ["run 600", "tap START 6 200", "tap A 6 300", "tap START 6 200"]
GBA_MENU = GBA_START + ["tap START 6 300"]
GBA_HOUSE = GBA_MENU + ["tap DOWN 6 60", "tap A 6 500"]
GBA = {
    "title": GBA_START,
    "menu": GBA_MENU,
    "house": GBA_HOUSE,
    "outside": GBA_HOUSE + ["tap DOWN 90 200"],
    "items": GBA_HOUSE + ["tap DOWN 90 200", "tap SELECT 6 200"],
}
# With the SNES file written into it, the same game needs one more press to reach the start menu
CROSSED_HOUSE = GBA_MENU + ["tap A 6 300", "tap DOWN 6 60", "tap A 6 500"]
CROSSED = {"house": CROSSED_HOUSE, "items": CROSSED_HOUSE + ["tap SELECT 6 200"]}


def png(ppm, out):
    head = ppm.read_bytes().split(b"\n", 3)
    w, h = map(int, head[1].split())
    px, rows = head[3], []
    for y in range(h):
        row = b"".join(px[i:i + 3] * 2 for i in range(y * w * 3, (y + 1) * w * 3, 3))
        rows += [b"\0" + row] * 2
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    out.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * 2, h * 2, 8, 2, 0, 0, 0))
                    + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


def main():
    snes_rom, gba_rom, snes_emu, core, gba_emu = (str(Path(a).resolve()) for a in sys.argv[1:])
    srm = (HERE / "input/alttp.srm").read_bytes()
    gba = (HERE / "input/alttp-gba.sav").read_bytes()
    crossed = layout.swap8(layout.snes_into_gba(layout.swap8(gba), srm[:0x500]))
    (HERE / "screens").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        rom = tmp / "game.gba"
        shutil.copy(gba_rom, rom)

        def shoot(name, args, save, data, steps):
            play = tmp / save
            play.write_bytes(data)
            shot = tmp / f"{name}.ppm"
            subprocess.run(args + [str(play)], input="\n".join(steps + [f"shot {shot}"]) + "\n",
                           text=True, check=True, capture_output=True)
            png(shot, HERE / f"screens/{name}.png")

        for name, steps in SNES.items():
            shoot(f"snes-{name}", [snes_emu, core, snes_rom], "play.srm", srm, steps)
        for name, steps in GBA.items():
            shoot(f"gba-{name}", [gba_emu, str(rom)], "game.sav", gba, steps)
        for name, steps in CROSSED.items():
            shoot(f"crossed-{name}", [gba_emu, str(rom)], "game.sav", crossed, steps)


if __name__ == "__main__":
    main()
