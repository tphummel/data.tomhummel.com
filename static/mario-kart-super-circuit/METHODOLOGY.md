## Files

All paths are relative to `static/mario-kart-super-circuit/`.

| File | What it is |
|---|---|
| `input/mario-kart-super-circuit.sav` | The cartridge save (64 KiB), unmodified. |
| `input/screen.json` | Values read from the game's screens. |
| `data/save.json`, `data/coverage.json` | Every decoded value, and what the bytes are. |
| `data/tables.json` | Track, cup, character and rank names, as the screens show them. |
| `decode.py`, `render.py`, `account.py`, `verify.py` | Save to JSON, report, byte accounting, checks. None needs the ROM. |
| `screens.py`, `screens/`, `emu.c` | Screenshots reproduced from power-on in mGBA. Needs the ROM. |
| `tool/` | The browser upload tool. |

- ROM: Mario Kart: Super Circuit (USA), SHA-1 `9d327c030c3e2d9007990518594f70c3340ac56f`. Not in the repository.
- Emulator: mGBA 0.10.2

## Sources

The [jellees/mksc](https://github.com/jellees/mksc) decompilation at commit `3df8932` builds this exact ROM. Its save
routines are still assembly, and were read for the sector format, the record-file getters and the unlock bits.

## Layout

Sixteen 4 KiB flash sectors. Each starts with a checksum, a write-order number, a per-file write count and a file ID.
The checksum is the 16-bit sum of the words after it, XOR `0x2CB4`, over `0xBF4` bytes for records and the whole
sector for ghosts. IDs `0x10` and `0x11` are two record files; `0x20` to `0x29` are ghost slots.

| Offset in a record file | Content |
|---|---|
| `0x28`, `0x37` | Trophy for each cup and class, main then extra: 0 gold, 1 silver, `0xFF` none |
| `0x46`, `0x55` | Rank, main then extra: 0 best, 8 none |
| `0x64` | 40 courses of 32 bytes: five (character, time) pairs, then the best lap. Times are in hundredths |
| `0x564` | Non-zero when a Grand Prix is saved |
| `0xBEC` | Bit `cup * 3 + class` set while that extra cup is locked |

Character codes: 0 Mario, 1 Luigi, 2 Bowser, 3 Peach, 4 Donkey Kong, 5 Wario, 6 Toad, 7 Yoshi. Bit `0x10` marks a
factory time. A ghost sector holds the character at `0x08` and the time at `0x0A`; its course is found by
matching both against the records.

## Confidence and limits

- Trophies and ranks match every cup select screen for the classes that are unlocked.
- Ranks "3 stars" and "D" and the bronze trophy do not occur in this save. Their codes are inferred from their places in the sequence.
- The locked-cup bit was confirmed by setting one on a patched copy.
- The saved Grand Prix block is read from the code only; this save has none.
- Ghost driving data is not decoded, and downloaded ghost slots are empty here.
- Times for two courses were checked against the records screen (see `input/screen.json`).
- The save has no play time or race count.

The work was done with Claude Code, from a cartridge dump.
