#!/usr/bin/env python3
# /// script
# dependencies = ["markdown"]
# ///
"""Turn data/save.json into report.md and index.html.

Usage: uv run render.py
"""
import html
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
CSS = """
:root{--bg:#f2efe8;--card:#fffdf8;--ink:#23201c;--mute:#726a5e;--line:#dbd3c2;--accent:#c23a2b;--gold:#2f7a46;--coin:#b98900}
@media (prefers-color-scheme:dark){:root{--bg:#12151a;--card:#1b1f26;--ink:#e6e2d8;--mute:#958f82;--line:#333945;--accent:#f4705f;--gold:#6fcb8a;--coin:#f2c744}}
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
.maps figure{margin:0;width:min(480px,100%)}
.maps figure.wide{width:min(1024px,100%)}
.maps svg{display:block;width:100%;height:auto;image-rendering:pixelated;border:1px solid var(--line);border-radius:6px;background:#3a5a78}
.maps image{image-rendering:pixelated}
.node{fill:none;stroke-width:2}
.all{stroke:#ffd21f}.some{stroke:#ff2b2b;stroke-dasharray:4 2}.none{stroke:#cfdbe6;stroke-width:1.5}
.ref{stroke:#c23a2b}
.coin{fill:#ffd21f;stroke:#000;stroke-width:1}
.here{fill:#fff;stroke:#000;stroke-width:1.5}
ul{padding-left:1.2em}
details{margin:.6em 0}summary{cursor:pointer;color:var(--accent);font-weight:600}
pre{background:var(--card);border:1px solid var(--line);padding:10px;overflow-x:auto;font-size:.8rem}
code{font-size:.9em}
"""
CAPTIONS = [("title", "Title screen"), ("files", "The three files on the file select screen"),
            ("map", "File B on the map, in the Forest of Illusion"),
            ("status", "File B's status screen"), ("ingame", "Where file B picks up")]
REGIONS = ["Main map", "Yoshi's Island", "Vanilla Dome", "Forest of Illusion",
           "Valley of Bowser", "Special Zone", "Star World"]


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

    def bullets(self, items):
        self.raw("<ul>" + "".join(f"<li>{html.escape(i)}</li>" for i in items) + "</ul>",
                 "\n".join("- " + i for i in items))

    def table(self, head, rows):
        cells = lambda tag, row: "".join(f"<{tag}>{html.escape(str(c))}</{tag}>" for c in row)
        self.raw('<div class="scroll"><table><thead><tr>' + cells("th", head) + "</tr></thead><tbody>"
                 + "".join("<tr>" + cells("td", r) + "</tr>" for r in rows) + "</tbody></table></div>",
                 "\n".join(["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
                           + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]))


def counts(f, tables):
    """(found, total) pairs for everything a 100% file would have."""
    levels = f["levels"]
    dragon = [v for v in levels if v["dragon"]]
    return {
        "Exits": (f["exit_flags_set"], 96),
        "Dragon coin levels": (sum(v["dragon_coins"] for v in dragon), len(dragon)),
        "Koopaling castles": (sum(all(e["found"] for e in v["exits"]) for v in levels
                                  if v["id"] in tables["castles"]), 7),
        "Switch palaces": (sum(f["switch_palaces"].values()), 4),
        "Special Zone levels": (sum(v["exits"][0]["found"] for v in levels if v["world"] == 8 and v["exits"]), 8),
        "Bowser": (int(f["bowser_beaten"]), 1),
    }


def part(pair):
    return f"{pair[0]} of {pair[1]}"


def listing(names):
    names = list(names)
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1] if names else "none"


def secrets_left(f):
    """Levels the file has finished one way, with a secret exit still unfound."""
    return [v["name"] for v in f["levels"] if any(e["found"] for e in v["exits"])
            and any(e["secret"] and not e["found"] for e in v["exits"])]


