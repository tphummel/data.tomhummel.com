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
CAPTIONS = [("records", "Peach Circuit records"), ("replay", "A ghost replaying the 52\"53 run"),
            ("cup-100", "Star Cup at 100cc: gold, rank A"), ("cup-150", "Mushroom Cup at 150cc"),
            ("extra", "An extra cup: silver, rank E")]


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


def clock(t):
    return f"{t // 6000}'{t // 100 % 60:02d}\"{t % 100:02d}"


def mine_of(course):
    """The player's own times on a course, best first."""
    return [e for e in course["top"] if e["character"]]


def build(save, appendix, screens=True):
    doc = Doc()
    courses, ghosts = save["courses"], save["ghosts"]
    label = lambda c: c["track"] + (" (extra)" if c["extra"] else "")
    raced = [c for c in courses if any(e["character"] for e in c["top"]) or c["lap"]["character"]]
    classes = ["50cc", "100cc", "150cc"]
    cells = [row[cc] for t in ("grand_prix", "extra_grand_prix") for row in save[t] for cc in classes]
    golds = sum(x["trophy"] == "gold" for x in cells)
    won = sum(x["trophy"] is not None for x in cells)
    stats = [("Gold trophies", f"{golds} of 30"), ("Grand Prix placed", f"{won} of 30"),
             ("Courses with your time", f"{len(raced)} of 40"), ("Ghosts saved", len(ghosts))]
    doc.raw('<header><p class="kicker">Cartridge save report</p><h1>Mario Kart: Super Circuit</h1><dl>'
            + "".join(f"<div><dt>{k}</dt><dd>{html.escape(str(v))}</dd></div>" for k, v in stats) + "</dl></header>",
            "# Mario Kart: Super Circuit\n\n" + " \u00b7 ".join(f"**{k}:** {v}" for k, v in stats))
    if appendix:
        doc.raw('<p>Have a save of your own? <a href="tool/">Build a report from it</a>.</p>',
                "Have a save of your own? [Build a report from it](tool/index.html).")
    shots = [(s, c) for s, c in CAPTIONS if screens and (HERE / f"screens/{s}.png").exists()]
    if shots:
        doc.heading(2, "From the game")
        doc.raw('<div class="screens">' + "".join(
            f'<figure><img src="screens/{s}.png" width="480" height="320" alt="{html.escape(c)}">'
            f"<figcaption>{html.escape(c)}</figcaption></figure>" for s, c in shots) + "</div>"
            + '<p class="kicker">Game artwork \u00a9 Nintendo</p>',
            "\n\n".join(f"![{c}](screens/{s}.png)" for s, c in shots) + "\n\nGame artwork \u00a9 Nintendo.")

    def result(x):
        if not x["trophy"] and not x["rank"]:
            return "locked" if x.get("unlocked") is False else "-"
        return f'{x["trophy"] or "no trophy"}, {x["rank"] or "no rank"}'

    doc.heading(2, "Grand Prix", "grand-prix")
    for key, title in (("grand_prix", "Super Circuit cups"), ("extra_grand_prix", "Extra cups (SNES tracks)")):
        doc.heading(3, title)
        doc.table(["Cup"] + classes, [[r["cup"]] + [result(r[cc]) for cc in classes] for r in save[key]])
    doc.para("A saved Grand Prix is waiting to be resumed." if save["saved_grand_prix"]
             else "No Grand Prix is waiting to be resumed.")

    doc.heading(2, "Time Trial", "time-trial")
    if raced:
        total = sum(mine_of(c)[0]["time"] for c in raced if mine_of(c))
        doc.para(f"{len(raced)} courses carry a time of yours. Your best times on them add up to {clock(total)}.")
        rows = []
        for c in raced:
            mine = mine_of(c)
            best = mine[0] if mine else None
            place = c["top"].index(best) + 1 if best else "-"
            rows.append([label(c), clock(best["time"]) if best else "-", best["character"] if best else "-", place,
                         clock(c["lap"]["time"]) if c["lap"]["character"] else "-", len(mine),
                         f'{(mine[-1]["time"] - mine[0]["time"]) / 100:.2f}s' if len(mine) > 1 else "-"])
        doc.table(["Course", "Your best", "Character", "Place", "Best lap", "Places of 5", "Spread of your times"], rows)
        doc.heading(3, "Every saved time")
        doc.table(["Course", "1st", "2nd", "3rd", "4th", "5th"],
                  [[label(c)] + [f'{clock(e["time"])} {e["character"]}' if e["character"] else "-" for e in c["top"]]
                   for c in raced])
        uses = {}
        for c in raced:
            for e in c["top"]:
                if e["character"]:
                    uses[e["character"]] = uses.get(e["character"], 0) + 1
        doc.heading(3, "Characters")
        doc.table(["Character", "Saved times", "Your course bests"],
                  [[k, v, sum(bool(mine_of(c)) and mine_of(c)[0]["character"] == k for c in raced)]
                   for k, v in sorted(uses.items(), key=lambda x: -x[1])])
    rest = [label(c) for c in courses if c not in raced]
    doc.heading(3, "Courses with only the factory times")
    doc.para(", ".join(rest) + "." if rest else "None.")

    doc.heading(2, "Ghosts", "ghosts")
    doc.table(["Slot", "Course", "Time", "Character"],
              [[g["slot"] + 1, (g["track"] or "no matching record") + (" (extra)" if g["extra"] else ""),
                clock(g["time"]), g["character"]] for g in ghosts])

    doc.heading(2, "Latest changes", "history")
    doc.para("The record file is kept three deep. These are the differences between its generations.")
    doc.table(["Write", "Courses that changed", "Grand Prix results changed"],
              [[f'{h["from"]} to {h["to"]}', ", ".join(h["courses"]) or "none", "yes" if h["grand_prix"] else "no"]
               for h in save["history"]])

    doc.heading(2, "What is left", "left")
    missing = []
    for key, title in (("grand_prix", ""), ("extra_grand_prix", "Extra ")):
        for cc in classes:
            cups = [r["cup"] for r in save[key] if r[cc]["trophy"] != "gold"]
            if cups:
                missing.append([title + cc, ", ".join(cups)])
    doc.table(["Class", "Cups without a gold trophy"], missing or [["-", "none"]])
    low = [[t + r["cup"] + " " + cc, r[cc]["rank"]] for key, t in (("grand_prix", ""), ("extra_grand_prix", "Extra "))
           for r in save[key] for cc in classes if r[cc]["rank"] not in (None, "3 stars")]
    if low:
        doc.heading(3, "Ranks that can still improve")
        doc.table(["Cup", "Rank"], low)

    if appendix and (HERE / "data/coverage.json").exists():
        c = json.loads((HERE / "data/coverage.json").read_text())
        size = sum(c["totals"].values())
        doc.heading(2, "Every byte", "bytes")
        doc.table(["Kind", "Bytes", "Share"],
                  [[c["kinds"][k], f"{v:,}", f"{v * 100 / size:.1f}%"] for k, v in c["totals"].items()])
        doc.table(["Sector", "File", "Content", "Writes"],
                  [[r["sector"], r["id"], r["content"], r["writes"]] for r in c["sectors"]])
    doc.heading(2, "Save file", "save")
    doc.table(["Item", "Value"], [["File", save["source"]], ["SHA-256", save["sha256"]],
                                  ["Size", f"{save['size']:,} bytes"], ["Sectors passing their checksum", save["sectors_ok"]],
                                  ["Record file writes", save["record_writes"]]])
    if appendix:
        import markdown
        doc.heading(2, "Appendix: files and methodology", "appendix")
        shifted = re.sub(r"^(#+) ", r"#\1 ", appendix, flags=re.M)
        doc.raw(markdown.markdown(shifted, extensions=["tables", "fenced_code"]), shifted)

    page = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Mario Kart: Super Circuit</title><style>{CSS}</style></head><body>"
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
