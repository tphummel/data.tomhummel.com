#!/usr/bin/env python3
# /// script
# dependencies = ["markdown"]
# ///
"""Turn data/save.json into report.md and index.html.

Usage: uv run render.py
"""
import html, json, re
from collections import Counter
from itertools import zip_longest
from pathlib import Path

HERE = Path(__file__).parent
CSS = """
:root{--bg:#f2efe8;--card:#fffdf8;--ink:#23201c;--mute:#726a5e;--line:#dbd3c2;--accent:#b4521f;--gold:#2f6f62}
@media (prefers-color-scheme:dark){:root{--bg:#12151a;--card:#1b1f26;--ink:#e6e2d8;--mute:#958f82;--line:#333945;--accent:#f08a4b;--gold:#63c3ad}}
*{box-sizing:border-box}
body{margin:0 auto;max-width:1080px;padding:24px;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,sans-serif}
h1,h2,h3{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;line-height:1.2}
h1{font-size:2.8rem;margin:.1em 0}
h2{font-size:1.8rem;margin:2.2em 0 .6em;border-bottom:3px double var(--accent);padding-bottom:.2em}
h3{font-size:1.2rem;margin:1.8em 0 .4em;color:var(--gold)}
a{color:var(--accent)}
header{background:var(--card);border:1px solid var(--line);border-top:6px solid var(--accent);border-radius:8px;padding:28px}
.kicker{margin:0;text-transform:uppercase;letter-spacing:.18em;font-size:.75rem;color:var(--mute)}
dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:20px 0 0}
dl div{border-left:3px solid var(--gold);padding-left:10px}
dt{font-size:.72rem;text-transform:uppercase;letter-spacing:.1em;color:var(--mute)}
dd{margin:0;font-size:1.5rem;font-variant-numeric:tabular-nums}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;background:var(--card);margin:.6em 0;font-size:.9rem}
th,td{border:1px solid var(--line);padding:5px 9px;text-align:left;vertical-align:top}
thead th{font-size:.75rem;text-transform:uppercase;letter-spacing:.06em;color:var(--mute)}
.screens,.maps{display:flex;flex-wrap:wrap;justify-content:center;align-items:flex-start;gap:18px}
.screens figure{margin:0;width:min(480px,100%)}
.screens img{display:block;width:100%;height:auto;image-rendering:pixelated;border:1px solid var(--line);border-radius:6px}
figcaption{font-size:.85rem;color:var(--mute);margin-top:4px}
.maps figure{margin:0;max-width:100%}
.maps .map{position:relative;border:1px solid var(--line);border-radius:6px;overflow:hidden}
.maps img{display:block;width:100%;height:auto;image-rendering:pixelated}
.maps svg{position:absolute;inset:0;width:100%;height:100%}
.maps .left{fill:#fff200;stroke:#000;stroke-width:2}
.maps .got{fill:none;stroke:#fff;stroke-width:2;opacity:.75}
.chip{display:inline-block;margin:2px;padding:1px 8px;border-radius:99px;border:1px solid var(--line);font-size:.82rem}
.chip.off{color:var(--mute);border-style:dashed;text-decoration:line-through}
details{margin:.6em 0}summary{cursor:pointer;color:var(--accent);font-weight:600}
pre{background:var(--card);border:1px solid var(--line);padding:10px;overflow-x:auto;font-size:.8rem}
code{font-size:.9em}
"""
CAPTIONS = [("files", "File 1 on the file select screen"), ("ingame", "Where file 1 picks up"),
            ("status", "Mario's status in file 1"), ("items", "The item pocket in file 1"),
            ("map", "The world map in file 1")]
STATS = [("hp", "HP"), ("bp", "BP"), ("pow", "POW"), ("def", "DEF"), ("speed", "SPEED"), ("stache", "STACHE")]


class Doc:
    def __init__(self):
        self.md, self.html = [], []

    def raw(self, markup, text=""):
        self.html.append(markup)
        if text:
            self.md.append(text + "\n")

    def heading(self, level, text, anchor=None):
        attr = f' id="{anchor}"' if anchor else ""
        self.raw(f"<h{level}{attr}>{html.escape(text)}</h{level}>", "#" * level + " " + text)

    def para(self, text):
        self.raw(f"<p>{html.escape(text)}</p>", text)

    def table(self, head, rows):
        cells = lambda tag, row: "".join(f"<{tag}>{html.escape(str(c))}</{tag}>" for c in row)
        self.raw('<div class="scroll"><table><thead><tr>' + cells("th", head) + "</tr></thead><tbody>"
                 + "".join("<tr>" + cells("td", r) + "</tr>" for r in rows) + "</tbody></table></div>",
                 "\n".join(["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
                           + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]))


