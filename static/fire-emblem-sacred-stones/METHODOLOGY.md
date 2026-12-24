## Files

Everything for this report is in one folder. The game ROM is not included.

| File | What it is |
|---|---|
| `index.html`, `report.md` | The report. |
| `input/sacred-stones.sav` | The 32 KiB cartridge save, as dumped from the cartridge with an Epilogue GB Operator. |
| `input/screen.json` | Values read from the game's own screens, compared with the decoding by `verify.py`. |
| `data/save.json` | Everything decoded from the save. |
| `data/tables.json` | Names, class figures, support pairs, chapter titles and the Sound Room list, read from the ROM. |
| `data/coverage.json` | What every non-blank byte of the save is. |
| `game.py` | Everything specific to this game: offsets, names of routes and tables, screenshot steps. |
| `decode.py` | Save to `data/save.json`. |
| `account.py` | Save to `data/coverage.json`. |
| `render.py` | `data/` and this file to the report. |
| `verify.py` | Checks on the decoding. |
| `tables.py`, `romtext.py` | Rebuild `data/tables.json` from your own ROM, including its compressed text. |
| `screens/`, `screens.py`, `emu.c` | The screenshots, the script that captures them, and the small mGBA driver it uses. |
| `tool/` | A browser page that builds this report from any save, running `decode.py` and `render.py` with [Pyodide](https://pyodide.org). The save stays in the browser. |
| `README.md` | How to run the scripts. |

- Save SHA-256: `fa5c5ba3a2ed393cc02353dfc3c5f5e239a3c1b05d61c1f273c1da2b09639462`
- ROM used: Fire Emblem - The Sacred Stones (USA, Australia), SHA-256 `638cda9d9b72657220fbf7e7a500cd3b64d9686c36e8a56fca69d26d13886f2f`

## Sources

The save layout comes from [FireEmblemUniverse/fireemblem8u](https://github.com/FireEmblemUniverse/fireemblem8u), a community decompilation of this release: `include/bmsave.h` for the structures, `src/bmsave*.c` for how they are written, `src/soundroom.c` and `src/gamerankings.c` for the Sound Room and ranking rules. Only names and numbers were copied into this folder.

The work was done with Claude Code.

## Save layout

The save starts with a header naming the game, followed at `0x64` by a table giving each block's offset,
size and checksum.

| Offset | Content |
|---|---|
| `0x00D4`, `0x204C` | Suspended battle, two copies. |
| `0x3FC4`, `0x4D8C`, `0x5B54` | Files 1 to 3, `0xDC8` bytes each. |
| `0x691C` | Link arena: ten teams, then the score table. |
| `0x7190` | Six ranking entries of 24 bytes. |
| `0x7224` | Sound Room: one bit per song. |
| `0x725C` | Bonus item list. |

Offsets inside a file:

| Offset | Content |
|---|---|
| `0x000` | Play state: clock, gold, chapter, turn, route, difficulty, tactician. |
| `0x04C` | 51 units, 36 bytes each. |
| `0x778` | World map monster seed. |
| `0x79C` | Supply convoy. |
| `0x84C` | Battle records, 16 bytes a character. |
| `0xCAC` | Chapter log: chapter, turns and time, 4 bytes each. |
| `0xD6C` | Event and treasure flags. |
| `0xD88` | Bonus items claimed. |
| `0xD8C` | World map: places open, paths, army position, skirmishes. |
| `0xDB0` | Tower of Valni and Lagdou Ruins records. |

- **Checksums:** a block's checksum is the sum of its 16-bit words, with their exclusive-or in the upper half.
- **Units:** jid, level, experience, position, state, stats and five items are packed as bit fields into the
  first 20 bytes, then the character number, eight weapon ranks and seven support values.
- **Items:** an item number and its uses left. The convoy is 100 item numbers, one byte each, followed by 100 use counts of six bits each.
- **Weapon ranks:** E from 1 point, D 31, C 71, B 121, A 181, S 251.
- **Supports:** C above 80 points, B above 160, A above 240.
- **Settings:** a word at `0x40` of the play state holds the Options screen as bit fields.
- **Difficulty:** Easy, Normal and Hard come from the hard-mode bit and a second option bit.
- **Ranking tables:** they are ordered by route, then again for Hard.

## Growth against average

A unit's average is its base stats (character plus starting class), plus its growth rates times its number
of level-ups, plus the promotion bonuses, limited by the class caps.

- **Not promoted:** level-ups are the level less the joining level, and the experience on record must agree.
- **Promoted:** the experience on record, less what the current level accounts for, gives the level it
  promoted at. Where that is not between 10 and 20 the unit is left out.
- **Limits:** joining levels come from the character data, and stat items are not recorded in the save.
- **Check:** units with no level-ups must show their base stats.

## Checks against the game

`verify.py` confirms the checksums, that no item has more uses than its maximum, that nobody has defeated
more enemies than they fought, and these values read from the game's screens:

- **File menu:** chapter and play time, and each army's camp and leader level.
- **Unit list:** level, experience and HP of six units in file 1.
- **A unit's pages:** every stat, item, use count, weapon rank and battle record of Ephraim in file 1.
- **Chapter status:** gold and the clock in file 1.
- **Sound Room:** 89%, with tracks 05, 08, 10, 29, 31, 32 and 61 greyed.
- **Support Conversation:** 2%.
- **Options:** file 1's settings, and both values of each switch by changing them in a throwaway copy.

Screenshots were taken from a copy of the save in mGBA 0.10.2, driven by `screens.py`.

## Not decoded

- **Old suspended battle data** remains in the save, marked invalid by the game. It was not read.
- **Event and treasure flags** are counted, but which event each bit stands for was not worked out.
- **Cursor positions and running rank values** in each file are named but not reported.
- **The link arena score table** still holds the game's starting entries. The bonus item list was not decoded.

## Reproducing

```sh
uv run tables.py --rom GAME.gba
uv run decode.py
uv run account.py
uv run render.py
uv run verify.py
```
