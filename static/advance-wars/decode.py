#!/usr/bin/env python3
"""Decode an Advance Wars (USA) cartridge save into data/save.json.

Usage: uv run decode.py [SAVE.sav]
"""
import hashlib, json, struct, sys
from pathlib import Path

HERE = Path(__file__).parent
SECTOR, COUNT = 0x1000, 16
PROFILE, FIELD, CAMPAIGN_BLOCK, WARROOM_BLOCK, VS_BLOCK = 0, 1, 2, 3, 4
BLOCK_NAMES = {0: "Profile", 1: "Field Training battle", 2: "Campaign battle", 3: "War Room battle", 4: "Vs. battle"}
PROFILE_SIZE, BATTLE_SIZE = 0x518, 0xF38
FIRST_WAR_MAP, FIRST_LESSON, FIRST_MISSION, MISSIONS = 96, 116, 130, 34
WAR_MAPS, LESSONS = 20, 14
RANKS = "EDCBAS"                       # rank codes 0-5
CAMPAIGN_OFFICERS = ["Andy", "Max", "Sami"]
# rank: one level per 20 points, 96 levels, shown as 97 - level; six metals for each of sixteen animals
METALS = ["Gray", "Opal", "Jade", "Ebon", "Rose", "Gold"]
ANIMALS = ["Rat", "Hen", "Hare", "Cat", "Dog", "Ape", "Ram", "Topi", "Steed", "Wolf", "Bull", "Puma", "Bear",
           "Tiger", "Lion", "Dragon"]
# five bit arrays at 0x4F4: (offset, bytes)
FLAGS = {"case": (0, 3), "map": (3, 23), "officer": (0x1A, 3), "other": (0x1D, 4), "mode": (0x21, 3)}
WEATHER = ["Clear", "Snow", "Rain"]
ANIMATIONS = ["Off", "Type A", "Type B", "Type C"]
PLAYERS = {1: "player", 2: "computer"}
OFFICER_ORDER = [1, 4, 2, 3, 5, 6, 9, 7, 8, 0, 11]

u16 = lambda b, at: struct.unpack_from("<H", b, at)[0]
u32 = lambda b, at: struct.unpack_from("<I", b, at)[0]


def sector(data, n):
    """One flash sector, or None when it carries no header."""
    b = bytearray(data[n * SECTOR:(n + 1) * SECTOR])
    if b[:4] != b"wars":
        return None
    stored, inverse = b[6], b[7]
    b[6], b[7] = 0, 0xFF
    ok = sum(b) & 0xFF == stored and stored ^ inverse == 0xFF and b[4] ^ b[0xFFF] == 0xFF and b[5] == 9
    length = min(u16(b, 0x50), 0xFEF - 0x52)
    return {"sector": n, "ok": ok, "sequence": u32(b, 8), "chunk": b[0xC] >> 4, "block": b[0xD], "length": length,
            "data": bytes(b[0x52:0x52 + length]), "directory": bytes(b[0xFEF:0xFFF])}


def container(data):
    """(all sectors, {block id: sector} of the current copies)."""
    found = [s for s in (sector(data, n) for n in range(COUNT)) if s]
    good = [s for s in found if s["ok"] and s["chunk"] == 0]
    assert good, "no Advance Wars sectors"
    newest = max(good, key=lambda s: s["sequence"])
    by_sector = {s["sector"]: s for s in good}
    live = {block: by_sector[n] for n, block in enumerate(newest["directory"]) if block != 0xFF and n in by_sector}
    return found, live


