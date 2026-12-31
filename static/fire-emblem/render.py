#!/usr/bin/env python3
# /// script
# dependencies = ["markdown"]
# ///
"""Turn data/save.json into report.md and index.html.

Usage: uv run render.py
"""
import html, json, re
from collections import Counter
from pathlib import Path

import game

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
tr.fallen td{color:var(--mute)}
td b{color:var(--gold)}
details{margin:.6em 0}summary{cursor:pointer;color:var(--accent);font-weight:600}
pre{background:var(--card);border:1px solid var(--line);padding:10px;overflow-x:auto;font-size:.8rem}
code{font-size:.9em}
"""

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


def raw_table(doc, head, rows, faded=()):
    """A table that dims the rows of fallen units."""
    doc.table(head, rows)
    if faded:
        parts = doc.html[-1].split("<tr>")
        for i in faded:
            parts[i + 2] = "\x00" + parts[i + 2]
        doc.html[-1] = "<tr>".join(parts).replace("<tr>\x00", '<tr class="fallen">')


def fold(doc, summary, head, rows):
    doc.raw(f"<details><summary>{html.escape(summary)}</summary>", f"**{summary}**")
    doc.table(head, rows)
    doc.raw("</details>")


def uses(i):
    return i["name"] if i["uses"] is None else f'{i["name"]} ({i["uses"]}/{i["max_uses"]})'


def chapter_time(slot):
    total = sum(c["time"]["seconds"] for c in slot["chapter_log"])
    return f"{total // 3600}:{total // 60 % 60:02d}:{total % 60:02d}"


def status(u):
    return "fallen" if u["fallen"] else "stayed back" if u["benched"] else "ready"


def where(slot):
    if slot["completed"]:
        return f'{slot["chapter"]} (cleared)'
    if slot["turn"]:
        return f'{slot["chapter"]}, turn {slot["turn"]}'
    return f'{slot["chapter"]} (preparing)' if slot["preparing"] else slot["chapter"]


def army(doc, slot):
    units = slot["units"]
    lost = [i for i, u in enumerate(units) if u["fallen"]]
    doc.heading(3, f"Army: {len(units)} units, {len(lost)} fallen")
    raw_table(doc, ["Unit", "Class", "Lv", "Exp", "HP", "Str/Mag", "Skl", "Spd", "Lck", "Def", "Res", "Con", "Mov", "Affinity", "State"],
              [[u["name"], u["class"], u["level"], "-" if u["exp"] is None else u["exp"]]
               + [f"{u[k]}*" if k in u["maxed"] else u[k] for k in ("hp", "pow", "skl", "spd", "lck", "def", "res")]
               + [u["con"], u["mov"], u["affinity"] or "-", status(u)] for u in units], lost)
    doc.para("An asterisk marks a stat at its class limit. Stats are the unit's own, without weapon or terrain bonuses.")
    raw_table(doc, ["Unit", "Carrying (uses left)", "Weapon ranks (points)", "Supports (points)"],
              [[u["name"], ", ".join(map(uses, u["items"])) or "nothing",
                ", ".join(f'{r["weapon"]} {r["rank"]} ({r["points"]})' for r in u["weapon_ranks"]) or "-",
                ", ".join(f'{s["with"]} {s["level"]} ({s["points"]})' if s["level"] else f'{s["with"]} ({s["points"]})'
                          for s in u["supports"] if s["points"]) or "-"] for u in units], lost)
    doc.para("Weapon ranks start at E 1, D 31, C 71, B 121, A 181 and S 251 points. A support reaches C above 80, "
             "B above 160 and A above 240; a figure with no letter is one still building.")


def records(doc, tables, slot):
    rows = sorted(slot["records"], key=lambda r: (-r["kills"], -r["battles"]))
    if not rows:
        return
    total = Counter()
    for r in rows:
        total.update({k: r[k] for k in ("battles", "kills", "exp_gained", "squares_moved", "times_fallen")})
    doc.heading(3, "Service records")
    doc.para(f'Across {len(rows)} units: {total["battles"]:,} battles, {total["kills"]:,} enemies defeated, '
             f'{total["exp_gained"]:,} experience gained, {total["squares_moved"]:,} squares moved, '
             f'{total["times_fallen"]} falls. The game stops some of these counters at a maximum.')
    doc.table(["Unit", "Defeated", "Battles", "Chapters deployed", "Turns acted", "Squares moved", "Exp gained",
               "Falls", "Stat screen views", "Favour score"],
              [[r["name"], r["kills"], r["battles"], r["deployments"], r["turns_acted"], r["squares_moved"],
                r["exp_gained"], r["times_fallen"], r["status_views"], r["favour"]] for r in rows])
    doc.para("The game keeps a favour score for each unit and names the highest as the favourite in its rankings.")
    fell = [r for r in rows if r["times_fallen"] and (r["fell_turn"] or r["fell_cause"] or r["killer"])]
    if fell:
        def foe(pid):
            return tables["characters"].get(str(pid), {"name": f"unit {pid}"})["name"] if pid else "-"

        def place(r):
            if r["fell_in_skirmish"]:
                nodes = tables["nodes"]
                return "a skirmish" + (f' at {nodes[r["fell_where"]]}' if r["fell_where"] < len(nodes) else "")
            chapters = tables["chapters"]
            c = chapters[r["fell_where"]] if r["fell_where"] < len(chapters) else None
            return (c["alternate" if slot["hector"] else "title"] if c else "") or "-"

        causes = {2: "battle", 3: "trap", 4: "poison", 6: "arena"}
        doc.heading(3, "Last recorded fall")
        doc.table(["Unit", "Where", "Turn", "Cause", "Foe"],
                  [[r["name"], place(r), r["fell_turn"], causes.get(r["fell_cause"], "other"), foe(r["killer"])]
                   for r in fell])


KINDS = ["Swords", "Lances", "Axes", "Bows", "Staves", "Anima magic", "Light magic", "Dark magic"]


def armory(doc, tables, slot):
    everything = [i for u in slot["units"] for i in u["items"]] + slot["convoy"]
    groups = {}
    for i in everything:
        kind = tables["items"].get(str(i["id"]), {}).get("type", 9)
        groups.setdefault(KINDS[kind] if kind < len(KINDS) else "Other items", Counter())[i["name"]] += 1
    doc.heading(3, f"Armory: {len(everything)} items of {len({i['id'] for i in everything})} kinds")
    doc.para("Everything carried by the army and held in the convoy.")
    doc.table(["Type", "Items", "Held"],
              [[k, sum(groups[k].values()), ", ".join(f"{n} x{c}" if c > 1 else n for n, c in sorted(groups[k].items()))]
               for k in KINDS + ["Other items"] if k in groups])


def settings_section(doc, slots):
    doc.heading(3, "Settings")
    doc.table(["Option"] + [f"File {s['slot']}" for s in slots],
              [[name] + [s["settings"][name] for s in slots] for name in slots[0]["settings"]])


def story_section(doc, save):
    """The player's own account of two files, with the figures from the save beside each other."""
    path = HERE / "input/notes.json"
    if not path.exists():
        return
    notes = json.loads(path.read_text())
    slots = [save["slots"][n - 1] for n in notes["files"]]
    head = [""] + [f"File {s['slot']}" for s in slots]
    doc.heading(2, notes["title"], "runs")
    for paragraph in notes["text"]:
        doc.para(paragraph)
    doc.table(head, [
        ["Outcome"] + ["cleared" if s["completed"] else "stopped at the final chapter" for s in slots],
        ["Play time"] + [s["time"]["text"] for s in slots],
        ["Enemies defeated by the army"] + [f'{sum(r["kills"] for r in s["records"]):,}' for s in slots],
        ["Funds total"] + [f'{s["total_gold"]:,}' for s in slots]])
    doc.para(notes["finding"])
    for name in notes["units"]:
        units = [next(u for u in s["units"] if u["name"] == name) for s in slots]
        fought = [next(r for r in s["records"] if r["name"] == name) for s in slots]
        doc.heading(3, name)
        doc.table(head, [["Class and level"] + [f'{u["class"]} {u["level"]}' for u in units]]
                  + [["Level-ups"] + [u["growth"]["level_ups"] if u["growth"] else "not known" for u in units]]
                  + [[label] + [against(u, key) if u["growth"] else u[key] for u in units] for label, key in GROWTH]
                  + [["Battles"] + [r["battles"] for r in fought], ["Enemies defeated"] + [r["kills"] for r in fought],
                     ["Experience gained"] + [f'{r["exp_gained"]:,}' for r in fought]])


