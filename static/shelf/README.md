# The Game Boy shelf

`index.html` is the Game Boy post's page (`content/report/adhoc/game-boy.md` uses `layouts/_default/shelf.html`, which outputs this file; it is also reachable at `/shelf/`). It is a card for every save report: screenshot, status,
three headline figures and play time, with a filter, a sort, a play-time chart and a list of
games that are one item short of done.

```
python3 build.py     # games.json -> index.html
```

`games.json` is hand-curated (status, which three figures to show, which screenshot). `build.py`
fails if any figure, play time or "one more thing" item is missing from that game's `report.md`,
so after decoding a save again, rebuild the shelf and fix whatever it reports.

To add a game: add an entry to `games.json`, then `python3 build.py`. `index.html` is generated.
