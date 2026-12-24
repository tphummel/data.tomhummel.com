#!/usr/bin/env python3
"""Capture each report's screenshots by playing the committed save in mGBA.

Usage: uv run screens.py --emu ./emu cotm=GAME.gba hod=GAME.gba aos=GAME.gba
(name any subset; build emu from ../ffta/emu.c, see the comment there)

Works on temporary copies of the ROM and save. Writes <game>/screens/*.png at 2x.
Every run starts from power-on, so the same inputs give the same pictures.
"""
import argparse
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "ffta"))
from screens import png  # noqa: E402

# Power-on to standing in the save room.
COTM = ["run 900", "tap START 4 200", "tap A 6 200", "tap A 6 200", "tap A 6 300"]
HOD = ["run 1800", "tap START 4 200", "tap START 4 200", "tap A 6 200"]
AOS = HOD


def aos_in_the_castle(save):
    """Aria's save sits in the Chaotic Realm, where the map screen is blank.
    Move a throwaway copy to the first save room (area 0, room 0x24), using the
    position the game itself falls back to."""
    b = bytearray(save)
    b[0x10 + 0x190 + 0x0A] = 0
    b[0x10 + 0x190 + 0x0B] = 0x24
    struct.pack_into("<4H", b, 0x10 + 0x430, 0, 0x30, 0x78, 0x9F)  # camera x, y, player x, y
    return bytes(b)


# game: (folder, [(commands, change to the save copy)]); "shot NAME" saves a picture.
GAMES = {
    "cotm": ("circle-of-the-moon", [
        (["run 900", "shot title"], None),
        (COTM + ["tap SELECT 6 120", "shot map"], None),
        (COTM + ["tap START 6 120", "shot status"], None),
        (COTM + ["tap RIGHT 200 60"] + ["tap RIGHT 45 0", "tap B 4 6", "tap B 4 10"] * 5
         + ["tap RIGHT 55 0", "tap B 4 0"] + ["run 2"] * 7 + ["shot action"], None),
    ]),
    "hod": ("harmony-of-dissonance", [
        (["run 1800", "shot title"], None),
        (["run 1800", "tap DOWN 6 40", "tap A 6 200", "tap DOWN 6 40", "tap A 6 120", "tap RIGHT 6 60",
          "shot boss-rush"], None),
        (HOD + ["tap SELECT 6 120", "shot map"], None),
        (HOD + ["tap START 6 120", "shot status"], None),
        (HOD + ["tap LEFT 60 0", "tap LEFT+A 30 0", "tap LEFT 120 100", "tap B 4 6", "tap B 4 6",
                "shot action"], None),
    ]),
    "aos": ("aria-of-sorrow", [
        (["run 1800", "shot title"], None),
        (AOS + ["tap START 6 120", "shot status"], None),
        (AOS + ["tap SELECT 6 120", "shot map"], aos_in_the_castle),
        (AOS + ["tap LEFT 120 150", "tap LEFT 60 10", "tap B 4 6", "shot action"], aos_in_the_castle),
    ]),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--emu", required=True)
    ap.add_argument("roms", nargs="+", metavar="game=ROM")
    args = ap.parse_args()
    emu = Path(args.emu).resolve()
    for game, rom in (r.split("=", 1) for r in args.roms):
        folder, runs = GAMES[game]
        out = HERE / folder / "screens"
        out.mkdir(exist_ok=True)
        save = (HERE / folder / f"input/{game}.sav").read_bytes()
        for commands, change in runs:
            with tempfile.TemporaryDirectory() as tmp:
                tmp = Path(tmp)
                shutil.copyfile(rom, tmp / "game.gba")
                (tmp / "play.sav").write_bytes(change(save) if change else save)
                script = "".join(c + ".ppm\n" if c.startswith("shot ") else c + "\n" for c in commands)
                subprocess.run([str(emu), "game.gba", "play.sav"], input=script.encode(), cwd=tmp,
                               check=True, timeout=600)
                for shot in tmp.glob("*.ppm"):
                    png(shot, out / f"{shot.stem}.png")
                    print(f"{folder}/screens/{shot.stem}.png")


if __name__ == "__main__":
    main()
