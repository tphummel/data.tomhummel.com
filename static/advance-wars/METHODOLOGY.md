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
| `0x33D` | Unlock stage: finishing the Normal campaign sets 3, the Advance Campaign 4 |
| `0x340`, `0x341` | Campaign mission; Normal or Advance |
| `0x344` | 34 log entries: mission (8 bits), days (12), score (12). A zero day count ends the run |
| `0x3CC`, `0x3CE` | Score of the finished Normal and Advance campaigns (16 bits each) |
| `0x3D0`, `0x458` | Best rank per mission (Normal, Advance) for Andy, Max and Sami |
| `0x4E4` | Field Training ranks, one byte per lesson |
| `0x4F4` | 36 bytes of bit flags: map cases (3), maps by number (23), officers (3), unused (4), modes (3) |

Rank codes: 2 C, 3 B, 4 A, 5 S. The game's score thresholds are 250, 450, 650, 850 and 950.

## Battle block

| Offset | Content |
| --- | --- |
| `0x000`, `0x002` | Day; whose turn |
| `0x004` | Cursor column and row |
| `0x014` | Five army records of 104 bytes: neutral, then four armies |
| army `+0x00`, `+0x04`, `+0x08` | Funds; income to date; income per turn |
| army `+0x10`, `+0x20` | Properties; CO power charge |
| army `+0x25`, `+0x26` | CO Powers used; team |
| army `+0x36`, `+0x4F` | 25 bytes each, by unit type: units deployed; units lost |
| `0x21D`, `0x21E` | Mode; map number |
| `0x223`, `0x225`, `0x229` | CO Power on; battle animations (0 off, 1 to 3 are types A to C); fog |
| `0x244` | Funds per property |
| `0x248`, `0x249` | Weather (0 clear, 1 snow, 2 rain); weather setting (1 random) |
| `0x24C`, `0x24D` | Turn limit; capture limit; 0 is off |
| `0x255` | Four bytes, one per army: 1 player, 2 computer |
| `0x25A` | Officers |
| `0x25F` | Four bytes: team, 0 to 3 shown as A to D |
| `0x264` | 4 armies × 51 unit slots of 12 bytes: type, state, column, row, HP and ammo, fuel, passengers |
| unit `+4` | HP in bits 0 to 6, ammo in 7 to 10, capture points taken (of 20) in 11 to 15 |
| unit `+1` | State bits: 1 moved, 8 aboard, 16 a transport's flag, 32 submerged |
| unit `+7`, `+8` | A transport's passengers, each (army − 1) × 64 + slot; 0 is none |
| `0xDB8` | Cells that differ from the ROM's map, ending with tile `FFFF` |
| `0xF28` | Build stamp |

A unit aboard a transport keeps the column and row where it boarded, so it is not drawn on the map.

## Rank, officers and shop

The rank is one level for every 20 rank points, 96 levels, shown as 97 minus the level. The titles are six
metals (Gray, Opal, Jade, Ebon, Rose, Gold) for each of sixteen animals. All 96 were read off the Rank
screen by changing the points on a copy of the save.

The shop is a table of 80 entries of 24 bytes at ROM address `0x082E7B80`: picture, name, price, the
routine that decides whether it is offered, the routine that marks it bought, and which flag to set. The
report evaluates the same conditions on the save. The screen lists only the first two unbought maps of
each group: the routine at `0x0803ECDC` counts them and stops at two.

Maps are LZ77-compressed tile grids in the ROM, listed in a table of 60-byte entries. A byte table at
`0x080E39C8` gives each tile's terrain and owner.

## Checks

`verify.py` compares with the Rank, Records, lesson list, shop, officer selection, status, unit status,
unit list and rules screens. Across every saved battle, old and current, it also checks that each unit
aboard is named by exactly one transport, that no transport holds more than it can, and that no army has
more units than it deployed minus those it lost.

The rules were decoded by starting Vs. games with one setting changed at a time and reading the battle
setup from memory. Changing the turn, cursor, team, CO Power uses and submerged bytes on a copy of the
save changed what the game showed.

The War Room record's second number is the battle's day counter, and the campaign's rank routine picks
the Normal or Advance table by the campaign type.

The map editor's Load entry is greyed out ("There's no data"), so no designed map is stored.
All 16 checksums pass. In every saved battle, the property count the game stores equals the count of
that army's cells on the rebuilt map.

## How sure

- **Seen on screen:** name, coins, campaign score, War Room points and officers, saved battles' day,
  map, funds, income, properties and the listed units, Field Training ranks, rank number and title,
  playable officers, maps on sale, units deployed and lost (Campaign), and the Vs. battle's rules,
  players and teams.
- **Changed and looked:** rank points, CO power charge and uses, whose turn, cursor, team, submerged.
- **From the game's code:** the sector format, the campaign log and scores, both rank tables and their
  thresholds, War Room days, the unlock flags and the shop.
- **From consistency across the saved battles:** transport passengers and capture points.
- **Inferred:** that the older log entries belong to the finished run. Ranks D and E never occur here.

## Deployed and lost

These are the game's own counts, as on the Unit status screen. Deployed less lost is never below the
number of units left, but can be above it. Joining two damaged units may be why; that was not tested.

## Not decoded

`data/coverage.json` counts the unidentified bytes by block.

- The rest of each 104-byte army record, a few bytes of the battle setup and the four words at `0x230`.
- Unit state bit 2, and bytes 9 to 11 of a unit.
- A few profile bytes between `0x338` and `0x33F` and at `0x4E0`.
- The star and "05" at the corner of the rank card. Changing or blanking profile fields one at a time
  left it unchanged.

## Dead ends

- Averaging the whole campaign log gave 744, not the 739 on screen. The list holds only three current
  entries; the rest are leftovers from earlier runs.
- The map table's data pointer sits before each name, not after it. The first reading gave every map
  its neighbour's terrain.
- Bit 16 of a unit's state looked like "carrying", but transports keep it when empty. The passenger
  bytes are what say who is aboard.

## Rebuild

See `README.md`.
