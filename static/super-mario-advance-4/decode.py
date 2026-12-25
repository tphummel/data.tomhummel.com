#!/usr/bin/env python3
"""Decode Super Mario Advance 4 cartridge saves.

Usage: uv run decode.py     # input/cart-*.sav -> data/save.json
"""
import hashlib
import json
import struct
from pathlib import Path

HERE = Path(__file__).parent
SECTOR = 0x1000
FILE_SECTORS = (0x01, 0x02, 0x03, 0x11, 0x12, 0x13)  # six places shared by three files
GLOBAL_SECTORS = (0x00, 0x10)
STRUCT = 0x31C
SUSPEND, SAVE = 0x000, 0x800                         # the two halves of a file sector
TABLES = {"mario": 0x470, "replay": 0x5A0, "luigi": 0x6D0}
# Bytes kept per world in each table: 16 columns for each map screen
OFFSETS = [0x00, 0x10, 0x30, 0x60, 0x80, 0xA0, 0xD0, 0xF0, 0x130]

ITEMS = {1: "Super Mushroom", 2: "Fire Flower", 3: "Super Leaf", 4: "Frog Suit", 5: "Tanooki Suit",
         6: "Hammer Suit", 7: "Lakitu's Cloud", 8: "P-Wing", 9: "Starman", 10: "Anchor", 11: "Hammer",
         12: "Warp Whistle", 13: "Music Box", 14: "Cape Feather", 15: "Boomerang Suit"}
POWERS = ["small", "Super", "Fire", "Raccoon", "Frog", "Tanooki", "Hammer", "Cape"]
CARDS = {1: "mushroom", 2: "flower", 3: "star"}
SPADE_CARDS = ["mushroom", "flower", "star", "1up", "10 coins", "20 coins"]
SWITCHES = ["Blue-Green", "Cyan", "1up mushroom", "random power-up", "Green", "4000 point combos",
            "Orange", "shrink on damage", "Yellow", "Red: double points", "Blue", "Red: tougher enemies",
            "rescue blocks", "Red: double boss HP", "Luigi replays", "unused"]
SPRITES = {2: "airship", 3: "Hammer Bro", 4: "Boomerang Bro", 5: "Sledge Bro", 6: "Fire Bro",
           7: "Piranha Plant", 9: "N-Spade game", 10: "Toad House", 11: "treasure ship", 12: "airship",
           13: "battleship", 14: "tank", 15: "airship", 16: "canoe"}
LOCKS = {0x51, 0x54, 0x56, 0x9D, 0xE4}


def checksum(block, at):
    return (sum(block) - block[at] - block[at + 1]) & 0xFFFF


def stored(block, at):
    return struct.unpack_from("<H", block, at)[0]


def spot(tile):
    """(kind, label) of a map tile that can carry a mark."""
    if 3 <= tile <= 12:
        return "level", str(tile - 2)
    return {0x67: ("fortress", "Fortress"), 0xEB: ("fortress", "Fortress"), 0x5F: ("tower", "Tower"),
            0x68: ("quicksand", "Quicksand"), 0x69: ("pyramid", "Pyramid"), 0x85: ("plant", "Piranha Plant"),
            0xE6: ("hand", "Hand trap"), 0xE8: ("spade", "Spade game"), 0x50: ("house", "Toad House"),
            0xE0: ("house", "Toad House")}.get(tile, ("lock", "Lock or bridge") if tile in LOCKS
                                                else ("path", "Path"))


def tile_at(world, col, bit):
    """The map tile behind one bit of a completion byte, and its map row."""
    row = 24 - bit
    tile = lambda r: int(world["rows"][r - 16][2 * col: 2 * col + 2], 16)
    if bit == 0 and spot(tile(row))[0] == "path":  # the lowest bit serves two rows
        row = 25
    return tile(row), row


def column_tables(half):
    """The three per-world tables, each spread to 64 columns a world."""
    out = {}
    for name, base in TABLES.items():
        out[name] = [bytes(half[base + OFFSETS[w]: base + OFFSETS[w + 1]]).ljust(64, b"\0") for w in range(8)]
    return out


def stages(half, tables, t):
    """The number the file select screen shows, worked out as the game does."""
    total = 0
    for w, world in enumerate(tables["worlds"]):
        mask = bytes.fromhex(world["mask"])
        total += sum(bin((a | c) & m).count("1") for a, c, m in zip(t["mario"][w], t["luigi"][w], mask))
    total += bin(half[0x226]).count("1")
    sprites = half[0x15E: 0x1CE]
    total += sum(sprites[6 * 14 + 2 + i] != 7 for i in range(2))
    total += sum(not 13 <= sprites[7 * 14 + 2 + i] <= 15 for i in range(4))
    return total


