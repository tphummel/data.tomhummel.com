## Appendix: files and methodology

### Supporting files

All paths are relative to `static/ffta/`.

| File | What it is |
|---|---|
| `index.html` | This report, styled and self-contained. Open it in a browser. |
| `report.md` | The same content as Markdown. |
| `input/ffta.sav` | The cartridge save the report was built from, unmodified (64 KiB). |
| `data/save.json` | Every decoded value, including each unit's raw 264-byte record, the raw bytes of each quest, map and monster record, and everything not yet decoded. |
| `decode.py` | Reads the save and the ROM, writes `data/save.json`. |
| `render.py` | Reads `data/save.json` and `METHODOLOGY.md`, writes both reports. |
| `verify.py` | Re-runs the consistency checks listed below. |
| `emu.c` | A small driver for the mGBA emulator: presses buttons, takes screenshots, reads and changes memory. |
| `screens/`, `screens.py` | The five screenshots, and the script that captures them from the save. |
| `input/screen.json` | Values read from the game's own screens, which `verify.py` compares with the decoding. |
| `disasm.py` | Disassembles a range of the ROM, to check the code references below. |
| `xref.py` | Lists the ROM instructions that touch a given save offset, to find routines worth reading. |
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

The screenshots need the emulator driver built first:

```
cc -O2 emu.c -o emu -lmgba
uv run screens.py --rom /path/to/ffta.gba --emu ./emu
```

To investigate an undecoded offset, list the code that touches it, then read that code:

