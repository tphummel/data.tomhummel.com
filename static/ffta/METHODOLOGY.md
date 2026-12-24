## Appendix: files and methodology

### How the work went

Each stage started from what the one before could not answer.

1. **Community notes.** Published save tools and RAM maps gave the file layout, units, inventory, date and play time.
2. **ROM tables.** The game's own tables turned ID numbers into names and item statistics.
3. **The game's code.** Disassembly settled missions, law cards, clan skills and rewards, and most battle counters.
4. **Every remaining byte.** Each undecoded byte was given a status.
5. **Running the game.** An emulator checked the results against the screens, decoded several more values and exposed one wrong name.

The work was done with Claude Code, from a cartridge dump.

### Supporting files

All paths are relative to `static/ffta/`.

| File | What it is |
|---|---|
| `index.html` | This report, styled and self-contained. Open it in a browser. |
| `report.md` | The same content as Markdown. |
| `input/ffta.sav` | The cartridge save the report was built from, unmodified (64 KiB). |
| `data/save.json` | Every decoded value, including each unit's raw 264-byte record, the raw bytes of each quest, map and monster record, and everything not yet decoded. |
| `decode.py` | Reads the save and either `data/tables.json` or the ROM, writes `data/save.json`. |
| `tables.py`, `data/tables.json` | The names and stats the decoder looks up, and the script that takes them from the ROM. |
| `tool/index.html`, `tool/builder.py` | A page at `/ffta/tool/` that builds a report from an uploaded save, in the browser. |
| `render.py` | Reads `data/save.json` and `METHODOLOGY.md`, writes both reports. |
| `verify.py` | Re-runs the consistency checks listed below. |
| `emu.c` | A small driver for the mGBA emulator: presses buttons, takes screenshots, reads and changes memory. |
| `screens/`, `screens.py` | The five screenshots, and the script that captures them from the save. |
| `input/screen.json` | Values read from the game's own screens, which `verify.py` compares with the decoding. |
| `experiments.py`, `data/experiments.json` | Repeats the emulator experiments, and the results it got. |
| `romtools.py` | Finds call sites, constant flag numbers and the unit field getter in the ROM. |
| `disasm.py` | Disassembles a range of the ROM, to check the code references below. |
| `xref.py` | Lists the ROM instructions that touch a given save offset, to find routines worth reading. |
| `METHODOLOGY.md` | The source of this appendix. |
| `README.md` | How to rebuild. |

The game ROM is **not** in the repository. All names, item statistics and ability tables come from it. `data/tables.json` keeps the ones the decoder needs, so decoding a save no longer requires the ROM; it holds names and numbers, with no code, art, sound or story text.

- ROM used: Final Fantasy Tactics Advance (USA, Australia), SHA-256 `43fc8204c6dceee58828aebc7af0c72eb807e99f35ad641c8bb0a4fa8b6edc19`
- Save: SHA-256 `fbebe187aa9a568626ee9266c0ecd840e4890006814a621e6256abb0ea54419f`

### Rebuilding

```
uv run tables.py --rom /path/to/ffta.gba     # only if the lookups change
uv run decode.py input/ffta.sav
uv run render.py
uv run verify.py --rom /path/to/ffta.gba
```

The screenshots need the emulator driver built first:

```
cc -O2 emu.c -o emu -lmgba
uv run screens.py --rom /path/to/ffta.gba --emu ./emu
```

To repeat the emulator experiments:

```
uv run experiments.py --rom /path/to/ffta.gba --emu ./emu
```

To investigate an undecoded offset, list the code that touches it, then read that code:

```
uv run xref.py /path/to/ffta.gba 1f6c 2c08-2c10
uv run disasm.py /path/to/ffta.gba 124f40 124f60
uv run romtools.py /path/to/ffta.gba callers c9574
uv run romtools.py /path/to/ffta.gba flags
uv run romtools.py /path/to/ffta.gba fields
```

### Sources

