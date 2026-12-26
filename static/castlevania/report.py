"""Page writer and small helpers shared by the three Castlevania reports."""
import re
import base64
from html import escape
from pathlib import Path

CSS = """
:root{--bg:#f4efe3;--card:#fffdf7;--ink:#26211a;--mute:#756b5a;--line:#ddd2bb;--accent:#7a2230;--gold:#a87b1f}
@media (prefers-color-scheme:dark){:root{--bg:#15171a;--card:#1d2024;--ink:#e8e2d4;--mute:#9a9281;--line:#343840;--accent:#e08a93;--gold:#dcae52}}
*{box-sizing:border-box}
body{margin:0 auto;max-width:1000px;padding:24px;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,sans-serif}
h1,h2,h3{font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;line-height:1.2}
h1{font-size:2.8rem;margin:.1em 0}
h2{font-size:1.8rem;margin:2.2em 0 .6em;border-bottom:3px double var(--gold);padding-bottom:.2em}
h3{font-size:1.2rem;margin:1.8em 0 .4em;color:var(--accent)}
a{color:var(--accent)}
header{background:var(--card);border:1px solid var(--line);border-top:6px solid var(--gold);border-radius:8px;padding:28px}
.kicker{margin:0;text-transform:uppercase;letter-spacing:.18em;font-size:.75rem;color:var(--mute)}
dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:20px 0 0}
dl div{border-left:3px solid var(--accent);padding-left:10px}
dt{font-size:.72rem;text-transform:uppercase;letter-spacing:.1em;color:var(--mute)}
dd{margin:0;font-size:1.4rem;font-variant-numeric:tabular-nums}
nav{display:flex;flex-wrap:wrap;gap:6px 18px;margin:18px 0}
.scroll{overflow-x:auto}
#appendix table{display:block;overflow-x:auto}
code{overflow-wrap:anywhere}
table{border-collapse:collapse;width:100%;background:var(--card);margin:.6em 0;font-size:.9rem}
th,td{border:1px solid var(--line);padding:5px 9px;text-align:left;vertical-align:top}
th{font-size:.75rem;text-transform:uppercase;letter-spacing:.06em;color:var(--mute)}
.n{text-align:right;font-variant-numeric:tabular-nums}
pre{background:var(--card);border:1px solid var(--line);padding:10px;white-space:pre-wrap;font-size:.8rem}
svg{width:100%;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px}
svg .v{fill:#3f63b8}
svg .u{fill:var(--line)}
svg .s{fill:#c0392b}
svg .w{fill:#d4a017}
svg line{stroke:var(--ink);stroke-width:1.5}
svg line.d{stroke:var(--gold);stroke-width:1.5;stroke-dasharray:2 2}
svg circle{fill:var(--gold);stroke:var(--ink);stroke-width:1}
.screens{display:flex;flex-wrap:wrap;justify-content:center;gap:18px}
.screens figure{margin:0;width:min(480px,100%)}
.screens img{display:block;width:100%;height:auto;image-rendering:pixelated;border-radius:6px}
.screens figcaption{font-size:.85rem;color:var(--mute);margin-top:4px}
"""


def play_time(frames):
    """The GBA draws about 60 frames a second."""
    s = frames // 60
    return f"{s // 3600}:{s // 60 % 60:02}:{s % 60:02}"


