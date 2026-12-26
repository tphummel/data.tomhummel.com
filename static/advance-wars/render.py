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
TITLE = "Advance Wars"
CSS = """
:root{--bg:#f2efe8;--card:#fffdf8;--ink:#23201c;--mute:#726a5e;--line:#dbd3c2;--accent:#c23b22;--gold:#3556a8}
@media (prefers-color-scheme:dark){:root{--bg:#12151a;--card:#1b1f26;--ink:#e6e2d8;--mute:#958f82;--line:#333945;--accent:#ff7a5c;--gold:#8aa8ff}}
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
table{border-collapse:collapse;width:100%;background:var(--card);margin:.6em 0;font-size:.9rem;font-variant-numeric:tabular-nums}
th,td{border:1px solid var(--line);padding:5px 9px;text-align:left;vertical-align:top}
thead th{font-size:.75rem;text-transform:uppercase;letter-spacing:.06em;color:var(--mute)}
.screens{display:flex;flex-wrap:wrap;justify-content:center;align-items:flex-start;gap:18px}
.screens figure{margin:0;width:min(480px,100%)}
.screens img{display:block;width:100%;height:auto;image-rendering:pixelated;border:1px solid var(--line);border-radius:6px}
figcaption{font-size:.85rem;color:var(--mute);margin-top:4px}
svg.map{display:block;width:100%;max-width:720px;height:auto;margin:.6em auto;border:1px solid var(--line);border-radius:6px}
details{margin:.6em 0}summary{cursor:pointer;color:var(--accent);font-weight:600}
pre{background:var(--card);border:1px solid var(--line);padding:10px;overflow-x:auto;font-size:.8rem}
code{font-size:.9em;overflow-wrap:anywhere}
"""
# terrain code: (name, fill, mark)
TERRAIN = {1: ("Plain", "#a9d86e", ""), 2: ("River", "#6fc3e8", ""), 3: ("Mountain", "#b08a55", "▲"),
           4: ("Wood", "#3f9b4a", "♣"), 5: ("Road", "#b9b9ad", ""), 6: ("City", "", "C"), 7: ("Sea", "#3f6fd1", ""),
           8: ("HQ", "", "H"), 10: ("Airport", "", "A"), 11: ("Port", "", "P"), 12: ("Bridge", "#cfc7a8", ""),
           13: ("Shoal", "#e8d79a", ""), 14: ("Base", "", "B"), 19: ("Reef", "#3f6fd1", "∴")}
SIDES = {0: ("neutral", "#eeeeee"), 1: ("red", "#e0442c"), 2: ("blue", "#2c55d8"), 3: ("green", "#1d8a4e"),
         4: ("yellow", "#d8a200")}
CODES = {"Infantry": "In", "Mech": "Me", "Md Tank": "MT", "Tank": "Tk", "Recon": "Rc", "APC": "AP", "Artlry": "Ar",
         "Rockets": "Rk", "A-Air": "AA", "Missiles": "Ms", "Fighter": "Fi", "Bomber": "Bo", "B Cptr": "BC",
         "T Cptr": "TC", "B Ship": "BS", "Cruiser": "Cr", "Lander": "La", "Sub": "Su"}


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

    def fold(self, summary, head, rows):
        self.raw(f"<details><summary>{html.escape(summary)}</summary>", f"**{summary}**")
        self.table(head, rows)
        self.raw("</details>")


def svg(battle):
    w, h, cells = battle["width"], battle["height"], bytes.fromhex(battle["terrain"])
    size = 20
    out = [f'<svg class="map" viewBox="0 0 {w * size} {h * size}" role="img" aria-label="Map of {html.escape(battle["map"])}" '
           'font-family="system-ui,sans-serif" text-anchor="middle" font-weight="700">']
    for i, code in enumerate(cells):
        x, y = i % w * size, i // w * size
        name, fill, mark = TERRAIN.get(code & 0x1F, ("?", "#f0f", "?"))
        ink = "rgba(0,0,0,.45)" if code != 19 else "#cfe0ff"
        if not fill:
            fill = SIDES[code >> 5][1]
            ink = "#333" if code >> 5 == 0 else "#fff"
        out.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" fill="{fill}"/>')
        if mark:
            out.append(f'<text x="{x + 10}" y="{y + 15}" font-size="13" fill="{ink}">{mark}</text>')
    for army in battle["armies"]:
        for u in army["units"]:
            if u["aboard"] or u["x"] >= w or u["y"] >= h:
                continue
            x, y = u["x"] * size + 10, u["y"] * size + 10
            label = html.escape(f'{u["type"]}, {u["hp"]} HP')
            out.append(f'<g><title>{label}</title><circle cx="{x}" cy="{y}" r="9.3" fill="{SIDES[army["army"]][1]}" '
                       f'stroke="#fff" stroke-width="1.6"/><text x="{x}" y="{y + 3.5}" font-size="9.5" fill="#fff">'
                       f'{CODES.get(u["type"], "?")}</text></g>')
    return "".join(out) + "</svg>"


