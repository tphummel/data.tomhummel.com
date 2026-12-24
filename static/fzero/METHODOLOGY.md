## Appendix: files and methodology

All paths are relative to `static/fzero/`.

| File | What it is |
|---|---|
| `index.html` | This report, styled and self-contained. |
| `report.md` | The same content as Markdown. |
| `input/fzero.sav` | The cartridge save (32 KiB), unmodified. |
| `data/save.json` | Every decoded value. |
| `data/replay.json` | Lap totals, car position and button agreement from replaying the ghost. |
| `savefile.py` | The save layout: offsets, name encoding, checksums. |
| `decode.py` | Reads the save, writes `data/save.json`. No ROM needed. |
| `emulate.py` | Takes the screenshots in `screens/` and watches the replay. Needs the ROM and `../ffta/emu.c`. |
| `render.py` | Writes `index.html` and `report.md`. |
| `verify.py` | Re-runs the checks listed below. |
| `bytemap.py` | Puts every byte into a class and lists the unexplained ones. |

The game ROM is not in the repository.

- ROM used: F-Zero: Maximum Velocity (USA, Europe), SHA-256 `50c211f4299818f7c61f5e7ad521e1e086d039452773835c8584be7c65c29560`
- Save: SHA-256 `356425ccdd274089556f7e39174d29ae75973886d6d2fdaac23e43deb5ebae6c`

### How the work went

1. **Community notes.** A save editor gave the block checksums, file fields, ranking tables and machine numbers.
2. **The game's screens.** All 21 ranking tables, the machine lists, class menus and options were opened in mGBA 0.10.2 and compared with the decoding.
3. **The game's code.** Disassembly gave the record format, the race-mode digit, the layout of the save blocks and the unlock rules.
4. **The ghost.** The part the editor does not cover turned out to be a recording of the best Championship run. Replaying it in the game confirmed the decoding frame by frame.

The work was done with Claude Code, from a cartridge dump.

### Layout

The 32 KiB save is two identical 16 KiB copies. It holds five blocks and a closing record. Each block starts with `1`, a magic word and two checksums: the sum of the block's 32-bit words after the first 16 bytes, and the count of those words that are not zero.

| Offset | Size | Content |
|---|---|---|
| `0x0000` | `0x8B0` | Which files exist (`0x10`), last file selected (`0x11`), three names (`0x1E`), Mixed Rankings times (`0x30`), lap records (`0x2A6`) and the names beside them (`0x2E5`, `0x7D1`) |
| `0x08B0`, `0x0BE0`, `0x0F10` | `0x330` each | The three files |
| `0x1240` | `0x2410` | Championship ghost |
| `0x3650` | `0x9B0` | Closing record: a save counter at `+2`, and at `+8` and `+12` the totals of the five blocks' checksums |

Offsets inside a file's block:

| Offset | Content |
|---|---|
| `0x10` | Six bytes, unexplained |
| `0x16` | Options: controller type, spare machines, music |
| `0x17` | Extra machines (bits 0 to 4), Jet Vermilion earned, by its password or the longer routes (bit 5), Queen open (bit 6), Championship open (bit 7) |
| `0x18` | Circuits 1 to 4 reached in each series, one bit each |
| `0x1A` | Grand Prix clears: two bytes per machine, four bits per series, one per class |
| `0x2E`, `0x2F` | Championship clear count, one unexplained byte |
| `0x30` | 21 courses of 10 times |
| `0x2A6` | 21 lap records |

A time is two bytes of hundredths of a second, then one byte holding the machine (high half) and the race mode (low half): 0 Grand Prix or Championship, 1 Training, 2 link. The game colours each ranking entry by that mode.

A name is eight 6-bit characters in six bytes: `0x10` to `0x19` digits, `0x21` to `0x3A` letters.

Offsets inside the ghost, from `0x1250`:

| Offset | Content |
|---|---|
| `0x00` | Time |
| `0x04` | Name, in ASCII |
| `0x0C` | Machine |
| `0x0E` | Six unexplained bytes |
| `0x18` | Best lap |
| `0x106` | One byte per frame: A 1, B 2, Right 4, Left 8, Up 16, Down 32, R 64, L 128 |

### Reading the game's own code

