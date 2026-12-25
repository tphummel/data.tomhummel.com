#!/usr/bin/env python3
"""Say what every non-blank byte of each save is -> data/coverage.json.

Usage: uv run account.py
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
# (start, end, kind) within one half of a file sector
HALF = [(0x000, 0x008, "check"), (0x008, 0x00E, "progress"), (0x00E, 0x1CE, "state"), (0x1CE, 0x224, "progress"),
        (0x225, 0x226, "state"), (0x226, 0x227, "progress"), (0x227, 0x277, "state"), (0x278, 0x279, "state"),
        (0x27A, 0x2D6, "state"), (0x2D6, 0x2ED, "progress"), (0x2F2, 0x2F4, "progress"), (0x305, 0x318, "state"),
        (0x470, 0x800, "progress")]


def kind_in_half(offset):
    return next((k for a, b, k in HALF if a <= offset < b), "unknown")


def classify(data):
    newest = {}
    for s in (1, 2, 3, 0x11, 0x12, 0x13):
        sector = data[s * 0x1000:(s + 1) * 0x1000]
        number = sector[6] | sector[7] << 8
        if sector[:4] == b"M3E0" and number >= newest.get(sector[8], (0, 0))[0]:
            newest[sector[8]] = (number, s)
    live = {s for _, s in newest.values()}
    kinds = []
    for i, byte in enumerate(data):
        if byte in (0, 0xFF):
            kinds.append(None)
            continue
        s, off = divmod(i, 0x1000)
        if s in (0x00, 0x10):
            kind = "check" if off < 0x0C else "progress" if off < 0x1C else "default"
            if s == 0x10 and data[i] == data[off]:
                kind = "copy"
        elif s in (1, 2, 3, 0x11, 0x12, 0x13):
            half, at = divmod(off, 0x800)
            kind = kind_in_half(at)
            if s not in live and kind != "check":
                kind = "old"
            elif half and data[i] == data[i - 0x800] and kind not in ("check", "unknown"):
                kind = "copy"
        else:
            kind = "check" if off < 8 else "unknown"
        kinds.append(kind)
    return kinds


def main():
    out = {}
    for path in sorted((HERE / "input").glob("cart-*.sav")):
        data = path.read_bytes()
        kinds = classify(data)
        unknown = [f"{i:#07x}={data[i]:02x}" for i, k in enumerate(kinds) if k == "unknown"]
        out[path.name] = {"totals": dict(Counter(k for k in kinds if k)), "unknown": unknown}
    (HERE / "data/coverage.json").write_text(json.dumps(out, indent=1) + "\n")
    for name, c in out.items():
        print(name, c["totals"])
        print("  unknown offsets in sector halves:", dict(Counter(f"{int(u.split('=')[0], 16) % 0x800:#x}" for u in c["unknown"])))


if __name__ == "__main__":
    main()
