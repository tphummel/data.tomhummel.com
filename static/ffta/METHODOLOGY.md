## Appendix: files and methodology

### Supporting files

All paths are relative to `static/ffta/`.

| File | What it is |
|---|---|
| `index.html` | This report, styled and self-contained. Open it in a browser. |
| `report.md` | The same content as Markdown. |
| `input/ffta.sav` | The cartridge save the report was built from, unmodified (64 KiB). |
| `data/save.json` | Every decoded value, including each unit's raw 264-byte record and the raw bytes of each quest, map and monster record. |
| `decode.py` | Reads the save and the ROM, writes `data/save.json`. |
| `render.py` | Reads `data/save.json` and `METHODOLOGY.md`, writes both reports. |
| `verify.py` | Re-runs the consistency checks listed below. |
| `disasm.py` | Disassembles a range of the ROM, to check the code references below. |
| `METHODOLOGY.md` | The source of this appendix. |
| `README.md` | How to rebuild. |

The game ROM is **not** in the repository. It supplies all names, item statistics and ability tables.

- ROM used: Final Fantasy Tactics Advance (USA, Australia), SHA-256 `43fc8204c6dceee58828aebc7af0c72eb807e99f35ad641c8bb0a4fa8b6edc19`
- Save: SHA-256 `fbebe187aa9a568626ee9266c0ecd840e4890006814a621e6256abb0ea54419f`

### Rebuilding

```
uv run decode.py input/ffta.sav --rom /path/to/ffta.gba
uv run render.py
uv run verify.py --rom /path/to/ffta.gba
```

### Sources

