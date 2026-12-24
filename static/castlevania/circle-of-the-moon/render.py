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


def build(data, own=True):
    """The report as a Doc. own: the published one, with screenshots."""
    files = data["files"]
    top = max(files, key=lambda f: f["level"])
    doc = Doc(own)
    doc.hero("Castlevania: Circle of the Moon", "Circle of the Moon", f"{len(files)} save file{'s' if len(files) > 1 else ''}; headline figures are {top['name']}'s",
             [("Play time", top["play_time"]), ("Level", top["level"]), ("Squares mapped", top["squares_stored"]),
              ("Max ups found", f"{top['maxup_flags_set']}/{MAXUPS}"),
              ("DSS cards", f"{len(top['attribute_cards']) + len(top['action_cards'])}/20"),
              ("Bosses", f"{have(top['bosses'])}/{len(top['bosses'])}")])

    doc.own_save_link()
    if own:
        doc.screens(HERE, [
            ("title", "Title screen"),
            ("action", "Nathan's whip landing on a poltergeist, just outside the save room"),
            ("status", "TOM's status screen"),
            ("map", "The in-game map, every square visited"),
        ])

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
        ["Saved in", *[f["location"] for f in files]],
        ["DSS combinations used", *[f"{len(f['combos'])}/100" for f in files]],
        ["Breakable walls broken", *[f"{len(f['walls_broken'])}/{f['walls_total']}" for f in files]],
        ["Warp rooms", *[", ".join(f["warps"]) for f in files]],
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

    doc.heading(2, "Card combinations used")
    doc.para("The save records each pairing that has been used; the game shows ??? for the others. "
             "A tick is used, a dot is both cards held but not yet used, a blank is a card missing.")
    for f in files:
        doc.heading(3, f"{f['name']}: {len(f['combos'])} of 100")
        used = {tuple(c) for c in f["combos"]}
        doc.table(["Action \\ attribute", *NAMES["attribute_cards"]],
                  [[a, *["✓" if (a, t) in used else "·" if a in f["action_cards"] and t in f["attribute_cards"]
                         else "" for t in NAMES["attribute_cards"]]] for a in NAMES["action_cards"]])

    doc.heading(2, "Relics")
    doc.table(["Relic", *[f["name"] for f in files]],
              [[r, *[yes(r in f["relics"]) for f in files]] for r in NAMES["relics"]])

    doc.heading(2, "Inventory")
    doc.para("Counts held, including what is worn. A dash means none.")
    doc.table(["Item", *[f["name"] for f in files]],
              [[n, *[f["inventory"].get(n, "–") for f in files]] for n in NAMES["equipment"]
               if any(n in f["inventory"] for f in files)], numeric=range(1, len(files) + 1))

    doc.heading(2, "Explored maps")
    doc.para("Visited squares are blue, unvisited ones pale; red squares are save rooms, yellow squares warp rooms, dashed edges "
             "doors and broken walls. Dots mark where the file was saved and any breakable walls not yet broken. Layout and walls are read from the ROM.")
    for f in files:
        seen = {tuple(c) for c in f["visited"]}
        here = tuple(f["saved_at"])
        flag = {(x, y, side): i for i, x, y, side in data["map"]["breakables"]}
        cells, edges, marks = {}, [], []
        for x, y, v in data["map"]["layout"]:
            if v >> 4:
                cells[(x, y)] = {1: "v", 2: "s", 3: "w"}[v >> 4] if (x, y) in seen else "u"
            for side, code, line in ((0, v >> 2 & 3, (x + 1, y, x + 1, y + 1)), (1, v & 3, (x, y + 1, x + 1, y + 1))):
                broken = code == 3 and flag.get((x, y, side)) in f["walls_broken"]
                if code:
                    edges.append((*line, "d" if code == 2 or broken else "e"))
                if code == 3 and not broken:
                    marks.append((x, y, "unbroken wall"))
        marks.append((*here, "saved here"))
        doc.heading(3, f"File {f['file']}: {f['name']}, {f['squares_stored']} squares")
        doc.svg(f"{f['name']}'s map", cells, edges, marks)

    doc.heading(2, "What is left for 100%")
    doc.para("Cards and equipment come from enemy drops read from the ROM. The save does not record what has "
             "ever been held, so equipment that was used up or sold is listed too.")
    for f in files:
        doc.heading(3, f"{f['name']}: still to do")
        rows = [["Boss", b, "not yet flagged as beaten"] for b, done in f["bosses"].items() if not done]
        if f["squares_stored"] < 980:
            rows.append(["Map", f"{980 - f['squares_stored']} squares", "the grey squares on the map"])
        if not f["arena_cleared"]:
            rows.append(["Arena", "Battle Arena", "not yet cleared"])
        rows += [["DSS card", c, how_to_get(f"{c} card", NAMES["enemies"])]
                 for key in ("attribute_cards", "action_cards") for c in NAMES[key] if c not in f[key]]
        rows += [["Relic", r, "not yet held"] for r in NAMES["relics"] if r not in f["relics"]]
        rows += [["Pickup", p["what"], p["where"]] for p in f["pickups_missing"]]
        walls = f["walls_total"] - len(f["walls_broken"])
        if walls:
            rows.append(["Walls", f"{walls} breakable walls", "marked with dots on the map"])
        if len(f["combos"]) < 100:
            rows.append(["DSS", f"{100 - len(f['combos'])} card combinations", "see the combinations table"])
        doc.table(["Kind", "What", "How or where"], rows)
        doc.heading(3, f"{f['name']}: equipment not held")
        doc.table(["Item", "How to get it"], [[n, "the Battle Arena reward" if n == "Shinning Armor"
                                               else how_to_get(n, NAMES["enemies"])]
                                              for n in NAMES["equipment"][:40] if n not in f["inventory"]])
    return doc


def main():
    data = json.loads((HERE / "data/save.json").read_text())
    build(data).write(HERE, "Circle of the Moon")


if __name__ == "__main__":
    main()
