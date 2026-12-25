## Files

| File | Job |
| --- | --- |
| `input/advance-wars.sav` | The cartridge dump |
| `input/screen.json` | Values read from the game's screens |
| `tables.py`, `data/tables.json` | Names, unit figures and maps read from the ROM |
| `decode.py`, `data/save.json` | The save, decoded |
| `account.py`, `data/coverage.json` | What every byte is |
| `render.py`, `index.html`, `report.md` | This report |
| `verify.py` | Checks |
| `screens.py`, `emu.c`, `screens/` | Screenshots, taken from power-on on a copy of the save |
| `tool/` | Upload tool |

- Save SHA-256: `7111231f928b72535c5a54b9b54ab735b4356a5548db022dfe2fa0b3af5c7ac7`
- ROM (USA) SHA-256: `72f5ad9283aa709ee9c5f2cc277a281753a86cd73c920d93e7e0f656d1261cdb`

## Sources

The layout was worked out from the ROM's own code (disassembled with Capstone) and checked in mGBA.
[ketsuban/advancewars](https://github.com/ketsuban/advancewars) (commit c5ecbd5, 2020) and
[Eebit/aw2bhr](https://github.com/Eebit/aw2bhr) (commit 63a2694, 2025) were looked at first; neither
describes this game's save.

## The container

The cartridge has 64 KiB of flash in 16 sectors. Each save writes to another sector, so older copies
survive until their sector is reused.

| Offset in sector | Content |
| --- | --- |
| `0x000` | `wars` |
| `0x004` | `55` or `AA`; the sector's last byte must be its complement |
| `0x005` | Format version, 9 |
| `0x006` | Sum of the sector's bytes (with this byte 0 and the next `FF`), then its inverse |
| `0x008` | Write number |
| `0x00C`, `0x00D` | Chunk index and count; block number |
| `0x010` | Sixteen 32-bit words, not read by this decoder |
| `0x050` | Payload length, then the payload |
| `0xFEF` | Which block each sector currently holds |

Blocks: 0 profile, 1 Field Training battle, 2 Campaign battle, 3 War Room battle, 4 Vs. battle.

## Profile block

| Offset | Content |
| --- | --- |
| `0x000` | War Room: 20 maps × 5 records of officer, days, points |
| `0x320` | Name |
| `0x330`, `0x334` | Coins; rank points |
| `0x340`, `0x341` | Campaign mission; Normal or Advance |
| `0x344` | 34 log entries: mission (8 bits), days (12), score (12). A zero day count ends the run |
| `0x3CC` | Campaign score |
| `0x3D0`, `0x458` | Best rank per mission (Normal, Advance) for Andy, Max and Sami |
| `0x4E4` | Field Training ranks, one byte per lesson |

Rank codes: 2 C, 3 B, 4 A, 5 S. The game's score thresholds are 250, 450, 650, 850 and 950.

## Battle block

| Offset | Content |
| --- | --- |
| `0x000` | Day |
| `0x014` | Five army records of 104 bytes: neutral, then four armies |
| `0x21D`, `0x21E` | Mode; map number |
| `0x244` | Funds per property |
| `0x25A` | Officers |
| `0x264` | 4 armies × 51 unit slots of 12 bytes: type, state, column, row, HP and ammo, fuel |
| `0xDB8` | Cells that differ from the ROM's map, ending with tile `FFFF` |
| `0xF28` | Build stamp |

Maps are LZ77-compressed tile grids in the ROM, listed in a table of 60-byte entries. A byte table at
`0x080E39C8` gives each tile's terrain and owner.

## Checks

`verify.py` compares with the Rank, Records, lesson list, shop, status, unit list and rules screens.
All 16 checksums pass. In every saved battle, the property count the game stores equals the count of
that army's cells on the rebuilt map.

## How sure

- **Seen on screen:** name, coins, campaign score, War Room points and officers, saved battles' day,
  map, funds, income, properties and the listed units, Field Training ranks.
- **Changed and looked:** rank points (`0x334`). Raising it changed the rank number, title and insignia.
- **From the game's code:** the sector format, the campaign log, the rank tables and thresholds.
- **Inferred:** that the second rank table is the Advance Campaign, and that the second number in a War
  Room record is days. Neither has been seen on a screen. Ranks D and E never occur here.

## Not decoded

- Most of each 104-byte army record, the battle setup, byte 1 and bytes 8 to 11 of a unit.
- The profile's bytes from `0x338` to `0x33F`, `0x4E0` to `0x4E3` and the flags from `0x4F2`.
- How rank points turn into the rank number and title, so the upload tool shows the points instead.
- How the shop's stock is stored, so the list of maps for sale was read off its screen.

## Dead ends

- Averaging the whole campaign log gave 744, not the 739 on screen. The list holds only three current
  entries; the rest are leftovers from earlier runs.
- The map table's data pointer sits before each name, not after it. The first reading gave every map
  its neighbour's terrain.

## Rebuild

See `README.md`.
