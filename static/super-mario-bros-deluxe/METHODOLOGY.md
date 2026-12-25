## Appendix: how this was worked out

### Inputs

| What | Detail |
|---|---|
| Save | `input/smbdx.sav`, 8,192 bytes, SHA-256 `d56484bfb26f551e161dc12184ff0e5b9c61a87556c7c5938d03e8c73cab6488` |
| ROM (not committed) | Super Mario Bros. Deluxe (USA, Europe) (Rev A), 1 MiB, SHA-256 `db81dd4acbd0c7a3b9004f169ee278450c764c842ae777abd28073fbedf4078b` |
| Disassembly | [KarisaAdvynia/smbdx-disasm](https://github.com/KarisaAdvynia/smbdx-disasm) at `b073e07` (2023-11-25). Its stated hash is this ROM's. |
| Notes by the same author | [Documentation spreadsheet](https://docs.google.com/spreadsheets/d/19fShYqArSSwr_LNUHhCVjaquUkKdN37tw3Fd13LUB5c/), RAM map sheet, read 2026-12-25 |

### Layout

Offsets are into the save file (cartridge address minus 0xA000). Sums are 16-bit, little-endian,
and each block also needs a "written" byte equal to 1.

| Offset | Block | Flag | Sum | Bytes summed |
|---|---|---|---|---|
| 0x100, 0x140, 0x180, 0x1C0 | Game files | +0x18 | +0x19 | 0x19 |
| 0x200 | Ranking | 0x2AA | 0x2AB | 0xAB |
| 0x2AD | Challenge | 0x36D | 0x36E | 0xC1 |
| 0x370 | Unlocks, album, calendar dates | 0x3BE | 0x3C0 | 0x50 |
| 0x3F2 | You vs. Boo | 0x422 | 0x423 | 0x31 |
| 0x425 | 44 captions of 108 bytes | 0x16B5 | none | |
| 0x16B7 | Calendar marks | none | none | |

Scores in the files, the ranking and Challenge are stored divided by ten. The ROM's target
scores are not. Ranking names are (colour, tile) pairs. Captions are (character, attribute)
pairs in three lines of 18. Album flags run from the highest bit of the first byte.

### What was checked against the game

The save was loaded into mGBA, always as a throwaway copy.

- Work RAM after opening each of the three Original files matches the decoded level, hard mode,
  lives, clear state and cleared levels.
- The file select, ranking, Challenge grid and total, 1-1's score and target, album pages 1 to 3,
  the Boo on 1-1, the For Super Players menu and the calendar entry match what the screens show
  (`input/screen.json`).
- The score medal flag is set on exactly the levels whose score reaches the ROM's target.
- The level scores add up to the stored total.

### Read from the code, not seen on a screen

- **Earlier games:** the level-clear routine (`Sub034D36`, bank 03) is the only code that opens a
  Challenge level. The one other path that opens them all is disabled debug code.
- **Unlock thresholds** for For Super Players and You vs. Boo: banks 03 and 09.
- **Album conditions:** the code that sets each flag, with the caption. The mapping of the eight
  Bowser pictures to worlds comes from the table `Data0269A7`. Pictures 25 to 31 were not
  triggered in play.
- **The 1,160,000 score bar** is from the code that awards the first picture.
- **Race times** are frame counts, converted at 59.73 frames a second.

### Not established

- 16 bytes at 0x3F2: the game stores the player's horizontal position when a race record is set
  and reads it back. What it is used for was not traced.
- The marks on the calendar are stored as numbers 0 to 5. Only the exclamation mark was viewed.
- No play time, death count or save date exists anywhere in the save.

### Dead ends

- Data Crystal's pages refused automated requests, so the disassembly and its spreadsheet were
  used alone.
- The emulator driver used for the Game Boy Advance reports dumps the wrong memory for this
  console. `emu.c` here reads the eight work RAM banks.
