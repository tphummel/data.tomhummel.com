#!/usr/bin/env python3
"""Read the tables the decoder needs from the ROM into data/tables.json.

Usage: uv run tables.py ROM.gbc

Offsets are the labels in KarisaAdvynia/smbdx-disasm, which assembles to this exact ROM.
"""
import hashlib
import json
import sys
from pathlib import Path

import decode

HERE = Path(__file__).parent
ROM_SHA256 = "db81dd4acbd0c7a3b9004f169ee278450c764c842ae777abd28073fbedf4078b"


def at(bank, address):
    return bank * 0x4000 + address - 0x4000


def main():
    rom = Path(sys.argv[1]).read_bytes()
    if hashlib.sha256(rom).hexdigest() != ROM_SHA256:
        sys.exit("not the USA/Europe 1.1 ROM these offsets are for")
    word = lambda a, n=2: int.from_bytes(rom[a:a + n], "little")
    defaults = at(7, 0x58ED)
    calendar = at(7, 0x56A1)
    tables = {
        "rom_sha256": ROM_SHA256,
        "frames_per_second": 4194304 / 70224,
        # HighScoreTargets, 11:6FDB. Stored as shown, unlike the scores in the save.
        "targets": [word(at(0x11, 0x6FDB) + 3 * i, 3) * 10 for i in range(32)],
        "ranking_defaults": [
            {"name": decode.name_text(rom[defaults + 12 * i:defaults + 12 * i + 12]),
             "score": word(defaults + 120 + 3 * i, 3) * 10, "level": decode.level(rom[defaults + 150 + i])}
            for i in range(10)],
        "race_times": [word(at(7, 0x5C26) + 2 * i) for i in range(8)],
        # Data075C16: where each course's race ends.
        "race_goals": [word(at(7, 0x5C16) + 2 * i) for i in range(8)],
        # Data1368AC, BC and CC: the Boo changes colour for a best time under each, in turn.
        "boo_limits": [[word(at(0x13, a) + 2 * i) for a in (0x68AC, 0x68BC, 0x68CC)] for i in range(8)],
        "calendar_defaults": [f"{rom[a] << 8 | rom[a + 1]:04}-{rom[a + 2]:02}-{rom[a + 3]:02}"
                              for a in range(calendar, calendar + 56, 4) if rom[a] or rom[a + 1]],
        "captions": [decode.caption(rom[at(0x0B, 0x62F0) + 108 * i:at(0x0B, 0x62F0) + 108 * (i + 1)])
                     for i in range(decode.CAPTION_COUNT)],
    }
    (HERE / "data/tables.json").write_text(json.dumps(tables, indent=1) + "\n")
    print("wrote data/tables.json")


if __name__ == "__main__":
    main()
