#!/usr/bin/env python3
# /// script
# dependencies = ["markdown"]
# ///
"""Turn data/save.json (and data/compare.json) into report.md and index.html.

Usage: uv run render.py
"""
import html, json, re
from pathlib import Path

from style import CSS

HERE = Path(__file__).parent
DUNGEON_PREFIX = {"Ganon's Tower": "Ganons Tower"}
# things handed over by people or found in the open, which the save shows through what Link holds
GIFTS = [("Link's uncle", "sword and shield", lambda f: f["level"][0x359] >= 1),
         ("Sahasrahla", "Pegasus Boots", lambda f: f["level"][0x355] >= 1),
         ("Sick kid", "bug-catching net", lambda f: f["level"][0x34D] >= 1),
         ("Library", "Book of Mudora", lambda f: f["level"][0x34E] >= 1),
         ("Potion shop", "magic powder, once the mushroom is delivered", lambda f: f["level"][0x344] >= 2),
         ("King Zora", "flippers", lambda f: f["level"][0x356] >= 1),
         ("Old man", "magic mirror", lambda f: f["level"][0x353] >= 2),
         ("Catfish", "Quake", lambda f: f["level"][0x349] >= 1),
         ("Ether tablet", "Ether", lambda f: f["level"][0x348] >= 1),
         ("Bombos tablet", "Bombos", lambda f: f["level"][0x347] >= 1),
         ("Magic bat", "half magic use", lambda f: f["magic_use"] != "normal"),
         ("Swordsmiths", "tempered sword", lambda f: f["level"][0x359] >= 3),
         ("Pyramid fairy", "golden sword", lambda f: f["level"][0x359] >= 4),
         ("Pyramid fairy", "silver arrows", lambda f: f["level"][0x340] >= 3)]
CAPTIONS = [("snes-files", "The file select screen"), ("snes-outside", "Outside Link's house"),
            ("snes-items", "The item screen"), ("snes-map", "The overworld map"),
            ("snes-menu", "Where the file can resume")]
PAIRS = [("title", "Title screen"), ("menu", "Choosing where to start"), ("house", "Link's house"),
         ("outside", "Stepping outside"), ("items", "The item screen")]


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

    def chips(self, have, missing=()):
        self.raw("<p>" + "".join(f'<span class="chip">{html.escape(n)}</span>' for n in have)
                 + "".join(f'<span class="chip off">{html.escape(n)}</span>' for n in missing) + "</p>",
                 "- Has: " + ", ".join(have) + ("\n- Missing: " + ", ".join(missing) if missing else ""))

    def figures(self, pictures, cls="screens"):
        self.raw(f'<div class="{cls}">' + "".join(
            f'<figure><img src="screens/{n}.png" alt="{html.escape(c)}">'
            f"<figcaption>{html.escape(c)}</figcaption></figure>" for n, c in pictures) + "</div>",
            "\n\n".join(f"![{c}](screens/{n}.png)" for n, c in pictures))


def yes(value):
    return "yes" if value else "no"


def facts(f):
    """Counts used in several places."""
    f["level"] = {int(k, 16): v for k, v in f["item_bytes"].items()}
    done = [x for x in f["locations"] if x["done"]]
    chests = [x for x in f["locations"] if x["kind"].endswith("chest")]
    return {"pieces": sum(x["item"] == "Piece of Heart" for x in done),
            "bosses": sum(x["kind"] == "boss" for x in done),
            "chests": sum(x["done"] for x in chests), "chest_total": len(chests),
            "rooms": sum(1 for v in f["rooms"].values() if v & 0xF)}


