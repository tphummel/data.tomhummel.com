"""Re-run the consistency checks behind the report.

Usage: uv run verify.py --rom GAME.gba [SAVE.sav]
"""
import argparse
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
    copies = list(decode.slots(Path(args.save).read_bytes()))
    buf = max(copies, key=lambda c: c["counter"])["buf"]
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
    old, new = sorted(copies, key=lambda c: c["counter"])[-2:]
    before = {q["id"]: q["days_left"] for q in decode.quests(old["buf"], rom)}
    drops = Counter(before[q["id"]] - q["days_left"] for q in decode.quests(new["buf"], rom)
                    if before.get(q["id"]) and q["days_left"])
    day = lambda c: c["buf"][0x2FBB]
    passed = (day(new) - day(old)) % 20
    fell = {k for k in drops if k > 0}  # a rise means the quest was posted again
    check("quest timers that fell did so by the number of days between the two copies",
          fell == {passed},
          f"{passed} days passed; {drops[passed]} fell by that much, "
          f"{sum(v for k, v in drops.items() if k < 0)} were reset higher")
    skills = [a for u in d["units"] for j in u["jobs"] for a in j["abilities"] if a["mastered"]]
    short = sum(a["ap"] < a["cost"] for a in skills)
    print(f"NOTE  {short} of {len(skills)} mastered flags have less AP than the ability costs")

    check("both save copies pass their checksums", all(c["crc_ok"] for c in copies))
    for c in copies:
        got = decode.missions(c["buf"], rom)["count"]
        stored = decode.u16(c["buf"], 0x76)
        check(f"copy {c['counter']}: cleared-mission flags add up to the game's counter",
              got == stored, f"flags {got}, counter {stored}")
    cards = d["law_cards"] + [rom.law_card(i) for i in range(1, 177)]
    check("every law card id resolves to a name",
          all(c["name"] not in ("", "-") and "?" not in c["name"] and "dummy" not in c["name"] for c in cards))


if __name__ == "__main__":
    main()
