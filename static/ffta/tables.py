#!/usr/bin/env python3
"""Write data/tables.json: the names and stats decode.py looks up, taken from the ROM.

Usage: uv run tables.py --rom GAME.gba

Holds names and numbers only: no code, art, sound or story text.
"""
import argparse
import json
import struct
from pathlib import Path

import decode

HERE = Path(__file__).parent


def names(rom, table):
    """Entries of a table of name pointers, up to the first that is not a short name."""
    out = []
    for i in range(2000):
        pointer = struct.unpack_from("<I", rom.b, table + 4 * i)[0] - 0x08000000
        if not 0 <= pointer < len(rom.b) - 80:
            break
        name = rom.name(table, i)
        if len(name) > 20:
            break
        out.append(name)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", required=True)
    rom = decode.Rom(ap.parse_args().rom)
    jobs = [rom.job(j) for j in range(116)]
    # As many abilities per race as its jobs reach.
    last = {race: max(j["last"] for j in jobs if j["race"] == race) for race in decode.RACE_ABILITIES}
    tables = {
        "jobs": jobs,
        "abilities": {str(r): [rom.ability(r, i) for i in range(1, max(last[r], decode.ABILITY_COUNT.get(r, 0)) + 1)]
                      for r in decode.RACE_ABILITIES},
        "items": [rom.item(i) for i in range(1, 376)],
        "law_cards": [rom.law_card(i) for i in range(1, 177)],
        "law_sets": [rom.law_set(n) for n in range(7)],
        "law_partners": [rom.law_partner(i) for i in range(177)],
        "mission_list": list(rom.mission_list()),
        "missions": [""] + [rom.mission_name(m) for m in range(1, 406)],
        "clan_skills": [rom.clan_skill_name(i) for i in range(8)],
        "clan_rewards": [rom.clan_reward(i) for i in range(63)],
        "areas": [rom.area_name(i) for i in range(30)],
        "recruits": names(rom, decode.RECRUITS),
        "story_names": names(rom, decode.STORY_NAMES),
    }
    out = HERE / "data/tables.json"
    out.write_text(json.dumps(tables, separators=(",", ":")) + "\n")
    print(f"wrote {out}: {out.stat().st_size:,} bytes, {len(tables['recruits'])} recruit names, "
          f"{len(tables['story_names'])} story names")


if __name__ == "__main__":
    main()
