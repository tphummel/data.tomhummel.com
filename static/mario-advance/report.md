# Super Mario Advance

**Current level:** 2-2 · **Levels cleared:** 4 of 20 · **Ace Coins:** 15 of 100 · **Lives:** 5 · **Files used:** 1 of 3 · **Super Mario 2 top score:** 180,590 · **Mario Bros. top score:** 78,020

Level, coins and lives are file A.

Have a save of your own? [Build a report from it](tool/index.html).

## From the game

![File select: file A at World 2-2, and the Super Mario 2 top score](screens/files.png)

![Player select, with file A's 5 lives](screens/player.png)

![File A's level map. The current level, 2-2, blinks; the star marks all five Ace Coins](screens/map.png)

![Where file A picks up: World 2-2 with a score of 0](screens/level.png)

![Mario Bros. Classic, the second game on the cartridge](screens/mariobros.png)

Screens © Nintendo.

## The files

|  | File A | File B | File C |
| --- | --- | --- | --- |
| Current level | 2-2 | new | new |
| Levels cleared | 4 of 20 | new | new |
| Game cleared | not yet | new | new |
| Score | 0 | new | new |
| Lives | 5 | new | new |
| Ace Coins | 15 of 100 | new | new |
| Yoshi Eggs | 0 of 40 | new | new |

## File A

### Level by level

One card per level. Filled dots are Ace Coins collected, in the game's own numbering of each level's five.

| Level | State | Ace Coins |
| --- | --- | --- |
| 1-1 | cleared | ●●●○○ |
| 1-2 | cleared | ●●●●○ |
| 1-3 | cleared | ○●○○○ |
| 2-1 | cleared | ●●●●● |
| 2-2 | current | ○○●●○ |
| 2-3 | not cleared | ○○○○○ |
| 3-1 | not cleared | ○○○○○ |
| 3-2 | not cleared | ○○○○○ |
| 3-3 | not cleared | ○○○○○ |
| 4-1 | not cleared | ○○○○○ |
| 4-2 | not cleared | ○○○○○ |
| 4-3 | not cleared | ○○○○○ |
| 5-1 | not cleared | ○○○○○ |
| 5-2 | not cleared | ○○○○○ |
| 5-3 | not cleared | ○○○○○ |
| 6-1 | not cleared | ○○○○○ |
| 6-2 | not cleared | ○○○○○ |
| 6-3 | not cleared | ○○○○○ |
| 7-1 | not cleared | ○○○○○ |
| 7-2 | not cleared | ○○○○○ |

2-2 is not cleared, but 2 of its Ace Coins are already saved, so it has been played.

### By world

| World | Cleared | Ace Coins | Yoshi Eggs |
| --- | --- | --- | --- |
| World 1 | 3 of 3 | 8 of 15 | 0 of 6 |
| World 2 | 1 of 3 | 7 of 15 | 0 of 6 |
| World 3 | 0 of 3 | 0 of 15 | 0 of 6 |
| World 4 | 0 of 3 | 0 of 15 | 0 of 6 |
| World 5 | 0 of 3 | 0 of 15 | 0 of 6 |
| World 6 | 0 of 3 | 0 of 15 | 0 of 6 |
| World 7 | 0 of 2 | 0 of 10 | 0 of 4 |

All five Ace Coins: 2-1.

### Who did the clearing

| Character | Levels cleared | Share |
| --- | --- | --- |
| Luigi | 2 | 50% |
| Peach | 1 | 25% |
| Toad | 1 | 25% |
| Mario | 0 | 0% |

Luigi leads with 2 levels. Mario has cleared none. The game shows these counts in its ending.

### What is left

| What | Count | Where |
| --- | --- | --- |
| Levels to clear | 16 | 2-2 to 7-2 |
| Ace Coins to collect | 85 | In cleared levels: 1-1 (2), 1-2 (1) and 1-3 (4). The rest are in levels not yet cleared. |
| Yoshi Eggs to find | 40 | The Yoshi Challenge opens once 7-2 is cleared. |

## Shared by every file

| Record | Value | On a new cartridge |
| --- | --- | --- |
| Super Mario 2 top score | 180,590 | 100,000 |
| Mario Bros. Classic top score | 78,020 | 20,000 |
| Mario Bros. Classic highest phase reached | 12 | 3 |

## Every byte

All 512 bytes of the save, by what they are.

| Kind | Bytes | Share |
| --- | --- | --- |
| Progress, decoded in this report | 105 | 20.5% |
| Text marker and checksums | 12 | 2.3% |
| Second copy of the above | 136 | 26.6% |
| Inside a record, never read by the game | 35 | 6.8% |
| Never written by the game | 224 | 43.8% |
| Not identified | 0 | 0.0% |

| Offset | Bytes | Content | Kind |
| --- | --- | --- | --- |
| 0x000 | 4 | Header: the text AMAE | Text marker and checksums |
| 0x004 | 2 | Header: shared checksum | Text marker and checksums |
| 0x006 | 6 | Header: checksums of files A, B, C | Text marker and checksums |
| 0x00C | 4 | Header: spare | Inside a record, never read by the game |
| 0x010 | 4 | Shared: Super Mario 2 top score | Progress, decoded in this report |
| 0x014 | 4 | Shared: Mario Bros. top score | Progress, decoded in this report |
| 0x018 | 1 | Shared: Mario Bros. highest phase | Progress, decoded in this report |
| 0x019 | 7 | Shared: spare | Inside a record, never read by the game |
| 0x020 | 5 | File A: Yoshi Egg flags | Progress, decoded in this report |
| 0x025 | 3 | File A: spare | Inside a record, never read by the game |
| 0x028 | 4 | File A: levels cleared per character | Progress, decoded in this report |
| 0x02C | 4 | File A: score | Progress, decoded in this report |
| 0x030 | 13 | File A: Ace Coin flags | Progress, decoded in this report |
| 0x03D | 3 | File A: cleared level flags | Progress, decoded in this report |
| 0x040 | 2 | File A: current level and lives | Progress, decoded in this report |
| 0x042 | 1 | File A: game cleared | Progress, decoded in this report |
| 0x043 | 5 | File A: spare | Inside a record, never read by the game |
| 0x048 | 5 | File B: Yoshi Egg flags | Progress, decoded in this report |
| 0x04D | 3 | File B: spare | Inside a record, never read by the game |
| 0x050 | 4 | File B: levels cleared per character | Progress, decoded in this report |
| 0x054 | 4 | File B: score | Progress, decoded in this report |
| 0x058 | 13 | File B: Ace Coin flags | Progress, decoded in this report |
| 0x065 | 3 | File B: cleared level flags | Progress, decoded in this report |
| 0x068 | 2 | File B: current level and lives | Progress, decoded in this report |
| 0x06A | 1 | File B: game cleared | Progress, decoded in this report |
| 0x06B | 5 | File B: spare | Inside a record, never read by the game |
| 0x070 | 5 | File C: Yoshi Egg flags | Progress, decoded in this report |
| 0x075 | 3 | File C: spare | Inside a record, never read by the game |
| 0x078 | 4 | File C: levels cleared per character | Progress, decoded in this report |
| 0x07C | 4 | File C: score | Progress, decoded in this report |
| 0x080 | 13 | File C: Ace Coin flags | Progress, decoded in this report |
| 0x08D | 3 | File C: cleared level flags | Progress, decoded in this report |
| 0x090 | 2 | File C: current level and lives | Progress, decoded in this report |
| 0x092 | 1 | File C: game cleared | Progress, decoded in this report |
| 0x093 | 5 | File C: spare | Inside a record, never read by the game |
| 0x098 | 16 | Shared record, second copy | Second copy of the above |
| 0x0A8 | 40 | File A, second copy | Second copy of the above |
| 0x0D0 | 40 | File B, second copy | Second copy of the above |
| 0x0F8 | 40 | File C, second copy | Second copy of the above |
| 0x120 | 224 | Blocks 36 to 63 | Never written by the game |

## Save file

| Item | Value |
| --- | --- |
| File | sma.sav |
| Size | 512 bytes |
| SHA-256 | f258df5b14144bc97334d8aa3d66039504475848733f95364708b8280cbbd811 |
| Shared record | both copies pass their checksum, identical |
| File A | both copies pass their checksum, identical |
| File B | both copies pass their checksum, identical |
| File C | both copies pass their checksum, identical |

## Appendix: files and methodology

### Files

Everything for this report is in one folder. The game ROM is not included.

| File | What it is |
|---|---|
| `index.html`, `report.md` | The report. |
| `input/sma.sav` | The 512-byte cartridge save, as dumped from the cartridge with an Epilogue GB Operator. |
| `input/screen.json` | Values read from the game's own screens, compared with the decoding by `verify.py`. |
| `data/save.json` | Everything decoded from the save. |
| `decode.py` | Save to `data/save.json`. |
| `render.py` | `data/save.json` and this file to the report. |
| `verify.py` | Checks on the decoding. |
| `account.py`, `data/coverage.json` | What every byte of the save is. |
| `screens/`, `screens.py`, `emu.c` | The screenshots, the script that captures them, and the small mGBA driver it uses. |
| `tool/` | A browser page that builds this report from any save, running `decode.py` and `render.py` with [Pyodide](https://pyodide.org). The save stays in the browser. |
| `README.md` | How to run the scripts. |

To rebuild the screenshots, build the driver with `cc -O2 emu.c -o emu -lmgba`, then run
`uv run screens.py --rom /path/to/game.gba --emu ./emu`.

ROM used: Super Mario Advance (USA, Europe), game code `AMAE`, SHA-1
`f071d45d8f5cb05b48d7d2b804c6cb6a79ad96fb`, SHA-256
`d29dec02caacbf449e2a93c6042258b0669542e102eb0e6fd0eb92a5411e0244`.

### Sources and how the layout was found

[Normmatt/sma](https://github.com/Normmatt/sma) (commit `6b08ba8`, January 2019) is a disassembly
that rebuilds this exact ROM. It is not a decompilation: functions and variables are unnamed. It
supplied function boundaries and RAM symbols. The layout came from reading the machine code:

- the EEPROM library (`EEPROM_V120`) at `0x080B68F8` to `0x080B6C5C`,
- the routines that load, check, repair and write the save, `0x0802687C` to `0x08028764`,
- the code that uses the values: the file select screen (`0x08002E70`), the Mario Bros. record
  (`0x0800D158`), Yoshi Egg and level-clear updates (`0x0803B5A0`, `0x0804D458`), the ending
  (`0x0805369C`) and its character tally (`0x08055F3C`).

The [Data Crystal RAM map](https://datacrystal.tcrf.net/wiki/Super_Mario_Advance/RAM_map) agrees on
the score and current level addresses. No save editor or published save layout was found.

### Save layout

The cartridge has a 4 Kbit EEPROM: 64 blocks of 8 bytes. A dump holds each block in reverse order
of the game's memory, so the first eight bytes read `....EAMA` in the file and `AMAE....` in the game.
Offsets below are in the game's order. Numbers are little-endian.

| Offset | Content |
|---|---|
| `0x000` | The text `AMAE`. |
| `0x004` | Checksum of the shared record, then of files A, B and C: 16 bits each, the plain sum of the record's bytes. |
| `0x010`, `0x098` | Shared record, 16 bytes, two copies. |
| `0x020`, `0x0A8` | File A, 40 bytes, two copies. |
| `0x048`, `0x0D0` | File B. |
| `0x070`, `0x0F8` | File C. |
| `0x120` | Never written. |

The game uses the first copy that matches its checksum, then the second.

| Offset in the shared record | Content |
|---|---|
| `0x0`, `0x4` | Super Mario 2 top score (stored as a tenth of what is shown), Mario Bros. top score. |
| `0x8` | Highest Mario Bros. phase reached. |

| Offset in a file | Content |
|---|---|
| `0x00` | Yoshi Eggs: 2 bits per level, lowest bit first. |
| `0x08` | Levels cleared by Mario, Peach, Toad and Luigi, one byte each, capped at 99. |
| `0x0C` | Score, stored as a tenth of what is shown. |
| `0x10` | Ace Coins: 5 bits per level. |
| `0x1D` | Cleared levels: 1 bit per level. |
| `0x20`, `0x21` | Current level (0 is 1-1, 19 is 7-2) and lives. |
| `0x22` | Game cleared. |

The ending code is a good cross-check of the three bit fields: it sets egg bit 38, coin bits 95 to
99 and cleared bit 19, which are exactly where the twentieth level falls.

### Checks

- All checksums pass and each second copy is identical.
- Loaded in mGBA, the game's working copy of the save is byte for byte the dump with each block reversed.
- The file select, player select, level map and level card screens show the decoded values
  (`input/screen.json`).
- Edited copies of the save, checksums fixed: the game showed the new lives, score, current level, top
  score, cleared levels, starred levels, a second file, and, with the cleared flag set, the Yoshi
  Challenge with eggs in the expected places.
- With the first copy of a record damaged, the game loaded the second.
- In memory, Mario Bros. Classic had the decoded top score, and its phase counter read 1 in phase 1.
- File A's per-character counts add up to its levels cleared.

### Confidence and gaps

- **Which character is which count** is inferred. The game numbers its characters Mario, Peach, Toad,
  Luigi (read from memory on the player select screen) and the four counts are in one block of four.
  The ending that displays them was not reached, and the code that adds to them was not found.
- **Mario Bros. records** were not seen on a screen. They rest on the writing routine and on memory.
- **Ace Coin numbers** are bit positions. Which coin in a level each bit stands for was not traced.
- The save holds no play time, date or name, and nothing about a level in progress beyond its Ace Coins.
  It does not record how the last session ended.