def grid_cells(rom, at, rows):
    """A castle map in ROM: 64 columns of u16 per row, 0xFFFF where there is no room."""
    cells = {}
    for i in range(64 * rows):
        v = int.from_bytes(rom[at + 2 * i:at + 2 * i + 2], "little")
        if v != 0xFFFF:
            cells[(i % 64, i // 64)] = v
    return cells


def grid_edges(rom, at, cells):
    """Walls and doors. One nibble per cell, high nibble for even x: bits 2-3
    are the top edge, bits 0-1 the left edge; 0 open, 1 breakable, 2 door, 3 wall."""
    def nibble(x, y):
        b = rom[at + y * 32 + x // 2]
        return b & 15 if x & 1 else b >> 4

    out = []
    for x, y in sorted({(x + dx, y + dy) for x, y in cells for dx, dy in ((0, 0), (1, 0), (0, 1))}):
        if x > 63:
            continue
        n = nibble(x, y)
        for kind, line in ((n >> 2, (x, y, x + 1, y)), (n & 3, (x, y, x, y + 1))):
            if kind:
                out.append((*line, "d" if kind == 2 else "e"))
    return out


def visited_cells(data, rows=40, pair=0):
    """Saved map bits: two 32-column halves of `rows` rows, each row a pair of words."""
    return {(x, y) for x in range(64) for y in range(rows)
            if bit(data[((x >> 5) * rows + y) * 8 + 4 * pair:], x & 31)}


def plain(name):
    """A name with case and punctuation removed, for matching across sources."""
    return re.sub(r"[^a-z0-9]", "", name.lower())


def how_to_get(item, enemies, waiting=(), collected=()):
    """Where an item can still come from: waiting and collected are (name, place)."""
    ways = [f"lying in {place}" for what, place in waiting if plain(what) == plain(item)]
    droppers = list(dict.fromkeys(e["name"] for e in enemies if item in (e["drop1"], e["drop2"])))
    if droppers:
        ways.append("dropped by " + ", ".join(droppers))
    if not ways:
        taken = [place for what, place in collected if plain(what) == plain(item)]
        ways = [f"the copy in {taken[0]} is already collected" if taken else "no drop or placed copy found"]
    return "; ".join(ways)


def bit(data, i):
    return data[i // 8] >> (i % 8) & 1


def popcount(data):
    return sum(bin(b).count("1") for b in data)


class Doc:
    """Collects each block once and emits both Markdown and HTML."""

    def __init__(self, own=True):
        """own: the published report, with its link home; False for an uploaded save."""
        self.md, self.html, self.toc, self.nav_at, self.own = [], [], [], 0, own

    def hero(self, game, title, subtitle, facts):
        self.md.append(f"# {title}\n\n*{game} · {subtitle}*\n")
        self.md.append("\n".join(["| Field | Value |", "|---|---|"] + [f"| {k} | {v} |" for k, v in facts]) + "\n")
        self.html.append(
            ('<p><a href="/report/adhoc/game-boy/">← Game Boy</a></p>' if self.own else "")
            + f'<header><p class="kicker">{escape(game)}</p>'
            f"<h1>{escape(title)}</h1><p>{escape(subtitle)}</p><dl>"
            + "".join(f"<div><dt>{escape(k)}</dt><dd>{escape(str(v))}</dd></div>" for k, v in facts) + "</dl></header>")
        self.nav_at = len(self.html)

    def heading(self, level, title):
        anchor = re.sub(r"\W+", "-", title.lower()).strip("-")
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
        self.html.append(
            '<div class="scroll"><table><thead><tr>'
            + "".join(td("th", i, h) for i, h in enumerate(head)) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(td("td", i, c) for i, c in enumerate(r)) + "</tr>" for r in rows)
            + "</tbody></table></div>")

    def svg(self, label, cells, edges=(), markers=()):
        """A map: cells {(x, y): css class}, edges (x1, y1, x2, y2, class) in
        cell corners, markers (x, y, tooltip). Drawn in index.html only."""
        x0, y0 = min(x for x, _ in cells), min(y for _, y in cells)
        w, h = max(x for x, _ in cells) - x0 + 1, max(y for _, y in cells) - y0 + 1
        out = [f'<svg viewBox="-2 -2 {w * 10 + 4} {h * 10 + 4}" role="img" aria-label="{escape(label)}">']
        out += [f'<rect class="{c}" x="{(x - x0) * 10}" y="{(y - y0) * 10}" width="10" height="10"/>'
                for (x, y), c in cells.items()]
        out += [f'<line class="{c}" x1="{(a - x0) * 10}" y1="{(b - y0) * 10}" x2="{(d - x0) * 10}" '
                f'y2="{(e - y0) * 10}"/>' for a, b, d, e, c in edges]
        out += [f'<circle cx="{(x - x0) * 10 + 5}" cy="{(y - y0) * 10 + 5}" r="3.5"><title>{escape(tip)}</title></circle>'
                for x, y, tip in markers]
        self.md.append(f"*({label}: the map is drawn in index.html)*\n")
        self.html.append("".join(out) + "</svg>")

    def screens(self, here, captions):
        """"From the game": screens/NAME.png, embedded in index.html, linked from report.md."""
        self.heading(2, "From the game")
        figures = []
        for name, caption in captions:
            data = base64.b64encode((here / f"screens/{name}.png").read_bytes()).decode()
            self.md.append(f"![{caption}](screens/{name}.png)\n\n*{caption}*\n")
            figures.append(f'<figure><img src="data:image/png;base64,{data}" width="480" height="320" '
                           f'alt="{escape(caption)}"><figcaption>{escape(caption)}</figcaption></figure>')
        self.html.append('<div class="screens">' + "".join(figures) + "</div>")

    def output(self, title, appendix=None):
        """(markdown, html) for the whole report."""
        md, body, toc = list(self.md), list(self.html), list(self.toc)
        if appendix:
            import markdown  # only the published reports need it
            toc.append(("appendix", "Appendix"))
            md.append(appendix)
            body.append('<section id="appendix">'
                        + markdown.markdown(appendix, extensions=["tables", "fenced_code"]) + "</section>")
        body.insert(self.nav_at, "<nav>" + "".join(f'<a href="#{a}">{escape(t)}</a>' for a, t in toc) + "</nav>")
        return "\n".join(md), (
            '<!doctype html><html lang="en"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{escape(title)}</title><style>{CSS}</style><body>" + "\n".join(body) + "</body></html>\n")

    def write(self, here: Path, title):
        md, page = self.output(title, (here / "METHODOLOGY.md").read_text())
        (here / "report.md").write_text(md)
        (here / "index.html").write_text(page)
        import sys
        sys.path.insert(0, str(here.parent.parent / "shared"))
        import reportkit
        reportkit.finish(here)
        print("wrote report.md and index.html")

    def own_save_link(self):
        if self.own:
            self.md.append("Have a save of your own? [Build a report from it](tool/index.html).\n")
            self.html.append('<p>Have a save of your own? <a href="tool/">Build a report from it</a>.</p>')
