#!/usr/bin/env python3
"""Play copies of the save in the emulator to test what the report says about the game.

Usage: uv run experiments.py --rom ROM.gbc --emu ./emu [NAME ...]

Every test works on a throwaway copy, some with bytes changed first. Player position, fire power
and the like are written straight into work RAM to reach places without playing to them.
"""
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

import decode

HERE = Path(__file__).parent
SAVE = (HERE / "input/smbdx.sav").read_bytes()
FAILED = []
ARGS = WORK = None


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""), flush=True)
    if not ok:
        FAILED.append(name)


def fix(save):
    """Recompute every block checksum after editing a copy."""
    for _, start, length, _, at in decode.BLOCKS:
        save[at:at + 2] = (sum(save[start:start + length]) & 0xFFFF).to_bytes(2, "little")
    return save


class Game:
    def __init__(self, save=SAVE, menu=True):
        self.path = WORK / "play.sav"
        self.path.write_bytes(bytes(save))
        self.p = subprocess.Popen([ARGS.emu, ARGS.rom, self.path], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True)
        if menu:
            self.run(900)
            self.tap("START", 120)

    def do(self, command):
        self.p.stdin.write(command + "\n")

    def run(self, frames):
        self.do(f"run {frames}")

    def tap(self, key, after=30, hold=6):
        self.do(f"tap {key} {hold} {after}")

    def keys(self, keys, frames):
        self.do(f"keys {keys}")
        self.run(frames)

    def peek(self, address, length):
        self.do(f"peek {address:x} {length}")
        self.p.stdin.flush()
        return bytes(int(v, 16) for v in self.p.stdout.readline().split()[1:])

    def get(self, address, length=1):
        return int.from_bytes(self.peek(address, length), "little")

    def poke(self, address, value, length=1):
        for i in range(length):
            self.do(f"poke {address + i:x} {value >> 8 * i & 255:x}")

    def sram(self):
        self.peek(0xC000, 1)  # wait for the commands sent so far
        return self.path.read_bytes()

    def close(self):
        self.p.stdin.close()
        self.p.wait()

    # Moving about.

    def god(self, height=None):
        """Big, fiery, unhurt and, with a height, held there."""
        self.do("release")
        for address, value in ((0xC1C5, 1), (0xC1CE, 1), (0xC1F3, 1), (0xFFAA, 0)):
            self.do(f"hold {address:x} {value:x}")
        if height is not None:
            self.do(f"hold ffa9 {height:x}")
            self.do("hold ffac 0")

    def x(self):
        return self.get(0xFFA7, 2)

    def walk(self, times=2):
        for _ in range(times):
            self.keys("RIGHT+B", 8)
            self.keys("RIGHT", 8)

    def step(self):
        """Walk a little, at whichever height gets furthest."""
        start, best, state = self.x(), None, WORK / "step.st"
        self.do(f"state {state}")
        for height in (144, 128, 160, 112, 176, 96, 64, 48):
            self.do(f"restore {state}")
            self.god(height)
            self.walk()
            if self.get(0xC1C1) in (0, 1) and (best is None or self.x() > best[0]):
                best = (self.x(), height)
            if best and best[0] - start >= 40:
                break
        self.do(f"restore {state}")
        self.god(best[1] if best else None)
        self.walk()
        if best and self.x() <= start + 1:
            self.do("hold ffa9 30")
            self.poke(0xFFA7, start + 24, 2)
            self.walk(1)
        self.run(2)

    def walk_to(self, x):
        for _ in range(200):
            if self.x() >= x or self.get(0xC1C1) not in (0, 1):
                break
            self.step()

    def flag(self, near, over, score=None, wait=1500, pause=120):
        """Cross the level, drop beyond the last stairs and walk into the flagpole."""
        self.walk_to(near)
        self.god(64)
        for _ in range(60):
            if self.x() >= over:
                break
            self.walk(1)
        self.do("release")
        self.keys("NONE", pause)
        if score is not None:
            self.poke(0xC17A, score // 10, 3)
        for i in range(100):
            self.keys("RIGHT+A" if i % 4 == 1 else "RIGHT", 10)
            if self.get(0xC1C1) not in (0, 1):
                break
        self.keys("NONE", wait)

    def original(self, slot):
        """Open an Original file and enter its level."""
        self.tap("A", 300)
        for _ in range(slot):
            self.tap("RIGHT", 60)
        self.tap("A", 300)
        self.tap("A", 500)

    def boo(self):
        """Start the You vs. Boo race on 1-1."""
        for _ in range(4):
            self.tap("DOWN")
        for key in ("RIGHT", "RIGHT", "UP"):
            self.tap(key)
        self.tap("A", 300)
        self.tap("A", 300)
        self.tap("A", 60)
        self.run(240)


def locked():
    """A copy with no level open in Challenge and no extra mode open."""
    save = bytearray(SAVE)
    save[0x370:0x374] = bytes(4)
    save[0x37B] = 0
    return fix(save)


def unlock():
    """Clearing 1-3 opens 1-3 and nothing else."""
    g = Game(locked())
    g.original(2)
    before = g.sram()[0x370:0x374]
    g.flag(2100, 2295)
    after = g.sram()[0x370:0x374]
    g.close()
    check("loading a file opens no level by itself", before == bytes(4), before.hex())
    check("finishing 1-3 opens exactly 1-3", after == bytes([0, 0, 1, 0]), after.hex())


def clear():
    """The file menu's Clear empties a file and leaves the open levels alone."""
    g = Game()
    g.tap("A", 300)
    for key, after in (("START", 120), ("DOWN", 60), ("A", 120), ("DOWN", 30), ("A", 300), ("DOWN", 30), ("A", 300)):
        g.tap(key, after)
    changed = [i for i, (a, b) in enumerate(zip(SAVE, g.sram())) if a != b]
    g.close()
    check("Clear changes only the file's in-use flag", changed == [0x118], [hex(i) for i in changed])


def pause_save():
    """What SAVE in the pause menu writes."""
    g = Game(locked())
    g.original(2)
    for address, value, length in ((0xC17A, 1234, 3), (0xC1F2, 42, 1), (0xC1C5, 1, 1), (0xC1CE, 1, 1)):
        g.poke(address, value, length)
    g.run(60)
    for key, after in (("START", 90), ("DOWN", 60), ("A", 200)):
        g.tap(key, after)
    f = g.sram()[0x180:0x19B]
    g.close()
    check("a save writes score, coins, size and fire",
          [int.from_bytes(f[2:5], "little") * 10, f[5], f[0x0F], f[0x10]] == [12340, 42, 1, 1], f.hex())


def thresholds():
    """Which modes a game over opens at each score."""
    for score, expected in ((99_990, 0), (100_000, 2), (299_990, 2), (300_000, 3)):
        g = Game(locked())
        g.original(2)
        g.poke(0xC17A, score // 10, 3)
        g.poke(0xC17F, 1)
        g.poke(0xFFA9, 400, 2)  # fall out of the level on the last life
        g.run(1200)
        flags = g.sram()[0x37B]
        g.close()
        check(f"game over with {score:,}: mode flags {expected}", flags == expected, flags)


def bowsers():
    """The album picture each world's Bowser gives when killed with fireballs.

    Worlds 4, 7 and 8 end in maze castles, so their fights happen in 1-4 with the game's
    level number changed just before the throw.
    """
    bits = [(2, 0x01)] + [(3, 0x80 >> i) for i in range(7)]
    for world, (byte, bit) in enumerate(bits, 1):
        save = bytearray(SAVE)
        for base in (0x37C, 0x380):
            save[base + 2] &= 0xFE
            save[base + 3] = 0
        direct = world not in (4, 7, 8)
        g = Game(fix(save))
        g.tap("DOWN")
        g.tap("A", 300)
        for _ in range(3):
            g.tap("RIGHT")
        for _ in range(world - 1 if direct else 0):
            g.tap("DOWN")
        g.tap("A", 240)
        g.tap("A", 400)

        def bowser():
            return next((i for i in range(15) if g.get(0xD00F + i) == 0x5D and g.get(0xD000 + i)), None)

        def bowser_x(i):
            return g.get(0xD02D + i) * 256 + g.get(0xD01E + i)

        for _ in range(150):
            found = bowser()
            if found is not None and bowser_x(found) - g.x() < 110:
                break
            g.step()
        g.do("release")
        g.run(20)
        if not direct:
            g.poke(0xC163, 4 * (world - 1) + 3)
        before = g.peek(0xC429, 4)
        g.god()
        for i in range(200):
            found = bowser()
            if found is not None:
                g.tap("RIGHT" if bowser_x(found) > g.x() else "LEFT", 2, 2)
            if i % 3 == 0:
                g.keys("A", 4 + i % 5 * 4)
            g.keys("NONE", 2)
            g.keys("B", 4)
            g.keys("NONE", 8)
            if g.peek(0xC429, 4) != before:
                break
        after = g.peek(0xC429, 4)
        g.close()
        gained = [(n, a ^ b) for n, (a, b) in enumerate(zip(before, after)) if a != b]
        how = "" if direct else " (level number changed)"
        check(f"world {world} Bowser{how}: picture flag byte {byte} bit {bit:#04x}", gained == [(byte, bit)],
              after.hex())


def boo_win():
    """Win the race on 1-1 quickly and see what is stored."""
    g = Game()
    g.boo()
    goal = g.get(0xC3B6, 2)
    x = g.x()
    while x < 4520 and g.get(0xC1C1) == 0:  # carry the player along; the camera follows
        x += 6
        g.god(32)
        g.poke(0xFFA7, x, 2)
        g.keys("RIGHT", 1)
    g.do("release")
    g.keys("NONE", 60)
    for i in range(100):
        g.keys("RIGHT+A" if i % 4 == 1 else "RIGHT", 10)
        if g.get(0xC1C1) not in (0, 1):
            break
    timer, end = g.get(0xC3AE, 2), g.x()
    g.keys("NONE", 540)
    s = g.sram()
    g.close()
    best = int.from_bytes(s[0x402:0x404], "little")
    check("the best time is the race's frame count", best == timer, f"saved {best}, timer {timer}")
    check("the stored goal is where the player finished", end == goal
          and int.from_bytes(s[0x3F2:0x3F4], "little") == goal, f"x {end}, goal {goal}")
    check("a fast win turns the 1-1 Boo black", s[0x412] == 3, s[0x412])


def boo_goal():
    """The goal position and best time set Boo's speed."""
    for goal in (4665, 2000):
        save = bytearray(SAVE)
        save[0x3F2:0x3F4] = goal.to_bytes(2, "little")
        g = Game(fix(save))
        g.boo()
        time = int.from_bytes(save[0x402:0x404], "little")
        speed = (g.get(0xC3B4, 2), g.get(0xC3B2, 2))
        g.close()
        check(f"goal {goal}: Boo moves (goal - 32) / best time", speed == divmod(goal - 32, time), speed)


def score_bar():
    """The first award, given when the Challenge score bar fills."""
    word = lambda data, at: int.from_bytes(data[at:at + 3], "little")

    def play(save):
        """Finish Challenge 1-1 with a better score and return the save afterwards."""
        g = Game(fix(save))
        g.tap("DOWN")
        g.tap("A", 300)
        g.tap("A", 300)
        g.tap("A", 400)
        g.run(60)
        g.flag(2900, 3100, score=34_000, pause=90)
        for i in range(20):
            g.run(150)
            if i % 3 == 2:
                g.tap("A", 30)
        s = g.sram()
        g.close()
        return s

    new = word(play(bytearray(SAVE)), 0x2AD)  # what 1-1 scores when played this way, over ten
    for target, given in ((1_159_990, False), (1_160_000, True)):
        save = bytearray(SAVE)
        put = lambda at, v: save.__setitem__(slice(at, at + 3), v.to_bytes(3, "little"))
        # Fill 7-2 to 8-4, which have no score, to make up the rest.
        extra = target // 10 - (word(save, 0x374) - word(save, 0x2AD) + new)
        for i in range(25, 32):
            put(0x2AD + 3 * i, extra // 7 + (extra % 7 if i == 25 else 0))
        put(0x374, word(save, 0x374) + extra)
        s = play(save)
        total = word(s, 0x374) * 10
        check(f"total {target:,}: award {'given' if given else 'not given'}",
              total == target and bool(s[0x37C] & 0x80) == given, f"total {total:,}, flags {s[0x37C]:#04x}")


TESTS = [unlock, clear, pause_save, thresholds, bowsers, boo_win, boo_goal, score_bar]


def main():
    global ARGS, WORK
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", required=True)
    parser.add_argument("--emu", required=True)
    parser.add_argument("names", nargs="*", help=", ".join(t.__name__ for t in TESTS))
    ARGS = parser.parse_args()
    ARGS.emu = str(Path(ARGS.emu).resolve())
    with tempfile.TemporaryDirectory() as work:
        WORK = Path(work)
        shutil.copy(ARGS.rom, WORK / "game.gbc")  # the emulator never touches the original
        ARGS.rom = str(WORK / "game.gbc")
        for test in TESTS:
            if not ARGS.names or test.__name__ in ARGS.names:
                test()
    raise SystemExit(f"{len(FAILED)} failed" if FAILED else 0)


if __name__ == "__main__":
    main()