def room_grid(f, names):
    cell, gap = 30, 3
    rows = max(int(i) for i in f["rooms"]) // 16 + 1 if f["rooms"] else 1
    rows = max(rows, 19)
    parts = [f'<svg viewBox="0 0 {16 * cell} {rows * cell}" role="img" aria-label="Indoor rooms visited">']
    for room in range(rows * 16):
        x, y = room % 16 * cell, room // 16 * cell
        value = f["rooms"].get(str(room), 0)
        title = html.escape(f"Room {room}" + (f": {names[str(room)]}" if str(room) in names else ""))
        parts.append(f"<g><title>{title}</title>"
                     f'<rect x="{x + gap / 2}" y="{y + gap / 2}" width="{cell - gap}" height="{cell - gap}" '
                     'fill="none" stroke="var(--line)"/>')
        half = (cell - gap) / 2
        for bit, dx, dy in ((8, 0, 0), (4, 1, 0), (2, 0, 1), (1, 1, 1)):     # north-west, north-east, south
            if value & bit:
                parts.append(f'<rect x="{x + gap / 2 + dx * half}" y="{y + gap / 2 + dy * half}" '
                             f'width="{half}" height="{half}" fill="var(--gold)"/>')
        parts.append("</g>")
    return '<div class="grid">' + "".join(parts) + "</svg></div>"


