# FFTA

Everything decoded from one Final Fantasy Tactics Advance cartridge save,
published on the site at `/ffta/` and linked from the Game Boy post
(`content/report/adhoc/game-boy.md`).

Open `index.html` (or read `report.md`). The appendix at the foot of the report
lists every file here and explains how the values were obtained and checked.

```
uv run decode.py input/ffta.sav --rom /path/to/ffta.gba   # -> data/save.json
uv run render.py                                          # -> index.html, report.md
uv run verify.py --rom /path/to/ffta.gba                  # consistency checks
```

`experiments.py` repeats the emulator experiments and `romtools.py` searches the
ROM's code. `emu.c` drives the mGBA emulator, for checking values against the running
game; build and usage notes are at the top of the file. What the game showed is
in `input/screen.json`. `screens.py` uses the driver to capture the five
images in `screens/`.

Research helpers, for bytes that are not decoded yet:

```
uv run xref.py /path/to/ffta.gba 2c10-2c30     # code touching save offsets
uv run disasm.py /path/to/ffta.gba START END   # disassemble a ROM range
```

The ROM (US release) is required by everything except `render.py`, and is
deliberately not committed.

`report.md` and `index.html` are generated: edit `render.py` or
`METHODOLOGY.md`, not the outputs.
