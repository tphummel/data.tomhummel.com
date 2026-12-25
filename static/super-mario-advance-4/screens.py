#!/usr/bin/env python3
"""Play both saves in mGBA: the report's screenshots and the game's own memory.

Usage: uv run screens.py --rom GAME.gba --emu ./emu   (build emu first, see emu.c)

Works on temporary copies. Writes screens/*.png at 2x and input/ram.json, the
game's copy of each file after loading it, which verify.py compares.
"""
import argparse
import json
import os
import shutil
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

HERE = Path(__file__).parent
TITLE = ["run 300", "tap START 6 200", "tap START 6 200"]
SELECT = TITLE + ["tap A 6 200", "tap A 6 200", "tap A 6 250"]
UP = {1: ["tap UP 6 40"] * 2, 2: ["tap UP 6 40"], 3: []}  # the cursor starts on file 3 in both saves
WORLD_E = SELECT + ["tap DOWN 6 40", "tap A 6 600", "tap A 6 300"]  # Level Card on the file select screen
PAD = ["tap RIGHT 6 120", "tap RIGHT 6 200", "tap A 6 300", "tap R 6 200", "tap A 6 300"]
SHOTS = [(2, TITLE + ["shot title"]), (2, SELECT + ["shot files-2"]),
         (2, SELECT + UP[1] + ["tap A 6 300", "tap A 6 600", "shot world"]),
         (2, WORLD_E + ["shot world-e"]), (2, WORLD_E + PAD + ["shot level-card"])]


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


def run(emu, rom, cart, commands):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        shutil.copyfile(rom, tmp / "game.gba")
        shutil.copyfile(HERE / f"input/cart-{cart}.sav", tmp / "play.sav")
        script = "".join(f"shot {c.split()[1]}.ppm\n" if c.startswith("shot ") else c + "\n" for c in commands)
        done = subprocess.run([str(emu), "game.gba", "play.sav"], input=script.encode(), cwd=tmp,
                              env=os.environ, check=True, timeout=600, capture_output=True)
        for shot in tmp.glob("*.ppm"):
            png(shot, HERE / "screens" / f"{shot.stem}.png")
            print(f"screens/{shot.stem}.png")
        return done.stdout.decode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", required=True)
    ap.add_argument("--emu", required=True)
    args = ap.parse_args()
    emu, rom = Path(args.emu).resolve(), Path(args.rom).resolve()
    (HERE / "screens").mkdir(exist_ok=True)
    for cart, commands in SHOTS:
        run(emu, rom, cart, commands)
    ram = {}
    for cart in (1, 2):
        for number in (1, 2, 3):
            out = run(emu, rom, cart, SELECT + UP[number] + ["tap A 6 300", "tap A 6 600", "peek 3002a60 796"])
            ram[f"cart-{cart}.sav file {number}"] = "".join(out.split()[1:])
    (HERE / "input/ram.json").write_text(json.dumps(ram, indent=1) + "\n")


if __name__ == "__main__":
    main()
