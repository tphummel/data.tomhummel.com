# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown"]
# ///
"""Build index.html and report.md from data/save.json, screens/ and METHODOLOGY.md.

Usage: uv run render.py
"""
import base64
import json
import re
from collections import Counter
from html import escape
from pathlib import Path


HERE = Path(__file__).parent
STATS = ["HP", "Max HP", "MP", "Max MP", "W.Atk", "W.Def", "M.Pow", "M.Res"]
SHOWN = ["Max HP", "Max MP", "W.Atk", "W.Def", "M.Pow", "M.Res", "Speed", "Move", "Jump", "Evade"]
ITEM_STATS = ["attack", "defense", "power", "resistance", "speed", "evade", "move", "jump"]
# (column, row) for map positions 1..30, laid out after the community diagram
# cited in METHODOLOGY.md. Adjacency lines are deliberately not drawn.
MAP_XY = {1: (0, 1), 2: (1, 0), 3: (2, 1), 4: (3, 0), 5: (4, 1), 6: (6, 1), 7: (6, 2), 8: (8, 1),
          9: (10, 1), 10: (8, 2), 11: (8, 4), 12: (10, 3), 13: (10, 5), 14: (10, 6), 15: (6, 6),
          16: (6, 7), 17: (7, 8), 18: (4, 6), 19: (4, 5), 20: (4, 7), 21: (3, 8), 22: (0, 8),
          23: (2, 7), 24: (2, 6), 25: (0, 6), 26: (6, 5), 27: (2, 4), 28: (4, 3), 29: (4, 2),
          30: (2, 2)}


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

    def bullets(self, items):
        self.both("\n".join(f"- {i}" for i in items) + "\n",
                  "<ul>" + "".join(f"<li>{escape(i)}</li>" for i in items) + "</ul>")

    def table(self, head, rows, numeric=(), cls=""):
        cell = lambda c: str(c).replace("|", "\\|")
        self.md.append("\n".join(
            ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
            + ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows]) + "\n")
        td = lambda tag, i, c: f'<{tag}{" class=n" if i in numeric else ""}>{escape(str(c))}</{tag}>'
        self.html.append(
            f'<div class="scroll"><table class="{cls}"><thead><tr>'
            + "".join(td("th", i, h) for i, h in enumerate(head)) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(td("td", i, c) for i, c in enumerate(r)) + "</tr>" for r in rows)
            + "</tbody></table></div>")

    def both(self, md, html):
        self.md.append(md)
        self.html.append(html)


def unique_abilities(unit):
    return {a["index"]: a for j in unit["jobs"] for a in j["abilities"]}.values()


def bar(done, total):
    pct = round(100 * done / total) if total else 0
    return f'<span class="bar"><i style="width:{pct}%"></i></span><small>{done}/{total}</small>'


