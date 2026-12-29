"""Shared finishing step for the save reports.

Every report has its own decode.py and render.py, and each renders its own page. This
module holds what they should all have in common, applied to the finished index.html:

* a jump nav built from the page's own <h2> headings (skipped when the page has one),
* a link back to the shelf, which is the Game Boy post at /report/adhoc/game-boy/,
* the CSS for both, in one place.

It is a post-processing pass, so it is safe to run twice, and it is not part of build():
the in-browser report builder (tool/) keeps producing a standalone page.

In a report's render.py, at the end of main():

    sys.path.insert(0, str(HERE.parent / "shared"))   # HERE.parent.parent for castlevania/<game>
    import reportkit
    reportkit.finish(HERE)
"""
import html
import re
from pathlib import Path

MARK = "<!--reportkit-->"

# Uses each report's own colour variables, with fallbacks for the ones that differ.
CSS = """
.shelf-link{margin:0 0 14px;font-size:.85rem}
.shelf-link a{text-decoration:none;letter-spacing:.04em}
.shelf-link a:hover{text-decoration:underline}
nav.jump{display:flex;flex-wrap:wrap;gap:6px 18px;margin:18px 0;font-size:.9rem}
nav.jump a{white-space:nowrap}
html{scroll-behavior:smooth}
h2[id]{scroll-margin-top:12px}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{nav.jump,.shelf-link{display:none}}
"""

H2 = re.compile(r"<h2(\s[^>]*)?>(.*?)</h2>", re.S)
ID = re.compile(r'\sid="([^"]*)"')


def slug(text, taken):
    base = re.sub(r"[^a-z0-9]+", "-", html.unescape(re.sub(r"<[^>]+>", "", text)).lower()).strip("-") or "section"
    name, n = base, 2
    while name in taken:
        name, n = f"{base}-{n}", n + 1
    taken.add(name)
    return name


def jump_nav(page):
    """(page with every <h2> given an id, nav markup or '' when the page has fewer than 4)."""
    taken = set(ID.findall(page))
    found = []

    def fix(m):
        attrs, text = m.group(1) or "", m.group(2)
        got = ID.search(attrs)
        name = got.group(1) if got else slug(text, taken)
        found.append((name, re.sub(r"<[^>]+>", "", text)))
        return m.group(0) if got else f'<h2{attrs} id="{name}">{text}</h2>'

    page = H2.sub(fix, page)
    if len(found) < 4:
        return page, ""
    return page, '<nav class="jump" aria-label="Sections">' + "".join(
        f'<a href="#{n}">{t}</a>' for n, t in found) + "</nav>"


def finish(here, shelf="/report/adhoc/game-boy/"):
    """Add the shared nav, shelf link and CSS to <here>/index.html, in place."""
    path = Path(here) / "index.html"
    page = path.read_text()
    if MARK in page:
        return False
    nav = ""
    if "<nav" not in page:
        page, nav = jump_nav(page)
    link = f'<p class="shelf-link"><a href="{shelf}">\u2190 The Game Boy shelf</a></p>'
    page = page.replace("</style>", CSS + "</style>", 1)
    body = re.search(r"<body[^>]*>", page)
    page = page[:body.end()] + MARK + link + page[body.end():] if body else MARK + link + page
    if nav:
        at = page.find("</header>")
        if at < 0:
            at = page.find("</h1>")
        at = page.find(">", at) + 1 if at >= 0 else page.find("<h2")
        page = page[:at] + nav + page[at:]
    path.write_text(page)
    return True
