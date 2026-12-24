## Files

Everything for this report is in one folder. The game ROM is not included.

| File | What it is |
|---|---|
| `index.html`, `report.md` | The report. |
| `input/fusion.sav` | The 32 KiB cartridge save, as dumped from the cartridge with an Epilogue GB Operator. |
| `input/screen.json` | Values read from the game's own screens, compared with the decoding by `verify.py`. |
| `data/save.json` | Everything decoded from the save, including every collected tank's room and position. |
| `data/tables.json` | Area names, tank totals and story step names. |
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

## Sources and how the layout was found

[metroidret/mf](https://github.com/metroidret/mf) is a community decompilation of the game. It does
not yet describe the save file (`struct SaveFile` is a placeholder), so the layout here was worked out
from the assembly of the save routines in `asm/disasm_0x0807eea4.s`: `SramWrite_ToEwram` copies each
value in memory to a fixed place in the file, `SramRead_FromEwram` copies it back, and
`SramWrite_WorldData` packs the maps and lists. Names for equipment bits, areas, tank totals and story
steps come from the decompilation's headers and tables. Only names and numbers were copied here.

## Save layout

Files A, B and C each have two copies of `0x1200` bytes, starting at `0x200`: A at `0x200` and
`0x1400`, B at `0x2600` and `0x3800`, C at `0x4A00` and `0x5C00`. A copy starts with the text
`MetroidEpisode4A`, then a checksum and its inverse. The checksum is the sum of the copy as 32-bit
words, with the checksum fields taken as 0 and `0xFFFFFFFF`.

| Offset in a file | Content |
|---|---|
| `0x18`, `0x19` | Game cleared, intro seen. |
| `0x1D`, `0x1E`, `0x1F` | Area, room and last door of the save. |
| `0x20`, `0x21` | Number of abilities, and the latest story step. |
| `0x50`, `0x58` | Per area: blocks broken for good, and tanks collected. |
| `0xC4` | Equipment: current and maximum energy, missiles and Power Bombs, then beams, weapons, suit items, security level and downloaded maps. |
| `0xD8` to `0xE3` | Station changes: stabilisers, Gerons, Gadoras, a missile hatch and the water level. |
| `0xE4` | In-game clock: hours, minutes, seconds, frames. |
| `0xF0` | The text `SAVE_END`. |
| `0x300` | Visited map squares: a 32 by 32 bit grid per area. |
| `0x680` | Blocks broken for good: room, x, y, each area padded to four bytes. |
| `0xF80` | Collected tanks, four bytes each: room, type (1 missile, 2 energy, 3 Power Bomb), x, y. |

The item percentage counts tanks only: 20 energy, 48 missile and 32 Power Bomb tanks.

## Maps

Each area's map is a 32 by 32 grid of tiles, stored compressed in the ROM. `maps.py` finds it using
the addresses in the decompilation's `database.json`. Visited squares come from the save and are
coloured as the game colours them. Rooms the map station does not reveal are drawn faintly until
visited. Each collected tank is placed using its room's position on the map, and turns that square's
dot into a ring, as the game does. The Main Deck has a second layout which the game uses after the
restricted laboratory detaches; squares visited in the laboratory are then no longer on the map. The explored percentage is visited squares over all non-empty squares,
secret rooms included. The game itself shows no such figure.

## Checks

`verify.py` confirms that each used file passes its checksum in both copies, that the collected tank
records add up to the same totals as the equipment block, and that the decoding matches what the game
shows. For the last part, copies of the game and save were run in mGBA 0.10.2 and the file select
screen, file A's map screen and its status screen were read by eye. The status screen does not list
ordinary bombs, so that one item rests on the save bit alone.

## Not decoded

- The two setting bytes in the header at the start of the save.
- Sound, music, navigation conversation and cutscene bookkeeping, at `0x22` to `0x2B`.
- The camera at `0x2C`, and Samus's pose, animation and scroll state from `0x40` to `0xC3`,
  saved so that play resumes where it stopped.
- The Geron and Gadora flags are counted, but which creature each bit stands for was not worked out,
  nor how many there are.
- Story steps are recorded as one number, so steps listed as reached include ones that can be skipped.
- The maps do not show the changes the game makes to them as the story goes on, apart from the second
  Main Deck layout.

## Reproducing

```sh
uv run tables.py /path/to/mf
uv run maps.py --rom /path/to/fusion.gba --decomp /path/to/mf
uv run decode.py
uv run account.py
uv run render.py
uv run verify.py
cc -O2 emu.c -o emu -lmgba
uv run screens.py --rom /path/to/fusion.gba --emu ./emu
```

The screenshots show the game's artwork, which belongs to Nintendo. This analysis was done with
Claude Code.