Addresses are file offsets; `uv run ../ffta/disasm.py GAME.gba START END` prints a range.

| ROM offset | What it established |
|---|---|
| `0x431A8` to `0x43354` | Block addresses, sizes and magic words; the ghost is loaded to `0x02000000` |
| `0x433F4` | The two checksums |
| `0x43730` to `0x43A40` | The closing record |
| `0x43CEC` to `0x43FD0` | How a time is inserted into a table, and its three-byte form |
| `0x26AE8`, table `0x5153E` | The low half of a record byte comes from the race mode |
| `0x44044` to `0x44250` | Accessors for the fields in a file's block |
| `0x22B0C` | Works out extra machines, Queen, Championship and Jet Vermilion from the clears |
| `0x46300` to `0x46500` | The password screen: an accepted password sets bit 5, as `0x22B0C` can too |
| `0x15DFC` to `0x16500` | With bit 5 set, the machine list wraps backwards to Jet Vermilion |
| `0x2B5638` | The default ghost: MEGAN, 1'57"65 |

### Replaying the ghost

In the Championship menu, Time Attack offers a race against the Champion Ghost, and Champion Replay plays it back. `emulate.py` runs the replay, which draws the pressed buttons on screen, and reads the car's position and lap totals from memory (`0x02012D60`, offsets `0x00`, `0x04` and `0x58`). The buttons on screen match the stored bytes, at one fixed alignment, in every sampled frame.

The racing line plots those positions. Its units are the game's own, and no track outline is drawn.

### Jet Vermilion

The password screen opens by pressing L, R, Start, R, L, Select on the Grand Prix machine screen. It does not open for BIGTOM. With bit 5 cleared in a scratch copy, it opens, and entering the password for the name BIGTOM set bit 5 again. The only other changes were to the last file selected, the save counter and checksums. The password was made with a reimplementation of the community generator's algorithm.

The machine still did not appear while scrolling forwards. The code shows that the list wraps backwards to it, and the game confirms this on the unmodified save.

### Checks

| Check | Result |
|---|---|
| The two copies are identical | Pass |
| All block checksums and the closing record | Pass |
| Every ranking table is in time order | Pass |
| Each file's Mixed Rankings times are in its own tables | Pass |
| Ghost against the Championship record: name, machine, time, lap | Pass |
| Replay finishes in the stored time, fastest lap equal to the stored one | Pass |
| Replay buttons against stored bytes | 316 of 316 |
| Grand Prix clears against Grand Prix times on courses with room | 33 of 33 |
| Unlocks of both files against the game's rules applied to their clears | Pass |
| Non-zero bytes explained, in one copy | 9,211 of 9,224 |
| Top five of all 21 of BIGTOM's tables, read on screen by eye | Match |
| Machine lists and series menus of both files, on screen | Match |

### Not settled

- **Six bytes at `0x10` of a file's block.** In BIGTOM's block they spell the name TOM2010. Creating a new file on a scratch copy did not write anything like it.
- **Byte `0x2F`** is 1 for BIGTOM and 0 for TOM2010.
- **Link mode** is read as 2 from the game's own handling of the digit. No link race was run to test it.
- **Ghost bytes `0x0E` to `0x13`.** The first two are the same as in the default ghost. Changing three of them in memory before the replay did not change the first four lap totals.

Exchange Rankings, on the Championship rankings menu, is a link-cable transfer. It waits for another player and has no table of its own that was found in the save.

### Sources

| Source | Version | Used for |
|---|---|---|
| [RyudoSynbios/game-tools-collection](https://github.com/RyudoSynbios/game-tools-collection), F-Zero template | `40a7dbc` | Checksums, file fields, course and machine numbers, name characters |
| [WaluigiBSOD/fzmv-password-generator](https://github.com/WaluigiBSOD/fzmv-password-generator) | `8202d54` | How passwords are built |
| [TASVideos forum topic 14949](https://tasvideos.org/Forum/Topics/14949) | read 2026-12-24 | Where positions live in memory |
| [mGBA](https://mgba.io) library | 0.10.2 | Running the game |
| [Capstone](https://www.capstone-engine.org) | installed by `uv` | Disassembly |

The screenshots show Nintendo's artwork.
