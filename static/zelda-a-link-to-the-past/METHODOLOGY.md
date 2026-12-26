# Files and methodology

## Files

| File | Job |
| --- | --- |
| `input/alttp.srm`, `input/alttp-gba.sav` | The cartridge saves, with the two files that are not mine blanked |
| `input/screen.json` | Values read off the game's screens |
| `input/locations.json` | Location names and save flags, names and numbers only |
| `input/rooms.json` | Indoor room names |
| `input/gfx.json` | Where the SNES ROM keeps its graphics sheets |
| `layout.py` | Containers, checksums and the SNES to GBA offsets |
| `decode.py`, `tables.py` | Save to JSON; SNES ROM to cached tables |
| `compare.py` | What the two ROMs share |
| `render.py`, `style.py`, `account.py`, `verify.py` | Report, byte accounting, checks |
| `screens.py`, `screens/`, `emu.c` | Screenshots from power-on on both releases |
| `tool/` | Browser upload tool |

## Saves and ROMs

Read from my cartridges with an Epilogue operator. ROM SHA-256:

- SNES (USA): `66871d66be19ad2c34c927d6b14cd8eb6fc3181965b6e517cb361f7316009cfb`
- GBA (USA, Australia): `f328f8f07d736288a00c80d31cc1630f3aa02aaf20efdcba73d31dae832b5d76`

Each cartridge held three files. Only the first on each is mine. In the published copies the other two are
zeroed, along with their mirrors (SNES) or marked deleted (GBA).

## Sources

| Source | Version | Used for |
| --- | --- | --- |
| [spannerisms/jpdasm](https://github.com/spannerisms/jpdasm) | `73d09dd`, 2026-12-05 | SRAM field map (Japanese release) and bank contents |
| [snesrev/zelda3](https://github.com/snesrev/zelda3) | `45a149d`, 2026-10-03 | US offsets (the name is longer than in Japan), table addresses, room names |
| [ArchipelagoMW](https://github.com/archipelagomw/archipelago) `worlds/alttp/Client.py` | `9694ed3` | Which flag belongs to which chest or item |
| [camthesaxman/zeldaalttp](https://github.com/camthesaxman/zeldaalttp) | `d3802f5` | GBA memory symbols |
| [LemonBoy/savezelda-gba](https://github.com/LemonBoy/savezelda-gba) | `afdfc51` | The GBA slot-header checksum and byte reversal |

The third-party code was read, not run.

## SNES layout

| Offset in a file | Contents |
| --- | --- |
| `0x000` | Two bytes of flags for each indoor room: quadrants visited, chests, keys, boss |
| `0x280` | One byte for each overworld area |
| `0x340` | Items, then rupees, hearts, dungeon bitfields and keys |
| `0x3C5` | Story progress |
| `0x3D9` | Name, six characters |
| `0x3E5` | `0x55AA` marker |
| `0x3E7` | Deaths and save-and-quits per dungeon, then current and total |
| `0x4FE` | Checksum: all 640 words add up to `0x5A5A` |

Files start at `0x000`, `0x500` and `0xA00`, mirrored at `0xF00`, `0x1400` and `0x1900`.

## GBA layout

Every 8 bytes of the dump are reversed. After undoing that: a text header, a directory of checksums at `0x20`,
a 16-byte Four Swords record at `0xE0`, three files of `0x500` bytes from `0x100`, and the whole 4 KiB again
at `0x1000`. Each file is `0x480` bytes of game data and a `0x40` byte header at `+0x480` holding the name.

Each directory entry is a 16-bit sum, its negation, and the tag `S4FT`. The sum is of the tag and of the
block, each computed as the total of (16-bit word XOR bytes remaining). All seven blocks on my cartridge pass.
The data blocks' checksums were found by searching; the header one was known from savezelda-gba.

The room and overworld flags sit at the SNES offsets. The items are rearranged into item-screen order, and the
fields from rupees to keys are `0x20` bytes earlier. This was worked out from RAM dumps, confirmed by setting
bytes and opening the item screen, and then tested as a whole by loading the SNES file into the GBA game.

## Checks

- Both saves decode to what the file select, start menu, HUD and item screens show (`input/screen.json`).
- Hearts obey the game's arithmetic in both files: 3, plus one a boss, plus one from the Sanctuary chest, plus
  one for every four Pieces of Heart, with the remainder matching the stored count.
- The 24 Pieces of Heart derived from the chest table and the location list come to exactly 24.
- A file written into the GBA layout reads back identically with valid checksums.

## Not decoded

- GBA: story progress, per-dungeon counters, the saved position, and most of each file's header.
- GBA: the Four Swords record beyond the default name it holds.
- SNES: three non-blank bytes in the unused area after the mirrors.
- The GBA's text encoding, room format and sound engine.
- "Gifts and finds" is inferred from what Link holds, not from a flag.

## Rebuilding

```sh
uv run tables.py SNES.sfc
uv run compare.py SNES.sfc GBA.gba
uv run decode.py && uv run verify.py && uv run account.py
uv run screens.py SNES.sfc GBA.gba ./emu snes9x_libretro.so ./gba-emu
uv run render.py
```

`emu.c` says how to build the SNES driver. The GBA driver is a small mGBA program with the same commands.

## Dead ends

- The community SRAM map is for the Japanese release; its offsets after the name are wrong for the US one.
- Looking for GBA graphics only in the stored bytes finds under 1% of the sheets. They are LZ77-compressed.
- Searching the GBA ROM for the SNES room layouts, stored or decompressed, finds none.