def hero(doc, d):
    owned = d["inventory"]
    facts = [("Play time", d["play_time"]), ("In-game date", d["date"]), ("Gil", f"{d['gil']:,}"),
             ("Missions cleared", d["missions_cleared"]), ("Clan level", d["clan_level"]),
             ("Units", len(d["units"])), ("Distinct items", len(owned)),
             ("Areas placed", f"{sum(1 for a in d['world_map'] if a['position'])}/30")]
    doc.both(f"# Clan {d['clan']}\n\n*Final Fantasy Tactics Advance · player {d['player']}*\n",
             f'<header><p class="kicker">Final Fantasy Tactics Advance</p>'
             f'<h1>Clan {escape(d["clan"])}</h1><p>Led by {escape(d["player"])}</p><dl>'
             + "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in facts) + "</dl></header>")
    doc.md.append("\n".join(["| Field | Value |", "|---|---|"] + [f"| {k} | {v} |" for k, v in facts]) + "\n")


def clan(doc, d):
    doc.heading(2, "Clan")
    doc.para(f"Clan level {d['clan_level']}, with {d['clan_exp']} experience toward the next. "
             "The eight clan skills:")
    doc.table(["Skill", "Level", "EXP"], [[s["name"], s["level"], s["exp"]] for s in d["clan_skills"]],
              numeric=(1, 2))


def missions(doc, d, own=True):
    m = d["missions"]
    done = [x for x in m["listed"] if x["cleared"]]
    todo = [x for x in m["listed"] if not x["cleared"]]
    doc.heading(2, "Missions")
    doc.para(f"{len(done)} of the {len(m['listed'])} missions the game counts are cleared."
             + (" This matches the in-game mission report entry for entry." if own else ""))
    for title, group in (("Cleared", done), ("Not cleared", todo)):
        rows = [[x["id"], x["name"]] for x in group]
        doc.heading(3, f"{title} ({len(group)})", "missions-" + title.lower().replace(" ", "-"))
        if title == "Not cleared":
            doc.para("Some of these may not be obtainable in a normal single-player game. "
                     "The decoder does not check why a mission is open.")
        doc.table(["ID", "Mission"], rows, numeric=(0,))


def uncounted(doc, d):
    rows = [[m["id"], m["name"]] for m in d["missions"]["uncounted"]]
    doc.heading(3, f"Outside the count ({len(rows)})", "missions-uncounted")
    doc.para("Also flagged as done, but not among the missions the game counts: story scenes, "
             "area events and the like. Reading these flags as completion is an inference from the "
             "rule used for counted missions. Some names end abruptly; that is how the game's table "
             "stores them.")
    doc.table(["ID", "Mission"], rows, numeric=(0,))


def rewards(doc, d):
    got = [r for r in d["clan_rewards"] if r["received"]]
    doc.heading(3, f"Clan skill rewards ({len(got)} of {len(d['clan_rewards'])} received)", "clan-rewards")
    doc.para("Items the clan is given for reaching skill levels.")
    doc.table(["Item", "Needs", "Received"],
              [[r["item"], ", ".join(f"{k} {v}" for k, v in r["needs"].items()),
                "yes" if r["received"] else "no"] for r in d["clan_rewards"]])


def in_force(doc, d, own=True):
    f = d["laws_in_force"]
    doc.heading(2, "Laws in force", "laws-in-force")
    doc.para(f"What the Law screen {'showed' if own else 'would show'} on {d['date']}.")
    doc.table(["Forbidden", "Recommended"],
              [[name, f["recommended"][i] if i < len(f["recommended"]) else ""]
               for i, name in enumerate(f["forbidden"])])


def laws(doc, d):
    doc.heading(2, f"Law cards ({len(d['law_cards'])} of 20 slots)", "law-cards")
    doc.table(["Card", "Kind"], [[c["name"], c["kind"]] for c in d["law_cards"]])


SCREENS = [  # file, caption
    ("battle", "A battle against the Bloodthirsters, paused mid-fight in the quicksave. Liza's turn."),
    ("file", "The regular save on the load screen."),
    ("map", "Ivalice on Madmoon 15, with the clan at Jagd Ahli."),
    ("clan", "The clan's status and eight skill levels."),
    ("unit", "Marche, level 50 Paladin."),
]


def screens(doc, d):
    doc.heading(2, "From the game", "screens")
    md, figures = [], []
    for name, caption in SCREENS:
        data = base64.b64encode((HERE / f"screens/{name}.png").read_bytes()).decode()
        md.append(f"![{caption}](screens/{name}.png)\n\n*{caption}*\n")
        figures.append(f'<figure><img src="data:image/png;base64,{data}" width="480" height="320" '
                       f'alt="{escape(caption)}"><figcaption>{escape(caption)}</figcaption></figure>')
    doc.both("\n".join(md), '<div class="screens">' + "".join(figures) + "</div>")


def resume(doc, d):
    now = json.loads((HERE / "input/screen.json").read_text())["mission_in_progress"]
    listed = d["missions"]["listed"]
    story = listed[:24]  # the list opens with the story missions, ending at Royal Valley
    todo = {m["id"] for m in listed if not m["cleared"]}
    open_ = [q for q in d["quests"] if q["id"] in todo and q["name"] != now["name"]]
    by_days = lambda q: (q["days_left"] is None, q["days_left"] or 0, q["name"])
    offers = sorted((q for q in open_ if q["status"].startswith("on offer")), key=by_days)
    waiting = sorted((q for q in open_ if q["status"] == "waiting to return"), key=by_days)
    pub = json.loads((HERE / "input/screen.json").read_text())["pub_visit"]
    skills = {s["name"]: s["level"] for s in d["clan_skills"]}
    missing = "; ".join(
        f"{r['item']} ({', '.join(f'{k} {v}, now {skills[k]}' for k, v in r['needs'].items())})"
        for r in d["clan_rewards"] if not r["received"])
    freed = sum(a["freed"] for a in d["world_map"])
    close = [f"{u['name']} is {255 - u['knockouts']} knockouts from the counter's limit of 255"
             for u in d["units"] if 245 <= u["knockouts"] < 255]

    doc.heading(2, "Picking the game back up", "resume")
    doc.heading(3, "Where things stand", "resume-now")
    doc.para(f"{sum(m['cleared'] for m in story)} of the {len(story)} story missions are cleared, "
             f"ending with {story[-1]['name']}, so what is left is optional. The cartridge holds two saves:")
    doc.table(["Save", "Play time", "Where you land"], [
        ["Regular save", d["play_time"], f"The world map at Jagd Ahli, {d['date']}"],
        ["Quicksave", "95:09", "Mid-battle against the Bloodthirsters, on Liza's turn"]])

    doc.heading(3, "Starting up", "resume-start")
    doc.bullets([
        "Back up first. Playing changes the cartridge's save. The copy this report was made from "
        "is input/ffta.sav, with both saves in it.",
        "Press START at the title, then choose Saved Game.",
        "To continue the fight, choose Resume Battle. Confirm past the warning; the cursor starts on No. "
        "Resuming uses up the quicksave, so you cannot resume the same point twice.",
        "To skip the fight, choose Load, then File No. 1. This leaves the quicksave in place.",
        "To save, press START on the world map, then choose System and Save.",
    ])

    doc.heading(3, "What is in progress", "resume-mission")
    doc.para(f"{now['name']} (rank {now['rank']}). {now['dispatched']} is away on it. To clear it, the "
             f"game asks for {now['to_clear']}. The reward is {now['gil']:,} gil, {now['item']} and a "
             f"{now['law_card']} card. It can be cancelled.")

    doc.heading(3, "What to do next", "resume-next")
    doc.bullets([
        "Resume the paused battle, or skip it by loading the regular save.",
        f"Finish {now['name']}.",
        f"Visit a pub. In the emulator, travelling to {pub['town']} took {pub['days_to_travel']} days "
        f"and its pub listed {len(pub['missions'])} missions. Offers with no more days left than the trip "
        "takes are gone when you arrive.",
        "Expect fights on the road. The Bloodthirsters attacked on the way back.",
        f"Longer goals: {len(todo)} missions still uncleared, and {30 - freed} of 30 areas not freed.",
        f"Clan rewards not yet earned: {missing}.",
        *[c + "." for c in close],
    ])
    doc.heading(3, f"Uncleared missions on the quest list ({len(offers)})", "resume-offers")
    doc.para("On offer at the time of the regular save, with the days left to take each one. "
             "Not every pub or area need list all of them.")
    doc.table(["Mission", "Days left", "Item rewards"],
              [[q["name"], q["days_left"] if q["days_left"] is not None else "no limit",
                ", ".join(q["reward_items"]) or "none"] for q in offers], numeric=(1,))
    doc.heading(3, f"Uncleared missions waiting to return ({len(waiting)})", "resume-waiting")
    doc.para("These are on the quest list but cannot be taken yet. The number counts down as days "
             "pass, and the entry leaves the list when it reaches zero.")
    doc.table(["Mission", "Days to go"], [[q["name"], q["days_left"]] for q in waiting], numeric=(1,))


def career(doc, d):
    doc.heading(2, "Career")
    units = d["units"]
    gear = [i for i in d["inventory"] if i["id"] <= 361]
    mastered = sum(a["mastered"] for u in units for a in unique_abilities(u))
    listed = d["missions"]["listed"]
    doc.table(["Achievement", "Total"], [
        ["Missions cleared", f"{d['missions']['count']} of {len(listed)}"],
        ["Battles fought", d["battles"]],
        ["Clan skill rewards received", f"{sum(r['received'] for r in d['clan_rewards'])} of {len(d['clan_rewards'])}"],
        ["Knockouts dealt by the clan", f"{sum(u['knockouts'] for u in units):,}"],
        ["Abilities mastered across all units", mastered],
        ["Different pieces of equipment held", f"{len(gear)} of 361"],
        ["Pieces in the armory", f"{sum(i['total'] for i in d['inventory']):,}"],
        ["Mission item slots filled", f"{len(d['mission_items'])} of 64"],
        ["Areas placed on the map", f"{len(d['world_map'])} of 30"],
        ["Gil", f"{d['gil']:,}"],
    ])
    fought = sorted((u for u in units if u["knockouts"] or u["yellow_cards"] or u["red_cards"]),
                    key=lambda u: -u["knockouts"])
    doc.heading(3, "Battle record", "battle-record")
    doc.para("Knockouts and cards are both confirmed from the game's code. Knockout counts stop at "
             "255 and card counts at 9. The special column is a second counter for one kind of target "
             "that has not been identified; those knockouts are already in the total. Units with "
             "nothing recorded are left out.")
    doc.table(["Unit", "Knockouts", "Of which special", "Yellow cards", "Red cards"],
              [[u["name"], u["knockouts"], u["knockouts_special"], u["yellow_cards"], u["red_cards"]]
               for u in fought], numeric=(1, 2, 3, 4))


    last = [u for u in units if u["turns"]]
    if last:
        doc.heading(3, "Last battle", "last-battle")
        doc.para("What the save still holds from a fight: turns each unit had taken and the grid tile "
                 "last recorded for it. The game clears the turn counts when a battle starts, so these "
                 "are from the most recent one.")
        doc.table(["Unit", "Turns", "Tile (X, Y)"],
                  [[u["name"], u["turns"], f"{u['tile'][0]}, {u['tile'][1]}"] for u in last], numeric=(1,))


def roster(doc, d):
    doc.heading(2, "Roster")
    rows = []
    for u in d["units"]:
        ab = unique_abilities(u)
        rows.append([u["name"], u["race"], u["job"], u["level"], u["exp"], u["judge_points"],
                     *[u["stats"][s] if s in u["stats"] else u[s.lower()] for s in SHOWN],
                     f"{sum(a['mastered'] for a in ab)}/{len(ab)}" if ab else "n/a"])
    doc.table(["Name", "Race", "Job", "Lv", "EXP", "JP", "HP", "MP", *SHOWN[2:], "Mastered"],
              rows, numeric=range(3, 14))


def units(doc, d):
    doc.heading(2, "Unit dossiers", "units")
    doc.para("Each job table lists every ability that job can teach. “Within reach” means an item "
             "already in your inventory teaches it and the unit has not mastered it.")
    items = {i["name"]: i for i in d["inventory"]}
    for u in d["units"]:
        doc.heading(3, f"{u['name']} · level {u['level']} {u['race']} {u['job']}", f"unit-{u['slot']}")
        stats = " · ".join(f"{s} {u['stats'][s] if s in u['stats'] else u[s.lower()]}" for s in SHOWN)
        doc.para(f"{stats} · EXP {u['exp']} · JP {u['judge_points']}")
        doc.para(f"Commands: {', '.join(u['command_sets']) or 'none'}. "
                 f"Reaction: {u['reaction']}. Support: {u['support']}. Combo: {u['combo']}.")
        odd = [f"{e} {v}" for e, v in u["elements"].items() if v != "normal"]
        doc.para(f"Elements: {', '.join(odd) if odd else 'all normal'}.")
        gear = []
        for name in u["equipment"]:
            i = items.get(name)
            if i:
                bonus = ", ".join(f"{k} {i[k]:+d}" for k in ITEM_STATS if i[k])
                gear.append([name, i["type"], bonus or "none"])
        doc.table(["Equipped", "Type", "Stat values"], gear)
        if not u["jobs"]:
            doc.para("This unit's job has its own command set, which the decoder does not read.")
            continue
        rows_md, rows_html, reach = [], [], {}
        for j in u["jobs"]:
            ab = j["abilities"]
            done = sum(a["mastered"] for a in ab)
            chips = []
            for a in ab:
                state = "m" if a["mastered"] else "p" if a["ap"] else "o"
                title = f"{a['kind']} · {a['ap']}/{a['cost']} AP"
                label = a["name"] + (f" {a['ap']}/{a['cost']}" if state == "p" else "")
                chips.append(f'<span class="chip {state}" title="{title}">{escape(label)}</span>')
            pick = lambda s: ", ".join(
                a["name"] + (f" ({a['ap']}/{a['cost']})" if s == "p" else "")
                for a in ab
                if ("m" if a["mastered"] else "p" if a["ap"] else "o") == s) or "none"
            rows_md.append(f"| {j['job']} | {done}/{len(ab)} | {pick('m')} | {pick('p')} | {pick('o')} |")
            rows_html.append(f"<tr><th>{escape(j['job'])}<br>{bar(done, len(ab))}</th>"
                             f"<td>{''.join(chips)}</td></tr>")
            for a in ab:
                if not a["mastered"]:
                    for i in d["inventory"]:
                        if any(t["race"] == u["race"] and t["job"] == j["job"] and t["ability"] == a["name"]
                               for t in i["teaches"]):
                            reach.setdefault(f"{a['name']} ({j['job']})", []).append(i["name"])
        doc.both("\n".join(["| Job | Mastered | Abilities mastered | In progress (AP) | Not started |",
                            "|---|---|---|---|---|", *rows_md]) + "\n",
                 f'<details{" open" if u["slot"] <= 6 else ""}><summary>Abilities by job</summary>'
                 f'<table class="jobs">{"".join(rows_html)}</table></details>')
        if reach:
            lines = [[k, ", ".join(v)] for k, v in reach.items()]
            doc.both(f"**Within reach ({len(lines)}):** "
                     + "; ".join(f"{k} from {v}" for k, v in lines) + "\n",
                     f"<details><summary>Within reach: {len(lines)} abilities</summary><table>"
                     + "".join(f"<tr><th>{escape(k)}</th><td>{escape(v)}</td></tr>" for k, v in lines)
                     + "</table></details>")


def world(doc, d):
    doc.heading(2, "World map", "map")
    doc.para("Where each area symbol sits. Positions come from the save; the layout of the 30 "
             "positions follows a community diagram, and roads between them are not drawn.")
    nodes = []
    for a in d["world_map"]:
        if a["position"] not in MAP_XY:
            continue
        x, y = MAP_XY[a["position"]]
        x, y = 60 + x * 98, 36 + y * 76
        words = a["area"].split()
        label = "".join(f'<tspan x="{x}" dy="{0 if n == 0 else 13}">{escape(w)}</tspan>'
                        for n, w in enumerate(words))
        nodes.append(f'<circle class="f{a["flag"]}" cx="{x}" cy="{y}" r="15"/>'
                     f'<text class="num" x="{x}" y="{y + 4}">{a["position"]}</text>'
                     f'<text x="{x}" y="{y + 30}">{label}</text>')
    rows = [[a["position"], a["area"], "yes" if a["freed"] else "no"] for a in sorted(d["world_map"], key=lambda a: a["position"])]
    doc.html.append('<div class="scroll"><svg viewBox="0 0 1100 690" role="img" '
                    'aria-label="World map placement">' + "".join(nodes) + "</svg></div>")
    doc.para(f"{sum(a['freed'] for a in d['world_map'])} areas are freed (filled circles on the map).")
    doc.table(["Position", "Area", "Freed"], rows, numeric=(0,))


def quests(doc, d):
    doc.heading(2, "Quest list", "quests")
    doc.para(f"The {len(d['quests'])} entries in the clan's quest list at the time of saving. "
             "For a quest on offer, Days is how long it stays. For one waiting to return, it is the "
             "countdown until the entry is dropped. "
             "Needs is the number of days, battles or enemies the mission asks for, or what remains "
             "once accepted.")
    doc.table(["Quest", "Status", "Needs", "Days", "Item rewards", "Law card rewards"],
              [[q["name"], q["status"], q["clear_count"] or "-", q["days_left"] if q["days_left"] is not None else "no limit",
                ", ".join(q["reward_items"]) or "none",
                ", ".join(q["law_cards"]) or "none"] for q in d["quests"]])


def armory(doc, d):
    doc.heading(2, "Armory and supplies", "armory")
    inv = d["inventory"]
    doc.para(f"{sum(i['total'] for i in inv):,} pieces across {len(inv)} distinct items. At the ROM's "
             f"listed sell prices the lot is worth {sum(i['sell'] * i['total'] for i in inv):,} gil.")
    order = list(dict.fromkeys(i["type"] for i in sorted(inv, key=lambda i: i["id"])))
    for kind in order:
        group = sorted((i for i in inv if i["type"] == kind), key=lambda i: i["id"])
        doc.heading(3, f"{kind} ({len(group)})", "type-" + re.sub(r"\W+", "-", kind.lower()))
        used = [k for k in ITEM_STATS if any(i[k] for i in group)]
        doc.table(["Item", "Own", "Worn", "Sell", *[k.title() for k in used], "Teaches"],
                  [[i["name"], i["total"], i["equipped"], i["sell"], *[i[k] for k in used],
                    "; ".join(f"{t['ability']} ({t['race']} {t['job']})" for t in i["teaches"]) or "none"]
                   for i in group], numeric=range(1, 4 + len(used)))

    missing = d["equipment_not_in_inventory"]
    doc.heading(2, f"Not in the armory ({len(missing)})", "missing")
    doc.para("Equipment in the ROM that is not in the inventory now. This does not show whether "
             "you ever owned it.")
    doc.table(["Type", "Items"], [[k, ", ".join(i["name"] for i in missing if i["type"] == k)]
                                  for k in dict.fromkeys(i["type"] for i in missing)])


def collections(doc, d):
    doc.heading(2, "Mission items", "mission-items")
    counts = Counter(d["mission_items"])
    doc.para(f"{len(d['mission_items'])} of 64 slots filled.")
    doc.table(["Item", "Count"], sorted(counts.items()), numeric=(1,))
    doc.heading(2, "Monster bank")
    doc.para(f"{len(d['monster_bank'])} of 20 pens have data. A record with level 0 and zero stats "
             "has only its active marker set.")
    doc.table(["Pen", "Species", "Level", "Affection", "HP", "MP", "W.Atk", "W.Def", "M.Pow", "M.Res"],
              [[m["pen"], m["species"], m["level"], m["affection"], *m["stats"].values()]
               for m in d["monster_bank"]], numeric=(0, *range(2, 10)))


def save_file(doc, save, own=True):
    d = save["latest"]
    u = d["undecoded"]
    c = save["copy"]
    doc.heading(2, "Not yet decoded", "not-decoded")
    done = u["nonzero_bytes"] - u["unexplained_bytes"]
    by = Counter()
    for e in u["entries"]:
        by[e["status"]] += e["count"]
    doc.para(f"Of the {u['nonzero_bytes']:,} non-zero bytes in the save, {done:,} "
             f"({done / u['nonzero_bytes']:.0%}) are decoded. The other {u['unexplained_bytes']:,} are "
             "listed below with what is known about each. Zero bytes are not counted.")
    doc.table(["Status", "Bytes", "Meaning"], [
        ["Working data", by["Working data"], "The game's own bookkeeping, not a record of play"],
        ["Likely purpose", by["Likely purpose"], "A lead from the game code or a community source; values not decoded"],
        ["Unresolved", by["Unresolved"], "No confirmed meaning"],
    ], numeric=(1,))
    doc.table(["Where", "Status", "Bytes", "What is known"],
              [[e["where"], e["status"], e["count"], e["note"]] for e in u["entries"]], numeric=(2,))
    doc.para(f"{u['other_flags_set']} set event flags are still unnamed.")
    raw = [e for e in u["entries"] if e["bytes"]]
    doc.both("```\n" + "\n".join(f"{e['where']}\n  {e['bytes']}" for e in raw) + "\n```\n",
             "".join(f"<details><summary>Raw bytes: {e['where']}</summary><pre>{e['bytes']}</pre></details>"
                     for e in raw))
    doc.heading(2, "Inside the save file", "save-file")
    doc.table(["Header sector", "Sector chain", "Write counter", "Checksum"],
              [[c["sector"], ", ".join(map(str, c["chain"])), c["counter"],
                "ok" if c["crc_ok"] else "does not match"]], numeric=(0, 2))
    if own:
        doc.para("The file also holds a quicksave, a snapshot of a battle in progress. The data "
                 "tables do not use it. The battle screenshot and the notes on resuming play do.")
    else:
        doc.para("Quicksaves are not read. This report comes from the newest ordinary save.")


CSS = """
:root{--bg:#f4efe3;--card:#fffdf7;--ink:#26211a;--mute:#756b5a;--line:#ddd2bb;--accent:#1f5f5b;--gold:#a87b1f}
@media (prefers-color-scheme:dark){:root{--bg:#15171a;--card:#1d2024;--ink:#e8e2d4;--mute:#9a9281;--line:#343840;--accent:#6fc3b8;--gold:#dcae52}}
*{box-sizing:border-box}
body{margin:0 auto;max-width:1180px;padding:24px;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,sans-serif}
h1,h2,h3{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;line-height:1.2}
h1{font-size:3.2rem;margin:.1em 0}
h2{font-size:1.9rem;margin:2.4em 0 .6em;border-bottom:3px double var(--gold);padding-bottom:.2em}
h3{font-size:1.25rem;margin:2em 0 .4em;color:var(--accent)}
a{color:var(--accent)}
header{background:var(--card);border:1px solid var(--line);border-top:6px solid var(--gold);border-radius:8px;padding:28px}
.kicker{margin:0;text-transform:uppercase;letter-spacing:.18em;font-size:.75rem;color:var(--mute)}
dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:20px 0 0}
dl div{border-left:3px solid var(--accent);padding-left:10px}
dt{font-size:.72rem;text-transform:uppercase;letter-spacing:.1em;color:var(--mute)}
dd{margin:0;font-size:1.5rem;font-variant-numeric:tabular-nums}
.screens{display:flex;flex-wrap:wrap;justify-content:center;gap:18px}
.screens figure{margin:0;width:min(480px,100%)}
.screens img{display:block;width:100%;height:auto;image-rendering:pixelated;border:1px solid var(--line);border-radius:6px}
.screens figcaption{font-size:.85rem;color:var(--mute);margin-top:4px}
nav{display:flex;flex-wrap:wrap;gap:6px 18px;margin:18px 0}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;background:var(--card);margin:.6em 0;font-size:.9rem}
th,td{border:1px solid var(--line);padding:5px 9px;text-align:left;vertical-align:top}
thead th{font-size:.75rem;text-transform:uppercase;letter-spacing:.06em;color:var(--mute)}
.n{text-align:right;font-variant-numeric:tabular-nums}
.jobs th{width:150px;white-space:nowrap}
.chip{display:inline-block;margin:2px;padding:1px 8px;border-radius:99px;border:1px solid var(--line);color:var(--mute);font-size:.82rem}
.chip.m{background:var(--accent);border-color:var(--accent);color:var(--card)}
.chip.p{border-color:var(--gold);color:var(--gold);font-weight:600}
.bar{display:inline-block;width:80px;height:6px;background:var(--line);border-radius:3px;overflow:hidden;margin-right:6px}
.bar i{display:block;height:100%;background:var(--accent)}
details{margin:.6em 0}summary{cursor:pointer;color:var(--accent);font-weight:600}
pre{background:var(--card);border:1px solid var(--line);padding:10px;white-space:pre-wrap;word-break:break-all;font-size:.78rem}
code{font-size:.9em}
svg{min-width:900px;width:100%;background:var(--card);border:1px solid var(--line);border-radius:8px}
svg circle{fill:var(--card);stroke:var(--gold);stroke-width:2}
svg circle.f3{fill:var(--gold)}
svg text{fill:var(--ink);font-size:12px;text-anchor:middle}
svg .num{font-weight:700;font-size:11px}
"""


def build(save, appendix=None):
    """(Markdown, HTML) for a decoded save.

    With an appendix this is the full report on the save in input/, screenshots
    and notes included. Without one it holds only what decoding the file gives.
    """
    d, own = save["latest"], appendix is not None
    doc = Doc()
    hero(doc, d)
    if own:
        doc.both("Have a save of your own? [Build a report from it](tool/index.html).\n",
                 '<p>Have a save of your own? <a href="tool/">Build a report from it</a>.</p>')
    nav_at = len(doc.html)
    for section in ([screens, resume] if own else []) + [career, clan, rewards, roster, units, world]:
        section(doc, d)
    missions(doc, d, own)
    uncounted(doc, d)
    quests(doc, d)
    in_force(doc, d, own)
    for section in (laws, armory, collections):
        section(doc, d)
    save_file(doc, save, own)

    if own:
        import markdown
        doc.toc.append(("appendix", "Appendix"))
        doc.both(appendix, '<section id="appendix">'
                 + markdown.markdown(appendix, extensions=["tables", "fenced_code"]) + "</section>")

    nav = "<nav>" + "".join(f'<a href="#{a}">{escape(t)}</a>' for a, t in doc.toc) + "</nav>"
    doc.html.insert(nav_at, nav)
    page = ('<!doctype html><html lang="en"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>FFTA</title><style>{CSS}</style><body>"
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
