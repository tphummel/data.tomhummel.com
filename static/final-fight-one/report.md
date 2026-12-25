# Final Fight One

**Opponents defeated:** 4,517 · **Top score:** 1,977,432 · **Secrets unlocked:** 6 of 6 · **Ranking places taken:** 5 of 5 · **Difficulty set:** Very Easy · **Suspended game:** none

Have a save of your own? [Build a report from it](tool/index.html).

## From the game

![The ranking table, from the attract loop](screens/ranking.png)

![Both Alpha characters on the player select screen](screens/alpha.png)

![Opponents defeated, shown on leaving the options](screens/battle-point.png)

![The unlocked extra options](screens/extra.png)

![Options as saved](screens/options.png)

Game artwork © Capcom.

## Ranking

| Place | Score | Initials | Character | Behind 1st |
| --- | --- | --- | --- | --- |
| 1st | 1,977,432 | TOM | Guy | - |
| 2nd | 1,646,691 | TOM | Haggar | 330,741 |
| 3rd | 1,577,143 | TOM | Haggar | 400,289 |
| 4th | 1,471,040 | TOM | Haggar | 506,392 |
| 5th | 1,389,220 | TOM | Haggar | 588,212 |

| Character | Places | Best | Total of those scores |
| --- | --- | --- | --- |
| Haggar | 4 | 1,646,691 | 6,084,094 |
| Guy | 1 | 1,977,432 | 1,977,432 |

No factory entry is left. The lowest of the five, 1,389,220, is 27.8 times the best score the cartridge shipped with (50,000).

Factory table, before any play:

| Score | Name | Character |
| --- | --- | --- |
| 50,000 | CODY | Cody |
| 30,000 | HAGGAR | Haggar |
| 10,000 | GUY | Guy |
| 8,000 | A-CODY | Alpha Cody |
| 6,000 | A-GUY | Alpha Guy |

## Secrets

The game keeps one running count of opponents defeated, across every game played, and unlocks secrets as it grows. This save is at 4,517.

| Opponents | Unlocks | State |
| --- | --- | --- |
| 50 | Alpha Guy | unlocked |
| 200 | Up to 9 players | unlocked |
| 500 | Alpha Cody | unlocked |
| 800 | Stage select | unlocked |
| 1,300 | Colour change | unlocked |
| 2,000 | Rapid punch | unlocked |

Everything was open after 2,000. Another 2,517 opponents were defeated after that, 2.3 times the requirement in all.

## Settings

| Option | Saved value |
| --- | --- |
| Difficulty | Very Easy |
| Bonus life (Extend) | 200000 EVR |
| Players (lives) | 6 |
| Stage select | 1 |
| Rapid punch | off |
| Button A | Jump |
| Button B | Attack |
| Button L | (blank) |
| Button R | Ex Joy |
| Colour: Guy | 1 |
| Colour: Cody | 1 |
| Colour: Haggar | 1 |
| Colour: Alpha Guy | 1 |
| Colour: Alpha Cody | 1 |

These are the settings as last saved. The ranking does not record which difficulty or how many lives any score was made with.

## The last game

| Copy | Write | Suspended game | Character | Score | Lives | Continues |
| --- | --- | --- | --- | --- | --- | --- |
| Current | 206 | none | Haggar | 0 | 6 | 3 |
| Previous | 205 | a game in progress in Slum | Haggar | 0 | 6 | 3 |

Nothing is waiting to be resumed. The last character recorded is Haggar.

The cartridge keeps the write before this one too. It holds a game as Haggar in Slum with a score of 0, which the current copy has since closed.

## What is left

There is nothing left to unlock. What the game still offers is a higher score: the table has no other goal, and first place stands at 1,977,432.

No ranking score was made with Cody, Alpha Guy, Alpha Cody. That does not show they were never played: only the five best scores are kept.

The save does not record play time, game clears, the stage a ranked game reached, or any count for each character or enemy.

## Every byte

All 512 bytes of the save, in two copies of 256.

| Kind | Bytes | Share |
| --- | --- | --- |
| Progress and settings, decoded in this report | 218 | 42.6% |
| Marker, checksum and counter | 12 | 2.3% |
| Backup of a value above | 8 | 1.6% |
| Zero, no use found | 2 | 0.4% |
| Filler (0xE5), never used by the game | 272 | 53.1% |

| Offset | Content | Kind | Bytes per copy |
| --- | --- | --- | --- |
| 0x00 | Write counter | Marker, checksum and counter | 2 |
| 0x02 | Opponents defeated | Progress and settings, decoded in this report | 2 |
| 0x04 | Ranking table | Progress and settings, decoded in this report | 80 |
| 0x54 | Options | Progress and settings, decoded in this report | 15 |
| 0x63 | Last game: score | Progress and settings, decoded in this report | 8 |
| 0x6B | Last game: stage, continues, character, lives | Progress and settings, decoded in this report | 4 |
| 0x6F | Unused | Zero, no use found | 1 |
| 0x70 | Opponents defeated, backup | Backup of a value above | 4 |
| 0x74 | Filler | Filler (0xE5), never used by the game | 136 |
| 0xFC | Marker | Marker, checksum and counter | 2 |
| 0xFE | Checksum | Marker, checksum and counter | 2 |