def chips(doc, names):
    doc.raw("<p>" + "".join(f'<span class="chip">{html.escape(n)}</span>' for n in names) + "</p>",
            ", ".join(names) or "none")


def details(doc, label, names):
    doc.raw(f"<details><summary>{html.escape(label)} ({len(names)})</summary><p>"
            + "".join(f'<span class="chip">{html.escape(n)}</span>' for n in names) + "</p></details>",
            f"**{label} ({len(names)}):** " + ", ".join(names))


def taken(s):
    return sum(b["taken"] for b in s["blocks"])


def areas(s):
    out = {}
    for b in s["blocks"]:
        a = out.setdefault(b["area"], [0, 0, []])
        a[1] += 1
        if b["taken"]:
            a[0] += 1
        else:
            a[2].append(f"{b['name'] or 'Unlisted ' + b['kind']}: {b['holds']}")
    return out


def surplus(s):
    """(HP and BP points above the level table, all points above it)."""
    rows = [b["above_table"] for b in s["brothers"]]
    return sum(r["hp"] + r["bp"] for r in rows), sum(sum(r.values()) for r in rows)


def holding(s):
    """What is inside the uncollected blocks and bean spots: rows of (what, how many spots)."""
    left = Counter("Coins" if "coin" in b["holds"] else "Quest pickup (Beanstone or Bean Fruit)"
                   if b["holds"] == "quest pickup" else b["holds"] for b in s["blocks"] if not b["taken"])
    return sorted(left.items(), key=lambda x: (-x[1], x[0]))


def gives(entry):
    names = {100: "HP", 101: "BP", 102: "POW", 103: "DEF"}
    return ", ".join([f"+{v} {names[c]}" for c, v in entry["stats"]] + entry["effects"]) or "nothing"


def maps(doc, s):
    """One picture per room that still holds something, with every spot in it marked."""
    sizes = json.loads((HERE / "data/maps.json").read_text())
    rooms, areas_ = {}, {}
    for b in s["blocks"]:
        rooms.setdefault(b["room"], []).append(b)
    for r, spots in rooms.items():
        if str(r) in sizes:
            areas_.setdefault(spots[0]["area"], []).append(r)
    doc.heading(3, f"Maps of the {len(sizes)} rooms with something left", "maps")
    doc.para("Yellow dots are still to collect; white rings have been collected. A dot sits where the block "
             "hangs or the beans are buried. Moving background layers and water are not drawn.")
    for area, ids in areas_.items():
        left = sum(not b["taken"] for r in ids for b in rooms[r])
        figures, lines = "", []
        for n, r in enumerate(ids, 1):
            w, h = sizes[str(r)]
            marks = "".join(
                f'<circle class="{"got" if b["taken"] else "left"}" cx="{b["x"]}" cy="{b["y"] - b["height"]}" r="6">'
                f'<title>{html.escape(b["kind"] + ": " + b["holds"])}</title></circle>'
                for b in sorted(rooms[r], key=lambda b: not b["taken"]) if not b["outside"])
            caption = f"Room {r}: {sum(not b['taken'] for b in rooms[r])} of {len(rooms[r])} left"
            figures += (f'<figure style="width:{w}px"><div class="map"><img src="maps/room-{r}.png" loading="lazy" '
                        f'width="{w}" height="{h}" alt="{html.escape(area)}, room {r}">'
                        f'<svg viewBox="0 0 {w} {h}">{marks}</svg></div><figcaption>{caption}</figcaption></figure>')
            lines.append(f"[{caption}](maps/room-{r}.png)")
        doc.raw(f"<details><summary>{html.escape(area)} ({left} left, {len(ids)} rooms)</summary>"
                f'<div class="maps">{figures}</div></details>', f"**{area}:** " + ", ".join(lines))
    doc.raw('<p class="kicker">Game artwork © Nintendo</p>', "Game artwork © Nintendo.")


