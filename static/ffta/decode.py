#!/usr/bin/env python3
"""Decode a Final Fantasy Tactics Advance .sav into JSON.

Usage: uv run decode.py SAVE.sav [--rom GAME.gba] [--out data/save.json]

Names, item stats and ability tables come from data/tables.json, or straight from
the ROM (US release) with --rom. tables.py builds the JSON file from the ROM.
See METHODOLOGY.md for sources and confidence levels.
"""
import argparse
import json
import struct
import zlib
from collections import Counter
from pathlib import Path

ABILITY_COUNT = {1: 140, 2: 76, 3: 94, 4: 84, 5: 87}
MONTHS = {1: "Kingmoon", 2: "Madmoon", 3: "Sagemoon", 4: "Huntmoon", 5: "Bardmoon"}
GEAR_SLOTS = 5
RACES = {1: "Hume", 2: "Bangaa", 3: "Nu Mou", 4: "Viera", 5: "Moogle"}
# Race ability tables; ability index 1 is the first 8-byte entry at each offset.
RACE_ABILITIES = {1: 0x51BB6C, 2: 0x51BFDC, 3: 0x51C244, 4: 0x51C53C, 5: 0x51C7E4,
                  20: 0x51CF4C}  # 20 is the Runeseeker (Babus)
JOBS, ITEMS = 0x521A14, 0x51D1A0
NAMES, ABILITY_NAMES, MISSION_NAMES, RECRUITS = 0x526680, 0x5567F0, 0x55A64C, 0x5680DC
TEACHING = 0x520080  # 20-byte groups: count, pad, then (job, ability index) pairs
CLAN_SKILLS = 98     # ability-name ids 98..105
MISSION_LIST = 0x529EE4  # u16 mission ids ending 0xFFFF; the game counts these
LAWS = 85                # card ids 1..85 are law cards, 86..170 their antilaws
FLAGS = 0x1F70           # event flag bits; mission N is cleared if bit N+0x2FF is set
AREA_NAMES = 718     # item-name ids 718..747
ABILITY_KINDS = {1: "Action", 2: "Reaction", 3: "Support", 5: "Combo"}
ITEM_TYPES = ["None", "Sword", "Blade", "Saber", "Knight Sword", "Great Sword", "Broad Sword",
              "Knife", "Rapier", "Katana", "Staff", "Rod", "Mace", "Bow", "Great Bow", "Spear",
              "Instrument", "Knuckles", "Soul", "Gun", "Shield", "Helmet", "Ribbon", "Hat", "Armor",
              "Clothing", "Robe", "Shoes", "Armlets", "Accessory", "Consumable"]
STORY_NAMES = 0x5516D0  # name pointers for story characters
LAW_SETS = 0x528E1C     # 7 sets of 20 law card ids
LAW_RECORDS = 0x528F34  # 16 bytes per law; +1 is the law recommended alongside it
ROYAL_VALLEY = 26       # the mission the game counts by a separate rule
STATS = ["HP", "Max HP", "MP", "Max MP", "W.Atk", "W.Def", "M.Pow", "M.Res"]
PENS = ("Goblin|Red Cap|Jelly|Ice Flan|Cream|Bomb|Grenade|Icedrake|Firewyrm|Thundrake|Lamia|"
        "Lilith|Antlion|Jawbreaker|Red Panther|Coeurl|Malboro|Big Malboro|Floateye|Ahriman").split("|")

