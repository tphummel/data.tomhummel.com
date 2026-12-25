#!/usr/bin/env python3
"""Check data/save.json against the save file, itself, and values read from the game's screens.

Usage: uv run verify.py
"""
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
    path = HERE / "input/final-fight-one.sav"
    check("data/save.json is current", decode(path.read_bytes(), tables, path.name) == save)
    check("both copies pass their checksums", all(save["copies_ok"]))
    scores = [r["score"] for r in save["ranking"]]
    check("ranking is in order", scores == sorted(scores, reverse=True))
    check("defeated count matches its backup", save["defeated"] == save["defeated_backup"])
    check("the two copies are consecutive writes", save["write_count"] - save["previous"]["write_count"] == 1)
    check("ranking screen", [[r["score"], r["name"], r["character"]] for r in save["ranking"]] == screen["ranking"])
    check("battle point screen", save["defeated"] == screen["battle_point"]["defeated"])
    for name in ("options", "extra_option"):
        check(f"{name.replace('_', ' ')} screen",
              all(save["options"][k] == v for k, v in screen[name].items()))
    print(f"{len(failed)} failed")
    raise SystemExit(bool(failed))


if __name__ == "__main__":
    main()
