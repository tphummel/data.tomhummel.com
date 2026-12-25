#!/usr/bin/env python3
"""Check data/save.json against the save file, itself, and values read from the game's screens.

Usage: uv run verify.py
"""
import json
from pathlib import Path

from decode import LEVELS, decode

HERE = Path(__file__).parent
failed = []


def check(what, ok):
    print("ok  " if ok else "FAIL", what)
    if not ok:
        failed.append(what)


def main():
    save = json.loads((HERE / "data/save.json").read_text())
    path = HERE / "input/sma.sav"
    check("data/save.json is current", decode(path.read_bytes(), path.name) == save)
    check("shared record: both copies pass and match", all(save["shared_copies"].values()))
    for f in save["files"]:
        check(f"file {f['file']}: both copies pass and match", all(f["copies"].values()))
    files = {f["file"]: f for f in save["files"]}
    a = files["A"]
    cleared = [v["name"] for v in a["levels"] if v["cleared"]]
    check("file A: cleared levels run from 1-1 without a gap", cleared == LEVELS[:len(cleared)])
    check("file A: per-character counts add up to the levels cleared",
          sum(a["levels_by_character"].values()) == a["levels_cleared"])
    check("file A: no Yoshi Eggs before the game is cleared", a["game_cleared"] or a["yoshi_eggs"] == 0)

    screen = json.loads((HERE / "input/screen.json").read_text())
    seen = screen["file_select"]
    check("file select: files and top score",
          a["current_level"] == seen["A"] and not files["B"]["used"] and not files["C"]["used"]
          and save["shared"]["smb2_top_score"] == seen["top_score"])
    check("player select: lives", a["lives"] == screen["player_select"]["lives"])
    seen = screen["level_map"]
    check("level map: cleared and current levels",
          cleared == seen["cleared"] and a["current_level"] == seen["blinking"])
    check("level map: stars on levels with all five Ace Coins",
          [v["name"] for v in a["levels"] if len(v["ace_coins"]) == 5] == seen["starred"])
    check("level map: Ace Coin percentage", a["ace_coins"] == seen["ace_coin_percent"])
    check("level card: world and score",
          [a["current_level"], a["score"]] == [screen["level_card"]["world"], screen["level_card"]["score"]])
    print(f"{len(failed)} failed")
    raise SystemExit(bool(failed))


if __name__ == "__main__":
    main()
