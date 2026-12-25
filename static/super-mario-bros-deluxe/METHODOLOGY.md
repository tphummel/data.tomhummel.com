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

**Screens and memory**, with the save as it is:

- Work RAM after opening each of the three Original files matches the decoded level, hard mode,
  lives, clear state and cleared levels. The For Super Players file was compared the same way once.
- The file select, ranking, Challenge grid and total, the For Super Players menu and the 2003
  calendar entry match what the screens show (`input/screen.json`).
- Score, target and red coins match the level screen on all 24 Challenge levels with a score.
  The screen for 6-4, which has none, shows 0.
- 4 June 2002 opens as a marked day titled NEW DATE, the title a new entry starts with.
- The Boo on 1-1, and album pages 1 to 3, match.
- The score medal flag is set on exactly the levels whose score reaches the ROM's target.
- The level scores add up to the stored total.

**Changed copies**, opened by hand:

- Each calendar mark number, set in turn, shows: 0 heart, 1 smiley, 2 exclamation mark, 3 heart
  flag, 4 diamond flag, 5 star flag, 6 spade flag, 7 club flag.
- With every album flag set, all the pictures open, and each caption matches the one decoded for
  that position.

**Played**, by `experiments.py`. It writes into work RAM to move about (position, fire power, no
damage), then lets the game's own code respond:

- Finishing 1-3 opens exactly 1-3 in Challenge. Loading a file opens nothing by itself.
- The file menu's Clear changes one byte, the file's in-use flag. Open levels stay open.
- A save from the pause menu writes the score, coins, size and fire power on screen.
- A game over opens You vs. Boo at 100,000 and not at 99,990, and For Super Players at 300,000
  and not at 299,990.
- The score bar gives the first album picture at a total of 1,160,000 and not at 1,159,990.
- A fireball kill sets the picture for that world's Bowser. Worlds 1, 2, 3, 5 and 6 were fought
  in their own castles. For 4, 7 and 8, whose castles are mazes, the fight was in 1-4 with the
  game's level number changed.
- A race win stores the race timer as the best time, and a fast one turns the 1-1 Boo black.
- Changing a course's stored goal changes the speed the game works out for Boo, and Boo visibly
  falls behind.

### You vs. Boo

The 16 bytes at 0x3F2 are where each course ends, one number per course. On winning, the game
stores the player's position there, which is the same goal, so on this save all eight still equal
the ROM's (`Data075C16`). At the start of a race it divides the goal, less 32, by the best time,
and Boo flies that many pixels a frame.

The colour depends on three best-time limits for each course (`Data1368AC`, `BC` and `CC`).

### Read from the code, not seen in play

- **Earlier games:** the only calls to the routine that opens a Challenge level come from
  finishing a level. The one other path that opens them all is disabled debug code. Finishing by
  the flagpole was played; finishing by a castle's axe and using a warp pipe were not.
- **Album conditions** other than the score bar and the Bowsers.
- **Seconds:** race times are frame counts, converted at 59.73 frames a second. The game never
  shows a time.

### Not established

- When the cartridge was played, for how long, by whom or how many files were cleared and
  started again. The save holds no play time, death count or save date.

### Dead ends

- Data Crystal's pages refused automated requests, so the disassembly and its spreadsheet were
  used alone.
- The emulator driver used for the Game Boy Advance reports dumps the wrong memory for this
  console. `emu.c` here reads the eight work RAM banks.
- Reaching a Bowser by moving Mario straight to him leaves the camera behind, so the level has to
  be walked.
- The driver first ignored `release`, so values it was holding in memory never let go. Results
  from before the fix were thrown away and run again.
