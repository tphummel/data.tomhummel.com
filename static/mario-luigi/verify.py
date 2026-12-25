#!/usr/bin/env python3
"""Check data/save.json against the save file, itself, and values read from the game's screens.

Usage: uv run verify.py
"""
import json
from pathlib import Path

from decode import STATS, decode

HERE = Path(__file__).parent
failed = []


def check(what, ok):
    print("ok  " if ok else "FAIL", what)
    if not ok:
        failed.append(what)


def main():
    save = json.loads((HERE / "data/save.json").read_text())
    tables = json.loads((HERE / "data/tables.json").read_text())
    path = HERE / "input/mario-luigi.sav"
    check("data/save.json is current", json.loads(json.dumps(decode(path.read_bytes(), tables, path.name))) == save)
    check("options checksum", save["options"]["checksum_ok"])
    check("Mario Bros. record checksum", save["mario_bros"]["checksum_ok"])
    check("472 block flags have 472 entries", len(tables["blocks"]) == 472)
    slots = {str(s["slot"]): s for s in save["slots"] if s["used"]}
    for n, s in slots.items():
        check(f"file {n}: checksum", s["checksum_ok"])
        for b in s["brothers"]:
            who = f"file {n}, {b['name']}"
            check(f"{who}: no base stat below the level table", min(b["above_table"].values()) >= 0)
            check(f"{who}: experience is between this level and the next", b["next"] > 0 and b["exp"] >=
                  tables["levels"][b["name"] == "Luigi"][b["level"] - 2]["next"])
            worn = [next(x for x in tables[k] if x["name"] == b[f])["stats"]
                    for f, k in (("pants", "pants"), ("badge", "badges")) if b[f]]
            total = dict(b["base"])
            for code, value in (pair for stats in worn for pair in stats):
                total[("hp", "bp", "pow", "def")[code - 100]] += value
            check(f"{who}: base stats plus pants and badge give the totals", total == b["total"])
        check(f"file {n}: every item event that is a key item still held agrees",
              ("Secret Scroll 1" in s["key_items"]) == next(e["set"] for e in s["events"]
                                                            if e["name"].endswith("Secret Scroll 1")))

    screen = json.loads((HERE / "input/screen.json").read_text())
    for n, seen in screen["file_select"].items():
        s = slots[n]
        got = {"coins": s["coins"], "time": s["time"]["text"], "levels": [b["level"] for b in s["brothers"]],
               "location": s["location"]}
        check(f"file select screen, file {n}", got == seen)
    one = slots["1"]
    for b, seen in zip(one["brothers"], screen["file_1_status"]):
        got = {"name": b["name"], "hp": b["total"]["hp"], "bp": b["total"]["bp"], **{k: b["total"][k]
               for k, _ in STATS[2:]}, "exp": b["exp"], "next": b["next"],
               "gear": [b["pants"], b["badge"], b["accessory"]]}
        check(f"status screen, {b['name']}", got == seen)
    for key, kind in (("file_1_items", "items"), ("file_1_beans", "beans")):
        held = {x["name"]: x["count"] for x in one[kind]}
        check(f"{kind} screen", all(held.get(k) == v for k, v in screen[key].items()))
    check("key items screen", one["key_items"][:6] == screen["file_1_first_key_items"])
    check("options screen", {k: save["options"][k] for k in screen["options"]} == screen["options"])
    print(f"{len(failed)} failed")
    raise SystemExit(bool(failed))


if __name__ == "__main__":
    main()
