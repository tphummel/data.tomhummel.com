#!/usr/bin/env python3
"""Capture the report's screenshots by playing the save in mGBA via emu.c.

Usage: uv run screens.py --rom GAME.gba --emu ./emu   (build emu first, see emu.c)

Works on temporary copies of the ROM and save. Writes screens/*.png at 2x.
"""
import argparse
import os
import shutil
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

HERE = Path(__file__).parent

# From power-on: title, title menu, file select (cursor on file 1). Two presses of A load the file;
# SELECT opens the suitcase.
BOOT = ["run 600", "tap START 6 200"]
SELECT_FILE = BOOT + ["tap START 6 200", "tap A 6 200"]
RUNS = [
    SELECT_FILE + ["shot files", "tap A 10 60", "tap A 10 300", "shot ingame",
                   "tap SELECT 8 150", "tap DOWN 8 30", "tap DOWN 8 30", "tap A 8 90", "shot status",
                   "tap B 8 90", "tap UP 8 30", "tap UP 8 30", "tap A 8 90", "shot items",
                   "tap B 8 90", "tap DOWN 8 30", "tap DOWN 8 30", "tap DOWN 8 30", "tap A 8 120", "shot map"],
]


def png(ppm, out):
    """Convert an emulator PPM to a PNG, doubling each pixel."""
    head = ppm.read_bytes().split(b"\n", 3)
    w, h = map(int, head[1].split())
    px = head[3]
    raw = b""
    for y in range(h):
        row = b"\0" + b"".join(px[i:i + 3] * 2 for i in range(y * w * 3, (y + 1) * w * 3, 3))
        raw += row * 2
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    out.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * 2, h * 2, 8, 2, 0, 0, 0))
                    + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", required=True)
    ap.add_argument("--emu", required=True)
    args = ap.parse_args()
    emu = Path(args.emu).resolve()
    (HERE / "screens").mkdir(exist_ok=True)
    for commands in RUNS:
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            shutil.copyfile(args.rom, tmp / "game.gba")
            shutil.copyfile(HERE / "input/mario-luigi.sav", tmp / "play.sav")
            script = "".join(f"shot {c.split()[1]}.ppm\n" if c.startswith("shot ") else c + "\n"
                             for c in commands)
            subprocess.run([str(emu), "game.gba", "play.sav"], input=script.encode(), cwd=tmp,
                           env=os.environ, check=True, timeout=600)
            for shot in tmp.glob("*.ppm"):
                png(shot, HERE / "screens" / f"{shot.stem}.png")
                print(f"screens/{shot.stem}.png")


if __name__ == "__main__":
    main()