| Source | Version | Used for |
|---|---|---|
| [izaac/ffta-tool](https://github.com/izaac/ffta-tool) | `1f44973` | Sector layout, checksum, unit record, monster bank |
| [johnnieb333/FFTA-Clan-Desk](https://github.com/johnnieb333/FFTA-Clan-Desk) | `ac2dd2d` | Gil, clan name, inventory, per-ability AP, text encoding |
| [TojiKitten/FFTA-randomizer](https://github.com/TojiKitten/FFTA-randomizer) | `9b4bacb` | US ROM table offsets, item record fields, gear teaching table |
| [Data Crystal RAM map](https://datacrystal.tcrf.net/wiki/Final_Fantasy_Tactics_Advance/RAM_map) | read 2026-12-23 | Date, play time, mission item list |
| [Japanese address list](http://arc.syoutikubai.com/code/code-gba01/gba-final_fantasy_tactics_advance02.html) | read 2026-12-23 | Map record layout and position diagram, quest record layout |

### How the save was read

1. The file is 16 sectors of 4 KiB. A header starting `FFTEX000` names the four sectors that make up one 16 KiB save copy. There are two copies.
2. The copy with the higher write counter is reported.
3. Offsets within a copy match the game's working memory from address `0x02000000`, so published memory addresses can be used directly as file offsets.
4. IDs are turned into names through the ROM's pointer tables and custom character encoding.

| Offset | Content |
|---|---|
| `0x0074`, `0x0076` | Clan level, missions cleared |
| `0x0080` | 24 unit records of `0x108` bytes |
| `0x1940` | Inventory: item ID, quantity, equipped count |
| `0x1F3C` | Law cards, 20 two-byte slots |
| `0x1F70` | Event flag bits, including cleared missions |
| `0x1F1C`, `0x1F64` | Player name, gil |
| `0x21A0` | Clan name |
| `0x21B4` | Clan level and experience, then level and experience for eight skills |
| `0x21C8` | Quest list, 16 bytes per entry |
| `0x2B08` | Mission items, 64 slots |
| `0x2CC1` | World map, 30 records of 12 bytes |
| `0x2E78` | Monster bank, 20 pens of 16 bytes |
| `0x2FBA` | Month, day, play time |
| `0x2FC4` | Quicksaves only: battle state, including active laws at `0x3C34` |

### Reading the game's own code

Community notes did not cover missions, law cards or clan skills, and the newer save copy appeared to fail its checksum. These were settled by disassembling the ROM (Thumb code). Addresses are file offsets; `uv run disasm.py GAME.gba START END` prints any range.

| ROM offset | Routine | What it established |
|---|---|---|
| `0x13B2A8` | Writes a save | The checksum covers `0x2FC4` bytes, or `0x3CA8` when the save type is 2 (quicksave). |
| `0x13ADF0` | Checksum | Standard CRC-32. |
| `0x13B9F8` | Counts cleared missions | Walks the mission list at `0x529EE4` and tests flag `ID + 0x2FF` for each. Adds one if flag `0x36` is set or mission `0x17F` is on the quest list. |
| `0x0C95D8` | Tests an event flag | Flag *n* is bit *n* mod 8 of the byte at `0x1F70 + n / 8`. |
| `0x038628` and after | Adds and removes law cards | 20 two-byte slots at `0x1F3C`. |
| `0x0CB4E0` | Names a law card | Name table entry `ID + 625` for IDs up to 85, otherwise `ID + 540`. |
| `0x0CCA3C` | Reads a law card record | IDs above 85 use the record of `ID - 85`: the antilaw of the same law. |
| `0x046200` to `0x04681E` | Draws the clan screen | Eight level and experience byte pairs starting at `0x21B6`. |

The cleared-mission flags, plus the one special case, give 191 in both copies, which is the game's own counter.

The antilaw label (`Anti: Swords`) is this report's wording for card IDs 86 to 170. The game draws those cards with the law's name.

### Checks

| Check | Result |
|---|---|
| Save checksums | Both copies pass |
| Cleared-mission flags against the game's counter | 191 and 191 in both copies |
| Every law card ID resolves to a name | Pass |
| Inventory "equipped" counts against the gear on all 19 units | Exact match |
| Map positions across the 30 areas | Each of 1 to 30 exactly once |
| Quest days-left between the two copies | 26 timers fall by exactly 2, the number of in-game days between them. 24 are higher, which fits quests being posted again. None falls by any other amount. |
| Quest item rewards | The Crusite Alloy quest rewards Crusite Alloy |
| Gear teaching table | Shortsword teaches Soldier and Warrior First Aid |
| Marche's Paladin abilities and recruit names from the ROM | Read as sensible, matching names |

The newer copy is the one reported. It is a quicksave, about two minutes of play and two in-game days after the older copy.

### Confidence

- **Solid:** gil, play time, date, unit records, abilities, inventory, map positions, cleared missions, law cards. Cross-checked above, or read from the game's own code.
- **Reasonable:** clan skill levels (the bytes come from the game's code; matching them to names assumes they are stored in the order of the game's skill name table), quest list, monster bank, active laws in the quicksave.
- **Inferred:** the names Shara and Ritz, from each unit's job and story identity number. Babus is identified by the unique Runeseeker job.
- **Not established:** the map record flag, most event flags, the 12 battle records in the quicksave, and the regions listed under "Not yet decoded".

Some layouts were first worked out on the European release. No value here has been checked against the running game, so spot-check a few in an emulator.

### Dead ends and corrections

- **A false list of cleared missions.** An array at `0x25C8` has exactly 191 non-zero entries, matching the cleared counter, and it first looked like one flag per mission. It is not: the entries are memory pointers, and which positions are empty differs between the two copies. The real flags were found later, in the game's code.
- **A checksum that seemed to fail.** An earlier version checked every copy over `0x2FC4` bytes, so the quicksave did not match.
- **A unit misidentified as Cid.** An earlier pass guessed from the job number. The ROM shows the job is Runeseeker, which makes the unit Babus.
- **Abilities mastered without the AP.** 16 mastered flags have less stored AP than the ability costs, mostly on recruited units. The flag is treated as authoritative, on the assumption that they joined with the ability.
