#!/usr/bin/env python3
"""Account for every byte of each 8 KiB save that is neither 0x00 nor 0xFF -> data/coverage.json.

Usage: uv run account.py
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
KINDS = {"progress": "Progress and records", "settings": "Settings and working state",
         "check": "Checksums, inverses and their second copies", "leftover": "Never written by the game"}
# (start, end, name, kind) inside each 0x65C-byte file.
SLOT = [(0x00, 0x10, "Items and beams", "progress"), (0x10, 0x1E, "Controller layout", "settings"),
        (0x1E, 0x40, "Energy, ammunition and clock", "progress"), (0x40, 0x60, "Options and working values", "settings"),
        (0x60, 0x70, "Events and bosses", "progress"), (0x70, 0xB0, "Opened Chozo orbs", "progress"),
        (0xB0, 0xF0, "Collected items", "progress"), (0xF0, 0x138, "Opened doors", "progress"),
        (0x138, 0x150, "Save and map stations", "progress"), (0x150, 0x156, "Game state", "settings"),
        (0x156, 0x15A, "Where the file resumes", "progress"), (0x15A, 0x15C, "Item-load counter", "settings"),
        (0x15C, 0x2A3, "Explored maps", "progress"), (0x2A3, 0x65C, "Unused tail of the file", "leftover")]
REGIONS = [(0x0000, 0x0010, "Checksums", "check")] + [
    (base + a, base + b, f"File {letter}: {name}", kind)
    for letter, base in zip("ABC", (0x10, 0x66C, 0xCC8)) for a, b, name, kind in SLOT
] + [(0x1324, 0x1FE0, "Space after the three files", "leftover"),
     (0x1FE0, 0x1FEC, "Game completion flag", "progress"), (0x1FEC, 0x1FF0, "Last file chosen", "settings"),
     (0x1FF0, 0x2000, "Second copy of the checksums", "check")]


def account(data):
    totals, rows, covered = {k: 0 for k in KINDS}, [], 0
    for start, end, name, kind in REGIONS:
        assert start == covered, name
        covered = end
        n = sum(b not in (0, 0xFF) for b in data[start:end])
        totals[kind] += n
        if n:
            rows.append({"name": name, "offset": start, "size": end - start, "kind": kind, "bytes": n})
    assert covered == len(data)
    return {"totals": totals, "regions": rows}


def main():
    out = {"kinds": KINDS, "carts": {p.name: account(p.read_bytes()) for p in sorted((HERE / "input").glob("*.srm"))}}
    (HERE / "data/coverage.json").write_text(json.dumps(out, indent=1) + "\n")
    for name, c in out["carts"].items():
        print(name, c["totals"])


if __name__ == "__main__":
    main()
