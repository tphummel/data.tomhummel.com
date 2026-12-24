#!/usr/bin/env python3
"""Decode the cartridge save into data/save.json. No ROM needed.

Usage: uv run decode.py [SAVE.sav]
"""
import hashlib, json, struct, sys
from pathlib import Path

import game

HERE = Path(__file__).parent
STATS = ["pow", "skl", "spd", "def", "res", "lck"]
WEAPONS = ["Sword", "Lance", "Axe", "Bow", "Staff", "Anima", "Light", "Dark"]
AFFINITIES = ["", "Fire", "Thunder", "Wind", "Ice", "Dark", "Light", "Anima"]
RANKS = [(251, "S"), (181, "A"), (121, "B"), (71, "C"), (31, "D"), (1, "E")]
GRADES = "EDCBAS"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
BLOOD = ["A", "B", "O", "AB"]
DEFEAT_CAUSES = {2: "in battle", 3: "to a trap", 4: "to poison", 6: "in the arena"}


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


class Bits:
    """Read fields off a little-endian bit stream."""
    def __init__(self, data):
        self.value = int.from_bytes(data, "little")

    def take(self, width):
        out = self.value & ((1 << width) - 1)
        self.value >>= width
        return out


def checksum16(data):
    words = struct.unpack(f"<{len(data) // 2}H", data)
    mixed = 0
    for w in words:
        mixed ^= w
    return (sum(words) + mixed) & 0xFFFF


def checksum32(data):
    words = struct.unpack(f"<{len(data) // 2}H", data)
    mixed = 0
    for w in words:
        mixed ^= w
    return (sum(words) & 0xFFFF) | mixed << 16


def block_info(data, index):
    magic32, magic16, kind, _, offset, size, check = struct.unpack_from("<IHBbHHI", data, 0x64 + 16 * index)
    ok = (magic16 == 0x200A and offset + size <= len(data) and size % 2 == 0
          and checksum32(data[offset:offset + size]) == check)
    return {"offset": offset, "size": size, "checksum_ok": ok}


def text(raw):
    return raw.split(b"\0")[0].decode("latin1")


def clock(frames):
    s = frames // 60
    return {"seconds": s, "text": f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}"}


def item(tables, value):
    iid, uses = value & 0xFF, value >> 8 & 0x3F
    if not iid:
        return None
    info = tables["items"].get(str(iid), {"name": f"item {iid}", "uses": 0, "unbreakable": False})
    return {"id": iid, "name": info["name"], "uses": None if info["unbreakable"] else uses,
            "max_uses": None if info["unbreakable"] else info["uses"]}


def signed5(v):
    return v - 32 if v > 15 else v


def character(tables, pid):
    return tables["characters"].get(str(pid), {"name": f"unit {pid}", "con": 0, "affinity": 0, "supports": []})


def unit(tables, raw):
    bits = Bits(raw[:20])
    jid, level, exp = bits.take(7), bits.take(5), bits.take(7)
    x, y, flags = bits.take(6), bits.take(6), bits.take(13)
    hp = bits.take(6)
    stats = {k: bits.take(5) for k in STATS}
    con_bonus, mov_bonus = signed5(bits.take(5)), signed5(bits.take(5))
    items = [bits.take(14) for _ in range(5)]
    pid = raw[0x14]
    if not pid or not jid:
        return None
    who = character(tables, pid)
    job = tables["classes"].get(str(jid), {"name": f"class {jid}", "con": 0, "mov": 0, "caps": {}})
    ranks = []
    for name, points in zip(WEAPONS, raw[0x15:0x1D]):
        if points:
            ranks.append({"weapon": name, "rank": next(r for floor, r in RANKS if points >= floor), "points": points})
    supports = []
    for partner, points in zip(who["supports"], raw[0x1D:0x24]):
        level_name = "A" if points > 240 else "B" if points > 160 else "C" if points > 80 else ""
        supports.append({"with": character(tables, partner)["name"], "points": points, "level": level_name})
    caps = dict(job["caps"], lck=30)
    maxed = [k for k in STATS if stats[k] >= caps.get(k, 99)] + (["hp"] if hp >= caps.get("hp", 99) else [])
    return {"id": pid, "name": who["name"], "class_id": jid, "class": job["name"], "level": level,
            "exp": None if exp == 0x7F else exp, "hp": hp, **stats,
            "con": who["con"] + job["con"] + con_bonus, "mov": job["mov"] + mov_bonus,
            "con_bonus": con_bonus, "mov_bonus": mov_bonus, "affinity": AFFINITIES[who["affinity"] % 8],
            "maxed": maxed, "fallen": bool(flags & 1), "benched": bool(flags & 2), "growth_boost": bool(flags & 16),
            "items": [i for i in (item(tables, v) for v in items) if i], "weapon_ranks": ranks,
            "supports": supports, "position": None if x == 0x3F else [x, y]}