GROWTH = (("HP", "hp"), ("Str/Mag", "pow"), ("Skl", "skl"), ("Spd", "spd"), ("Lck", "lck"), ("Def", "def"), ("Res", "res"))


def against(u, key):
    """A stat beside the average for the same level-ups."""
    gap = u[key] - u["growth"]["average"][key]
    return f"{u[key]} ({round(gap):+d})" if round(gap) else f"{u[key]} (0)"


def growth_section(doc, slot):
    units = [u for u in slot["units"] if u["growth"] and u["growth"]["level_ups"] > 0]
    if not units:
        return
    total = lambda u: sum(u[k] - u["growth"]["average"][k] for _, k in GROWTH)
    units.sort(key=total, reverse=True)
    doc.heading(3, "Growth against average")
    doc.para("Each stat, with in brackets how far it is above or below what the unit's base stats and growth "
             "rates give on average over the same number of level-ups. A stat-boosting item counts as above average, "
             "as the save does not record its use. Units with no level-ups, or whose level-ups cannot be worked "
             "out, are left out.")
    doc.table(["Unit", "Level-ups"] + [label for label, _ in GROWTH] + ["All"],
              [[u["name"], u["growth"]["level_ups"]] + [against(u, k) for _, k in GROWTH] + [f"{total(u):+.0f}"]
               for u in units])


