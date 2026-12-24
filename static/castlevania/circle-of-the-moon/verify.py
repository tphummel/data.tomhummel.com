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
    rooms = {(x, y) for x, y, v in data["map"]["layout"] if v >> 4}
    check("the ROM's castle layout has the number of squares the game counts", len(rooms) == decode.MAP_SQUARES,
          f"{len(rooms)} vs {decode.MAP_SQUARES}")
    for f in files:
        who = f"file {f['file']}"
        check(f"{who}: every visited square is a room in the ROM layout", {tuple(c) for c in f["visited"]} <= rooms)
        saved = [v >> 4 for x, y, v in data["map"]["layout"] if [x, y] == f["saved_at"]]
        check(f"{who}: the stored area and room point at a save room", saved == [2], f["location"])
        unheld = [c for c in f["combos"] if c[0] not in f["action_cards"] or c[1] not in f["attribute_cards"]]
        check(f"{who}: every used card combination is of cards held", not unheld, str(unheld or ""))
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