def record(tables, pid, raw):
    bits = Bits(raw)
    r = {k: bits.take(w) for k, w in [
        ("times_fallen", 8), ("favour", 16), ("turns_acted", 8), ("status_views", 8), ("fell_where", 6),
        ("fell_turn", 10), ("deployments", 6), ("squares_moved", 10), ("fell_cause", 4), ("exp_gained", 12),
        ("kills", 10), ("battles", 12), ("killer", 9), ("fell_in_skirmish", 1)]}
    return {"id": pid, "name": character(tables, pid)["name"], **r}


def chapter_name(tables, index, hector):
    if index >= len(tables["chapters"]):
        return f"chapter {index}"
    c = tables["chapters"][index]
    return c["alternate" if hector else "title"] or f"chapter {index}"


def profile(raw):
    if not game.TACTICIAN:
        return {}
    b, month = raw[0x2B], raw[0x2B] >> 4
    return {"birth_month": MONTHS[month] if month < 12 else None, "blood_type": BLOOD[b >> 1 & 3],
            "gender": "female" if raw[0x2C] & 1 else "male", "tactician_stars": u32(raw, 0x2C) >> 4 & 0x1FF}


def play_state(tables, raw):
    config = u32(raw, 0x40)
    bits, mode = raw[0x14], raw[0x1B]
    hector = mode == 3 and game.NODES is None
    return {
        "time": clock(u32(raw, 0)), "gold": u32(raw, 8), "chapter_id": raw[0x0E],
        "chapter": chapter_name(tables, raw[0x0E], hector), "turn": u16(raw, 0x10),
        "route": game.ROUTES.get(mode, f"route {mode}"), "hector": hector,
        "difficulty": "Hard" if bits & 0x40 else "Easy" if game.HAS_EASY and not config >> 21 & 1 else "Normal",
        "completed": bool(bits & 0x20), "preparing": bool(bits & 0x10), "playthrough": raw[0x18],
        "settings": settings(config), "tactician": text(raw[0x20:0x2B]), "total_gold": u32(raw, 0x30), **profile(raw),
    }


def growth(tables, u, record):
    """What an average unit would have after the same level-ups, or None if the count cannot be recovered.

    Class and level give the level-ups of a unit that has not promoted. For a promoted one, the experience
    on record also gives the level it promoted at. Stat-boosting items are not recorded anywhere.
    """
    who, job = tables["characters"].get(str(u["id"])), tables["classes"].get(str(u["class_id"]))
    if not who or not job or str(who["first_class"]) not in tables["classes"]:
        return None
    first, gained, exp = tables["classes"][str(who["first_class"])], record.get("exp_gained"), u["exp"]
    promoted = who["first_class"] != u["class_id"]
    if promoted:
        if gained is None:
            return None
        promoted_at = who["level"] + (gained - (u["level"] - 1) * 100 - (exp or 0)) // 100
        if not 10 <= promoted_at <= 20:
            return None
        ups = promoted_at - who["level"] + u["level"] - 1
    else:
        ups = u["level"] - who["level"]
        if ups < 0 or (exp is not None and gained != ups * 100 + exp):
            return None
    average = {}
    for i, key in enumerate(("hp", "pow", "skl", "spd", "def", "res", "lck")):
        value = who["base"][i] + (first["base"][i] if i < 6 else 0) + (job["promotion"][i] if promoted and i < 6 else 0)
        value += ups * (who["growth"][i] + (5 if u["growth_boost"] else 0)) / 100
        average[key] = round(min(value, job["caps"].get(key, 30)), 1)
    return {"level_ups": ups, "average": average}


