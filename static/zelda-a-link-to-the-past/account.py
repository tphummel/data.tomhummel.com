#!/usr/bin/env python3
"""Say what every byte that is neither 0x00 nor 0xFF is, into data/coverage.json.

Usage: uv run account.py
"""
import json
from pathlib import Path

import layout

HERE = Path(__file__).parent
KINDS = {"progress": "Read and reported", "check": "Checksums and markers", "copy": "Second copy of a decoded part",
         "state": "Working state, meaning only partly known", "unknown": "Not identified"}
# (start, end, name, kind) inside one SNES file
SNES = [(0, 0x280, "Room flags", "progress"), (0x280, 0x340, "Overworld flags", "progress"),
        (0x340, 0x38A, "Items, counters and dungeon fields", "progress"),
        (0x3C5, 0x3CD, "Story progress", "progress"), (0x3CD, 0x3D9, "Follower's saved position", "state"),
        (0x3D9, 0x3E5, "Name", "progress"), (0x3E5, 0x3E7, "Marker 0x55AA", "check"),
        (0x3E7, 0x407, "Games-played counters", "progress"), (0x4FE, 0x500, "Checksum", "check")]
GBA_HEAD = [(0x488, 0x48E, "Name", "progress"), (0x4A4, 0x4A6, "Text speed and backlight", "progress")]


def regions():
    snes = [(0x500 * k + a, 0x500 * k + b, f"File {k + 1}: {n}", c) for k in range(3) for a, b, n, c in SNES]
    snes += [(0xF00, 0x1E00, "Mirror of the three files", "copy"), (0x1FFE, 0x2000, "Which file is in use", "state")]
    gba = [(0, 0x20, "Header text", "check"), (0x20, 0x100, "Block checksums and Four Swords record", "check")]
    for k in range(3):
        base = 0x100 + 0x500 * k
        known = [(g, g + n) for g, _, n in layout.gba_map()]
        gba += [(base + a, base + b, f"File {k + 1}: " + ("room flags" if a == 0 and b > 0x200 else "items, flags and counters"),
                 "progress") for a, b in known]
        gba += [(base + a, base + b, f"File {k + 1}: {n}", c) for a, b, n, c in GBA_HEAD]
        gba += [(base, base + 0x480, f"File {k + 1}: saved place, story and counters", "state"),
                (base + 0x480, base + 0x500, f"File {k + 1}: header, other fields", "unknown")]
    gba += [(0x1000, 0x2000, "Second copy of the whole save", "copy")]
    return {"SNES": snes, "GBA": gba}


def account(data, table):
    """{(name, kind): bytes} for the non-blank bytes; earlier regions win."""
    seen = {}
    for i, b in enumerate(data):
        if b in (0, 0xFF):
            continue
        name, kind = next(((n, k) for a, z, n, k in table if a <= i < z), ("Elsewhere", "unknown"))
        seen[name, kind] = seen.get((name, kind), 0) + 1
    return seen


def main():
    out = {"kinds": KINDS}
    for release, name in (("SNES", "alttp.srm"), ("GBA", "alttp-gba.sav")):
        data = (HERE / f"input/{name}").read_bytes()
        if release == "GBA":
            data = layout.swap8(data)
        seen = account(data, regions()[release])
        merged = {}
        for key, n in seen.items():
            merged[key] = merged.get(key, 0) + n
        assert sum(merged.values()) == sum(b not in (0, 0xFF) for b in data)
        out[release] = {"regions": [{"name": n, "kind": k, "bytes": c} for (n, k), c in sorted(merged.items())],
                        "totals": {k: sum(c for (_, kk), c in merged.items() if kk == k) for k in KINDS}}
    (HERE / "data/coverage.json").write_text(json.dumps(out, indent=1))
    print({r: out[r]["totals"] for r in ("SNES", "GBA")})


if __name__ == "__main__":
    main()
