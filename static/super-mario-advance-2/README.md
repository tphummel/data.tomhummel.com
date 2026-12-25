# Super Mario Advance 2 save report

The report is `index.html` (also `report.md`). How it was made, and what each file is, is in
`METHODOLOGY.md`, which is also the report's appendix.

```sh
uv run decode.py     # input/super-mario-advance-2.sav -> data/save.json
uv run account.py    # -> data/coverage.json
uv run render.py     # -> report.md, index.html
uv run verify.py     # checks
```

The game ROM is not included.