def settings(word):
    """The Options screen, from the option bits in a file's play state."""
    pick = lambda shift, names: names[word >> shift & 3] if word >> shift & 3 < len(names) else "?"
    on = lambda bit: "Off" if word >> bit & 1 else "On"
    return {"Animation": pick(17, ["1", "Off", "Solo", "2"]), "Game speed": "Fast" if word >> 7 & 1 else "Normal",
            "Text speed": pick(5, ["Slow", "Normal", "Fast", "Max"]), "Terrain window": on(1),
            "Unit window": pick(2, ["Panel", "Burst", "Off"]), "Combat preview": pick(19, ["Strategic", "Detailed", "Off"]),
            "Show objective": on(16), "Subtitle help": on(15), "Auto cursor": on(4), "Auto end turns": on(14),
            "Music": on(8), "Sound effects": on(9), "Window colour": str((word >> 10 & 3) + 1)}


def convoy(tables, raw):
    n = game.CONVOY_COUNT
    if game.CONVOY_PACKED:
        uses = Bits(raw[n:])
        values = [raw[i] | uses.take(6) << 8 for i in range(n)]
    else:
        values = [u16(raw, 2 * i) for i in range(n)]
    return [i for i in (item(tables, v) for v in values) if i]


def game_slot(tables, data, index):
    info = block_info(data, index)
    out = {"slot": index + 1, "used": info["checksum_ok"]}
    if not info["checksum_ok"]:
        return out
    block = data[info["offset"]:info["offset"] + info["size"]]
    part = {name: block[at:at + size] for name, at, size in game.GAME_BLOCKS}
    state = play_state(tables, part["playst"])
    units = [unit(tables, part["units"][o:o + 0x24]) for o in range(0, 0x24 * game.UNIT_COUNT, 0x24)]
    records = [record(tables, i + 1, part["records"][o:o + 16])
               for i, o in enumerate(range(0, 0x460, 16)) if any(part["records"][o:o + 16])]
    records = [r for r in records if r["turns_acted"] or r["battles"] or r["deployments"] or r["times_fallen"]]
    log = []
    for o in range(0, 0xC0, 4):
        v = u32(part["chapters"], o)
        if v:
            cid, turns, time = v & 0x7F, v >> 7 & 0x1FF, v >> 16
            log.append({"chapter_id": cid, "chapter": chapter_name(tables, cid, state["hector"]), "turns": turns,
                        "time": clock(time * 180)})
    flags = part["flags"][:game.FLAG_BYTES]
    out.update(state)
    out["units"] = [u for u in units if u]
    out["convoy"] = convoy(tables, part["convoy"])
    out["records"] = records
    out["chapter_log"] = log
    out["permanent_flags"] = [n for n in range(len(flags) * 8) if flags[n // 8] >> (n % 8) & 1]
    if "bonus" in part:
        out["bonus_claimed"] = bin(u32(part["bonus"], 0)).count("1")
    if "world" in part:
        out["world"] = world(tables, part["world"], part["dungeons"])
    return out


def world(tables, raw, dungeons):
    reached, cleared = [], []
    for i, name in enumerate(tables["nodes"]):
        for j, into in ((0, reached), (1, cleared)):
            n = 2 * i + j
            if raw[n // 8] >> (n % 8) & 1:
                into.append(name)
    skirmishes = [tables["nodes"][v] for v in raw[0x1D:0x20] if v < len(tables["nodes"])]
    runs = []
    for name, o in (("Tower of Valni", 0), ("Lagdou Ruins", 12)):
        b = Bits(dungeons[o:o + 12])
        d = {k: b.take(w) for k, w in [("exp", 16), ("units_used", 8), ("turns", 9), ("map_time", 18),
                                       ("enemies", 16), ("clears", 7)]}
        if any(d.values()):
            runs.append({"name": name, **d})
    node = u16(raw, 12) >> 1 & 0x3F
    return {"army_at": tables["nodes"][node] if node < len(tables["nodes"]) else None, "open": reached, "cleared": cleared, "paths": sum(bin(b).count("1") for b in raw[8:12]),
            "skirmish_sites": skirmishes, "dungeons": runs}


def suspend(tables, data, index):
    info = block_info(data, 3 + index)
    if not info["checksum_ok"]:
        return None
    s = play_state(tables, data[info["offset"]:info["offset"] + game.PLAYST_SIZE])
    slot = data[info["offset"] + 0x0C]
    return {"slot": slot + 1, "chapter": s["chapter"], "turn": s["turn"], "time": s["time"], "gold": s["gold"]}


def suspend_unit(tables, raw):
    """One unit of a suspended battle, or None for an empty place."""
    pid, jid, _, _, state = struct.unpack_from("<BBBBI", raw)
    if not pid or not jid:
        return None
    max_hp, hp, exp = struct.unpack_from("<bbB", raw, 0x0E)
    stats, more, last = struct.unpack_from("<3I", raw, 0x24)
    held = list(struct.unpack_from("<3H", raw, 8)) + [last >> 4 & 0x3FFF, last >> 18]
    x, y = stats >> 5 & 63, stats >> 11 & 63
    return {"name": character(tables, pid)["name"], "class": tables["classes"].get(str(jid), {}).get("name", f"class {jid}"),
            "level": stats & 31, "exp": None if exp == 0xFF else exp, "hp": hp, "max_hp": max_hp,
            "pow": stats >> 17 & 31, "skl": stats >> 22 & 31, "spd": stats >> 27, "def": more & 31,
            "res": more >> 5 & 31, "lck": more >> 10 & 31, "fallen": bool(state & 4),
            "position": None if x == 63 else [x, y], "items": [i for i in (item(tables, v) for v in held) if i]}


def battle(tables, data):
    """The newer of the two suspend copies, with every unit on the map."""
    good = [i for i in range(2) if block_info(data, 3 + i)["checksum_ok"]]
    if not good:
        return []
    newest = max(good, key=lambda i: u32(data, block_info(data, 3 + i)["offset"]))
    out = suspend(tables, data, newest)
    at = block_info(data, 3 + newest)["offset"] + game.SUSPEND_UNITS
    for side, count in game.SUSPEND_SIDES:
        units = (suspend_unit(tables, data[at + 0x34 * i:at + 0x34 * i + 0x34]) for i in range(count))
        out[side] = [u for u in units if u]
        at += 0x34 * count
    return [out]


def unique(items):
    out = []
    for i in items:
        if i and i not in out:
            out.append(i)
    return out


def shared(tables, data):
    head = data[:0x64]
    flags = head[0x0E]
    support_log = []
    for n, (a, b) in enumerate(tables["support_talks"][:0x80]):
        level = head[0x20 + n // 4] >> (2 * (n % 4)) & 3
        if level:
            support_log.append({"a": character(tables, a)["name"], "b": character(tables, b)["name"],
                                "level": " CBA"[level]})
    known = [character(tables, p)["name"] for p in range(1, 0x100)
             if head[0x40 + p // 8] >> (p % 8) & 1 and str(p) in tables["characters"]]
    levels = sum(" CBA".index(e["level"]) for e in support_log)
    return {"support_percent": levels * 100 // (3 * len(tables["support_talks"])), "checksum_ok": checksum16(head[:0x50]) == u16(head, 0x60), "game_completed": bool(flags & 1),
            "clear_modes": [name for bit, name in game.CLEAR_BITS.items() if flags >> bit & 1],
            "playthroughs_cleared": len([p for p in head[0x14:0x20] if p]),
            "support_log": support_log, "support_pairs": len(tables["support_talks"]),
            "characters_known": known, "last_slot": head[0x62] + 1 if head[0x62] < 3 else None}


def rankings(tables, data):
    out = []
    for i, label in enumerate(game.RANKING_ORDER):
        raw = data[game.RANKINGS + 24 * i:game.RANKINGS + 24 * i + 24]
        bits = Bits(raw)
        valid = bits.take(1)
        overall = GRADES[bits.take(3) % 6]
        grades = {k: GRADES[bits.take(3) % 6] for k in ["tactics", "survival", "funds", "experience", "combat"]}
        mode, hard = bits.take(2), bits.take(1)
        bits.take(1)
        stars, favourite = bits.take(8), bits.take(8)
        hours, minutes, seconds, gold = bits.take(10), bits.take(6), bits.take(6), bits.take(24)
        chapters = int.from_bytes(raw, "little") >> 85 & 0x3F
        if valid != 1 or minutes > 59 or seconds > 59:
            continue
        extra = {"favourite": character(tables, favourite)["name"] if favourite else None, "chapters": chapters}
        if game.TACTICIAN:
            extra["tactician_stars"] = stars
        out.append({"table": label, "overall": overall, **grades, **extra, "time": f"{hours}:{minutes:02d}:{seconds:02d}", "gold": gold,
                    "tactician": text(raw[12:23])})
    return out


def arena_teams(tables, data):
    """Link arena teams: a name, four spare bytes and five units, ten times over."""
    out = []
    for n in range(10):
        at = game.ARENA + 200 * n
        name = data[at:at + 15]
        if name[0] in (0, 0xFF):
            continue
        units = [unit(tables, data[at + 20 + 36 * i:at + 56 + 36 * i]) for i in range(5)]
        out.append({"name": text(name), "units": [u for u in units if u]})
    return out


def sound_room(tables, data):
    """The Sound Room as the game counts it: a track is open when its song's bit is set.

    Secret tracks are left out of the percentage, and are only listed by the game once open.
    """
    words = struct.unpack_from("<8I", data, game.SOUND_ROOM)
    if all(w == 0xFFFFFFFF for w in words):
        words = [0] * 8
    tracks = [{"number": n + 1, "name": t["name"], "secret": t["secret"],
               "open": bool(words[t["song"] // 32] >> (t["song"] % 32) & 1)} for n, t in enumerate(tables["tracks"])]
    plain = [t for t in tracks if not t["secret"]]
    return {"percent": sum(t["open"] for t in plain) * 100 // len(plain), "open": sum(t["open"] for t in tracks),
            "listed": len(plain) + sum(t["open"] for t in tracks if t["secret"]),
            "locked": [t for t in plain if not t["open"]], "secret_locked": sum(t["secret"] and not t["open"] for t in tracks)}


def with_growth(tables, slot):
    if slot["used"]:
        by_id = {r["id"]: r for r in slot["records"]}
        for u in slot["units"]:
            u["growth"] = growth(tables, u, by_id.get(u["id"], {}))
    return slot


def decode(data, tables, source):
    assert len(data) >= 0x8000 and data[:8] == game.MARKER and u32(data, 8) == game.MAGIC32, "not this game's save"
    return {"game": game.TITLE, "source": source, "sha256": hashlib.sha256(data).hexdigest(),
            "shared": shared(tables, data), "slots": [with_growth(tables, game_slot(tables, data, i)) for i in range(3)],
            "suspends": battle(tables, data),
            "rankings": rankings(tables, data), "sound_room": sound_room(tables, data),
            "arena_teams": arena_teams(tables, data)}


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input" / game.SAVE_FILE
    tables = json.loads((HERE / "data/tables.json").read_text())
    out = decode(path.read_bytes(), tables, path.name)
    (HERE / "data/save.json").write_text(json.dumps(out, indent=1) + "\n")
    print("wrote data/save.json")


if __name__ == "__main__":
    main()
