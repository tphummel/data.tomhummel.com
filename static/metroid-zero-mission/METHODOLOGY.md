## Files

Everything for this report is in one folder. The game ROM is not included.

| File | What it is |
|---|---|
| `index.html`, `report.md` | The report. |
| `input/zero-mission.sav` | The 32 KiB cartridge save, as dumped from the cartridge with an Epilogue GB Operator. |
| `input/screen.json` | Values read from the game's own screens, compared with the decoding by `verify.py`. |
| `data/save.json` | Everything decoded from the save, including every collected item's room and position. |
| `data/tables.json` | Area names, tank totals and story flag names. |
| `data/maps.json` | The game's area maps, map tile graphics, colours and room positions, read from the ROM. |
| `maps.py`, `mapview.py` | Rebuild `data/maps.json` from your own ROM, and draw the maps. |
| `decode.py` | Save to `data/save.json`. |
| `render.py` | `data/save.json` and this file to the report. |
| `verify.py` | Checks on the decoding. |
| `account.py`, `data/coverage.json` | What every non-blank byte of the save is. |
| `tables.py` | Rebuilds `data/tables.json` from a clone of the decompilation. |
| `screens/`, `screens.py`, `emu.c` | The screenshots, the script that captures them, and the small mGBA driver it uses. |
| `tool/` | A browser page that builds this report from any save, running `decode.py` and `render.py` with [Pyodide](https://pyodide.org). The save stays in the browser. |
| `README.md` | How to run the scripts. |

## Sources

The save layout comes from [metroidret/mzm](https://github.com/metroidret/mzm), a community
decompilation of the game: `include/structs/save_file.h` for the structures, `src/save_file.c` for
checksums, `src/chozodia_escape.c` for the completion percentage and `src/connection.c` for hatches.
Only names and numbers were copied into this folder.

## Save layout

| Offset | Content |
|---|---|
| `0x0000`, `0x0040` | Options shared by all files: cleared difficulties and gallery unlocks, stored twice. |
| `0x0080` | Files A, B and C, `0x1220` bytes each. |
| `0x36E0` | A second copy of the three files. |

Each file starts with the text `ZERO_MISSION_010`, a checksum and its inverse. The checksum is the
sum of the file as 32-bit words, with the checksum fields taken as 0 and `0xFFFFFFFF`.

The decompilation's structures pad every member to four bytes, as the game's compiler does. Offsets
were calibrated against the text markers inside each file.

| Offset in a file | Content |
|---|---|
| `0x18` | Cleared-game bits (one per difficulty and language), intro seen, language. |
| `0x1D`, `0x1E`, `0x20` | Area, room and map position of the save. |
| `0x3C` | Difficulty. |
| `0x3F`, `0x47` | Per area: blocks broken for good, and items collected. |
| `0x19C` | Equipment: maximum and current energy and ammunition, beams, suit items, downloaded maps, suit. |
| `0x1FC` | In-game clock: hours, minutes, seconds, frames. |
| `0x200`, `0x230` | Best clear times, and the clock at each recorded boss. |
| `0x300` | Visited map squares: a 32 by 32 bit grid per area. |
| `0x700` | Blocks broken for good: x, y pairs, with a pair starting 0 to name the room. |
| `0xF00` | Collected items, four bytes each: room, type, x, y. |
| `0x1100` | Hatches, 256 bits per area. A bit is cleared when the hatch is opened. |
| `0x1200` | Story flags. |

The item percentage is the number of abilities (14 at most) plus the number of tanks (86 at most).

## Maps

Each area's map is a 32 by 32 grid of tiles, stored compressed in the ROM. `maps.py` finds it using
the addresses in the decompilation's `database.json`. Visited squares come from the save and are
coloured as the game colours them. Rooms the map station does not reveal are drawn faintly until
visited. Each collected item is placed using its room's position on the map, and turns that square's
dot into a ring, as the game does. The explored percentage is visited squares over all non-empty
squares, secret rooms included. The game itself shows no such figure.

## Checks

`verify.py` confirms that every file passes its checksum in both copies, that the collected item
records add up to the same tank totals as the equipment block and the same percentage as the game's
formula, and that the decoding matches what the game shows. For the last part, copies of the game and
save were run in mGBA 0.10.2 and the file select screen, file A's map screen and its status screen
were read by eye.

## Not decoded

- The cutscene flags. The game starts them from its own data, and they are the same in all three
  files, so they were not read as progress.
- The camera and background scroll positions, Samus's pose, and animation and effect state saved so
  that play resumes mid-motion.
- The time attack records and password data, the demo recording and the debug block outside the
  three files.
- The maps do not show the changes the game makes to them as the story goes on, such as boss markers.
- The boss times are the clock values the game stores for its time attack password. Mecha Ridley's is
  absent from file A, which was saved before that fight.

## Reproducing

```sh
uv run tables.py /path/to/mzm
uv run maps.py --rom /path/to/zero-mission.gba --decomp /path/to/mzm
uv run decode.py
uv run account.py
uv run render.py
uv run verify.py
cc -O2 emu.c -o emu -lmgba
uv run screens.py --rom /path/to/zero-mission.gba --emu ./emu
```

The screenshots show the game's artwork, which belongs to Nintendo. This analysis was done with
Claude Code.
