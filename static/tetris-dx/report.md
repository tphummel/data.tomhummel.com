# Tetris DX

**Profile:** ZZZZZZZZ · **Power:** 0 · **Total lines:** 0 · **Finished games:** 5 or more · **Best Marathon:** 134 · **Unfinished game:** 933

Have a save of your own? [Build a report from it](tool/index.html).

## From the game

![The unfinished game, brought back by setting the resume flag on a copy of the save](screens/continue.png)

![Profile 1 and its DATA panel](screens/data.png)

![The only record table with anything in it](screens/records.png)

![What the cartridge would have asked, had the game been paused](screens/prompt.png)

Tetris © Elorg and The Tetris Company. Tetris DX © Nintendo. Screenshots are from my own cartridge's game.

## The game that was never finished

Profile 1 was 7 lines into a Marathon game that has no entry in the profile's history, so it never reached the game over screen. It was not paused, so the game will not offer to continue it. The board is still in memory.

Its 933 points would have been first in the level 0 records, where the best score saved is 134.

| Figure | Value |
| --- | --- |
| Mode and starting level | Marathon, level 0 |
| Score | 933 |
| Lines | 7 |
| Pieces placed | 23 |
| Game clock | 61.1 seconds |
| Pieces per minute | 24 |
| Falling piece and next | T, then T |

```
..........
..........
..........
..........
..........
..........
..........
..........
..........
..........
..........
..........
..........
..........
...S......
...SS.T.T.
T.LJSTTTT.
I.ZTTSSLLI
```

### Where the points came from

| Source | Times | Points |
| --- | --- | --- |
| Singles | 1 | 40 |
| Triples | 2 | 600 |
| Soft drop | - | 293 |
| Total |  | 933 |

This adds up to the saved score exactly, using the standard Nintendo values of 40, 100, 300 and 1,200 points times one more than the level (level 0).

### The final moments

| About | Event |
| --- | --- |
| 53 s | last triple |
| 56 s | last single |
| 58 s | last piece locked |
| 61 s | where the clock stopped |

The game keeps time in steps of 64 frames (about 1.07 seconds), and only the latest time for each kind of clear.

## Profiles

| Slot | Name | Power | Total lines | Games counted |
| --- | --- | --- | --- | --- |
| 1 | ZZZZZZZZ | 0 | 0 | 5 or more |
| 2 | not created | - | - | none |
| 3 | not created | - | - | none |
| Guest | GUEST | - | - | none |

### ZZZZZZZZ: the last 5 finished games

| Game | Pieces | Time | Pieces per minute | Singles | Doubles | Triples | Tetrises |
| --- | --- | --- | --- | --- | --- | --- | --- |
| most recent | 10 | 6 s | 94 | 0 | 0 | 0 | 0 |
| 1 before | 11 | 15 s | 44 | 0 | 0 | 0 | 0 |
| 2 before | 20 | 61 s | 20 | 0 | 0 | 0 | 0 |
| 3 before | 12 | 29 s | 25 | 0 | 0 | 0 | 0 |
| 4 before | 15 | 27 s | 34 | 0 | 0 | 0 | 0 |

In all: 68 pieces in 138 seconds.

The total of lines is zero, so no finished game on this profile has cleared a single line. That is also why its power rating is 0.

### VS. COM records

The computer opponent modelled on a player is built from these: the power rating and the sum of the games in the history.

| Slot | Kind | Name | Power | Pieces | Time | Clears |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | profile | ZZZZZZZZ | 0 | 68 | 138 s | 0 |

## Record tables

### Marathon, level 0

| Place | Name | Score |
| --- | --- | --- |
| 1 | ZZZZZZZZ | 134 |
| 2 | ZZZZZZZZ | 112 |
| 3 | ZZZZZZZZ | 100 |

The cartridge has room for 80 tables: Marathon and Ultra for each starting level 0 to 9, and 40 Lines for each level and each height 0 to 5. 1 table holds anything.

## Never tried

| What | Done |
| --- | --- |
| Marathon tables with a record | 1 of 10 |
| Ultra tables with a record | 0 of 10 |
| 40 Lines tables with a record | 0 of 60 |
| Profiles created | 1 of 3 |
| Friends' profiles received by link cable | 0 of 3 |

## The second cartridge

The second cartridge's dump holds no save. It has no header, and nothing recognisable is left behind:

| Test | Result | Expected of noise |
| --- | --- | --- |
| Header bits that match | 61 of 128 | about half |
| Blocks with a valid checksum | 0 of 90 | none |
| Zero bytes (a real save is mostly zero) | 1 of 8,192 | very few |
| Even-numbered bits set | 84% | lopsided, as unpowered memory often is |
| Odd-numbered bits set | 23% | lopsided the other way |

