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
TITLE = "Tetris DX"
CSS = """
:root{--bg:#eef0f7;--card:#fff;--ink:#1d2033;--mute:#66698a;--line:#d5d8ea;--accent:#2a2fb8;--gold:#b0247f;--well:#ffef9e}
@media (prefers-color-scheme:dark){:root{--bg:#11121c;--card:#1a1c2b;--ink:#e4e5f2;--mute:#9497b4;--line:#31344c;--accent:#8f96ff;--gold:#ff7ac6;--well:#26283a}}
*{box-sizing:border-box}
body{margin:0 auto;max-width:1080px;padding:24px;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,sans-serif}
h1,h2,h3{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;line-height:1.2}
h1{font-size:2.8rem;margin:.1em 0}
h2{font-size:1.8rem;margin:2.2em 0 .6em;border-bottom:3px double var(--accent);padding-bottom:.2em}
h3{font-size:1.2rem;margin:1.8em 0 .4em;color:var(--gold)}
a{color:var(--accent)}
header{background:var(--card);border:1px solid var(--line);border-top:6px solid var(--accent);border-radius:8px;padding:28px}
.kicker{margin:0;text-transform:uppercase;letter-spacing:.18em;font-size:.75rem;color:var(--mute)}
dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:20px 0 0}
dl div{border-left:3px solid var(--gold);padding-left:10px}
dt{font-size:.72rem;text-transform:uppercase;letter-spacing:.1em;color:var(--mute)}
dd{margin:0;font-size:1.5rem;font-variant-numeric:tabular-nums}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;background:var(--card);margin:.6em 0;font-size:.9rem}
th,td{border:1px solid var(--line);padding:5px 9px;text-align:left;vertical-align:top}
thead th{font-size:.75rem;text-transform:uppercase;letter-spacing:.06em;color:var(--mute)}
.screens{display:flex;flex-wrap:wrap;justify-content:center;align-items:flex-start;gap:18px}
.screens figure{margin:0;width:min(400px,100%)}
.screens img{display:block;width:100%;height:auto;image-rendering:pixelated;border:1px solid var(--line);border-radius:6px}
figcaption{font-size:.85rem;color:var(--mute);margin-top:4px}
.board{display:block;margin:12px auto;width:min(240px,100%);height:auto;border:6px solid var(--accent);border-radius:4px;background:var(--well)}
details{margin:.6em 0}summary{cursor:pointer;color:var(--accent);font-weight:600}
pre{background:var(--card);border:1px solid var(--line);padding:10px;overflow-x:auto;font-size:.8rem}
code{font-size:.9em;overflow-wrap:anywhere}
"""
COLOURS = {"I": "#ff7b31", "T": "#3fd63f", "Z": "#ffa508", "S": "#e400e4", "J": "#00c4e0", "L": "#e81010", "O": "#c9b800"}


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


def plural(n, word):
    return f"{n:,} {word}{'' if n == 1 else 's'}"


def board_svg(rows):
    cells = "".join(f'<rect x="{x}" y="{y}" width=".92" height=".92" rx=".12" fill="{COLOURS[c]}"><title>{c}</title></rect>'
                    for y, row in enumerate(rows) for x, c in enumerate(row) if c != ".")
    return f'<svg class="board" viewBox="0 0 10 18" role="img" aria-label="The board as it was left">{cells}</svg>'


def table_label(t):
    return f'{t["mode"]}, level {t["level"]}' + ("" if t["height"] is None else f', height {t["height"]}')


def recorded_scores(save, mode, level=None):
    return [r["score"] for t in save["tables"] if t["mode"] == mode and level in (None, t["level"])
            for r in t["rows"] if r.get("score")]