def battle_section(doc, save):
    for b in save["suspends"]:
        doc.heading(2, "Suspended battle", "suspended")
        saved = save["slots"][b["slot"] - 1]
        doc.para(f"A battle suspended from file {b['slot']}: {b['chapter']}, turn {b['turn']}, at {b['time']['text']} "
                 f"on the clock, where the file itself was last saved at {saved['time']['text']}.")
        note = HERE / "input/notes.json"
        if doc.own and note.exists():
            doc.para(json.loads(note.read_text())["suspend"])
        place = lambda u: f"{u['position'][0]}, {u['position'][1]}" if u["position"] else "off the map"
        columns = ["Unit", "Class", "Lv", "HP", "Str/Mag", "Skl", "Spd", "Lck", "Def", "Res", "At (x, y)", "Carrying"]
        for side, title in (("player", "Your units"), ("enemy", "Enemies"), ("other", "Others")):
            if b[side]:
                doc.heading(3, f"{title} ({len(b[side])})")
                doc.table(columns, [[u["name"], u["class"], u["level"],
                                     "fallen" if u["fallen"] else f"{u['hp']} of {u['max_hp']}", u["pow"], u["skl"],
                                     u["spd"], u["lck"], u["def"], u["res"], place(u),
                                     ", ".join(map(uses, u["items"])) or "nothing"] for u in b[side]])


