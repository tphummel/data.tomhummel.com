#!/usr/bin/env python3
"""Check the decoded save against the screens and against itself.

Usage: uv run verify.py
"""
import json
from pathlib import Path

import account, decode

HERE = Path(__file__).parent
SCREEN = json.loads((HERE / "input/screen.json").read_text())
ROM = json.loads((HERE / "data/tables.json").read_text())
failures = []


def check(what, got, want):
    if got != want:
        failures.append(f"{what}: got {got!r}, want {want!r}")


def crafted(data):
    """A copy of the save with values chosen to exercise what the real one leaves empty."""
    a = bytearray(data)

    def seal(o, n):
        a[o + 1] = 0xCB
        a[o] = sum(a[o + 1:o + n]) & 0xFF

    def name(i, codes):
        a[0x10 + 8 * i:0x18 + 8 * i] = bytes(codes)
        a[0x40 + i] = sum(c != 0x7F for c in codes)

    name(1, [0x9A, 0x9B, 0x9C, 0x9D, 0x9E, 0xA0, 0xA1, 0xA9])
    name(2, [0x80, 0x81, 0x8F, 0x90, 0x98, 0x99, 0x7F, 0x7F])
    p = decode.PROFILES[0]
    a[p + 2] = 1
    a[p + 3:p + 6] = bytes([0x11, 0, 0])
    a[p + 7:p + 9] = (12345).to_bytes(2, "little")
    a[p + 9:p + 0x6D] = bytes(100)
    for k, v in enumerate((1, 3, 2, 1, 5, 6, 7, 8, 40, 100)):
        a[p + 9 + 2 * k:p + 11 + 2 * k] = v.to_bytes(2, "little")
    seal(p, 0x80)
    for o in (0x1180 + 3 * 38, 0x1300 + 0x180 * 2 + 5 * 38):
        a[o + 2:o + 26] = a[0x10:0x28]
        for k, v in enumerate(("00012345", "00002222", "00000333")):
            a[o + 26 + 4 * k:o + 30 + 4 * k] = bytes.fromhex(v)
        seal(o, 38)
    return bytes(a)


def rows(save, mode, level, height=None):
    return next(t["rows"] for t in save["tables"] if (t["mode"], t["level"], t["height"]) == (mode, level, height))


def main():
    data = (HERE / "input/cart1.sav").read_bytes()
    save = decode.decode(data, ROM, "cart1.sav")
    seen, first, g = SCREEN["cart1"], save["profiles"][0], save["last_game"]
    for k, v in seen["profile 1"].items():
        check(f"profile 1 {k}", first[k], v)
    check("Marathon level 0", [[r["name"], r["score"]] for r in rows(save, "Marathon", 0)], seen["Marathon level 0"])
    for k, v in seen["continued game (resume flag set on a copy)"].items():
        check(f"continued {k}", g[k], v)

    # the save agrees with itself
    vs = save["vs_records"][0]["totals"]
    check("VS record pieces = history", vs["pieces"], sum(h["pieces"] for h in first["history"]))
    check("VS record time = history", vs["ticks"], sum(h["ticks"] for h in first["history"]))
    check("score = clears + soft drop", g["score"], g["clear_points"] + g["soft_drop"])
    check("binary and displayed score", g["score"], g["score_shown"])
    check("lines = clears", g["lines"], sum(n * i for i, n in enumerate(g["clears"].values(), 1)))
    check("queue is from the ROM's order", g["queue_start"] is not None, True)
    check("unfinished game not in history", g["recorded_in_history"], False)
    for i in range(10):
        check(f"board row width {i}", len(g["board"][i]), 10)

    made = decode.decode(crafted(data), ROM, "crafted")
    want = SCREEN["crafted"]
    for k in ("power_shown", "total_lines", "percentages"):
        check(f"crafted {k}", made["profiles"][0][k], want[k])
    check("crafted names", made["names"][:3], want["names"])
    check("crafted Ultra", [r["score"] for r in rows(made, "Ultra", 3)], want["Ultra level 3"])
    check("crafted 40 Lines", rows(made, "40 Lines", 5, 2)[0]["time"], want["40 Lines level 5 height 2 first place"])

    second = decode.examine_unformatted((HERE / "input/cart2.sav").read_bytes())
    check("cart 2 has no header", second["header_present"], False)
    check("cart 2 valid blocks", second["blocks_passing"], 0)
    check("every byte has one kind", sum(account.account(data)["totals"].values()), decode.SIZE)
    check("save.json is current", json.loads((HERE / "data/save.json").read_text())["last_game"], g)

    print("\n".join(failures) or "all checks pass")
    raise SystemExit(bool(failures))


if __name__ == "__main__":
    main()