| Source | Version | Used for |
|---|---|---|
| [izaac/ffta-tool](https://github.com/izaac/ffta-tool) | `1f44973` | Sector layout, checksum, unit record, monster bank |
| [johnnieb333/FFTA-Clan-Desk](https://github.com/johnnieb333/FFTA-Clan-Desk) | `ac2dd2d` | Gil, clan name, inventory, per-ability AP, text encoding |
| [TojiKitten/FFTA-randomizer](https://github.com/TojiKitten/FFTA-randomizer) | `9b4bacb` | US ROM table offsets, item record fields, gear teaching table |
| [Data Crystal RAM map](https://datacrystal.tcrf.net/wiki/Final_Fantasy_Tactics_Advance/RAM_map) | read 2026-12-23 | Date, play time, mission item list |
| [Japanese address list](http://arc.syoutikubai.com/code/code-gba01/gba-final_fantasy_tactics_advance02.html) | read 2026-12-23 | Map record layout and position diagram, quest record layout |

| Tool | Version | Used for |
|---|---|---|
| [mGBA](https://mgba.io) library | 0.10.2 (Ubuntu package) | Running the game through `emu.c` |
| [Capstone](https://www.capstone-engine.org) | installed by `uv` | Disassembly in `disasm.py` |
| [Hugo](https://gohugo.io) | the site's own | Publishing this folder under `/ffta/` |

### How the save was read

1. The file is 16 sectors of 4 KiB. A header starting `FFTEX000` names the four sectors that make up one 16 KiB save copy. There are two copies: a normal save and a quicksave.
2. The normal save is reported. The quicksave is ignored by the data tables; it supplies the battle screenshot and the notes on resuming play.
3. Each sector header holds a write counter at `0x08`, a CRC-32 at `0x0C`, the copy type at `0x10` (2 is a quicksave) and the four sector numbers at `0x12`. The checksum covers the first `0x2FC4` bytes of a normal save, or `0x3CA8` of a quicksave, with `0x0C` to `0x0F` and `0x12` to `0x16` zeroed.
4. Offsets within a copy match the game's working memory from address `0x02000000`, so published memory addresses can be used directly as file offsets.
5. IDs are turned into names through the ROM's pointer tables and custom character encoding.

**Text.** `0xA6` to `0xAF` are digits, `0xB0` to `0xC9` capitals and `0xCA` to `0xE3` lower case. `0x80` prefixes an ordinary character, `0x81` wide punctuation and `0x40` a control code. A string that begins `0x01` uses single bytes, each stored one higher than its code.

| Offset | Content |
|---|---|
| `0x0074`, `0x0076` | Clan level, missions cleared |
| `0x0080` | 24 unit records of `0x108` bytes |
| `0x1940` | Inventory: item ID, quantity, equipped count |
| `0x1F3C` | Law cards, 20 two-byte slots |
| `0x1F6A`, `0x1F6B` | Law set in force, and the day counted from zero |
| `0x1F6C` | Battle counter |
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

### Record layouts

Offsets are from the start of each record. Fields not listed are undecoded.

**Unit** (`0x108` bytes, 24 slots from `0x0080`)

| Offset | Content |
|---|---|
| `0x00` | Name number (in running memory, a pointer to the name) |
| `0x04`, `0x05`, `0x06` | Story identity, sprite (per ffta-tool), race |
| `0x07`, `0x08` | Job, secondary job |
| `0x09`, `0x0A` | Level, experience |
| `0x16` | Mission the unit is away on (two bytes) |
| `0x18` to `0x27` | HP, max HP, MP, max MP, weapon attack and defence, magic power and resistance (two bytes each) |
| `0x2A` | Five equipment item IDs |
| `0x35`, `0x36` | Command sets |
| `0x3A`, `0x3B`, `0x3C` | Reaction, support, combo |
| `0x40` + ability index | Top bit: mastered. Low seven bits: AP divided by ten |
| `0xD2`, `0xD6` | Speed, judge points |
| `0xF1`, `0xF2` | Knockouts, special knockouts |
| `0xF6`, `0xF7`, `0xF8` | Last battle tile X and Y, facing |
| `0xFE`, `0xFF` | Jump; minus (Jump + 1), probably the largest drop |
| `0x101` | Turns taken |
| `0x102`, `0x103` | Red cards, yellow cards |
| `0x106` | Name table: 0 recruit, 1 story, 2 player |

**Other records in the save**

| Record | Fields |
|---|---|
| Inventory (4 bytes) | item ID (two bytes), quantity, number equipped |
| Quest (16 bytes) | `0x0` mission ID in the low 9 bits, the 6 bits above it the number of days, battles or enemies the mission asks for (what remains once accepted), `0x2` status (`0x08` on offer, `0x04` on offer and seen in a pub list, `0x0C` waiting to return, `0x00` accepted), `0x3` days (`0xFF` none), `0x8` and `0xA` item rewards, `0xC` and `0xE` law card rewards |
| Map area (12 bytes, in area-name order) | `0x0` flag (3 = freed), `0x2` position from 1 to 30 |
| Monster pen (16 bytes) | `0x0` name ID, `0x5` level, `0x7` affection, `0x8` to `0xF` six stats of 10 bits each |

**ROM tables** (file offsets in the US release)

| Offset | Table | Fields used |
|---|---|---|
| `0x521A14` | Jobs, 52 bytes each | `0x0` name, `0x4` race, `0x10` command set, `0x28` Move, `0x2A` Evade, `0x2E` and `0x2F` ability range, `0x12` a 32-bit word whose bits 3 to 26 are eight 3-bit elemental affinities |
| `0x51D1A0` | Items, 32 bytes each | `0x0` name, `0x4` buy, `0x6` sell, `0x8` type, `0x10` to `0x17` attack, defence, power, resistance, speed, evade, move, jump, `0x1D` teaching group |
| `0x51BB6C` onward | Abilities by race, 8 bytes each | `0x0` name, `0x6` kind, `0x7` AP cost divided by ten |
| `0x520080` | Gear teaching groups, 20 bytes | count, then (job, ability index) pairs |
| `0x526680`, `0x5567F0`, `0x55A64C` | Name, ability name and mission name pointers | |
| `0x5680DC`, `0x5516D0` | Recruit and story character name pointers | |
| `0x529EE4` | Missions the game counts, ending `0xFFFF` | |
| `0x528256` | Clan rewards, 12 bytes each | `0x1` item, `0x4` to `0xB` skill levels needed |
| `0x528E1C` | Seven law sets of 20 card IDs | |
| `0x528F34` | Law records, 16 bytes each | `0x1` recommended partner |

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
| `0x0C7EA4` | Reads a unit field by number | A table of 69 entries at `0x0C7EC0` gives the offset behind each number; useful for following code that uses fields. |
| `0x0CA1BC` | Finds a unit's name | Byte `0x106` selects the player's name, the recruit table or the story table. |
| `0x51BA88` | Ability table pointers | Includes race 20, the Runeseeker, whose abilities name Babus's six mastered skills. |

The cleared-mission flags, including the special case, give 191, which is the game's own counter.

The antilaw label (`Anti: Swords`) is this report's wording for card IDs 86 to 170. The game draws those cards with the law's name.

### Running the game

The save was loaded into mGBA 0.10.2 through `emu.c`, working on copies of the ROM and save. Screens were captured and read, memory was compared with the file, and single bytes were changed to see what moved. `experiments.py` repeats the measurable ones. The "Picking the game back up" section rests on these experiments and on screens read from the game. The values in `input/screen.json` were read from screenshots by eye, except the mission report, which was classified by pixel brightness. The five screenshots near the top are from these sessions, shown at twice the original size. The game's artwork belongs to Square Enix.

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
| Raise each of 24 non-zero bytes from `0x2E3A` to `0x2E71` by one | The Law screen did not change |
| Raise `0x1F68` to `0x1F6B` by one | Only `0x1F6A` changed the Law screen; an out-of-range set corrupts it |
| Resume the quicksave, then read the file | The quicksave copy is gone; the regular save is untouched |
| Load the regular save, then read the file | Both copies remain |
| Read the current mission's screens | Elmon is dispatched on Jagd Helje, mission 275, the value in Elmon's bytes `0x16` and `0x17` |
| Open the job-change screen | Nothing on it corresponds to the nine bytes at `0x0C` |
| Travel two days to Muscadet and compare the quest entries | 24 entries went from `0x08` to `0x0C`, with 19 or 4 days to go after the two-day trip; `0x0C` entries that had 2 days were dropped. Memory holds the list at the same offset as the save |
| Open the pub's mission list | It showed 14 missions, and exactly 14 entries went from `0x08` to `0x04` |
| Accept "You, Immortal" | Its entry's status became `0x00`, days `0xFF`, byte `0x4` `0x6A` and bytes `0x6` and `0x7` `0x0001`; one unit's `0x16` took the mission ID |
| Read the clear condition of eight missions in the pub, plus two already seen | All ten match byte `0x1` divided by four, as days, battles or enemies |
| Meet a clan on the road, set the enemies' health to zero and finish the battle | The battle was won, paying gil, an item, a law card and 50 AP. `0x1F6C` went from 212 to 213, the turn counts were cleared and the nine bytes at `0x0C` did not change |
| Compare each combatant's bytes `0x0D` to `0x14` with its job record | All seven in the test battle match. In the ROM, Bomb absorbs fire and is weak to ice, the Ice Flan is the reverse, and the Vampire is weak to holy and absorbs dark |
| Change one unit's equipment, then job | Re-equipping left the affinities alone. Changing job reset them to the new job's values and removed the equipment |
| Change quest bytes `0x6` and `0x7` to four other values on four missions | The three detail pages stayed pixel-identical |
| Compare movement bytes with the job records | `0xFC` and `0xFD` are the two halves of job byte `0x2B`, except that both Feather Boots wearers have `0xFD` one higher and the Fairy Shoes wearer has `0xFC` two higher |
| Compare the world map records after travel and a battle | Bytes `0x7` to `0x9` did not change |
| Compare memory after loading with the file | Differences are name pointers, a few header bytes, the seconds and short runs near `0x2C10` and `0x2F38` |

### Leads for the open items

For anyone who picks this up again. Values are from this save.

| Item | What is known |
|---|---|
| Unit `0x0C` | 1 for every unit and monster seen, just before the affinities. |
| Liza's affinities | Fire and Air immune, Earth, Lightning and Holy weak, Ice half, Dark absorbed. No job has this mix, so what set it is unknown. |
| Unit `0x3D` | 5 for Shara and Littlevili, 6 for Nina, otherwise 0. |
| Unit `0xFB` | 0 to 5 across the six main units in slot order; 10 for Ritz. In an emulator battle against six enemies, the one unit deployed went from 1 to 6, so it may be a unit's number in the last battle. |
| Unit `0xFC`, `0xFD` | Halves of job byte `0x2B`, adjusted by footwear. Likely movement type and leap distance. |
| Unit `0x104` | 255 for everyone outside the six main units. Reset when a battle starts. |
| Unit `0xF2` | Counts knockouts of targets lacking battle flag 4 (at `0xE8` in battle memory). What that flag marks is unknown. |
| Quest byte `0x4` | Zero while on offer. `0x6A` just after accepting a dispatch; zero on the accepted Jagd Helje. |
| Quest bytes `0x6`, `0x7` | Non-zero in all 63 entries and unchanged by days passing. Rewritten on acceptance. |
| Event flags | `0x200` upward appear in mission records as conditions. `romtools.py flags` lists the numbers code passes as constants. |

### Not tried

- Visiting a second pub, to see whether they all list the same quests.
- Fighting a battle with real attacks and abilities, to watch knockout counters and per-unit bytes. The one battle run here was won by editing enemy health.
- Testing the order of Air, Earth and Water, and what an affinity value of 4 does, with real attacks.
- Longer stretches of travel, to watch dispatches finish and waiting quests return.
- Dumping the cartridge again after playing, to see which bytes move.
- Comparing knockouts, ability points and the armory with their screens.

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
| Law cards and mission items held, on screen | 15 and 64 |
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

- **Solid:** gil, play time, date, unit records, abilities, inventory, map positions, cleared missions, law cards, knockout totals, card counts, clan skills and their rewards, the battle counter, quest clear counts, laws in force, freed areas, Move, Jump and Evade. Cross-checked above, or read from the game's own code.
- **Reasonable:** quest status and days (watched in the emulator over one trip), monster bank.
- **Inferred:** that an affinity value of 4 means immune, the order of Air, Earth and Water, and the missions done outside the counted list (same flag rule, `ID + 0x2FF`).
- **A disagreement with a source:** [ffta-tool](https://github.com/izaac/ffta-tool) treats `0xF1` onward as a job-menu cache, but the game code uses `0xF1` and `0xF2` as knockout counters. It calls `0x101` a jail sentence, but the game code counts turns with it.
- **Not established:** what the second knockout counter's targets have in common, most remaining event flags, and everything listed under "Not yet decoded". Each entry there carries a status and what is known.

Some layouts were first worked out on the European release. Values listed under Checks as seen on screen are confirmed against the US game; others, including knockouts, ability points and the armory, were not compared on screen.

### Dead ends and corrections

- **A false list of cleared missions.** An array at `0x25C8` has exactly 191 non-zero entries, matching the cleared counter, and it first looked like one flag per mission. It is not: the entries are memory pointers, not flags. The real flags were found later, in the game's code.
- **A wrong unit name.** One recruit was listed as Elvos. The game shows Littlevili: that name comes from the story table, not the recruit table. Running the game caught it.
- **A half-decoded byte counted as decoded.** Quest byte `0x1` holds the top bit of the mission ID, so it was counted as understood while its other bits, the clear count, were not.
- **Elemental affinities taken for job mastery.** A community tool's label for `0x0C` to `0x14` was repeated here as a lead. The ROM's job records and monsters with known traits show that `0x0D` to `0x14` are elemental affinities.
- **Quest days misread.** Every entry's day count was first reported as days left to take the quest. For entries with status `0x0C` it is a countdown until the entry is dropped. A community list's reading of byte `0x2` as an information fee status did not match either.
- **A unit misidentified as Cid.** An earlier pass guessed from the job number. The ROM shows the job is Runeseeker, which makes the unit Babus.
- **Abilities mastered without the AP.** 16 mastered flags have less stored AP than the ability costs, mostly on recruited units. The flag is treated as authoritative, on the assumption that they joined with the ability.