This is what memory looks like after it has lost power, most often because the cartridge's battery is flat. A poor contact during the dump could also cause it, so cleaning the contacts and dumping again is worth a try. To test the battery, start the game, make a profile, switch off for a few minutes and switch on again.

## Under the hood

### The piece queue

The save holds a queue of 128 pieces, copied at the start of the game from a fixed order of 112 in the game's program, beginning here at position 17. In solo games only the first of them is used; the rest of the pieces are drawn from the hardware timer as you play.

`ILTOLJTSTZSSJTIISJZOLJOTOSTZSTIOJOZTSZILOLSZTTILSJOLJOJSZISLLJLLJZSTJITLIOZZIOZIZSTIOLLJZTZLLOJOSTZSTIOJOZTSZILOLSZTTILSJOLJOJSZ`

### A hidden erase button

On the title screen, pressing Up, Left, Right, Select, B, A erases every profile and record, with no question asked. It was found in the game's code and tried on a copy of the save. Do not try it on the cartridge.

## Every byte

Where each of the 8,192 bytes of the save goes.

| Kind | Bytes | Share |
| --- | --- | --- |
| Records and history, decoded | 96 | 1.2% |
| The last game, decoded | 443 | 5.4% |
| Text and figures drawn for the menus (a copy of records above) | 63 | 0.8% |
| Header and checksums | 16 | 0.2% |
| Named bookkeeping | 2 | 0.0% |
| Working memory, not identified | 117 | 1.4% |
| Never written (all zero) | 7,455 | 91.0% |

**Every block that has been written**

| Offset | Block | Kind | Written | Size |
| --- | --- | --- | --- | --- |
| 0x0000 | Header text TETRISDXCOLOR200 | check | 16 | 16 |
| 0x0010 | Six name slots: three profiles, three received | progress | 48 | 48 |
| 0x0040 | Name lengths and two counts | state | 1 | 8 |
| 0x0048 | Unnamed bytes in working memory and between blocks | unknown | 117 | 3629 |
| 0x0b00 | Menu text buffer: names and scores as last drawn | copy | 63 | 255 |
| 0x0c00 | Game clock | live | 2 | 3 |
| 0x0c08 | Profile, mode, level, height, music, game state | live | 3 | 8 |
| 0x0c10 | Clears, when each last happened, pieces, time | live | 6 | 20 |
| 0x0c24 | Lines and score | live | 3 | 6 |
| 0x0d00 | Board, with its walls | live | 304 | 304 |
| 0x0f00 | Piece queue | live | 113 | 128 |
| 0x0f80 | Falling piece: position, turn, current and next | live | 7 | 8 |
| 0x0f89 | Score and lines as displayed | live | 3 | 7 |
| 0x0fb0 | Piece repeat limiter | state | 1 | 2 |
| 0x0fb2 | Soft-drop points | live | 2 | 2 |
| 0x1000 | Top three: Marathon level 0 | progress | 31 | 38 |
| 0x1c80 | Profile 1 | progress | 13 | 128 |
| 0x1e80 | VS. COM record 1 | progress | 4 | 32 |

## Save file

| Item | Value |
| --- | --- |
| File | cart1.sav |
| SHA-256 | e5f64943624f546e4b324cb9d3dad5dc6293e2b6b01185ed8304a15d0a43e5e7 |
| Header | present |
| Profile checksums | 1 pass |
| Record table checksums | 1 pass |

## Appendix: files and methodology

## Files and methodology

### Files

| File | What it is |
|---|---|
| [`input/cart1.sav`](input/cart1.sav) | The cartridge dump this report describes, unmodified |
| [`input/cart2.sav`](input/cart2.sav) | A second cartridge's dump, which holds no save |
| [`input/screen.json`](input/screen.json) | Values read from the game's screens |
| [`decode.py`](decode.py) | Save to [`data/save.json`](data/save.json) |
| [`tables.py`](tables.py) | The piece order, read once from the ROM into [`data/tables.json`](data/tables.json) |
| [`account.py`](account.py) | What every byte is, into [`data/coverage.json`](data/coverage.json) |
| [`render.py`](render.py) | `index.html` and [`report.md`](report.md) |
| [`verify.py`](verify.py) | Checks |
| [`screens.py`](screens.py), [`emu.c`](emu.c) | Screenshots from power-on, with an mGBA driver |
| [`tool/`](tool/index.html) | The browser upload tool |

### Fingerprints

| File | SHA-256 |
|---|---|
| ROM, both cartridges (not included) | `d349dc93423c6abcd775d3b6a8797df715a44a42ec837afb21bf17ae43b40a9e` |
| `cart1.sav` | `e5f64943624f546e4b324cb9d3dad5dc6293e2b6b01185ed8304a15d0a43e5e7` |
| `cart2.sav` | `e6b95d6f29075c2271e155f111c672566b013cc1cc85e2706d381c1cd73f3f0a` |

