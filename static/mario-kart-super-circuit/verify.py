#!/usr/bin/env python3
"""Check data/save.json against the save file, itself, and values read from the game's screens."""
import json
from pathlib import Path

from decode import decode

HERE = Path(__file__).parent
failed = []


def check(what, ok):
    print("ok  " if ok else "FAIL", what)
    if not ok:
        failed.append(what)


def main():
    load = lambda f: json.loads((HERE / f).read_text())
    save, tables, screen = load("data/save.json"), load("data/tables.json"), load("input/screen.json")
    path = HERE / "input/mario-kart-super-circuit.sav"
    check("data/save.json is current", json.loads(json.dumps(decode(path.read_bytes(), tables, path.name))) == save)
    check("all 16 sectors pass their checksums", save["sectors_ok"] == 16)
    courses = {c["track"]: c for c in save["courses"] if not c["extra"]}
    check("every course's times are in order",
          all([e["time"] for e in c["top"]] == sorted(e["time"] for e in c["top"]) for c in save["courses"]))
    best = {(c["track"], c["extra"]): next((e for e in c["top"] if e["character"]), None) for c in save["courses"]}
    check("every ghost is the player's best time on its course",
          all(best.get((g["track"], g["extra"])) == {"character": g["character"], "time": g["time"]}
              for g in save["ghosts"]))
    for name, seen in screen["records"].items():
        c = courses[name]
        check(f"records screen, {name}", [e["time"] for e in c["top"]] == seen["times"] and c["lap"]["time"] == seen["lap"])
    for table, seen in screen["cups"].items():
        got = [[[r[cc]["trophy"], r[cc]["rank"]] for r in save[table]] for cc in ("50cc", "100cc", "150cc")]
        check(f"cup select screens, {table.replace('_', ' ')}", got[:len(seen)] == seen)
    print(f"{len(failed)} failed")
    raise SystemExit(bool(failed))


if __name__ == "__main__":
    main()
