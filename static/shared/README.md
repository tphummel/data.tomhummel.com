# Shared report scaffolding

`reportkit.py` is the finishing pass every report's `render.py` runs at the end of `main()`:
a jump nav built from the page's `<h2>` headings, a link back to the shelf (the Game Boy post), and their CSS, in one place.
It edits `index.html` in place, is safe to run twice, and is not part of `build()`, so the in-browser
report builder (`tool/`) still produces a standalone page.

To change something every report should share, change it here and run `uv run render.py` in each
game folder (`report.md` does not change). Not yet shared: each `render.py` still has its own CSS and
`Doc` class; `ffta/render.py` is the nearest thing to a common one, and `fzero` and
`super-mario-bros-deluxe` already import it.
