## Appendix: files and methodology

All paths are relative to `static/castlevania/harmony-of-dissonance/`.

| File | What it is |
|---|---|
| `input/hod.sav` | The cartridge save, unmodified. SHA-256 `6a7fc12e01929c10c3eb5b13c51dbefb2d5ee5e9fb5f294c08ff5bc7340cffab` |
| `decode.py` | Reads the save, writes `data/save.json`. |
| `data/save.json` | Every decoded value. |
| `locations.json` | One-off pickups: collected-flag number, item and place. |
| `names.json` | Cached from the ROM: names, enemy figures, map layout and walls. |
| `screens/`, `../screens.py` | Screenshots, and the script that captures them by playing the save in mGBA. |
| `render.py` | Writes `index.html` and `report.md`. |
| `verify.py` | Checks that independent values in the save agree. |

### How the save was read

The save has three slots of 0x3F8 bytes starting at 0x10; one is in use. A
slot holds a block of player data (working-memory address minus `0x02018770`),
a short file-select summary, and the 0x2D0-byte map and flags section (address
plus `0x9C`). Completion, play time and name come from the summary.

The alignment was fixed by matching the level, HP, hearts, EXP and gold
fields, then confirmed by the boss, relic, spell book, whip and furniture
bitfields all falling on their documented offsets.

Item and enemy names, enemy figures, the two castles' layout and their walls
come from the ROM. The map bits start 0x128 into the slot, as two 32-column
halves of 40 rows, each row holding a Castle A word and a Castle B word.
`verify.py` recomputes the 200.0% completion from them.

### Screenshots

Captured in mGBA 0.10.2 on a copy of the committed save, shown at twice the original size. The game's
artwork belongs to Konami.

Boss Rush records follow the three slots: boss counts from `0xBF9` (31 means all) and times in
frames from `0xC08`, five each for Easy, Normal and Hard. They match the game's score screen.

### Limits

- The inventory counts in the save leave out worn equipment; the counts here add it back.
- Uncollected pickups rest on flag numbers from a randomizer project. Sub-weapons and button events are left out.
- Warp rooms opened, event flags and the data after the third slot are not decoded.
- No checksum has been identified.
- The name's letter encoding (A = 2) is inferred from this save.

### Sources

- [Data Crystal RAM map](https://datacrystal.tcrf.net/wiki/Castlevania:_Harmony_of_Dissonance/RAM_map), read 2026-12-24.
- [DSVEdit](https://github.com/LagoLunatic/DSVEdit) `docs/`: saved memory range, boss flags, and ROM addresses for text, enemies and maps.
- [LiquidCatipelago](https://github.com/LiquidCat64/LiquidCatipelago/tree/CVHoDis) `worlds/cvhodis` at `ca2a603`: pickup flags and places.
