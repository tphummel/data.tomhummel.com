#!/usr/bin/env python3
"""Build the shelf page (index.html) from games.json.

Usage: python3 build.py          # writes index.html, fails if a claim is missing from its report

Every stat, play time and "one away" item in games.json must appear in that game's report.md,
so the shelf cannot quietly disagree with the reports after one is decoded again.
"""
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
STATIC = HERE.parent
GOLDEN = 137.508

CSS = """
:root{--bg:#f2efe8;--card:#fffdf8;--ink:#23201c;--mute:#726a5e;--line:#dbd3c2;--accent:#b4521f;--gold:#2f6f62;--l:42%}
@media (prefers-color-scheme:dark){:root{--bg:#12151a;--card:#1b1f26;--ink:#e6e2d8;--mute:#958f82;--line:#333945;--accent:#f08a4b;--gold:#63c3ad;--l:62%}}
*{box-sizing:border-box}
body{margin:0 auto;max-width:1180px;padding:24px;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,sans-serif}
h1,h2,h3{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;line-height:1.2}
h1{font-size:2.8rem;margin:.1em 0}
h2{font-size:1.8rem;margin:2.2em 0 .6em;border-bottom:3px double var(--accent);padding-bottom:.2em}
a{color:var(--accent)}
header.top{background:var(--card);border:1px solid var(--line);border-top:6px solid var(--accent);border-radius:8px;padding:28px}
.kicker{margin:0;text-transform:uppercase;letter-spacing:.18em;font-size:.75rem;color:var(--mute)}
.lede{max-width:46em;margin:.4em 0 0;color:var(--mute)}
dl.strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:20px 0 0}
dl.strip div{border-left:3px solid var(--gold);padding-left:10px}
dt{font-size:.72rem;text-transform:uppercase;letter-spacing:.1em;color:var(--mute)}
dd{margin:0;font-size:1.5rem;font-variant-numeric:tabular-nums}
.controls{display:flex;flex-wrap:wrap;gap:8px 18px;align-items:center;margin:22px 0 14px}
.controls .chips{display:flex;flex-wrap:wrap;gap:6px}
.controls button,.controls select{font:inherit;font-size:.85rem;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:99px;padding:3px 12px;cursor:pointer}
.controls button[aria-pressed=true]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.controls label{font-size:.85rem;color:var(--mute)}
.controls select{border-radius:6px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:18px;list-style:none;margin:0;padding:0}
.card{--c:hsl(var(--h) 55% var(--l));position:relative;background:var(--card);border:1px solid var(--line);border-bottom:5px solid var(--c);border-radius:6px 6px 14px 14px;overflow:hidden;display:flex;flex-direction:column}
.card[hidden]{display:none}
.card .shot{display:block;background:#000;border-bottom:1px solid var(--line)}
.card .shot img{display:block;width:100%;height:auto;aspect-ratio:3/2;object-fit:cover;image-rendering:pixelated}
.card .body{padding:12px 14px 14px;display:flex;flex-direction:column;gap:8px;flex:1}
.card h3{margin:0;font-size:1.08rem}
.card h3 a{color:var(--ink);text-decoration:none}
.card h3 a::after{content:"";position:absolute;inset:0}
.card h3 a:hover,.card h3 a:focus-visible{text-decoration:underline}
.tags{display:flex;flex-wrap:wrap;gap:6px;font-size:.72rem;text-transform:uppercase;letter-spacing:.08em}
.tag{border:1px solid var(--line);border-radius:4px;padding:0 6px;color:var(--mute)}
.badge{border-radius:99px;padding:0 9px;border:1.5px solid var(--c);color:var(--ink);font-weight:600}
.badge.finished,.badge.maxed{background:var(--c);color:#fff}
.badge.nearly{border-style:double;border-width:3px}
.badge.started{border-style:dotted}
.badge.used{border-style:dashed;color:var(--mute)}
.card dl{margin:0;display:grid;grid-template-columns:1fr auto;gap:2px 10px;font-size:.84rem}
.card dt{font-size:.84rem;text-transform:none;letter-spacing:0;color:var(--mute)}
.card dd{font-size:.84rem;text-align:right;font-variant-numeric:tabular-nums}
.note{margin:0;font-size:.82rem;color:var(--mute);font-style:italic}
.time{margin:auto 0 0;font-size:.8rem;color:var(--mute)}
.bars{list-style:none;margin:0;padding:0;display:grid;gap:5px}
.bars li{display:grid;grid-template-columns:minmax(120px,260px) 1fr 5.5em;gap:10px;align-items:center;font-size:.85rem}
.bars .bar{height:14px;border-radius:2px;background:var(--line);position:relative}
.bars .bar i{position:absolute;inset:0 auto 0 0;border-radius:2px;background:hsl(var(--h) 55% var(--l))}
.bars .v{text-align:right;font-variant-numeric:tabular-nums;color:var(--mute)}
.bars a{color:var(--ink);text-decoration:none}.bars a:hover{text-decoration:underline}
.close{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:10px}
.close li{background:var(--card);border:1px solid var(--line);border-left:5px solid hsl(var(--h) 55% var(--l));border-radius:4px;padding:8px 12px;font-size:.9rem}
.close small{display:block;color:var(--mute)}
footer{margin-top:3em;font-size:.82rem;color:var(--mute)}
@media (max-width:560px){.bars li{grid-template-columns:1fr 4.5em}.bars .bar{grid-column:1/-1;order:3}}
"""

