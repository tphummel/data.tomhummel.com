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
    for f in decode.decode((decode.HERE / "input/hod.sav").read_bytes(), rom)["files"]:
        who = f"file {f['file']}"
        for drop in ("drop1", "drop2"):
            odd = [n for n, v in f[drop].items() if v and not f["defeated"][n]]
            check(f"{who}: every {drop} obtained is from a defeated enemy", not odd, ", ".join(odd))
        odd = [n for n, v in f["furniture_placed"].items() if v and not f["furniture_owned"][n]]
        check(f"{who}: placed furniture is all owned", not odd, ", ".join(odd))
        check(f"{who}: equipped spell book is owned", f["spellbook"] == "none" or f["spellbooks"][f["spellbook"]])
        check(f"{who}: stats are plausible", 0 < f["level"] <= 99 and 0 <= f["completion"] <= 200)
        check(f"{who}: completion recomputed from the two maps matches the stored one",
              f["completion_counted"] == f["completion"], f"{f['completion_counted']} vs {f['completion']}")
        missing = {p["what"] for p in f["pickups_missing"]}
        odd = [n for k in ("relics", "furniture_owned") for n, v in f[k].items() if v and n in missing]
        check(f"{who}: owned relics and furniture are not listed as uncollected", not odd, ", ".join(odd))
    for f in decode.decode((decode.HERE / "input/hod.sav").read_bytes(), rom)["files"]:
        at = f["saved_at"]
        check("the stored save position is a save room", rom.cells.get((at["x"], at["y"]), 0) & 0x8000,
              f"Castle {at['castle']}, square {at['x']}, {at['y']}")
        check("every event flag that is set has a name", not f["events_unnamed"], str(f["events_unnamed"] or ""))
        check("the whip tip in use is owned", f["whip_tip"] == "none" or f["whip"][f["whip_tip"]], f["whip_tip"])
    rush = decode.decode((decode.HERE / "input/hod.sav").read_bytes(), rom)["boss_rush"]
    shown = [r["time"] for level in rush.values() for r in level if r["time"]]
    # Read off the game's Boss Rush score screen in mGBA.
    check("Boss Rush times match the game's score screen",
          shown == ["06:13:76", "07:12:81", "05:27:31", "05:58:88", "04:21:86", "11:13:28"], ", ".join(shown))
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