def file_section(doc, tables, slot):
    doc.heading(2, f"File {slot['slot']}", f"file-{slot['slot']}")
    facts = [["Route", slot["route"]], ["Difficulty", slot["difficulty"]], ["Where it stands", where(slot)],
             ["Play time", slot["time"]["text"]], ["Gold", f'{slot["gold"]:,}'],
             ["Funds total (gold and item value)", f'{slot["total_gold"]:,}'],
             ["Chapters on record", len(slot["chapter_log"])],
             ["Turns taken in them", sum(c["turns"] for c in slot["chapter_log"])],
             ["Time in them", chapter_time(slot)], ["Event and treasure flags set", len(slot["permanent_flags"])]]
    if slot["tactician"]:
        who = slot["tactician"]
        if "gender" in slot:
            who += f' ({slot["gender"]}, born in {slot["birth_month"]}, blood type {slot["blood_type"]})'
            facts.insert(1, ["Tactician stars", slot["tactician_stars"]])
        facts.insert(0, ["Tactician", who])
    doc.table(["", ""], facts)
    army(doc, slot)
    growth_section(doc, slot)
    records(doc, tables, slot)
    doc.heading(3, f"Supply convoy: {len(slot['convoy'])} items")
    if slot["convoy"]:
        count = Counter(i["name"] for i in slot["convoy"])
        doc.table(["Item", "Count", "Uses left"],
                  [[name, n, ", ".join("-" if i["uses"] is None else str(i["uses"])
                                       for i in slot["convoy"] if i["name"] == name)]
                   for name, n in sorted(count.items())])
    else:
        doc.para("The convoy is empty.")
    armory(doc, tables, slot)
    if slot["chapter_log"]:
        doc.heading(3, "Chapter log")
        doc.table(["#", "Chapter", "Turns", "Time"],
                  [[n + 1, c["chapter"], c["turns"], c["time"]["text"]] for n, c in enumerate(slot["chapter_log"])])
    w = slot.get("world")
    if w and w["open"]:
        doc.heading(3, "World map")
        doc.table(["", "Places"], [["Army camped at", w["army_at"] or "-"], ["Open", ", ".join(w["open"])], ["Marked cleared", ", ".join(w["cleared"]) or "none"],
                                   ["Monster skirmishes at", ", ".join(w["skirmish_sites"]) or "none"]])
        if w["dungeons"]:
            doc.table(["Dungeon", "Clears", "Turns", "Enemies defeated", "Exp", "Units used"],
                      [[d["name"], d["clears"], d["turns"], d["enemies"], d["exp"], d["units_used"]] for d in w["dungeons"]])


def cast(tables, slot):
    """Names of units with a support list (the playable cast) that are not in this file's army."""
    have = {u["id"] for u in slot["units"]}
    names = [c["name"] for pid, c in tables["characters"].items() if c["supports"] and int(pid) not in have]
    mine = {u["name"] for u in slot["units"]}
    return sorted(set(names) - mine)


def left(doc, tables, save):
    s = save["shared"]
    doc.heading(2, "What is left", "left")
    seen = {frozenset((e["a"], e["b"])) for e in s["support_log"]}
    name = lambda p: tables["characters"].get(str(p), {"name": f"unit {p}"})["name"]
    pairs = [(name(a), name(b)) for a, b in tables["support_talks"]]
    todo = [p for p in pairs if frozenset(p) not in seen]
    undone = [m for m in game.CLEAR_BITS.values() if m not in s["clear_modes"]]
    tables_empty = [t for t in game.RANKING_ORDER
                    if t not in [r["table"] for r in save["rankings"]] and not t.startswith("Shared")]
    doc.table(["", "Remaining"], [
        ["Clears not on record", ", ".join(undone) or "none"],
        ["Ranking tables without an entry", ", ".join(tables_empty) or "none"],
        ["Support pairs with no conversation in the log", f"{len(todo)} of {len(pairs)}"],
        ["Sound room tracks still locked", ", ".join(f'{t["number"]:02d} {t["name"]}' for t in save["sound_room"]["locked"]) or "none"],
        ["Secret tracks not yet open", save["sound_room"]["secret_locked"]],
    ])
    fold(doc, f"Support pairs not yet seen ({len(todo)})", ["Unit", "Partner"], [list(p) for p in todo])
    used = [x for x in save["slots"] if x["used"]]
    for slot in used:
        names = cast(tables, slot)
        doc.raw(f"<details><summary>Playable characters not in file {slot['slot']}'s army ({len(names)})</summary><p>"
                + html.escape(", ".join(names)) + "</p></details>",
                f"**Playable characters not in file {slot['slot']}'s army ({len(names)}):** " + ", ".join(names))
    doc.para("The army lists leave out anyone who has not joined, and some characters can only join on another "
             "route or at a later chapter.")


