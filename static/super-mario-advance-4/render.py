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
from collections import Counter
from pathlib import Path

import ereader
import mapview

HERE = Path(__file__).parent
CSS = """
:root{--bg:#f2efe8;--card:#fffdf8;--ink:#23201c;--mute:#726a5e;--line:#dbd3c2;--accent:#c22f1d;--gold:#2f6f62}
@media (prefers-color-scheme:dark){:root{--bg:#12151a;--card:#1b1f26;--ink:#e6e2d8;--mute:#958f82;--line:#333945;--accent:#ff7a62;--gold:#63c3ad}}
*{box-sizing:border-box}
body{margin:0 auto;max-width:1080px;padding:24px;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,sans-serif}
h1,h2,h3{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;line-height:1.2}
h1{font-size:2.6rem;margin:.1em 0}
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
.world{margin:.8em 0}
.map{display:block;background:var(--card);border:1px solid var(--line);border-radius:6px;font:700 10px system-ui,sans-serif;text-anchor:middle}
.map .path{fill:var(--line)}
.map rect{stroke-width:1.5}
.map .todo rect{fill:none;stroke:var(--mute)}.map .todo text{fill:var(--ink)}
.map .mario rect,.map .done rect{fill:#c22f1d;stroke:#c22f1d}.map .mario text,.map .done text{fill:#fff}
.map .luigi rect{fill:#2e8540;stroke:#2e8540}.map .luigi text{fill:#fff}
.map .used rect{fill:#e8b923;stroke:#e8b923}.map .used text{fill:#222}
.map .extra rect{fill:none;stroke:var(--line)}.map .extra text{fill:var(--mute)}
.map .opened rect{fill:var(--line);stroke:var(--line)}.map .opened text{fill:var(--ink)}
.chip{display:inline-block;margin:2px;padding:1px 8px;border-radius:99px;border:1px solid var(--line);font-size:.82rem}
details{margin:.6em 0}summary{cursor:pointer;color:var(--accent);font-weight:600}
pre{background:var(--card);border:1px solid var(--line);padding:10px;overflow-x:auto;font-size:.8rem}
code{font-size:.9em}
"""
CAPTIONS = [("title", "The finished file's cartridge: four stars for a 4,258,510 top score"),
            ("files-2", "File 1, marked with stars as beaten"),
            ("world", "A beaten file picks any world"),
            ("world-e", "World-e on this cartridge: no coins, all three Toad Houses locked"),
            ("level-card", "World-e waiting for a level card")]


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


def listed(items):
    """'2 Super Leaf, 1 Starman', in order of first appearance."""
    return ", ".join(f"{n} × {name}" for name, n in Counter(items).items()) or "none"


PLURALS = {"Toad House": "Toad Houses", "Spade game": "Spade games", "lock or bridge opened": "locks or bridges opened",
           "Hammer Bro": "Hammer Bros", "Boomerang Bro": "Boomerang Bros", "Sledge Bro": "Sledge Bros",
           "Fire Bro": "Fire Bros", "Piranha Plant": "Piranha Plants", "tank": "tanks", "battleship": "battleships",
           "airship": "airships", "canoe": "canoes", "Fortress": "Fortresses", "Hand trap": "Hand traps", "N-Spade game": "N-Spade games", "treasure ship": "treasure ships"}


def counted(names):
    return ", ".join(f"{n} {PLURALS.get(k, k) if n > 1 else k}" for k, n in Counter(names).items()) or "–"


def stage_name(world, entry):
    return f"{world}-{entry['label']}" if entry["kind"] == "level" else f"World {world} {entry['label']}"


def cleared_set(s):
    return Counter(stage_name(w["world"], e) for w in s["worlds"] for e in w["stages"] if e["by"])


def used_players(s):
    """Mario, and Luigi too if anything says he has played."""
    l = s["players"][1]
    luigi = l["score"] or l["items"] or l["coins"] or any(e["by"] == "Luigi" for w in s["worlds"] for e in w["marks"])
    return s["players"] if luigi else s["players"][:1]


