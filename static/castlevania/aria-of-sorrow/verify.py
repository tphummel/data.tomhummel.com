"""Consistency checks behind the report: independent values in the save that should agree.

Usage: uv run verify.py
"""
import sys

import decode

failed = 0


def check(label, ok, detail=""):
    global failed
    failed += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {label}" + (f": {detail}" if detail else ""))


def main():
    rom = decode.load_reference()
    d = decode.decode((decode.HERE / "input/aos.sav").read_bytes(), rom)
    for f in d["files"]:
        who = f"file {f['file']}"
        for slot, key in (("Weapon", "weapons"), ("Armor", "armor"), ("Accessory", "armor")):
            name = f["equipped"][slot]
            check(f"{who}: equipped {slot.lower()} is in the inventory", f[key].get(name, 0) > 0, name)
        for slot, key in (("Bullet soul", "red"), ("Guardian soul", "blue"), ("Enchanted soul", "yellow")):
            name = f["equipped"][slot]
            check(f"{who}: equipped {slot.lower()} is held", name == "none" or f[key][name] > 0, name)
        held = sum(sum(f[k].values()) for k in ("red", "blue", "yellow"))
        check(f"{who}: lifetime soul counter is at least the souls held", f["souls_total"] >= held,
              f"{f['souls_total']} vs {held}")
        check(f"{who}: map percentage recomputed from the map bits matches the stored one",
              f["map_tenths_counted"] == round(f["completion"] * 10),
              f"{f['map_tenths_counted']} vs {round(f['completion'] * 10)}")
        off = [n for n in f["abilities_on"] if not f["ability"][n]]
        check(f"{who}: switched-on abilities are held", not off, ", ".join(off))
        lost = [n for k, group in (("Weapons", "weapons"), ("Armor", "armor"), ("Accessories", "armor"),
                                   ("Bullet souls", "red"), ("Guardian souls", "blue"),
                                   ("Enchanted souls", "yellow"))
                for n in f["recent"][k] if not f[group][n]]
        check(f"{who}: recently equipped things are held", not lost, ", ".join(lost))
        odd = [e["name"] for e in f["bestiary"] if (e["got1"] or e["got2"]) and not e["defeated"]]
        check(f"{who}: every obtained drop is from a defeated enemy", not odd, ", ".join(odd))
        missing = {p["what"] for p in f["pickups_missing"]}
        odd = [n + " (soul)" for n, c in f["ability"].items() if not c and n + " (soul)" not in missing]
        check(f"{who}: every ability not held is still waiting to be picked up", not odd, ", ".join(odd))
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
