#!/usr/bin/env python3
"""Check the decoding against the save's own checksums and the values read off the game's screens.

Usage: uv run verify.py
"""
import hashlib, json, sys
from pathlib import Path

import decode

HERE = Path(__file__).parent
failures = 0


CAPACITY = {"APC": 1, "T Cptr": 1, "Lander": 2, "Cruiser": 2}


def check(label, ok):
    global failures
    failures += not ok
    print(("ok    " if ok else "FAIL  ") + label)


def main():
    data = (HERE / "input/advance-wars.sav").read_bytes()
    tables = json.loads((HERE / "data/tables.json").read_text())
    save = json.loads((HERE / "data/save.json").read_text())
    screen = json.loads((HERE / "input/screen.json").read_text())
    p = save["profile"]
    check("data/save.json is what decode.py produces",
          save == json.loads(json.dumps(decode.decode(data, tables, "advance-wars.sav"))))
    check("save matches the recorded SHA-256", save["sha256"] == hashlib.sha256(data).hexdigest())
    check("all 16 sectors pass their checksums", sum(s["checksum_ok"] for s in save["sectors"]) == 16)
    check("coins match the shop screen", p["coins"] == screen["coins"])
    check("campaign score matches the Rank screen", p["campaign_score"] == screen["rank"]["campaign_score"])
    war = {m["map"]: [r["points"] for r in m["records"]] for m in p["war_room"]}
    for name, points in screen["war_room_points"].items():
        check(f"War Room points on {name} match the Records screen", war[name] == points)
    lessons = {l["name"]: l["rank"] for l in p["training"]}
    check("Field Training ranks match the lesson list",
          all(lessons[n] == r for n, r in screen["training_ranks_seen"].items()))
    for label, seen in screen["battles"].items():
        g = save["battles"][label]
        check(f"{label}: map, day and neutral properties match the status screen",
              (g["map"], g["day"], g["neutral"]) == (seen["map"], seen["day"], seen["neutral"]))
        check(f"{label}: officers, properties, income and funds match",
              [[a["officer"], a["properties"], a["income"], a["funds"]] for a in g["armies"]] == seen["armies"])
        if "units" in seen:
            check(f"{label}: unit list matches",
                  sorted([u["type"], u["hp"], u["fuel"], u["ammo"]] for u in g["armies"][0]["units"]) == sorted(seen["units"]))
        if "unit_count" in seen:
            check(f"{label}: unit count matches", len(g["armies"][0]["units"]) == seen["unit_count"])
        if "funds_per_property" in seen:
            check(f"{label}: funds per property matches the rules screen", g["funds_per_property"] == seen["funds_per_property"])
    check("rank number, title and insignia match the Rank screen",
          all(p["rank"][k] == screen["rank"][k] for k in ("number", "title", "insignia")))
    check("playable officers match the officer selection screen",
          sorted(o["name"] for o in p["unlocks"]["officers"] if o["unlocked"]) == sorted(screen["officers"]))
    check("maps on sale match the shop screen",
          [[i["name"], i["price"]] for i in p["unlocks"]["shop"] if i["state"] == "on sale" and i["kind"] == "map"]
          == screen["shop"])
    deployed = {d["type"]: [d["deployed"], d["lost"]] for d in save["battles"]["Campaign battle"]["armies"][0]["deployment"]}
    check("Campaign deployment counts match the Unit status screen",
          all(deployed[k] == v for k, v in screen["campaign_deployment"].items()))
    everything = list(save["battles"].values()) + [r["battle"] for r in save["history"] if "battle" in r]
    check(f"in all {len(everything)} battles, no army has more units than deployed minus lost",
          all(d["alive"] <= d["deployed"] - d["lost"] for g in everything for a in g["armies"] for d in a["deployment"]))
    check("in all battles, property counts agree with the map cells",
          all(a["properties"] == a["owned_on_map"] for g in everything for a in g["armies"]))
    check("in all battles, every unit aboard is named by exactly one transport in its army",
          all("carrier" in u for g in everything for a in g["armies"] for u in a["units"] if u["aboard"])
          and all(sum(len(u["cargo"]) for u in a["units"]) == sum(u["aboard"] for u in a["units"])
                  for g in everything for a in g["armies"]))
    check("in all battles, only transports carry, and no more than they hold",
          all(len(u["cargo"]) <= CAPACITY.get(u["type"], 0) for g in everything for a in g["armies"] for u in a["units"]))
    check("in all battles, only Subs are submerged",
          all(u["type"] == "Sub" for g in everything for a in g["armies"] for u in a["units"] if u["submerged"]))
    vs = save["battles"]["Vs. battle"]
    seen = screen["vs_rules"]
    check("Vs. battle: rules match the in-battle Rules screen",
          all(vs["rules"][k] == seen[k] for k in ("fog", "weather", "turn_limit", "capture_limit", "co_power", "animations"))
          and vs["funds_per_property"] == seen["funds"])
    check("Vs. battle: players and teams match the Team screen",
          [[a["officer"], a["player"], a["team"]] for a in vs["armies"]] == screen["vs_teams"])
    check("in all battles, both copies of each army's team agree",
          all(a["team"] == a["team_in_record"] for g in everything for a in g["armies"]))
    check("in all battles, it is the turn of an army in the battle, and every army has a player or computer",
          all(g["turn"] in [a["army"] for a in g["armies"]] for g in everything)
          and all(a["player"] != "?" for g in everything for a in g["armies"]))
    check("in all battles, only Infantry and Mech on a property they do not own are capturing",
          all(u["type"] in ("Infantry", "Mech") and not u["aboard"]
              and bytes.fromhex(g["terrain"])[u["y"] * g["width"] + u["x"]] & 31 in (6, 8, 10, 11, 14)
              and bytes.fromhex(g["terrain"])[u["y"] * g["width"] + u["x"]] >> 5 != a["army"]
              and u["capture"] < 20
              for g in everything for a in g["armies"] for u in a["units"] if u["capture"]))
    for label, g in save["battles"].items():
        check(f"{label}: property counts agree with the map cells",
              all(a["properties"] == a["owned_on_map"] for a in g["armies"]))
        units = [u for a in g["armies"] for u in a["units"]]
        check(f"{label}: {len(units)} units are on the map with HP, fuel and ammo in range",
              all(u["x"] < g["width"] and u["y"] < g["height"] and 1 <= u["hp"] <= 10 and u["fuel"] <= u["max_fuel"]
                  and u["ammo"] <= u["max_ammo"] for u in units))
    log = p["campaign"]["log"]
    check("the campaign log runs from the first mission up to the current one",
          [e["mission"] for e in log] == list(range(p["campaign"]["mission"])))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