```
uv run xref.py /path/to/ffta.gba 1f6c 2c08-2c10
uv run disasm.py /path/to/ffta.gba 124f40 124f60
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

1. The file is 16 sectors of 4 KiB. A header starting `FFTEX000` names the four sectors that make up one 16 KiB save copy. There are two copies: a normal save and a quicksave.
2. The normal save is reported. The quicksave is ignored.
3. Offsets within a copy match the game's working memory from address `0x02000000`, so published memory addresses can be used directly as file offsets.
4. IDs are turned into names through the ROM's pointer tables and custom character encoding.

| Offset | Content |
|---|---|
| `0x0074`, `0x0076` | Clan level, missions cleared |
| `0x0080` | 24 unit records of `0x108` bytes |
| `0x1940` | Inventory: item ID, quantity, equipped count |
| `0x1F3C` | Law cards, 20 two-byte slots |
| `0x1F6A`, `0x1F6B` | Law set in force, and the day counted from zero |
| `0x1F6C` | Battle counter (inferred) |
| `0x1F70` | Event flag bits, including cleared missions |
| `0x2030` | Event variables, one byte each |
| `0x1F1C`, `0x1F64` | Player name, gil |
| `0x21A0` | Clan name |
| `0x21B4` | Clan level and experience, then level and experience for eight skills |
| `0x21C8` | Quest list, 16 bytes per entry |
| `0x2B08` | Mission items, 64 slots |
| `0x2C08` | Which clan skill rewards have been given, 64 bits |
| `0x2CC1` | World map, 30 records of 12 bytes |
| `0x2E78` | Monster bank, 20 pens of 16 bytes |
| `0x2FBA` | Month, day, play time |

### Reading the game's own code

Community notes did not cover missions, law cards or clan skills. These were settled by disassembling the ROM (Thumb code). Addresses are file offsets; `uv run disasm.py GAME.gba START END` prints any range.

| ROM offset | Routine | What it established |
|---|---|---|
| `0x13B2A8` | Writes a save | The checksum of a normal save covers `0x2FC4` bytes. |
| `0x13ADF0` | Checksum | Standard CRC-32. |
| `0x13B9F8` | Counts cleared missions | Walks the mission list at `0x529EE4` and tests flag `ID + 0x2FF` for each. Adds one if flag `0x36` is set or mission `0x17F` is on the quest list. |
| `0x0C95D8` | Tests an event flag | Flag *n* is bit *n* mod 8 of the byte at `0x1F70 + n / 8`. |
| `0x038628` and after | Adds and removes law cards | 20 two-byte slots at `0x1F3C`. |
| `0x0CB4E0` | Names a law card | Name table entry `ID + 625` for IDs up to 85, otherwise `ID + 540`. |
| `0x0CCA3C` | Reads a law card record | IDs above 85 use the record of `ID - 85`: the antilaw of the same law. |
| `0x046930` | Clan skill rewards | 63 entries at `0x528256` list an item and the skill levels it needs; a 64-bit mask at `0x2C08` records those given. |
| `0x124F40` | Battle set-up | Adds one to the counter at `0x1F6C`, and sets flags at 10 and 20. |
| `0x0C95A8`, `0x0C95C0` | Event variables | One byte per variable from `0x2030`. |
| `0x0CC0F0` | Law selection | Picks values at random from 1 to 9 into `0x2E5E` onward. |
| `0x046200` to `0x04681E` | Draws the clan screen | Eight level and experience byte pairs starting at `0x21B6`. |
| `0x0A2670` and `0x132AEA` | Combat knockouts | The attacker's unit byte `0xF1` goes up by one, stopping at 255. `0xF2` also goes up when the target lacks battle flag 4. |
| `0x1317C4` | An attack formula | Returns ten times the unit's `0xF1`, capped at 999, so the count also feeds battle maths. |
| `0x09308A` | Start of a unit's turn | Restores 5 MP, up to the maximum, then adds one to `0x101`, stopping at 255. |
| `0x1245DC` | Battle placement | Copies a start tile from the map data to `0xF6` and `0xF7`, then sets a facing in `0xF8`. |
| `0x134A84` | Judge penalty | Clears judge points, then adds a yellow card (`0x103`) or a red card (`0x102`, which also starts a jail sentence). Each stops at 9. |
| `0x51BA88` | Ability table pointers | Includes race 20, the Runeseeker, whose abilities name Babus's six mastered skills. |

The cleared-mission flags, including the special case, give 191, which is the game's own counter.

The antilaw label (`Anti: Swords`) is this report's wording for card IDs 86 to 170. The game draws those cards with the law's name.

### Running the game

The save was loaded into mGBA 0.10.2 through `emu.c`, working on copies of the ROM and save. Screens were captured and read, memory was compared with the file, and single bytes were changed to see what moved. The five screenshots near the top are from these sessions, shown at twice the original size. The game's artwork belongs to Square Enix.

| Experiment | Result |
|---|---|
| Read the load, map, clan and unit screens | Confirmed gil, date, play time, clan skills, card counts and more; see the checks below |
| Page through the mission report, 300 entries | 191 shown as done. 190 match their flags; the other is Royal Valley, which is the special case |
| Compare the Clan screen's "Freed Areas: 4" with the map records | Four records have flag 3, so 3 means freed |
| Change `0x1F6A` and reopen the Law screen | It selects one of seven law sets at `0x528E1C` |
| Look for each forbidden law's partner in the law records | Byte 1 of each 16-byte record at `0x528F34` is the recommended law |
| View every unit's page | Jump is byte `0xFE`; Move and Evade are job bytes 40 and 42 plus equipment |
| Follow the name pointers in memory | Byte `0x106` picks the name table: recruit, story or player |
| Remove each of one unit's five items | Bytes `0x0C` to `0x14` did not change |

### How the undecoded bytes were classified

Every non-zero byte that no decoded field accounts for is listed under "Not yet decoded" with one of three statuses. For each, `xref.py` found the instructions touching the offset, and a sample of those routines was read with `disasm.py`. Not every reference was followed.

| Status | Standard of evidence |
|---|---|
| Working data | The code uses it as pointers, a header constant or a scratch structure. |
| Likely purpose | One or more routines, or a community source, point to what it is for. This is a lead, not a decoding. |
| Unresolved | No lead, or only reads whose meaning was not traced. |

These statuses are judgements and are weaker than the decoded values. Most have not been tested in the running game.

### Checks

| Check | Result |
|---|---|
| Save checksum | Pass |
| Cleared-mission flags against the game's counter | 191 and 191 |
| Mission report on screen, all 300 entries | Exact match |
| Name, job, cards, Move, Jump and Evade on screen, all 19 units | Exact match |
| Gil, date, clan level, skills, freed areas, laws in force on screen | Exact match |
| Every law card ID resolves to a name | Pass |
| Clan rewards marked as given against the skill levels each needs | All 63 agree, which also fixes the order of the skills |
| Inventory "equipped" counts against the gear on all 19 units | Exact match |
| Map positions across the 30 areas | Each of 1 to 30 exactly once |
| Quest item rewards | The Crusite Alloy quest rewards Crusite Alloy |
| Gear teaching table | Shortsword teaches Soldier and Warrior First Aid |
| Marche's Paladin abilities and recruit names from the ROM | Read as sensible, matching names |

### Confidence

- **Solid:** gil, play time, date, unit records, abilities, inventory, map positions, cleared missions, law cards, knockout totals, card counts, clan skills and their rewards. Cross-checked above, or read from the game's own code.
- **Reasonable:** quest list, monster bank.
- **Inferred:** that `0x1F6C` counts battles (it is added to during battle set-up), and the missions done outside the counted list (same flag rule, `ID + 0x2FF`).
- **A disagreement with a source:** [ffta-tool](https://github.com/izaac/ffta-tool) treats `0xF1` onward as a job-menu cache, but the game code uses `0xF1` and `0xF2` as knockout counters. It calls `0x101` a jail sentence, but the game code counts turns with it.
- **Not established:** what the second knockout counter's targets have in common, most remaining event flags, and everything listed under "Not yet decoded". Each entry there carries a status and what is known.

Some layouts were first worked out on the European release. Values listed under Checks as seen on screen are confirmed against the US game; others, including knockouts, ability points and the armory, were not compared on screen.

### Dead ends and corrections

- **A false list of cleared missions.** An array at `0x25C8` has exactly 191 non-zero entries, matching the cleared counter, and it first looked like one flag per mission. It is not: the entries are memory pointers, not flags. The real flags were found later, in the game's code.
- **A wrong unit name.** One recruit was listed as Elvos. The game shows Littlevili: that name comes from the story table, not the recruit table. Running the game caught it.
- **A unit misidentified as Cid.** An earlier pass guessed from the job number. The ROM shows the job is Runeseeker, which makes the unit Babus.
- **Abilities mastered without the AP.** 16 mastered flags have less stored AP than the ability costs, mostly on recruited units. The flag is treated as authoritative, on the assumption that they joined with the ability.
