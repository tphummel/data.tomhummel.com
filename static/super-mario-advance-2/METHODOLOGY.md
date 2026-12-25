# How the report was made

## Sources

| Source | Version | Used for |
| --- | --- | --- |
| [KarisaAdvynia/sma2-disasm](https://github.com/KarisaAdvynia/sma2-disasm) | commit `b75c69f` (2024-01-29) | Save and load routines, checksums, tables |
| [Its documentation spreadsheet](https://docs.google.com/spreadsheets/d/1kqZtiEGfrX4M4_u1m2l6BniEZsKL30p-jCrwGgrz6mw/) | read 2026-12-25 | Names of fields in the save structure and of ROM tables |
| [atasro2/sma2](https://github.com/atasro2/sma2) | commit `d261c24` (2019-01-04) | Looked at; it names little of the save |
| mGBA 0.10.2 | driven by `emu.c` | Every check against the running game |

SHA-256 of the save: `e07df7dd7f77c742d5eeb12c4d20d122f55fee355c56f3c0bb8ae7537c755ff2`.
SHA-256 of the ROM (US release, `AA2E`, not included):
`63d9fff04c635990a5c205a99ea64bfa698aa5cb9ec1333360063bbee949a4f3`.

## Files

| File | Job |
| --- | --- |
| `input/super-mario-advance-2.sav` | The cartridge save |
| `input/screen.json` | Values read from the game's screens |
| `tables.py` | ROM to `data/tables.json`: level names, exits, dragon coin levels |
| `screens.py` | Screenshots, overworld maps and `data/positions.json` |
| `decode.py` | Save to `data/save.json` |
| `account.py` | Byte accounting to `data/coverage.json` |
| `render.py` | `index.html` and `report.md` |
| `verify.py` | Checks |
| `tool/` | The same decoder and renderer, run in the browser |

## The save

8 KiB of EEPROM. The dump stores each 8-byte block back to front; turned round, the
markers read `SMA2MWE0` and `AWE0`. Offsets below are after turning.

| Offset | Size | Holds |
| --- | --- | --- |
| `0x010`, `0x020` | 8 | `DA69`, four placement numbers, and the complement of the sum of those six bytes |
| `0x080`, `0x0C0` | 24 | Shared: marker, checksum (sum of bytes), top scores |
| `0x100`, `0x280` | 240 | File A and its copy |
| `0x400`, `0x580` | 240 | File B and its copy |
| `0x700`, `0x880` | 240 | File C and its copy |

A file's checksum is the sum of its 16-bit words with the checksum itself read as zero.
The placement numbers choose one of four places for each structure. The game moves to
the next when a write fails; here all four are 1, the first place.

### One file

| Offset | Holds |
| --- | --- |
| `0x06` | 96 level flags: walk directions (bits 0-3), dragon coins (5), halfway point (6), beaten (7) |
| `0x68` | Score ÷ 10 |
| `0x6C` | Eight Special Zone scores ÷ 10 |
| `0x8C` | Mario's and Luigi's positions on the map |
| `0x9C` | Lives − 1 |
| `0x9E`, `0xD8` | Clock: days, then hours, minutes, seconds, hundredths |
| `0xA0` | Last level |
| `0xA2` | Times each of the seven castles has been destroyed |
| `0xB0` | Times Bowser has been beaten (inferred from code; zero in all three files) |
| `0xB2`, `0xC2` | Exit flags, and which of them Luigi found |
| `0xD4` | Switch palaces |
| `0xD5`, `0xD6` | Exit count; levels with dragon coins collected |
| `0xD7` | Baby Yoshi colours rescued |
| `0xDC`, `0xDD` | Mario or Luigi; goal stars |
| `0xDE`-`0xE3` | Map region, coins, power, reserve item, riding Yoshi, Yoshi colour |
| `0xE6`-`0xE8` | Exits by Mario, by Luigi; which Special Zone scores are Luigi's |

The clock adds up during play in levels. From the code it skips Special Zone levels and
stops once Bowser is beaten, which is why the game calls it the time taken to rescue the
Princess. Neither case arises in these files.

### Exits, names and dragon coins

The status screen has its own table in the ROM (`0812D9B4`): a row for each exit with its
world, line and level. The exit flag for a level's row is the number at `080F2008`, plus one
for rows marked secret. That gives exactly 96 exits. Donut Ghost House lists its two rows
in the other order; the report follows the status screen's columns, so "normal exit" means
the left-hand box.

A level has dragon coins unless the high nibble of the second byte of its entry at
`0812D81C` is F. That marks exactly 68 levels, the number the game asks for.

## Checks

`verify.py` runs them all.

- Every copy of every structure passes its checksum.
- The save's first 240 bytes of each file matched the structure in work memory at
  `0x03004220` after loading it, except the checksum, which the game clears there.
- The file select, status and in-level screens match, including every level row and
  dragon coin mark on all three files.
- Internal rules: exit flags add up to the stored count, and to Mario's plus Luigi's;
  dragon coin flags add up to the stored count; castle counts and switch flags agree with
  the matching exits.
- The level list, exit boxes and the 68 dragon coin marks were also compared by eye with
  the status screen of a copy altered to show every exit found.

## Maps

`screens.py` loads each file, takes the terrain and path layers from memory and draws them.
Level positions come from the table the game builds in memory when the map loads. Two
altered copies of the save are used: one with every exit but one found, to draw the whole
world, and one that stands the player in each region to read its colours. Clouds and other
moving things are not drawn.

## Not decoded

- Nothing non-blank is unidentified. Bytes `0x66`, `0xE5` and `0xEC`-`0xEF` of a file are
  zero in all three and have no known use.
- The save keeps no history: no times per level, no death counts, no record of which
  Yoshi "?" blocks were opened. 3-Up Moons and checkpoint 1-Ups are not saved.

## Dead ends

- Finding dragon coin levels by walking each level's object data got 66 of the 68. The
  results screen table replaced it.
- The documentation gives level names as 26 bytes each; in the US ROM they are 38.
- Data Crystal's RAM map sits behind a browser check and was not used.

## Rebuilding

```sh
uv run tables.py GAME.gba
uv run decode.py
uv run screens.py --rom GAME.gba --emu ./emu
uv run account.py
uv run render.py
uv run verify.py
```