def build(save, appendix, screens=True):
    tables = json.loads((HERE / "data/tables.json").read_text())
    used = [s for s in save["slots"] if s["used"]]
    main = max(used, key=lambda s: (s["completed"], s["time"]["seconds"]))
    s = save["shared"]
    doc = Doc()
    doc.own = screens
    stats = [("Play time", main["time"]["text"]), ("Route", main["route"]), ("Difficulty", main["difficulty"]),
             ("Units", len(main["units"])), ("Enemies defeated", f'{sum(r["kills"] for r in main["records"]):,}'),
             ("Files used", len(used))]
    doc.raw(f'<header><p class="kicker">Cartridge save report</p><h1>{html.escape(game.TITLE)}</h1>'
            "<dl>" + "".join(f"<div><dt>{k}</dt><dd>{html.escape(str(v))}</dd></div>" for k, v in stats)
            + f'</dl><p class="kicker">Figures above are file {main["slot"]}</p></header>',
            f"# {game.TITLE}\n\n" + " · ".join(f"**{k}:** {v}" for k, v in stats)
            + f"\n\nFigures above are file {main['slot']}.")
    if appendix:
        doc.raw('<p>Have a save of your own? <a href="tool/">Build a report from it</a>.</p>',
                "Have a save of your own? [Build a report from it](tool/index.html).")
    shots_file = HERE / "screens/captions.json"
    if screens and shots_file.exists():
        shots = json.loads(shots_file.read_text())
        doc.heading(2, "From the game")
        doc.raw('<div class="screens">' + "".join(
            f'<figure><img src="screens/{n}.png" width="480" height="320" alt="{html.escape(c)}">'
            f"<figcaption>{html.escape(c)}</figcaption></figure>" for n, c in shots) + "</div>",
            "\n\n".join(f"![{c}](screens/{n}.png)" for n, c in shots))

    if screens:
        story_section(doc, save)

    doc.heading(2, "The three files", "files")
    row = lambda label, fn: [label] + [fn(x) if x["used"] else "empty" for x in save["slots"]]
    doc.table([""] + [f"File {x['slot']}" for x in save["slots"]], [
        row("Route", lambda x: x["route"]), row("Difficulty", lambda x: x["difficulty"]),
        row("Where it stands", where), row("Play time", lambda x: x["time"]["text"]),
        row("Units (fallen)", lambda x: f'{len(x["units"])} ({sum(u["fallen"] for u in x["units"])})'),
        row("Enemies defeated", lambda x: f'{sum(r["kills"] for r in x["records"]):,}'),
        row("Gold", lambda x: f'{x["gold"]:,}'), row("Funds total", lambda x: f'{x["total_gold"]:,}'),
    ])
    settings_section(doc, used)
    for slot in used:
        file_section(doc, tables, slot)
    battle_section(doc, save)

    doc.heading(2, "Shared by all files", "shared")
    doc.table(["Record", "Value"], [
        ["Game completed", "yes" if s["game_completed"] else "no"],
        ["Clears on record", ", ".join(s["clear_modes"]) or "none"],
        ["Finished playthroughs", s["playthroughs_cleared"]],
        ["Characters met", len(s["characters_known"])],
        ["Support conversations in the log", f'{len(s["support_log"])} pairs of {s["support_pairs"]} ({s["support_percent"]}% of all conversations)'],
        ["Sound room", f'{save["sound_room"]["open"]} of {save["sound_room"]["listed"]} listed tracks open ({save["sound_room"]["percent"]}%)'],
        ["Last file saved", s["last_slot"] or "not recorded"],
    ] + ([["Suspended battle", "; ".join(f'file {x["slot"]}: {x["chapter"]}, turn {x["turn"]}, at {x["time"]["text"]}'
                                          for x in save["suspends"])]] if save["suspends"] else []))
    if save["rankings"]:
        doc.heading(3, "Ranking tables")
        stars = game.TACTICIAN
        doc.table(["Table", "Overall", "Tactics", "Survival", "Funds", "Experience", "Combat", "Time", "Funds total",
                   "Chapters", "Favourite"] + (["Tactician", "Stars"] if stars else []),
                  [[r["table"], r["overall"], r["tactics"], r["survival"], r["funds"], r["experience"], r["combat"],
                    r["time"], f'{r["gold"]:,}', r["chapters"], r["favourite"] or "-"]
                   + ([r["tactician"], r["tactician_stars"]] if stars else []) for r in save["rankings"]])
        doc.para("Ranking time adds up the chapters that count towards the rank, so it is shorter than the play clock.")
    if s["support_log"]:
        doc.heading(3, "Support log")
        doc.table(["Unit", "Partner", "Highest conversation seen"],
                  [[e["a"], e["b"], e["level"]] for e in s["support_log"]])
    if save["arena_teams"]:
        doc.heading(3, f"Link arena teams ({len(save['arena_teams'])})")
        for team in save["arena_teams"]:
            doc.para(f"Team {team['name']}")
            doc.table(["Unit", "Class", "Lv", "HP", "Str/Mag", "Skl", "Spd", "Lck", "Def", "Res", "Carrying"],
                      [[u["name"], u["class"], u["level"], u["hp"], u["pow"], u["skl"], u["spd"], u["lck"], u["def"],
                        u["res"], ", ".join(map(uses, u["items"]))] for u in team["units"]])
    doc.raw(f"<details><summary>Characters met ({len(s['characters_known'])})</summary><p>"
            + html.escape(", ".join(s["characters_known"])) + "</p></details>",
            f"**Characters met ({len(s['characters_known'])}):** " + ", ".join(s["characters_known"]))
    left(doc, tables, save)

    if appendix and (HERE / "data/coverage.json").exists():
        c = json.loads((HERE / "data/coverage.json").read_text())
        total = sum(c["totals"].values())
        doc.heading(2, "Every byte", "bytes")
        doc.para(f"The save has {total:,} bytes that are neither 0x00 nor 0xFF. This is what each of them is.")
        doc.table(["Kind", "Bytes", "Share"], [[c["kinds"][k], f"{n:,}", f"{n * 100 / total:.1f}%"]
                                               for k, n in c["totals"].items()])
        fold(doc, "Every block", ["Block", "Kind", "Bytes"],
             [[r["name"], c["kinds"][r["kind"]], f'{r["bytes"]:,}'] for r in c["regions"]])
    doc.heading(2, "Save file", "save")
    doc.table(["Item", "Value"], [["File", save["source"]], ["SHA-256", save["sha256"]],
                                  ["Header checksum", "passes" if s["checksum_ok"] else "fails"]]
              + [[f"File {x['slot']}", "checksum passes" if x["used"] else "no valid save"] for x in save["slots"]])
    if appendix:
        import markdown
        doc.heading(2, "Appendix: files and methodology", "appendix")
        shifted = re.sub(r"^(#+) ", r"#\1 ", appendix, flags=re.M)
        doc.raw(markdown.markdown(shifted, extensions=["tables", "fenced_code"]), shifted)

    page = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{html.escape(game.TITLE)}</title><style>{CSS}</style></head><body>"
            + "\n".join(doc.html) + "</body></html>\n")
    return "\n".join(doc.md), page


def main():
    save = json.loads((HERE / "data/save.json").read_text())
    methods = HERE / "METHODOLOGY.md"
    md, page = build(save, methods.read_text() if methods.exists() else None)
    (HERE / "report.md").write_text(md)
    (HERE / "index.html").write_text(page)
    import sys
    sys.path.insert(0, str(HERE.parent / "shared"))
    import reportkit
    reportkit.finish(HERE)
    print("wrote report.md and index.html")


if __name__ == "__main__":
    main()
