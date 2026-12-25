## Files

This report covers file 1. The save also holds an early-game file 3, which is left out.

Everything for this report is in one folder. The game ROM is not included.

| File | What it is |
|---|---|
| `index.html`, `report.md` | The report. |
| `input/mario-luigi.sav` | The 8 KiB cartridge save, as dumped from the cartridge with an Epilogue GB Operator. |
| `input/screen.json` | Values read from the game's own screens, compared with the decoding by `verify.py`. |
| `data/save.json` | Everything decoded from the save, including all 472 block and bean flags. |
| `data/tables.json` | Item, gear and place names, level-up gains, and the block and event lists. |
| `decode.py` | Save to `data/save.json`. |
| `tables.py` | Rebuilds `data/tables.json` from your own ROM and a clone of the randomizer. |
| `render.py` | `data/save.json` and this file to the report. |
| `verify.py` | Checks on the decoding. |
| `account.py`, `data/coverage.json` | What every non-blank byte of the save is. |
| `screens/`, `screens.py`, `emu.c` | The screenshots, the script that captures them, and the small mGBA driver it uses. |
| `tool/` | A browser page that builds this report from any save, running `decode.py` and `render.py` with [Pyodide](https://pyodide.org). The save stays in the browser. |
| `README.md` | How to run the scripts. |

The ROM used has SHA-256 `af9066e7eacdab919e92987db8856d038e4b75d4ed011259c893702085a886be`, and the save
`26fbb8d57c64eec8372982c20df3f83719367c15dcbf2856f830eacbf1202fe4`.

## Sources

- [jellees/mlss](https://github.com/jellees/mlss), a community decompilation (commit `2c847b9`): the save
  container and checksums (`src/menu/save.cpp`), the structures (`include/common.h`), the script engine's
  flag store (`src/event/event.h`) and the ROM addresses of the name tables.
- The Mario & Luigi world in [Archipelago](https://github.com/ArchipelagoMW/Archipelago) (commit
  `9694ed3`), a randomizer: which flag belongs to which block, bean spot or event, and what they are called.

Only names, numbers and addresses were copied into this folder.

## Save layout

An EEPROM dump holds every 8-byte block backwards. Offsets here are after turning each block round.

| Offset | Content |
|---|---|
| `0x0000` | `MALRPG`, which files exist, options, and a checksum of `0x08` to `0x0E`. |
| `0x0010` | Files 1, 2 and 3, `0x6F8` bytes each. |
| `0x1FF8` | Mario Bros. top score, a second byte, and a checksum. |

Each file is its number, a checksum, `AD`, then `0x6F0` bytes of data. The checksum is the low byte of
the sum of the data.

| Offset in a file's data | Content |
|---|---|
| `0x000` | Who is leading, and where each brother stands. |
| `0x01C` | Mario then Luigi, `0x3C` bytes each: experience, stats, level, pants, badge, accessory. |
| `0x0A4` | Coins, items, beans, key items, gear counts, and the order gear was first got. |
| `0x1D8` | 7,008 flags. The 472 block and bean-spot flags start 4,960 flags in. |
| `0x544` | Script variables. |
| `0x6EC` | Play time in frames, 60 to a second. |

The flags and variables are a straight copy of the script engine's memory, so a randomizer that
watches work RAM to see what a player has collected also says where each thing is in the save.

## Checks

`verify.py` confirms the checksums, that no brother's base stat is below the fixed level-up gains, that
base stats plus the worn pants and badge give the stored totals, and that the decoding matches the game.

For the last part, copies of the game and save were run in mGBA 0.10.2. The file select screen, the
status, item, bean and key item screens and the options screen were read by eye. After loading file 1,
all three copied regions (stats and inventory, flags, variables) matched work RAM byte for byte, and the
Mario Bros. record matched the game's own copy at `0x0203FFF8`.

The block flags were not tested one by one. The evidence for them is that the early-game file 3 has flags
set only in the early areas.

## Where the stats came from

The level-up table holds fixed gains for each brother and level, and level 1 holds the starting stats.
What the player picks at each level-up, and what coffee adds, are not stored apart: only the sum can be
recovered, as the base stat minus the table.

## Not decoded

- The names of most of the 7,008 story flags and of the script variables.
- What the nine ability bits per brother stand for.
- A few words in each brother's record.
- The second value stored beside the Mario Bros. top score.
- Coffee blends and the Winkle card count, which the randomizer reads from variables that were not
  confirmed to mean the same in the original game.
- Whether the final battle was won. The game offers no save afterwards.

## Reproducing

```sh
uv run tables.py --rom /path/to/mario-luigi.gba --randomizer /path/to/Archipelago
uv run decode.py
uv run account.py
uv run render.py
uv run verify.py
cc -O2 emu.c -o emu -lmgba
uv run screens.py --rom /path/to/mario-luigi.gba --emu ./emu
```

The screenshots show the game's artwork, which belongs to Nintendo. This analysis was done with
Claude Code.