def side(army):
    return f'{army["officer"]} ({SIDES[army["army"]][0]})'


def verdict(g):
    """One sentence on who was ahead when the battle was saved."""
    if len(g["armies"]) < 2:
        return ""
    you, rest = g["armies"][0], g["armies"][1:]
    them = max(rest, key=lambda a: a["value"])
    return (f'{you["officer"]} had {len(you["units"])} units worth {you["value"]:,} and {you["properties"]} properties; '
            f'{them["officer"]} had {len(them["units"])} units worth {them["value"]:,} and {them["properties"]} properties.')


def status(u):
    words = []
    if u["aboard"]:
        ship = u["carrier"]["type"] if "carrier" in u else None
        words.append(f'aboard {"an" if ship[0] == "A" else "a"} {ship}' if ship else "aboard")
    if u["cargo"]:
        words.append("carrying " + " and ".join(u["cargo"]))
    if u["capture"]:
        words.append(f'capturing, {u["capture"]} of 20')
    words += [w for key, w in (("moved", "moved"), ("submerged", "submerged")) if u[key]]
    return ", ".join(words) or "-"


def alliances(g):
    """"Andy + Sami against Max", or nothing when every army is on its own side."""
    teams = {}
    for a in g["armies"]:
        teams.setdefault(a["team"], []).append(a["officer"])
    if len(teams) == len(g["armies"]):
        return ""
    return " against ".join(" + ".join(t) for t in teams.values())


def settings(doc, g):
    r = g["rules"]
    weather = f'random ({r["weather"].lower()} when saved)' if r["random_weather"] else r["weather"]
    current = next((a for a in g["armies"] if a["army"] == g["turn"]), None)
    text = f'Saved on {side(current)}\'s turn. ' if current else ""
    if alliances(g):
        text += f'Alliances: {alliances(g)}. '
    text += (f'Rules: fog {"on" if r["fog"] else "off"}; weather {weather}; {g["funds_per_property"]:,} funds per '
             f'property; turn limit {r["turn_limit"] or "off"}; capture limit {r["capture_limit"] or "off"}; CO Power '
             f'{"on" if r["co_power"] else "off"}; animations {r["animations"]}. '
             f'{g["width"]}×{g["height"]} map, {g["neutral"]} neutral properties.')
    doc.para(text)


def battle_section(doc, label, g, heading=True):
    if heading:
        doc.heading(3, f'{label.replace(" battle", "")}: {g["map"]}, day {g["day"]}')
    if verdict(g):
        doc.para(verdict(g))
    doc.raw(svg(g))
    settings(doc, g)
    head = ["Army", "Officer", "Played by", "Team", "Funds", "Income per turn", "Income to date", "Properties",
            "Units", "Unit value", "Deployed", "Lost", "Power charge", "Powers used"]
    rows = [[SIDES[a["army"]][0], a["officer"], a["player"], a["team"], f'{a["funds"]:,}', f'{a["income"]:,}',
             f'{a["total_income"]:,}', a["properties"], len(a["units"]), f'{a["value"]:,}',
             sum(d["deployed"] for d in a["deployment"]), sum(d["lost"] for d in a["deployment"]),
             f'{a["power"]:,}', a["power_uses"]] for a in g["armies"]]
    if not alliances(g):        # team letters mean nothing when every army is on its own side
        head, rows = head[:3] + head[4:], [r[:3] + r[4:] for r in rows]
    doc.table(head, rows)
    for army in g["armies"]:
        doc.fold(f'{side(army)}: deployed and lost', ["Unit", "Deployed", "Lost", "On the map or aboard"],
                 [[d["type"], d["deployed"], d["lost"], d["alive"]] for d in army["deployment"]])
        doc.fold(f'{side(army)}: {len(army["units"])} units', ["Unit", "HP", "Fuel", "Ammo", "Column, row", "Status"],
                 [[u["type"], u["hp"], f'{u["fuel"]}/{u["max_fuel"]}',
                   f'{u["ammo"]}/{u["max_ammo"]}' if u["max_ammo"] else "-",
                   "-" if u["aboard"] else f'{u["x"] + 1}, {u["y"] + 1}', status(u)]
                  for u in army["units"]])