JS = """
(function(){
var grid=document.getElementById('grid'),cards=[].slice.call(grid.children),btns=[].slice.call(document.querySelectorAll('[data-filter]')),sel=document.getElementById('sort');
var sorts={shelf:function(a,b){return a.dataset.i-b.dataset.i},
hours:function(a,b){return b.dataset.hours-a.dataset.hours||a.dataset.i-b.dataset.i},
title:function(a,b){return a.dataset.title.localeCompare(b.dataset.title)},
status:function(a,b){return a.dataset.rank-b.dataset.rank||a.dataset.i-b.dataset.i}};
function apply(){var f=document.querySelector('[data-filter][aria-pressed=true]').dataset.filter;
cards.forEach(function(c){c.hidden=f!=='all'&&c.dataset.status!==f});
cards.sort(sorts[sel.value]).forEach(function(c){grid.appendChild(c)});
var n=cards.filter(function(c){return !c.hidden}).length;document.getElementById('count').textContent=n+' shown'}
btns.forEach(function(b){b.addEventListener('click',function(){btns.forEach(function(x){x.setAttribute('aria-pressed',x===b)});apply()})});
sel.addEventListener('change',apply);apply();
})();
"""


def hours(text):
    """'26:45:57' -> hours. Two parts are hours and minutes, as Mario & Luigi shows them."""
    if not text:
        return 0.0
    p = [int(x) for x in text.split(":")]
    h, m, s = (p + [0])[:3] if len(p) == 2 else p
    return h + m / 60 + s / 3600


def esc(x):
    return html.escape(str(x))


def shown(v):
    """Some reports write 9/10 and others 9 of 10; the shelf always says 9 of 10."""
    return re.sub(r"(?<=\d)/(?=\d)", " of ", v)


def load():
    data = json.loads((HERE / "games.json").read_text())
    problems = []
    for g in data["games"]:
        report = STATIC / g["path"] / "report.md"
        if not report.exists():
            problems.append(f"{g['path']}: no report.md")
            continue
        text = report.read_text()
        claims = [v for _, v in g["stats"]] + ([g["time"]] if g.get("time") else [])
        problems += [f"{g['path']}: {c!r} is not in report.md" for c in claims if c not in text]
        if not (STATIC / g["path"] / g["image"]).exists():
            problems.append(f"{g['path']}: image {g['image']} is missing")
    paths = {g["path"] for g in data["games"]}
    for c in data["close"]:
        if c["game"] not in paths:
            problems.append(f"close: unknown game {c['game']}")
        elif c["evidence"] not in (STATIC / c["game"] / "report.md").read_text():
            problems.append(f"{c['game']}: {c['evidence']!r} is not in report.md")
    return data, problems