def last_game_section(doc, save):
    g = save["last_game"]
    if not g:
        return
    finished = g["recorded_in_history"]
    if not g["by_player"]:
        title = "The last game in memory"
    elif finished:
        title = "The last game played"
    else:
        title = "The game that was never finished"
    doc.heading(2, title, "last-game")
    if not g["by_player"]:
        doc.para("No profile is marked against this game, which is how the title screen's demonstration games "
                 "look. It is probably a demo and not yours.")
    elif not finished:
        state = ("The game was paused, so the cartridge offers to continue it." if g["resume_checksum_ok"] else
                 "It was not paused, so the game will not offer to continue it. The board is still in memory.")
        doc.para(f"Profile {g['profile']} was {plural(g['lines'], 'line')} into a {g['mode']} game that has no entry "
                 f"in the profile's history, so it never reached the game over screen. {state}")
        best = max(recorded_scores(save, g["mode"], g["level"]), default=0)
        if g["mode"] == "Marathon" and g["score"] > best:
            doc.para(f"Its {g['score']:,} points would have been first in the level {g['level']} records, where the "
                     f"best score saved is {best:,}.")
    doc.table(["Figure", "Value"], [
        ["Mode and starting level", f"{g['mode']}, level {g['level']}" + (f", height {g['height']}" if g["mode"] == "40 Lines" else "")],
        ["Score", f"{g['score']:,}"], ["Lines", g["lines"]], ["Pieces placed", g["pieces"]],
        ["Game clock", f"{g['clock_seconds']} seconds"],
        ["Pieces per minute", round(g["pieces"] * 60 / g["seconds"]) if g["seconds"] else "-"],
        ["Falling piece and next", f"{g['current_piece']}, then {g['next_piece']}"],
    ])
    doc.raw(board_svg(g["board"]), "```\n" + "\n".join(g["board"]) + "\n```")
    doc.heading(3, "Where the points came from")
    pts = g["clear_points_at_start_level"]
    rows = [[f"{k.title()}s", g["clears"][k], f"{pts[k]:,}"] for k in g["clears"] if g["clears"][k]]
    rows.append(["Soft drop", "-", f"{g['soft_drop']:,}"])
    total = sum(pts.values()) + g["soft_drop"]
    rows.append(["Total", "", f"{total:,}"])
    doc.table(["Source", "Times", "Points"], rows)
    if total == g["score"]:
        doc.para("This adds up to the saved score exactly, using the standard Nintendo values of 40, 100, 300 "
                 f"and 1,200 points times one more than the level (level {g['level']}).")
    else:
        doc.para(f"The saved score is {g['score']:,}. The difference comes from lines cleared after the level rose.")
    moments = sorted((t, f"last {k}") for k, t in g["last_clear_ticks"].items() if g["clears"][k])
    moments += [(g["ticks"], "last piece locked")]
    doc.heading(3, "The final moments")
    doc.table(["About", "Event"], [[f"{round(t * 64 / 59.7275)} s", what] for t, what in moments]
              + [[f"{round(g['clock_seconds'])} s", "where the clock stopped"]])
    doc.para("The game keeps time in steps of 64 frames (about 1.07 seconds), and only the latest time for "
             "each kind of clear.")


def profiles_section(doc, save):
    doc.heading(2, "Profiles", "profiles")
    doc.table(["Slot", "Name", "Power", "Total lines", "Games counted"],
              [[p["slot"], p["name"] or "not created", p["power_shown"] if p["checksum_ok"] else "-",
                p["total_lines"] if p["checksum_ok"] else "-",
                ("5 or more" if p["games_counted"] == 5 else p["games_counted"]) if p["checksum_ok"] else "none"]
               for p in save["profiles"]])
    for p in save["profiles"]:
        if not p["history"]:
            continue
        who = p["name"] or f"profile {p['slot']}"
        doc.heading(3, f"{who}: the last {plural(len(p['history']), 'finished game')}")
        doc.table(["Game", "Pieces", "Time", "Pieces per minute", "Singles", "Doubles", "Triples", "Tetrises"],
                  [["most recent" if i == 0 else f"{i} before", g["pieces"], f"{round(g['seconds'])} s",
                    round(g["pieces"] * 60 / g["seconds"]) if g["seconds"] else "-", *g["clears"].values()]
                   for i, g in enumerate(p["history"])])
        h = p["history"]
        total = f"In all: {sum(g['pieces'] for g in h)} pieces in {round(sum(g['seconds'] for g in h))} seconds."
        if any(p["percentages"].values()):
            total += (" The DATA screen's shares of clears are "
                      + ", ".join(f"{k} {v}%" for k, v in reversed(p["percentages"].items())) + ".")
        doc.para(total)
        if p["total_lines"] == 0:
            doc.para("The total of lines is zero, so no finished game on this profile has cleared a single line. "
                     "That is also why its power rating is 0.")
    used = [r for r in save["vs_records"] if r["used"]]
    if used:
        doc.heading(3, "VS. COM records")
        doc.para("The computer opponent modelled on a player is built from these: the power rating and the sum of "
                 "the games in the history.")
        doc.table(["Slot", "Kind", "Name", "Power", "Pieces", "Time", "Clears"],
                  [[r["slot"], r["kind"], r["name"], r["power"], r["totals"]["pieces"],
                    f"{round(r['totals']['seconds'])} s", sum(r["totals"]["clears"].values())] for r in used])


