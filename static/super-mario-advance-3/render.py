#!/usr/bin/env python3
# /// script
# dependencies = ["markdown"]
# ///
"""Turn data/save.json into report.md and index.html.

Usage: uv run render.py
"""
import html, json, re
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
.screens{display:flex;flex-wrap:wrap;justify-content:center;align-items:flex-start;gap:18px}
.screens figure{margin:0;width:min(480px,100%)}
.screens img{display:block;width:100%;height:auto;image-rendering:pixelated;border:1px solid var(--line);border-radius:6px}
figcaption{font-size:.85rem;color:var(--mute);margin-top:4px}
.chip{display:inline-block;margin:2px;padding:1px 8px;border-radius:99px;border:1px solid var(--line);font-size:.82rem}
details{margin:.6em 0}summary{cursor:pointer;color:var(--accent);font-weight:600}
pre{background:var(--card);border:1px solid var(--line);padding:10px;overflow-x:auto;font-size:.8rem}
code{font-size:.9em}
"""
CAPTIONS = [("choose", "Choose a Game, with the Mario Bros. records"), ("files", "The file menu"),
            ("scores", "File A's World 1 scores"), ("items", "File A's inventory, in 2-1"),
            ("eggs", "File B back in 1-1, with its carried eggs")]
MILESTONES = [(200, "1 extra life"), (300, "3 extra lives"), (500, "5 extra lives"), (700, "the Bonus game"),
              (800, "the Extra level")]
CREDIT = "Game screens © Nintendo."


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


def count(items):
    out = {}
    for i in items:
        out[i] = out.get(i, 0) + 1
    return sorted(out.items(), key=lambda kv: (-kv[1], kv[0]))


def playable(s):
    return [e for w in s["worlds"] for e in w["levels"] if e["kind"] in ("level", "secret", "extra")]


def flowers(e):
    low, high = e["flowers_between"]
    return str(low) if low == high else f"{low} to {high}"


def status(e):
    if e["cleared"]:
        return "cleared"
    return "open, never cleared" if e["unlocked"] else "locked"


def next_level(s):
    return next((e for e in playable(s) if e["unlocked"] and not e["cleared"]), None)


def story(s):
    """A few plain sentences on where a file stands, derived from the save alone."""
    cleared = [e for e in playable(s) if e["cleared"]]
    out = [f'{len(cleared)} of 60 levels cleared, {s["total_points"]:,} points'
           + (f', an average of {s["total_points"] / len(cleared):.1f} a level.' if cleared else ".")]
    nxt = next_level(s)
    if nxt:
        out.append(f'The next level open is {nxt["name"]}, which has no score yet.')
    w = next((w for w in s["worlds"] if 700 <= w["total"] < 800), None)
    if w:
        short = [e for e in w["levels"][:8] if e["score"] < 100]
        out.append(f'World {w["number"]} is {800 - w["total"]} points short of the 800 that opens its Extra level: '
                   + ", ".join(f'{100 - e["score"]} on {e["label"]}' for e in short) + ".")
    return " ".join(out)


def build(save, appendix, screens=True):
    used = [s for s in save["slots"] if s["used"]]
    main = max(used, key=lambda s: (s["total_points"], sum(s["cleared_counts"].values())))
    g = save["global"]
    doc = Doc()
    stats = [("Points", f'{main["total_points"]:,} / 6,000'),
             ("Levels cleared", f'{sum(main["cleared_counts"].values())} / 60'),
             ("Levels at 100", main["perfect_levels"]), ("Lives", main["lives"]), ("Deaths", main["deaths"]),
             ("Items held", len(main["inventory"])), ("Files used", len(used))]
    title = "Super Mario Advance 3: Yoshi's Island"
    doc.raw(f'<header><p class="kicker">Cartridge save report</p><h1>{html.escape(title)}</h1>'
            "<dl>" + "".join(f"<div><dt>{k}</dt><dd>{html.escape(str(v))}</dd></div>" for k, v in stats)
            + f'</dl><p class="kicker">Figures above are file {main["slot"]}</p></header>',
            f"# {title}\n\n" + " · ".join(f"**{k}:** {v}" for k, v in stats)
            + f"\n\nFigures above are file {main['slot']}.")
    if appendix:
        doc.raw('<p>Have a save of your own? <a href="tool/">Build a report from it</a>.</p>',
                "Have a save of your own? [Build a report from it](tool/index.html).")

    shots = [(n, c) for n, c in CAPTIONS if screens and (HERE / f"screens/{n}.png").exists()]
    if shots:
        doc.heading(2, "From the game")
        doc.raw('<div class="screens">' + "".join(
            f'<figure><img src="screens/{n}.png" width="480" height="320" alt="{html.escape(c)}">'
            f"<figcaption>{html.escape(c)}</figcaption></figure>" for n, c in shots)
            + f"</div><p><small>{CREDIT}</small></p>",
            "\n\n".join(f"![{c}](screens/{n}.png)" for n, c in shots) + f"\n\n{CREDIT}")

    doc.heading(2, "The files", "files")
    row = lambda label, fn: [label] + [fn(s) if s["used"] else "empty" for s in save["slots"]]
    doc.table([""] + [f"File {s['slot']}" for s in save["slots"]], [
        row("Points", lambda s: f'{s["total_points"]:,}'),
        row("Levels cleared", lambda s: s["cleared_counts"]["level"]),
        row("Levels at 100 points", lambda s: s["perfect_levels"]),
        row("Lives", lambda s: s["lives"]),
        row("Coins", lambda s: s["coins"]),
        row("Deaths", lambda s: s["deaths"]),
        row("Items held", lambda s: len(s["inventory"])),
        row("Eggs carried", lambda s: len(s["eggs_carried"])),
        row("Controls", lambda s: s["controls"]),
        row("Last level entered", lambda s: s["last_level"].split(":")[0]),
    ])

    for s in used:
        doc.heading(2, f"File {s['slot']}", f"file-{s['slot'].lower()}")
        doc.para(story(s))
        for w in s["worlds"]:
            if not any(e["unlocked"] for e in w["levels"] if e["kind"] != "intro"):
                continue
            doc.heading(3, f"World {w['number']}: {w['total']} points")
            rows = []
            for e in w["levels"][:10]:
                if not e["unlocked"]:
                    continue
                rows.append([e["name"], e["score"] if e["cleared"] else "", 100 - e["score"] if e["cleared"] else "",
                             flowers(e) if e["cleared"] else "", status(e)])
            if rows:
                doc.table(["Level", "Best score", "Short of 100", "Flowers", "State"], rows)
            locked = sum(not e["unlocked"] for e in w["levels"][:8])
            notes = [f"{locked} of the eight main levels are still locked."] if locked else []
            notes.append(f'Bonus game: {"open" if w["levels"][10]["unlocked"] else "locked"}. '
                         f'Extra level: {"open" if w["levels"][9]["unlocked"] else "locked"}. '
                         f'Secret level: {"open" if w["levels"][8]["unlocked"] else "locked"}.')
            doc.para(" ".join(notes))
            if any(e["cleared"] for e in w["levels"][:10]):
                doc.table(["World total", "Reward", "Reached"],
                          [[n, r, "yes" if w["total"] >= n else f'{n - w["total"]} to go'] for n, r in MILESTONES])

        doc.heading(3, "Inventory")
        if s["inventory"]:
            doc.para(f'{len(s["inventory"])} of 27 slots filled.')
            doc.table(["Item", "Held"], [list(kv) for kv in count(s["inventory"])])
            doc.raw("<details><summary>In slot order</summary><ol>"
                    + "".join(f"<li>{html.escape(i)}</li>" for i in s["inventory"]) + "</ol></details>",
                    "In slot order: " + ", ".join(s["inventory"]) + ".")
        else:
            doc.para("No items held.")

        doc.heading(3, "Between levels")
        eggs = ", ".join(f"{n} × {e}" for e, n in count(s["eggs_carried"])) or "none"
        seen = [k for k, v in s["tutorial_messages"].items() if v]
        doc.table(["Item", "Value"], [
            ["Eggs carried", eggs], ["Last level entered", s["last_level"]],
            ["World map cursor", f'world {s["map_cursor"]["world"]}, position {s["map_cursor"]["position"]}'],
            ["Controls", s["controls"]], ["Introduction level cleared", "yes" if s["intro_cleared"] else "no"],
            ["One-time messages seen", ", ".join(seen) or "none"],
            ["Ending for a perfect file seen", "yes" if s["perfect_cutscene_seen"] else "no"]])

    doc.heading(2, "Where the files differ", "compare")
    first = [(n, [s["worlds"][0]["levels"][n] for s in used]) for n in range(8)]
    doc.para("World 1 is the only world any file has scores in.")
    doc.table(["Level"] + [f"File {s['slot']}" for s in used],
              [[es[0]["name"]] + [e["score"] if e["cleared"] else "" for e in es]
               for _, es in first if any(e["cleared"] for e in es)]
              + [["World total"] + [s["worlds"][0]["total"] for s in used]])

    doc.heading(2, "Shared by all files", "shared")
    mb = g["mario_bros"]
    doc.table(["Record", "Value"], [
        ["Mario Bros. high score", f'{mb["high_score"]:,} (a fresh cartridge shows 20,000)'],
        ["Mario Bros. best phase", f'{mb["best_phase"]} (a fresh cartridge shows 3)'],
        ["Last file played", g["last_file"] or "not recorded"],
        ["Basic Sleep", "on" if g["sleep"]["basic"] else "off"],
        ["Auto Sleep", "on" if g["sleep"]["auto"] else "off"],
        ["Worlds ever completed at 1,000 points",
         ", ".join(map(str, g["best_stars"])) or "none"],
        ["Fewest deaths on a perfect file",
         g["best_death_count"] + 1 if g["best_stars"] else "no record yet"]])

    doc.heading(2, "What is left", "left")
    doc.table(["File", "Main levels", "Extra levels", "Secret levels", "Points", "Worlds at 1,000"], [
        [s["slot"], f'{48 - s["cleared_counts"]["level"]} of 48', f'{6 - s["cleared_counts"]["extra"]} of 6',
         f'{6 - s["cleared_counts"]["secret"]} of 6', f'{6000 - s["total_points"]:,}',
         sum(w["total"] == 1000 for w in s["worlds"])] for s in used])
    doc.para("A world's Extra level opens at 800 points. The six Secret levels all open together, the first time "
             "6-8, King Bowser's Castle, is cleared.")
    doc.raw("<details><summary>All 60 levels, with file " + main["slot"] + "'s scores</summary>"
            + '<div class="scroll"><table><thead><tr><th>Level</th><th>Best score</th></tr></thead><tbody>'
            + "".join(f'<tr><td>{html.escape(e["name"])}</td><td>{e["score"] if e["cleared"] else ""}</td></tr>'
                      for e in playable(main)) + "</tbody></table></div></details>",
            "| Level | File " + main["slot"] + " |\n| --- | --- |\n" + "\n".join(
                f'| {e["name"]} | {e["score"] if e["cleared"] else ""} |' for e in playable(main)))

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
        [f"File {s['slot']}", ("both copies pass their checksums, "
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
            f"<title>{html.escape(title)}</title><style>{CSS}</style></head><body>"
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