def campaign_section(doc, p):
    c = p["campaign"]
    doc.heading(2, "Campaign", "campaign")
    kind = "Advance Campaign" if c["advance"] else "Normal campaign"
    if c["mission_name"]:
        doc.para(f'The campaign position is {c["mission_name"]} ({kind}).')
    if p["unlocks"]["stage"] > 2 and p["campaign_score"]:
        doc.para(f'The Normal campaign has been finished, with a score of {p["campaign_score"]} points.')
    if p["advance_score"]:
        doc.para(f'The Advance Campaign has been finished, with a score of {p["advance_score"]} points.')
    elif any(r["ranks"] for r in p["ranks"]["advance"]):
        doc.para(f'The Advance Campaign has been started: {sum(bool(r["ranks"]) for r in p["ranks"]["advance"])} '
                 f'missions have a rank, and it is not finished.')
    run = lambda rows: [[e["name"], e["days"], e["score"]] for e in rows]
    if c["log"]:
        doc.heading(3, "The run in progress")
        doc.table(["Mission cleared", "Days", "Score"], run(c["log"]))
    if c["leftover_log"]:
        doc.heading(3, "Left over from earlier runs")
        doc.para("The game logs each cleared mission and overwrites the list from the top when a new campaign starts. "
                 "These entries sit beyond the current run's end marker, so they are from one or more earlier runs.")
        old, score = c["leftover_log"], p["campaign_score"]
        if score and old[-1]["mission"] == 32:       # reaches The Final Battle
            first = len(c["log"]) + 1
            length = first + len(old)
            doc.para(f'The list reaches the final mission, which suggests these are the last {len(old)} missions of one '
                     f'{length}-mission run. If that is the run that scored {score}, its first {first} missions, since written over, '
                     f'averaged about {round((score * length - sum(e["score"] for e in old)) / first)}.')
        doc.table(["Mission cleared", "Days", "Score"], run(old))
    doc.heading(3, "Best rank on each mission")
    normal, advance = p["ranks"]["normal"], p["ranks"]["advance"]
    show = lambda r: ", ".join(f"{o} {v}" for o, v in r["ranks"].items()) or "-"
    doc.table(["#", "Mission", "Normal", "Advance"],
              [[n["mission"] + 1, n["name"], show(n), show(a)] for n, a in zip(normal, advance)])
    doc.para("Some missions share a name because they are different versions of the same battle.")


def war_section(doc, p):
    doc.heading(2, "War Room", "war-room")
    played = [m for m in p["war_room"] if m["records"]]
    total = sum(len(m["records"]) for m in played)
    if not played:
        return doc.para("No War Room map has a record yet.")
    best = max((r["points"], m["map"], r["officer"]) for m in played for r in m["records"])
    doc.para(f"{len(played)} of {len(p['war_room'])} maps have a record, {total} records in all. "
             f"The best is {best[0]} points, by {best[2]} on {best[1]}.")
    doc.table(["Map", "1st", "2nd", "3rd", "4th", "5th"],
              [[m["map"]] + [f'{r["points"]} {r["officer"]}, day {r["days"]}' for r in m["records"]]
               + ["-"] * (5 - len(m["records"])) for m in p["war_room"]])
    counts = {}
    for m in played:
        for r in m["records"]:
            counts[r["officer"]] = counts.get(r["officer"], 0) + 1
    doc.table(["Officer", "Records held"], sorted(counts.items(), key=lambda x: -x[1]))