def build(save, appendix, screens=True, only=None):
    """only: the number of the one file to report on, or None for every file."""
    tables = json.loads((HERE / "data/tables.json").read_text())
    shown = [s for s in save["slots"] if only in (None, s["slot"])]
    used = [s for s in shown if s["used"]]
    main = max(used, key=lambda s: s["time"]["frames"])
    doc = Doc()
    levels = " / ".join(str(b["level"]) for b in main["brothers"])
    stats = [("Time on file", main["time"]["text"]), ("Levels", levels), ("Coins", f'{main["coins"]:,}'),
             ("Blocks and beans", f"{taken(main)} of {len(main['blocks'])}"),
             ("Saved at", main["location"])]
    doc.raw('<header><p class="kicker">Cartridge save report</p><h1>Mario &amp; Luigi: Superstar Saga</h1>'
            "<dl>" + "".join(f"<div><dt>{k}</dt><dd>{html.escape(str(v))}</dd></div>" for k, v in stats)
            + f'</dl><p class="kicker">Figures above are file {main["slot"]}</p></header>',
            "# Mario & Luigi: Superstar Saga\n\n" + " · ".join(f"**{k}:** {v}" for k, v in stats)
            + f"\n\nFigures above are file {main['slot']}.")
    if appendix:
        doc.raw('<p>Have a save of your own? <a href="tool/">Build a report from it</a>.</p>',
                "Have a save of your own? [Build a report from it](tool/index.html).")
    shots = [(n, c) for n, c in CAPTIONS if screens and (HERE / f"screens/{n}.png").exists()]
    if shots:
        doc.heading(2, "From the game")
        doc.raw('<div class="screens">' + "".join(
            f'<figure><img src="screens/{n}.png" width="480" height="320" alt="{html.escape(c)}">'
            f"<figcaption>{html.escape(c)}</figcaption></figure>" for n, c in shots) + "</div>"
            '<p class="kicker">Game artwork © Nintendo</p>',
            "\n\n".join(f"![{c}](screens/{n}.png)" for n, c in shots) + "\n\nGame artwork © Nintendo.")

    doc.heading(2, "At a glance" if only else "The files", "files")
    row = lambda label, fn: [label] + [fn(s) if s["used"] else "empty" for s in shown]
    doc.table([""] + [f"File {s['slot']}" for s in shown], [
        row("Play time", lambda s: s["time"]["text"]),
        row("Saved at", lambda s: s["location"]),
        row("Leading", lambda s: s["leader"]),
        row("Mario level", lambda s: s["brothers"][0]["level"]),
        row("Luigi level", lambda s: s["brothers"][1]["level"]),
        row("Coins", lambda s: f'{s["coins"]:,}'),
        row("Blocks and beans", lambda s: f"{taken(s)} of {len(s['blocks'])}"),
        row("Named events done", lambda s: f'{sum(e["set"] for e in s["events"])} of {len(s["events"])}'),
        row("Flags set, of 7,008", lambda s: f'{s["flags_set"]:,}'),
    ])

    for s in used:
        n = s["slot"]
        doc.heading(2, f"File {n}", f"file-{n}")
        doc.heading(3, "The brothers")
        bros = s["brothers"]
        rows = [["Level"] + [b["level"] for b in bros],
                ["Experience"] + [f'{b["exp"]:,}' for b in bros],
                ["To next level"] + [f'{b["next"]:,}' for b in bros]]
        for k, label in STATS:
            rows.append([label] + [str(b["total"][k]) + (f' ({b["base"][k]} without gear)'
                                   if b["total"][k] != b["base"][k] else "") for b in bros])
        rows += [["HP left"] + [b["hp"] for b in bros], ["BP left"] + [b["bp"] for b in bros],
                 ["Pants"] + [b["pants"] or "none" for b in bros],
                 ["Badge"] + [b["badge"] or "none" for b in bros],
                 ["Accessory"] + [b["accessory"] or "none" for b in bros]]
        doc.table(["", "Mario", "Luigi"], rows)

        doc.heading(3, "Where the stats came from", f"bonus-{n}")
        hp_bp, everything = surplus(s)
        doc.para("The game gives fixed gains at each level and then lets you add a bonus to one stat. "
                 "Coffee raises stats too. Base stats minus the fixed gains leaves what was added on top: "
                 f"{everything} points here, {hp_bp} of them in HP and BP.")
        doc.table(["Stat"] + [f"{b['name']}: {part}" for b in bros for part in ("fixed", "added")],
                  [[label] + [v for b in bros for v in (b["level_table"][k], f'+{b["above_table"][k]}')]
                   for k, label in STATS])

        fixed_points = [sum(b["above_table"].values()) for b in bros]
        doc.para(f"Mario has {fixed_points[0]} points above the fixed gains and Luigi {fixed_points[1]}: "
                 + " and ".join(f"{p / max(b['level'] - 1, 1):.1f}" for p, b in zip(fixed_points, bros))
                 + " per level-up, with coffee counted in. The save keeps only the totals, so it cannot say "
                   "what was picked at any one level.")

        doc.heading(3, "Bros. Attacks: " + " and ".join(f"{len(b['attacks'])} of {b['attacks_total']}" for b in bros),
                    f"attacks-{n}")
        doc.table(["Mario", "Luigi"], [list(row) for row in zip_longest(*[b["attacks"] for b in bros], fillvalue="")])

        doc.heading(3, "Suitcase")
        for label, kind in (("Items", "items"), ("Beans", "beans")):
            doc.table([label[:-1], "Held"], [[x["name"], x["count"]] for x in s[kind]])
        doc.para("Key items:")
        chips(doc, s["key_items"])
        for label, kind in (("Badges", "badges"), ("Pants", "pants"), ("Accessories", "accessories")):
            if s[kind]:
                doc.heading(3, f"{label}, in the order first got")
                about = ((lambda g: tables["accessory_text"][g["id"]]) if kind == "accessories"
                         else (lambda g: gives(tables[kind][g["id"]])))
                doc.table(["#", "Name", "Gives", "Held", "Worn by"],
                          [[i + 1, g["name"], about(g), g["held"], ", ".join(g["worn_by"])]
                           for i, g in enumerate(s[kind])])

        doc.heading(3, f"Blocks and beans: {taken(s)} of {len(s['blocks'])}", f"blocks-{n}")
        by_area = areas(s)
        doc.table(["Area", "Collected", "Left"], [[a, f"{g} / {t}", t - g] for a, (g, t, _) in by_area.items()])
        stray = sum(b["outside"] and not b["name"] and not b["taken"] for b in s["blocks"])
        if stray:
            doc.para(f"{stray} of those left are placed outside their room's edges and are not on the "
                     "randomizer's list of places. They may be unused, and they have no mark on a map.")
        doc.para("What the uncollected ones hold:")
        doc.table(["Inside", "Spots"], [list(r) for r in holding(s)])
        left = [(a, names) for a, (g, t, names) in by_area.items() if names]
        if left:
            doc.para("Where each one is:")
            for a, names in left:
                details(doc, a, names)

        if screens and (HERE / "data/maps.json").exists():
            maps(doc, s)

        changed = Counter(o["area"] for o in s["objects"] if o["set"])
        if changed:
            doc.heading(3, f"Room objects changed: {sum(changed.values())} of {len(s['objects'])}", f"objects-{n}")
            doc.para("Some large objects in rooms keep a flag of their own. The game's code gives their places "
                     "but no names, so they are counted by area.")
            every = Counter(o["area"] for o in s["objects"])
            doc.table(["Area", "Changed"], [[a, f"{c} of {every[a]}"] for a, c in changed.items()])

        placed = [f for f in s["story"] if f["areas"]]
        doc.heading(3, f"Story flags: {len(placed)} of {len(s['story'])} placed", f"story-{n}")
        doc.para("Most flags have no name. Reading the game's scripts shows which areas write them, so this is "
                 "where the file's story flags come from. A flag written from more than one area is counted "
                 "once, under \"Several areas\"; the rest have no write in the scripts decoded.")
        by_place = Counter(f["areas"][0] if len(f["areas"]) == 1 else "Several areas" for f in placed)
        doc.table(["Area", "Flags set"], [list(r) for r in by_place.most_common()]
                  + [["Not found in the scripts", len(s["story"]) - len(placed)]])

        doc.heading(3, "Script variables", f"variables-{n}")
        doc.para("Counters and states the scripts keep. None has a confirmed meaning; the areas are where "
                 "scripts write each one.")
        rows = []
        for kind, label in (("bytes", "Byte"), ("halfwords", "Halfword")):
            for i, v in s["variables"][kind].items():
                areas_ = s["variable_areas"][kind][i]
                rows.append([f"{label} {i}", v, ", ".join(areas_[:3]) + (f" and {len(areas_) - 3} more"
                             if len(areas_) > 3 else "") or "no write found"])
        doc.raw("<details><summary>Show the variables that are not zero</summary>")
        doc.table(["Variable", "Value", "Written in"], rows)
        doc.raw("</details>")

        done = [e["name"] for e in s["events"] if e["set"]]
        todo = [e["name"] for e in s["events"] if not e["set"]]
        doc.heading(3, f"Named events: {len(done)} of {len(s['events'])}", f"events-{n}")
        details(doc, "Done", done)
        details(doc, "Not done", todo)

    doc.heading(2, "What is left", "left")
    rows = [["Blocks and bean spots", len(main["blocks"]) - taken(main)],
            ["Named events", sum(not e["set"] for e in main["events"])]]
    doc.para(f"For file {main['slot']}. The save is at the last save point before the finale, and holds "
             "nothing that says whether the final battle was ever won.")
    doc.table(["What", "Left"], rows)
    for label, kind in (("Badges", "badges"), ("Pants", "pants"), ("Accessories", "accessories")):
        have = {g["name"] for g in main[kind]}
        if kind == "accessories":
            missing = [[n, tables["accessory_text"][i]] for i, n in enumerate(tables[kind]) if n not in have]
        else:
            missing = [[x["name"], gives(x)] for x in tables[kind] if x["name"] not in have]
        doc.raw(f"<details><summary>{label} never held ({len(missing)})</summary>", f"**{label} never held:**\n")
        doc.table(["Name", "Gives"], missing)
        doc.raw("</details>")

    o, m = save["options"], save["mario_bros"]
    onoff = lambda v: "on" if v else "off"
    doc.heading(2, "Shared settings and records", "shared")
    doc.table(["Item", "Value"], [["Mario Bros. top score", f'{m["top_score"]:,}'],
                                  ["Easy Sleep", onoff(o["easy_sleep"])], ["Rumble", onoff(o["rumble"])],
                                  ["Mario Bros. Auto Sleep", onoff(o["auto_sleep"])]])
    if appendix and (HERE / "data/coverage.json").exists():
        c = json.loads((HERE / "data/coverage.json").read_text())
        total = sum(c["totals"].values())
        doc.heading(2, "Every byte", "bytes")
        doc.para(f"The save has {total:,} bytes that are neither 0x00 nor 0xFF. This is what each of them is.")
        doc.table(["Kind", "Bytes", "Share"], [[c["kinds"][k], f"{n:,}", f"{n * 100 / total:.1f}%"]
                                               for k, n in c["totals"].items()])
        doc.raw("<details><summary>Block by block</summary>")
        doc.table(["Block", "Kind", "Bytes"], [[r["name"], c["kinds"][r["kind"]], f'{r["bytes"]:,}']
                                               for r in c["regions"]])
        doc.raw("</details>")
    doc.heading(2, "Save file", "save")
    doc.table(["Item", "Value"], [["File", save["source"]], ["SHA-256", save["sha256"]]] + [
        [f"File {s['slot']}", "passes its checksum" if s["checksum_ok"] else "no save"] for s in shown])

    if appendix:
        import markdown
        doc.heading(2, "Appendix: files and methodology", "appendix")
        shifted = re.sub(r"^(#+) ", r"#\1 ", appendix, flags=re.M)
        doc.raw(markdown.markdown(shifted, extensions=["tables", "fenced_code"]), shifted)

    page = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Mario &amp; Luigi: Superstar Saga</title><style>{CSS}</style></head><body>"
            + "\n".join(doc.html) + "</body></html>\n")
    return "\n".join(doc.md), page


def main():
    save = json.loads((HERE / "data/save.json").read_text())
    md, page = build(save, (HERE / "METHODOLOGY.md").read_text(), only=1)
    (HERE / "report.md").write_text(md)
    (HERE / "index.html").write_text(page)
    import sys
    sys.path.insert(0, str(HERE.parent / "shared"))
    import reportkit
    reportkit.finish(HERE)
    print("wrote report.md and index.html")


if __name__ == "__main__":
    main()
