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


def marks(level):
    """A level's row on the status screen, in the notation of input/screen.json."""
    text = "".join(("L" if e["luigi"] else "M") if e["found"] else "-"
                   for e in level["exits"])
    if level["dragon"]:
        text += " yes" if level["dragon_coins"] else " no"
    return text


def main():
    save = json.loads((HERE / "data/save.json").read_text())
    tables = json.loads((HERE / "data/tables.json").read_text())
    path = HERE / "input/super-mario-advance-2.sav"
    raw = path.read_bytes()
    check("data/save.json is current", decode(raw, tables, path.name) == save)
    check("no unidentified bytes", not account(raw)["unknown"])
    check("96 exits and 68 dragon coin levels in the tables",
          sum(len(v["exits"]) for v in tables["levels"]) == 96 and sum(v["dragon"] for v in tables["levels"]) == 68)
    check("shared block: both copies pass their checksums", all(save["global"]["copies_ok"]))
    files = {f["file"]: f for f in save["files"] if f["used"]}
    for letter, f in files.items():
        levels = f["levels"]
        check(f"file {letter}: both copies pass their checksums", all(f["copies_ok"]))
        check(f"file {letter}: the clock's day count is its hours // 24", f["clock_days"] == f["time"]["seconds"] // 86400)
        check(f"file {letter}: exit flags equal the stored exit count ({f['exits']})", f["exit_flags_set"] == f["exits"])
        check(f"file {letter}: exits by Mario and Luigi add up", f["mario_exits"] + f["luigi_exits"] == f["exits"])
        check(f"file {letter}: Luigi's exit flags match Luigi's count",
              sum(e["luigi"] for v in levels for e in v["exits"]) == f["luigi_exits"])
        check(f"file {letter}: dragon coin flags match the stored count ({f['dragon_coin_sets']})",
              sum(v["dragon_coins"] for v in levels) == f["dragon_coin_sets"])
        castles = {v["id"]: v["exits"][0]["found"] for v in levels if v["id"] in tables["castles"]}
        check(f"file {letter}: castle counts agree with castle exits",
              all(bool(f["castle_clears"][i]) == castles[c] for i, c in enumerate(tables["castles"])))
        palace = {v["name"].split()[0].title(): v["exits"][0]["found"] for v in levels if v["kind"] == "switch"}
        check(f"file {letter}: switch flags agree with switch palace exits", palace == f["switch_palaces"])
        check(f"file {letter}: the saved level has been reached", f["map"]["level_name"] != "")

    screen = json.loads((HERE / "input/screen.json").read_text())
    g, seen = save["global"], screen["choose_a_game"]
    check("game select screen", (g["smw_top_score"], g["bros_top_score"], g["bros_best_phase"])
          == (seen["smw_top_score"], seen["bros_top_score"], seen["bros_phase"]))
    for letter, (world, exits) in screen["choose_a_file"].items():
        check(f"file select screen, file {letter}: {exits} exits", files[letter]["exits"] == exits)
    for letter, seen in screen["status"].items():
        f = files[letter]
        got = {"time": f["time"]["text"], "score": f["score"], "mario": f["mario_exits"], "luigi": f["luigi_exits"]}
        check(f"status screen, file {letter}", got == seen)
    for letter, seen in screen["in_level"].items():
        f = files[letter]
        check(f"in-level display, file {letter}", {k: f[k] for k in seen} == seen)
    for letter, rows in screen["rows"].items():
        got = {v["name"]: marks(v) for v in files[letter]["levels"]
               if any(e["found"] for e in v["exits"])}
        check(f"status screen rows, file {letter} ({len(rows)} levels)", got == rows)
        if got != rows:
            print("   ", sorted(set(got.items()) ^ set(rows.items())))

    if failed:
        raise SystemExit(f"{len(failed)} checks failed")
    print("all checks passed")


if __name__ == "__main__":
    main()