def totals(s):
    return (sum(w["cleared"] for w in s["worlds"]), sum(w["total"] for w in s["worlds"]))


def main_file(saves):
    every = [(save, f, f["copies"][0]) for save in saves for f in save["files"] if f["copies"]]
    return max(every, key=lambda e: (e[2]["current"]["game_cleared"], e[2]["current"]["stages_cleared"]))


def file_section(doc, tables, save, index, f, appendix, focus=False):
    number = f["file"]
    anchor = f"cart-{index}-file-{number}"
    c = f["copies"][0]
    s = c["current"]
    title = f"Cartridge {index}, file {number}" if index else f"File {number}"
    if focus:
        doc.heading(2, ("The finished file: " if s["game_cleared"] else "The furthest file: ") + title.lower(), anchor)
    else:
        doc.heading(3, title, anchor)
    done, total = totals(s)
    state = "Game beaten. " if s["game_cleared"] else ""
    shown = "" if s["game_cleared"] or s["stages_cleared"] == done else (f" The file select screen shows {s['stages_cleared']}, "
                                             "which also counts one for each world finished.")
    doc.para(f"{state}World {s['world']}, {done} of the {total} stages in the eight worlds cleared.{shown}")
    if c["suspend_waiting"]:
        doc.para("A suspend save is waiting: the file select screen shows Continue, and it picks up from the "
                 "figures below. The last full save is compared further down.")
    players = used_players(s)
    rows = [["Lives"] + [p["lives"] for p in players], ["Score"] + [f"{p['score']:,}" for p in players],
            ["Coins"] + [p["coins"] for p in players], ["Power"] + [p["power"] for p in players],
            ["Goal cards held"] + [", ".join(p["goal_cards"]) or "none" for p in players],
            ["Items held"] + [len(p["items"]) for p in players],
            ["Inventory"] + [listed(p["items"]) for p in players]]
    doc.table([""] + [p["name"] for p in players], rows)

    matched = sum(card["face_up"] for card in s["spade_board"])
    extra = [["N-Spade card board", f"{matched} of 18 cards face up"],
             ["N-Spade score threshold", f"{s['next_spade_score']:,}"],
             ["e-Reader switches", ", ".join(s["switches"]) or "none"],
             ["Anchors in use", ", ".join(f"World {w['world']}" for w in s["worlds"] if w["anchored"]) or "none"],
             ["Toad Houses waiting", ", ".join(f"World {w['world']}" for w in s["worlds"] if w["toad_house_waiting"]) or "none"]]
    doc.table(["Also on file", ""], extra)

    if focus:
        items = players[0]["items"]
        if items:
            doc.heading(3, "Inventory")
            doc.table(["Item", "Held"], [[k, n] for k, n in Counter(items).most_common()])
        doc.heading(3, "N-Spade card board")
        doc.para("The 18 cards, row by row. A card in brackets has been turned face up.")
        cards = [f"[{c['card']}]" if c["face_up"] else c["card"] for c in s["spade_board"]]
        doc.table([f"Column {i}" for i in range(1, 7)], [cards[i: i + 6] for i in (0, 6, 12)])
        doc.heading(3, "Every stage")
        doc.table(["World", "Levels cleared", "Fortresses and other stages cleared", "Not cleared", "Locks and bridges opened"], [[
            f"{w['world']} {mapview.NAMES[w['world'] - 1]}",
            ", ".join(e["label"] for e in w["stages"] if e["by"] and e["kind"] == "level") or "none",
            counted(e["label"] for e in w["stages"] if e["by"] and e["kind"] != "level"),
            ", ".join(e["label"] for e in w["stages"] if not e["by"]) or "nothing",
            sum(m["kind"] == "lock" for m in w["marks"])] for w in s["worlds"]])

    doc.heading(3, "Worlds")
    doc.table(["World", "Cleared", "Still uncleared", "Used on the way", "On the map"], [[
        f"{w['world']} {mapview.NAMES[w['world'] - 1]}", f"{w['cleared']} / {w['total']}",
        "nothing" if w["cleared"] == w["total"] else "all of it" if not w["cleared"] else
        ", ".join(e["label"] for e in w["stages"] if not e["by"]),
        counted({"house": "Toad House", "spade": "Spade game", "lock": "lock or bridge opened"}.get(m["kind"], m["kind"])
                for m in w["marks"] if not m["counted"]),
        counted(o["what"] for o in w["sprites"])] for w in s["worlds"]])

    visited = [w for w in s["worlds"] if w["marks"] or w["world"] == s["world"]]
    if visited:
        doc.heading(3, "Maps")
        figures = [f'<figure class="world scroll">{mapview.draw(tables["worlds"][w["world"] - 1], w["world"], w["marks"])}'
                   f'<figcaption>World {w["world"]}: {w["cleared"]} of {w["total"]} cleared</figcaption></figure>'
                   for w in visited]
        if len(figures) > 4 and not focus:
            figures = [f"<details><summary>All {len(figures)} world maps</summary>"] + figures + ["</details>"]
        doc.raw("".join(figures), "The maps are in the web version.")

    if len(f["copies"]) > 1:
        doc.heading(3, "Earlier saves still on the cartridge")
        doc.para("The game writes each save to a new place and leaves the old ones until it needs the room. "
                 "These are the ones that survive, oldest first.")
        history = list(reversed(f["copies"]))
        rows, before = [], None
        for h in history:
            v = h["current"]
            change = "–"
            if before:
                parts = []
                new = cleared_set(v) - cleared_set(before)
                if new:
                    parts.append("cleared " + ", ".join(new.elements()))
                for now, then in zip(used_players(v), before["players"]):
                    got, spent = Counter(now["items"]) - Counter(then["items"]), Counter(then["items"]) - Counter(now["items"])
                    if got:
                        parts.append(f"{now['name']} gained {', '.join(f'{n} × {k}' for k, n in got.items())}")
                    if spent:
                        parts.append(f"{now['name']} used {', '.join(f'{n} × {k}' for k, n in spent.items())}")
                change = "; ".join(parts) or "nothing that shows"
            rows.append([h["sequence"], v["world"], totals(v)[0],
                         " / ".join(str(p["lives"]) for p in used_players(v)),
                         " / ".join(f"{p['score']:,}" for p in used_players(v)), change])
            before = v
        doc.table(["Save number", "World", "Cleared", "Lives", "Score", "Since the one before"], rows)

    for key, title, note in [("full_save", "The last full save", "What the file falls back to if the suspend save is lost."),
                             ("used_suspend", "A used suspend save",
                              "A Save & Quit that has already been continued. The game ignores it now.")]:
        v = c[key]
        if not v:
            continue
        doc.heading(3, title)
        doc.para(note)
        a, b = used_players(s), v["players"]
        rows = [["World", s["world"], v["world"]], ["Stages cleared", s["stages_cleared"], v["stages_cleared"]]]
        for now, then in zip(a, b):
            for label, field in (("lives", "lives"), ("score", "score"), ("coins", "coins"), ("power", "power")):
                fmt = "{:,}".format if field == "score" else str
                rows.append([f"{now['name']}'s {label}", fmt(now[field]), fmt(then[field])])
            rows.append([f"{now['name']}'s items", listed(now["items"]), listed(then["items"])])
        doc.table(["", "The file now", title], rows)


