## Appendix: files and methodology

All paths are relative to `static/castlevania/aria-of-sorrow/`.

| File | What it is |
|---|---|
| `input/aos.sav` | The cartridge save with other players' files blanked. SHA-256 `a4c069bc132ae90714f96874f2c9f60c168c6524613aa1905096df03470c5ee9` |
| `decode.py` | Reads the save, writes `data/save.json`. |
| `data/save.json` | Every decoded value. |
| `flags.json` | Names of the story and event flags. |
| `names.json` | Cached from the ROM: names, enemy figures, map layout, walls and pickups. |
| `screens/`, `../screens.py` | Screenshots, and the script that captures them by playing the save in mGBA. |
| `render.py` | Writes `index.html` and `report.md`. |
| `verify.py` | Checks that independent values in the save agree. |

### How the save was read

The layout comes from the save routine in the decompiled game: a 0x10-byte
header, then slots of 0x47C bytes, each made of 0x190 bytes of player data, a
0x20-byte file-select summary and 0x2CC bytes of game state. Slots are read as
pairs, one pair per file: the save and, by inference, its suspend copy.
Another player's file is left out.

Names, enemy figures, the castle layout and walls, and every one-off pickup are
read from the ROM, using the table addresses in the decompilation. `verify.py`
confirms that everything equipped is held, that the map bits give the stored
percentage (848 squares are 100.0%), that obtained drops come from defeated
enemies, and that an ability not held is still lying in a room.

Ability switches, button settings, recently equipped lists, areas entered, story flags and broken walls are
read at the places the decompiled code uses, with flag names from the same source.

### Screenshots

Captured in mGBA 0.10.2 on a copy of the committed save, shown at twice the original size. The game's
artwork belongs to Konami.

Aria's save sits in the Chaotic Realm, where the game's map screen is blank. For the map and action pictures,
`../screens.py` moves a temporary copy of the save to the first save room in the Castle Corridor.
Nothing decoded in this report comes from that copy.

### Limits

- The save records 40 rows of the map. Part of the Chaotic Realm falls inside them and is drawn as 35
  unvisited squares, which the game does not count; the rest of the realm lies below and is not drawn.
- A pickup's square is worked out from its position in the room.
- The name's letter encoding (A = 2) is inferred from this save.

### Bytes not reported

Offsets are within the slot. Everything non-zero that the report does not use:

| Offset | What is known |
|---|---|
| `0x005` | `80`. Unknown. |
| `0x01E`-`0x021` | Current HP and MP; the report gives the maximums. |
| `0x18C` | `31`, in what the decompilation treats as padding. Unknown. |
| `0x190`-`0x1AF` | The file-select summary, repeating values held elsewhere. |
| `0x1B0`-`0x42F` | The explored map. Half of it marks squares visited in the current playthrough, which the report leaves out in favour of all squares ever visited. |
| `0x430`-`0x437` | Camera and player position. The report does not use them. |
| `0x444` | A flag for a broken block. |

### Sources

- [cvaos decompilation](https://github.com/testyourmine/cvaos) at `bc23d84`: slot layout and player structure.
- [DSVEdit](https://github.com/LagoLunatic/DSVEdit) `docs/AoS RAM Map.txt`: state block, boss flags, game mode.
- [cvaos-decomp](https://github.com/LoadsOfBytes/cvaos-decomp) at `c37e490`: save routine, map, room and text tables.
