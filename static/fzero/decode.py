#!/usr/bin/env python3
"""Decode input/fzero.sav into data/save.json. No ROM is needed.

Usage: uv run decode.py input/fzero.sav
"""
import itertools
import json
import sys
from collections import Counter
from pathlib import Path

from savefile import *

HERE = Path(__file__).parent
MACHINES = ["Fire Ball", "Sly Joker", "Wind Walker", "J.B. Crystal", "Hot Violet",
            "Falcon Mk-II", "Silver Thunder", "The Stingray", "Fighting Comet", "Jet Vermilion"]
# Menu order of the machines.
ORDER = [4, 0, 3, 2, 1, 7, 6, 5, 8, 9]
CLASSES = ["Beginner", "Standard", "Expert", "Master"]
MODES = ["Grand Prix", "Training", "Link"]
# (series, [(index in the save's tables, area, circuit)]) in the order the game shows them.
SERIES = [
    ("Pawn", [(11, "Bianca City", "Stretch"), (8, "Stark Farm", "First"), (12, "Empyrean Colony", "Dash"),
              (14, "Stark Farm", "Second"), (3, "Cloud Carpet", "Long Jump")]),
    ("Knight", [(0, "Tenth Zone East", "Snake"), (1, "Beacon Port", "Crossroad"), (9, "Synobazz", "Explosive"),
                (15, "Ancient Mesa", "Split"), (18, "Stark Farm", "Third")]),
    ("Bishop", [(6, "Bianca City", "Tightrope"), (5, "Ancient Mesa", "Skating"), (10, "Crater Land", "Skid Zone"),
                (4, "Cloud Carpet", "Icarus"), (19, "Bianca City", "Ultimate")]),
    ("Queen", [(7, "Crater Land", "Loop"), (16, "Tenth Zone East", "Plummet"), (13, "Empyrean Colony", "Twist"),
               (2, "Fire Field", "Land Mine"), (17, "Fire Field", "Warrior")]),
    ("Championship", [(20, "Synobazz", "Championship")]),
]
# One byte per frame. A and B are the low two bits, as in the GBA's key register.
# Select and Start are left out, so the other six keys sit two bits lower.
BUTTONS = {"A": 1, "B": 2, "Right": 4, "Left": 8, "Up": 16, "Down": 32, "R": 64, "L": 128}


def entry(data, at, who=None):
    time, packed = u16(data, at), data[at + 2]
    if not time:
        return None
    e = {"time": time, "machine": MACHINES[packed >> 4], "mode": MODES[packed & 15]}
    if who:
        e["name"] = who
    return e


def table(data, times, laps, names=None, lap_names=None):
    courses = []
    for series, members in SERIES:
        for number, (index, area, circuit) in enumerate(members, 1):
            places = [entry(data, times + index * 30 + p * 3,
                            names and name(data, names + (index * PLACES + p) * 6)) for p in range(PLACES)]
            courses.append({"series": series, "number": number, "area": area, "circuit": circuit,
                            "best_lap": entry(data, laps + index * 3, lap_names and name(data, lap_names + index * 6)),
                            "times": [p for p in places if p]})
    return courses


# Extra machines in the order the game adds them. A file's count says how many of
# these it has, from the start of the list. Jet Vermilion also has its own flag.
EXTRAS = ["Sly Joker", "The Stingray", "Silver Thunder", "Falcon Mk-II", "Fighting Comet", "Jet Vermilion"]