def figure(region, levels, positions, here, image, caption, every=False):
    """An overworld picture (or a plain board) with a marker on each level."""
    width, height = (512, 512) if region == 0 else (240 + 16 * (region in (4, 5, 6)), 168)
    marks = [f'<image href="{image}" width="{width}" height="{height}"/>'] if image else []
    for v in levels:
        spot = positions.get(str(v["id"]))
        if not spot or spot[0] != region or not v["exits"]:
            continue
        _, x, y = spot
        found = sum(e["found"] for e in v["exits"])
        kind = "all" if found == len(v["exits"]) else "some" if found else "none"
        tip = f'{v["name"]}: {found} of {len(v["exits"])} exits'
        if every:
            kind, tip = "ref", f'{v["name"]}: {len(v["exits"])} exit{"s" * (len(v["exits"]) > 1)}'
        if kind != "none" or not image:
            marks.append(f'<circle class="node {kind}" cx="{x}" cy="{y}" r="9"><title>{html.escape(tip)}</title></circle>')
        if v["dragon_coins"]:
            marks.append(f'<circle class="coin" cx="{x + 8}" cy="{y - 8}" r="3.5"><title>{html.escape(v["name"])}: dragon coins collected</title></circle>')
        if here == v["id"]:
            marks.append(f'<path class="here" d="M{x} {y - 10}l-6 -10h12z"><title>Saved here</title></path>')
    wide = ' class="wide"' if region == 0 else ""
    return (f'<figure{wide}><svg viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(caption)}">'
            + "".join(marks) + f"</svg><figcaption>{html.escape(caption)}</figcaption></figure>")


def status_lines(f):
    """Plain sentences about where a file stands."""
    out = []
    reached = sorted({v["world"] for v in f["levels"] if any(e["found"] for e in v["exits"])})
    found_secrets = [v["name"] for v in f["levels"] if any(e["secret"] and e["found"] for e in v["exits"])]
    out.append(f'Saved on the map at {f["map"]["level_name"]}.')
    if found_secrets:
        out.append("Secret exits found: " + listing(found_secrets) + ".")
    else:
        out.append("No secret exit has been found.")
    if secrets_left(f):
        out.append("Finished levels that still hide a secret exit: " + listing(secrets_left(f)) + ".")
    untouched = [n for i, n in ((7, "Star World"), (8, "Special Zone")) if i not in reached]
    if untouched:
        out.append(f"Never reached: {listing(untouched)}.")
    midway = [v["name"] for v in f["levels"] if v["midpoint"] and not any(e["found"] for e in v["exits"])]
    if midway:
        out.append("Halfway point saved, level not finished: " + listing(midway) + ".")
    return out


