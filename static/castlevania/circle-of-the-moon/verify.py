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
    data = decode.decode((decode.HERE / "input/cotm.sav").read_bytes(), rom)
    files = data["files"]
    check("castle layout has every square the game counts", len(data["castle"]) == decode.MAP_SQUARES,
          f"{len(data['castle'])} vs {decode.MAP_SQUARES}")
    for f in files:
        who = f"file {f['file']}"
        ups = f["hp_ups"] + f["mp_ups"] + f["heart_ups"]
        check(f"{who}: max-up counters equal collected pickup flags", ups == f["maxup_flags_set"],
              f"{ups} vs {f['maxup_flags_set']}")
        check(f"{who}: stored square count equals mapped squares", f["squares_stored"] == f["squares_counted"],
              f"{f['squares_stored']} vs {f['squares_counted']}")
        check(f"{who}: slot checksum is correct", f["checksum_ok"])
        gap = [final - base for base, final in f["stats"].values()]
        check(f"{who}: worn equipment explains the stat changes", gap == f["equipment_bonus"],
              f"{gap} vs {f['equipment_bonus']}")
        cards = [(f["equipped"]["DSS attribute card"], f["attribute_cards"]),
                 (f["equipped"]["DSS action card"], f["action_cards"])]
        check(f"{who}: selected DSS cards are held", all(c == "none" or c in held for c, held in cards),
              ", ".join(c for c, _ in cards))
        if f["class"] == "Magician":
            n = len(f["attribute_cards"]) + len(f["action_cards"])
            check(f"{who}: Magician mode holds every card", n == 20, f"{n}/20")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