def render(data):
    games, statuses = data["games"], data["statuses"]
    order = list(statuses)
    hue = {g["path"]: round(i * GOLDEN % 360) for i, g in enumerate(games)}
    title_of = {g["path"]: g["title"] for g in games}
    counts = {k: sum(g["status"] == k for g in games) for k in statuses}
    timed = sorted((g for g in games if g.get("time")), key=lambda g: -hours(g["time"]))
    total = sum(hours(g["time"]) for g in timed)
    done = counts["finished"] + counts["maxed"]
    strip = [("Cartridges decoded", len(games)), ("Finished or maxed out", done),
             ("One thing from done", counts["nearly"]),
             ("Hours on the headline saves", f"{total:,.0f}")]

    cards = []
    for i, g in enumerate(games):
        href = f"/{g['path']}/"
        stats = "".join(f"<dt>{esc(k)}</dt><dd>{esc(shown(v))}</dd>" for k, v in g["stats"])
        time = (f'<p class="time">{esc(g["time"])} on the clock</p>' if g.get("time") else "")
        note = f'<p class="note">{esc(g["note"])}</p>' if g.get("note") else ""
        cards.append(
            f'<li class="card" style="--h:{hue[g["path"]]}" data-i="{i}" data-status="{g["status"]}" '
            f'data-rank="{order.index(g["status"])}" data-hours="{hours(g.get("time")):.3f}" '
            f'data-title="{esc(g["title"])}">'
            f'<span class="shot"><img src="/{g["path"]}/{g["image"]}" width="240" height="160" loading="lazy" '
            f'alt="{esc(g["title"])}, from the game running the decoded save"></span>'
            f'<div class="body"><h3><a href="{href}">{esc(g["title"])}</a></h3>'
            f'<div class="tags"><span class="tag">{g["console"]}</span>'
            f'<span class="tag badge {g["status"]}">{esc(statuses[g["status"]])}</span></div>'
            f'<dl>{stats}</dl>{note}{time}</div></li>')

    chips = ['<button type="button" data-filter="all" aria-pressed="true">All ' + str(len(games)) + "</button>"] + [
        f'<button type="button" data-filter="{k}" aria-pressed="false">{esc(v)} {counts[k]}</button>'
        for k, v in statuses.items() if counts[k]]

    top = max(hours(g["time"]) for g in timed)
    bars = "".join(
        f'<li style="--h:{hue[g["path"]]}"><a href="/{g["path"]}/">{esc(g["title"])}</a>'
        f'<span class="bar" role="img" aria-label="{hours(g["time"]):.1f} hours"><i style="width:{hours(g["time"]) / top * 100:.1f}%"></i></span>'
        f'<span class="v">{esc(g["time"])}</span></li>' for g in timed)
    close = "".join(
        f'<li style="--h:{hue[c["game"]]}">{esc(c["text"])}<small><a href="/{c["game"]}/">{esc(title_of[c["game"]])}</a></small></li>'
        for c in data["close"])

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>The Game Boy shelf</title>
<link rel="canonical" href="https://data.tomhummel.com/report/adhoc/game-boy/">
<meta name="description" content="Every Game Boy save report in one place: what is finished, what is one thing from done, and where the hours went.">
<style>{CSS}</style></head><body>
<header class="top"><p class="kicker">Game Boy, Game Boy Color and Game Boy Advance</p>
<h1>The shelf</h1>
<p class="lede">Each cartridge here was read straight from its save file. Pick one for its full report; the
screenshots are the game running that save.</p>
<dl class="strip">{"".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in strip)}</dl></header>

<h2 id="cartridges">Cartridges</h2>
<div class="controls"><div class="chips" role="group" aria-label="Filter by status">{"".join(chips)}</div>
<label>Sort <select id="sort"><option value="shelf">Shelf order</option><option value="hours">Most hours</option>
<option value="status">Status</option><option value="title">Title</option></select></label>
<span id="count" class="kicker" aria-live="polite"></span></div>
<ul class="grid" id="grid">{"".join(cards)}</ul>

<h2 id="hours">Where the hours went</h2>
<p class="lede">Play time on each game's headline save, for the {len(timed)} games whose save records it. Other files on the same cartridges are not counted.</p>
<ul class="bars">{bars}</ul>

<h2 id="one-more">One more thing</h2>
<p class="lede">Games that are a single item, or a handful, short of done.</p>
<ul class="close">{close}</ul>

<footer>Game artwork belongs to its publishers. Built by <code>static/shelf/build.py</code> from <code>games.json</code>;
every figure on this page is checked against the game's report when the page is built.</footer>
<script>{JS}</script></body></html>
"""


def main():
    data, problems = load()
    if problems:
        print("\n".join(problems), file=sys.stderr)
        sys.exit(1)
    (HERE / "index.html").write_text(render(data))
    print(f"wrote index.html: {len(data['games'])} games, all claims found in their reports")


if __name__ == "__main__":
    main()
