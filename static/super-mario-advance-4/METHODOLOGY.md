# Methodology

## What was read

Two cartridge saves of the same game (USA, game code `AX4E`, revision 0), dumped with a GB Operator. Each is
128 KiB of flash memory.

| Save | SHA-256 |
|---|---|
| `input/cart-1.sav` | `942aba3f35c793d938554153291d8e77cc70a2bef1012a821ad77e5f10b752fd` |
| `input/cart-2.sav` | `6bca79c733a28020ec0ed99a6245f764cf937b7c420ad296bcb2f2444fa33c08` |
| ROM, both cartridges (not included) | `d99f8e5288b9ae17bdb3cc440cdc6870f5ea0fa99f6eb6c22a5a1197ad7f62d9` |

## Sources

| Source | Version | Used for |
|---|---|---|
| [KarisaAdvynia/sma4-disasm](https://github.com/KarisaAdvynia/sma4-disasm) and its documentation spreadsheet | `f49422e` (2025-05-23); sheet read 2026-12-25 | Save and load routines, the stage count, the RAM map |
| [OQUENDOMAN/smaghetti](https://github.com/OQUENDOMAN/smaghetti) | `5c32298` (2021-06-27) | Where World-e data sits |
| [SAIYAN48/SMA4-Editing](https://github.com/SAIYAN48/SMA4-Editing) | `bb3dd28` (2017-06-19) | Card level files: Advance Coin counts and e-Coin frames |
| [Super Mario Wiki](https://www.mariowiki.com/World-e): World-e and e-Reader card pages | read 2026-12-25 | Level names, difficulty, card list, Toad Houses |
| [LuigiBlood/sma4tool](https://github.com/LuigiBlood/sma4tool) | `569051e` (2021-06-08) | Save checksums |
| mGBA 0.10.2 | | Screens and the game's memory |

The disassembly is of revision 1 and these cartridges are revision 0. Tables were located in the revision 0
ROM by their contents. Routines were read from the revision 1 source and then confirmed by behaviour.

## Layout

The save is 32 sectors of 4 KiB.

| Sectors | Name | Content |
|---|---|---|
| `00`, `10` | `SMA4MWE0` | Shared records, then World-e's level list. Two copies |
| `01`–`03`, `11`–`13` | `M3E0` | Six places shared by the three files |
| `04`–`05`, `14`–`15` | `S4RE` | World-e records. Blank here |
| `06`–`0F`, `16`–`1B` | `S4CE` | World-e level cards. Blank here |
| `1C`–`1F` | `S4KE` | Saved replays (inferred from the menu). Blank here |

A block's checksum is the 16-bit sum of all its bytes, leaving out the checksum itself (offset 8 in the shared
block, 4 in a file block). Every `SMA4MWE0` and `M3E0` block here passes.

**Six places for three files.** Byte 8 of a file block is the file number and bytes 6–7 count the saves. The
newest block for a file is the file; older ones stay until the game reuses their place. That is where the
history in this report comes from.

**Two halves.** Offset `0x000` of a file block is the Save & Quit (suspend) save and `0x800` the full save.
Bit 1 of the byte at `0x278` is set once a suspend save has been continued. While it is clear, the file select
screen shows Continue and the suspend half is the current one.

## One half of a file block

| Offset | Content |
|---|---|
| `0x009` | World, from 0 |
| `0x00A` | Lives minus one, Mario then Luigi (16-bit) |
| `0x00E` | Map objects: rows, columns and kinds, 14 places in each of 8 worlds |
| `0x1CE`, `0x1F9` | Mario, Luigi: 24 items, 3 goal cards, score (3 bytes, ÷10), coins |
| `0x226` | Worlds completed, one bit each |
| `0x227` | Map positions |
| `0x278` | Flags: bit 0 game beaten, bit 1 suspend used |
| `0x27A` | Toad House waiting, by world (from the RAM map) |
| `0x282` | Power-up state, Mario then Luigi |
| `0x2D6` | N-Spade board: 18 cards, high bit face up |
| `0x2E8` | N-Spade counter, then the score threshold (3 bytes, ÷10) |
| `0x2EC` | Anchors in use, one bit a world (from the code) |
| `0x2F2` | e-Reader switches |
| `0x305`, `0x30E` | Direction last walked, by world |
| `0x317` | Mario or Luigi |
| `0x470` | Map marks: one byte a column, 16 columns a screen |
| `0x5A0` | Marks for replayed worlds. Empty in both saves |
| `0x6D0` | Luigi's map marks |

In a map byte, bit *n* is map row 24 − *n*; the lowest bit also stands for row 25. A level Luigi cleared is
set in both tables. A fortress or an opened lock is set in both whoever did it, so it is not credited to either.

**Stages cleared** is the number on the file select screen, worked out as the game does: marked spots that
count (a table in the ROM), plus one for each completed world, plus beaten World 7 and 8 map objects.

## World-e and the e-Reader

The retail ROM is 4 MiB and holds no card levels. The disassembly's notes place 38 of them at `0x400000` onwards
in the 8 MiB ROM of the later re-releases, which these cartridges are not.

World-e's records are in the shared `SMA4MWE0` block. Offsets are as smaghetti uses them:

| Offset | Content |
|---|---|
| `0x020` | World-e coins (32-bit) |
| `0x02A` | World-e lives minus one (16-bit) |
| `0x030` | 72 bytes: Advance Coins in the level (high 3 bits) and which are taken (low 5) |
| `0x080` | 72 level names, 21 bytes each |
| `0x668` | 72 e-Coin bytes: level slot (low 7 bits) and collected (high bit) |
| `0x6B0` | Playable bits |
| `0x6B9`, `0x6C3` | Cleared by Mario, by Luigi: one bit a level |
| `0x6D4` | Which level record each stored level's data belongs to |
| `0x730` | All Advance Coins taken in one go |
| `0x740` | Level class, number and icon |

Both saves are blank here, so this was checked by writing eight made-up records (no level data) into a scratch copy
and looking: the game listed the names, showed 40 of 40 Advance Coins and 1 of 2 e-Coins, marked Mario's clear and
numbered the gallery frames. Changing the coin total and lives changed the island's status bar. Writing totals of
29, 30, 49, 50, 79 and 80 Advance Coins opened each Toad House at exactly 30, 50 and 80.

The level table is game knowledge, not save data. Names, stars and which cards were English come from the wiki;
clock times from the disassembly's spreadsheet; Advance Coin counts and e-Coin frames from community level files,
of which there is none for No Time to Dawdle. The third Japanese promo file there is named Spike Fortress and is
taken to be Treacherous Halls. e-Coin designs were matched by drawing the coin pictures; four faces were not
told apart. Scanning a real card was not tried: there is no e-Reader here.

## Checks

`verify.py` compares the decoder with:

- **The game's memory.** Each of the six files was loaded in mGBA and the game's copy of the file (`0x318`
  bytes and its padding at `0x03002A60`) matches the decoded block byte for byte, apart from the checksum and the
  suspend-used bit, which the game changes on loading (`input/ram.json`).
- **Screens.** High scores, best phase, file select rows, the map's status bar and all 24 items of one
  inventory (`input/screen.json`).
- **World-e.** The decoder reads back the test records as the screens showed them.
- **The ROM's own shape.** In every world the spots that count have level numbers running 1, 2, 3 and so on.

Also observed by hand, on scratch copies:

- Setting the best score to 0, 999,990, 1,000,000, 2,000,000 and 9,999,990 gave 0, 0, 1, 2 and 5 title stars.
- Clearing a file's map table changed its stage count on the file select screen.

## Confidence and gaps

- The maps are schematic, drawn from the tile values. Water, bridges and decoration are left out, and a path
  drawn with a tile not on the path list would be missing. Some lock tiles also appear in blocks as scenery,
  so an unmarked one is drawn only where it interrupts a path.
- World names, and the names of tiles such as quicksand and pyramid, come from matching the maps on screen.
- The N-Spade board, anchors, switches, Toad House flags and map objects have no check against a screen. All
  switches are off in both saves.
- The N-Spade counter at `0x2E8` is read but its meaning is not known. One file's threshold is below its score,
  which is not explained.
- World-e: level data, playable and all-coins bits, class and icon are not read. Where World-e keeps its score
  and on-screen coin count was not found. Luigi's World-e lives were not checked. Saved replays are blank and not
  decoded.
- Unexplained: one byte at `0x277` of each file half.
- Lives in a used suspend save and in older saves are read the same way as current ones; only current ones were
  seen on screen.

## Rebuilding

```sh
uv run tables.py GAME.gba                       # ROM -> data/tables.json
cc -O2 emu.c -o emu -lmgba                      # needs libmgba-dev
uv run screens.py --rom GAME.gba --emu ./emu    # screens/ and input/ram.json
uv run decode.py && uv run account.py && uv run render.py && uv run verify.py
```

`tool/` runs `decode.py` and `render.py` in the browser with Pyodide.

## Files

| File | Job |
|---|---|
| `input/cart-1.sav`, `input/cart-2.sav` | The saves |
| `input/screen.json`, `input/ram.json` | What the game showed and held |
| `tables.py`, `data/tables.json` | World maps and the stage table, from the ROM |
| `decode.py`, `data/save.json` | Saves to JSON |
| `account.py`, `data/coverage.json` | Every non-blank byte |
| `render.py`, `mapview.py`, `ereader.py` | The report, its maps and the World-e section |
| `data/ereader.json` | The 38 card levels |
| `verify.py`, `screens.py`, `emu.c` | Checks and screenshots |
| `tool/index.html`, `tool/builder.py` | Upload tool |

## Dead ends

- The first guess for an empty level slot was a zero name. A fresh save fills names with `0xFF`, and zero is "A".
- The file select number looked like a life count. Changing lives did nothing; clearing the map table did.
- The first reading of the map bytes put World 8-2 on the wrong row, because the lowest bit covers two rows.
