# Tetris DX

**Profile:** ZZZZZZZZ · **Power:** 0 · **Total lines:** 0 · **Finished games:** 5 or more · **Best Marathon:** 134

This came from a used cartridge, so the games in it were most likely played by an earlier owner.

Have a save of your own? [Build a report from it](tool/index.html).

## From the game

![Profile 1 and its DATA panel](screens/data.png)

![The only record table with anything in it](screens/records.png)

Tetris © Elorg and The Tetris Company. Tetris DX © Nintendo. Screenshots are of the game running this save.

## What a profile records

| Kept | What it is | Shown by the game |
| --- | --- | --- |
| Name | Up to 8 characters | Yes |
| Total lines | Lines from every finished Marathon, Ultra and 40 Lines game | Yes |
| Power | A skill rating that leans towards recent games | Last four digits |
| Games counted | Stops at 5, so it is not a lifetime total | No |
| Singles, doubles, triples, tetrises | For each of the last five games | As shares of all clears (DATA) |
| When each kind of clear last happened | For each of the last five games | No |
| Pieces placed | For each of the last five games | No |
| Time the last piece locked | For each of the last five games, in steps of about 1.07 s | No |

Not kept in a profile: scores, mode, starting level, height, dates, wins and losses, or anything about games older than the last five beyond their lines and their effect on power. Scores and times go to the record tables, which all profiles share.

### Which games count

| Game | Written to the profile |
| --- | --- |
| Marathon, Ultra, 40 Lines | Yes, at game over |
| VS. COM | No: a lost match changed nothing |
| Left unfinished | No |
| Two players by link cable | Not tested |
| As Guest | Yes, but erased at the next power-on |

### How power works

A game is worth its score (less most of the soft-drop points) divided by its lines. That is cut to nothing with no lines, a quarter for 1 to 10, half for 11 to 15 and three quarters for 16 to 20. The new power is the average of the old power, counted once for each earlier game up to five, and this game.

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

## A hidden erase button

On the title screen, pressing Up, Left, Right, Select, B, A erases every profile and record, with no question asked. It was found in the game's code and tried on a copy of the save. Do not try it on a cartridge you care about.

## Every byte

Where each of the 8,192 bytes of the save goes.

| Kind | Bytes | Share |
| --- | --- | --- |
| Records and history, decoded | 96 | 1.2% |
| Working memory of the game in progress (not reported) | 624 | 7.6% |
| Text and figures drawn for the menus (a copy of records above) | 0 | 0.0% |
| Header and checksums | 16 | 0.2% |
| Named bookkeeping | 1 | 0.0% |
| Not identified | 0 | 0.0% |
| Never written (all zero) | 7,455 | 91.0% |

**Every block that has been written**

| Offset | Block | Kind | Written | Size |
| --- | --- | --- | --- | --- |
| 0x0000 | Header text TETRISDXCOLOR200 | check | 16 | 16 |
| 0x0010 | Six name slots: three profiles, three received | progress | 48 | 48 |
| 0x0040 | Name lengths and two counts | state | 1 | 8 |
| 0x0b00 | Menu text buffer | game | 63 | 255 |
| 0x0c00 | Game in progress: clock, counters, board, pieces | game | 561 | 1024 |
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
  addresses and the power calculation. A lead, checked against the code.
- [lightbulb-sun/tetrisdx-harddrop](https://github.com/lightbulb-sun/tetrisdx-harddrop) at `1d7e2a8`
  (2025-04-21): the button bit order.
- [TetrisWiki](https://tetris.wiki/Tetris_DX): modes and scoring.

### Layout

Offsets are into the file. Add `0xA000` for the address on the Game Boy.

| Offset | Contents |
|---|---|
| `0000` | `TETRISDXCOLOR200`. If it differs at power-on, all 8 KiB are cleared |
| `0010` | Six names of 8 bytes: profiles 1 to 3, then three received by link cable |
| `0040` | Six name lengths, then two counts |
| `08FF`-`0FFF` | The game in progress and its checksum. Left out of this report |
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

**Clock:** the game counts time in units of 64 frames, about 1.07 seconds.

### Checks

- The game showed the same name, power, total lines, clear shares and three Marathon scores.
- The VS. COM record's 68 pieces and 129 clock steps are the sums of the five games in the history.
- Marathon, Ultra and 40 Lines games were topped out in the emulator; each added a game to the profile.
  A VS. COM match lost 3 to 0 changed neither the profile nor its VS. COM record. Winning one was not tried;
  the code skips the piece and clear counters in that mode.
- Names, power, total lines, clear shares and the Ultra and 40 Lines table positions were tested by
  writing known values into a copy and reading the screens. The 40 Lines time was checked only that far,
  not by finishing a 40 Lines game.

### What is not known

- When any of this happened, or who played: the save holds no dates.
- How many games were played beyond five. A record table entry cannot be tied to a game in the history,
  which keeps no score.
- The power calculation comes from the code and `tdxpower`; it was not tested value by value.
- Two-player link games were not tried, and no received profile was present to check.

### Rebuild

See [`README.md`](README.md).

