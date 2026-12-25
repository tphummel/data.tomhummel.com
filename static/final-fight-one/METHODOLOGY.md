## Files

All paths are relative to `static/final-fight-one/`.

| File | What it is |
|---|---|
| `index.html`, `report.md` | This report. |
| `input/final-fight-one.sav` | The cartridge save (512 bytes), unmodified. |
| `input/screen.json` | Values read from the game's screens. |
| `data/save.json` | Every decoded value. |
| `data/tables.json` | Factory ranking and unlock thresholds from the ROM, and names as the screens show them. |
| `data/coverage.json` | What each byte of the save is. |
| `tables.py` | ROM to `data/tables.json`. The only script besides `screens.py` that needs the ROM. |
| `decode.py`, `render.py`, `account.py`, `verify.py` | Save to JSON, report, byte accounting, checks. |
| `screens.py`, `screens/`, `emu.c` | Screenshots reproduced from power-on in mGBA. |
| `tool/` | The browser upload tool, which runs `decode.py` and `render.py`. |

- ROM: Final Fight One (USA), SHA-256 `c952ccc0bd0f65990db2c6ad0f309484d790691fcbdbae23d2cb29af4aa27989`. Not in the repository.
- Save: SHA-256 `86bd3499380264ebbdea711111353ee307a25632ab6766371b03c0944295e2d4`
- Emulator: mGBA 0.10.2

## How the work went

No decompilation or save editor was found (web search, 25 December 2026). Cheat-code lists gave a few working-memory
addresses, used only as leads. The layout came from the game itself.

1. **The screens.** The attract loop's ranking showed the five scores, and the battle point screen the count of 4,517.
2. **Byte order.** The initials read `MOT` in the file. Reversing each 8-byte unit, the size of one EEPROM transfer, put every value in order.
3. **Checksum.** Negated sum of the first 127 little-endian 16-bit words. It passes for both copies.
4. **Change and look.** Each option was changed in the menus on a scratch copy and the save compared. The game writes settings when a game starts, not when the options are closed.
5. **The code.** Disassembly of the routines that read and write the save gave the suspended-game record, and an option pointer table at `0x80A1BE4` agreed with the experiments.
6. **Patched copies.** With the stage byte set, the game offered to resume, and started in each of the six stages with the character, score, lives and continues that were written. Patched defeat counts gave what each threshold unlocks.

The work was done with Claude Code, from a cartridge dump.

## Layout

The 512-byte EEPROM holds two 256-byte copies, written in turn. The one with the higher write counter is current.
Offsets are within a copy, after reordering.

| Offset | Size | Content |
|---|---|---|
| `0x00` | 2 | Write counter |
| `0x02` | 2 | Opponents defeated |
| `0x04` | 5 x 16 | Ranking: 8 score digits (one per byte), 6-character name, character code, 1 spare |
| `0x54` | 1, 1, 1 | Difficulty, extend, players |
| `0x57` | 1, 1 | Stage (from 0) and area for stage select |
| `0x59` | 4 | Action on A, B, L, R |
| `0x5D` | 1 | Rapid punch |
| `0x5E` | 5 | Colour for Guy, Cody, Haggar, Alpha Guy, Alpha Cody |
| `0x63` | 8 | Score of the suspended game |
| `0x6B` | 1 | Stage of the suspended game, `0xFF` for none |
| `0x6C` | 1, 1, 1 | Continues, character, lives |
| `0x70` | 4 | Backup of opponents defeated |
| `0x74` | 136 | Filler `0xE5` |
| `0xFC` | 2, 2 | Marker `0x55A6`, checksum |

Character codes are 0 Guy, 2 Cody, 4 Haggar, 6 Alpha Guy, 8 Alpha Cody.

## Confidence and limits

- Ranking, defeat count and the menu settings match the game's screens with this save.
- The suspended-game fields were confirmed on patched copies, since this save has none.
- The area byte at `0x58` is read from the code only and is 0 here. The name is an inference.
- The write counter is the number the game stores. Whether "Reset game data" restarts it was not tested.
- Sound test and SE test values are not saved, as far as the diffs show.
