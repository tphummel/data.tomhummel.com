#!/usr/bin/env python3
# /// script
# dependencies = ["pillow"]
# ///
"""Take the report's screenshots from power-on, on scratch copies of the save.

Usage: cc emu.c -o emu -lmgba
       uv run screens.py --rom GAME.gb --emu ./emu
"""
import argparse, json, subprocess, tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).parent
TITLE = "run 400\ntap START 6 120\n"
PROFILE = TITLE + "tap START 6 120\n"
RECORDS = PROFILE + "tap A 6 60\ntap A 6 60\ntap A 6 90\n"
CONTINUE = "run 400\ntap START 6 40\n"
RESUMED = CONTINUE + "tap START 6 120\ntap START 6 8\n"
SHOTS = [
    ("continue", "resume", RESUMED,
     "The unfinished game, brought back by setting the resume flag on a copy of the save"),
    ("data", "cart1", PROFILE + "tap SELECT 6 90\n", "Profile 1 and its DATA panel"),
    ("records", "cart1", RECORDS, "The only record table with anything in it"),
    ("prompt", "resume", CONTINUE, "What the cartridge would have asked, had the game been paused"),
]


def resumable(data):
    """Set the resume flag and its three checksum copies, as pausing does."""
    a = bytearray(data)
    a[0xC05] = 1
    a[0x8FF] = a[0x9FF] = a[0xAFF] = sum(a[0xB00:0x1000]) & 0xFF
    return bytes(a)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", required=True)
    ap.add_argument("--emu", required=True)
    args = ap.parse_args()
    cart = (HERE / "input/cart1.sav").read_bytes()
    saves = {"cart1": cart, "resume": resumable(cart)}
    (HERE / "screens").mkdir(exist_ok=True)
    for name, which, steps, _ in SHOTS:
        with tempfile.TemporaryDirectory() as tmp:
            play, shot = Path(tmp) / "play.sav", Path(tmp) / "shot.ppm"
            play.write_bytes(saves[which])
            subprocess.run([args.emu, args.rom, str(play)], input=f"{steps}shot {shot}\n", text=True, check=True)
            image = Image.open(shot).crop((0, 0, 160, 144)).resize((480, 432), Image.NEAREST)
            image.save(HERE / f"screens/{name}.png", optimize=True)
    (HERE / "screens/captions.json").write_text(json.dumps([[n, c] for n, _, _, c in SHOTS], indent=1) + "\n")


if __name__ == "__main__":
    main()
