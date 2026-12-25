#!/usr/bin/env python3
"""Check the decoded save against itself, the screens and, with a ROM, the running game.

Usage: uv run verify.py [--rom ROM.gbc --emu ./emu]
"""
import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import decode

HERE = Path(__file__).parent
FAILED = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILED.append(name)


def consistency(d, tables):
    check("all eight checksums match", all(d["checks"].values()))
    c = d["challenge"]
    check("score medal exactly where the score reaches the target",
          all(x["score_medal"] == (x["score"] >= x["target"]) for x in c))
    check("level scores add up to the stored total", sum(x["score"] for x in c) == d["unlocks"]["challenge_total"])
    check("red coin counts are 0 to 5", all(0 <= x["red_coins"] <= 5 for x in c))
    check("no medal without a score", all(x["score"] or not (x["score_medal"] or x["egg_medal"]) for x in c))
    check("ranking is in score order",
          [e["score"] for e in d["ranking"]] == sorted((e["score"] for e in d["ranking"]), reverse=True))
    check("viewed pictures are all unlocked", all(a["unlocked"] or not a["viewed"] for a in d["album"]))
    cleared = {v for f in d["files"][:3] for v in f["cleared_levels"]}
    check("every level a file has cleared is open in Challenge", cleared <= set(d["unlocks"]["challenge_levels"]))
    beaten = [sum(r["frames"] < limit for limit in tables["boo_limits"][i]) for i, r in enumerate(d["races"])]
    check("each Boo's colour fits its best time",
          [decode.BOO_COLOURS[n] for n in beaten] == [r["boo"] for r in d["races"]])
    check("every course ends where the ROM says", [r["goal_x"] for r in d["races"]] == tables["race_goals"])
    check("only one caption differs from the ROM", d["captions_edited"] == [34])


def screens(d):
    s = json.loads((HERE / "input/screen.json").read_text())
    files = d["files"]
    check("file select", [f["level"] + (" hard" if f["hard_mode"] else "") for f in files[:3]] == s["file_select"])
    check("lives", [f["lives"] for f in files[:3]] == s["lives"])
    check("For Super Players", [files[3]["level"], files[3]["super_players_high_score"]]
          == [s["super_players_next"], s["super_players_top"]])
    check("ranking screen", [[e["name"], e["score"], e["level"]] for e in d["ranking"]] == s["ranking"])
    c = d["challenge"]
    check("Challenge total", sum(x["score"] for x in c) == s["challenge_total"])
    check("Challenge 1-1", {k: c[0][k] for k in ("score", "target", "red_coins")} == s["challenge_level_1_1"])
    check(f"Challenge: score, target and red coins on {len(s['challenge_levels'])} level screens",
          {x["level"]: [x["score"], x["target"], x["red_coins"]] for x in c if x["score"]} == s["challenge_levels"])
    grid = s["challenge_grid"]
    check("red coin medals on the grid", [x["level"] for x in c if x["red_coins"] >= 5] == grid["red_coin"])
    check("score medals on the grid", [x["level"] for x in c if x["score_medal"]] == grid["score"])
    check("egg medals on the grid", [x["level"] for x in c if x["egg_medal"]] == grid["egg"])
    check("Boo on 1-1", d["races"][0]["boo"] == s["boo_1_1"])
    check("album pages 1 to 3",
          [a["number"] + 1 for a in d["album"][:23] if a["unlocked"]] == s["album_pages_1_to_3"])
    check("calendar title", next(x["title"] for x in d["calendar"] if x["date"] == "2003-08-16")
          == s["calendar_2003_08_16"])


def game(d, rom, emu):
    """Open each Original file and compare work RAM with the decoded values."""
    with tempfile.TemporaryDirectory() as work:
        for n in range(3):
            play, ram = Path(work, "play.sav"), Path(work, "ram.bin")
            shutil.copy(HERE / "input/smbdx.sav", play)
            steps = ["run 900", "tap START 6 120", "tap A 6 300"] + ["tap RIGHT 6 60"] * n + ["tap A 6 400"]
            subprocess.run([Path(emu).resolve(), rom, play], check=True, text=True,
                           input="\n".join(steps + [f"dump {ram}", ""]))
            r = ram.read_bytes()
            get = lambda a, size=1: int.from_bytes(r[a - 0xC000:a - 0xC000 + size], "little")
            f = d["files"][n]
            check(f"file {n + 1} in RAM: level, hard mode, lives, clear state",
                  [decode.level(get(0xC163)), bool(get(0xC166)), get(0xC17F), get(0xC169)]
                  == [f["level"], f["hard_mode"], f["lives"], f["clear_state"]])
            flags = [get(0xC1A9 + stage) for stage in range(4)]
            check(f"file {n + 1} in RAM: cleared levels",
                  [decode.level(4 * w + s) for w in range(8) for s in range(4) if flags[s] >> w & 1]
                  == f["cleared_levels"])
            check(f"file {n + 1} in RAM: Challenge total", get(0xC1A1, 3) * 10 == d["unlocks"]["challenge_total"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom")
    parser.add_argument("--emu")
    args = parser.parse_args()
    tables = decode.load_tables()
    d = decode.decode((HERE / "input/smbdx.sav").read_bytes(), tables)
    check("data/save.json is current", d == json.loads((HERE / "data/save.json").read_text()))
    consistency(d, tables)
    screens(d)
    if args.rom and args.emu:
        game(d, args.rom, args.emu)
    raise SystemExit(f"{len(FAILED)} failed" if FAILED else 0)


if __name__ == "__main__":
    main()
