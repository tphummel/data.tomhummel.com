#!/usr/bin/env python3
"""Check the decoder against what the game showed and held in memory.

Usage: uv run verify.py
"""
import json
from pathlib import Path

import account
import decode

HERE = Path(__file__).parent
count = 0


def check(what, got, want):
    global count
    count += 1
    assert got == want, f"{what}: decoded {got!r}, expected {want!r}"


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
