## Files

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

## Sources and how the layout was found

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

## Save layout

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

## Checks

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

## Confidence and gaps

- **Which character is which count** is inferred. The game numbers its characters Mario, Peach, Toad,
  Luigi (read from memory on the player select screen) and the four counts are in one block of four.
  The ending that displays them was not reached, and the code that adds to them was not found.
- **Mario Bros. records** were not seen on a screen. They rest on the writing routine and on memory.
- **Ace Coin numbers** are bit positions. Which coin in a level each bit stands for was not traced.
- The save holds no play time, date or name, and nothing about a level in progress beyond its Ace Coins.
  It does not record how the last session ended.
