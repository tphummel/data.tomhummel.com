# Super Mario Advance 3: Yoshi's Island save report

The report is `index.html` (also `report.md`). How it was made, and what each file is, is in
`METHODOLOGY.md`, which is also the report's appendix.

```sh
uv run decode.py     # input/sma3.sav -> data/save.json
uv run render.py     # data/save.json -> report.md, index.html
uv run verify.py     # checks
```

The game ROM is not included.
