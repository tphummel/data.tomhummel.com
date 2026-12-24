#!/usr/bin/env python3
"""Check the decoding against the save's own checksums and the values read off the game's screens.

Usage: uv run verify.py
"""
import hashlib, json, sys
from pathlib import Path

import account, decode, game

HERE = Path(__file__).parent
failures = 0


def check(label, ok):
    global failures
    failures += not ok
    print(("ok    " if ok else "FAIL  ") + label)


def main():
    data = (HERE / "input" / game.SAVE_FILE).read_bytes()
    tables = json.loads((HERE / "data/tables.json").read_text())
    save = json.loads((HERE / "data/save.json").read_text())
    screen = json.loads((HERE / "input/screen.json").read_text())
    check("data/save.json is what decode.py produces", save == json.loads(json.dumps(decode.decode(data, tables, game.SAVE_FILE))))
    check("save matches the recorded SHA-256", save["sha256"] == hashlib.sha256(data).hexdigest())
    check("header checksum", save["shared"]["checksum_ok"])
    check("all three files pass their checksums", all(s["used"] for s in save["slots"]))

    for s in save["slots"]:
        n = s["slot"]
        items = [i for u in s["units"] for i in u["items"]] + s["convoy"]
        check(f"file {n}: no item has more uses than its maximum ({len(items)} items)",
              all(i["uses"] is None or i["uses"] <= i["max_uses"] for i in items))
        check(f"file {n}: every unit, class and item has a name",
              all(str(u["id"]) in tables["characters"] and str(u["class_id"]) in tables["classes"] for u in s["units"])
              and all(str(i["id"]) in tables["items"] for i in items))
        check(f"file {n}: every Con and Mov is a believable figure",
              all(0 < u["con"] <= 25 and 0 <= u["mov"] <= 15 for u in s["units"]))
        check(f"file {n}: no unit has defeated more enemies than it fought",
              all(r["kills"] <= r["battles"] for r in s["records"]))

    pairs = [(u[k], v) for s in save["slots"] for u in s["units"] if u["growth"] and u["growth"]["level_ups"] == 0
             for k, v in u["growth"]["average"].items()]
    same = sum(a == b for a, b in pairs)
    check(f"units with no level-ups have their base stats ({same} of {len(pairs)} exact, none below)",
          same >= len(pairs) * 0.98 and all(a >= b for a, b in pairs))

    for n, want in enumerate(screen["files"]):
        got = save["slots"][n]
        for key, value in want.items():
            have = got["time"]["text"] if key == "time" else got[key]
            check(f"file {n + 1} {key} as the file menu shows ({value})", have == value)
    find = lambda rows, name: next(r for r in rows if r["name"] == name)
    for want in screen["units"]:
        got = find(save["slots"][want["file"] - 1]["units"], want["name"])
        check(f"file {want['file']} {want['name']}: {len(want) - 2} values as on screen",
              all(got[k] == v for k, v in want.items() if k != "file"))
    for want in screen["records"]:
        got = find(save["slots"][want["file"] - 1]["records"], want["name"])
        check(f"file {want['file']} {want['name']}: battles, wins and losses", all(got[k] == v for k, v in want.items() if k != "file"))
    for n, want in screen.get("settings", {}).items():
        got = save["slots"][int(n) - 1]["settings"]
        check(f"file {n}: {len(want)} settings as the Options screen shows", all(got[k] == v for k, v in want.items()))
    if "items" in screen:
        w = screen["items"]
        got = find(save["slots"][w["file"] - 1]["units"], w["name"])["items"]
        check(f"file {w['file']} {w['name']}: items and uses", [[i["name"], i["uses"]] for i in got] == w["items"])
    for n, place in screen.get("army_at", {}).items():
        check(f"file {n}: army at {place}", save["slots"][int(n) - 1]["world"]["army_at"] == place)
    if "tactician" in screen:
        check("tactician name and gender", all(s["tactician"] == screen["tactician"] and s["gender"] == screen["gender"]
                                               for s in save["slots"][:2]))
    if "suspend" in screen:
        check("suspended battle's clock and chapter",
              any(x["time"]["text"] == screen["suspend"]["time"] and x["chapter"] == screen["suspend"]["chapter"] for x in save["suspends"]))
    if "suspend_units" in screen:
        got = {u["name"]: u for u in save["suspends"][0]["player"]}
        same = [w for w in screen["suspend_units"] if all(got.get(w["name"], {}).get(k) == v for k, v in w.items())]
        check(f"suspended battle: {len(same)} of {len(screen['suspend_units'])} units as in the game's memory",
              len(same) == len(screen["suspend_units"]) == len(got))
    for want in screen.get("rankings", []):
        got = next((r for r in save["rankings"] if r["table"] == want["table"]), {})
        check(f"ranking table {want['table']}", all(got.get(k) == v for k, v in want.items()))
    check("sound room percentage", save["sound_room"]["percent"] == screen["sound_percent"])
    if "locked_tracks" in screen:
        check("sound room: the greyed track numbers", [t["number"] for t in save["sound_room"]["locked"]] == screen["locked_tracks"])
    check("support conversation percentage", save["shared"]["support_percent"] == screen["support_percent"])

    cover = account.tally(data)
    check("data/coverage.json is current", cover == json.loads((HERE / "data/coverage.json").read_text()))
    print(f"unidentified non-blank bytes: {cover['totals']['unknown']}")
    print(f"{failures} failed")
    sys.exit(bool(failures))


if __name__ == "__main__":
    main()