The two copies differ at 0x00, 0x6B, 0xFE, 0xFF: the write counter, the suspended stage and the checksum.

## Save file

| Item | Value |
| --- | --- |
| File | final-fight-one.sav |
| SHA-256 | 86bd3499380264ebbdea711111353ee307a25632ab6766371b03c0944295e2d4 |
| Size | 512 bytes |
| Copies passing their checksum | 2 of 2 |
| Write counter | 206 |

## Appendix: files and methodology

### Files

All paths are relative to `static/final-fight-one/`.

| File | What it is |
|---|---|
| `index.html`, `report.md` | This report. |
| `input/final-fight-one.sav` | The cartridge save (512 bytes), unmodified. |
| `input/screen.json` | Values read from the game's screens. |
| `data/save.json` | Every decoded value. |
| `data/tables.json` | Factory ranking and unlock thresholds from the ROM, and names as the screens show them. |
| `data/coverage.json` | What each byte of the save is. |
| `tables.py` | ROM to `data/tables.json`. The only script besides `screens.py` that needs the ROM. |
| `decode.py`, `render.py`, `account.py`, `verify.py` | Save to JSON, report, byte accounting, checks. |
| `screens.py`, `screens/`, `emu.c` | Screenshots reproduced from power-on in mGBA. |
| `tool/` | The browser upload tool, which runs `decode.py` and `render.py`. |

- ROM: Final Fight One (USA), SHA-256 `c952ccc0bd0f65990db2c6ad0f309484d790691fcbdbae23d2cb29af4aa27989`. Not in the repository.
- Save: SHA-256 `86bd3499380264ebbdea711111353ee307a25632ab6766371b03c0944295e2d4`
- Emulator: mGBA 0.10.2

### How the work went

No decompilation or save editor was found (web search, 25 December 2026). Cheat-code lists gave a few working-memory
addresses, used only as leads. The layout came from the game itself.

1. **The screens.** The attract loop's ranking showed the five scores, and the battle point screen the count of 4,517.
2. **Byte order.** The initials read `MOT` in the file. Reversing each 8-byte unit, the size of one EEPROM transfer, put every value in order.
3. **Checksum.** Negated sum of the first 127 little-endian 16-bit words. It passes for both copies.
4. **Change and look.** Each option was changed in the menus on a scratch copy and the save compared. The game writes settings when a game starts, not when the options are closed.
5. **The code.** Disassembly of the routines that read and write the save gave the suspended-game record, and an option pointer table at `0x80A1BE4` agreed with the experiments.
6. **Patched copies.** With the stage byte set, the game offered to resume, and started in each of the six stages with the character, score, lives and continues that were written. Patched defeat counts gave what each threshold unlocks.

The work was done with Claude Code, from a cartridge dump.

### Layout

The 512-byte EEPROM holds two 256-byte copies, written in turn. The one with the higher write counter is current.
Offsets are within a copy, after reordering.

| Offset | Size | Content |
|---|---|---|
| `0x00` | 2 | Write counter |
| `0x02` | 2 | Opponents defeated |
| `0x04` | 5 x 16 | Ranking: 8 score digits (one per byte), 6-character name, character code, 1 spare |
| `0x54` | 1, 1, 1 | Difficulty, extend, players |
| `0x57` | 1, 1 | Stage (from 0) and area for stage select |
| `0x59` | 4 | Action on A, B, L, R |
| `0x5D` | 1 | Rapid punch |
| `0x5E` | 5 | Colour for Guy, Cody, Haggar, Alpha Guy, Alpha Cody |
| `0x63` | 8 | Score of the suspended game |
| `0x6B` | 1 | Stage of the suspended game, `0xFF` for none |
| `0x6C` | 1, 1, 1 | Continues, character, lives |
| `0x70` | 4 | Backup of opponents defeated |
| `0x74` | 136 | Filler `0xE5` |
| `0xFC` | 2, 2 | Marker `0x55A6`, checksum |

Character codes are 0 Guy, 2 Cody, 4 Haggar, 6 Alpha Guy, 8 Alpha Cody.

### Confidence and limits

- Ranking, defeat count and the menu settings match the game's screens with this save.
- The suspended-game fields were confirmed on patched copies, since this save has none.
- The area byte at `0x58` is read from the code only and is 0 here. The name is an inference.
- The write counter is the number the game stores. Whether "Reset game data" restarts it was not tested.
- Sound test and SE test values are not saved, as far as the diffs show.

