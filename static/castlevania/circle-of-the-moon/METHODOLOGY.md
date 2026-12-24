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
equipped stats, and that the selected DSS cards are held. The ROM also says what
kind of item each uncollected pickup is.

No ROM table of the castle layout was found. The map drawn is the union of the
files' visited squares, which is the whole castle because one file has all 980,
the number the game divides by for its percentage.

### Screenshots

Captured in mGBA 0.10.2 on a copy of the committed save, shown at twice the original size. The game's
artwork belongs to Konami.

Enemy drops are read from the ROM's enemy table at `0xCB2C4` (located by the randomizer), with enemy
names from the same project.

### Limits

- The map has no walls, doors, save rooms or warp rooms.
- The game has no bestiary, and no record of which enemies were defeated is decoded.
- The inventory counts in the save leave out worn equipment; the counts here add it back.
- The slot header after the name is not decoded.
- Play time assumes the stored counter is frames at 60 a second.

### Sources

- [Data Crystal RAM map](https://datacrystal.tcrf.net/wiki/Castlevania:_Circle_of_the_Moon/RAM_map) and its Map flags subpage, read 2026-12-24.
- [Archipelago](https://github.com/ArchipelagoMW/Archipelago) `worlds/cvcotm` at `9694ed3`: flag numbers and pickup location names.
- [CastlevaniaCotMDecomp](https://github.com/nikitaluger/CastlevaniaCotMDecomp) at `a47a0e4`: checksum, stats, equipment and the map total.
