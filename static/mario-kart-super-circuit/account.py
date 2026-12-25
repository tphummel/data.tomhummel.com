#!/usr/bin/env python3
"""Class every byte of the save and write data/coverage.json."""
import json, struct, sys
from pathlib import Path

from decode import SECTOR, sectors

HERE = Path(__file__).parent
KINDS = {"progress": "Current records, trophies and ghost headers, decoded", "check": "Sector headers and checksums",
         "copy": "Second record file and older generations", "replay": "Ghost driving data, not decoded",
         "other": "Record-file bytes with no field named here", "blank": "Zero or 0xFF"}


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/mario-kart-super-circuit.sav"
    data = path.read_bytes()
    files = sectors(data)
    current = max((f for f in files if f["id"] == 0x10), key=lambda f: f["writes"])["sector"]
    named = [(0x28, 0x64), (0x64, 0x564), (0xBEC, 0xBEE)]
    totals = dict.fromkeys(KINDS, 0)
    kind_of = {f["sector"]: f["id"] for f in files}
    for i, value in enumerate(data):
        sector, at = divmod(i, SECTOR)
        ident = kind_of.get(sector)
        if value in (0, 0xFF):
            kind = "blank"
        elif ident is None:
            kind = "other"
        elif at < 8:
            kind = "check"
        elif ident >= 0x20:
            kind = "progress" if at < 0x14 else "replay"
        elif sector != current:
            kind = "copy"
        elif any(a <= at < b for a, b in named):
            kind = "progress"
        else:
            kind = "other"
        totals[kind] += 1
    rows = [{"sector": f["sector"], "id": f"0x{f['id']:02X}", "writes": f["writes"],
             "content": "Records" if f["id"] < 0x20 else f"Ghost slot {f['id'] - 0x20}"} for f in files]
    (HERE / "data/coverage.json").write_text(json.dumps({"kinds": KINDS, "totals": totals, "sectors": rows}, indent=1) + "\n")
    print(totals)


if __name__ == "__main__":
    main()
