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

All 24 story missions are done. Jagd Helje is in progress, and a battle against the Bloodthirsters is paused in the quicksave. The report explains [how to resume and what is left](/ffta/#resume).

### What is decoded

- **Clan:** name, level, experience, all eight skill levels and the rewards they earned.
- **Units:** job, secondary job, turns and grid position from battle, level, experience, judge points, stats, equipment, command sets, ability progress, knockouts, cards, Move, Jump and Evade.
- **Missions:** which of the 300 listed missions are cleared, plus 27 outside the count, such as the prologue's Snowball Fight.
- **Collections:** every inventory item, mission items, law cards and the monster bank.
- **World:** where each area sits on the map and which are freed, the laws in force, the quest list, and the date and play time.

### What is not yet decoded

More than four fifths of the non-zero bytes in the save are decoded. The [report lists every remaining byte](/ffta/#not-decoded) with what is known about it. Of the 596 left:

| Status | Bytes | What it means |
|---|---|---|
| Likely purpose | 232 | The game code or a community source hints at what it is for. |
| Unresolved | 324 | No confirmed meaning. |
| Working data | 40 | The game's own bookkeeping, not a record of play. |

The largest open items:

- **Unit records:** nine bytes that may mark job mastery, and a few single bytes.
- **Quest list:** two unknown bytes and a fee status in each entry.
- **World map:** a few bytes in each area with no known meaning.
- **Event flags:** 158 set flags have no names. Some appear to be mission unlock conditions.

The file's quicksave is left out on purpose. The save holds no real-world dates that I've found.

## Castlevania: Circle of the Moon

[Open the full Circle of the Moon report](/castlevania/circle-of-the-moon/), with the explored maps, stats, equipment, cards, items and uncollected pickups.

| File | Mode | Play time | Level | Squares mapped | Max ups | DSS cards | Bosses |
|---|---|---|---|---|---|---|---|
| TOM | Vampire Killer | 26:45:57 | 99 | 980 | 111 of 115 | 14 of 20 | 9 of 10 |
| TOMHUM | Magician | 7:22:32 | 32 | 595 | 55 of 115 | 20 of 20 | 5 of 10 |

TOM has mapped all 980 squares. The one boss flag TOM's file lacks is Dracula's final form, and four max ups are still uncollected. See [what is left for each file](/castlevania/circle-of-the-moon/#what-is-left-for-100).

## Castlevania: Harmony of Dissonance

[Open the full Harmony of Dissonance report](/castlevania/harmony-of-dissonance/), with both castle maps, the bestiary, items and uncollected pickups.

| | |
|---|---|
| Play time | 11:44:51 |
| Level | 50 |
| Completion | 200.0% |
| Bosses | 18 of 18 |
| Furniture placed | 31 of 31 |
| Relics | 12 of 12 |
| Enemies defeated | 99 of 100 |
| Kinds of equipment held | 79 of 128 |

The bestiary is one short: the Rare Ghost. Both castles are fully mapped. The report has the [Boss Rush records](/castlevania/harmony-of-dissonance/#boss-rush-records), with full clears in 6:13.76 on Easy and 11:13.28 on Normal, and [what is left to collect](/castlevania/harmony-of-dissonance/#what-is-left-for-100).

## Castlevania: Aria of Sorrow

[Open the full Aria of Sorrow report](/castlevania/aria-of-sorrow/), with the castle map, bestiary, souls, items and uncollected pickups.

| File | Mode | Play time | Level | Map | Soul kinds | Gold |
|---|---|---|---|---|---|---|
| TOM | Hard | 23:09:31 | 62 | 100.0% | 119 of 120 | 257,341 |

The one soul TOM's file lacks is the Hippogryph ability, still waiting on the Top Floor. The bestiary has 112 of 113: only Chaos, the final boss, is unrecorded. The best Boss Rush time is 5:42.76, and the report lists [what is left to collect](/castlevania/aria-of-sorrow/#what-is-left-for-100).
