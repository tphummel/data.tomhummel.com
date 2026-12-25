# Super Mario Bros. Deluxe

A report decoded from one Game Boy Color cartridge save, published at
`/super-mario-bros-deluxe/` and linked from the Game Boy post (`content/report/adhoc/game-boy.md`).

```
uv run decode.py     # input/smbdx.sav -> data/save.json
uv run account.py    # -> data/coverage.json
uv run render.py     # -> index.html, report.md
uv run verify.py     # consistency and screen checks
```

These need the ROM, which is not committed:

```
uv run tables.py /path/to/rom.gbc                       # -> data/tables.json
cc -O2 emu.c -o emu -lmgba                              # headless mGBA driver
uv run screens.py --rom /path/to/rom.gbc --emu ./emu    # -> screens/
uv run verify.py --rom /path/to/rom.gbc --emu ./emu     # adds work RAM checks
uv run experiments.py --rom /path/to/rom.gbc --emu ./emu  # plays copies to test the claims
```

Give the ROM a `.gbc` name if mGBA does not treat it as a colour game.
`input/smbdx.sav` is the cartridge dump, unmodified. `tool/` is the in-browser report builder.
`report.md` and `index.html` are generated: edit `render.py` or `METHODOLOGY.md`.
