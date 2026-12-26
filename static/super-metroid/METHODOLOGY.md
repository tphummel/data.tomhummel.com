# Method

## Sources

- [snesrev/sm](https://github.com/snesrev/sm), a C reimplementation of the whole game, commit `578f90b`
  (2023-04-17): the save and load routines, the checksum and the new-game defaults.
- [InsaneFirebat/sm_disassembly](https://github.com/InsaneFirebat/sm_disassembly), commit `7af131e`
  (2026-10-02): names for the RAM and save fields, event and boss numbers, item and door types, room names.

Only names and numbers were taken from either.

## Files

| File | Job |
| --- | --- |
| `input/cart-1.srm`, `input/cart-2.srm` | The two saves, as dumped |
| `input/screen.json` | What the game's file list shows |
| `input/ram.json` | Values read from the running game's memory after loading each file |
| `tables.py`, `data/tables.json` | Rooms, items, doors, save stations, maps and map tiles from the ROM |
| `decode.py`, `data/save.json` | The saves, decoded |
| `mapview.py` | Draws the maps |
| `render.py` | Writes `index.html` and `report.md` |
| `account.py`, `data/coverage.json` | Every byte of each save |
| `verify.py` | Checks |
| `screens.py`, `screens/`, `emu.c` | Screenshots and memory reads from power-on, in snes9x |
| `tool/` | The browser upload tool |

## Save layout

8 KiB of battery RAM, little-endian.

| Offset | Holds |
| --- | --- |
| `0x0000` | Checksum of files A, B, C (16-bit sum of the file's words) |
| `0x0008` | The checksums' inverses |
| `0x0010`, `0x066C`, `0x0CC8` | The three files, `0x65C` bytes each |
| `0x1FE0` | `supermetroid` once the game has been finished |
| `0x1FEC` | Last file chosen, and its inverse |
| `0x1FF0`, `0x1FF8` | Second copy of the checksums and inverses |

A file loads if either stored copy of its checksum matches. Inside a file:

| Offset | Holds |
| --- | --- |
| `0x000` | Equipped and collected items and beams |
| `0x010` | Controller layout |
| `0x01E` | Reserve mode, energy, missiles, supers, power bombs, reserves |
| `0x038` | Clock: frames, seconds, minutes, hours |
| `0x040` | Japanese text, moonwalk, debug and item-cancel options |
| `0x060` | Events |
| `0x068` | Bosses, one byte per area |
| `0x070` | Chozo orbs opened, one bit per item |
| `0x0B0` | Items collected, one bit per item |
| `0x0F0` | Doors opened, one bit per door |
| `0x138` | Save stations used; `0x148` map stations downloaded |
| `0x154` | Game state; `0x156` save station and area to resume at |
| `0x15C` | Explored maps, packed: only the bytes that can hold a room |
| `0x2A3` | Never written by the game |

## Checks

`verify.py` runs these.

- The ROM's header checksum matches the ROM.
- For each file: capacities and equipment follow from the item bits, the percentage equals the number of
  items, every visited square is on the game's map and every collected item lies in a visited square.
- Each file was loaded in snes9x and its values read back from working memory. Everything matched; the
  clock had moved on by the seconds the capture took.
- The file list screen shows the energy, tanks and time decoded, and NO DATA for the damaged file.
- With the one bit put back on a copy, the game loads the damaged file, and its equipment screen and map
  agree with the decode.

The percentage follows the ending's own routine. It was not seen on screen: none of the files is past the
finale. The item, door and room tables come from the ROM and were checked against each other, not item by
item in play.

## Not decoded

- Door flag 27 is set in several files and no door in the room data carries that number.
- The working values at file offsets `0x04A` to `0x05F` and the item-load counter are copied into the save
  but say nothing about progress that the other fields do not.
- Who played, or when. The game stores no names and no dates.
- The filler after the three files: a countdown on one cartridge, 00 and FF runs on the other.

## Rebuilding

```sh
uv run tables.py --rom GAME.sfc --disasm PATH/TO/sm_disassembly
uv run decode.py && uv run account.py
uv run screens.py --rom GAME.sfc --emu ./emu --core snes9x_libretro.so   # build emu first, see emu.c
uv run verify.py && uv run render.py
```

| File | SHA-256 |
| --- | --- |
| ROM (both cartridges, not included) | `12b77c4bc9c1832cee8881244659065ee1d84c70c3d29e6eaf92e6798cc2ca72` |
| `input/cart-1.srm` | `7bd89591a6f3df6e5059235993b733867cadb3e920e73741517eb28fcba2d7ed` |
| `input/cart-2.srm` | `d5cc9c8f4b6a5eb426569ec1789830c68dee0da136ba8f464ff9f98ac451e223` |

## Dead ends

- Door flag 27 was first suspected of being a damaged bit, but it appears in files whose checksums pass.
- The missing bit in file C could not be placed by looking for impossible game values, since every value
  was plausible. It showed up only when the never-written tail of each file was compared.
