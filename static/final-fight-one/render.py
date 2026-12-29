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
CAPTIONS = [("ranking", "The ranking table, from the attract loop"),
            ("alpha", "Both Alpha characters on the player select screen"),
            ("battle-point", "Opponents defeated, shown on leaving the options"),
            ("extra", "The unlocked extra options"), ("options", "Options as saved")]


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


def build(save, tables, appendix, screens=True):
    doc = Doc()
    n = lambda v: f"{v:,}"
    ranking, options, game = save["ranking"], save["options"], save["game"]
    top = ranking[0]
    total_unlocks = len(tables["thresholds"])
    factory = [{"score": d["score"], "name": d["name"], "character": tables["characters"][str(d["character"])]}
               for d in tables["default_ranking"]]
    yours = [r for r in ranking if r not in factory]
    stats = [("Opponents defeated", n(save["defeated"])), ("Top score", n(top["score"])),
             ("Secrets unlocked", f'{save["unlocked"]} of {total_unlocks}'),
             ("Ranking places taken", f"{len(yours)} of 5"), ("Difficulty set", options["difficulty"]),
             ("Suspended game", game["stage"] if game["suspended"] else "none")]
    doc.raw('<header><p class="kicker">Cartridge save report</p><h1>Final Fight One</h1><dl>'
            + "".join(f"<div><dt>{k}</dt><dd>{html.escape(str(v))}</dd></div>" for k, v in stats) + "</dl></header>",
            "# Final Fight One\n\n" + " \u00b7 ".join(f"**{k}:** {v}" for k, v in stats))
    if appendix:
        doc.raw('<p>Have a save of your own? <a href="tool/">Build a report from it</a>.</p>',
                "Have a save of your own? [Build a report from it](tool/index.html).")

    shots = [(s, c) for s, c in CAPTIONS if screens and (HERE / f"screens/{s}.png").exists()]
    if shots:
        doc.heading(2, "From the game")
        doc.raw('<div class="screens">' + "".join(
            f'<figure><img src="screens/{s}.png" width="480" height="320" alt="{html.escape(c)}">'
            f"<figcaption>{html.escape(c)}</figcaption></figure>" for s, c in shots) + "</div>"
            + '<p class="kicker">Game artwork \u00a9 Capcom</p>',
            "\n\n".join(f"![{c}](screens/{s}.png)" for s, c in shots) + "\n\nGame artwork \u00a9 Capcom.")

    doc.heading(2, "Ranking", "ranking")
    places = ["1st", "2nd", "3rd", "4th", "5th"]
    doc.table(["Place", "Score", "Initials", "Character", "Behind 1st"],
              [[places[i], n(r["score"]), r["name"], r["character"],
                n(top["score"] - r["score"]) if i else "-"] for i, r in enumerate(ranking)])
    used = {}
    for r in yours:
        used.setdefault(r["character"], []).append(r["score"])
    if used:
        doc.table(["Character", "Places", "Best", "Total of those scores"],
                  [[c, len(v), n(max(v)), n(sum(v))] for c, v in sorted(used.items(), key=lambda x: -len(x[1]))])
    if len(yours) == 5:
        best = max(f["score"] for f in factory)
        doc.para(f"No factory entry is left. The lowest of the five, {n(ranking[-1]['score'])}, is "
                 f"{ranking[-1]['score'] / best:.1f} times the best score the cartridge shipped with ({n(best)}).")
    doc.raw("<details><summary>The factory table that was replaced</summary>",
            "Factory table, before any play:")
    doc.table(["Score", "Name", "Character"], [[n(f["score"]), f["name"], f["character"]] for f in factory])
    doc.raw("</details>")

    doc.heading(2, "Secrets", "secrets")
    doc.para(f"The game keeps one running count of opponents defeated, across every game played, and unlocks "
             f"secrets as it grows. This save is at {n(save['defeated'])}.")
    doc.table(["Opponents", "Unlocks", "State"],
              [[n(t), u, "unlocked" if save["defeated"] >= t else f"{n(t - save['defeated'])} to go"]
               for t, u in zip(tables["thresholds"], tables["unlocks"])])
    last = tables["thresholds"][-1]
    if save["defeated"] >= last:
        doc.para(f"Everything was open after {n(last)}. Another {n(save['defeated'] - last)} opponents were "
                 f"defeated after that, {save['defeated'] / last:.1f} times the requirement in all.")

    doc.heading(2, "Settings", "settings")
    doc.table(["Option", "Saved value"], [
        ["Difficulty", options["difficulty"]], ["Bonus life (Extend)", options["extend"]],
        ["Players (lives)", options["players"]], ["Stage select", options["stage_select"]],
        ["Rapid punch", "on" if options["rapid_punch"] else "off"]]
        + [[f"Button {k}", v] for k, v in options["buttons"].items()]
        + [[f"Colour: {k}", v] for k, v in options["colours"].items()])
    doc.para("These are the settings as last saved. The ranking does not record which difficulty or how many "
             "lives any score was made with.")

    doc.heading(2, "The last game", "last-game")

    def record(g):
        return [("a game in progress in " + g["stage"]) if g["suspended"] else "none", g["character"],
                n(g["score"]), g["lives"], g["continues"]]

    previous = save["previous"]
    head = ["Copy", "Write", "Suspended game", "Character", "Score", "Lives", "Continues"]
    rows = [["Current", save["write_count"]] + record(game)]
    if previous:
        rows.append(["Previous", previous["write_count"]] + record(previous["game"]))
    doc.table(head, rows)
    if game["suspended"]:
        doc.para(f"The game will offer to resume in {game['stage']} at the next power-on.")
    else:
        doc.para(f"Nothing is waiting to be resumed. The last character recorded is {game['character']}.")
    if previous and previous["game"]["suspended"] and not game["suspended"]:
        g = previous["game"]
        doc.para(f"The cartridge keeps the write before this one too. It holds a game as {g['character']} in "
                 f"{g['stage']} with a score of {n(g['score'])}, which the current copy has since closed.")

    doc.heading(2, "What is left", "left")
    if save["unlocked"] == total_unlocks:
        doc.para("There is nothing left to unlock. What the game still offers is a higher score: the table has "
                 f"no other goal, and first place stands at {n(top['score'])}.")
    else:
        doc.para(f"{total_unlocks - save['unlocked']} secrets are still locked.")
    absent = [c for c in tables["characters"].values() if c not in used]
    if absent:
        doc.para("No ranking score was made with " + ", ".join(absent) + ". That does not show they were never "
                 "played: only the five best scores are kept.")
    doc.para("The save does not record play time, game clears, the stage a ranked game reached, or any count "
             "for each character or enemy.")

    if appendix and (HERE / "data/coverage.json").exists():
        c = json.loads((HERE / "data/coverage.json").read_text())
        size = sum(c["totals"].values())
        doc.heading(2, "Every byte", "bytes")
        doc.para(f"All {size} bytes of the save, in two copies of 256.")
        doc.table(["Kind", "Bytes", "Share"],
                  [[c["kinds"][k], v, f"{v * 100 / size:.1f}%"] for k, v in c["totals"].items()])
        doc.table(["Offset", "Content", "Kind", "Bytes per copy"],
                  [[r["offset"], r["name"], c["kinds"][r["kind"]], r["bytes"]] for r in c["regions"]])
        doc.para("The two copies differ at " + ", ".join(c["differs"]) + ": the write counter, the suspended "
                 "stage and the checksum.")

    doc.heading(2, "Save file", "save")
    ok = sum(save["copies_ok"])
    doc.table(["Item", "Value"], [["File", save["source"]], ["SHA-256", save["sha256"]],
                                  ["Size", f"{save['size']} bytes"], ["Copies passing their checksum", f"{ok} of 2"],
                                  ["Write counter", save["write_count"]]])

    if appendix:
        import markdown
        doc.heading(2, "Appendix: files and methodology", "appendix")
        shifted = re.sub(r"^(#+) ", r"#\1 ", appendix, flags=re.M)
        doc.raw(markdown.markdown(shifted, extensions=["tables", "fenced_code"]), shifted)

    page = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Final Fight One</title><style>{CSS}</style></head><body>"
            + "\n".join(doc.html) + "</body></html>\n")
    return "\n".join(doc.md), page


def main():
    load = lambda f: json.loads((HERE / f).read_text())
    md, page = build(load("data/save.json"), load("data/tables.json"), (HERE / "METHODOLOGY.md").read_text())
    (HERE / "report.md").write_text(md)
    (HERE / "index.html").write_text(page)
    import sys
    sys.path.insert(0, str(HERE.parent / "shared"))
    import reportkit
    reportkit.finish(HERE)
    print("wrote report.md and index.html")


if __name__ == "__main__":
    main()
