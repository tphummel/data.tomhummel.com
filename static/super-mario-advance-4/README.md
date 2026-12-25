# Super Mario Advance 4 save report

The report is `index.html` (also `report.md`): the finished file first, then World-e, then the others. How it was made, and what each file is, is in
`METHODOLOGY.md`, which is also the report's appendix.

```sh
uv run decode.py     # input/cart-*.sav -> data/save.json
uv run account.py    # -> data/coverage.json
uv run render.py     # data/*.json -> report.md, index.html
uv run verify.py     # checks
```

The game ROM is not included. `tables.py` and `screens.py` need your own copy.