def build(saves, tables, appendix, screens=True):
    single = len(saves) == 1
    save, f, c = main_file(saves)
    s = c["current"]
    done, total = totals(s)
    cart = "" if single else f"cartridge {saves.index(save) + 1}, "
    stats = [("Game beaten", "yes" if s["game_cleared"] else "not yet"), ("Levels and forts", f"{done} of {total}"),
             ("Score", f"{s['players'][0]['score']:,}"), ("Lives", s["players"][0]["lives"]),
             ("Items held", len(s["players"][0]["items"])),
             ("World-e levels", len(save["world_e"]["levels"]))]
    doc = Doc()
    doc.raw('<header><p class="kicker">Cartridge save report</p><h1>Super Mario Advance 4</h1>'
            '<p class="kicker">Super Mario Bros. 3</p>'
            "<dl>" + "".join(f"<div><dt>{k}</dt><dd>{html.escape(str(v))}</dd></div>" for k, v in stats)
            + f'</dl><p class="kicker">About {cart}file {f["file"]}. <a href="#e-reader">World-e and the e-Reader levels</a></p></header>',
            "# Super Mario Advance 4: Super Mario Bros. 3\n\n" + " · ".join(f"**{k}:** {v}" for k, v in stats)
            + f"\n\nAbout {cart}file {f['file']}.")
    if appendix:
        doc.raw('<p>Have a save of your own? <a href="tool/">Build a report from it</a>.</p>',
                "Have a save of your own? [Build a report from it](tool/index.html).")

    shots = [(n, t) for n, t in CAPTIONS if screens and (HERE / f"screens/{n}.png").exists()]
    if shots:
        doc.heading(2, "From the game")
        doc.raw('<div class="screens">' + "".join(
            f'<figure><img src="screens/{n}.png" width="480" height="320" alt="{html.escape(t)}">'
            f"<figcaption>{html.escape(t)}</figcaption></figure>" for n, t in shots)
            + '</div><p class="kicker">Game artwork © Nintendo</p>',
            "\n\n".join(f"![{t}](screens/{n}.png)" for n, t in shots) + "\n\nGame artwork © Nintendo.")

    index = 0 if single else saves.index(save) + 1
    file_section(doc, tables, save, index, f, appendix, focus=True)
    ereader.section(doc, saves, save)

    doc.heading(2, "The other files", "files")
    doc.para("Every file, the finished one included, then each of the others in full.")
    rows = []
    for i, sv in enumerate(saves, 1):
        for x in sv["files"]:
            label = f"File {x['file']}" if single else f"Cartridge {i}, file {x['file']}"
            if not x["copies"]:
                rows.append([label, "empty", "", "", "", ""])
                continue
            v = x["copies"][0]["current"]
            rows.append([label, "game beaten" if v["game_cleared"] else f"World {v['world']}",
                         "{} / {}".format(*totals(v)), " / ".join(str(p["lives"]) for p in used_players(v)),
                         " / ".join(f"{p['score']:,}" for p in used_players(v)),
                         "Mario and Luigi" if len(used_players(v)) == 2 else "Mario"])
    doc.table(["File", "Where", "Levels and forts cleared", "Lives", "Score", "Players"], rows)

    for i, sv in enumerate(saves, 1):
        for x in sv["files"]:
            if x["copies"] and x is not f:
                name = f"File {x['file']}" if single else f"Cartridge {i}, file {x['file']}"
                doc.raw(f"<details><summary>{name} in full</summary>")
                file_section(doc, tables, sv, 0 if single else i, x, appendix)
                doc.raw("</details>")

    doc.heading(2, "Shared by the three files", "shared")
    doc.table([""] + (["This cartridge"] if single else [f"Cartridge {i}" for i in range(1, len(saves) + 1)]), [
        [label] + [fn(sv["records"]) for sv in saves] for label, fn in [
            ("Super Mario Bros. 3 high score", lambda r: f"{r['smb3_score']:,}"),
            ("Stars on the title screen", lambda r: f"{r['title_stars']} of 5, one for each million points"),
            ("Mario Bros. high score", lambda r: f"{r['mario_bros_score']:,}" + (" (the starting value)" if r["mario_bros_score"] == 20000 else "")),
            ("Mario Bros. best phase", lambda r: r["mario_bros_phase"]),
            ("File last played", lambda r: r["last_file"])]] + [
        ["Saved replays"] + ["none" if sv["world_e_empty"]["replays"] else "present" for sv in saves]])

    doc.heading(2, "What is left", "left")
    for i, sv in enumerate(saves, 1):
        for x in sv["files"]:
            if not x["copies"]:
                continue
            v = x["copies"][0]["current"]
            done, total = totals(v)
            label = f"File {x['file']}" if single else f"Cartridge {i}, file {x['file']}"
            if done == total:
                text = "every stage is cleared."
            else:
                passed = [f"{w['world']}-{e['label']}" for w in v["worlds"] if w["completed"] for e in w["stages"] if not e["by"]]
                text = f"{total - done} stages."
                if passed:
                    text += " Skipped in worlds already finished: " + ", ".join(passed) + "."
            doc.para(f"{label}: {text}")
    doc.para("For the finished file, what remains is in World-e: see above.")

    doc.heading(2, "Map reference", "maps")
    doc.para("The eight world maps before anything is cleared. S is the start; numbers are levels; F is a fortress, T a Toad "
             "House, ♠ a Spade game, × a lock or bridge, H a hand trap, Q the quicksand, "
             "Py the pyramid and Tw the tower.")
    doc.raw("".join(f'<figure class="world scroll">{mapview.draw(w, n)}<figcaption>World {n}: {mapview.NAMES[n - 1]}'
                    "</figcaption></figure>" for n, w in enumerate(tables["worlds"], 1)),
            "The maps are in the web version.")

    if appendix and (HERE / "data/coverage.json").exists():
        cov = json.loads((HERE / "data/coverage.json").read_text())
        doc.heading(2, "Every byte", "bytes")
        doc.para("Each save is 131,072 bytes. These are the ones that are neither 0x00 nor 0xFF, by what they are.")
        names = list(cov)
        doc.table(["Kind"] + [f"Cartridge {i}" for i in range(1, len(names) + 1)],
                  [[label] + [f"{cov[n]['totals'].get(k, 0):,}" for n in names] for k, label in KINDS]
                  + [["Total"] + [f"{sum(cov[n]['totals'].values()):,}" for n in names]])

    doc.heading(2, "Save file", "save")
    doc.table(["Item", "Value"], [row for i, sv in enumerate(saves, 1) for row in [
        ["File" if single else f"Cartridge {i} file", sv["source"]], ["SHA-256", sv["sha256"]],
        ["Shared block", f"{sv['records']['copies_ok']} of 2 copies pass their checksum"],
        ["Saves of the three files", f"{sum(len(x['copies']) for x in sv['files'])} of 6 places hold a save that passes its checksum"]]])

    if appendix:
        import markdown
        doc.heading(2, "Appendix: files and methodology", "appendix")
        shifted = re.sub(r"^(#+) ", r"#\1 ", appendix, flags=re.M)
        doc.raw(markdown.markdown(shifted, extensions=["tables", "fenced_code"]), shifted)

    page = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Super Mario Advance 4</title><style>{CSS}</style></head><body>"
            + "\n".join(doc.html) + "</body></html>\n")
    return "\n".join(doc.md), page


KINDS = [("progress", "Decoded: progress, inventory and records"), ("state", "Decoded: game state (map positions, flags)"),
         ("check", "Block names, checksums and save numbers"), ("copy", "Second copies of the same data"),
         ("old", "Older saves (decoded the same way)"), ("default", "World-e defaults, the same on both cartridges"),
         ("unknown", "Unknown")]


def main():
    saves = json.loads((HERE / "data/save.json").read_text())
    tables = json.loads((HERE / "data/tables.json").read_text())
    md, page = build(saves, tables, (HERE / "METHODOLOGY.md").read_text())
    (HERE / "report.md").write_text(md)
    (HERE / "index.html").write_text(page)
    import sys
    sys.path.insert(0, str(HERE.parent / "shared"))
    import reportkit
    reportkit.finish(HERE)
    print("wrote report.md and index.html")


if __name__ == "__main__":
    main()
