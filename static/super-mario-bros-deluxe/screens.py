# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Take the report's screenshots, each from power-on, on a throwaway copy of the save.

Usage: uv run screens.py --rom ROM.gbc --emu ./emu
"""
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).parent
MENU = ["run 900", "tap START 6 120"]
DOWN, RIGHT, UP, LEFT, A = (f"tap {k} 6 30" for k in ("DOWN", "RIGHT", "UP", "LEFT", "A"))
RECORDS = MENU + [DOWN] * 4
TOYBOX = RECORDS + [RIGHT] * 2
SHOTS = {
    "files": MENU + ["tap A 6 300"],
    "ranking": RECORDS + ["tap A 6 400"],
    "challenge": RECORDS + ["tap A 6 300", "tap RIGHT 20 200"],
    "album": RECORDS + [RIGHT, "tap A 6 240"] + ["tap RIGHT 6 90"] * 6,
    # Toy Box, calendar, 1999-5 to 2003-8, pick the 16th, open it.
    "datebook": TOYBOX + ["tap A 6 240", "tap A 6 300", LEFT] + [UP] * 4 + [RIGHT] + [UP] * 3 + [
        "tap A 6 90", "tap A 6 200", DOWN, DOWN, RIGHT, "tap A 6 250", "tap A 6 250"],
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", required=True)
    parser.add_argument("--emu", required=True)
    args = parser.parse_args()
    (HERE / "screens").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        for name, steps in SHOTS.items():
            play, shot = Path(work, "play.sav"), Path(work, "shot.ppm")
            shutil.copy(HERE / "input/smbdx.sav", play)
            subprocess.run([Path(args.emu).resolve(), args.rom, play], check=True, text=True,
                           input="\n".join(steps + [f"shot {shot}", ""]))
            Image.open(shot).resize((480, 432), Image.NEAREST).save(HERE / f"screens/{name}.png", optimize=True)
            print(name)


if __name__ == "__main__":
    main()