# Data Crystal RAM map, mission item IDs 0x01..0x7F in order.
MISSION_ITEMS = """Magic Trophy|Fight Trophy|Sport Trophy|Elda's Cup|Ogma's Seal|Gold Vessel|
Magic Medal|Ancient Medal|Coast Medal|Guard Medal|Friend Pin|Master Brave|Badge|Rainbowite|
Delta Fang|Cat's Tears|Dame's Blush|Thunderstone|Stormstone|Esteroth|Ahriman Eye|Wyrmstone|
Topaz Armring|Zodiac Ore|Silvril|Materite|Leestone|Adamantite|Spiritstone|Amber|Adaman Alloy|
Mysidia Alloy|Crusite Alloy|Lodestone|Black Thread|White Thread|Chocobo Skin|Magic Cloth|
Magic Cotton|Blood Shawl|Ahriman Wing|Fairy Wing|Bomb Shell|Panther Hide|Tiger Hide|Jerky|
Gysahl Greens|Chocobo Egg|Goldcap|Life Water|Eldagusto|Cyril Ice|Choco Bread|Choco Gratin|
Kiddy Bread|Grownup Bread|Malboro Wine|Gedegg Soup|Ancient Text|Magic Vellum|Justice Badge|
Friend Badge|Runba's Tale|The Hero Gaol|Edaroya Tome|Homework|Encyclopedia|Dictionary|
Monster Guide|Secret Books|Sketchbook|Stuffed Bear|Rat Tail|Rabbit Tail|Danbukwood|Moonwood|
Stradivari|Clock Post|Fountain Pen|Earplugs|Crystal|Old Statue|Neighbor Pin|Trichord|
Rusty Sword|Broken Sword|Bent Sword|Rusty Spear|Fire Sigil|Water Sigil|Wind Sigil|Earth Sigil|
Mind Ceffyl|Body Ceffyl|Feather Badge|Insignia|Ally Finder|Ally Finder2|Tranquil Box|
Loaded Dice|Snake Shield|Stasis Rope|Mythril Pick|Caravan Musk|Love Potion|Tonberry Lamp|
Stilpool Scroll|Flower Vase|Dragon Bone|Animal Bone|Skull|Helje Key|Clock Gear|Gun Gear|
Sprinkler|Silk Bloom|Moon Bloom|Telaq Flower|Blue Rose|White Flowers|Blood Apple|Magic Fruit|
Power Fruit|Vermillion|Stolen Gil|Ancient Bills|Ancient Coins""".replace("\n", "").split("|")


def text(raw):
    punct = {0x9F: " ", 0xE4: ".", 0xEA: "?", 0xEB: "!", 0xEC: ",", 0xEE: ":", 0xF1: "/", 0xF3: "'",
             0xF4: "'", 0xF7: "(", 0xF8: ")", 0xFD: "+", 0xFE: "-"}
    wide = {1: "=", 2: "<", 3: ">", 7: "%", 8: "&", 9: "*"}
    out, i = "", 0
    while i < len(raw) and raw[i]:
        c, i = raw[i], i + 1
        if c == 0x40:  # control: 73 space, 3E space plus argument, 3C argument only
            code, i = raw[i], i + 1
            out += " " if code in (0x73, 0x3E) else ""
            i += code in (0x3C, 0x3E)
            continue
        if c == 0x81:
            out, i = out + wide.get(raw[i], "?"), i + 1
            continue
        if c == 0x80:
            c, i = raw[i], i + 1
        out += (chr(65 + c - 0xB0) if 0xB0 <= c <= 0xC9 else
                chr(97 + c - 0xCA) if 0xCA <= c <= 0xE3 else
                chr(48 + c - 0xA6) if 0xA6 <= c <= 0xAF else punct.get(c, "?"))
    return out


def u16(b, o):
    return struct.unpack_from("<H", b, o)[0]