### Sources

No decompilation of Tetris DX was found, so the save routines were read from the ROM's machine code.

- [Dunspixel/tdxpower](https://github.com/Dunspixel/tdxpower) at `71ffa10` (2024-07-19): the profile
  addresses, the counter addresses and the power calculation. A lead, checked against the code.
- [lightbulb-sun/tetrisdx-harddrop](https://github.com/lightbulb-sun/tetrisdx-harddrop) at `1d7e2a8`
  (2025-04-21): the button bit order and the falling piece's height.
- [TetrisWiki](https://tetris.wiki/Tetris_DX): modes and scoring.

### Layout

Offsets are into the file. Add `0xA000` for the address on the Game Boy.

| Offset | Contents |
|---|---|
| `0000` | `TETRISDXCOLOR200`. If it differs at power-on, all 8 KiB are cleared |
| `0010` | Six names of 8 bytes: profiles 1 to 3, then three received by link cable |
| `0040` | Six name lengths, then two counts |
| `08FF`, `09FF`, `0AFF` | Three copies of the sum of `0B00`-`0FFF`, written on pause |
| `0C00`-`0CFF` | The game in progress: clock, mode, counters, score |
| `0D00` | Board: 19 rows of 16 bytes, the middle 10 playable; the top row is hidden |
| `0F00` | Queue of 128 pieces |
| `0F80` | Falling piece, current and next; score and lines in decimal |
| `0FB2` | Soft-drop points |
| `1000`, `1180` | Marathon and Ultra tables, one per starting level |
| `1300` + `180` × height | 40 Lines tables, one per starting level |
| `1C80` + `80` × n | Profiles 1 to 3 and Guest |
| `1E80` + `20` × n | VS. COM records: three for profiles, three received |

**Blocks** are `[sum][0xCB][data]`, where the sum is the low byte of everything after it. Profiles are 128
bytes, VS. COM records 32 and record tables 38. A block that fails is treated as empty. The guest
profile is cleared at each power-on.

**Profile:** byte 2 is games counted (stops at 5); 3-5 total lines in decimal, lowest first; 7-8 power;
from byte 9, five games of 20 bytes, newest first. Each game is ten 16-bit values: singles, doubles,
triples, tetrises, the time of the last of each, pieces placed, and the time the last piece locked.

**VS. COM record:** byte 2-3 power, then the same ten values summed over the games in the history.

**Record table:** three 8-byte names from byte 2, then three 4-byte values. Scores are decimal, highest
byte first. 40 Lines stores minutes, then seconds.

**Names:** `0x80` to `0x9F` are `ABCDEFGHIJKLMNOPQRSTUVWXYZ. !?/-`, `0xA0` to `0xA9` are digits, `0x7F`
is blank.

**Pieces** are numbered I, T, Z, S, J, L, O from 0. **Board cells:** `80` O, `88` L, `90` J, `98` T,
`A0` Z, `A8` S, `B0` to `B3` I, `FB` empty, `FF` wall.

**Clock:** `0C00` counts to 63 frames and `0C01` counts those, so one step is about 1.07 seconds.

### Checks

- The game showed the same name, power, total lines, clear shares and three Marathon scores.
- With the resume flag set on a copy, the game offered to continue and showed 933 points, 7 lines and
  level 0, with the board drawn here.
- 1 single and 2 triples at level 0 are 640 points; with 293 soft-drop points that is the saved 933.
- The VS. COM record's 68 pieces and 129 clock steps are the sums of the five games in the history.
- A game played in the emulator wrote the clock, piece count and time as described.
- Names, power, total lines, clear shares and the Ultra and 40 Lines table positions were tested by
  writing known values into a copy and reading the screens. The 40 Lines time was checked only that far,
  not by finishing a 40 Lines game.
- Each piece number and board tile was written into a copy and looked at.
- The title screen's demonstration games write to the same working memory, but with no profile marked;
  the unfinished game is marked as profile 1's. Their scores also differ.

### What is not known

- When any of this happened: the save holds no dates.
- How many games were played beyond five, or in what order relative to the record table. A table entry
  cannot be tied to a game in the history, which keeps no score.
- Why the last game stopped. It was not paused, so switching off or resetting is the likely cause.
- Much of `0C30`-`0CFF`, `0E40`-`0EFF` and `0F80`-`0FBF` is timers and animation that was not identified.
  Nothing in this report depends on it.
- Received profiles are decoded by analogy with local ones; none was present to check.

### Dead ends

- The first idea for the 933-point game was a title screen demonstration. Three demonstrations were run
  and none matched.
- The clock looked like seconds. The code wraps at 64 frames, not 60.
- A copy with the resume flag set was rejected at first: the stored sum is taken as if the flag were
  already set.

### Rebuild

See [`README.md`](README.md).

