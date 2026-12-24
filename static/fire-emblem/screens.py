#!/usr/bin/env python3
"""Take the screenshots in screens/ by playing a copy of the save in an emulator.

Usage: uv run screens.py --rom GAME.gba --emu ./emu
The driver is built from emu.c against libmgba.
"""
import argparse, json, shutil, struct, subprocess, tempfile, zlib
from pathlib import Path

import game

HERE = Path(__file__).parent


def png(ppm, scale=2):
    head = ppm.split(b"\n", 3)
    w, h = map(int, head[1].split())
    px = head[3]
    rows = []
    for y in range(h):
        row = b"".join(px[(y * w + x) * 3:(y * w + x) * 3 + 3] * scale for x in range(w))
        rows += [b"\0" + row] * scale
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * scale, h * scale, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--rom", required=True)
    args.add_argument("--emu", required=True)
    a = args.parse_args()
    (HERE / "screens").mkdir(exist_ok=True)
    for name, _, script in game.SCREENS:
        with tempfile.TemporaryDirectory() as tmp:
            rom, save, shot = Path(tmp) / "game.gba", Path(tmp) / "play.sav", Path(tmp) / "shot.ppm"
            shutil.copy(a.rom, rom)
            shutil.copy(HERE / "input" / game.SAVE_FILE, save)
            subprocess.run([str(Path(a.emu).resolve()), str(rom), str(save)],
                           input=script + f"shot {shot}\n", text=True, check=True, capture_output=True)
            (HERE / f"screens/{name}.png").write_bytes(png(shot.read_bytes()))
    (HERE / "screens/captions.json").write_text(json.dumps([[n, c] for n, c, _ in game.SCREENS], indent=1) + "\n")
    print(f"wrote {len(game.SCREENS)} screenshots")


if __name__ == "__main__":
    main()
