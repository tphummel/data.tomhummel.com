# Files and methodology

## Files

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

## Fingerprints

| File | SHA-256 |
|---|---|
| ROM, both cartridges (not included) | `d349dc93423c6abcd775d3b6a8797df715a44a42ec837afb21bf17ae43b40a9e` |
| `cart1.sav` | `e5f64943624f546e4b324cb9d3dad5dc6293e2b6b01185ed8304a15d0a43e5e7` |
| `cart2.sav` | `e6b95d6f29075c2271e155f111c672566b013cc1cc85e2706d381c1cd73f3f0a` |

## Sources

No decompilation of Tetris DX was found, so the save routines were read from the ROM's machine code.

- [Dunspixel/tdxpower](https://github.com/Dunspixel/tdxpower) at `71ffa10` (2024-07-19): the profile
  addresses and the power calculation. A lead, checked against the code.
- [lightbulb-sun/tetrisdx-harddrop](https://github.com/lightbulb-sun/tetrisdx-harddrop) at `1d7e2a8`
  (2025-04-21): the button bit order.
- [TetrisWiki](https://tetris.wiki/Tetris_DX): modes and scoring.

## Layout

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

## Checks

- The game showed the same name, power, total lines, clear shares and three Marathon scores.
- The VS. COM record's 68 pieces and 129 clock steps are the sums of the five games in the history.
- Marathon, Ultra and 40 Lines games were topped out in the emulator; each added a game to the profile.
  A VS. COM match lost 3 to 0 changed neither the profile nor its VS. COM record. Winning one was not tried;
  the code skips the piece and clear counters in that mode.
- Names, power, total lines, clear shares and the Ultra and 40 Lines table positions were tested by
  writing known values into a copy and reading the screens. The 40 Lines time was checked only that far,
  not by finishing a 40 Lines game.

## What is not known

- When any of this happened, or who played: the save holds no dates.
- How many games were played beyond five. A record table entry cannot be tied to a game in the history,
  which keeps no score.
- The power calculation comes from the code and `tdxpower`; it was not tested value by value.
- Two-player link games were not tried, and no received profile was present to check.

## Rebuild

See [`README.md`](README.md).