def slots(data):
    for sector in range(len(data) // 0x1000):
        head = data[sector * 0x1000:][:0x1000]
        if head[:7] != b"FFTEX00":
            continue
        chain = list(head[0x12:0x16])
        buf = bytearray(b"".join(data[s * 0x1000:][:0x1000] for s in chain))
        stored = struct.unpack_from("<I", buf, 0x0C)[0]
        check = bytearray(buf)
        check[0x0C:0x10] = bytes(4)
        check[0x12:0x17] = bytes(5)
        # Quicksaves (type 2) checksum a longer block than ordinary saves.
        length = 0x3CA8 if head[0x10] > 1 else 0x2FC4
        yield {"sector": sector, "chain": chain, "slot_byte": head[0x10],
               "counter": struct.unpack_from("<I", head, 8)[0],
               "crc_ok": zlib.crc32(check[:length]) == stored, "buf": bytes(buf)}


class Rom:
    def __init__(self, path):
        self.b = Path(path).read_bytes()
        if self.b[0xA0:0xAB] != b"FFTA_USVER.":
            raise SystemExit("ROM table offsets are only known for the US release")

    def name(self, table, index):
        p = struct.unpack_from("<I", self.b, table + 4 * index)[0] - 0x08000000
        raw = self.b[p:p + 80]
        if raw[0] == 1:  # single-byte strings store each glyph plus one
            raw = bytes((c - 1) & 255 for c in raw[1:raw.index(0, 1)])
        return text(raw + b"\0")

    def job(self, job):
        rec = self.b[JOBS + 52 * job:][:52]
        return {"name": self.name(NAMES, u16(rec, 0)), "race": rec[4], "set": rec[16],
                "first": rec[46], "last": rec[47], "move": rec[40], "evade": rec[42]}

    def clan_skill_name(self, i):
        return self.name(ABILITY_NAMES, CLAN_SKILLS + i)

    def area_name(self, i):
        return self.name(NAMES, AREA_NAMES + i)

    def mission_name(self, mission):
        return self.name(MISSION_NAMES, mission)

    def recruit_name(self, i):
        return self.name(RECRUITS, i)

    def story_name(self, i):
        return self.name(STORY_NAMES, i)

    def clan_reward(self, i):
        """One of the 63 skill rewards: the item id and the eight levels it needs."""
        entry = self.b[REWARDS + 12 * i:][:12]
        return struct.unpack_from("<H", entry, 1)[0], list(entry[4:])

    def law_set(self, n):
        return [u16(self.b, LAW_SETS + 40 * n + 2 * i) for i in range(20)]

    def law_partner(self, card):
        return self.b[LAW_RECORDS + 16 * card + 1]

    def ability(self, race, index):
        rec = self.b[RACE_ABILITIES[race] + 8 * (index - 1):][:8]
        return {"name": self.name(ABILITY_NAMES, u16(rec, 0)),
                "kind": ABILITY_KINDS.get(rec[6], "?"), "cost": rec[7] * 10}

    def item(self, item):
        rec = self.b[ITEMS + 32 * (item - 1):][:32]
        kind = ITEM_TYPES[rec[8]] if rec[8] < len(ITEM_TYPES) else "Other"
        signed = lambda o: rec[o] - 256 if rec[o] > 127 else rec[o]
        group = rec[29] if kind != "Consumable" else 0
        teaches = []
        if group:
            table = self.b[TEACHING + 20 * group:][:20]
            for n in range(min(table[0], 9)):
                job, index = table[2 + 2 * n], table[3 + 2 * n]
                if job < 116 and (info := self.job(job))["race"] in RACES:
                    teaches.append({"job": info["name"], "race": RACES[info["race"]],
                                    "ability": self.ability(info["race"], index)["name"]})
        return {"name": self.name(NAMES, u16(rec, 0)), "type": kind,
                "buy": u16(rec, 4), "sell": u16(rec, 6),
                **{k: signed(0x10 + i) for i, k in enumerate(
                    ["attack", "defense", "power", "resistance", "speed", "evade", "move", "jump"])},
                "teaches": teaches}

    def law_card(self, card):
        """Name of a law card, using the same id arithmetic as the game."""
        name = self.name(NAMES, card + (625 if card <= LAWS else 540))
        antilaw = LAWS < card <= 2 * LAWS
        return {"id": card, "kind": "Antilaw" if card > LAWS else "Law",
                "name": f"Anti: {name}" if antilaw else name}

    def mission_list(self):
        o = MISSION_LIST
        while (mission := u16(self.b, o)) != 0xFFFF:
            yield mission
            o += 2

    def reward(self, value):
        if not value:
            return None
        return self.item(value)["name"] if value <= 375 else MISSION_ITEMS[value - 376]


class Tables(Rom):
    """The same lookups, read from the JSON file that tables.py writes."""

    def __init__(self, path):
        self.t = json.loads(Path(path).read_text())

    def job(self, job):
        return self.t["jobs"][job]

    def ability(self, race, index):
        return self.t["abilities"][str(race)][index - 1]

    def item(self, item):
        return self.t["items"][item - 1]

    def law_card(self, card):
        return self.t["law_cards"][card - 1]

    def mission_list(self):
        return self.t["mission_list"]

    def clan_skill_name(self, i):
        return self.t["clan_skills"][i]

    def area_name(self, i):
        return self.t["areas"][i]

    def mission_name(self, mission):
        return self.t["missions"][mission]

    def recruit_name(self, i):
        return self.t["recruits"][i]

    def story_name(self, i):
        return self.t["story_names"][i]

    def clan_reward(self, i):
        return self.t["clan_rewards"][i]

    def law_set(self, n):
        return self.t["law_sets"][n]

    def law_partner(self, card):
        return self.t["law_partners"][card]


def unit(b, index, rom):
    u = b[0x80 + index * 0x108:][:0x108]
    if not u[9]:
        return None
    name_id, identity, race = u16(u, 0), u[4], u[6]
    # Byte 0x106 says where the name comes from, as the game's own code does.
    if u[0x106] == 2:
        name = text(b[0x1F1C:0x1F30])
    else:
        name = rom.story_name(name_id) if u[0x106] == 1 else rom.recruit_name(name_id)
    job = rom.job(u[7])
    jobs, set_names = [], {}
    # Story-only races have a single job, which the unit is already in.
    for j in (range(2, 44) if race in RACES else [u[7]]):
        info = rom.job(j)
        if info["race"] != race:
            continue
        set_names.setdefault(info["set"], info["name"])
        skills = []
        for i in range(info["first"], info["last"] + 1):
            a = rom.ability(race, i)
            if a["kind"] == "?":
                continue
            raw = u[0x40 + i]
            skills.append({**a, "index": i, "mastered": bool(raw & 128), "ap": (raw & 127) * 10})
        jobs.append({"job": info["name"], "abilities": skills})
    equipped = [u16(u, 0x2A + 2 * n) for n in range(GEAR_SLOTS)]
    slot = lambda o: rom.ability(race, u[o])["name"] if u[o] and race in RACE_ABILITIES else "-"
    return {
        "slot": index + 1, "name": name, "name_id": name_id, "identity": identity,
        "race": RACES.get(race, "Unique"), "job": job["name"],
        "level": u[9], "exp": u[10], "judge_points": u[0xD6],
        "stats": {n: u16(u, 0x18 + 2 * i) for i, n in enumerate(STATS)}, "speed": u16(u, 0xD2),
        "equipment": [rom.item(i)["name"] for i in equipped if i],
        # Move and Evade are the job's value plus gear; Jump is stored whole.
        "move": job["move"] + sum(rom.item(i)["move"] for i in equipped if i),
        "evade": job["evade"] + sum(rom.item(i)["evade"] for i in equipped if i),
        "jump": u[0xFE],
        "elements": {e: AFFINITY.get(u[0x0D + i], f"value {u[0x0D + i]}") for i, e in enumerate(ELEMENTS)},
        "command_sets": [set_names.get(u[o], f"set #{u[o]}") for o in (0x35, 0x36) if u[o] > 1],
        "reaction": slot(0x3A), "support": slot(0x3B), "combo": slot(0x3C),
        # Battle history. Knockouts stop counting at 255.
        "knockouts": u[0xF1], "knockouts_special": u[0xF2],
        "red_cards": u[0x102], "yellow_cards": u[0x103],
        "secondary_job": rom.job(u[8])["name"] if u[8] else None,
        # The mission a unit has been sent away on.
        "dispatched_on": rom.mission_name(u16(u, 0x16)) if u16(u, 0x16) else None,
        # Left over from battle: turns taken, and the grid tile last recorded.
        "turns": u[0x101], "tile": [u[0xF6], u[0xF7]], "facing": u[0xF8],
        "jobs": jobs, "raw_record": u.hex(),
    }


# Elemental affinities: eight bytes from 0x0D, matching the job's packed values in the ROM.
# The order of Air, Earth and Water is the usual one for the series and was not confirmed.
ELEMENTS = ["Fire", "Air", "Earth", "Water", "Ice", "Lightning", "Holy", "Dark"]
AFFINITY = {0: "weak", 1: "normal", 2: "half", 3: "absorbs", 4: "immune"}

# Byte 2 of a quest entry, worked out by watching it in the emulator.
QUEST_STATUS = {0x08: "on offer", 0x04: "on offer, seen", 0x0C: "waiting to return", 0x00: "accepted"}


def quests(buf, rom):
    """The clan's quest list: 16-byte records from 0x21C8 up to 0x25C8."""
    out = []
    for o in range(0x21C8, 0x25C8, 16):
        rec = buf[o:o + 16]
        quest = u16(rec, 0) & 0x1FF
        name = rom.mission_name(quest) if 0 < quest < 406 else ""
        if not name or name == "dummy":
            continue
        out.append({"id": quest, "name": name,
                    "reward_items": [rom.reward(u16(rec, x)) for x in (8, 10) if u16(rec, x)],
                    "status": QUEST_STATUS.get(rec[2], f"unknown 0x{rec[2]:02X}"),
                    # Days, battles or enemies, depending on the mission; what remains once accepted.
                    "clear_count": rec[1] >> 2,
                    "days_left": None if rec[3] == 0xFF else rec[3],
                    "law_cards": [rom.law_card(u16(rec, x))["name"] for x in (12, 14) if u16(rec, x)],
                    "raw": rec.hex(" ")})
    return out


def world_map(buf, rom):
    """30 records of 12 bytes: flag at +0 (3 = freed), map position (1..30) at +2."""
    out = []
    for i in range(30):
        rec = buf[0x2CC1 + 12 * i:][:12]
        out.append({"area": rom.area_name(i), "position": rec[2], "flag": rec[0],
                    "freed": rec[0] == 3,
                    "raw": rec.hex(" ")})
    return out


def flag(buf, n):
    return bool(buf[FLAGS + (n >> 3)] >> (n & 7) & 1)


def ordinary_save(data):
    """The newest normal save. Quicksaves (type 2) are deliberately ignored."""
    return max((c for c in slots(data) if c["slot_byte"] <= 1), key=lambda c: c["counter"])


def missions(buf, rom):
    """Cleared state of every mission the game counts, plus one it counts separately."""
    # Royal Valley has its own rule: flag 0x36, or mission 0x17F on the quest list.
    extra = flag(buf, 0x36) or any(q["id"] == 0x17F for q in quests(buf, rom))
    listed = [{"id": m, "name": rom.mission_name(m),
               "cleared": flag(buf, m + 0x2FF) or (m == ROYAL_VALLEY and extra)}
              for m in rom.mission_list()]
    # The same flag rule also covers missions the game leaves out of its count.
    counted = {m["id"] for m in listed}
    others = [{"id": m, "name": rom.mission_name(m)}
              for m in range(1, 406) if m not in counted and flag(buf, m + 0x2FF)]
    return {"listed": listed,
            "uncounted": [m for m in others if m["name"] not in ("", "-", "dummy")],
            "count": sum(m["cleared"] for m in listed)}


REWARDS = 0x528256  # 63 entries of 12 bytes: index, item id, type, 8 skill levels needed


def clan_rewards(buf, rom):
    """Items the clan receives on reaching skill levels, and which have been given."""
    mask = int.from_bytes(buf[0x2C08:0x2C10], "little")
    levels = [buf[0x21B6 + 2 * i] for i in range(8)]
    out = []
    for i in range(63):
        item, wanted = rom.clan_reward(i)
        need = {rom.clan_skill_name(k): v for k, v in enumerate(wanted) if v}
        out.append({"item": rom.item(item)["name"], "needs": need,
                    "qualified": all(a >= b for a, b in zip(levels, wanted)),
                    "received": bool(mask >> i & 1)})
    return out


def laws_in_force(buf, rom):
    """Seven laws from the current set, starting at the day; three have a partner."""
    law_set, day = buf[0x1F6A], buf[0x1F6B]
    cards = rom.law_set(law_set)
    ids = [cards[(day + i) % 20] for i in range(7)]
    return {"set": law_set, "forbidden": [rom.law_card(i)["name"] for i in ids],
            "recommended": [rom.law_card(rom.law_partner(i))["name"] for i in ids[:3]]}


def decode(buf, rom):
    inventory = []
    for o in range(0x1940, 0x1F1C, 4):
        item, total, equipped = struct.unpack_from("<HBB", buf, o)
        if item and total:
            inventory.append({"id": item, **rom.item(item), "total": total, "equipped": equipped})
    month, day, hours, minutes, seconds = struct.unpack_from("<BBHBB", buf, 0x2FBA)
    pens = []
    for n in range(20):
        p = buf[0x2E78 + 16 * n:][:16]
        if any(p):
            bits = int.from_bytes(p[8:16], "little")
            pens.append({"pen": n + 1, "species": PENS[n], "name_id": u16(p, 0), "level": p[5],
                         "affection": p[7],
                         "stats": {k: bits >> (10 * i) & 0x3FF for i, k in
                                   enumerate(["HP", "MP", "W.Atk", "W.Def", "M.Pow", "M.Res"])},
                         "raw": p.hex(" ")})
    owned = {x["id"] for x in inventory}
    raw = lambda a, b: buf[a:b].hex(" ")
    return {
        "player": text(buf[0x1F1C:0x1F30]), "clan": text(buf[0x21A0:0x21B4]),
        "clan_level": u16(buf, 0x74), "gil": struct.unpack_from("<I", buf, 0x1F64)[0],
        "missions_cleared": u16(buf, 0x76),
        "date": f"{MONTHS.get(month, month)} {day}",
        "play_time": f"{hours}:{minutes:02}:{seconds:02}",
        "clan_exp": buf[0x21B5],
        "clan_skills": [{"name": rom.clan_skill_name(i),
                         "level": buf[0x21B6 + 2 * i], "exp": buf[0x21B7 + 2 * i]} for i in range(8)],
        "missions": missions(buf, rom),
        "clan_rewards": clan_rewards(buf, rom),
        "battles": u16(buf, 0x1F6C),
        "laws_in_force": laws_in_force(buf, rom),
        "law_cards": [rom.law_card(u16(buf, o)) for o in range(0x1F3C, 0x1F64, 2) if u16(buf, o)],
        "units": [x for x in (unit(buf, i, rom) for i in range(24)) if x],
        "inventory": inventory,
        "equipment_not_in_inventory": [rom.item(i) for i in range(1, 362) if i not in owned],
        "mission_items": [MISSION_ITEMS[buf[o] - 1] for o in range(0x2B08, 0x2C08, 4)
                          if 0 < buf[o] <= len(MISSION_ITEMS)],
        "monster_bank": pens,
        "quests": quests(buf, rom),
        "world_map": world_map(buf, rom),
        "undecoded": undecoded(buf, rom),
    }


# Byte ranges, within each repeating record, that the decoder reads.
UNIT_FIELDS = [(0, 2), (4, 11), (0x34, 0x35), (0xF6, 0xFB), (0x101, 0x102), (0x18, 0x34), (0x35, 0x37), (0x3A, 0x3D),
               (0xD2, 0xD4), (0xD6, 0xD7),
               (0xF1, 0xF3), (0x102, 0x104), (0xFE, 0x100), (0x106, 0x107), (0x16, 0x18), (0x0D, 0x15)]
RECORDS = [  # label, start, count, size, fields read
    ("Unit records", 0x80, 24, 0x108, UNIT_FIELDS),
    ("Quest list", 0x21C8, 64, 16, [(0, 4), (8, 16)]),
    ("Mission items", 0x2B08, 64, 4, [(0, 1)]),
    ("World map", 0x2CC1, 30, 12, [(0, 1), (2, 3)]),
    ("Monster bank", 0x2E78, 20, 16, [(0, 2), (5, 6), (7, 16)]),
]
SINGLES = [  # other ranges that are understood
    (0x0000, 0x0032), (0x0052, 0x0066), (0x0074, 0x0078), (0x1940, 0x1F30), (0x1F3C, 0x1F68),
    (0x1F6A, 0x1F6E), (0x2C08, 0x2C10),
    (0x21A0, 0x21C6), (0x2FBA, 0x2FC0),
]
POINTERS = (0x25C8, 0x28CC)  # RAM addresses the game rebuilds: identified, holds no progress
END = 0x2FC4                 # end of an ordinary save


WORKING = "Working data"      # identified as the game's own bookkeeping
PARTIAL = "Likely purpose"    # a lead from code or a community source; values not decoded
UNKNOWN = "Unresolved"

BLOCKS = [  # start, end, status, note
    (0x0032, 0x0036, WORKING, "Save header. The save routine writes a constant here."),
    (0x0072, 0x0074, PARTIAL, "Set from the save menu and checked when loading."),
    (0x1F68, 0x1F70, PARTIAL, "Small game-state values, including a counter capped at 99."),
    (0x1F70, 0x2030, PARTIAL, "Event flags. Mission bits are decoded. Flags from 0x200 are referenced by mission records, apparently as unlock conditions; low flags include battle milestones."),
    (0x2030, 0x20D0, PARTIAL, "Event variables, one byte each, read and written by number."),
    (0x20D0, 0x20E8, WORKING, "A structure the game engine works in."),
    (0x2155, 0x21A0, PARTIAL, "Working values used by interface code (inferred from which code touches them)."),
    (0x21C6, 0x21C8, PARTIAL, "A loop position left by code that walks event flags."),
    (0x2C10, 0x2C30, WORKING, "Zero or different in the file and filled in when the game loads it."),
    (0x2C74, 0x2CBC, WORKING, "Memory pointers and engine values."),
    (0x2E3A, 0x2E40, PARTIAL, "Bit fields used by quest and rumour code."),
    (0x2E54, 0x2E71, PARTIAL, "Rewritten by one battle. Code picks some at random from 1 to 9 and compares them with law records; changing them did not alter the Law screen."),
    (0x2FC0, 0x2FC4, UNKNOWN, "Values read by many routines."),
]
FIELDS = [  # record, offsets, status, note
    ("Unit records", [0x0C], UNKNOWN, "1 for every unit and monster seen. It comes just before the eight elemental affinities."),
    ("Unit records", range(0xFC, 0xFE), PARTIAL, "Movement values copied from a packed byte in the job record, adjusted by Feather Boots and Fairy Shoes. What each value measures is not confirmed."),
    ("Unit records", [0x104], PARTIAL, "A per-battle number, different for each combatant in an emulator battle, possibly turn order."),
    ("Unit records", [0x3D, 0xFB, 0x107], UNKNOWN, "No confirmed meaning. 0xFB changes from battle to battle and may be the unit's number in the last one."),
    ("Quest list", [6, 7], UNKNOWN, "Rewritten when a quest is accepted, so probably progress from then on. What they hold while on offer is unknown."),
    ("World map", range(3, 12), UNKNOWN, "A Japanese address list puts buried treasure near here, but these bytes are only 0x00 or 0xFF and do not look like item IDs."),
    ("Monster bank", range(16), UNKNOWN, "One pen byte with no known use."),
]


def undecoded(buf, rom):
    """Every non-zero byte of the ordinary save that no decoded field accounts for."""
    known = bytearray(END)
    mark = lambda a, b: known.__setitem__(slice(a, b), b"\1" * (b - a))
    for a, b in SINGLES + [POINTERS]:
        mark(a, b)
    record_of = {}
    for label, start, count, size, fields in RECORDS:
        for n in range(count):
            at = start + n * size
            for o in range(at, at + size):
                record_of[o] = (label, o - at)
            for a, b in fields:
                mark(at + a, at + b)
    # Ability bytes: one per ability index the unit's race can learn.
    for i in range(24):
        u = unit(buf, i, rom)
        for job in (u["jobs"] if u else []):
            for a in job["abilities"]:
                known[0x80 + i * 0x108 + 0x40 + a["index"]] = 1

    # Mission bits are decoded one bit at a time.
    state = missions(buf, rom)
    decoded_bits = {0x36} | {m + 0x2FF for m in rom.mission_list()}
    decoded_bits |= {m["id"] + 0x2FF for m in state["uncounted"]}
    masks = Counter()
    for n in decoded_bits:
        masks[FLAGS + (n >> 3)] |= 1 << (n & 7)

    left, other_flags = [], 0
    for o in range(END):
        value = buf[o] & ~masks[o] & 0xFF
        if known[o] or not value:
            continue
        left.append(o)
        if FLAGS <= o < 0x2030:
            other_flags += bin(value).count("1")

    entries, seen = [], set()
    for a, b, status, note in BLOCKS:
        hit = [o for o in left if a <= o < b and o not in record_of]
        if hit:
            seen.update(hit)
            entries.append({"where": f"0x{a:04X} to 0x{b - 1:04X}", "status": status, "note": note,
                            "count": len(hit), "bytes": buf[a:b].hex(" ")})
    for label, offsets, status, note in FIELDS:
        hit = [o for o in left if o in record_of and record_of[o][0] == label
               and record_of[o][1] in offsets and o not in seen]
        if hit:
            seen.update(hit)
            used = sorted({record_of[o][1] for o in hit})
            entries.append({"where": f"{label}: " + ", ".join(f"0x{x:02X}" for x in used),
                            "status": status, "note": note, "count": len(hit), "bytes": ""})
    rest = [o for o in left if o not in seen]
    if rest:
        entries.append({"where": ", ".join(f"0x{o:04X}" for o in rest), "status": UNKNOWN,
                        "note": "No lead.", "count": len(rest),
                        "bytes": " ".join(f"{buf[o]:02x}" for o in rest)})
    return {"nonzero_bytes": sum(1 for o in range(END) if buf[o]), "unexplained_bytes": len(left),
            "other_flags_set": other_flags, "entries": entries}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("save")
    ap.add_argument("--rom")
    ap.add_argument("--out", default="data/save.json")
    args = ap.parse_args()
    rom = Rom(args.rom) if args.rom else Tables(Path(__file__).parent / "data/tables.json")
    save = ordinary_save(Path(args.save).read_bytes())
    latest = decode(save["buf"], rom)
    meta = {k: v for k, v in save.items() if k != "buf"}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"save_file": Path(args.save).name, "copy": meta, "latest": latest},
                              indent=1) + "\n")
    print(f"wrote {out}: {len(latest['units'])} units, {len(latest['inventory'])} items, "
          f"{len(latest['quests'])} quests")


if __name__ == "__main__":
    main()
