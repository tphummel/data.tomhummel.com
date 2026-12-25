#!/usr/bin/env python3
"""Check the decoder against what the game showed and held in memory.

Usage: uv run verify.py
"""
import json
from pathlib import Path

import account
import decode
import ereader

HERE = Path(__file__).parent
count = 0


def check(what, got, want):
    global count
    count += 1
    assert got == want, f"{what}: decoded {got!r}, expected {want!r}"


def with_test_levels(data):
    """The save the World-e screens were checked with: eight made-up records and no level data."""
    d = bytearray(data)

    def put(at, value):
        for sector in decode.GLOBAL_SECTORS:
            d[sector * 0x1000 + at: sector * 0x1000 + at + len(value)] = value

    for i in range(8):
        name = bytes(0xE3 if c == " " else ord(c) - 65 if c.isupper() else 0x20 + ord(c) - 97 if c.islower()
                     else 0x76 + int(c) for c in f"Test Level {i + 1}") + b"\xff"
        put(0x80 + 21 * i, name.ljust(21, b"\0"))
        put(0x740 + 2 * i, bytes([(i + 1) | 0x80, 2 << 3]))
        put(0x30 + i, bytes([5 << 5 | 0x1F]))
        put(0x6D4 + i, bytes([i + 1]))
    put(0x6B0, b"\xff")        # playable
    put(0x6B9, b"\x01")        # Mario cleared the first
    put(0x668, b"\x81\x02")    # e-Coin frames 1 and 2: the first taken
    for sector in decode.GLOBAL_SECTORS:
        block = d[sector * 0x1000:(sector + 1) * 0x1000]
        d[sector * 0x1000 + 8: sector * 0x1000 + 10] = decode.checksum(block, 8).to_bytes(2, "little")
    return bytes(d)


def main():
    tables = json.loads((HERE / "data/tables.json").read_text())
    screens = json.loads((HERE / "input/screen.json").read_text())
    ram = json.loads((HERE / "input/ram.json").read_text())

    for n, world in enumerate(tables["worlds"], 1):
        levels = []
        mask = bytes.fromhex(world["mask"])
        for col in range(16 * world["screens"]):
            for bit in range(8):
                if mask[col] >> bit & 1:
                    kind, label = decode.spot(decode.tile_at(world, col, bit)[0])
                    assert kind not in ("path", "lock", "spade", "house"), (n, col, bit, kind)
                    if kind == "level":
                        levels.append(int(label))
        check(f"world {n} level numbers", sorted(levels), list(range(1, len(levels) + 1)))

    we = screens.pop("world_e")
    data = bytearray((HERE / "input/cart-2.sav").read_bytes())
    w = decode.decode(bytes(data), tables, "cart-2.sav")["world_e"]
    got = we["cart-2.sav as dumped"]
    check("empty World-e", (len(w["levels"]), w["coins"], w["lives"]), (got["levels"], got["coins"], got["lives"]))
    want = we["cart-2.sav with 8 test levels written in"]
    w = decode.decode(with_test_levels(data), tables, "test")["world_e"]
    levels = w["levels"]
    check("test level names", [l["name"] for l in levels], want["names"])
    check("test Advance Coins", (sum(l["advance_coins"] for l in levels), sum(l["advance_coins_in_level"] for l in levels)),
          (want["advance_coins"], want["advance_coins_total"]))
    check("test e-Coins", (sum(l["e_coin_collected"] for l in levels), sum(l["e_coin"] is not None for l in levels)),
          (want["e_coins_collected"], want["e_coins_total"]))
    check("test clears", [l["name"] for l in levels if l["cleared_mario"]], want["cleared_by_mario"])
    for count_, houses in we["toad_houses_open_at"].items():
        check(f"houses at {count_}", [c for n, c, _ in ereader.THRESHOLDS if int(count_) >= n], houses)
    cards = json.loads((HERE / "data/ereader.json").read_text())["levels"]
    check("38 levels", len(cards), 38)
    check("e-Coins numbered 1 to 8", sorted(l["e_coin"] for l in cards if l["e_coin"]), list(range(1, 9)))
    check("English cards' Advance Coins", sum(l["advance_coins"] for l in cards if l["us_card"]), 49)

    for name, shown in screens.items():
        data = (HERE / "input" / name).read_bytes()
        save = decode.decode(data, tables, name)
        r = save["records"]
        check(f"{name} shared block copies", (r["copies_ok"], r["copies_identical"]), (2, True))
        t = shown["title"]
        check(f"{name} title", (r["smb3_score"], r["mario_bros_score"], r["mario_bros_phase"], r["title_stars"]),
              (t["smb3_top"], t["mario_bros_top"], t["mario_bros_phase"], t["stars"]))
        files = {str(f["file"]): f["copies"][0] for f in save["files"]}
        for number, row in shown["file_select"].items():
            c = files[number]
            s = c["current"]
            check(f"{name} file {number} world", s["world"], row["world"])
            check(f"{name} file {number} Continue", c["suspend_waiting"], row["continue"])
            if row.get("beaten"):
                check(f"{name} file {number} beaten", s["game_cleared"], True)
            else:
                check(f"{name} file {number} stages", s["stages_cleared"], row["stages"])
        for number, hud in shown["map"].items():
            s = files[number]["current"]
            p = s["players"][0]
            check(f"{name} file {number} map bar",
                  (s["world"], p["lives"], p["coins"], p["score"], p["goal_cards"]),
                  (hud["world"], hud["lives"], hud["coins"], hud["score"], hud["goal_cards"]))
        if "inventory_file_3" in shown:
            check(f"{name} file 3 inventory", files["3"]["current"]["players"][0]["items"], shown["inventory_file_3"])

        for number, c in files.items():
            sector = data[c["sector"] * 0x1000:][:0x1000]
            half = bytearray(sector[:0x31C] if c["suspend_waiting"] else sector[0x800: 0x800 + 0x31C])
            memory = bytearray.fromhex(ram[f"{name} file {number}"])
            # the game clears the checksum in memory, and marks a suspend save used once loaded
            half[4:6] = memory[4:6]
            if c["suspend_waiting"]:
                half[0x278] |= 2
            check(f"{name} file {number} in the game's memory", memory.hex(), half.hex())
            for f in c["current"]["players"]:
                assert 0 <= f["lives"] <= 999 and f["coins"] <= 99 and len(f["items"]) <= 24, (name, number, f)
                assert not any(i.startswith("item ") for i in f["items"]), (name, number, f)

        check(f"{name} e-Reader areas blank", all(save["world_e_empty"].values()), True)
        kinds = account.classify(data)
        odd = {i % 0x800 for i, k in enumerate(kinds) if k == "unknown"}
        check(f"{name} unexplained offsets", odd - {0x277}, set())

    print(f"{count} checks passed")


if __name__ == "__main__":
    main()
