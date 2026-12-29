# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown"]
# ///
"""Build index.html and report.md from data/, screens/ and METHODOLOGY.md.

Usage: uv run render.py
The upload tool calls build() in the browser, without screenshots or appendix.
"""
import base64
import json
import re
from html import escape
from pathlib import Path

HERE = Path(__file__).parent

# Condition for each album picture, from the code that sets its flag.
UNLOCKS = {0: "Fill the Challenge score bar (1,160,000 in total)", 1: "Clear World 8-4",
           2: "Win all 96 Challenge medals", 3: "Finish hard mode", 4: "Finish For Super Players",
           8: "Play a VS game (needs a second Game Boy)", 10: "Trade high scores (needs a second Game Boy)",
           11: "Get all 32 red coin medals", 12: "Get all 32 high score medals", 13: "Get all 32 Yoshi egg medals"}
UNLOCKS.update({23 + w: f"Defeat World {w + 1}'s Bowser with fireballs" for w in range(8)})

SCREENS = [("files", "The three Original files"), ("ranking", "The ranking: six of the ten places are TOM"),
           ("challenge", "Challenge medals and the total score"),
           ("album", "Album page 3: every enemy picture collected"),
           ("datebook", "The one calendar entry with a title typed in")]

CSS = """
:root{--bg:#f4f1ea;--card:#fffdf8;--ink:#221d18;--mute:#72695c;--line:#ded5c2;--accent:#b3321f;--gold:#b98514}
@media (prefers-color-scheme:dark){:root{--bg:#15171a;--card:#1d2024;--ink:#e9e3d6;--mute:#9b9384;--line:#353941;--accent:#ff8a70;--gold:#e3b24a}}
*{box-sizing:border-box}
body{margin:0 auto;max-width:980px;padding:24px;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,sans-serif}
h1,h2,h3{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;line-height:1.2}
h1{font-size:3.2rem;margin:.1em 0}
h2{font-size:1.9rem;margin:2.4em 0 .6em;border-bottom:3px double var(--gold);padding-bottom:.2em}
h3{font-size:1.25rem;margin:2em 0 .4em;color:var(--accent)}
a{color:var(--accent)}
header{background:var(--card);border:1px solid var(--line);border-top:6px solid var(--accent);border-radius:8px;padding:28px}
.kicker{margin:0;text-transform:uppercase;letter-spacing:.18em;font-size:.75rem;color:var(--mute)}
dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:20px 0 0}
dl div{border-left:3px solid var(--gold);padding-left:10px}
dt{font-size:.72rem;text-transform:uppercase;letter-spacing:.1em;color:var(--mute)}
dd{margin:0;font-size:1.5rem;font-variant-numeric:tabular-nums}
.screens{display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(18rem,1fr))}
.screens figure{margin:0}
.screens img{display:block;width:100%;image-rendering:pixelated;border:1px solid var(--line);border-radius:6px}
figcaption{font-size:.85rem;color:var(--mute);margin-top:4px}
nav{display:flex;flex-wrap:wrap;gap:6px 18px;margin:18px 0}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;background:var(--card);margin:.6em 0;font-size:.9rem}
th,td{border:1px solid var(--line);padding:5px 9px;text-align:left;vertical-align:top}
thead th{font-size:.75rem;text-transform:uppercase;letter-spacing:.06em;color:var(--mute)}
.n{text-align:right;font-variant-numeric:tabular-nums}
pre{background:var(--card);border:1px solid var(--line);padding:10px;white-space:pre-wrap;word-break:break-all;font-size:.78rem}
code{font-size:.9em;overflow-wrap:anywhere}
#appendix table{display:block;overflow-x:auto}
"""


class Doc:
    """Collects each block once and emits both Markdown and HTML."""

    def __init__(self):
        self.md, self.html, self.toc = [], [], []

    def heading(self, level, title, anchor=None):
        anchor = anchor or re.sub(r"\W+", "-", title.lower()).strip("-")
        self.md.append(f"{'#' * level} {title}\n")
        self.html.append(f'<h{level} id="{anchor}">{escape(title)}</h{level}>')
        if level == 2:
            self.toc.append((anchor, title))

    def para(self, text):
        self.md.append(text + "\n")
        self.html.append(f"<p>{escape(text)}</p>")

    def table(self, head, rows, numeric=()):
        cell = lambda c: str(c).replace("|", "\\|")
        self.md.append("\n".join(
            ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
            + ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows]) + "\n")
        td = lambda tag, i, c: f'<{tag}{" class=n" if i in numeric else ""}>{escape(str(c))}</{tag}>'
        self.html.append('<div class="scroll"><table><thead><tr>'
                         + "".join(td("th", i, h) for i, h in enumerate(head)) + "</tr></thead><tbody>"
                         + "".join("<tr>" + "".join(td("td", i, c) for i, c in enumerate(r)) + "</tr>" for r in rows)
                         + "</tbody></table></div>")

    def both(self, md, html):
        self.md.append(md)
        self.html.append(html)