def records_section(doc, save):
    doc.heading(2, "Record tables", "records")
    filled = [t for t in save["tables"] if t["rows"]]
    for t in filled:
        doc.heading(3, table_label(t))
        key = "time" if t["mode"] == "40 Lines" else "score"
        doc.table(["Place", "Name", key.title()],
                  [[i + 1, r["name"], f"{r[key]:,}" if key == "score" else r[key]] for i, r in enumerate(t["rows"])])
    doc.para(f"The cartridge has room for 80 tables: Marathon and Ultra for each starting level 0 to 9, and 40 Lines "
             f"for each level and each height 0 to 5. {plural(len(filled), 'table')} "
             f"{'holds' if len(filled) == 1 else 'hold'} anything.")


def left_section(doc, save):
    doc.heading(2, "Never tried", "left")
    rows = []
    for mode, total in (("Marathon", 10), ("Ultra", 10), ("40 Lines", 60)):
        done = [t for t in save["tables"] if t["mode"] == mode and t["rows"]]
        rows.append([f"{mode} tables with a record", f"{len(done)} of {total}"])
    made = sum(p["checksum_ok"] for p in save["profiles"][:3])
    rows += [["Profiles created", f"{made} of 3"],
             ["Friends' profiles received by link cable", f"{sum(r['used'] for r in save['vs_records'][3:])} of 3"]]
    doc.table(["What", "Done"], rows)


def second_cartridge_section(doc, c):
    doc.heading(2, "The second cartridge", "cart2")
    if c["header_present"]:
        doc.para("The second dump has a Tetris DX header. Build a report from it with the upload tool.")
        return
    doc.para("The second cartridge's dump holds no save. It has no header, and nothing recognisable is left behind:")
    doc.table(["Test", "Result", "Expected of noise"], [
        ["Header bits that match", f"{c['header_bits_matching']} of 128", "about half"],
        ["Blocks with a valid checksum", f"{c['blocks_passing']} of {c['blocks_checked']}", "none"],
        ["Zero bytes (a real save is mostly zero)", f"{c['zero_bytes']} of {c['size']:,}", "very few"],
        ["Even-numbered bits set", f"{c['even_bits_set']:.0%}", "lopsided, as unpowered memory often is"],
        ["Odd-numbered bits set", f"{c['odd_bits_set']:.0%}", "lopsided the other way"],
    ])
    doc.para("This is what memory looks like after it has lost power, most often because the cartridge's battery is "
             "flat. A poor contact during the dump could also cause it, so cleaning the contacts and dumping again "
             "is worth a try. To test the battery, start the game, make a profile, switch off for a few minutes and "
             "switch on again.")


def internals_section(doc, save):
    g = save["last_game"]
    doc.heading(2, "Under the hood", "internals")
    if g and g["queue_start"] is not None:
        doc.heading(3, "The piece queue")
        doc.para("The save holds a queue of 128 pieces, copied at the start of the game from a fixed order of 112 in "
                 f"the game's program, beginning here at position {g['queue_start']}. In solo games only the first "
                 "of them is used; the rest of the pieces are drawn from the hardware timer as you play.")
        doc.raw(f"<p><code>{g['queue']}</code></p>", f"`{g['queue']}`")
    doc.heading(3, "A hidden erase button")
    doc.para("On the title screen, pressing Up, Left, Right, Select, B, A erases every profile and record, with no "
             "question asked. It was found in the game's code and tried on a copy of the save. Do not try it on "
             "the cartridge.")


