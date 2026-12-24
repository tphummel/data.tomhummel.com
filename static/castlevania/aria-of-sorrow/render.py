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
def play_time_cs(frames):
    return f"{frames // 3600:02}:{frames // 60 % 60:02}:{frames % 60 * 100 // 60:02}"


def build(data, own=True):
    """The report as a Doc. own: the published one, with screenshots."""
    files = data["files"]
    top = max(files, key=lambda f: f["level"])
    doc = Doc(own)
    soul_groups = [("Bullet souls", "red"), ("Guardian souls", "blue"), ("Enchanted souls", "yellow"),
                   ("Ability souls", "ability")]
    kinds = lambda f: f"{sum(have(f[k]) for _, k in soul_groups)}/{sum(len(f[k]) for _, k in soul_groups)}"
    doc.hero("Castlevania: Aria of Sorrow", "Aria of Sorrow", f"{len(files)} save file{'s' if len(files) > 1 else ''}; headline figures are {top['name']}'s",
             [("Play time", top["play_time"]), ("Level", top["level"]), ("Map", f"{top['completion']}%"),
              ("Souls", kinds(top)),
              ("Bestiary", f"{sum(e['defeated'] for e in top['bestiary'])}/{len(top['bestiary'])}"), ("Gold", f"{top['gold']:,}"),
              ("Mode", "Hard" if top["hard_mode"] else "Normal")])
    head = [f"File {f['file']}: {f['name']}" for f in files]
    num = range(1, len(files) + 1)

    doc.own_save_link()
    if own:
        doc.screens(HERE, [
            ("title", "Title screen"),
            ("action", "Soma swinging Claimh Solais (staged: see the appendix)"),
            ("status", "TOM's status screen"),
            ("map", "The in-game map, 100.0% (staged: see the appendix)"),
        ])

    doc.heading(2, "The files")
    rows = [["Character", *[f["character"] for f in files]],
            ["Mode", *["Hard" if f["hard_mode"] else "Normal" for f in files]],
            ["Play time", *[f["play_time"] for f in files]],
            ["Map", *[f"{f['completion']}%" for f in files]]]
    for label, key in (("Level", "level"), ("EXP", "exp"), ("Gold", "gold"), ("HP", "hp"), ("MP", "mp"),
                       ("STR", "str"), ("CON", "con"), ("INT", "int"), ("LCK", "lck"),
                       ("Souls gained, lifetime counter", "souls_total")):
        rows.append([label, *[f"{f[key]:,}" for f in files]])
    rows.append(["Boss Rush best", *[play_time_cs(f["boss_rush_frames"]) for f in files]])
    rows.append(["Soul kinds held", *[kinds(f) for f in files]])
    for slot in top["equipped"]:
        rows.append([f"Equipped: {slot.lower()}", *[f["equipped"][slot] for f in files]])
    doc.table(["", *head], rows, numeric=num)

    rows = [["Abilities switched on", *[", ".join(f["abilities_on"]) for f in files]],
            ["Buttons", *[", ".join(f"{k} {v}" for k, v in f["buttons"].items()) for f in files]],
            ["Areas entered", *[f"{len(f['areas_seen'])}/12" for f in files]],
            ["Breakable walls broken", *[f"{sum(f['walls'].values())}/{len(f['walls'])}" for f in files]],
            *[[f"Recently equipped: {k.lower()}", *[", ".join(f["recent"][k]) for f in files]] for k in top["recent"]]]
    doc.table(["Setting", *head], rows)

    doc.heading(2, "Story and walls")
    doc.table(["Event", *head], [[n, *[yes(f["story"][n]) for f in files]] for n in top["story"]])
    doc.table(["Breakable wall", *head], [[n, *[yes(f["walls"][n]) for f in files]] for n in top["walls"]])

    doc.heading(2, "Bosses")
    note = "Defeat flags from the save."
    if not any(f["bosses"]["Chaos"] for f in files):
        note += (" No file has the flag for Chaos, the final boss; that may be because the game does not "
                 "save after that fight.")
    doc.para(note)
    doc.table(["Boss", *head], [[b, *[yes(f["bosses"][b]) for f in files]] for b in top["bosses"]])

    doc.heading(2, "Souls")
    doc.para("The number held of each soul. A dash means none.")
    for title, key in soul_groups:
        doc.heading(3, f"{title} ({top['name']}: {have(top[key])}/{len(top[key])})")
        doc.table(["#", "Soul", *head],
                  [[i + 1, n, *[f[key][n] or "–" for f in files]] for i, n in enumerate(top[key])],
                  numeric=(0, *range(2, len(files) + 2)))

    doc.heading(2, "Inventory")
    doc.para("The number held of each item at the time of saving. Items never found and items used up or "
             "sold look the same here.")
    for title, key in (("Weapons", "weapons"), ("Armor and accessories", "armor"), ("Consumables and key items", "consumables")):
        doc.heading(3, f"{title} ({top['name']}: {have(top[key])}/{len(top[key])} kinds)")
        doc.table(["Item", *head], [[n, *[f[key][n] or "–" for f in files]]
                                    for n in top[key] if any(f[key][n] for f in files)], numeric=num)
    doc.heading(2, "Castle map")
    doc.para("Visited squares are blue, unvisited ones pale; red squares are save rooms, yellow squares warp rooms, dashed edges "
             "doors. Dots mark pickups not yet collected (hover for the name). "
             "The separate block at the bottom left is part of the Chaotic Realm, which the game does not count.")
    cells = {(x, y): v for x, y, v in data["map"]["cells"]}
    for f in files:
        seen = {tuple(c) for c in f["visited"]}
        doc.heading(3, f"{f['name']}: {f['completion']}% ({len(seen)} squares)")
        doc.svg(f"{f['name']}'s map",
                {c: ("s" if v & 0x8000 else "w" if v & 0x4000 else "v") if c in seen else "u" for c, v in cells.items()},
                data["map"]["edges"],
                [(p["x"], p["y"], f"{p['what']} ({p['where']})") for p in f["pickups_missing"]])
        doc.para(f"Warp rooms opened: {f['warps_open']}. Breakable walls broken: {f['walls_broken']} of 13.")

    doc.heading(2, "Bestiary")
    doc.para("Enemy figures come from the game; the Defeated and drop columns from the save. A dash means the "
             "enemy has no such drop or soul.")
    for f in files:
        b = f["bestiary"]
        doc.heading(3, f"{f['name']}: {sum(e['defeated'] for e in b)} of {len(b)} defeated")
        got = lambda e, k, g: f"{e[k]} ✓" if e[g] else e[k] or "–"
        doc.table(["#", "Enemy", "Defeated", "HP", "EXP", "ATK", "DEF", "Soul", "Drop 1 (✓ obtained)", "Drop 2"],
                  [[e["id"] + 1, e["name"], yes(e["defeated"]), e["hp"], e["exp"], e["attack"], e["defense"],
                    e["soul"] or "–", got(e, "drop1", "got1"), got(e, "drop2", "got2")] for e in b],
                  numeric=(0, 3, 4, 5, 6))
    everywhere = [(p["what"], p["where"]) for p in json.loads((HERE / "names.json").read_text())["pickups"]]
    doc.heading(2, "What is left for 100%")
    intro = "The save does not record what has ever been held, so equipment that was used up or sold is listed too."
    if all(f["completion"] >= 100 for f in files):
        intro = "The map is done. What remains is souls, the bestiary and the collections. " + intro
    doc.para(intro)
    for f in files:
        waiting = [(p["what"], p["where"]) for p in f["pickups_missing"]]
        doc.heading(3, f"{f['name']}: still to do")
        rows = [["Soul", n, how_to_get(f"{n} (soul)", [], waiting)]
                for _, k in soul_groups for n, c in f[k].items() if not c]
        rows += [["Boss", b, "not yet defeated"] for b, done in f["bosses"].items() if not done and b != "Chaos"]
        if f["completion"] < 100:
            rows.append(["Map", f"{f['completion']}% explored", "the grey squares on the map"])
        rows += [["Bestiary", e["name"], "not yet recorded as defeated"] for e in f["bestiary"] if not e["defeated"]]
        rows += [["Pickup", p["what"], p["where"] + (f" ({p['needs']})" if p["needs"] else "")]
                 for p in f["pickups_missing"]
                 if not p["what"].endswith("(soul)")]  # souls are listed above
        doc.table(["Kind", "What", "How or where"], rows)
        doc.heading(3, f"{f['name']}: weapons, armor and accessories not held")
        doc.table(["Item", "How to get it"],
                  [[n, how_to_get(n, f["bestiary"], waiting, everywhere)]
                   for k in ("weapons", "armor") for n, c in f[k].items() if not c and n.strip("- ")])
        drops = [[e["name"], e[k]] for e in f["bestiary"] for k, g in (("drop1", "got1"), ("drop2", "got2"))
                 if e[k] and not e[g]]
        doc.heading(3, f"{f['name']}: drops never obtained ({len(drops)})")
        doc.table(["Enemy", "Drop"], drops)
    return doc


def main():
    data = json.loads((HERE / "data/save.json").read_text())
    build(data).write(HERE, "Aria of Sorrow")


if __name__ == "__main__":
    main()
