#!/usr/bin/env python3
"""Check data/save.json against the save file, itself, and values read from the game's screens.

Usage: uv run verify.py
"""
import json
from pathlib import Path

from account import account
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
    path = HERE / "input/sma3.sav"
    check("data/save.json is current", decode(path.read_bytes(), tables, path.name) == save)
    check("data/coverage.json is current",
          account(path.read_bytes()) == json.loads((HERE / "data/coverage.json").read_text()))
    check("both save headers pass their checksums", all(save["header"]["copies_ok"]))
    check("shared record: both copies pass and are identical",
          all(save["global"]["copies_ok"]) and save["global"]["copies_identical"])
    files = {s["slot"]: s for s in save["slots"]}
    for letter, s in files.items():
        check(f"file {letter}: both copies pass their checksums and are identical",
              all(s["copies_ok"].values()) and s["copies_identical"])
        for w in s["worlds"]:
            for e in w["levels"]:
                if not (0 <= e["score"] <= 100 and e["flags"] in (0, 1, 0x80) and (e["cleared"] or not e["score"])):
                    check(f"file {letter}: level {e['id']} is in range", False)
        check(f"file {letter}: lives, coins and inventory are in range",
              1 <= s["lives"] <= 999 and 0 <= s["coins"] <= 99 and len(s["inventory"]) <= 27
              and not any(i.startswith("item ") for i in s["inventory"]))
        w1 = s["worlds"][0]
        check(f"file {letter}: the Bonus game is open exactly when a world has 700 points",
              w1["levels"][10]["unlocked"] == (w1["total"] >= 700))

    screen = json.loads((HERE / "input/screen.json").read_text())
    mb = save["global"]["mario_bros"]
    check("Choose a Game screen, Mario Bros. records", mb == screen["choose_a_game"])
    check("Options screen, sleep settings", save["global"]["sleep"] == screen["options"])
    check("file menu, world shown on each file",
          {k: max(w["number"] for w in s["worlds"] if any(e["unlocked"] for e in w["levels"][:8]))
           for k, s in files.items()} == screen["file_menu"])
    check("file menu, cursor on the last file played", save["global"]["last_file"] == screen["file_menu_cursor"])
    for letter, seen in screen["world_1_scores"].items():
        w = files[letter]["worlds"][0]
        check(f"file {letter}: World 1 score screen",
              [e["score"] for e in w["levels"][:8] if e["cleared"]] == seen["levels"] and w["total"] == seen["total"])
        check(f"file {letter}: lives and coins on the status bar",
              {k: files[letter][k] for k in ("lives", "coins")} == screen["status_bar"][letter])
    check("file A: the whole inventory, in order", files["A"]["inventory"] == screen["inventory_A"])
    print(f"{len(failed)} failed")
    raise SystemExit(bool(failed))


if __name__ == "__main__":
    main()
