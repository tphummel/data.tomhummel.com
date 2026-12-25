#!/usr/bin/env python3
"""Cache the one table the decoder needs from the ROM.

Usage: uv run tables.py --rom GAME.gb      -> data/tables.json
"""
import argparse, hashlib, json
from pathlib import Path

HERE = Path(__file__).parent
QUEUE_TABLE = 0x5DCA  # bank 1: the piece order the game copies into its queue


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", required=True)
    rom = Path(ap.parse_args().rom).read_bytes()
    table = list(rom[QUEUE_TABLE:QUEUE_TABLE + 0x70])
    assert set(table) == set(range(7)), "not the expected ROM"
    (HERE / "data/tables.json").write_text(json.dumps(
        {"rom_sha256": hashlib.sha256(rom).hexdigest(), "queue_table": table}) + "\n")


if __name__ == "__main__":
    main()