def rank(points):
    level = min(points // 20 + 1, 96)
    animal = (level - 1) // 6
    return {"number": 97 - level, "title": f"{METALS[(level - 1) % 6]} {ANIMALS[animal]}", "insignia": ANIMALS[:animal],
            "points_to_next": None if level == 96 else level * 20 - points}


def unlocks(b, tables):
    """What is owned, on sale or locked, from the flag bits and the ROM's shop table."""
    flags = b[0x4F4:0x518]
    stage = b[0x33D]

    def bit(array, n):
        start, length = FLAGS[array]
        return n // 8 < length and bool(flags[start + n // 8] >> (n % 8) & 1)

    def met(rule):
        officer = lambda n: bit("officer", n)
        later = stage > 2
        if rule.startswith("case "):
            return bit("case", int(rule[5:]))
        return {"nell": officer(11) and stage > 3, "grit": later and bit("mode", 1), "kanbei": later,
                "sonja": later and bit("mode", 3), "eagle": later and bit("mode", 5),
                "drake": later and bit("mode", 4), "sturm": all(officer(n) for n in range(5, 10)),
                "open a": True, "open b": True, "open case": True, "advance": later}[rule]

    items, offered = [], {}
    for item in tables["shop"]:
        state = "owned" if bit(item["array"], item["id"]) else "locked" if not met(item["condition"]) else "on sale"
        if state == "on sale" and item["array"] == "map":
            offered[item["condition"]] = offered.get(item["condition"], 0) + 1
            if offered[item["condition"]] > 2:      # the shop lists two unbought maps from each group
                state = "queued"
        items.append({"name": item["name"], "price": item["price"], "kind": item["array"], "state": state})
    officers = [{"name": tables["officers"][str(n)], "unlocked": bit("officer", n)} for n in OFFICER_ORDER]
    owned = [m for m in tables["maps"] if int(m) < FIRST_WAR_MAP and bit("map", int(m))]
    return {"officers": officers, "shop": items, "stage": stage, "versus_maps_open": len(owned)}


def log_entry(word):
    return {"mission": word & 0xFF, "days": word >> 8 & 0xFFF, "score": word >> 20}


def profile(b, tables):
    officers, maps = tables["officers"], tables["maps"]
    war = []
    for m in range(WAR_MAPS):
        rows = []
        for place in range(5):
            at = m * 40 + place * 8
            if u32(b, at + 4):
                rows.append({"officer": officers[str(u16(b, at))], "days": u16(b, at + 2), "points": u32(b, at + 4)})
        war.append({"map": maps[str(FIRST_WAR_MAP + m)]["name"], "records": rows})
    mission_name = lambda n: maps[str(FIRST_MISSION + n)]["name"]
    log = [log_entry(u32(b, 0x344 + 4 * i)) for i in range(MISSIONS)]
    end = next((i for i, e in enumerate(log) if not e["days"]), len(log))
    named = lambda e: dict(e, name=mission_name(e["mission"])) if e["mission"] < MISSIONS else None
    ranks = {}
    for label, base in (("normal", 0x3D0), ("advance", 0x458)):
        rows = []
        for m in range(MISSIONS):
            cells = struct.unpack_from("<3b", b, base + 4 * m)
            rows.append({"mission": m, "name": mission_name(m),
                         "ranks": {o: RANKS[c] for o, c in zip(CAMPAIGN_OFFICERS, cells) if 0 <= c < 6}})
        ranks[label] = rows
    lessons = [{"name": maps[str(FIRST_LESSON + i)]["name"], "rank": RANKS[c] if c < 6 else None}
               for i, c in enumerate(b[0x4E4:0x4E4 + LESSONS])]
    current = b[0x340]
    return {"name": b[0x320:0x330].split(b"\0")[0].decode("latin1"), "coins": u32(b, 0x330),
            "rank_points": u32(b, 0x334), "rank": rank(u32(b, 0x334)), "unlocks": unlocks(b, tables), "campaign_score": u16(b, 0x3CC),
            "advance_score": u16(b, 0x3CE),
            "campaign": {"mission": current, "mission_name": mission_name(current) if current < MISSIONS else None,
                         "advance": bool(b[0x341]), "log": [named(e) for e in log[:end]],
                         "leftover_log": [named(e) for e in log[end + 1:] if e["days"] and e["mission"] < MISSIONS]},
            "ranks": ranks, "war_room": war, "training": lessons}


def battle(b, tables):
    mode, map_id = b[0x21D], b[0x21E]
    info = tables["maps"][str(map_id)]
    width, height = info["width"], info["height"]
    terrain = bytearray.fromhex(info["terrain"])
    tiles = bytes.fromhex(tables["tiles"])
    changed = 0
    for at in range(0xDB8, 0xF28, 4):
        x, y, tile = b[at], b[at + 1], u16(b, at + 2)
        if tile == 0xFFFF:
            break
        terrain[y * width + x] = tiles[tile]
        changed += 1
    armies = []
    for a in range(1, 5):
        base = 0x14 + 0x68 * a
        units = []
        for slot in range(51):
            at = 0x264 + (a - 1) * 612 + slot * 12
            kind = tables["units"].get(str(b[at]))
            if not kind:
                continue
            health, gas = u16(b, at + 4), u16(b, at + 6)
            state = b[at + 1]
            units.append({"slot": slot, "type": kind["name"], "x": b[at + 2], "y": b[at + 3],
                          "hp": ((health & 0x7F) + 9) // 10, "capture": health >> 11, "ammo": health >> 7 & 0xF, "max_ammo": kind["ammo"],
                          "moved": bool(state & 1), "aboard": bool(state & 8), "slot": slot, "cargo_ids": [n for n in b[at + 7:at + 9] if n],
                          "submerged": bool(state & 32), "fuel": gas & 0x7F, "max_fuel": kind["fuel"], "cost": kind["cost"]})
        owned = sum(1 for t in terrain if t >> 5 == a)
        if not units and not owned:
            continue
        # a passenger is named by (army - 1) * 64 + slot, and keeps the cell it boarded on
        by_id = {(a - 1) * 64 + u["slot"]: u for u in units}
        for u in units:
            u["cargo"] = []
        for u in units:
            for n in u.pop("cargo_ids"):
                if n in by_id and by_id[n]["aboard"]:
                    u["cargo"].append(by_id[n]["type"])
                    by_id[n]["carrier"] = {"type": u["type"], "slot": u["slot"]}
        deployed = [{"type": v["name"], "cost": v["cost"], "deployed": b[base + 0x36 + int(k)], "lost": b[base + 0x4F + int(k)],
                     "alive": sum(u["type"] == v["name"] for u in units)} for k, v in tables["units"].items()
                    if b[base + 0x36 + int(k)]]
        armies.append({"power": u16(b, base + 0x20), "power_uses": b[base + 0x25], "deployment": deployed,
                       "player": PLAYERS.get(b[0x254 + a], "?"), "team": "ABCD"[b[0x25E + a] & 3],
                       "team_in_record": "ABCD"[b[base + 0x26] & 3],
                       "army": a, "officer": tables["officers"][str(b[0x259 + a])], "funds": u32(b, base),
                       "total_income": u32(b, base + 4), "income": u32(b, base + 8), "properties": b[base + 0x10],
                       "owned_on_map": owned, "units": units,
                       "value": sum(u["cost"] * u["hp"] // 10 for u in units)})
    return {"mode": mode, "map_id": map_id, "map": info["name"], "day": u16(b, 0), "width": width, "height": height,
            "neutral": b[0x24], "funds_per_property": u32(b, 0x244), "changed_cells": changed,
            "turn": u16(b, 2), "cursor": [u16(b, 4), u16(b, 6)],
            "rules": {"fog": bool(b[0x229]), "weather": WEATHER[b[0x248]], "random_weather": b[0x249] == 1,
                      "turn_limit": b[0x24C], "capture_limit": b[0x24D], "co_power": bool(b[0x223]),
                      "animations": ANIMATIONS[b[0x225]]},
            "terrain": bytes(terrain).hex(), "armies": armies}


def known_map(b, tables):
    """False for a battle on a designed map, whose terrain is not in the ROM."""
    return str(b[0x21E]) in tables["maps"]


def history(sectors, live, tables):
    """Older copies of each block that are still on the flash."""
    current = {s["sector"] for s in live.values()}
    out = []
    for s in sorted(sectors, key=lambda s: s["sequence"]):
        if s["sector"] in current or not s["ok"] or s["chunk"]:
            continue
        row = {"sequence": s["sequence"], "sector": s["sector"], "block": s["block"], "name": BLOCK_NAMES.get(s["block"], "?")}
        if s["block"] == PROFILE and s["length"] == PROFILE_SIZE:
            p = profile(s["data"], tables)
            row.update(coins=p["coins"], rank_points=p["rank_points"], mission=p["campaign"]["mission_name"],
                       war_records=sum(len(m["records"]) for m in p["war_room"]),
                       bytes_changed=sum(a != b for a, b in zip(s["data"], live[PROFILE]["data"])))
        elif s["length"] == BATTLE_SIZE and known_map(s["data"], tables):
            g = battle(s["data"], tables)
            row.update(map=g["map"], day=g["day"], battle=g)
        out.append(row)
    return out


def decode(data, tables, source):
    assert len(data) == SECTOR * COUNT, "wrong size"
    sectors, live = container(data)
    assert PROFILE in live and live[PROFILE]["length"] == PROFILE_SIZE, "no profile"
    battles = {}
    for block in (CAMPAIGN_BLOCK, WARROOM_BLOCK, VS_BLOCK):
        if block in live and live[block]["length"] == BATTLE_SIZE and known_map(live[block]["data"], tables):
            battles[BLOCK_NAMES[block]] = battle(live[block]["data"], tables)
    return {"source": source, "sha256": hashlib.sha256(data).hexdigest(),
            "writes": max(s["sequence"] for s in sectors),
            "sectors": [{"sector": s["sector"], "checksum_ok": s["ok"], "sequence": s["sequence"],
                         "block": BLOCK_NAMES.get(s["block"], "?"),
                         "current": any(s["sector"] == v["sector"] for v in live.values())} for s in sectors],
            "profile": profile(live[PROFILE]["data"], tables), "battles": battles,
            "skipped_battles": [BLOCK_NAMES[k] for k in (CAMPAIGN_BLOCK, WARROOM_BLOCK, VS_BLOCK)
                                if k in live and BLOCK_NAMES[k] not in battles],
            "history": history(sectors, live, tables)}


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/advance-wars.sav"
    tables = json.loads((HERE / "data/tables.json").read_text())
    save = decode(path.read_bytes(), tables, path.name)
    (HERE / "data/save.json").write_text(json.dumps(save, indent=1) + "\n")
    print("wrote data/save.json")


if __name__ == "__main__":
    main()
