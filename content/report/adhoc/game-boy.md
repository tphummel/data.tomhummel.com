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
| Knockouts dealt | 889 |
| Gil | 1,582,070 |
| Clan level | 51 |
| Units | 19 |
| Abilities mastered | 280 |
| Equipment held | 275 of 361 kinds |
| Mission item slots filled | 64 of 64 |
| Areas placed on the map | 30 of 30 |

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

Babus, the Runeseeker, has all six job abilities mastered: Explode, Stillness, Quarter, Demi, Counter and Weapon Def+.

### What is decoded

- **Clan:** name, level, experience and all eight skill levels.
- **Units:** job, secondary job, turns and grid position from battle, level, experience, judge points, stats, equipment, command sets, ability progress, knockouts and cards.
- **Missions:** which of the 300 listed missions are cleared, plus 27 outside the count, such as the prologue's Snowball Fight.
- **Collections:** every inventory item, mission items, law cards and the monster bank.
- **World:** where each area sits on the map, the quest list, and the date and play time.

### What is not yet decoded

About four fifths of the non-zero bytes in the save are accounted for. The [report lists every remaining byte](/ffta/#not-decoded).

- **Event flags:** only the mission flags are read. The rest may record story progress, unlocks or treasures.
- **Unit records:** more per-unit data, mostly filled in for the six units I played most.
- **Special knockouts:** a second counter includes some knockouts, but I don't know which kind of target it counts.
- **World map:** each area record has a flag of unknown meaning.
- **Quest list:** several bytes in each entry.
- **Other regions:** a number of stretches with no known purpose.

The file's quicksave is left out on purpose. The save holds no real-world dates that I've found.
