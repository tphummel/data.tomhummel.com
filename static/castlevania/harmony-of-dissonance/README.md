# Harmony of Dissonance

A report decoded from one cartridge save, published at `/castlevania/harmony-of-dissonance/`
and linked from the Game Boy post (`content/report/adhoc/game-boy.md`).

```
uv run decode.py input/hod.sav   # -> data/save.json
uv run render.py                # -> index.html, report.md
uv run verify.py                # consistency checks
```

No ROM is needed: everything taken from it is cached in `names.json`, and
pickup places are in `locations.json`. To rebuild the cache, add `--rom /path/to/hod.gba`
to `decode.py` (US release, SHA-1 in `decode.py`; the ROM is not committed).
Shared page code is in `../report.py`.
`report.md` and `index.html` are generated: edit `render.py`
or `METHODOLOGY.md`, not the outputs.

The screenshots in `screens/` come from `../screens.py`, which needs the ROM and the
driver built from `../../ffta/emu.c`:

```
cd .. && uv run screens.py --emu ./emu hod=/path/to/hod.gba
```
