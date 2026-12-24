#!/usr/bin/env python3
"""Check that independent values in the save, and what the game showed, agree.

Usage: uv run verify.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

from bytemap import summary
from decode import unlocks
from savefile import *

HERE = Path(__file__).parent


def main():
    data = (HERE / "input/fzero.sav").read_bytes()
    save = json.loads((HERE / "data/save.json").read_text())
    replay = json.loads((HERE / "data/replay.json").read_text())
    results = []
    check = lambda label, ok: results.append(ok) or print("pass" if ok else "FAIL", label)

    check("the two copies are identical", data[:COPY] == data[COPY:])
    check("checksums of all five blocks",
          all((u32(data, s + 8), u32(data, s + 12)) == checksums(data, s, e) for s, e in BLOCKS))
    check("checksums of the closing record", (u32(data, COMMIT + 8), u32(data, COMMIT + 12)) == commit_checksums(data))

    tables = [c["times"] for f in save["files"] for c in f["courses"]] + [c["times"] for c in save["mixed"]]
    check("every ranking table is in time order", all(t == sorted(t, key=lambda e: e["time"]) for t in tables))

    strip = lambda e: (e["time"], e["machine"], e["mode"])
    ok = True
    for f in save["files"]:
        for own, mixed in zip(f["courses"], save["mixed"]):
            mine = Counter(strip(e) for e in own["times"])
            theirs = Counter(strip(e) for e in mixed["times"] if e["name"] == f["name"])
            ok &= not theirs - mine
    check("each file's Mixed Rankings times are in its own tables", ok)

    ghost, first = save["ghost"], save["files"][0]["courses"][-1]
    check("the ghost is the first file's best Championship time, machine and lap",
          (ghost["time"], ghost["machine"], ghost["best_lap"], ghost["name"])
          == (first["times"][0]["time"], first["times"][0]["machine"], first["best_lap"]["time"], save["files"][0]["name"]))
    laps = [b - a for a, b in zip([0] + replay["lap_totals"], replay["lap_totals"])]
    check("replayed in the game, the ghost finishes in its stored time", replay["lap_totals"][-1] == ghost["time"])
    check("its fastest replayed lap is the stored best lap", min(laps) == ghost["best_lap"])
    buttons = replay["buttons"]
    check(f"buttons drawn by the replay match the stored bytes ({buttons['agreeing']} of {buttons['compared']})",
          buttons["agreeing"] == buttons["compared"])

    ok, compared = True, 0
    for f in save["files"]:
        for course in f["courses"][:20]:
            if len(course["times"]) == PLACES:   # a full table may have pushed slower times out
                continue
            grand_prix = Counter(e["machine"] for e in course["times"] if e["mode"] == "Grand Prix")
            for machine, clears in f["clears"].items():
                ok &= grand_prix[machine] >= len(clears[course["series"]])
                compared += len(clears[course["series"]])
    check(f"every Grand Prix clear left a Grand Prix time on each course with room ({compared} cases)", ok)

    ok = True
    for f in save["files"]:
        derived = unlocks(f["clears"], f["vermilion_password"], f["championship_clear_count"])
        ok &= (derived["count"], derived["queen_open"], derived["championship_open"]) \
            == (f["extra_machines"], f["queen_open"], f["championship_open"])
    check("stored unlocks follow from the clears by the game's rules", ok)
    counts, loose = summary(data[:COPY])
    check(f"all but {len(loose)} of {sum(counts.values())} non-zero bytes are explained", len(loose) == 13)
    sys.exit(not all(results))


if __name__ == "__main__":
    main()
