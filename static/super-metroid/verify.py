#!/usr/bin/env python3
"""Check data/save.json against the saves, itself, the game's working memory and its screens.

Usage: uv run verify.py
"""
import json
from pathlib import Path

import mapview
from account import account
from decode import SLOT_AT, SLOT_SIZE, decode_cart

HERE = Path(__file__).parent
T = mapview.TABLES
failed = []


def check(what, ok):
    print("ok  " if ok else "FAIL", what)
    if not ok:
        failed.append(what)


def main():
    save = json.loads((HERE / "data/save.json").read_text())
    ram = json.loads((HERE / "input/ram.json").read_text())
    screen = json.loads((HERE / "input/screen.json").read_text())
    check("ROM header checksum", T["header"]["checksum"] == T["header"]["checksum_computed"])
    check("the ROM has 100 items", len(T["items"]) == 100)
    check("item bit numbers are unique", len({i["bit"] for i in T["items"]}) == 100)
    check("every item sits on a square of its area's map",
          all(tuple(i["cell"]) in mapview.squares(T["rooms"][i["room"]]["area"]) for i in T["items"]))
    for cart in save["carts"]:
        name = cart["source"]
        data = (HERE / "input" / name).read_bytes()
        check(f"{name}: data/save.json is current", decode_cart(data, T, name) == cart)
        account(data)
        for n, s in enumerate(cart["slots"]):
            label = f"{name} {s['slot']}"
            if s["state"] == "empty":
                continue
            if s["state"] == "ok":
                check(f"{label}: both checksum copies agree", s["copies_ok"] == 2)
            got = [i["kind"] for i in T["items"] if i["bit"] in s["item_bits"]]
            check(f"{label}: capacities follow from the items collected",
                  s["energy"]["maximum"] == 99 + 100 * got.count("Energy Tank")
                  and s["reserve"]["maximum"] == 100 * got.count("Reserve Tank")
                  and [a["maximum"] for a in s["ammo"].values()]
                  == [5 * got.count(k) for k in ("Missiles", "Super Missiles", "Power Bombs")])
            unique = sorted(k for k in got if k not in
                            ("Energy Tank", "Reserve Tank", "Missiles", "Super Missiles", "Power Bombs"))
            check(f"{label}: equipment matches the items collected", unique == sorted(s["items"] + s["beams"]))
            check(f"{label}: percentage equals items collected", s["percent"] == len(s["item_bits"]))
            for a in range(6):
                rows = bytes.fromhex(s["map"][a])
                on = {(x, y) for x in range(64) for y in range(32) if mapview.bit(rows, x, y)}
                check(f"{label}: {T['areas'][a]} visited squares are all on the map", on <= set(mapview.squares(a)))
            seen = [i for i in T["items"] if i["bit"] in s["item_bits"] and T["rooms"][i["room"]]["area"] < 6]
            check(f"{label}: every collected item lies in a visited square",
                  all(mapview.bit(bytes.fromhex(s["map"][T["rooms"][i["room"]]["area"]]), *i["cell"]) for i in seen))
            # The game's memory after loading the file. The clock runs on, so it is compared apart.
            slot = data[SLOT_AT[n]:SLOT_AT[n] + SLOT_SIZE]
            memory = {k: bytes.fromhex(v) for k, v in ram[label].items()}
            same = {"equipment": slot[:0x38], "events": slot[0x60:0x63], "bosses": slot[0x68:0x6F],
                    "item_bits": slot[0xB0:0xF0], "door_bits": slot[0xF0:0x130],
                    "save_stations": slot[0x138:0x148], "map_stations": slot[0x148:0x14F], "area": slot[0x158:0x15A]}
            check(f"{label}: working memory holds the decoded values",
                  all(memory[k][:len(v)] == v for k, v in same.items()))
            explored = bytes.fromhex(s["map"][s["station"]["area"]]) if s["station"]["area"] < 7 else b""
            check(f"{label}: working memory holds the current area's map",
                  all(a & b == a for a, b in zip(explored, memory["explored_current_area"])))
            hours = s["time"]["hours"] * 3600 + s["time"]["minutes"] * 60 + s["time"]["seconds"]
            later = [int.from_bytes(memory["time"][i:i + 2], "little") for i in (2, 4, 6)]
            check(f"{label}: working memory clock runs on from the decoded one",
                  0 <= later[2] * 3600 + later[1] * 60 + later[0] - hours <= 120)
        for letter, seen in screen[name].items():
            s = cart["slots"]["ABC".index(letter)]
            if seen is None:
                check(f"{name} {letter}: the game shows NO DATA", s["state"] != "ok")
                continue
            tanks = (s["energy"]["maximum"] - 99) // 100
            check(f"{name} {letter}: file list screen",
                  seen == {"energy": s["energy"]["current"] % 100, "tanks": tanks,
                           "time": f"{s['time']['hours']:02}:{s['time']['minutes']:02}"})
    print(f"{len(failed)} failed")
    raise SystemExit(bool(failed))


if __name__ == "__main__":
    main()