def build(save, appendix, screens=True, coverage=None):
    doc = Doc()
    g = save["last_game"]
    first = save["profiles"][0]
    best = max(recorded_scores(save, "Marathon"), default=0)
    counted = first["games_counted"]
    stats = [("Profile", first["name"] or "none"), ("Power", first["power_shown"]),
             ("Total lines", f"{first['total_lines'] or 0:,}"),
             ("Finished games", "5 or more" if counted == 5 else counted), ("Best Marathon", f"{best:,}")]
    if g and g["by_player"] and not g["recorded_in_history"]:
        stats.append(("Unfinished game", f"{g['score']:,}"))
    doc.raw(f'<header><p class="kicker">Cartridge save report</p><h1>{TITLE}</h1><dl>'
            + "".join(f"<div><dt>{k}</dt><dd>{html.escape(str(v))}</dd></div>" for k, v in stats) + "</dl></header>",
            f"# {TITLE}\n\n" + " · ".join(f"**{k}:** {v}" for k, v in stats))
    if appendix:
        doc.raw('<p>Have a save of your own? <a href="tool/">Build a report from it</a>.</p>',
                "Have a save of your own? [Build a report from it](tool/index.html).")
    shots_file = HERE / "screens/captions.json"
    if screens and shots_file.exists():
        shots = json.loads(shots_file.read_text())
        doc.heading(2, "From the game")
        doc.raw('<div class="screens">' + "".join(
            f'<figure><img src="screens/{n}.png" width="480" height="432" alt="{html.escape(c)}">'
            f"<figcaption>{html.escape(c)}</figcaption></figure>" for n, c in shots) + "</div>",
            "\n\n".join(f"![{c}](screens/{n}.png)" for n, c in shots))
        doc.para("Tetris © Elorg and The Tetris Company. Tetris DX © Nintendo. Screenshots are from my own cartridge's game.")

    last_game_section(doc, save)
    profiles_section(doc, save)
    records_section(doc, save)
    left_section(doc, save)
    if save.get("second_cartridge"):
        second_cartridge_section(doc, save["second_cartridge"])
    internals_section(doc, save)

    if coverage:
        doc.heading(2, "Every byte", "bytes")
        doc.para("Where each of the 8,192 bytes of the save goes.")
        doc.table(["Kind", "Bytes", "Share"], [[coverage["kinds"][k], f"{n:,}", f"{n * 100 / save['size']:.1f}%"]
                                               for k, n in coverage["totals"].items()])
        doc.raw("<details><summary>Every block that has been written</summary>", "**Every block that has been written**")
        doc.table(["Offset", "Block", "Kind", "Written", "Size"],
                  [[r["start"], r["name"], r["kind"], r["written"], r["bytes"]] for r in coverage["regions"]])
        doc.raw("</details>")
    doc.heading(2, "Save file", "save")
    checked = [p for p in save["profiles"] if p["checksum_ok"]]
    rows = [["File", save["source"]], ["SHA-256", save["sha256"]], ["Header", "present"],
            ["Profile checksums", f"{len(checked)} pass"],
            ["Record table checksums", f"{sum(bool(t['rows']) for t in save['tables'])} pass"]]
    doc.table(["Item", "Value"], rows)
    if appendix:
        import markdown
        doc.heading(2, "Appendix: files and methodology", "appendix")
        shifted = re.sub(r"^(#+) ", r"#\1 ", appendix, flags=re.M)
        doc.raw(markdown.markdown(shifted, extensions=["tables", "fenced_code"]), shifted)

    page = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{TITLE} save report</title><style>{CSS}</style></head><body>"
            + "\n".join(doc.html) + "</body></html>\n")
    return "\n".join(doc.md), page


def main():
    save = json.loads((HERE / "data/save.json").read_text())
    coverage = json.loads((HERE / "data/coverage.json").read_text())
    methods = HERE / "METHODOLOGY.md"
    md, page = build(save, methods.read_text() if methods.exists() else None, coverage=coverage)
    (HERE / "report.md").write_text(md)
    (HERE / "index.html").write_text(page)
    print("wrote report.md and index.html")


if __name__ == "__main__":
    main()
