# Zelda: A Link to the Past save report

The report is `index.html` (also `report.md`): my SNES cartridge save, then a comparison with the Game Boy
Advance release. How it was made, and what each file is, is in `METHODOLOGY.md`, which is also the report's
appendix.

```sh
uv run decode.py     # input/alttp.srm, input/alttp-gba.sav -> data/save.json
uv run verify.py     # checks
uv run account.py    # data/coverage.json
uv run render.py     # -> report.md, index.html
```

The game ROMs are not included.
