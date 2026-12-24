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
    path = HERE / "input/zero-mission.sav"
    check("data/save.json is current", decode(path.read_bytes(), tables, path.name) == save)
    check("options block checksum", save["options"]["checksum_ok"])
    slots = {s["slot"]: s for s in save["slots"] if s["used"]}
    for letter, s in slots.items():
        check(f"file {letter}: both copies pass their checksums", all(s["copies_ok"].values()))
        for kind, total in s["tanks"].items():
            check(f"file {letter}: {kind} tank records match the equipment total ({total})",
                  sum(a["tanks"][kind] for a in s["areas"]) == total)
        check(f"file {letter}: every visited square is a room on the game's map",
              all(mapview.explored(i, a["map_rows"])[0] == a["map_tiles"] for i, a in enumerate(s["areas"])))
        check(f"file {letter}: every collected item falls on a room on the game's map",
              all(mapview.AREAS[i]["tiles"][y * 32 + x] & 0x3FF != mapview.BLANK
                  for i, a in enumerate(s["areas"]) for x, y in mapview.item_squares(i, a["items"])))
        check(f"file {letter}: every broken block falls on a room on the game's map",
              all(mapview.AREAS[i]["tiles"][y * 32 + x] & 0x3FF != mapview.BLANK
                  for i, a in enumerate(s["areas"]) for (x, y), _ in mapview.block_squares(i, a["blocks"])))
        records = sum(len(a["items"]) for a in s["areas"])
        check(f"file {letter}: {records} item records match the {s['percentage']}% formula", records == s["percentage"])

    screen = json.loads((HERE / "input/screen.json").read_text())
    for letter, seen in screen["file_select"].items():
        s = slots[letter]
        got = {"difficulty": s["difficulty"], "time": s["time"]["text"], "area": s["area"],
               "energy_tanks": s["tanks"]["energy"]}
        check(f"file select screen, file {letter}", got == seen)
    a = slots["A"]
    chozodia = next(x for x in a["areas"] if x["name"] == "Chozodia")
    check("file A map screen, Chozodia tank counts",
          {k: [chozodia["tanks"][k], chozodia["tank_totals"][k]] for k in chozodia["tanks"]}
          == screen["file_a_map_chozodia"])
    status = screen["file_a_status"]
    check("file A status screen, energy and ammunition",
          all(a["current"][k] == a["maximum"][k] == status[k] for k in a["maximum"]))
    check("file A status screen, equipment",
          sorted(i["name"] for i in a["beams"] + a["suit_items"] if i["on"]) == sorted(status["equipment"]))
    print(f"{len(failed)} failed")
    raise SystemExit(bool(failed))


if __name__ == "__main__":
    main()