def unlock_section(doc, p):
    u, r = p["unlocks"], p["rank"]
    doc.heading(2, "Rank and unlocks", "unlocks")
    text = f'Rank {r["number"]}, {r["title"]}, on {p["rank_points"]} points.'
    if r["points_to_next"]:
        text += f' The next rank is {r["points_to_next"]} points away, and rank 1 is the top.'
    if r["insignia"]:
        text += " Insignia earned: " + ", ".join(r["insignia"]) + "."
    doc.para(text)
    doc.heading(3, "Officers")
    doc.table(["Officer", "Playable"], [[o["name"], "yes" if o["unlocked"] else "locked"] for o in u["officers"]])
    doc.heading(3, "Battle Maps shop")
    items = u["shop"]
    maps = [i for i in items if i["kind"] == "map"]
    left = [i for i in maps if i["state"] != "owned"]
    cost = sum(i["price"] for i in left)
    doc.para(f'{len(maps) - len(left)} of {len(maps)} maps bought. The other {len(left)} cost {cost} coins, and '
             f'{p["coins"]} are in hand. The shop shows two unbought maps from each group at a time.')
    words = {"on sale": "on sale now", "queued": "after buying others", "locked": "locked", "owned": "bought"}
    order = list(words)
    doc.table(["Item", "Coins", "State"], [[i["name"], i["price"], words[i["state"]]]
              for i in sorted(left, key=lambda i: order.index(i["state"]))])
    rest = [i for i in items if i["kind"] != "map"]
    doc.fold("Officers and modes sold in the shop", ["Item", "Coins", "State"],
             [[i["name"], i["price"], words[i["state"]]] for i in rest])
    doc.fold(f"Maps bought ({len(maps) - len(left)})", ["Map", "Coins"],
             [[i["name"], i["price"]] for i in maps if i["state"] == "owned"])


def history_section(doc, save):
    if not save["history"]:
        return
    doc.heading(2, "Older saves still on the cartridge", "history")
    doc.para("The game writes each save to a different flash sector, so sectors not yet reused still hold earlier "
             "ones. They are listed oldest first by write number; the cartridge has no clock, so they carry no dates.")

    def what(r):
        if "battle" in r:
            teams = alliances(r["battle"])
            return f'{r["map"]}, day {r["day"]}{f" ({teams})" if teams else ""}: ' + "; ".join(
                f'{a["officer"]} {len(a["units"])} units, {a["properties"]} {"property" if a["properties"] == 1 else "properties"}' for a in r["battle"]["armies"])
        if "coins" in r:
            return (f'{r["coins"]} coins, {r["rank_points"]} rank points, campaign at {r["mission"]}, '
                    f'{r["war_records"]} War Room records; {r["bytes_changed"]} bytes differ from today\'s')
        return "not decoded"

    doc.table(["Write", "What it holds", "Contents"], [[r["sequence"], r["name"], what(r)] for r in save["history"]])

    battles = [r for r in save["history"] if "battle" in r]
    runs = {}
    for r in battles:
        officers = tuple(a["officer"] for a in r["battle"]["armies"])
        runs.setdefault((r["name"], r["map"], officers), []).append(r)
    for (name, map_name, officers), rows in runs.items():
        if len({r["day"] for r in rows}) < 2:
            continue
        doc.heading(3, f"How the game on {map_name} developed")
        doc.table(["Write", "Day"] + [f"{o}: units, properties, lost, funds" for o in officers],
                  [[r["sequence"], r["day"]] + [f'{len(a["units"])}, {a["properties"]}, '
                   f'{sum(d["lost"] for d in a["deployment"])}, {a["funds"]:,}' for a in r["battle"]["armies"]]
                   for r in rows])
    for r in battles:
        label = f'Write {r["sequence"]}: {r["name"]}, {r["map"]}, day {r["day"]}'
        doc.raw(f"<details><summary>{html.escape(label)}</summary>", f"**{label}**")
        battle_section(doc, r["name"], r["battle"], heading=False)
        doc.raw("</details>")