def join(items):
    items = list(items)
    return ", ".join(items[:-1]) + " and " + items[-1] if len(items) > 1 else "".join(items)


def spans(levels):
    """1-1, 1-2, 1-3, 1-4 -> 1-1 to 1-4."""
    number = lambda v: (int(v[0]) - 1) * 4 + int(v[2])
    runs = []
    for v in levels:
        if runs and number(v) == number(runs[-1][1]) + 1:
            runs[-1][1] = v
        else:
            runs.append([v, v])
    return ", ".join(a if a == b else f"{a} to {b}" for a, b in runs)


def medals(c):
    return [c["red_coins"] >= 5, c["score_medal"], c["egg_medal"]]


def hero(doc, d):
    facts = []
    if d["challenge"]:
        facts += [("Challenge total", f"{sum(c['score'] for c in d['challenge']):,}"),
                  ("Challenge medals", f"{sum(sum(medals(c)) for c in d['challenge'])} of 96")]
    if d["ranking"]:
        facts.append(("Best ranked score", f"{d['ranking'][0]['score']:,}"))
    if d["unlocks"]:
        facts.append(("Levels cleared at some time", f"{len(d['unlocks']['challenge_levels'])} of 32"))
        facts.append(("Album pictures", f"{sum(a['unlocked'] for a in d['album'])} of {len(d['album'])}"))
    if d["races"]:
        facts.append(("Boo courses won", f"{sum(r['beaten'] for r in d['races'])} of 8"))
    names = [e["name"] for e in d["ranking"] if not e["from_factory"]]
    player = max(set(names), key=names.count) if names else "Player"
    doc.both("# Super Mario Bros. Deluxe\n\n*One cartridge save*\n",
             f'<header><p class="kicker">Super Mario Bros. Deluxe · one cartridge save</p><h1>{escape(player)}</h1><dl>'
             + "".join(f"<div><dt>{k}</dt><dd>{escape(str(v))}</dd></div>" for k, v in facts) + "</dl></header>")
    doc.md.append("\n".join(["| Field | Value |", "|---|---|"] + [f"| {k} | {v} |" for k, v in facts]) + "\n")


def screens(doc):
    md, html = [], []
    for name, caption in SCREENS:
        data = base64.b64encode((HERE / f"screens/{name}.png").read_bytes()).decode()
        md.append(f"![{caption}](screens/{name}.png)\n")
        html.append(f'<figure><img src="data:image/png;base64,{data}" alt="{escape(caption)}">'
                    f"<figcaption>{escape(caption)}</figcaption></figure>")
    doc.both("\n".join(md) + "\nScreen artwork © Nintendo.\n",
             '<div class="screens">' + "".join(html) + "</div><figcaption>Screen artwork © Nintendo.</figcaption>")


def files(doc, d):
    doc.heading(2, "Game files", "files")
    doc.para("Three files for the original game and one for the harder For Super Players. A file keeps where you "
             "are, your lives and which levels it has seen you clear. It keeps no play time.")
    rows = []
    for f in d["files"]:
        if not f["present"]:
            rows.append([f["kind"], "empty", "", "", ""])
            continue
        where = f["level"] + (" hard" if f["hard_mode"] else "")
        rows.append([f["kind"], where, f["lives"], "yes" if f["clear_state"] else "no",
                     f"{len(f['cleared_levels'])}: {spans(f['cleared_levels'])}"])
    doc.table(["File", "Next level", "Lives", "Game cleared", "Levels cleared"], rows, numeric=(2,))
    for f in d["files"][:3]:
        if not f["present"]:
            continue
        done = f["cleared_levels"]
        worlds = sorted({int(v[0]) for v in done})
        skipped = [w for w in range(1, max(worlds, default=0)) if w not in worlds]
        if skipped:
            doc.para(f"{f['kind']} has nothing cleared in world{'s' if len(skipped) > 1 else ''} "
                     f"{join(map(str, skipped))} yet has cleared later ones: it took warp pipes past "
                     f"{'them' if len(skipped) > 1 else 'it'}.")
    doc.heading(3, "Left in the file", "left-in-the-file")
    doc.para("The game also writes these when it saves, then throws them away on loading. They show the state at "
             "each file's last save.")
    doc.table(["File", "Score", "Coins", "Power"],
              [[f["kind"], f"{f['ignored']['score']:,}", f["ignored"]["coins"],
                "fire" if f["ignored"]["fire"] else "Super" if f["ignored"]["size"] else "small"]
               for f in d["files"] if f["present"]], numeric=(1, 2))


