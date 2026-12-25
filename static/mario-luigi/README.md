# Mario & Luigi: Superstar Saga save report

The report is `index.html` (also `report.md`). How it was made, and what each file is, is in
`METHODOLOGY.md`, which is also the report's appendix.

```sh
uv run decode.py     # input/mario-luigi.sav -> data/save.json
uv run account.py    # -> data/coverage.json
uv run maps.py --rom GAME.gba   # -> maps/, data/maps.json
uv run render.py     # data/save.json -> report.md, index.html
uv run verify.py     # checks
```

The game ROM is not included.
