## Files

This report covers file 1. The save also holds an early-game file 3, which is left out.

Everything for this report is in one folder. The game ROM is not included.

| File | What it is |
|---|---|
| `index.html`, `report.md` | The report. |
| `input/mario-luigi.sav` | The 8 KiB cartridge save, as dumped from the cartridge with an Epilogue GB Operator. |
| `input/screen.json` | Values read from the game's own screens, compared with the decoding by `verify.py`. |
| `data/save.json` | Everything decoded from the save, including all 472 block and bean flags. |
| `data/tables.json` | Item, gear, attack and place names, gear effects, level-up gains, and the block, object and event lists. |
| `decode.py` | Save to `data/save.json`. |
| `tables.py` | Rebuilds `data/tables.json` from your own ROM and a clone of the randomizer. |\n| `scripts.py` | Reads the game's scripts from your ROM to find where each flag and variable is written. |
| `maps.py`, `maps/`, `data/maps.json` | Draws each room that still holds something, from your own ROM. |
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
  flag store (`src/event/event.h`), the map loader and decompressor (`src/text080575C8.cpp`,\n  `asm/decompress.s`), the block records (`src/field/field.cpp`, `field_block.cpp`), object and monster\n  flags, and the ROM addresses of the name tables.
- The Mario & Luigi world in [Archipelago](https://github.com/ArchipelagoMW/Archipelago) (commit
  `9694ed3`), a randomizer: what each block, bean spot and event is called.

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

For the blocks, copies of the save were edited to stand Mario under 25 uncollected ones. Jumping set
exactly the predicted flag each time, and every item block gave the predicted item. The coin blocks added
nothing because file 1 already holds the 9,999 limit. Bean spots were not dug in the game. The Bros. attack
lists were read from a battle reached by moving a copy of file 1 to another room, and setting one ability
bit at a time named each bit.

## Blocks, rooms and objects

The ROM has a pointer per room at `0x51FA00`. Its header gives a count, the first flag number and how far
back the 8-byte records start. A record holds its kind (block, hidden block, bean spot, hidden bean spot),
its position and height, and a treasure code. The code indexes a table at `0x520200` with two outcomes
and the odds of the first. Those contents agree with the
randomizer's item numbering for the same bytes.

The randomizer names 457 of the 472. Of the other 15, 8 are collected in file 1, so being unlisted does not
mean unused. Six of the rest lie outside their room's edges and get no mark on a picture. A mark is at `x`,
`y - height`. Underwater rooms are drawn without the water.

Flags `0x960` upwards belong to room objects. Those of the large-object kind are listed by area; monsters
use the same range and leave none set in this save.

## Where flags are written

An event script is a run of commands: an opcode byte, then arguments packed high bit first, with their
sizes in tables at `0x3B9704` to `0x3BA4A8`. A command that returns a value names where to put it: a
register, a flag or a variable. `scripts.py` decodes each room's script block (`0x3D7458`), follows every
pointer to more code, and then the scripts that only object data points to, giving those the room whose
object data holds the pointer. All 65,299 commands decode. Writes of a constant zero are left out.

This says which areas write a flag, not that it was set there, or what it means. 562 of file 1's 1,031
story flags have a write; the other 469, mostly numbered 1,792 to 2,303 and 4,448 to 4,607, do not.
Of the 62 named events 61 have one, and where a name states a place the area agrees for the groups
`verify.py` checks. Scripts found through object data were placed correctly in 108 of 138 cases where the
room was already known; many of the rest may be scripts that several rooms share.

## Bros. Attacks and gear

Each brother has nine ability bits, with names in a table at `0x4FE470`. Four per brother are attacks; the
game describes the other five as "Temp", and they are left out. Badge and pants records give stat bonuses
and an effect number; accessories give an effect. `verify.py` checks that base stats plus those bonuses
equal the stored totals.

## Where the stats came from

The level-up table holds fixed gains for each brother and level, and level 1 holds the starting stats.
What the player picks at each level-up, and what coffee adds, are not stored apart: only the sum can be
recovered, as the base stat minus the table.

## Not decoded

- What most story flags and script variables mean. Scripts give the areas that write them, not names.
- Byte variables 64 to 74 hold small counts, each written in a single area. Zeroing them changes nothing
  in the Bros. attack menu.
- What the "Adv" mark and the 1 to 3 selector in that menu store.
- A few words in each brother's record.
- The second value stored beside the Mario Bros. top score.
- Coffee blends, minigame records and the Winkle card count. The randomizer reads some of these from
  variables that were not confirmed to mean the same in the original game.
- Whether the final battle was won. The game offers no save afterwards.

## Reproducing

```sh
uv run tables.py --rom /path/to/mario-luigi.gba --randomizer /path/to/Archipelago
uv run decode.py
uv run maps.py --rom /path/to/mario-luigi.gba
uv run account.py
uv run render.py
uv run verify.py
cc -O2 emu.c -o emu -lmgba
uv run screens.py --rom /path/to/mario-luigi.gba --emu ./emu
```

The screenshots and room pictures show the game's artwork, which belongs to Nintendo. This analysis was done with
Claude Code.
