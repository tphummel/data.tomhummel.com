---
title: "Game Boy"
date: 2026-12-24T09:00:00-08:00
tags: ["games"]
---

Data decoded from my Game Boy save files.

<!--more-->

## FFTA

Final Fantasy Tactics Advance. [Open the full FFTA report](/ffta/) for every table behind this summary.

### The career

| | |
|---|---|
| Play time | 95:07:34 |
| In-game date | Madmoon 15 |
| Missions cleared | 191 |
| Battles fought (inferred) | 212 |
| Knockouts dealt | 889 |
| Gil | 1,582,070 |
| Clan level | 51 |
| Clan skill rewards | 60 of 63 |
| Units | 19 |
| Abilities mastered | 280 |
| Equipment held | 275 of 361 kinds |
| Mission item slots filled | 64 of 64 |
| Areas placed on the map | 30 of 30 |
| Areas freed | 4 |

| Unit | Knockouts | Abilities mastered | Yellow cards | Red cards |
|---|---|---|---|---|
| Marche | 252 | 46 | 3 | 0 |
| Galor | 155 | 44 | 3 | 3 |
| Gilbert | 132 | 32 | 7 | 1 |
| Liza | 132 | 33 | 4 | 0 |
| Benton | 114 | 46 | 6 | 2 |
| Montblanc | 104 | 32 | 1 | 1 |

A unit's knockout count stops at 255, so Marche was three short of the limit. Card counts stop at 9. All three counters are confirmed from the game's code.

The save also keeps traces of a last battle: Marche, Montblanc and Liza had taken 10 turns, Gilbert 8, and Galor and Benton 7.

The three clan rewards never received are Zanmato, Ribbon and Caligula: they need Smithing or Craft higher than the clan reached.

Running the game in an emulator confirmed the figures its screens show: all 19 units' names, jobs, cards, Move, Jump and Evade, the whole mission report, the clan skills and the laws in force. Knockouts were not among them.

Babus, the Runeseeker, has all six job abilities mastered: Explode, Stillness, Quarter, Demi, Counter and Weapon Def+.

### Picking it back up

All 24 story missions are done. Jagd Helje is in progress, 45 quests are on offer and 17 are waiting to return, and a battle against the Bloodthirsters is paused in the quicksave. The report explains [how to resume and what is left](/ffta/#resume).

### What is decoded

- **Clan:** name, level, experience, all eight skill levels and the rewards they earned.
- **Units:** job, secondary job, turns and grid position from battle, level, experience, judge points, stats, equipment, command sets, ability progress, knockouts, cards, Move, Jump and Evade.
- **Missions:** which of the 300 listed missions are cleared, plus 27 outside the count, such as the prologue's Snowball Fight.
- **Collections:** every inventory item, mission items, law cards and the monster bank.
- **World:** where each area sits on the map and which are freed, the laws in force, the quest list, and the date and play time.

### What is not yet decoded

More than four fifths of the non-zero bytes in the save are decoded. The [report lists every remaining byte](/ffta/#not-decoded) with what is known about it. Of the 590 left:

| Status | Bytes | What it means |
|---|---|---|
| Likely purpose | 170 | The game code or a community source hints at what it is for. |
| Unresolved | 380 | No confirmed meaning. |
| Working data | 40 | The game's own bookkeeping, not a record of play. |

The largest open items:

- **Unit records:** nine bytes that may mark job mastery, and a few single bytes.
- **Quest list:** three unknown bytes in each entry.
- **World map:** a few bytes in each area with no known meaning.
- **Event flags:** 158 set flags have no names. Some appear to be mission unlock conditions.

The file's quicksave is left out on purpose. The save holds no real-world dates that I've found.
