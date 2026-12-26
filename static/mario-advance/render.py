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
:root{--bg:#f2efe8;--card:#fffdf8;--ink:#23201c;--mute:#726a5e;--line:#dbd3c2;--accent:#c4321f;--gold:#2f6f62;--coin:#c98a06}
@media (prefers-color-scheme:dark){:root{--bg:#12151a;--card:#1b1f26;--ink:#e6e2d8;--mute:#958f82;--line:#333945;--accent:#ff7a63;--gold:#63c3ad;--coin:#f0b429}}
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
.screens{display:flex;flex-wrap:wrap;justify-content:center;gap:18px}
.screens figure{margin:0;width:min(480px,100%)}
.screens img{display:block;width:100%;height:auto;image-rendering:pixelated;border:1px solid var(--line);border-radius:6px}
figcaption{font-size:.85rem;color:var(--mute);margin-top:4px}
.levels{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}
.level{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 10px}
.level b{font-size:1.1rem}
.level.done{border-left:6px solid var(--gold)}
.level.here{border-left:6px solid var(--accent)}
.level span{display:block;font-size:.8rem;color:var(--mute)}
.level .coins{font-size:1.05rem;color:var(--coin);letter-spacing:.15em}
details{margin:.6em 0}summary{cursor:pointer;color:var(--accent);font-weight:600}
pre{background:var(--card);border:1px solid var(--line);padding:10px;overflow-x:auto;font-size:.8rem}
code{font-size:.9em}
"""
CAPTIONS = [("files", "File select: file A at World 2-2, and the Super Mario 2 top score"),
            ("player", "Player select, with file A's 5 lives"),
            ("map", "File A's level map. The current level, 2-2, blinks; the star marks all five Ace Coins"),
            ("level", "Where file A picks up: World 2-2 with a score of 0"),
            ("mariobros", "Mario Bros. Classic, the second game on the cartridge")]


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


def listing(items):
    items = list(items)
    return ", ".join(items[:-1]) + " and " + items[-1] if len(items) > 1 else "".join(items)


def times(n):
    return f"{n} level" + ("" if n == 1 else "s")


def state(f, v):
    return "cleared" if v["cleared"] else "current" if v["name"] == f["current_level"] else "not cleared"


def level_cards(doc, f):
    cards, rows = [], []
    for v in f["levels"]:
        s = state(f, v)
        dots = "".join("●" if n in v["ace_coins"] else "○" for n in range(1, 6))
        eggs = f'<span>{len(v["yoshi_eggs"])} of 2 Yoshi Eggs</span>' if f["game_cleared"] else ""
        cards.append(f'<div class="level{" done" if s == "cleared" else " here" if s == "current" else ""}">'
                     f'<b>{v["name"]}</b><span>{s}</span>'
                     f'<span class="coins" title="{len(v["ace_coins"])} of 5 Ace Coins">{dots}</span>{eggs}</div>')
        rows.append(f'| {v["name"]} | {s} | {dots} |' + (f' {len(v["yoshi_eggs"])}/2 |' if f["game_cleared"] else ""))
    head = "| Level | State | Ace Coins |" + (" Yoshi Eggs |" if f["game_cleared"] else "")
    doc.raw('<div class="levels">' + "".join(cards) + "</div>",
            "\n".join([head, "|" + " --- |" * (head.count("|") - 1)] + rows))


def left(doc, f):
    missing = [v for v in f["levels"] if not v["cleared"]]
    partial = [v for v in f["levels"] if v["cleared"] and len(v["ace_coins"]) < 5]
    rows = []
    if missing:
        rows.append(["Levels to clear", len(missing), f'{missing[0]["name"]} to {missing[-1]["name"]}'
                     if len(missing) > 1 else missing[0]["name"]])
    rows.append(["Ace Coins to collect", 100 - f["ace_coins"],
                 "In cleared levels: " + listing(f'{v["name"]} ({5 - len(v["ace_coins"])})' for v in partial)
                 + ". The rest are in levels not yet cleared." if partial else "All in levels not yet cleared."])
    rows.append(["Yoshi Eggs to find", 40 - f["yoshi_eggs"],
                 "The Yoshi Challenge is open." if f["game_cleared"]
                 else "The Yoshi Challenge opens once 7-2 is cleared."])
    doc.table(["What", "Count", "Where"], rows)


def build(save, appendix, screens=True):
    used = [f for f in save["files"] if f["used"]]
    main = max(used, key=lambda f: (f["game_cleared"], f["levels_cleared"], f["ace_coins"]), default=None)
    shared = save["shared"]
    doc = Doc()
    stats = []
    if main:
        stats += [("Current level", main["current_level"]), ("Levels cleared", f'{main["levels_cleared"]} of 20'),
                  ("Ace Coins", f'{main["ace_coins"]} of 100'), ("Lives", main["lives"])]
    stats.append(("Files used", f"{len(used)} of 3"))
    if shared:
        stats += [("Super Mario 2 top score", f'{shared["smb2_top_score"]:,}'),
                  ("Mario Bros. top score", f'{shared["mario_bros_top_score"]:,}')]
    note = f'Level, coins and lives are file {main["file"]}.' if main else ""
    doc.raw('<header><p class="kicker">Cartridge save report</p><h1>Super Mario Advance</h1><dl>'
            + "".join(f"<div><dt>{k}</dt><dd>{html.escape(str(v))}</dd></div>" for k, v in stats)
            + f'</dl><p class="kicker">{note}</p></header>',
            "# Super Mario Advance\n\n" + " · ".join(f"**{k}:** {v}" for k, v in stats) + f"\n\n{note}")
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
        doc.raw("<p class=\"kicker\">Screens © Nintendo</p>", "Screens © Nintendo.")

    doc.heading(2, "The files", "files")
    row = lambda label, fn: [label] + [fn(f) if f["used"] else "new" if f["valid"] else "damaged"
                                       for f in save["files"]]
    doc.table([""] + [f'File {f["file"]}' for f in save["files"]], [
        row("Current level", lambda f: f["current_level"]),
        row("Levels cleared", lambda f: f'{f["levels_cleared"]} of 20'),
        row("Game cleared", lambda f: "yes" if f["game_cleared"] else "not yet"),
        row("Score", lambda f: f'{f["score"]:,}'),
        row("Lives", lambda f: f["lives"]),
        row("Ace Coins", lambda f: f'{f["ace_coins"]} of 100'),
        row("Yoshi Eggs", lambda f: f'{f["yoshi_eggs"]} of 40'),
    ])

    for f in used:
        letter = f["file"]
        doc.heading(2, f"File {letter}", f"file-{letter.lower()}")
        doc.heading(3, "Level by level")
        doc.para("One card per level. Filled dots are Ace Coins collected, in the game's own numbering of "
                 "each level's five.")
        level_cards(doc, f)
        ahead = [v for v in f["levels"] if not v["cleared"] and v["ace_coins"]]
        if ahead:
            doc.para(" ".join(f'{v["name"]} is not cleared, but {len(v["ace_coins"])} of its Ace Coins are '
                              "already saved, so it has been played." for v in ahead))
        full = [v["name"] for v in f["levels"] if len(v["ace_coins"]) == 5]
        doc.heading(3, "By world")
        worlds = []
        for w in "1234567":
            own = [v for v in f["levels"] if v["name"][0] == w]
            worlds.append([f"World {w}", f'{sum(v["cleared"] for v in own)} of {len(own)}',
                           f'{sum(len(v["ace_coins"]) for v in own)} of {5 * len(own)}',
                           f'{sum(len(v["yoshi_eggs"]) for v in own)} of {2 * len(own)}'])
        doc.table(["World", "Cleared", "Ace Coins", "Yoshi Eggs"], worlds)
        if full:
            doc.para(f"All five Ace Coins: {listing(full)}.")
        doc.heading(3, "Who did the clearing")
        total = sum(f["levels_by_character"].values())
        doc.table(["Character", "Levels cleared", "Share"],
                  [[n, c, f"{c * 100 // total}%" if total else "-"]
                   for n, c in sorted(f["levels_by_character"].items(), key=lambda x: -x[1])])
        if total:
            best = max(f["levels_by_character"].values())
            top = [n for n, c in f["levels_by_character"].items() if c == best]
            unused = [n for n, c in f["levels_by_character"].items() if not c]
            doc.para(f"{listing(top)} leads with {times(best)}."
                     + (f" {listing(unused)} {'has' if len(unused) == 1 else 'have'} cleared none." if unused else "")
                     + " The game shows these counts in its ending.")
        doc.heading(3, "What is left")
        left(doc, f)

    doc.heading(2, "Shared by every file", "shared")
    if shared:
        phase = "mario_bros_highest_phase"
        doc.table(["Record", "Value", "On a new cartridge"], [
            ["Super Mario 2 top score", f'{shared["smb2_top_score"]:,}', "100,000"],
            ["Mario Bros. Classic top score", f'{shared["mario_bros_top_score"]:,}', "20,000"],
            ["Mario Bros. Classic highest phase reached", shared[phase], "3"]])
    else:
        doc.para("Both copies of the shared record are damaged.")

    if appendix and (HERE / "data/coverage.json").exists():
        c = json.loads((HERE / "data/coverage.json").read_text())
        total = sum(c["totals"].values())
        doc.heading(2, "Every byte", "bytes")
        doc.para(f"All {total} bytes of the save, by what they are.")
        doc.table(["Kind", "Bytes", "Share"], [[c["kinds"][k], n, f"{n * 100 / total:.1f}%"]
                                               for k, n in c["totals"].items()])
        doc.table(["Offset", "Bytes", "Content", "Kind"],
                  [[f'0x{r["at"]:03X}', r["bytes"], r["name"], c["kinds"][r["kind"]]] for r in c["regions"]])
    doc.heading(2, "Save file", "save")
    check = lambda c: ("both copies pass their checksum" + (", identical" if c["identical"] else ", but differ")
                       if c["first"] and c["second"] else "one copy passes its checksum"
                       if c["first"] or c["second"] else "both copies fail")
    doc.table(["Item", "Value"], [["File", save["source"]], ["Size", f'{save["size"]} bytes'],
                                  ["SHA-256", save["sha256"]], ["Shared record", check(save["shared_copies"])]]
              + [[f'File {f["file"]}', check(f["copies"])] for f in save["files"]])

    if appendix:
        import markdown
        doc.heading(2, "Appendix: files and methodology", "appendix")
        shifted = re.sub(r"^(#+) ", r"#\1 ", appendix, flags=re.M)
        doc.raw(markdown.markdown(shifted, extensions=["tables", "fenced_code"]), shifted)

    page = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Super Mario Advance</title><style>{CSS}</style></head><body>"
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
