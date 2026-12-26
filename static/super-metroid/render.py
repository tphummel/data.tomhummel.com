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
from decode import BEAM_BITS, BOSSES, EVENTS, ITEM_BITS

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
td.y{color:var(--gold);font-weight:700}td.n{color:var(--accent)}
"""
T = mapview.TABLES
ROOMS, AREAS, ITEMS = T["rooms"], T["areas"], T["items"]
MAPPED = range(6)
SHOTS = [("cart-1-files", "Cartridge 1, the file list"), ("cart-2-files", "Cartridge 2 as dumped: file C shows NO DATA"),
         ("equipment", "Cartridge 2, file C, repaired: the equipment screen"), ("map", "The same file's Tourian map"),
         ("ingame", "Where it resumes, in Tourian's upper save room")]
KIND_ORDER = ["Energy Tank", "Missiles", "Super Missiles", "Power Bombs", "Reserve Tank"]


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
        def cell(tag, c):
            mark = {"✓": ' class="y"', "✗": ' class="n"'}.get(str(c), "")
            return f"<{tag}{mark}>{html.escape(str(c))}</{tag}>"
        cells = lambda tag, row: "".join(cell(tag, c) for c in row)
        self.raw('<div class="scroll"><table><thead><tr>' + cells("th", head) + "</tr></thead><tbody>"
                 + "".join("<tr>" + cells("td", r) + "</tr>" for r in rows) + "</tbody></table></div>",
                 "\n".join(["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
                           + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]))

    def chips(self, have, missing=(), off=()):
        spans = [f'<span class="chip">{html.escape(n)}{" (switched off)" if n in off else ""}</span>' for n in have]
        spans += [f'<span class="chip off">{html.escape(n)}</span>' for n in missing]
        text = ["- " + n + (" (switched off)" if n in off else "") for n in have]
        text += [f"- ~~{n}~~ (not collected)" for n in missing]
        self.raw("<p>" + "".join(spans) + "</p>", "\n".join(text))

    def fold(self, summary, build):
        start_h, start_m = len(self.html), len(self.md)
        build()
        self.html[start_h:] = [f"<details><summary>{html.escape(summary)}</summary>"
                               + "\n".join(self.html[start_h:]) + "</details>"]
        self.md.insert(start_m, f"**{summary}**\n")


def yes(flag):
    return "✓" if flag else "✗"


def where(item):
    room = ROOMS[item["room"]]
    return AREAS[room["area"]], room["name"]


def station_name(area, index):
    room = T["load_stations"][area][index] if area < 7 and index < 19 else None
    if area == 6:
        return "the space colony (Ceres)"
    name = ROOMS[room]["name"] if room is not None else f"station {index}"
    if area == 0 and index == 0:
        name = "Landing Site (the gunship)"
    return f"{AREAS[area]}, {name.replace(' Station Room', ' Station')}"


def files(save):
    """(label, anchor, slot) for every non-empty file."""
    many = len(save["carts"]) > 1
    out = []
    for n, cart in enumerate(save["carts"], 1):
        for s in cart["slots"]:
            if s["state"] != "empty":
                label = f"Cart {n} file {s['slot']}" if many else f"File {s['slot']}"
                out.append((label, f"cart-{n}-file-{s['slot'].lower()}", s))
    return out


def started(s):
    """A file that has got as far as Zebes with something to show."""
    return bool(s["item_bits"])


def playable(s):
    return s["state"] in ("ok", "damaged")


def collected(s):
    return set(s["item_bits"])


def missing(s):
    return [i for i in ITEMS if i["bit"] not in collected(s)]


def next_step(s):
    if not started(s):
        return "A new game: " + ("still on the space colony." if s["station"]["area"] == 6
                                 else "just landed on Zebes, nothing collected yet.")
    main = ["Kraid", "Phantoon", "Draygon", "Ridley"]
    left = [b for b in main if b not in s["bosses"]]
    if left:
        return f"Still to beat before Tourian opens: {', '.join(left)}."
    if "Mother Brain" not in s["bosses"]:
        return "All four bosses are down and the file sits in Tourian or on the way: only the finale is left."
    return "Mother Brain is beaten."


def figure(picture, caption):
    src, width, height = picture
    return (f'<figure style="width:min({width * 2}px,100%)"><img src="{src}" width="{width * 2}" height="{height * 2}" '
            f'alt="{html.escape(caption)}"><figcaption>{html.escape(caption)}</figcaption></figure>')


def share(pair):
    seen, total = pair
    return f"{seen} / {total} ({seen * 100 // total}%)"


def explored_total(s):
    pairs = [mapview.explored(a, s["map"][a]) for a in MAPPED]
    return tuple(map(sum, zip(*pairs)))


def maps(doc, s):
    areas = [a for a in MAPPED if mapview.explored(a, s["map"][a])[0]]
    if not areas:
        doc.para("No map squares are recorded.")
        return
    doc.raw('<div class="maps">' + "".join(
        figure(mapview.draw(a, s["map"][a], collected(s)),
               f"{AREAS[a]}: {share(mapview.explored(a, s['map'][a]))} squares visited") for a in areas)
        + "</div>", "The maps are in the web version.")


def the_files(doc, save):
    doc.heading(2, "The files", "files")
    everyone = [(f"Cart {n} file {s['slot']}" if len(save["carts"]) > 1 else f"File {s['slot']}", s)
                for n, c in enumerate(save["carts"], 1) for s in c["slots"]]
    rows = []
    for label, s in everyone:
        if s["state"] == "empty":
            rows.append([label, "empty", "", "", "", "", "", ""])
            continue
        rows.append([label + (" (damaged)" if s["state"] == "damaged" else ""), s["time"]["text"],
                     f"{s['percent']}%", s["energy"]["maximum"],
                     " / ".join(str(v["maximum"]) for v in s["ammo"].values()),
                     share(explored_total(s)), sum(b != "Ridley on the space colony" for b in s["bosses"]),
                     station_name(s["station"]["area"], s["station"]["index"])])
    doc.table(["File", "Clock", "Items", "Energy", "Missiles / Supers / Power Bombs", "Map visited",
               "Bosses on Zebes", "Resumes at"], rows)


def compare(doc, save):
    every = [(label, s) for label, _, s in files(save) if started(s)]
    if len(every) < 2:
        return
    doc.heading(2, "Side by side", "compare")
    full = [(label, s) for label, s in every if s["percent"] == 100]
    if full:
        clocks = " and ".join(f"{label.lower()} at {s['time']['text'][:-3]}" for label, s in full)
        doc.para(f"All 100 items are held by {clocks}. The game has three endings, set by the clock: under 3 hours, "
                 "3 to 10, and 10 or more. A file finished soon after such a save would get the first.")
    doc.heading(3, "Items by area")
    in_area = lambda a: [i for i in ITEMS if ROOMS[i["room"]]["area"] == a]
    doc.table(["Area", "In the game"] + [l for l, _ in every],
              [[AREAS[a], len(in_area(a))] + [sum(i["bit"] in collected(s) for i in in_area(a)) for _, s in every]
               for a in MAPPED if in_area(a)] + [["Total", len(ITEMS)] + [len(s["item_bits"]) for _, s in every]])
    doc.heading(3, "Expansions")
    of = lambda kind, s=None: sum(i["kind"] == kind and (s is None or i["bit"] in collected(s)) for i in ITEMS)
    doc.table(["Kind", "In the game"] + [l for l, _ in every],
              [[k, of(k)] + [of(k, s) for _, s in every] for k in KIND_ORDER])
    doc.heading(3, "Bosses")
    doc.table(["Boss"] + [l for l, _ in every],
              [[name] + [yes(name in s["bosses"]) for _, s in every] for name, _, _ in BOSSES])
    doc.heading(3, "Map visited")
    doc.table(["Area"] + [l for l, _ in every],
              [[AREAS[a]] + [share(mapview.explored(a, s["map"][a])) for _, s in every] for a in MAPPED])
    doc.heading(3, "Doors opened for good")
    colours = ["grey", "red", "green", "yellow", "eye"]
    by = {c: {d["bit"] for d in T["doors"] if d["colour"] == c} for c in colours}
    doc.table(["Door", "In the game"] + [l for l, _ in every],
              [[c.capitalize(), len(by[c])] + [len(by[c] & set(s["door_bits"])) for _, s in every] for c in colours])


def one_file(doc, label, anchor, s, known_damage):
    doc.heading(2, label + (", recovered" if s["state"] == "damaged" else ""), anchor)
    if s["state"] == "damaged":
        doc.para(f"This file fails its checksum: the game computes {s['checksum']} and the cartridge stores "
                 f"{s['stored_checksum']}, so it shows NO DATA and clears it. Everything below is read from the file as "
                 "it stands, and may be wrong wherever the damage is." if not known_damage else
                 f"This file fails its checksum: the game computes {s['checksum']} and the cartridge stores "
                 f"{s['stored_checksum']}, so it shows NO DATA and clears it. The difference is a single bit, in "
                 "a part of the file the game never writes. See the damaged file, further down.")
    t = s["time"]
    doc.para(f"{t['hours']} h {t['minutes']:02} min {t['seconds']:02} s on the clock, {s['percent']}% of items, "
             f"resumes at {station_name(s['station']['area'], s['station']['index'])}. {next_step(s)}")
    if not started(s):
        return
    have = s["items"] + s["beams"]
    doc.heading(3, "Equipment")
    doc.chips(have, [n for _, n in ITEM_BITS + BEAM_BITS if n not in have], s["switched_off"])
    ammo = s["ammo"]
    rows = [["Energy", s["energy"]["current"], s["energy"]["maximum"], 1499]]
    rows += [[k, ammo[k]["current"], ammo[k]["maximum"], top]
             for k, top in (("Missiles", 230), ("Super Missiles", 50), ("Power Bombs", 50))]
    rows += [["Reserve energy", s["reserve"]["current"], s["reserve"]["maximum"], 400]]
    doc.table(["Supply", "Held", "Capacity", "Most possible"], rows)
    doc.para(f"Reserve tanks are set to {s['reserve']['mode']}." if s["reserve"]["maximum"] else "No reserve tanks.")

    doc.heading(3, "Still to collect")
    left = missing(s)
    if not left:
        doc.para("Nothing: all 100 items are collected.")
    else:
        rows = sorted([*where(i), i["kind"], i["form"]] for i in left)
        summary = f"{len(left)} items left, with the room and how each is hidden"
        doc.fold(summary, lambda: doc.table(["Area", "Room", "Item", "How it sits"], rows))

    doc.heading(3, "Maps")
    doc.para("The pause-menu map for each area visited. Full colour: visited. Faded: never visited. "
             "Yellow squares are items still to collect, white dots items collected.")
    maps(doc, s)

    doc.heading(3, "World changes")
    done = [EVENTS[e] for e in s["events"] if e < len(EVENTS)]
    doc.raw("<ul>" + "".join(f"<li>{html.escape(e)}</li>" for e in done) + "</ul>", "\n".join("- " + e for e in done))
    used = [station_name(a, i) for a in MAPPED for i in s["save_stations_used"][a]
            if i < 8 and not (a == 0 and i == 0)]
    mapped = [AREAS[a] for a in MAPPED if s["map_stations"][a]]
    doc.table(["Item", "Value"], [
        ["Save stations used", "; ".join(used) or "none"],
        ["Map stations downloaded", ", ".join(mapped) or "none"],
        ["Doors opened for good", f"{len(s['door_bits'])} flags set"],
    ])


def controls(doc, save):
    doc.heading(2, "Controls and options", "options")
    every = [(label, s) for label, _, s in files(save)]
    default = {"Shot": "X", "Jump": "A", "Dash": "B", "Item cancel": "Y", "Item select": "Select",
               "Aim down": "L", "Aim up": "R"}
    doc.table(["Action", "New game"] + [l for l, _ in every],
              [[a, default[a]] + [s["buttons"][a] for _, s in every] for a in default]
              + [[o, "off"] + ["on" if s["options"][o] else "off" for _, s in every] for o in every[0][1]["options"]])
    layouts = {tuple(s["buttons"].values()) for _, s in every}
    if len(layouts) == 1 and layouts != {tuple(default.values())} and len(save["carts"]) > 1:
        doc.para("Every file on both cartridges uses the same layout, and it is not the one a new game starts "
                 "with: jump on B, dash on A, shot on Y. That suggests one player's habit across both, though "
                 "the save cannot say who.")


def damaged(doc):
    doc.heading(2, "The damaged file", "damaged")
    doc.para("On cartridge 2, file C's words add up to 6784 while the four stored copies of the checksum and its "
             "inverse all say 6384. The gap is exactly 0x400: one bit, somewhere in the file, has turned on.")
    doc.para("The last 953 bytes of a file are copied to the cartridge but never written by the game, and are zero "
             "in the other five files. In this one a single byte there is not: offset 0x3C1 of the file holds 0x04, "
             "which is that same bit.")
    doc.para("Turning it off on a copy makes the checksum pass, and the game then lists the file at 01:52 with 89 "
             "energy and loads it in Tourian with the equipment decoded here. No game data was hit. The cartridge "
             "itself has not been altered. Worth knowing: starting the unrepaired cartridge is enough for the game "
             "to overwrite that file, so the dump is the copy to keep.")


def every_item(doc, save):
    doc.heading(2, "All 100 items", "items")
    every = [(label, s) for label, _, s in files(save) if started(s)]
    rows = [[*where(i), i["kind"], i["form"]] + [yes(i["bit"] in collected(s)) for _, s in every] for i in ITEMS]
    rows.sort(key=lambda r: (AREAS.index(r[0]), r[1]))
    doc.fold("Every item in the game, and which files have it",
             lambda: doc.table(["Area", "Room", "Item", "How it sits"] + [l for l, _ in every], rows))


def from_rom(doc):
    doc.heading(2, "From the ROM", "rom")
    doc.para("What the cartridge's program data holds, read by tables.py.")
    h = T["header"]
    doc.table(["Header field", "Value"], [
        ["Title", h["title"]], ["Size", f"{h['bytes'] // 131072} Mbit ({h['bytes']:,} bytes)"],
        ["Mapping", f"0x{h['map_mode']:02X} (LoROM, FastROM)"], ["Battery RAM", f"{h['save_kib']} KiB"],
        ["Region code", f"{h['region']} (Japan; the same ROM was sold in the USA)"], ["Version", f"1.{h['version']}"],
        ["Checksum", f"{h['checksum']:04X} stored, {h['checksum_computed']:04X} computed"]])
    count = lambda rows, key, a: sum(ROOMS[r["room"]]["area"] == a for r in rows) if key else 0
    doc.table(["Area", "Rooms", "Screens in rooms", "Map squares", "Items", "Doors with a lock", "Save stations"], [
        [AREAS[a], sum(r["area"] == a for r in ROOMS), sum(r["w"] * r["h"] for r in ROOMS if r["area"] == a),
         len(mapview.squares(a)) if a in MAPPED else "-", count(ITEMS, True, a), count(T["doors"], True, a),
         sum(s["area"] == a for s in T["save_stations"])] for a in range(7)])
    kinds = sorted({i["kind"] for i in ITEMS}, key=lambda k: (-sum(i["kind"] == k for i in ITEMS), k))
    doc.table(["Item", "Total", "In the open", "In a Chozo orb", "Hidden in a block"],
              [[k, sum(i["kind"] == k for i in ITEMS)]
               + [sum(i["kind"] == k and i["form"] == f for i in ITEMS)
                  for f in ("in the open", "in a Chozo orb", "hidden in a block")] for k in kinds])
    doc.heading(3, "Every area in full", "maps")
    doc.para("The game's maps with every square shown as visited and every item marked as still to collect.")
    doc.raw('<div class="maps">' + "".join(figure(mapview.draw(a), AREAS[a]) for a in MAPPED) + "</div>",
            "The maps are in the web version.")


def build(save, appendix, screens=True):
    every = files(save)
    best = max((f for f in every), key=lambda f: (f[2]["percent"], f[2]["state"] == "ok"))
    main = best[2]
    doc = Doc()
    stats = [("Game finished", "yes" if any(c["completed"] for c in save["carts"]) else "not yet"),
             ("Best items", f"{main['percent']}%"), ("Clock at that save", main["time"]["text"]),
             ("Energy", main["energy"]["maximum"]), ("Missiles", main["ammo"]["Missiles"]["maximum"]),
             ("Files", len(every)), ("Cartridges", len(save["carts"]))]
    doc.raw('<header><p class="kicker">Cartridge save report · Super Nintendo</p><h1>Super Metroid</h1>'
            "<dl>" + "".join(f"<div><dt>{k}</dt><dd>{html.escape(str(v))}</dd></div>" for k, v in stats)
            + f'</dl><p class="kicker">Items, clock, energy and missiles are {best[0].lower()}</p></header>',
            "# Super Metroid\n\n" + " · ".join(f"**{k}:** {v}" for k, v in stats)
            + f"\n\nItems, clock, energy and missiles are {best[0].lower()}.")
    if appendix:
        doc.raw('<p>Have a save of your own? <a href="tool/">Build a report from it</a>.</p>',
                "Have a save of your own? [Build a report from it](tool/index.html).")
    shots = [(n, c) for n, c in SHOTS if screens and (HERE / f"screens/{n}.png").exists()]
    if shots:
        doc.heading(2, "From the game")
        doc.raw('<div class="screens">' + "".join(
            f'<figure><img src="screens/{n}.png" width="512" height="448" alt="{html.escape(c)}">'
            f"<figcaption>{html.escape(c)}</figcaption></figure>" for n, c in shots) + "</div>"
            '<p><small>Game artwork © Nintendo.</small></p>',
            "\n\n".join(f"![{c}](screens/{n}.png)" for n, c in shots) + "\n\nGame artwork © Nintendo.")
    the_files(doc, save)
    done = [n for n, c in enumerate(save["carts"], 1) if c["completed"]]
    if done:
        which = ("Both cartridges carry" if len(done) == 2 else "This cartridge carries")
        doc.para(f"{which} the mark the game writes when it has been finished. It belongs to the cartridge, not "
                 "to a file, and survives files being cleared, so which run finished it is not recorded. "
                 "Neither is the finishing time: a file keeps only its last visit to a save station.")
    compare(doc, save)
    for label, anchor, s in every:
        one_file(doc, label, anchor, s, appendix is not None)
    controls(doc, save)
    if appendix and any(s["state"] == "damaged" for _, _, s in every):
        damaged(doc)
    every_item(doc, save)
    from_rom(doc)
    if appendix and (HERE / "data/coverage.json").exists():
        c = json.loads((HERE / "data/coverage.json").read_text())
        doc.heading(2, "Every byte", "bytes")
        doc.para("Each save is 8,192 bytes. This accounts for every one that is neither 0x00 nor 0xFF.")
        names = list(c["carts"])
        doc.table(["Kind"] + names, [[label] + [f"{c['carts'][n]['totals'][k]:,}" for n in names]
                                     for k, label in c["kinds"].items()])
        for n in names:
            doc.fold(f"{n}: region by region", lambda: doc.table(
                ["Offset", "Region", "Kind", "Bytes"],
                [[f"0x{r['offset']:04X}", r["name"], c["kinds"][r["kind"]], f"{r['bytes']:,}"]
                 for r in c["carts"][n]["regions"]]))
        doc.para("The space after the three files is never touched by the game. On cartridge 1 it holds a "
                 "countdown, each 16-bit word one less than the one before, with a single word out of step: "
                 "something once filled the chip, possibly a test. Cartridge 2 has runs of 00 and FF, as "
                 "battery RAM does when nothing has written to it.")
        doc.para("One flag is not explained: door number 27 is set in several files, but no door in the room "
                 "data carries that number.")
    doc.heading(2, "Save files", "save")
    rows = []
    for c in save["carts"]:
        rows += [[c["source"], "SHA-256", c["sha256"]],
                 [c["source"], "Completion mark", "present" if c["completed"] else "absent"],
                 [c["source"], "Last file chosen", c["selected"] or "not recorded"]]
        rows += [[c["source"], f"File {s['slot']} checksum",
                  "empty" if s["state"] == "empty" else
                  f"{s['checksum']}, {s['copies_ok']} of 2 stored copies agree"] for s in c["slots"]]
    doc.table(["Cartridge", "Item", "Value"], rows)
    if appendix:
        import markdown
        doc.heading(2, "Appendix: files and methodology", "appendix")
        shifted = re.sub(r"^(#+) ", r"#\1 ", appendix, flags=re.M)
        doc.raw(markdown.markdown(shifted, extensions=["tables", "fenced_code"]), shifted)
    page = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Super Metroid</title><style>{CSS}</style></head><body>"
            + "\n".join(doc.html) + "</body></html>\n")
    return "\n".join(doc.md), page


def main():
    save = json.loads((HERE / "data/save.json").read_text())
    md, page = build(save, (HERE / "METHODOLOGY.md").read_text())
    (HERE / "report.md").write_text(md)
    (HERE / "index.html").write_text(page)
    print("wrote report.md and index.html")


if __name__ == "__main__":
    main()
