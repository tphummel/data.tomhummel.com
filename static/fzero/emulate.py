#!/usr/bin/env python3
"""Play the save in mGBA: capture the screenshots and watch the Championship ghost replay.

Usage: uv run emulate.py --rom GAME.gba --emu ./emu   (build emu from ../ffta/emu.c)

Works on temporary copies of the ROM and save. Writes screens/*.png and
data/replay.json: lap times and the car's position, read from memory, and how
well the buttons drawn on screen agree with the bytes stored in the save.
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

from savefile import GHOST, GHOST_END, STREAM

HERE = Path(__file__).parent
SAVE = HERE / "input/fzero.sav"
STEP, SAMPLES = 7, 1035          # position every STEP frames through the replay
SHOT_EVERY = 3                   # screenshot every third sample, for the buttons

BOOT = ["run 600", "tap START 6 200"]
BIGTOM = BOOT + ["tap UP 6 30", "tap A 6 200"]
CHAMPIONSHIP = BIGTOM + ["tap A 6 200"] + ["tap DOWN 4 20"] * 4 + ["tap A 6 200"]
# The screenshots, each from power-on.
SCREENS = [
    BOOT + ["shot files"],
    CHAMPIONSHIP + ["tap A 6 250", "tap A 6 250", "shot ghost"],
    BIGTOM + ["tap A 6 200", "tap A 6 250", "tap UP 6 150", "shot vermilion"],
    BIGTOM + ["tap DOWN 6 60", "tap A 6 200"] + ["tap DOWN 6 40"] * 4 + ["tap A 6 200", "tap A 6 200", "shot rankings"],
]
REPLAY = CHAMPIONSHIP + ["tap DOWN 4 20", "tap A 6 300", "tap A 6 100"]
PLAYER_POINTER = 0x03002B50      # points at the player's car in a race

# Where the replay draws each button, in screen pixels.
INDICATORS = {"A": (231, 68), "B": (211, 74), "Right": (26, 72), "Left": (6, 72), "Up": (16, 62),
              "Down": (16, 82), "R": (232, 6), "L": (8, 6)}
BITS = {"A": 1, "B": 2, "Right": 4, "Left": 8, "Up": 16, "Down": 32, "R": 64, "L": 128}


def emulate(args, commands, work):
    """Run one session from power-on and return what it printed."""
    shutil.copyfile(args.rom, work / "game.gba")
    shutil.copyfile(SAVE, work / "play.sav")
    script = "".join(f"shot {c.split()[1]}.ppm\n" if c.startswith("shot ") else c + "\n" for c in commands)
    return subprocess.run([str(Path(args.emu).resolve()), "game.gba", "play.sav"], input=script.encode(),
                          cwd=work, env=os.environ, check=True, timeout=900, capture_output=True).stdout.decode()


def ppm(path):
    head = path.read_bytes().split(b"\n", 3)
    w, h = map(int, head[1].split())
    return w, h, head[3]


def png(source, out):
    """Convert an emulator PPM to a PNG, doubling each pixel."""
    w, h, px = ppm(source)
    raw = b""
    for y in range(h):
        row = b"\0" + b"".join(px[i:i + 3] * 2 for i in range(y * w * 3, (y + 1) * w * 3, 3))
        raw += row * 2
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    out.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * 2, h * 2, 8, 2, 0, 0, 0))
                    + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def pressed(image):
    """The buttons lit on a replay frame: those with enough pink around their spot."""
    w, _, px = image
    lit = set()
    for key, (x, y) in INDICATORS.items():
        count = 0
        for j in range(y - 3, y + 4):
            for i in range(x - 3, x + 4):
                r, g, b = px[(j * w + i) * 3:(j * w + i) * 3 + 3]
                count += r > 200 and 60 < g < 190 and 120 < b < 230 and r - g > 60
        if count >= 8:
            lit.add(key)
    return lit


def match(stream, observed):
    """Find where in the stream the screenshots line up, and how many agree."""
    def score(start):
        pairs = [(stream[start + at], lit) for at, lit in observed if 0 <= start + at < len(stream)]
        return sum({k for k, v in BITS.items() if b & v} == lit for b, lit in pairs), len(pairs)
    best = max(range(-1500, 900), key=lambda s: (lambda n, t: n / t if t > 150 else 0)(*score(s)))
    agree, compared = score(best)
    return {"agreeing": agree, "compared": compared, "first_byte_at_frame": -best}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", required=True)
    ap.add_argument("--emu", required=True)
    args = ap.parse_args()
    (HERE / "screens").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for commands in SCREENS:
            emulate(args, commands, work)
        commands = list(REPLAY)
        for i in range(SAMPLES):
            commands += [f"run {STEP}", "peek 2012d60 8", "peek 2012db8 20"]
            if i % SHOT_EVERY == SHOT_EVERY - 1:
                commands.append(f"shot r{i:04d}")
            if i == 300:
                commands.append("shot replay")
        commands += ["run 30", f"peek {PLAYER_POINTER:x} 4", "shot finish"]
        lines = [line.split() for line in emulate(args, commands, work).splitlines()]
        for name in ("files", "ghost", "vermilion", "rankings", "replay", "finish"):
            png(work / f"{name}.ppm", HERE / "screens" / f"{name}.png")
        words = lambda line: struct.unpack(f"<{(len(line) - 1) // 4}I", bytes.fromhex("".join(line[1:])))
        assert words(lines[-1])[0] == 0x02012D60, "the car is not where expected"
        trace, laps = [], []
        for i in range(SAMPLES):
            x, y = words(lines[2 * i])
            laps = [t for t in words(lines[2 * i + 1]) if t]
            trace.append([round(x / 65536, 3), round(y / 65536, 3), len(laps)])
        observed = [((i + 1) * STEP, pressed(ppm(work / f"r{i:04d}.ppm")))
                    for i in range(SHOT_EVERY - 1, SAMPLES, SHOT_EVERY)]
    stream = SAVE.read_bytes()[GHOST + 0x10 + STREAM:GHOST_END].rstrip(b"\0")
    result = {"lap_totals": laps, "buttons": match(stream, observed), "trace_step_frames": STEP, "trace": trace}
    (HERE / "data/replay.json").write_text(json.dumps(result, separators=(",", ":")) + "\n")
    print("laps", laps, "buttons", result["buttons"])


if __name__ == "__main__":
    main()
