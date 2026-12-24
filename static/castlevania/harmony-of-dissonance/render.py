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
from report import Doc  # noqa: E402

yes = lambda v: "yes" if v else "no"
have = lambda d: sum(1 for v in d.values() if v)
missing = lambda d: ", ".join(k for k, v in d.items() if not v) or "nothing"
def main():
    data = json.loads((HERE / "data/save.json").read_text())
    files = data["files"]
    doc = Doc()
    f = files[0]
    doc.hero("Castlevania: Harmony of Dissonance", "Harmony of Dissonance", f"Juste's save, player {f['name']}",
             [("Play time", f["play_time"]), ("Level", f["level"]), ("Completion", f"{f['completion']}%"),
              ("Gold", f"{f['gold']:,}"), ("Bosses", f"{have(f['bosses'])}/{len(f['bosses'])}"),
              ("Bestiary", f"{have(f['defeated'])}/{len(f['defeated'])}")])
    doc.screens(HERE, [
        ("title", "Title screen"),
        ("action", "Juste fighting a Peeping Eye in the Clock Tower"),
        ("status", "TOM's status screen"),
        ("map", "The in-game map of Castle B"),
    ])

    for f in files:
        doc.heading(2, f"File {f['file']}: {f['name']}")
        doc.table(["Stat", "Value"], [["Level", f["level"]], ["EXP", f"{f['exp']:,}"], ["HP", f["hp"]],
                  ["MP", f["mp"]], ["Hearts", f["hearts"]], ["STR", f["str"]], ["DEF", f["def"]],
                  ["INT", f["int"]], ["LCK", f["lck"]], ["Sub-weapon", f["subweapon"]],
                  ["Spell book", f["spellbook"]],
                  ["Armor worn", ", ".join(f["equipped"])]], numeric=(1,))
        doc.heading(2, "Collections")
        sets = [("Relics", "relics"), ("Spell books", "spellbooks"), ("Whip attachments", "whip"),
                ("Furniture owned", "furniture_owned"), ("Furniture placed", "furniture_placed"),
                ("Kinds of equipment held", "equipment"), ("Kinds of item held", "items"),
                ("Enemies defeated", "defeated"), ("First drop obtained", "drop1"),
                ("Second drop obtained", "drop2"), ("Bosses defeated", "bosses")]
        doc.table(["Collection", "Have", "Of"], [[t, have(f[k]), len(f[k])] for t, k in sets], numeric=(1, 2))
        doc.para(f"The one enemy missing from the bestiary: {missing(f['defeated'])}.")
        doc.heading(2, "Relics, books, whip and furniture")
        for title, key in sets[:4]:
            doc.heading(3, title)
            doc.table(["Name", "Have"], [[n, yes(v)] for n, v in f[key].items()])
        doc.heading(2, "Equipment")
        doc.heading(3, f"Held ({have(f['equipment'])})")
        doc.table(["Item", "Count"], [[n, v] for n, v in f["equipment"].items() if v], numeric=(1,))
        doc.heading(3, f"Not held ({len(f['equipment']) - have(f['equipment'])})")
        doc.para("Not in the inventory at this save. It may never have been found, or was sold. " + missing(f["equipment"]) + ".")
        doc.heading(2, "Items")
        doc.table(["Item", "Count"], [[n, v] for n, v in f["items"].items() if v], numeric=(1,))
        doc.heading(2, "Castle maps")
        doc.para("Visited squares are filled; red squares are save rooms, yellow squares warp rooms, dashed "
                 "edges doors.")
        cells = {(x, y): v for x, y, v in data["map"]["cells"]}
        for name, key in (("Castle A", "castle_a"), ("Castle B", "castle_b")):
            seen = {tuple(c) for c in f[key]}
            doc.heading(3, f"{name}: {len(seen)} of {len(cells)} squares")
            doc.svg(f"{name} map",
                    {c: ("s" if v & 0x8000 else "w" if v & 0x4000 else "v") if c in seen else "u"
                     for c, v in cells.items()}, data["map"]["edges"])
        doc.heading(2, "Bestiary")
        doc.para("Enemy figures come from the game; the Defeated and drop columns from the save. A tick marks a "
                 "drop already obtained and a dash means there is none.")
        got = lambda e, k, g: f"{e[k]} ✓" if e[g] else e[k] or "–"
        doc.table(["#", "Enemy", "Defeated", "Lv", "HP", "EXP", "ATK", "DEF", "Drop 1", "Drop 2"],
                  [[e["id"] + 1, e["name"], yes(e["defeated"]), e["level"], e["hp"], e["exp"], e["attack"],
                    e["defense"], got(e, "drop1", "got1"), got(e, "drop2", "got2")] for e in f["bestiary"]],
                  numeric=(0, 3, 4, 5, 6, 7))
        doc.heading(2, "Pickups not collected")
        doc.para(f"{len(f['pickups_missing'])} of {f['pickups_total']} one-off pickups have no collected flag. "
                 "Sub-weapons are not counted.")
        doc.table(["Pickup", "Where"], [[p["what"], p["where"]] for p in f["pickups_missing"]])
    doc.write(HERE, "Harmony of Dissonance")


if __name__ == "__main__":
    main()