def style_section(doc, save):
    """What the save says about how the player played."""
    p = save["profile"]
    doc.heading(2, "How you play", "style")

    # one row per game: the latest save of each map and line-up
    games = {}
    for label, g in ([(r["name"], r["battle"]) for r in save["history"] if "battle" in r] + list(save["battles"].items())):
        games[(label, g["map"], tuple(a["officer"] for a in g["armies"]))] = (label, g)
    records = [r["officer"] for m in p["war_room"] for r in m["records"]]
    versus = [a["officer"] for label, g in games.values() if label == "Vs. battle"
              for a in g["armies"] if a["player"] == "player"]
    doc.heading(3, "Officers you chose")
    doc.para("Some Vs. games had more than one player army, so not every choice there was necessarily yours.")
    doc.table(["Officer", "War Room records", "Vs. armies under player control"],
              [[o, records.count(o), versus.count(o)]
               for o in sorted(set(records + versus), key=lambda o: (-records.count(o) - versus.count(o), o))])

    # the saved battles with exactly one human army
    fights = []
    for label, g in save["battles"].items():
        yours = [a for a in g["armies"] if a["player"] == "player"]
        theirs = [a for a in g["armies"] if a["team"] != yours[0]["team"]] if len(yours) == 1 else []
        if theirs:
            fights.append((label.replace(" battle", ""), g, yours[0], theirs))
    if not fights:
        return
    total = lambda armies, key: sum(d[key] for a in armies for d in a["deployment"])
    spent = lambda armies: sum(d["lost"] * d["cost"] for a in armies for d in a["deployment"])
    share = lambda a, b: f"{a} of {b} ({a * 100 // b if b else 0}%)"
    doc.heading(3, "Losses in the saved battles")
    doc.para("Units fielded include any the map started with. Value lost is the full price of each unit destroyed.")
    doc.table(["Battle", "You lost", "Value you lost", "Opponent lost", "Value they lost"],
              [[f'{mode}: {g["map"]} ({you["officer"]})', share(total([you], "lost"), total([you], "deployed")),
                f'{spent([you]):,}', share(total(them, "lost"), total(them, "deployed")), f'{spent(them):,}']
               for mode, g, you, them in fights])
    for mode, g, you, them in fights:
        value, income = sum(a["value"] for a in them), sum(a["total_income"] for a in them)
        if you["value"] < value:
            doc.para(f'{g["map"]}: the other side had {value / max(you["value"], 1):.1f} times your unit value on '
                     f'the map, after earning {income / max(you["total_income"], 1):.1f} times your income over the '
                     f'battle. You had {you["funds"]:,} unspent.')

    kinds = {}
    for _, _, you, _ in fights:
        for d in you["deployment"]:
            k = kinds.setdefault(d["type"], [0, 0])
            k[0] += d["deployed"]
            k[1] += d["lost"]
    doc.heading(3, "What you field, and what you lose")
    wiped = [f"{name} ({n})" for name, (n, lost) in kinds.items() if n == lost and n >= 3]
    if wiped:
        doc.para("In these battles, every one of these was destroyed: " + ", ".join(wiped) + ".")
    doc.table(["Unit", "Fielded", "Lost"],
              [[name, n, share(lost, n)] for name, (n, lost) in sorted(kinds.items(), key=lambda k: -k[1][0])])

    shared = [m for m in p["war_room"] if len({r["officer"] for r in m["records"]}) > 1]
    if shared:
        doc.heading(3, "War Room maps you have won with more than one officer")
        doc.table(["Map", "Officer", "Fewest days", "Best score"],
                  [[m["map"], o, min(r["days"] for r in m["records"] if r["officer"] == o),
                    max(r["points"] for r in m["records"] if r["officer"] == o)]
                   for m in shared for o in dict.fromkeys(r["officer"] for r in m["records"])])


