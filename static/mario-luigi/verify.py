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
    check("battle menu attacks", {b["name"]: b["attacks"] for b in one["brothers"]} == screen["file_1_attacks"])
    hit = screen["blocks_hit"]
    check(f"contents of {len(hit)} blocks hit in the game",
          all(tables["blocks"][int(i)]["holds"] == v and not one["blocks"][int(i)]["taken"] for i, v in hit.items()))
    if (HERE / "data/maps.json").exists():
        sizes = json.loads((HERE / "data/maps.json").read_text())
        left = {b["room"] for b in one["blocks"] if not b["taken"] and not b["outside"]}
        check("a map for every room with something left", {int(r) for r in sizes} == left
              and all((HERE / f"maps/room-{r}.png").exists() for r in left))
        check("uncollected spots outside their rooms are all unlisted",
              all(not b["name"] for b in one["blocks"] if not b["taken"] and b["outside"]))
        check("markers fall inside their rooms, apart from those flagged as outside",
              all(b["outside"] != (0 <= b["x"] <= sizes[str(b["room"])][0]
                                   and 0 <= b["y"] - b["height"] <= sizes[str(b["room"])][1])
                  for b in one["blocks"] if str(b["room"]) in sizes))
    # Events whose names say where they happen should be written by that area's scripts.
    written = {e["name"]: e["areas"] for e in one["events"]}
    for part in (" Yoshi", "Joke's End Mole", "Gwarhar Lagoon", "Oho Oasis", "Castle Town Bean"):
        names = [n for n in written if (n.endswith(part) if part == " Yoshi" else part in n)]
        area = part.replace(" Yoshi", "Yoshi Theater").replace(" Mole", "").replace("Castle Town Bean", "Beanbean Castle Town")
        check(f"scripts place the {len(names)} '{part}' events there",
              bool(names) and all(any(area in a for a in written[n]) for n in names))
    print(f"{len(failed)} failed")
    raise SystemExit(bool(failed))


if __name__ == "__main__":
    main()
