"""Re-run the consistency checks behind the report.

Usage: uv run verify.py --rom GAME.gba [SAVE.sav]
"""
import argparse
import json
import struct
from collections import Counter
from pathlib import Path

import decode

HERE = Path(__file__).parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("save", nargs="?", default=HERE / "input/ffta.sav")
    ap.add_argument("--rom", required=True)
    args = ap.parse_args()
    rom = decode.Rom(args.rom)
    save = decode.ordinary_save(Path(args.save).read_bytes())
    buf = save["buf"]
    d = decode.decode(buf, rom)

    def check(label, ok, detail=""):
        print(f"{'PASS' if ok else 'FAIL'}  {label}" + (f": {detail}" if detail else ""))

    worn = Counter(n for u in d["units"] for n in u["equipment"])
    listed = Counter({i["name"]: i["equipped"] for i in d["inventory"] if i["equipped"]})
    check("inventory equipped counts equal the gear units wear", worn == listed)
    check("map positions are exactly 1..30",
          sorted(a["position"] for a in d["world_map"]) == list(range(1, 31)))
    check("Shortsword teaches First Aid",
          any(t["ability"] == "First Aid" for t in rom.item(1)["teaches"]))
    alloy = [q for q in d["quests"] if q["name"] == "Crusite Alloy"]
    check("Crusite Alloy quest rewards Crusite Alloy",
          bool(alloy) and "Crusite Alloy" in alloy[0]["reward_items"])
    def of_job(job):
        packed = struct.unpack_from("<I", rom.b, decode.JOBS + 52 * job + 18)[0]
        return [(packed >> 3 * k) & 7 for k in range(1, 9)]

    records = [bytes.fromhex(u["raw_record"]) for u in d["units"]]
    odd = [u["name"] for u, r in zip(d["units"], records) if list(r[0x0D:0x15]) != of_job(r[7])]
    print(f"NOTE  elemental affinities differ from the job's for: {', '.join(odd) or 'no one'}")
    check("data/tables.json decodes this save exactly as the ROM does",
          decode.decode(buf, decode.Tables(HERE / "data/tables.json")) == decode.decode(buf, rom))
    skills = [a for u in d["units"] for j in u["jobs"] for a in j["abilities"] if a["mastered"]]
    short = sum(a["ap"] < a["cost"] for a in skills)
    print(f"NOTE  {short} of {len(skills)} mastered flags have less AP than the ability costs")

    check("save checksum", save["crc_ok"])
    got = decode.missions(buf, rom)["count"]
    check("cleared-mission flags add up to the game's counter", got == d["missions_cleared"],
          f"flags {got}, counter {d['missions_cleared']}")
    check("clan rewards received are exactly the ones the skill levels qualify for",
          all(r["received"] == r["qualified"] for r in d["clan_rewards"]))
    cards = d["law_cards"] + [rom.law_card(i) for i in range(1, 177)]
    check("every law card id resolves to a name",
          all(c["name"] not in ("", "-") and "?" not in c["name"] and "dummy" not in c["name"] for c in cards))


    screen = json.loads((HERE / "input/screen.json").read_text())
    print("\nAgainst what the game showed (input/screen.json):")
    counts = {q["name"]: q["clear_count"] for q in d["quests"]}
    check("the number of days, battles or enemies each quest asks for",
          all(counts[n] == v[0] for n, v in screen["clear_conditions"].items()),
          f"{len(screen['clear_conditions'])} quests")
    status = {q["name"]: q["status"] for q in d["quests"]}
    seen = [n for n in screen["pub_visit"]["missions"] if n in status]
    check("every saved quest the pub listed was marked as on offer",
          all(status[n].startswith("on offer") for n in seen), f"{len(seen)} quests")
    check("gil, date and play time", (d["gil"], d["date"]) == (screen["gil"], screen["date"])
          and d["play_time"].startswith(screen["play_time_shown"]))
    clan = screen["clan"]
    check("clan level, points, missions, skills and freed areas",
          (d["clan_level"], d["clan_exp"], d["missions"]["count"]) == (clan["level"], clan["points"], clan["missions"])
          and {s["name"]: s["level"] for s in d["clan_skills"]} == clan["skills"]
          and sum(a["freed"] for a in d["world_map"]) == clan["freed_areas"])
    check("laws in force", d["laws_in_force"]["forbidden"] == screen["laws_forbidden"]
          and d["laws_in_force"]["recommended"] == screen["laws_recommended"])
    check("law cards and mission items held",
          (len(d["law_cards"]), len(d["mission_items"])) == (screen["law_cards_held"], screen["mission_item_slots"]))
    sent = screen["mission_in_progress"]
    check("the unit away on a mission",
          {(u["name"], u["dispatched_on"]) for u in d["units"] if u["dispatched_on"]}
          == {(sent["dispatched"], sent["name"])})
    cleared = [n for n, m in enumerate(d["missions"]["listed"], 1) if m["cleared"]]
    check("mission report, all 300 entries", cleared == screen["mission_report_cleared"])
    keys = ["name", "job", "yellow_cards", "red_cards", "move", "jump", "evade"]
    mine = sorted(tuple(u[k] for k in keys) for u in d["units"])
    theirs = sorted(tuple(u[k] for k in keys) for u in screen["units"])
    check(f"name, job, cards, Move, Jump and Evade of all {len(theirs)} units", mine == theirs,
          "" if mine == theirs else str(set(mine) ^ set(theirs)))


if __name__ == "__main__":
    main()