def file_section(doc, f, tables, items_table):
    n = facts(f)
    doc.heading(2, f"File {f['slot']}: {f['name']}", "file" if f["release"] == "SNES" else f"file-gba-{f['slot']}")
    rows = [["Hearts", f"{f['hearts']} of 20 (health {f['health']:g})"],
            ["Rupees", f"{f['rupees']} of 999"], ["Bombs / arrows", f"{f['bombs']} / {f['arrows']}"],
            ["Magic use", f["magic_use"]],
            ["Pendants", ", ".join(f["pendants"]) or "none"],
            ["Crystals", f"{len(f['crystals'])} of 7" + (": " + ", ".join(f["crystals"]) if f["crystals"] else "")]]
    if "progress" in f:
        rows += [["Story", f["progress_text"]], ["The map says to", f["objective"]],
                 ["Saved in", "the Dark World" if f["dark_world"] else "the Light World"],
                 ["Game finished", "not yet" if f["finished_count"] is None else "yes"]]
    doc.table(["Item", "State"], rows)

    doc.heading(3, "Inventory")
    owned = [v for k, v in f["items"].items() if v] + [f"Bottle: {b}" for b in f["bottles"] if b != "none"]
    missing = [name for _, (name, _) in items_table.items() if not f["items"].get(name)]
    missing += ["Bottle"] * f["bottles"].count("none")
    doc.chips(owned, missing)

    if "deaths" in f:
        worst = max(f["deaths"], key=f["deaths"].get)
        doc.heading(3, "Where it was hardest")
        doc.para("The game keeps a running count of deaths and save-and-quits. When a dungeon is finished it writes "
                 "the count against that dungeon and starts again (Castle Tower writes it without starting again). "
                 f"The stretch that ended at the {worst} counted {f['deaths'][worst]}, more than any other. "
                 f"{f['deaths_current']} more have built up since the last one.")

    doc.heading(3, "Dungeons")
    rows = []
    for d in f["dungeons"]:
        prefix = DUNGEON_PREFIX.get(d["name"], d["name"]) + " - "
        here = [x for x in f["locations"] if x["name"].startswith(prefix)]
        chests = [x for x in here if x["kind"].endswith("chest")]
        boss = [x for x in here if x["kind"] == "boss"]
        rows.append([d["name"], yes(d["map"]), yes(d["compass"]), yes(d["big_key"]),
                     f"{sum(x['done'] for x in chests)} / {len(chests)}" if chests else "—",
                     ("beaten" if boss[0]["done"] else "not yet") if boss else "—",
                     f["deaths"][d["name"]] if "deaths" in f else "—"])
    doc.table(["Dungeon", "Map", "Compass", "Big key", "Chests opened", "Boss heart", "Deaths and quits"], rows)

    doc.heading(3, f"Pieces of Heart: {n['pieces']} of 24")
    doc.para(f"{n['pieces']} collected makes {n['pieces'] // 4} extra hearts with {n['pieces'] % 4} pieces over.")
    hearts = sorted((x for x in f["locations"] if x["item"] == "Piece of Heart"), key=lambda x: (x["done"], x["name"]))
    doc.table(["Where", "Collected"], [[x["name"], yes(x["done"])] for x in hearts])

    doc.heading(3, f"Chests: {n['chests']} of {n['chest_total']} opened")
    doc.para("Every chest in the game's chest table, with what it holds. Unopened ones first.")
    chests = sorted((x for x in f["locations"] if x["kind"].endswith("chest")), key=lambda x: (x["done"], x["name"]))
    doc.raw(f"<details><summary>All {len(chests)} chests</summary>")
    doc.table(["Chest", "Holds", "Opened"], [[x["name"], x["item"], yes(x["done"])] for x in chests])
    doc.raw("</details>")

    doc.heading(3, f"Indoors: {n['rooms']} rooms entered")
    doc.para("The save keeps four visited bits for every indoor room: dungeons, caves and houses. Each square is "
             "a room number, sixteen to a row, and each filled quarter a quadrant Link has been in. Hover for "
             "the room's name. The game records nothing like this outdoors.")
    doc.raw(room_grid(f, tables["rooms"]), "The room grid is in the web version.")

    doc.heading(3, "Gifts and finds")
    doc.table(["From", "What", "Received"], [[a, b, yes(test(f))] for a, b, test in GIFTS])
    others = [x for x in f["locations"] if x["kind"] in ("item", "overworld") and x["item"] != "Piece of Heart"]
    doc.raw("<details><summary>Other flagged spots</summary>")
    doc.table(["Spot", "Flag set"], [[x["name"], yes(x["done"])] for x in sorted(others, key=lambda x: x["name"])])
    doc.raw("</details>")

    doc.heading(3, "What is left for 100%")
    left = [f"{7 - len(f['crystals'])} of 7 crystals", f"{24 - n['pieces']} Pieces of Heart",
            f"{n['chest_total'] - n['chests']} chests", "Items: " + (", ".join(missing) or "none")]
    if len(f["pendants"]) < 3:
        left.insert(0, f"{3 - len(f['pendants'])} pendants")
    if f.get("finished_count") is None and "progress" in f:
        left.append("Beating Ganon")
    doc.raw("<ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in left) + "</ul>", "\n".join("- " + x for x in left))


def percent(a, b):
    return f"{a * 100 / b:.1f}%"


def comparison(doc, save, compare, cover):
    a, b = save["snes"]["files"][0], save["gba"]["files"][0]
    rom_a, rom_b = compare["roms"]
    doc.heading(2, "SNES against GBA", "snes-vs-gba")
    doc.para("The same game twice: A Link to the Past (SNES, 1991 in Japan, 1992 in the US) and the Game Boy "
             "Advance cartridge A Link to the Past & Four Swords (2002). Everything below was measured from my two "
             "cartridge dumps or seen in an emulator running them, except where marked.")
    stats_same = sum(s["differs"] == 0 for s in compare["stats"])
    art = compare["graphics"]
    doc.table(["", "Finding"], [
        ["ROM size", "1 MiB against 8 MiB (Four Swords shares the GBA cartridge)"],
        ["Bytes in common", f"{compare['verbatim_bytes']:,} of the SNES ROM's {rom_a['bytes']:,} "
                            f"({percent(compare['verbatim_bytes'], rom_a['bytes'])}) appear verbatim in runs of 24 or more"],
        ["Artwork in common", f"{percent(sum(g['found'] for g in art), sum(g['tiles'] for g in art))} of distinct SNES tiles, pixel for pixel"],
        ["Enemy numbers", f"{stats_same} of {len(compare['stats'])} per-sprite tables identical"],
        ["Chests", "the 168-chest table is byte for byte the same"],
        ["Save", "almost the same layout for the world; items reordered; different checksums"],
    ])

    doc.heading(3, "On screen", "compare-screens")
    doc.para("SNES on the left at 256 × 224, GBA on the right at 240 × 160. The GBA shows less of the world at "
             "once: compare the two views of Link's house. Screens show different progress because each comes from "
             "that cartridge's own save.")
    for name, caption in PAIRS:
        doc.figures([(f"snes-{name}", f"SNES: {caption.lower()}"), (f"gba-{name}", f"GBA: {caption.lower()}")], "pair")
    doc.table(["Difference seen", "SNES", "GBA"], [
        ["Starting places offered", "house, Sanctuary, mountain cave", "saved place, house, Sanctuary"],
        ["Item screen", "crystals or pendants; shovel and flute share one slot", "shovel and flute have a slot each; bottles in a column"],
        ["Item screen button", "Start", "Select"],
        ["Title copyright", "1991,1992", "1991–2002"],
    ])

    doc.heading(3, "My Tom file, running on the GBA", "crossed")
    doc.para("To test the layout, I wrote the SNES file's room flags, overworld flags, items and counters into a "
             "copy of the GBA save, recomputed the checksum and booted the GBA game. It accepted the file and showed "
             "the SNES inventory, rupees, hearts and pendants. The story-progress byte is not one of the parts "
             "moved, so the game still thinks it is at the GBA file's point in the story.")
    doc.figures([("snes-items", "Tom's items on the SNES"), ("crossed-items", "The same items on the GBA")], "pair")

    doc.heading(3, "ROM and code", "compare-code")
    doc.table(["", "SNES", "GBA"], [
        ["Header title", rom_a["title"], rom_b["title"].replace("\0", " ").strip()],
        ["Bytes", f"{rom_a['bytes']:,}", f"{rom_b['bytes']:,}"],
        ["SHA-256", rom_a["sha256"][:16] + "…", rom_b["sha256"][:16] + "…"],
        ["Processor", "WDC 65C816 (from the console, not measured)", "ARM7TDMI (from the console, not measured)"],
    ])
    doc.para("The two processors cannot share machine code, so whatever matches between the ROMs is data. By "
             "32 KiB bank of the SNES ROM, the banks with the most verbatim matches are these. What each bank "
             "holds comes from the jpdasm disassembly of the Japanese release.")
    roles = {24: "uncompressed graphics", 13: "Link's pose tables", 9: "items, projectiles and effects",
             27: "dungeon music and more", 10: "room data", 4: "overworld block data", 8: "items and effects",
             0: "start-up and core routines' tables", 5: "enemy code and tables", 2: "game modes"}
    top = sorted(range(32), key=lambda i: -compare["banks"][i])[:6]
    doc.table(["SNES bank", "Mostly", "Found in the GBA ROM"],
              [[f"{i:02X}", roles.get(i, "mixed"), percent(compare["banks"][i], 0x8000)] for i in top])

    doc.heading(3, "Graphics", "compare-graphics")
    doc.para("The SNES stores most sheets compressed, three bits a pixel. I decompressed them, converted each 8 × 8 "
             "tile to the GBA's four-bit format and looked for it in the GBA ROM, both as stored and after unpacking "
             "every block that decompresses with the GBA BIOS's LZ77. Blank tiles are not counted.")
    doc.table(["Art", "Distinct SNES tiles", "Found on GBA", "Share"],
              [[g["name"], f"{g['tiles']:,}", f"{g['found']:,}", percent(g["found"], g["tiles"])] for g in art])
    doc.para("Every tile of Link is there. The tiles not found may have been redrawn, recoloured in a way that "
             "changes pixel values, or stored in a form I did not unpack.")

    doc.heading(3, "Numbers that drive play", "compare-data")
    doc.table(["SNES table", "Bytes", "On the GBA"],
              [[s["name"], s["bytes"], "identical" if s["differs"] == 0 else
                f"differs in {s['differs']} of {s['bytes']}" if s["differs"] else "not found"] for s in compare["stats"]])

    doc.heading(3, "World data", "compare-world")
    doc.table(["SNES table", "Bytes", "On the GBA"],
              [[t["name"], f"{t['bytes']:,}", "identical" if t["whole"] else
                "not found" if not t["pieces_found"] else f"{t['pieces_found']} of {t['pieces']} 16-byte pieces found"]
               for t in compare["tables"]])
    rs, ow, rl = compare["room_sprites"], compare["overworld_sprites"], compare["room_layouts"]
    doc.table(["SNES lists", "Count", "Identical on the GBA"], [
        ["Enemies placed in each indoor room", rs["lists"], rs["found"]],
        ["Enemies placed in each overworld area", ow["lists"], ow["found"]],
        ["Room layouts (walls, floors, objects)", rl["rooms"], rl["found"]],
    ])
    doc.para("So enemy placement is mostly carried over unchanged, while the rooms themselves and the block "
             "definitions are stored differently on the GBA. That says nothing about whether the rooms look "
             "different, only that their bytes are not the SNES ones.")

    doc.heading(3, "Text, sound and extras", "compare-other")
    doc.table(["", "What I could establish"], [
        ["Text", "Neither ROM holds it as plain ASCII; I did not decode the GBA script, so wording is compared only "
                 "on the screens above (the menu says “Start From the Sanctuary” where the SNES says “Start From Sanctuary”)"],
        ["Sound", "No SNES sound samples turn up in the GBA ROM. A few kilobytes of the dungeon music bank do, "
                  "verbatim. I did not decode either sound engine."],
        ["Four Swords", "On the GBA cartridge only. Its saved record on my cartridge is 16 bytes and holds the "
                        "default name. It needs a link cable to play, so I did not run it."],
        ["Added for the GBA (general knowledge, not measured)", "the Palace of the Four Sword, new voice clips for "
         "Link and rewards tied to Four Swords"],
    ])

    doc.heading(3, "The save formats", "compare-save")
    doc.table(["", "SNES", "GBA"], [
        ["Storage", "8 KiB battery-backed SRAM", "8 KiB EEPROM; the dump has every 8 bytes reversed"],
        ["Files", "3, of 0x500 bytes", "3, of 0x500 bytes"],
        ["Second copy", "each file mirrored at +0xF00", "the whole 4 KiB repeated"],
        ["Checksum", "the file's 640 words add up to 0x5A5A", "one per block: a length-mixed sum of the block and its tag, stored with its negation"],
        ["Name", "up to 6 characters in the game's own tile codes, inside the file", "ASCII, in a separate header block with text speed and backlight"],
        ["Room flags (0x000)", "two bytes a room", "same offsets, same bits"],
        ["Overworld flags (0x280)", "one byte an area", "same offsets"],
        ["Items", "by item number, from 0x340", "in item-screen order, from 0x320; shovel separate from flute"],
        ["Rupees, hearts, keys", "from 0x360", "the same order, 0x20 bytes earlier"],
        ["Resume point", "house, Sanctuary or cave", "also saves where Link stood"],
    ])

    doc.heading(3, "My two saves side by side", "compare-mine")
    na, nb = facts(a), facts(b)
    doc.table(["", "SNES", "GBA"], [
        ["Name", a["name"], b["name"]], ["Hearts", a["hearts"], b["hearts"]],
        ["Pieces of Heart", na["pieces"], nb["pieces"]], ["Bosses beaten", na["bosses"], nb["bosses"]],
        ["Pendants", len(a["pendants"]), len(b["pendants"])], ["Crystals", len(a["crystals"]), len(b["crystals"])],
        ["Chests opened", na["chests"], nb["chests"]], ["Rooms entered", na["rooms"], nb["rooms"]],
        ["Rupees", a["rupees"], b["rupees"]], ["Sword", a["items"]["Sword"], b["items"]["Sword"]],
    ])
    mine = {x["name"] for x in a["locations"] if x["done"]}
    theirs = {x["name"] for x in b["locations"] if x["done"]}
    doc.para(f"Of the flagged locations, {len(mine & theirs)} are done in both files, {len(mine - theirs)} only on "
             f"the SNES and {len(theirs - mine)} only on the GBA.")
    doc.raw("<details><summary>Done on the GBA but not on the SNES</summary>")
    doc.table(["Location"], [[x] for x in sorted(theirs - mine)] or [["none"]])
    doc.raw("</details>")


def build(save, compare, tables, appendix, screens=True, cover=None):
    """save: {"snes": ..., "gba": ...} for the full report, or one decoded save from the upload tool."""
    import decode
    full = "snes" in save
    main = save["snes"] if full else save
    doc = Doc()
    f = main["files"][0]
    n = facts(f)
    stats = [("Hearts", f"{f['hearts']} of 20"), ("Pendants", f"{len(f['pendants'])} of 3"),
             ("Crystals", f"{len(f['crystals'])} of 7"), ("Pieces of Heart", f"{n['pieces']} of 24"),
             ("Chests", f"{n['chests']} of {n['chest_total']}"), ("Rooms entered", n["rooms"]),
             ("Rupees", f["rupees"])]
    doc.raw(f'<header><p class="kicker">{main["release"]} cartridge save report</p>'
            "<h1>Zelda: A Link to the Past</h1><dl>"
            + "".join(f"<div><dt>{k}</dt><dd>{html.escape(str(v))}</dd></div>" for k, v in stats)
            + f'</dl><p class="kicker">Figures above are file {f["slot"]}, {html.escape(f["name"])}</p></header>',
            "# Zelda: A Link to the Past\n\n" + " · ".join(f"**{k}:** {v}" for k, v in stats))
    if full:
        doc.raw('<p><a href="#snes-vs-gba">Jump to the SNES against GBA comparison</a>. Have a save of your own, '
                'from either release? <a href="tool/">Build a report from it</a>.</p>',
                "[SNES against GBA](#snes-against-gba) · [Build a report from your own save](tool/index.html)")
    if screens:
        doc.heading(2, "From the game")
        doc.figures(CAPTIONS)
        doc.raw('<p class="kicker">Game artwork © Nintendo</p>', "Game artwork © Nintendo.")
    for item in main["files"]:
        file_section(doc, item, tables, decode.ITEMS)
    if compare:
        comparison(doc, save, compare, cover)
    if cover:
        doc.heading(2, "Every byte", "bytes")
        for release in ("SNES", "GBA"):
            c = cover[release]
            total = sum(c["totals"].values())
            doc.heading(3, f"{release}: {total:,} bytes that are neither 0x00 nor 0xFF")
            doc.table(["Kind", "Bytes", "Share"], [[cover["kinds"][k], f"{v:,}", percent(v, total)]
                                                   for k, v in c["totals"].items()])
            doc.raw("<details><summary>By region</summary>")
            doc.table(["Region", "Kind", "Bytes"], [[r["name"], cover["kinds"][r["kind"]], f"{r['bytes']:,}"]
                                                    for r in c["regions"]])
            doc.raw("</details>")
    doc.heading(2, "Save files", "save")
    for s in ([save["snes"], save["gba"]] if full else [save]):
        doc.table(["Item", "Value"], [["Release", s["release"]], ["File", s["source"]], ["SHA-256", s["sha256"]],
                                      ["Checksums", f"{sum(c['ok'] for c in s['checks'])} of {len(s['checks'])} pass"]])
    if full:
        doc.para("Both cartridges hold two more files that are not mine. They were blanked in the published copies "
                 "of the saves and are not reported, so the hashes are of those copies.")
    if appendix:
        import markdown
        doc.heading(2, "Appendix: files and methodology", "appendix")
        shifted = re.sub(r"^(#+) ", r"#\1 ", appendix, flags=re.M)
        doc.raw(markdown.markdown(shifted, extensions=["tables", "fenced_code"]), shifted)
    page = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Zelda: A Link to the Past</title><style>{CSS}</style></head><body>"
            + "\n".join(doc.html) + "</body></html>\n")
    return "\n".join(doc.md), page


def main():
    read = lambda name: json.loads((HERE / f"data/{name}.json").read_text())
    md, page = build(read("save"), read("compare"), read("tables"), (HERE / "METHODOLOGY.md").read_text(),
                     cover=read("coverage"))
    (HERE / "report.md").write_text(md)
    (HERE / "index.html").write_text(page)
    print("wrote report.md and index.html")


if __name__ == "__main__":
    main()
