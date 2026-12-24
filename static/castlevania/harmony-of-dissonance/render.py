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
def build(data, own=True):
    """The report as a Doc. own: the published one, with screenshots."""
    files = data["files"]
    doc = Doc(own)
    f = max(files, key=lambda f: f["level"])
    doc.hero("Castlevania: Harmony of Dissonance", "Harmony of Dissonance", f"Juste's save, player {f['name']}",
             [("Play time", f["play_time"]), ("Level", f["level"]), ("Completion", f"{f['completion']}%"),
              ("Gold", f"{f['gold']:,}"), ("Bosses", f"{have(f['bosses'])}/{len(f['bosses'])}"),
              ("Bestiary", f"{have(f['defeated'])}/{len(f['defeated'])}")])
    doc.own_save_link()
    if own:
        doc.screens(HERE, [
            ("title", "Title screen"),
            ("action", "Juste fighting a Peeping Eye in the Sky Walkway and Chapel of Dissonance"),
            ("status", "TOM's status screen"),
            ("map", "The in-game map of Castle B"),
            ("boss-rush", "Boss Rush records, Easy"),
        ])

    records = [[level, r["rank"], r["bosses"], r["time"]]
               for level, ranks in data["boss_rush"].items() for r in ranks if r["time"]]
    doc.heading(2, "Boss Rush records")
    doc.para("The records on the game's score screen. They belong to the cartridge, not to a file.")
    if records:
        doc.table(["Difficulty", "Rank", "Bosses beaten", "Time"], records, numeric=(1, 2, 3))
    else:
        doc.para("No records yet.")

    for f in files:
        # With more than one file, headings carry the name to tell them apart.
        of = f" ({f['name']})" if len(files) > 1 else ""
        doc.heading(2, f"File {f['file']}: {f['name']}")
        doc.table(["Stat", "Value"], [["Level", f["level"]], ["EXP", f"{f['exp']:,}"], ["HP", f["hp"]],
                  ["MP", f["mp"]], ["Hearts", f["hearts"]], ["STR", f["str"]], ["DEF", f["def"]],
                  ["INT", f["int"]], ["LCK", f["lck"]], ["Sub-weapon", f["subweapon"]],
                  ["Spell book", f["spellbook"]],
                  ["Whip tip", f["whip_tip"]], ["Relics switched on", f"{len(f['relics_on'])}/{len(f['relics'])}"],
                  ["Saved in", f"Castle {f['saved_at']['castle']}"], ["Breakable wall flags set", f["walls_flags"]],
                  ["Armor worn", ", ".join(f["equipped"])]], numeric=(1,))
        doc.heading(2, "Collections" + of)
        sets = [("Relics", "relics"), ("Spell books", "spellbooks"), ("Whip attachments", "whip"),
                ("Furniture owned", "furniture_owned"), ("Furniture placed", "furniture_placed"),
                ("Kinds of equipment held", "equipment"), ("Kinds of item held", "items"),
                ("Enemies defeated", "defeated"), ("First drop obtained", "drop1"),
                ("Second drop obtained", "drop2"), ("Bosses defeated", "bosses")]
        doc.table(["Collection", "Have", "Of"], [[t, have(f[k]), len(f[k])] for t, k in sets], numeric=(1, 2))
        doc.heading(2, "Relics, books, whip and furniture" + of)
        for title, key in sets[:4]:
            doc.heading(3, title)
            doc.table(["Name", "Have"], [[n, yes(v)] for n, v in f[key].items()])
        doc.heading(2, "Equipment" + of)
        doc.heading(3, f"Held ({have(f['equipment'])})")
        doc.table(["Item", "Count"], [[n, v] for n, v in f["equipment"].items() if v], numeric=(1,))
        doc.heading(2, "Items" + of)
        doc.table(["Item", "Count"], [[n, v] for n, v in f["items"].items() if v], numeric=(1,))
        doc.heading(2, "Castle maps" + of)
        doc.para("Visited squares are blue, unvisited ones pale; red squares are save rooms, yellow squares warp rooms, dashed "
                 "edges doors.")
        cells = {(x, y): v for x, y, v in data["map"]["cells"]}
        for name, key in (("Castle A", "castle_a"), ("Castle B", "castle_b")):
            seen = {tuple(c) for c in f[key]}
            doc.heading(3, f"{name}: {len(seen)} of {len(cells)} squares")
            doc.svg(f"{name} map",
                    {c: ("s" if v & 0x8000 else "w" if v & 0x4000 else "v") if c in seen else "u"
                     for c, v in cells.items()}, data["map"]["edges"],
                    [(f["saved_at"]["x"], f["saved_at"]["y"], "saved here")]
                    if name.endswith(f["saved_at"]["castle"]) else [])
        doc.heading(2, "Story and events" + of)
        doc.para(f"{sum(f['events'].values())} of {len(f['events'])} named event flags are set.")
        doc.table(["Event", "Set"], [[n, "yes" if v else "no"] for n, v in f["events"].items()])
        doc.heading(2, "Bestiary" + of)
        doc.para("Enemy figures come from the game; the Defeated and drop columns from the save. A tick marks a "
                 "drop already obtained and a dash means there is none.")
        got = lambda e, k, g: f"{e[k]} ✓" if e[g] else e[k] or "–"
        doc.table(["#", "Enemy", "Defeated", "Lv", "HP", "EXP", "ATK", "DEF", "Drop 1", "Drop 2"],
                  [[e["id"] + 1, e["name"], yes(e["defeated"]), e["level"], e["hp"], e["exp"], e["attack"],
                    e["defense"], got(e, "drop1", "got1"), got(e, "drop2", "got2")] for e in f["bestiary"]],
                  numeric=(0, 3, 4, 5, 6, 7))
    everywhere = [(p["what"], p["where"]) for p in json.loads((HERE / "locations.json").read_text())]
    doc.heading(2, "What is left for 100%")
    intro = "The save does not record what has ever been held, so equipment that was used up or sold is listed too."
    if all(f["completion"] >= 200 and all(f["bosses"].values()) for f in files):
        intro = ("The game's own figures are done: 200.0% completion and every boss. What remains is the "
                 "bestiary and the collections. " + intro)
    doc.para(intro)
    for f in files:
        waiting = [(p["what"], p["where"]) for p in f["pickups_missing"]]
        doc.heading(3, f"{f['name']}: still to do")
        rows = [["Bestiary", e["name"], "not yet defeated; where it lives is not decoded"]
                for e in f["bestiary"] if not e["defeated"]]
        rows += [["Pickup", w, place] for w, place in waiting]
        rows += [["Boss", b, "not yet defeated"] for b, done in f["bosses"].items() if not done]
        if f["completion"] < 200:
            rows.append(["Map", f"completion is {f['completion']}% of 200%", "the grey squares on the maps"])
        doc.table(["Kind", "What", "Where"], rows)
        doc.heading(3, f"{f['name']}: equipment not held")
        doc.table(["Item", "How to get it"], [[n, how_to_get(n, f["bestiary"], waiting, everywhere)]
                                              for n, v in f["equipment"].items() if not v])
        drops = [[e["name"], e[k]] for e in f["bestiary"] for k, g in (("drop1", "got1"), ("drop2", "got2"))
                 if e[k] and not e[g]]
        doc.heading(3, f"{f['name']}: drops never obtained ({len(drops)})")
        doc.table(["Enemy", "Drop"], drops)
    return doc


def main():
    data = json.loads((HERE / "data/save.json").read_text())
    build(data).write(HERE, "Harmony of Dissonance")


if __name__ == "__main__":
    main()