def unlocked(doc, d):
    u = d["unlocks"]
    if not u:
        return
    doc.heading(2, "Proof of earlier games", "earlier-games")
    now = {v for f in d["files"][:3] if f["present"] for v in f["cleared_levels"]}
    gone = [v for v in u["challenge_levels"] if v not in now]
    text = (f"{len(u['challenge_levels'])} of the 32 levels are open in Challenge mode. A level opens there only when "
            "it is cleared in the original game, and stays open when its file is started again.")
    if gone:
        text += (f" No current file shows {spans(gone)} as cleared, so those were cleared in games since "
                 "written over.")
    doc.para(text)
    modes = [name for name, open_ in (("For Super Players (a game of 300,000 or more)", u["super_players"]),
                                      ("You vs. Boo (100,000 or more)", u["you_vs_boo"])) if open_]
    if modes:
        doc.para(f"Also open: {join(modes)}.")


def ranking(doc, d):
    if not d["ranking"]:
        return
    doc.heading(2, "Ranking", "ranking")
    factory = sum(e["from_factory"] for e in d["ranking"])
    doc.para(f"The ten best scores, with the level each game reached. {10 - factory} were set on this cartridge; "
             f"{factory} are the names it left the factory with.")
    doc.table(["Place", "Name", "Score", "Level", "Set by"],
              [[e["place"], e["name"], f"{e['score']:,}", e["level"] + (" hard" if e["hard_mode"] else ""),
                "the factory" if e["from_factory"] else "play"] for e in d["ranking"]], numeric=(0, 2))


def challenge(doc, d):
    if not d["challenge"]:
        return
    c = d["challenge"]
    doc.heading(2, "Challenge", "challenge")
    total = sum(x["score"] for x in c)
    played = sum(bool(x["score"]) for x in c)
    counts = [sum(m) for m in zip(*map(medals, c))]
    doc.para(f"Each level has three medals: all five red coins, a target score and a hidden Yoshi egg. {played} of "
             f"32 levels have a score. Medals: {counts[0]} red coin, {counts[1]} high score, {counts[2]} Yoshi egg. "
             f"The total is {total:,}.")
    rows = []
    for x in c:
        gap = x["score"] - x["target"]
        rows.append([x["level"], f"{x['score']:,}" if x["score"] else "", f"{x['target']:,}",
                     f"{gap:+,}" if x["score"] else "", f"{x['red_coins']} of 5" if x["score"] else "",
                     "yes" if x["score_medal"] else "", "yes" if x["egg_medal"] else ""])
    doc.table(["Level", "Best score", "Target", "Margin", "Red coins", "Score medal", "Egg medal"], rows,
              numeric=(1, 2, 3))
    near = sorted((x["target"] - x["score"], x) for x in c if x["score"] and not x["score_medal"])
    if near:
        doc.heading(3, "Closest misses", "closest-misses")
        doc.table(["Level", "Best", "Target", "Short by"],
                  [[x["level"], f"{x['score']:,}", f"{x['target']:,}", f"{short:,}"] for short, x in near],
                  numeric=(1, 2, 3))


def races(doc, d):
    if not d["races"]:
        return
    doc.heading(2, "You vs. Boo", "boo")
    won = [r for r in d["races"] if r["beaten"]]
    doc.para("A race on each of the first eight levels. Boo flies to the end of the course in the best time on "
             "record, so beating Boo is beating that time. Boo also changes colour, from white to green, pink and "
             "black, as the best time drops under three limits. "
             + (f"Beaten: {join(r['level'] for r in won)}." if won else "None beaten."))
    rate = 4194304 / 70224
    doc.table(["Course", "Time to beat", "Frames", "Factory time", "Boo", "Next colour"],
              [[r["level"], f"{r['seconds']:.2f} s" + ("" if r["beaten"] else " (factory)"), r["frames"],
                f"{r['default_frames']}", r["boo"],
                f"{r['next_boo']} under {r['next_frames'] / rate:.2f} s" if r["next_boo"] else ""]
               for r in d["races"]], numeric=(1, 2, 3))