def player(half, i):
    p = half[0x1CE + 0x2B * i: 0x1CE + 0x2B * (i + 1)]
    items = []
    for b in p[:24]:
        if not b:
            break
        items.append(ITEMS.get(b, f"item {b:#04x}"))
    power = half[0x282 + i]
    return {"name": ("Mario", "Luigi")[i],
            "lives": struct.unpack_from("<h", half, 0x0A + 2 * i)[0] + 1,
            "power": POWERS[power] if power < len(POWERS) else str(power),
            "items": items,
            "goal_cards": [CARDS[b] for b in p[0x24:0x27] if b in CARDS],
            "score": int.from_bytes(p[0x27:0x2A], "big") * 10,
            "coins": p[0x2A]}


def snapshot(half, tables):
    """Everything in one half of a file sector."""
    t = column_tables(half)
    worlds = []
    for w, world in enumerate(tables["worlds"]):
        mask = bytes.fromhex(world["mask"])
        marks, stage_list = [], []
        for col in range(16 * world["screens"]):
            a, b, c = (t[k][w][col] for k in ("mario", "replay", "luigi"))
            for bit in range(7, -1, -1):
                m = 1 << bit
                counted = bool(mask[col] & m)
                if not (counted or (a | b | c) & m):
                    continue
                tile, row = tile_at(world, col, bit)
                kind, label = spot(tile)
                # A level Luigi cleared is marked in both tables; a fortress or lock always is
                by = None
                if (a | c) & m:
                    by = "Luigi" if c & m and kind == "level" else "Mario" if kind == "level" else "cleared"
                entry = {"col": col, "row": row, "kind": kind, "label": label, "by": by,
                         "counted": counted, "replayed": bool(b & m)}
                marks.append(entry)
                if counted:
                    stage_list.append(entry)
        sprites = []
        for i in range(14):
            ident = half[0x15E + 14 * w + i]
            if ident in SPRITES:
                x = half[0xEE + 14 * w + i] * 256 + half[0x7E + 14 * w + i]
                sprites.append({"what": SPRITES[ident], "col": x // 16, "row": half[0x0E + 14 * w + i] // 16 + 15})
        # Levels are numbered in the order the map numbers them
        stage_list.sort(key=lambda e: (e["kind"] != "level", int(e["label"]) if e["kind"] == "level" else 0, e["col"]))
        worlds.append({"world": w + 1, "completed": bool(half[0x226] >> w & 1), "marks": marks,
                       "cleared": sum(1 for e in stage_list if e["by"]), "total": len(stage_list),
                       "stages": stage_list, "sprites": sprites,
                       "anchored": bool(half[0x2EC] >> w & 1), "toad_house_waiting": bool(half[0x27A + w])})
    switches = struct.unpack_from("<H", half, 0x2F2)[0]
    board = [{"card": SPADE_CARDS[b & 0x7F] if b & 0x7F < 6 else str(b & 0x7F), "face_up": bool(b & 0x80)}
             for b in half[0x2D6: 0x2E8]]
    return {"world": half[9] + 1,
            "stages_cleared": stages(half, tables, t),
            "game_cleared": bool(half[0x278] & 1),
            "character": ("Mario", "Luigi")[half[0x317] & 1],
            "players": [player(half, 0), player(half, 1)],
            "worlds": worlds,
            "switches": [n for i, n in enumerate(SWITCHES) if switches >> i & 1],
            "spade_board": board,
            "spade_counter": half[0x2E8],
            "next_spade_score": int.from_bytes(half[0x2E9:0x2EC], "big") * 10}


def level_name(raw):
    """World-e's own character set, as far as level names use it."""
    chars = {**{i: chr(65 + i) for i in range(26)}, **{0x20 + i: chr(97 + i) for i in range(26)},
             **{0x76 + i: str(i) for i in range(10)},
             0x1C: "'", 0x1D: ",", 0x1E: ".", 0xE0: "?", 0xE1: "!", 0xE2: "-", 0xE3: " "}
    end = raw.find(0xFF)
    return "".join(chars.get(b, "?") for b in raw[: end if end >= 0 else len(raw)])


def world_e(g):
    """World-e's records, which all three files share. Offsets are into the shared block."""
    bit = lambda base, i: bool(g[base + i // 8] >> i % 8 & 1)
    coins = {(b & 0x7F) - 1: (slot + 1, bool(b & 0x80)) for slot, b in enumerate(g[0x668: 0x6B0]) if b & 0x7F}
    levels = []
    for i in range(72):
        raw = bytes(g[0x80 + 21 * i: 0x80 + 21 * (i + 1)])
        if raw[0] == 0xFF or not any(raw):  # a free record; "A" is byte 0, so all zero and not just the first
            continue
        name = level_name(raw)
        ace = g[0x30 + i]
        slot, got = coins.get(i, (None, False))
        levels.append({"slot": i + 1, "name": name, "number": g[0x740 + 2 * i] & 0x3F,
                       "advance_coins": bin(ace & 0x1F).count("1"), "advance_coins_in_level": ace >> 5,
                       "e_coin": slot, "e_coin_collected": got,
                       "cleared_mario": bit(0x6B9, i), "cleared_luigi": bit(0x6C3, i)})
    return {"coins": struct.unpack_from("<I", g, 0x20)[0], "lives": struct.unpack_from("<H", g, 0x2A)[0] + 1,
            "levels": levels}


def decode(data, tables, source):
    assert len(data) == 0x20000, "not a 128 KiB save"
    good_global = [s for s in GLOBAL_SECTORS
                   if data[s * SECTOR: s * SECTOR + 8] == b"SMA4MWE0"
                   and checksum(data[s * SECTOR:(s + 1) * SECTOR], 8) == stored(data, s * SECTOR + 8)]
    assert good_global, "no Super Mario Advance 4 save"
    g = data[good_global[0] * SECTOR:]
    records = {"mario_bros_score": struct.unpack_from("<I", g, 0x0C)[0], "mario_bros_phase": g[0x10],
               "smb3_score": struct.unpack_from("<I", g, 0x14)[0] * 10, "last_file": g[0x12] + 1,
               "copies_ok": len(good_global),
               "copies_identical": data[:SECTOR] == data[0x10 * SECTOR: 0x11 * SECTOR]}
    # one star on the title screen for each million points of the best score, five at most
    records["title_stars"] = min(records["smb3_score"] // 1_000_000, 5)

    copies = []
    for s in FILE_SECTORS:
        sector = data[s * SECTOR:(s + 1) * SECTOR]
        if sector[:4] != b"M3E0" or checksum(sector, 4) != stored(sector, 4) or sector[8] > 2:
            continue
        suspend, save = sector[SUSPEND: SUSPEND + 0x800], sector[SAVE:]
        live = not suspend[0x278] & 2  # a suspend save not yet continued
        copies.append({"sector": s, "file": sector[8] + 1, "sequence": stored(sector, 6),
                       "suspend_waiting": live,
                       "halves_differ": suspend[8:STRUCT] != save[8:STRUCT] or suspend[0x470:] != save[0x470:],
                       "current": snapshot(suspend if live else save, tables),
                       "full_save": snapshot(save, tables) if live else None,
                       "used_suspend": snapshot(suspend, tables)
                       if not live and (suspend[9:0x278] != save[9:0x278] or suspend[0x470:] != save[0x470:]) else None})
    files = []
    for n in (1, 2, 3):
        mine = sorted((c for c in copies if c["file"] == n), key=lambda c: c["sequence"], reverse=True)
        files.append({"file": n, "copies": mine})

    def blank(first, count, size):
        return all(not any(data[s * SECTOR + 8: (s + size) * SECTOR]) for s in range(first, first + count * size, size))

    extras = {"records": blank(0x04, 1, 2) and blank(0x14, 1, 2),
              "level_cards": blank(0x06, 10, 1) and blank(0x16, 6, 1),
              "replays": blank(0x1C, 4, 1)}
    return {"source": source, "sha256": hashlib.sha256(data).hexdigest(), "records": records,
            "files": files, "world_e_empty": extras, "world_e": world_e(g[:SECTOR])}


def main():
    tables = json.loads((HERE / "data/tables.json").read_text())
    saves = [decode(p.read_bytes(), tables, p.name) for p in sorted((HERE / "input").glob("cart-*.sav"))]
    (HERE / "data/save.json").write_text(json.dumps(saves, indent=1) + "\n")
    for save in saves:
        print(save["source"], save["records"])
        for f in save["files"]:
            for c in f["copies"]:
                s = c["current"]
                m, l = s["players"]
                print(f'  file {f["file"]} seq {c["sequence"]:2} sec {c["sector"]:02x} W{s["world"]} '
                      f'stages {s["stages_cleared"]:2} lives {m["lives"]}/{l["lives"]} score {m["score"]}/{l["score"]} '
                      f'items {len(m["items"])}/{len(l["items"])} suspend={c["suspend_waiting"]} '
                      f'used={c["used_suspend"] is not None}')


if __name__ == "__main__":
    main()
