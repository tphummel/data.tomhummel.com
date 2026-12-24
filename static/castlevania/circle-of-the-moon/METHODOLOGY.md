## Appendix: files and methodology

All paths are relative to `static/castlevania/circle-of-the-moon/`.

| File | What it is |
|---|---|
| `input/cotm.sav` | The cartridge save with other players' files blanked. SHA-256 `4ede0a2958d01e71533893fc6bcceec86d0b70c0283c090a64c25928a4524f65` |
| `decode.py` | Reads the save, writes `data/save.json`. |
| `data/save.json` | Every decoded value. |
| `names.json` | Item names, pickup types, equipment bonuses and enemy drops, cached from the ROM (upgrade flag numbers come from the sources below). |
| `locations.json` | Where each placed pickup is, and where the ROM defines it. |
| `screens/`, `../screens.py` | Screenshots, and the script that captures them by playing the save in mGBA. |
| `render.py` | Writes `index.html` and `report.md`. |
| `verify.py` | Checks that independent values in the save agree. |

### How the save was read

The save has eight slots of 0x3D0 bytes starting at 0x10; the two reported here are slots 1 and 3; another player's file is left out.
A slot is a copy of working memory, so published RAM addresses convert to slot
offsets by subtracting `0x02025368`. The player name is stored with A = 1.

`verify.py` confirms that the HP, MP and Heart upgrade counters add up to the
number of pickup flags set, and that the stored square count equals the number
of squares in the map bitfield, for both files.

`verify.py` also checks each slot's checksum (the byte sum of the slot, kept in
byte 9), that the ROM's equipment bonus table explains the gap between base and
equipped stats, that the selected DSS cards are held and every used pairing is of cards held, that the
visited squares are all rooms in the layout, and that the saved room is a save room. The ROM also says what
kind of item each uncollected pickup is.

The castle layout, with its walls, doors, save and warp rooms, is read from the ROM table at `0x0D9B3C`,
and the breakable walls from the table at `0x0DAB3C`. The game's own drawing and map-marking code gave the
format. The layout has 980 rooms, the number the game divides by for its percentage. The saved area and room
numbers are turned into a map square with the table at `0x66EB08`; both files land on a save room.

The 100 bytes at `0x320` record the DSS card pairings used, at `(action card - 1) * 10 + (attribute card - 1)`.
This was read from the code that writes them and checked in the emulator: clearing one byte turns that
pairing's description on the DSS screen into `???`.

Enemy drops are read from the ROM's enemy table at `0xCB2C4` (located by the randomizer), with enemy
names from the same project.

### Screenshots

Captured in mGBA 0.10.2 on a copy of the committed save, shown at twice the original size. The game's
artwork belongs to Konami.

### Limits

- The game has no bestiary, and no record of which enemies were defeated is decoded.
- The inventory counts in the save leave out worn equipment; the counts here add it back.
- Play time assumes the stored counter is frames at 60 a second.

### Bytes not reported

Offsets are within a slot. Everything non-zero that the report does not use:

| Offset | What is known |
|---|---|
| `0x000` | `FF` in both files. Unknown. |
| `0x009` | The slot checksum, verified. |
| `0x00A` | `04` in both files, and the same after the save's header text. Unknown. |
| `0x00C`-`0x012` | Event flags numbered below the pickups (`0x00`-`0x34`). Not named. |
| `0x0AA`-`0x0AB` | `01 00` in both files. Unknown. |
| `0x2C6`, `0x2CE`, `0x2D4` | Current HP, MP and Hearts; the report gives the maximums. |
| `0x2E0`, `0x2E8`, `0x2F0`, `0x2F8` | Further copies of the four stats. |
| `0x384` | `04` for TOM, `03` for TOMHUM. Unknown. |
| `0x3BC`-`0x3C3` | `02 00 01 00 00 01 00 02` in both files. Unknown. |
| `0x3CF` | `03` for TOM, zero for TOMHUM. Unknown. |

### Sources

- [Data Crystal RAM map](https://datacrystal.tcrf.net/wiki/Castlevania:_Circle_of_the_Moon/RAM_map) and its Map flags subpage, read 2026-12-24.
- [Archipelago](https://github.com/ArchipelagoMW/Archipelago) `worlds/cvcotm` at `9694ed3`: flag numbers and pickup location names.
- [CastlevaniaCotMDecomp](https://github.com/nikitaluger/CastlevaniaCotMDecomp) at `a47a0e4`: checksum, stats, equipment and the map total.