def unlocks(clears, vermilion, championships):
    """What the game's routine at ROM 0x22B0C derives from a file's clears, its Jet
    Vermilion flag and its Championship clear count."""
    got = {s: {c for m in clears.values() for c in m[s]} for s in ("Pawn", "Knight", "Bishop", "Queen")}
    first_three = [got[s] for s in ("Pawn", "Knight", "Bishop")]
    conditions = [
        ("Standard or better in Pawn, Knight and Bishop", all(g - {"Beginner"} for g in first_three)),
        ("Expert or better in Pawn, Knight and Bishop", all(g & {"Expert", "Master"} for g in first_three)),
        ("Expert or better in Queen", bool(got["Queen"] & {"Expert", "Master"})),
        ("Master in any series", any("Master" in g for g in got.values())),
        ("Master in all four series", all("Master" in g for g in got.values())),
    ]
    count = sum(met for _, met in conditions)
    every_machine = all("Master" in m[s] for name, m in clears.items() if name != "Jet Vermilion" for s in got)
    if count == 5 and (vermilion or every_machine or championships >= 255):
        count = 6
    return {"conditions": conditions, "count": count,
            "queen_open": all(g & {"Expert", "Master"} for g in first_three),
            "championship_open": all(first_three)}


def file_block(data, i):
    at = SLOT + i * SLOT_SIZE
    flags, options = data[at + 0x17], data[at + 0x16]
    clears = {}
    for m in ORDER:
        bits = u16(data, at + 0x1A + 2 * m)
        clears[MACHINES[m]] = {s: [c for k, c in enumerate(CLASSES) if bits >> (4 * n + k) & 1]
                               for n, (s, _) in enumerate(SERIES[:4])}
    reached = u16(data, at + 0x18)
    return {
        "slot": i + 1, "name": name(data, NAMES + 6 * i),
        "extra_machines": flags & 31, "vermilion_flag": bool(flags & 32),
        "conditions": unlocks(clears, flags & 32, data[at + 0x2E])["conditions"],
        "queen_open": bool(flags & 64), "championship_open": bool(flags & 128),
        "circuits_reached": {s: [k + 1 for k in range(4) if reached >> (4 * n + k) & 1]
                             for n, (s, _) in enumerate(SERIES[:4])},
        "clears": clears,
        "options": {"spare_machines": [5, 3, 1][options >> 4 & 7], "controller_type": (options & 15) + 1,
                    "music": not options & 128},
        "championship_clear_count": data[at + 0x2E],
        "unknown_0x2f": data[at + 0x2F],
        "unknown_0x10": data[at + 0x10:at + 0x16].hex(), "unknown_0x10_as_name": name(data, at + 0x10),
        "courses": table(data, at + TIMES, at + LAPS),
    }


def ghost(data):
    at = GHOST + 0x10
    stream = data[at + STREAM:GHOST_END].rstrip(b"\0")
    pressed = {k: sum(1 for b in stream if b & v) for k, v in BUTTONS.items()}
    presses = lambda mask: sum(1 for held, _ in itertools.groupby(stream, lambda b: b & mask == mask) if held)
    return {
        "time": u16(data, at), "name": data[at + 4:at + 12].decode("ascii").rstrip(),
        "machine": MACHINES[data[at + 12]], "best_lap": u16(data, at + 0x18),
        "unknown_0x0e": data[at + 0x0E:at + 0x14].hex(),
        "stream_offset": at + STREAM, "frames": len(stream),
        "frames_held": pressed,
        "l_and_r_together": {"frames": sum(1 for b in stream if b & 192 == 192), "presses": presses(192)},
        "distinct_values": {f"0x{k:02x}": v for k, v in sorted(Counter(stream).items())},
    }


def main():
    data = Path(sys.argv[1]).read_bytes()
    used = data[0x10]
    out = {
        "files": [file_block(data, i) for i in range(3) if used >> i & 1],
        "last_file_selected": data[0x11],
        "save_counter": u16(data, COMMIT + 2),
        "mixed": table(data, MIXED_TIMES, MIXED_LAPS, MIXED_NAMES, MIXED_LAP_NAMES),
        "ghost": ghost(data),
    }
    (HERE / "data/save.json").write_text(json.dumps(out, indent=1) + "\n")
    print("wrote data/save.json")


if __name__ == "__main__":
    main()