def build(save, appendix, screen=None):
    p = save["profile"]
    doc = Doc()
    played = sum(bool(m["records"]) for m in p["war_room"])
    ranked = sum(l["rank"] is not None for l in p["training"])
    officers = p["unlocks"]["officers"]
    stats = [("Player", p["name"]), ("Rank", f'{p["rank"]["number"]} {p["rank"]["title"]}'),
             ("Normal campaign", p["campaign_score"]), ("War Room", f"{played} of {len(p['war_room'])} maps"),
             ("Field Training", f"{ranked} of {len(p['training'])}"),
             ("Officers", f'{sum(o["unlocked"] for o in officers)} of {len(officers)}'), ("Coins", p["coins"]),
             ("Saves written", save["writes"])]
    doc.raw(f'<header><p class="kicker">Cartridge save report</p><h1>{TITLE}</h1><dl>'
            + "".join(f"<div><dt>{k}</dt><dd>{html.escape(str(v))}</dd></div>" for k, v in stats) + "</dl></header>",
            f"# {TITLE}\n\n" + " · ".join(f"**{k}:** {v}" for k, v in stats))
    if appendix:
        doc.raw('<p>Have a save of your own? <a href="tool/">Build a report from it</a>.</p>',
                "Have a save of your own? [Build a report from it](tool/index.html).")
    shots_file = HERE / "screens/captions.json"
    if screen and shots_file.exists():
        shots = json.loads(shots_file.read_text())
        doc.heading(2, "From the game")
        doc.raw('<div class="screens">' + "".join(
            f'<figure><img src="screens/{n}.png" width="480" height="320" alt="{html.escape(c)}">'
            f"<figcaption>{html.escape(c)}</figcaption></figure>" for n, c in shots)
            + '</div><p class="kicker">Game artwork © Nintendo / Intelligent Systems</p>',
            "\n\n".join(f"![{c}](screens/{n}.png)" for n, c in shots) + "\n\nGame artwork © Nintendo / Intelligent Systems.")

    if save["battles"]:
        doc.heading(2, "Where the saved battles stand", "battles")
        doc.para("The cartridge holds one suspended battle per mode. On the maps, circles are units (hover for HP) "
                 "and lettered squares are properties: H HQ, C city, B base, A airport, P port, in the owner's colour.")
        for label, g in save["battles"].items():
            battle_section(doc, label, g)
    if save["skipped_battles"]:
        doc.para("Not shown, because the map is not one of the game's own: " + ", ".join(save["skipped_battles"]) + ".")
    campaign_section(doc, p)
    war_section(doc, p)
    style_section(doc, save)

    doc.heading(2, "Field Training", "training")
    doc.table(["#", "Lesson", "Best rank"], [[i + 1, l["name"], l["rank"] or "-"] for i, l in enumerate(p["training"])])

    unlock_section(doc, p)
    doc.heading(2, "What is left", "left")
    rows = [["War Room maps with no record", ", ".join(m["map"] for m in p["war_room"] if not m["records"]) or "none"],
            ["Field Training below A", ", ".join(l["name"] for l in p["training"] if l["rank"] != "A") or "none"]]
    for label, key in (("Normal", "normal"), ("Advance", "advance")):
        missing = [r for r in p["ranks"][key] if not r["ranks"]]
        rows.append([f"{label} campaign missions with no rank",
                     f"{len(missing)} of {len(p['ranks'][key])}: " + ", ".join(f'{r["mission"] + 1} {r["name"]}' for r in missing)
                     if missing else "none"])
    locked = [o["name"] for o in officers if not o["unlocked"]]
    unbought = [i for i in p["unlocks"]["shop"] if i["kind"] == "map" and i["state"] != "owned"]
    rows.append(["Officers still locked", ", ".join(locked) or "none"])
    rows.append(["Maps still to buy", f'{len(unbought)}, for {sum(i["price"] for i in unbought)} coins'
                 if unbought else "none"])
    if screen and screen.get("designed_maps") == 0:
        rows.append(["Design Maps", "none saved"])
    doc.table(["", "Remaining"], rows)
    history_section(doc, save)

    if appendix and (HERE / "data/coverage.json").exists():
        c = json.loads((HERE / "data/coverage.json").read_text())
        total = sum(c["totals"].values())
        doc.heading(2, "Every byte", "bytes")
        doc.para(f"The save has {total:,} bytes that are neither 0x00 nor 0xFF. This is what each of them is.")
        doc.table(["Kind", "Bytes", "Share"], [[c["kinds"][k], f"{n:,}", f"{n * 100 / total:.1f}%"]
                                               for k, n in c["totals"].items()])
        doc.fold("Every region", ["Region", "Kind", "Bytes"],
                 [[r["name"], c["kinds"][r["kind"]], f'{r["bytes"]:,}'] for r in c["regions"]])

    doc.heading(2, "Save file", "save")
    good = sum(s["checksum_ok"] for s in save["sectors"])
    doc.table(["Item", "Value"], [["File", save["source"]], ["SHA-256", save["sha256"]],
                                  ["Sector checksums", f"{good} of {len(save['sectors'])} pass"],
                                  ["Highest write number", save["writes"]]])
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
    screen = json.loads((HERE / "input/screen.json").read_text())
    methods = HERE / "METHODOLOGY.md"
    md, page = build(save, methods.read_text() if methods.exists() else None, screen)
    (HERE / "report.md").write_text(md)
    (HERE / "index.html").write_text(page)
    import sys
    sys.path.insert(0, str(HERE.parent / "shared"))
    import reportkit
    reportkit.finish(HERE)
    print("wrote report.md and index.html")


if __name__ == "__main__":
    main()
