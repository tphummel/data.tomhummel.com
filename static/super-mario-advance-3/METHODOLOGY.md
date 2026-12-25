## Files

Everything for this report is in one folder. The game ROM is not included.

| File | What it is |
|---|---|
| `index.html`, `report.md` | The report. |
| `input/sma3.sav` | The 8 KiB cartridge save, as dumped from the cartridge with an Epilogue GB Operator. |
| `input/screen.json` | Values read from the game's own screens, compared with the decoding by `verify.py`. |
| `data/save.json` | Everything decoded from the save, including all 72 level slots of each file. |
| `data/tables.json` | The level names, read from the ROM. |
| `tables.py` | Rebuilds `data/tables.json` from your own ROM. |
| `decode.py` | Save to `data/save.json`. |
| `render.py` | `data/save.json` and this file to the report. |
| `verify.py` | Checks on the decoding. |
| `account.py`, `data/coverage.json` | What every non-blank byte of the save is. |
| `screens/`, `screens.py`, `emu.c` | The screenshots, the script that captures them, and the small mGBA driver it uses. |
| `tool/` | A browser page that builds this report from any save, running `decode.py` and `render.py` with [Pyodide](https://pyodide.org). The save stays in the browser. |
| `README.md` | How to run the scripts. |

ROM SHA-256: `a8bb331a6f0ff7af4387df9ac8566ae395863c2f79a5a597528a64c8bff57941` (USA). The save's
SHA-256 is in the table above.

## Sources

- [KarisaAdvynia/sma3-disasm](https://github.com/KarisaAdvynia/sma3-disasm), commit `4dc9616`
  (10 December 2026): a disassembly of this exact ROM. The layout comes from its save routines in
  `asm/GameMode03.asm` and `asm/SharedSubroutines.asm`.
- The [documentation spreadsheet](https://docs.google.com/spreadsheets/d/1CTFCkLnR21BXwHq5X9ldGkFWHairEo8TILOWzcE1nwE/)
  linked from it, read in December 2026: RAM map, sprite list and notes on the EEPROM.

Only names and numbers were copied here.

## Save layout

The dump has every 8-byte block reversed, as EEPROM saves do. The offsets below are after reversing
each block back.

| Offset | Content | Second copy |
|---|---|---|
| `0x010` | Header: `0xD969`, four bytes saying where each record is stored, checksum. | `0x020` |
| `0x080` | Shared record, `0x18` bytes, text `SMA3MWE0`. | `0x0C0` |
| `0x100` | File A, `0xF0` bytes, text `AYE0`. | `0x280` |
| `0x400` | File B. | `0x580` |
| `0x700` | File C. | `0x880` |

The checksums differ by record. A file's is the sum of its 16-bit words with the checksum taken as 0.
The shared record's is the sum of its bytes. A header's is `0xFFFF` minus the sum of its first six bytes.

The four header bytes are for the shared record and files A to C. All read 1, the normal location.
The game has spare locations further into the EEPROM for when a write fails; none has been used.

| Offset in a file | Content |
|---|---|
| `0x06`, `0x08` | Lives, coins. |
| `0x0A` | Controls: 0 Patient, 2 Hasty. |
| `0x0C` | One-time messages seen (bits 7, 6, 5). |
| `0x0E` | Eggs carried, times two. |
| `0x10` | Last level entered. |
| `0x12` to `0x2C` | Inventory, 27 slots, one byte each. |
| `0x2E` to `0xBD` | 72 level slots, two bytes each: best score, then flags (`0x80` open, `0x01` cleared). |
| `0xC4`, `0xC6` | World map cursor. |
| `0xC8` to `0xD3` | Carried eggs, as sprite numbers. |
| `0xD4` | Deaths. It stops counting once the ending for a perfect file has been seen. |
| `0xD6` | Cursor position of the last level entered. |
| `0xD8`, `0xD9` | File started; ending for a perfect file seen. |

Each world has twelve level slots: levels 1 to 8, the Secret level, the Extra level, the Bonus game
and one for the controls icon. World 1's last slot holds the introduction.

| Offset in the shared record | Content |
|---|---|
| `0x0C`, `0x10` | Mario Bros. high score and best phase. |
| `0x11` | Sleep Mode settings: bit 0 Basic Sleep, bit 1 Auto Sleep. |
| `0x12` | Last file played. |
| `0x14` | Worlds completed at 1,000 points, one bit each. |
| `0x16` | Fewest deaths on a perfect file, less one. |

## Scores

A level's score is stars (up to 30) plus red coins (20) plus flowers (10 each, five of them). The save
keeps only the total, so stars, coins and flowers cannot be separated. The "Flowers" column gives the
counts that the total allows.

The rewards at 200, 300, 500, 700 and 800 world points come from `WorldScore_GiveBonus` in the
disassembly.

On the first clear of 6-8, the level select code (`asm/WorldLevelSelect.asm`, around `0x08005DD6`)
opens the Secret level of all six worlds. This was read from the code and not played.

## Checks

Run `uv run verify.py`. Beyond it, in mGBA:

- **Working memory.** After loading each file, its 240 bytes at `0x03006278` were identical to the
  save. The shared record at `0x03006260` differed only in its checksum, which is not kept in memory,
  and in "last file played", which loading a file changes.
- **Screens.** World 1 scores and totals of all three files, lives and coins, the Mario Bros. records,
  the world on each file's picture, and all 22 of file A's items.
- **Change and look.** In a copy of the save, the ninth and tenth level slots of World 1 were given
  scores of 11 and 22 and the checksum fixed. The score screen showed 11 under "Secret" and 22 under
  "Extra".
- **Sleep settings.** In copies of the save, the byte at `0x11` was set to 0, 1, 2 and 3. The Options
  screen showed Basic Sleep on for 1 and 3, and Auto Sleep on for 2 and 3.

Not checked on screen: the death count, the control setting and the two "best 100%" records. The
first two were matched in working memory, and their meanings come from the disassembly.

## What is not known

- One byte at `0x13` of the shared record. The game copies it to memory after reading the files, and no
  use of it was found. It is 0 here.

## Dead ends

- The spreadsheet's RAM map starts the inventory at `0x03006290`. The game's own code clears and
  compacts 27 slots from `0x0300628A`, and the inventory on screen starts there.

## Rebuilding

```sh
uv run tables.py GAME.gba
uv run decode.py
uv run account.py
uv run render.py
uv run verify.py
```
