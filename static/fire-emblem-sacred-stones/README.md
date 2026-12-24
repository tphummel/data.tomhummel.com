# Fire Emblem: The Sacred Stones save report

The report is `index.html` (also `report.md`). How it was made, and what each file is, is in
`METHODOLOGY.md`, which is also the report's appendix.

```sh
uv run decode.py     # input/sacred-stones.sav -> data/save.json
uv run account.py    # input/sacred-stones.sav -> data/coverage.json
uv run render.py     # data/ -> report.md, index.html
uv run verify.py     # checks
```

These two need your own copy of the ROM:

```sh
uv run tables.py --rom GAME.gba                  # -> data/tables.json
cc emu.c -o emu -lmgba
uv run screens.py --rom GAME.gba --emu ./emu     # -> screens/
```

The game ROM is not included.
