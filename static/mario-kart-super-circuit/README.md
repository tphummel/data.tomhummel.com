# Mario Kart: Super Circuit save report

The report is `index.html` (also `report.md`). How it was made is in `METHODOLOGY.md`, the report's appendix.

```sh
uv run decode.py     # input/mario-kart-super-circuit.sav -> data/save.json
uv run account.py    # -> data/coverage.json
uv run render.py     # -> report.md, index.html
uv run verify.py     # checks
```

The game ROM is not included.
