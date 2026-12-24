# Circle of the Moon

A report decoded from one cartridge save, published at `/castlevania/circle-of-the-moon/`
and linked from the Game Boy post (`content/report/adhoc/game-boy.md`).

```
uv run decode.py input/cotm.sav   # -> data/save.json
uv run render.py                # -> index.html, report.md
uv run verify.py                # consistency checks
```

No ROM is needed: everything taken from it is cached in `names.json`, and
pickup places are in `locations.json`. To rebuild the cache, add `--rom /path/to/cotm.gba`
to `decode.py` (US release, SHA-1 in `decode.py`; the ROM is not committed).
Shared page code is in `../report.py`.
`report.md` and `index.html` are generated: edit `render.py`
or `METHODOLOGY.md`, not the outputs.

The screenshots in `screens/` come from `../screens.py`, which needs the ROM and the
driver built from `../../ffta/emu.c`:

```
cd .. && uv run screens.py --emu ./emu cotm=/path/to/cotm.gba
```

`tool/index.html`, published at `/castlevania/circle-of-the-moon/tool/`, takes an uploaded `.sav`
and builds the same report in the browser. It runs this folder's `decode.py` and
`render.py` under Pyodide (`../tool/tool.js` and `../tool/builder.py`), so a change
here changes the tool too. An uploaded save's report has no screenshots or appendix,
and Aria of Sorrow's suspend saves are not shown.
