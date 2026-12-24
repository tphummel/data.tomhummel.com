#!/usr/bin/env python3
"""Check data/save.json against the save file, itself, and values read from the game's screens.

Usage: uv run verify.py
"""
import json
from pathlib import Path

import mapview
from decode import decode

HERE = Path(__file__).parent
failed = []


def check(what, ok):
    print("ok  " if ok else "FAIL", what)
    if not ok:
        failed.append(what)


def main():
    save = json.loads((HERE / "data/save.json").read_text())
    tables = json.loads((HERE / "data/tables.json").read_text())
    path = HERE / "input/fusion.sav"
    check("data/save.json is current", decode(path.read_bytes(), tables, path.name) == save)
    slots = {s["slot"]: s for s in save["slots"] if s["used"]}
    for letter, s in slots.items():
        check(f"file {letter}: both copies pass their checksums", all(s["copies_ok"].values()))
        for kind, total in s["tanks"].items():
            check(f"file {letter}: {kind} tank records match the equipment total ({total})",
                  sum(a["tanks"][kind] for a in s["areas"]) == total)
        def lost(i, a):
            """Visited squares that are a room on neither the current layout nor the original one."""
            tiles = [mapview.AREAS[n]["tiles"] for n in (i, mapview.layout(s, i))]
            return [n for n in range(1024) if int(a["map_rows"][n // 32], 16) >> (n % 32) & 1
                    and all(t[n] & 0x3FF == mapview.BLANK for t in tiles)]

        check(f"file {letter}: every visited square is a room on the game's map",
              not any(lost(i, a) for i, a in enumerate(s["areas"])))
        check(f"file {letter}: every collected tank falls on a room on the game's map",
              all(mapview.AREAS[mapview.layout(s, i)]["tiles"][y * 32 + x] & 0x3FF != mapview.BLANK
                  for i, a in enumerate(s["areas"]) for x, y in mapview.item_squares(i, a["items"])))
        check(f"file {letter}: every broken block falls on a room on the game's map",
              all(mapview.AREAS[i]["tiles"][y * 32 + x] & 0x3FF != mapview.BLANK
                  for i, a in enumerate(s["areas"]) for (x, y), _ in mapview.block_squares(i, a["blocks"])))
        owned = len(s["beams"] + s["weapons"] + s["suit_items"])
        check(f"file {letter}: ability count matches the equipment ({owned})", owned == s["abilities"])

    screen = json.loads((HERE / "input/screen.json").read_text())
    for letter, seen in screen["file_select"].items():
        s = slots[letter]
        got = {"time": s["time"]["text"][:-3], "area": s["area"], "energy_tanks": s["tanks"]["energy"],
               "cleared": s["cleared"]}
        check(f"file select screen, file {letter}", got == seen)
    a = slots["A"]
    seen = screen["file_a_map"]
    got = {k: [a["tanks"][k], sum(x["tank_totals"][k] for x in a["areas"])] for k in a["tanks"]}
    check("file A map screen, tank counts and security level",
          dict(got, security_level=a["security_level"]) == seen)
    status = screen["file_a_status"]
    check("file A status screen, energy and ammunition",
          all([a["current"][k], a["maximum"][k]] == status[k] for k in a["maximum"]))
    check("file A status screen, equipment",
          sorted(a["beams"] + a["weapons"] + a["suit_items"])
          == sorted(status["listed"] + status["shown_only_as_counters"] + status["not_listed"]))
    print(f"{len(failed)} failed")
    raise SystemExit(bool(failed))


if __name__ == "__main__":
    main()
