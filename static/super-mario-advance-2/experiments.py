#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Set fields the three files never exercise, run the game, and read the result back.

Works on altered copies of the save in a temporary folder; the committed save is not touched.

    uv run experiments.py --rom GAME.gba --emu ./emu
"""
import argparse
import json
import struct
import sys

from decode import FILE_AT, FILE_SIZE, decode, reorder
from screens import CROPS, FILES, HERE, SAVE, altered, peeks, run

RAM = 0x03004220  # the loaded file
LOAD = FILES + ["tap A 6 400"]
# From the map: enter the level, wait, pause, move down to "Back" and choose it.
VISIT = ["tap A 6 600", "run 600", "tap START 6 60"] + ["tap DOWN 6 20"] * 3 + ["tap A 6 600"]

args = None
failures = []
tables = json.loads((HERE / "data/tables.json").read_text())
positions = json.loads((HERE / "data/positions.json").read_text())


def level(name):
    return next(v["id"] for v in tables["levels"] if v["name"] == name)


def check(what, got, want):
    print("ok  " if got == want else "FAIL", what, "" if got == want else f"(got {got}, want {want})")
    if got != want:
        failures.append(what)


def standing_at(at, *fields):
    """File A moved onto a level, then the given (offset, value) bytes set."""
    def edit(block):
        region, x, y = positions[str(at)]
        if region:
            x, y = x + CROPS[region][0], y + CROPS[region][1]
        for offset, value in ((0x8C, x), (0x8E, x), (0x90, y), (0x92, y), (0x94, x // 16),
                              (0x96, x // 16), (0x98, y // 16), (0x9A, y // 16), (0xA0, at)):
            struct.pack_into("<H", block, offset, value)
        block[0xDE] = region
        for offset, value in fields:
            block[offset] = value
    return altered(edit)


def read(save, commands, *fields):
    """The (offset, length) fields of the loaded file after running the commands."""
    out, _ = run(args, save, LOAD + commands + [f"peek {RAM + o:#x} {n}" for o, n in fields])
    found = peeks(out)
    return [found[RAM + o] for o, _ in fields]


def clock():
    plains = level("DONUT PLAINS 1")
    late = [(0xD8, 23), (0xD9, 59), (0xDA, 59)]

    def visit(save):
        days, time = read(save, VISIT, (0x9E, 2), (0xD8, 3))
        return days[0], tuple(time)

    days, time = visit(standing_at(plains))
    check("the clock advances on leaving a level", time > (0, 50, 44), True)
    days, time = visit(standing_at(plains, *late))
    check("past 24 hours, hours keep counting and days is hours / 24", (days, time[0]), (1, 24))
    front = 6 + level("FRONT DOOR")
    check("the clock is stopped once the Front Door is beaten",
          visit(standing_at(plains, (front, 0x80)))[1], (0, 50, 44))
    gnarly = level("GNARLY")
    check("the clock does not run in the Special Zone",
          visit(standing_at(gnarly, (6 + gnarly, 0x80)))[1], (0, 50, 44))


def placements():
    raw = reorder(SAVE.read_bytes())
    for place in (2, 3):
        data = bytearray(raw)
        block = data[0x100:0x100 + FILE_SIZE]
        for at in FILE_AT[0][0]:
            data[at * 8:at * 8 + FILE_SIZE] = b"\xff" * FILE_SIZE
        for at in FILE_AT[place][0]:
            data[at * 8:at * 8 + FILE_SIZE] = block
        head = bytearray(data[0x10:0x18])
        head[3] = place
        struct.pack_into("<H", head, 6, 0xFFFF - sum(head[:6]))
        data[0x10:0x18] = data[0x20:0x28] = head
        save = reorder(bytes(data))
        score, = read(save, [], (0x68, 4))
        ours = decode(save, tables, "moved")["files"][0]
        check(f"file A moved to place {place} loads in the game and the decoder",
              (struct.unpack("<I", score)[0] * 10, ours["score"]), (62200, 62200))


def scenes():
    opening, x = read(altered(lambda b: b.__setitem__(0xE9, 0xE9)), ["run 1200"], (0xE9, 1), (0x8C, 2))
    check("a waiting opening scene plays, clears its byte and puts Mario at Yoshi's House",
          (opening[0], x[0]), (0, 0x68))

    def all_goals(block):
        block[6:0x66] = bytes([0x8F]) * 0x60
        block[0xB2:0xC0] = b"\xff" * 14
        block[0xD5] = block[0xE6] = 96
        block[0xEA] = 1

    scene, = read(altered(all_goals), ["run 1500"], (0xEA, 1))
    check("a waiting all-goals scene is marked played (2)", scene[0], 2)


def main():
    global args
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True)
    parser.add_argument("--emu", required=True)
    args = parser.parse_args()
    clock()
    placements()
    scenes()
    print(f"{len(failures)} checks failed" if failures else "all experiments passed")
    sys.exit(bool(failures))


if __name__ == "__main__":
    main()
