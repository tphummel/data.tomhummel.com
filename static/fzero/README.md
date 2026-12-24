# F-Zero: Maximum Velocity

A report decoded from one cartridge save, published at `/fzero/` and linked from the
Game Boy post (`content/report/adhoc/game-boy.md`).

```
uv run decode.py input/fzero.sav   # -> data/save.json
uv run render.py                   # -> index.html, report.md
uv run verify.py                   # consistency checks
```

The screenshots and `data/replay.json` come from the emulator. They need the ROM
(not committed) and the driver built from `../ffta/emu.c`:

```
cc -O2 ../ffta/emu.c -o emu -lmgba
uv run emulate.py --rom /path/to/fzero.gba --emu ./emu
```

`input/fzero.sav` is the dump with other people's names replaced:
`uv run sanitize.py ORIGINAL.sav input/fzero.sav`.

`report.md` and `index.html` are generated: edit `render.py` or `METHODOLOGY.md`.