def album(doc, d):
    if not d["album"]:
        return
    doc.heading(2, "Album", "album")
    have = sum(a["unlocked"] for a in d["album"])
    doc.para(f"{have} of {len(d['album'])} pictures. The captions are read from the save.")
    doc.table(["Picture", "Caption", "Collected", "How to get it"],
              [[a["number"] + 1, a["caption"], "yes" if a["unlocked"] else "",
                "" if a["unlocked"] else UNLOCKS.get(a["number"], "")] for a in d["album"]], numeric=(0,))
    fired = [a["number"] - 22 for a in d["album"] if a["number"] >= 23 and a["unlocked"]]
    if fired:
        doc.para(f"The last eight pictures are one for each world's Bowser, defeated with fireballs instead of the "
                 f"axe. Collected: world {join(map(str, fired))}. The caption is shared by four pictures, so it "
                 "reads the same whichever of the four you have.")


def calendar(doc, d):
    if not d["calendar"]:
        return
    doc.heading(2, "Calendar", "calendar")
    added = [c for c in d["calendar"] if not c["from_factory"]]
    doc.para(f"The Toy Box has a calendar with room for 14 marked days. {len(d['calendar']) - len(added)} came with "
             f"the game and {len(added)} were added by the player. These are the only dates in the save. They are "
             "days someone picked, not a record of when the game was played.")
    doc.table(["Date", "Title", "Added by"],
              [[c["date"], c["title"], "the game" if c["from_factory"] else "the player"]
               for c in sorted(d["calendar"], key=lambda c: c["date"])])


def left(doc, d):
    if not (d["challenge"] and d["unlocks"]):
        return
    doc.heading(2, "What is left", "what-is-left")
    c = d["challenge"]
    rows = []
    for i, name in enumerate(("Red coin medals", "High score medals", "Yoshi egg medals")):
        missing = [x["level"] for x in c if not medals(x)[i]]
        rows.append([name, len(missing), spans(missing)])
    doc.table(["Still to win", "Count", "Levels"], rows, numeric=(1,))
    total = sum(x["score"] for x in c)
    if total < 1_160_000:
        doc.para(f"The Challenge score bar is full at 1,160,000: {1_160_000 - total:,} to go.")
    races_left = [r["level"] for r in d["races"] if not r["beaten"]]
    if races_left:
        doc.para(f"Boo courses not yet won: {spans(races_left)}.")
    open_pictures = [a for a in d["album"] if not a["unlocked"]]
    doc.para(f"{len(open_pictures)} album pictures are missing; the album table says how to get each.")


def save_file(doc, d, coverage):
    doc.heading(2, "What is in the save", "save-file")
    bad = [name for name, ok in d["checks"].items() if not ok]
    doc.para("The save is 8 KiB in eight blocks, each with its own checksum, plus the captions. "
             + (f"These blocks fail their checksum and are left out: {join(bad)}." if bad else
                "All eight checksums match."))
    if coverage:
        doc.table(["Kind", "Bytes", "Not blank"],
                  [[coverage["kinds"][k], f"{v['bytes']:,}", f"{v['non_blank']:,}"]
                   for k, v in coverage["totals"].items()], numeric=(1, 2))
        doc.para("Blank means 0x00 or 0xFF.")


def build(d, coverage=None, appendix=None, pictures=False):
    """(markdown, html) for a decoded save."""
    doc = Doc()
    hero(doc, d)
    nav_at = len(doc.html)
    if pictures:
        doc.both("[Build a report from your own save](tool/).\n",
                 '<p><a href="tool/">Build a report from your own save</a> (experimental).</p>')
        screens(doc)
    for section in (files, unlocked, ranking, challenge, races, album, calendar, left):
        section(doc, d)
    save_file(doc, d, coverage)
    if appendix:
        import markdown
        doc.toc.append(("appendix", "Appendix"))
        doc.both(appendix, '<section id="appendix">'
                 + markdown.markdown(appendix, extensions=["tables", "fenced_code"]) + "</section>")
    doc.html.insert(nav_at, "<nav>" + "".join(f'<a href="#{a}">{escape(t)}</a>' for a, t in doc.toc) + "</nav>")
    page = ('<!doctype html><html lang="en"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Super Mario Bros. Deluxe save report</title><style>{CSS}</style><body>"
            + "\n".join(doc.html) + "</body></html>\n")
    return "\n".join(doc.md), page


def main():
    read = lambda name: json.loads((HERE / name).read_text())
    md, page = build(read("data/save.json"), read("data/coverage.json"),
                     (HERE / "METHODOLOGY.md").read_text(), pictures=True)
    (HERE / "report.md").write_text(md)
    (HERE / "index.html").write_text(page)
    import sys
    sys.path.insert(0, str(HERE.parent / "shared"))
    import reportkit
    reportkit.finish(HERE)
    print("wrote report.md and index.html")


if __name__ == "__main__":
    main()