def build(save, appendix, screens=True):
    tables = json.loads((HERE / "data/tables.json").read_text())
    spots = HERE / "data/positions.json"
    positions = json.loads(spots.read_text()) if spots.exists() else {}
    used = [f for f in save["files"] if f["used"]]
    main = max(used, key=lambda f: (f["exit_flags_set"], f["time"]["seconds"]))
    totals = counts(main, tables)
    doc = Doc()
    stats = [("Exits", part(totals["Exits"])), ("Dragon coin levels", part(totals["Dragon coin levels"])),
             ("Castles", part(totals["Koopaling castles"])), ("Time", main["time"]["text"]),
             ("Score", f'{main["score"]:,}'), ("Cartridge top score", f'{save["global"]["smw_top_score"]:,}'),
             ("Files used", len(used))]
    doc.raw('<header><p class="kicker">Cartridge save report</p><h1>Super Mario World: Super Mario Advance 2</h1>'
            "<dl>" + "".join(f"<div><dt>{k}</dt><dd>{html.escape(str(v))}</dd></div>" for k, v in stats)
            + f'</dl><p class="kicker">Figures above are file {main["file"]}</p></header>',
            "# Super Mario World: Super Mario Advance 2\n\n" + " · ".join(f"**{k}:** {v}" for k, v in stats)
            + f"\n\nFigures above are file {main['file']}.")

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
    head = [""] + [f"File {f['file']}" for f in save["files"]]
    row = lambda label, fn: [label] + [fn(f) if f["used"] else "empty" for f in save["files"]]
    doc.table(head, [
        *[row(k, lambda f, k=k: part(counts(f, tables)[k])) for k in totals],
        row("Exits by Mario / Luigi", lambda f: f'{f["mario_exits"]} / {f["luigi_exits"]}'),
        row("Time", lambda f: f["time"]["text"]),
        row("Score", lambda f: f'{f["score"]:,}'),
        row("Lives", lambda f: f["lives"]),
        row("Coins", lambda f: f["coins"]),
        row("Goal stars (bonus game at 100)", lambda f: f["goal_stars"]),
        row("Playing as", lambda f: f["character"]),
        row("Power", lambda f: f["power"]),
        row("Item in reserve", lambda f: f["reserve"]),
        row("Riding Yoshi", lambda f: f["yoshi_colour"] if f["riding_yoshi"] else "no"),
        row("Switches pressed", lambda f: listing(n for n, on in f["switch_palaces"].items() if on)),
        row("Yoshis rescued", lambda f: listing(n for n, on in f["yoshis_rescued"].items() if on)),
        row("Saved at", lambda f: f["map"]["level_name"]),
    ])

    for f in used:
        letter = f["file"]
        doc.heading(2, f"File {letter}", f"file-{letter.lower()}")
        doc.bullets(status_lines(f))

        here = f["map"]["level"]
        regions = [0] + sorted({positions.get(str(v["id"]), [0])[0] for v in f["levels"] if v["beaten"]}
                               | {f["map"]["region"]} - {0})
        regions = list(dict.fromkeys(regions))
        if positions:
            doc.heading(3, f"File {letter}'s map")
            figures = []
            for region in regions:
                image = f"maps/{letter}-{region}.png"
                image = image if screens and (HERE / image).exists() else None
                figures.append(figure(region, f["levels"], positions, here, image, f"File {letter}: {REGIONS[region]}"))
            doc.raw('<p class="kicker">Gold ring: every exit found. Red dashes: an exit still to find. '
                    "Yellow dot: dragon coins. White arrow: saved here."
                    + ("" if screens else " Pale ring: not cleared.") + "</p>"
                    f'<div class="maps">{"".join(figures)}</div>',
                    "\n\n".join(f"![File {letter}: {REGIONS[r]}](maps/{letter}-{r}.png)" for r in regions
                                if screens and (HERE / f"maps/{letter}-{r}.png").exists()))

        doc.heading(3, f"File {letter}'s levels")
        for world, title in enumerate(tables["worlds"]):
            rows = []
            for v in f["levels"]:
                if v["world"] != world or not v["exits"]:
                    continue
                if not (any(e["found"] for e in v["exits"]) or v["dragon_coins"] or v["midpoint"]):
                    continue
                cell = {False: "none", True: "none"}
                for e in v["exits"]:
                    cell[e["secret"]] = ("Luigi" if e["luigi"] else "Mario") if e["found"] else "to find"
                rows.append([v["name"], cell[False], cell[True],
                             ("collected" if v["dragon_coins"] else "not yet") if v["dragon"] else "none here",
                             "yes" if v["midpoint"] else ""])
            if not rows:
                continue
            everything = [v for v in f["levels"] if v["world"] == world]
            found = sum(e["found"] for v in everything for e in v["exits"])
            total = sum(len(v["exits"]) for v in everything)
            doc.raw(f"<p><strong>{html.escape(title)}</strong>: {found} of {total} exits</p>",
                    f"**{title}**: {found} of {total} exits")
            doc.table(["Level", "Normal exit", "Secret exit", "Dragon coins", "Halfway point"], rows)

    doc.heading(2, "Castles", "castles")
    doc.para("Each file counts how many times it has watched each castle come down.")
    names = {v["id"]: v["name"] for v in used[0]["levels"]}
    doc.table(["Castle"] + [f"File {f['file']}" for f in used],
              [[names[c]] + [f["castle_clears"][i] for f in used] for i, c in enumerate(tables["castles"])]
              + [["Bowser"] + [f["bowser_wins"] for f in used]])

    doc.heading(2, "Shared by the whole cartridge", "cartridge")
    g = save["global"]
    best = max(f["score"] for f in used)
    lines = [f'Super Mario World top score: {g["smw_top_score"]:,}'
             + (" (the factory value)." if g["smw_top_is_default"] else ".")]
    if g["smw_top_score"] > best:
        lines.append(f'No file holds a score that high now (the best is {best:,}), so it was set in play '
                     "whose score has since been reset or erased.")
    lines.append(f'Mario Bros. top score: {g["bros_top_score"]:,}, best phase {g["bros_best_phase"]}'
                 + (". These are the factory values, so no run has beaten them." if g["bros_is_default"] else "."))
    doc.bullets(lines)

    doc.heading(2, "What is left for 100%", "left")
    doc.table([""] + [f"File {f['file']}" for f in used],
              [[k] + [counts(f, tables)[k][1] - counts(f, tables)[k][0] for f in used] for k in totals])
    every = main["levels"]
    for world, title in enumerate(tables["worlds"]):
        missing = []
        for v in every:
            if v["world"] != world:
                continue
            need = [("secret exit" if e["secret"] else "exit") for e in v["exits"] if not e["found"]]
            if v["dragon"] and not v["dragon_coins"]:
                need.append("dragon coins")
            if need:
                missing.append(f'{v["name"]}: {listing(need)}')
        if missing:
            doc.raw(f"<details><summary>File {main['file']}, {html.escape(title)}: {len(missing)} levels</summary><ul>"
                    + "".join(f"<li>{html.escape(m)}</li>" for m in missing) + "</ul></details>",
                    f"**File {main['file']}, {title}**\n\n" + "\n".join("- " + m for m in missing))

    if screens and (HERE / "maps/all-0.png").exists():
        doc.heading(2, "The whole world", "world")
        doc.para("Every path opened, drawn from an altered copy of the save, for reference. "
                 "Rings show where levels are.")
        blank = [dict(v, exits=[dict(e, found=False) for e in v["exits"]], dragon_coins=False) for v in used[0]["levels"]]
        figures = [figure(r, blank, positions, None, f"maps/all-{r}.png", REGIONS[r], every=True) for r in range(7)]
        doc.raw(f'<div class="maps">{"".join(figures)}</div>',
                "\n\n".join(f"![{REGIONS[r]}](maps/all-{r}.png)" for r in range(7)))

    if appendix is not None:
        cover = json.loads((HERE / "data/coverage.json").read_text())
        labels = {"progress": "Progress, decoded in this report", "check": "Text markers, placement numbers and checksums",
                  "copy": "Second copies", "state": "Named, but not progress (position, pose, last level)",
                  "unknown": "Not identified"}
        doc.heading(2, "Every byte", "bytes")
        nonblank = cover["size"] - cover["blank"]
        doc.para(f'The save is {cover["size"]:,} bytes, of which {nonblank} are neither 00 nor FF. All of those are placed:')
        doc.table(["What", "Bytes"], [[labels[k], v] for k, v in cover["totals"].items()])
        doc.heading(2, "The save file", "save")
        doc.raw('<p><a href="input/super-mario-advance-2.sav">super-mario-advance-2.sav</a> · '
                '<a href="data/save.json">decoded data (JSON)</a> · <a href="report.md">this report as Markdown</a></p>',
                "[The save](input/super-mario-advance-2.sav) · [decoded data](data/save.json)")
        doc.raw('<h2 id="appendix">Appendix: how this was made</h2>'
                + appendix[1], "## Appendix\n\n" + appendix[0])

    doc.raw('<p class="kicker">Game artwork © Nintendo.</p>', "Game artwork © Nintendo.")
    page = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Super Mario World: Super Mario Advance 2</title><style>{CSS}</style></head><body>"
            + "\n".join(doc.html) + "</body></html>\n")
    return "\n".join(doc.md), page


def main():
    import markdown
    save = json.loads((HERE / "data/save.json").read_text())
    text = (HERE / "METHODOLOGY.md").read_text()
    text = re.sub(r"^# .*\n", "", text)
    text = re.sub(r"^##", "###", text, flags=re.M)
    appendix = (text, markdown.markdown(text, extensions=["tables", "fenced_code"]))
    md, page = build(save, appendix)
    (HERE / "report.md").write_text(md)
    (HERE / "index.html").write_text(page)
    import sys
    sys.path.insert(0, str(HERE.parent / "shared"))
    import reportkit
    reportkit.finish(HERE)


if __name__ == "__main__":
    main()
