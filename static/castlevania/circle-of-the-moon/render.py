# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown"]
# ///
"""Build index.html and report.md from data/save.json and METHODOLOGY.md.

Usage: uv run render.py
"""
import json
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from report import Doc, how_to_get  # noqa: E402

yes = lambda v: "yes" if v else "no"
have = lambda d: sum(1 for v in d.values() if v)
missing = lambda d: ", ".join(k for k, v in d.items() if not v) or "nothing"
NAMES = json.loads((HERE / "names.json").read_text())
MAXUPS = len(NAMES["maxup_flags"])


def main():
    data = json.loads((HERE / "data/save.json").read_text())
    files = data["files"]
    top = max(files, key=lambda f: f["level"])
    doc = Doc()
    doc.hero("Castlevania: Circle of the Moon", "Circle of the Moon", f"{len(files)} save file{'s' if len(files) > 1 else ''}; headline figures are {top['name']}'s",
             [("Play time", top["play_time"]), ("Level", top["level"]), ("Squares mapped", top["squares_stored"]),
              ("Max ups found", f"{top['maxup_flags_set']}/{MAXUPS}"),
              ("DSS cards", f"{len(top['attribute_cards']) + len(top['action_cards'])}/20"),
              ("Bosses", f"{have(top['bosses'])}/{len(top['bosses'])}")])

    doc.screens(HERE, [
        ("title", "Title screen"),
        ("action", "Nathan's whip landing on a poltergeist, just outside the save room"),
        ("status", "TOM's status screen"),
        ("map", "The in-game map, 100.0%"),
    ])

    doc.heading(2, "What is left for 100%")
    doc.para("Cards and equipment come from enemy drops read from the ROM. The save does not record what has "
             "ever been held, so equipment that was used up or sold is listed too.")
    for f in files:
        doc.heading(3, f"{f['name']}: still to do")
        rows = [["Boss", b, "not yet flagged as beaten"] for b, done in f["bosses"].items() if not done]
        if not f["arena_cleared"]:
            rows.append(["Arena", "Battle Arena", "not yet cleared"])
        rows += [["DSS card", c, how_to_get(f"{c} card", NAMES["enemies"])]
                 for key in ("attribute_cards", "action_cards") for c in NAMES[key] if c not in f[key]]
        rows += [["Relic", r, "not yet held"] for r in NAMES["relics"] if r not in f["relics"]]
        rows += [["Pickup", p["what"], p["where"]] for p in f["pickups_missing"]]
        doc.table(["Kind", "What", "How or where"], rows)
        doc.heading(3, f"{f['name']}: equipment not held")
        doc.table(["Item", "How to get it"], [[n, how_to_get(n, NAMES["enemies"])]
                                              for n in NAMES["equipment"][:40] if n not in f["inventory"]])

    doc.heading(2, "The files")
    doc.table(["", *[f"File {f['file']}: {f['name']}" for f in files]], [
        ["Class", *[f["class"] for f in files]],
        ["Play time", *[f["play_time"] for f in files]],
        ["Level", *[f["level"] for f in files]],
        ["EXP", *[f"{f['exp']:,}" for f in files]],
        ["HP / MP / Hearts", *[f"{f['hp']} / {f['mp']} / {f['hearts']}" for f in files]],
        *[[f"{s} (with equipment)", *[f"{f['stats'][s][0]} ({f['stats'][s][1]})" for f in files]]
          for s in files[0]["stats"]],
        *[[slot, *[f["equipped"][slot] for f in files]] for slot in files[0]["equipped"]],
        ["Sub-weapon", *[f["subweapon"] for f in files]],
        ["HP / MP / Heart max ups", *[f"{f['hp_ups']} / {f['mp_ups']} / {f['heart_ups']}" for f in files]],
        ["Squares mapped", *[f["squares_stored"] for f in files]],
        ["DSS cards", *[f"{len(f['attribute_cards']) + len(f['action_cards'])}/20" for f in files]],
        ["Relics", *[f"{len(f['relics'])}/8" for f in files]],
        ["Warp rooms", *[f"{len(f['warps'])}/5" for f in files]],
        ["Areas visited", *[f"{len(f['areas'])}/15" for f in files]],
        ["Battle Arena cleared", *[yes(f["arena_cleared"]) for f in files]],
    ], numeric=range(1, len(files) + 1))

    doc.heading(2, "Bosses")
    doc.table(["Boss", *[f["name"] for f in files]],
              [[b, *[yes(f["bosses"][b]) for f in files]] for b in files[0]["bosses"]])

    doc.heading(2, "DSS cards")
    for title, key in (("Attribute cards", "attribute_cards"), ("Action cards", "action_cards")):
        doc.heading(3, title)
        doc.table(["Card", *[f["name"] for f in files]],
                  [[c, *[yes(c in f[key]) for f in files]] for c in NAMES[key]])

    doc.heading(2, "Relics")
    doc.table(["Relic", *[f["name"] for f in files]],
              [[r, *[yes(r in f["relics"]) for f in files]] for r in NAMES["relics"]])

    doc.heading(2, "Inventory")
    doc.para("Counts held, including what is worn. A dash means none.")
    doc.table(["Item", *[f["name"] for f in files]],
              [[n, *[f["inventory"].get(n, "–") for f in files]] for n in NAMES["equipment"]
               if any(n in f["inventory"] for f in files)], numeric=range(1, len(files) + 1))

    doc.heading(2, "Explored maps")
    doc.para("Visited squares are filled. The layout is every square any file has visited, so walls and "
             "room types are not shown.")
    castle = [tuple(c) for c in data["castle"]]
    for f in files:
        seen = {tuple(c) for c in f["visited"]}
        doc.heading(3, f"File {f['file']}: {f['name']}, {len(seen)} of {len(castle)} squares")
        doc.svg(f"{f['name']}'s map", {c: "v" if c in seen else "u" for c in castle})

    doc.write(HERE, "Circle of the Moon")


if __name__ == "__main__":
    main()
