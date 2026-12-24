#!/usr/bin/env python3
"""Sort the non-zero bytes of the save into classes, and list the unexplained ones.

Usage: uv run bytemap.py
"""
from collections import Counter
from pathlib import Path

from savefile import *

HERE = Path(__file__).parent
UNEXPLAINED = "unexplained"


def classify(data):
    """A label for each offset of the first copy, or None where nothing is mapped."""
    label = [None] * COPY

    def mark(start, length, kind):
        for i in range(start, start + length):
            assert label[i] is None, hex(i)
            label[i] = kind

    for start, _ in BLOCKS:
        mark(start, 16, "block header and checksums")
    mark(0x10, 2, "files in use, last selected")
    mark(NAMES, 18, "names")
    mark(MIXED_TIMES, COURSES * PLACES * 3, "rankings")
    mark(MIXED_LAPS, COURSES * 3, "rankings")
    mark(MIXED_NAMES, COURSES * PLACES * 6, "names")
    mark(MIXED_LAP_NAMES, COURSES * 6, "names")
    for i in range(3):
        at = SLOT + i * SLOT_SIZE
        mark(at + 0x10, 6, UNEXPLAINED)
        mark(at + 0x16, 4, "options, unlocks, circuits reached")
        mark(at + 0x1A, 20, "Grand Prix clears")
        mark(at + 0x2E, 1, "Championship clear count")
        mark(at + 0x2F, 1, UNEXPLAINED)
        mark(at + TIMES, COURSES * PLACES * 3, "rankings")
        mark(at + LAPS, COURSES * 3, "rankings")
    ghost = GHOST + 0x10
    mark(ghost, 2, "ghost time, name, machine, best lap")
    mark(ghost + 0x04, 9, "ghost time, name, machine, best lap")
    mark(ghost + 0x0E, 6, UNEXPLAINED)
    mark(ghost + 0x18, 2, "ghost time, name, machine, best lap")
    stream = data[ghost + STREAM:GHOST_END].rstrip(b"\0")
    mark(ghost + STREAM, len(stream), "ghost inputs")
    mark(COMMIT, 16, "block header and checksums")
    for i in range(COMMIT + 16, COPY):
        if data[i] == 0xFF:
            mark(i, 1, "filler")
    return label


def summary(data):
    """Non-zero bytes by class, ignoring filler."""
    label = classify(data)
    counts, loose = Counter(), []
    for i, kind in enumerate(label):
        if data[i] and kind != "filler":
            counts[kind or UNEXPLAINED] += 1
            if kind in (None, UNEXPLAINED):
                loose.append(i)
    return counts, loose


def main():
    counts, loose = summary((HERE / "input/fzero.sav").read_bytes()[:COPY])
    total = sum(counts.values())
    for kind, n in counts.most_common():
        print(f"{n:6}  {kind}")
    print(f"{total:6}  non-zero bytes in one copy")
    print("unexplained:", " ".join(f"0x{i:04x}" for i in loose))


if __name__ == "__main__":
    main()
