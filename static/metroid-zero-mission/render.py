#!/usr/bin/env python3
# /// script
# dependencies = ["markdown"]
# ///
"""Turn data/save.json into report.md and index.html.

Usage: uv run render.py
"""
import html, json, re
from pathlib import Path

import mapview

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
.maps figure{margin:0}
.maps img{display:block;width:100%;height:auto;image-rendering:pixelated;border:1px solid var(--line);border-radius:6px}
.chip{display:inline-block;margin:2px;padding:1px 8px;border-radius:99px;border:1px solid var(--line);font-size:.82rem}
.chip.off{color:var(--mute);border-style:dashed;text-decoration:line-through}
details{margin:.6em 0}summary{cursor:pointer;color:var(--accent);font-weight:600}
pre{background:var(--card);border:1px solid var(--line);padding:10px;overflow-x:auto;font-size:.8rem}
code{font-size:.9em}
"""
CAPTIONS = [("title", "Title screen"), ("files", "The three files on the file select screen"),
            ("ingame", "Where file A picks up"), ("map", "File A's map screen"),
            ("status", "File A's status screen")]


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


def title(name):
    return name.replace("_", " ").capitalize()


def map_figure(picture, caption):
    src, width, height = picture
    return (f'<figure style="width:min({width * 2}px,100%)"><img src="{src}" width="{width * 2}" height="{height * 2}" alt="{html.escape(caption)}">'
            f"<figcaption>{html.escape(caption)}</figcaption></figure>")


def share(area, a):
    seen, total = mapview.explored(area, a["map_rows"])
    return f"{seen} / {total} ({seen * 100 // total}%)"


def explored_total(s):
    pairs = [mapview.explored(i, a["map_rows"]) for i, a in enumerate(s["areas"])]
    seen, total = map(sum, zip(*pairs))
    return seen, total, seen * 100 // total


def chips(items):
    return "<p>" + "".join(f'<span class="chip{"" if i["on"] else " off"}">{html.escape(i["name"])}</span>'
                           for i in items) + "</p>"


def build(save, appendix, screens=True):
    used = [s for s in save["slots"] if s["used"]]
    cleared = [s for s in used if s["cleared_on"]]
    main = max(cleared or used, key=lambda s: s["percentage"])
    doc = Doc()
    stats = [("Cleared on", ", ".join(main["cleared_on"]) or "not yet"),
             ("Best clear", main["best_times"][0]["time"] if main["best_times"] else "none"),
             ("Items", f'{main["percentage"]}%'), ("Time on file", main["time"]["text"]),
             ("Energy", main["maximum"]["energy"]), ("Missiles", main["maximum"]["missile"]),
             ("Files used", len(used))]
    doc.raw('<header><p class="kicker">Cartridge save report</p><h1>Metroid: Zero Mission</h1>'
            "<dl>" + "".join(f"<div><dt>{k}</dt><dd>{html.escape(str(v))}</dd></div>" for k, v in stats)
            + f'</dl><p class="kicker">Figures above are file {main["slot"]}</p></header>',
            "# Metroid: Zero Mission\n\n" + " · ".join(f"**{k}:** {v}" for k, v in stats)
            + f"\n\nFigures above are file {main['slot']}.")

    if appendix:
        doc.raw('<p>Have a save of your own? <a href="tool/">Build a report from it</a>.</p>',
                "Have a save of your own? [Build a report from it](tool/index.html).")

    shots = [(n, c) for n, c in CAPTIONS if screens and (HERE / f"screens/{n}.png").exists()]
    if shots:
        doc.heading(2, "From the game")
        doc.raw('<div class="screens">' + "".join(
            f'<figure><img src="screens/{n}.png" width="480" height="320" alt="{html.escape(c)}">'
            f"<figcaption>{html.escape(c)}</figcaption></figure>" for n, c in shots) + "</div>",
            "\n\n".join(f"![{c}](screens/{n}.png)" for n, c in shots))

    doc.heading(2, "The three files", "files")
    row = lambda label, fn: [label] + [fn(s) if s["used"] else "empty" for s in save["slots"]]
    doc.table([""] + [f"File {s['slot']}" for s in save["slots"]], [
        row("Difficulty", lambda s: s["difficulty"]),
        row("Cleared on", lambda s: ", ".join(s["cleared_on"]) or "not yet"),
        row("Time on file", lambda s: s["time"]["text"]),
        row("Saved in", lambda s: s["area"]),
        row("Item percentage", lambda s: f'{s["percentage"]}%'),
        row("Energy", lambda s: f'{s["current"]["energy"]} / {s["maximum"]["energy"]}'),
        row("Missiles", lambda s: f'{s["current"]["missile"]} / {s["maximum"]["missile"]}'),
        row("Super Missiles", lambda s: f'{s["current"]["superMissile"]} / {s["maximum"]["superMissile"]}'),
        row("Power Bombs", lambda s: f'{s["current"]["powerBomb"]} / {s["maximum"]["powerBomb"]}'),
        row("Map explored", lambda s: "{} / {} squares ({}%)".format(*explored_total(s))),
        row("Hatches opened", lambda s: sum(a["hatches_opened"] for a in s["areas"])),
    ])

    for s in used:
        doc.heading(2, f"File {s['slot']}", f"file-{s['slot'].lower()}")
        doc.heading(3, "Equipment")
        items = s["beams"] + s["suit_items"]
        doc.raw(chips(items), "- " + "\n- ".join(i["name"] + ("" if i["on"] else " (switched off)") for i in items))
        if any(not i["on"] for i in items):
            doc.para("Struck-through equipment is owned but switched off.")
        doc.heading(3, "Tanks and items by area")
        kinds = [("energy", "Energy"), ("missile", "Missile"), ("superMissile", "Super"), ("powerBomb", "Power Bomb")]
        rows = [[a["name"]] + [f'{a["tanks"][k]} / {a["tank_totals"][k]}' for k, _ in kinds]
                + [share(i, a), a["hatches_opened"], "yes" if a["map_downloaded"] else "no"] for i, a in enumerate(s["areas"])]
        rows.append(["Total"] + [f'{sum(a["tanks"][k] for a in s["areas"])} / {sum(a["tank_totals"][k] for a in s["areas"])}'
                                 for k, _ in kinds]
                    + ["{} / {} ({}%)".format(*explored_total(s)), sum(a["hatches_opened"] for a in s["areas"]), ""])
        doc.table(["Area"] + [n for _, n in kinds] + ["Explored", "Hatches", "Map downloaded"], rows)
        doc.heading(3, "Maps")
        doc.para("The game's full map of each area, coloured by where this file has been. "
                 "Black dots are blocks broken for good.")
        doc.raw('<div class="maps">' + "".join(
            map_figure(mapview.draw(i, a["map_rows"], a["items"], a["blocks"]), f'{a["name"]}: {share(i, a)} squares visited, {len(a["blocks"])} blocks broken')
            for i, a in enumerate(s["areas"])) + "</div>", "The maps are in the web version.")
        if s["boss_times"]:
            doc.heading(3, "Time at each recorded boss")
            doc.table(["Boss", "Clock when beaten"], [[b["boss"], b["time"]] for b in s["boss_times"]])
        if s["best_times"]:
            doc.heading(3, "Best clear times")
            doc.table(["Category", "Difficulty", "Language", "Time"],
                      [[b["category"], b["difficulty"], b["language"], b["time"]] for b in s["best_times"]])
        done = [title(e["name"]) for e in s["events"] if e["set"]]
        todo = [title(e["name"]) for e in s["events"] if not e["set"]]
        doc.heading(3, f"Story flags: {len(done)} of {len(s['events'])} set")
        for label, names in (("Set", done), ("Not set", todo)):
            doc.raw(f"<details><summary>{label} ({len(names)})</summary><p>"
                    + "".join(f'<span class="chip">{html.escape(n)}</span>' for n in names) + "</p></details>",
                    f"**{label} ({len(names)}):** " + ", ".join(names))

    o = save["options"]
    doc.heading(2, "Unlocks shared by all files", "unlocks")
    doc.table(["Unlock", "State"], [
        ["Difficulties cleared", ", ".join(o["cleared_difficulties"]) or "none"],
        ["Ending pictures in the gallery", f'{len(o["gallery_pictures"])} (numbers: {", ".join(map(str, o["gallery_pictures"])) or "none"})'],
        ["Pictures from linking with Metroid Fusion", o["fusion_link_pictures"]],
        ["Time attack mode", "unlocked" if o["time_attack_unlocked"] else "locked"],
        ["Last file played", save["last_file"] or "not recorded"],
    ])
    doc.heading(2, "Map reference", "maps")
    doc.para("Every area in full, secret rooms included, as if all of it had been visited. Items are shown "
             "uncollected.")
    doc.raw('<div class="maps">' + "".join(
        map_figure(mapview.draw(i), name) for i, name in enumerate(mapview.NAMES)) + "</div>",
        "The maps are in the web version.")
    if appendix and (HERE / "data/coverage.json").exists():
        c = json.loads((HERE / "data/coverage.json").read_text())
        total = sum(c["totals"].values())
        doc.heading(2, "Every byte", "bytes")
        doc.para(f"The save has {total:,} bytes that are neither 0x00 nor 0xFF. This is what each of them is.")
        doc.table(["Kind", "Bytes", "Share"], [[c["kinds"][k], f"{n:,}", f"{n * 100 / total:.1f}%"]
                                               for k, n in c["totals"].items()])
        doc.table(["Block", "Kind", "Bytes"], [[r["name"], c["kinds"][r["kind"]], f'{r["bytes"]:,}']
                                               for r in c["regions"]])
    doc.heading(2, "Save file", "save")
    doc.table(["Item", "Value"], [["File", save["source"]], ["SHA-256", save["sha256"]]] + [
        [f"File {s['slot']}", ("main and backup copies pass their checksums, "
                               + ("identical" if s["copies_identical"] else "but differ")) if all(s["copies_ok"].values())
         else "no save" if not any(s["copies_ok"].values()) else "one copy passes its checksum"]
        for s in save["slots"]])

    if appendix:
        import markdown
        doc.heading(2, "Appendix: files and methodology", "appendix")
        shifted = re.sub(r"^(#+) ", r"#\1 ", appendix, flags=re.M)
        doc.raw(markdown.markdown(shifted, extensions=["tables", "fenced_code"]), shifted)

    page = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Metroid: Zero Mission</title><style>{CSS}</style></head><body>"
            + "\n".join(doc.html) + "</body></html>\n")
    return "\n".join(doc.md), page


def main():
    save = json.loads((HERE / "data/save.json").read_text())
    md, page = build(save, (HERE / "METHODOLOGY.md").read_text())
    (HERE / "report.md").write_text(md)
    (HERE / "index.html").write_text(page)
    import sys
    sys.path.insert(0, str(HERE.parent / "shared"))
    import reportkit
    reportkit.finish(HERE)
    print("wrote report.md and index.html")


if __name__ == "__main__":
    main()
