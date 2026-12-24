## Files

Everything for this report is in one folder. The game ROM is not included.

| File | What it is |
|---|---|
| `index.html`, `report.md` | The report. |
| `input/fire-emblem.sav` | The 32 KiB cartridge save, as dumped from the cartridge with an Epilogue GB Operator. |
| `input/screen.json` | Values read from the game's own screens, compared with the decoding by `verify.py`. |
| `input/notes.json` | The player's own account of files 1 and 2. It is not read from the save; the figures beside it are. |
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

- Save SHA-256: `d5c0df315748b6961d04bfa1732420cd47efc011cfcd18cf5ab7418c0cce5490`
- ROM used: Fire Emblem (USA, Australia), SHA-256 `f1200d19771b366b6ead15dec0eee4a7785b538d894c069c36f7592321ee799b`

## Sources

The save layout comes from [MokhaLeee/FireEmblem7J](https://github.com/MokhaLeee/FireEmblem7J), a community decompilation of the Japanese release, with [FireEmblemUniverse/fireemblem8u](https://github.com/FireEmblemUniverse/fireemblem8u) for the structures the two games share. The Japanese layout was checked against this US save: every block size matches and every checksum passes. Only names and numbers were copied into this folder.

The work was done with Claude Code.

## Save layout

The save starts with a header naming the game, followed at `0x64` by a table giving each block's offset,
size and checksum.

| Offset | Content |
|---|---|
| `0x00D4`, `0x2000` | Suspended battle, two copies of `0x1F2C` bytes. |
| `0x3F2C`, `0x4CB8`, `0x5A44` | Files 1 to 3, `0xD8C` bytes each. |
| `0x67D0` | Link arena: ten teams of 200 bytes, then the score table. |
| `0x7044` | Six ranking entries of 24 bytes. |
| `0x70FC` | Sound Room: one bit per song. |
| `0x7134` | Bonus item list. |

Offsets inside a file:

| Offset | Content |
|---|---|
| `0x000` | Play state: clock, gold, chapter, turn, route, difficulty, tactician. |
| `0x048` | 52 units, 36 bytes each. |
| `0x798` | Supply convoy. |
| `0x860` | Battle records, 16 bytes a character. |
| `0xCC0` | Chapter log: chapter, turns and time, 4 bytes each. |
| `0xD80` | Event and treasure flags. |

- **Checksums:** a block's checksum is the sum of its 16-bit words, with their exclusive-or in the upper half.
- **Units:** jid, level, experience, position, state, stats and five items are packed as bit fields into the
  first 20 bytes, then the character number, eight weapon ranks and seven support values.
- **Items:** an item number and its uses left. The convoy is 100 item values of two bytes: item number, then uses left.
- **Weapon ranks:** E from 1 point, D 31, C 71, B 121, A 181, S 251.
- **Supports:** C above 80 points, B above 160, A above 240.
- **Settings:** a word at `0x40` of the play state holds the Options screen as bit fields.
- **Difficulty:** this game has Normal and Hard only.
- **Ranking grades:** the game shows them as stars, one for E up to five for A.
- **Tactician:** birth month and blood type are read from the save. The element they produce is shown by the
  game but not by this report, as the table that maps them was not located in the ROM.

## Growth against average

A unit's average is its base stats (character plus starting class), plus its growth rates times its number
of level-ups, plus the promotion bonuses, limited by the class caps.

- **Not promoted:** level-ups are the level less the joining level, and the experience on record must agree.
- **Promoted:** the experience on record, less what the current level accounts for, gives the level it
  promoted at. Where that is not between 10 and 20 the unit is left out.
- **Limits:** joining levels come from the character data, and stat items are not recorded in the save.
- **Check:** units with no level-ups must show their base stats.

## Suspended battle

Two copies are kept, and the newer is read. Each holds the play state (`0x48` bytes), the turn's action
(`0x1C` bytes), then at `0x64` units of `0x34` bytes: 51 of the player's, 50 enemies and 10 others. The
order of writing is from `WriteSuspendSave` in the Japanese decompilation, and the unit layout from
`SuspendSavePackedUnit` in the Sacred Stones one. The battle was resumed on a copy of the save and every
value of the player's 15 units matched the game's memory. Traps, the convoy and event flags in this block
are not read.

## Checks against the game

`verify.py` confirms the checksums, that no item has more uses than its maximum, that nobody has defeated
more enemies than they fought, and these values read from the game's screens:

- **File menu:** all three files' chapter and play time, and the tactician's name and gender.
- **Suspended battle:** its clock and chapter.
- **Status pages:** eight units in file 3, each with stats, Con, movement, battles, wins and losses.
- **Battle History:** both ranking entries in full: overall and five category grades, chapters, assets, time,
  tactician name and star count.
- **Sound Room:** 97%, with tracks 79 and 81 greyed.
- **Support Conversation:** 2%.
- **Options:** all thirteen settings, both values of each switch, by changing them in a throwaway copy of file 3.

Screenshots were taken from a copy of the save in mGBA 0.10.2, driven by `screens.py`.

## Not decoded

- **The rest of the suspended battle:** traps, convoy, turn action and event flags.
- **Event and treasure flags** are counted, but which event each bit stands for was not worked out.
- **Cursor positions and running rank values** in each file are named but not reported.
- **The link arena score table** still holds the game's starting entries. The bonus item list was not decoded.
- **Two bytes at `0x73B4`** are not identified.

## Reproducing

```sh
uv run tables.py --rom GAME.gba
uv run decode.py
uv run account.py
uv run render.py
uv run verify.py
```
