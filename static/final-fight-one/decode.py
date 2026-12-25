#!/usr/bin/env python3
"""Decode a Final Fight One (USA) cartridge save into data/save.json.

Usage: uv run decode.py [input/final-fight-one.sav]
"""
import hashlib, json, struct, sys
from pathlib import Path

HERE = Path(__file__).parent
COPY = 0x100
MARKER = 0x55A6


def reorder(data):
    """The EEPROM is read in 8-byte units whose bytes are stored last first."""
    return b"".join(data[i:i + 8][::-1] for i in range(0, len(data), 8))


def checksum(block):
    return -sum(struct.unpack("<127H", block[:254])) & 0xFFFF


def valid(block):
    marker, stored = struct.unpack_from("<HH", block, 0xFC)
    return marker == MARKER and stored == checksum(block)


def number(digits):
    assert all(d < 10 for d in digits), "score digit out of range"
    return int("".join(map(str, digits)))


def entry(block, offset):
    name = block[offset + 8:offset + 14].decode("ascii").rstrip(" \0")
    return {"score": number(block[offset:offset + 8]), "name": name, "character": block[offset + 14]}


def fields(block, tables):
    who = lambda code: tables["characters"][str(code)]
    ranking = [entry(block, 4 + 16 * i) for i in range(5)]
    for r in ranking:
        r["character"] = who(r["character"])
    stage = block[0x6B]
    return {
        "write_count": struct.unpack_from("<H", block, 0)[0],
        "defeated": struct.unpack_from("<H", block, 2)[0],
        "defeated_backup": struct.unpack_from("<I", block, 0x70)[0],
        "ranking": ranking,
        "options": {
            "difficulty": tables["difficulties"][block[0x54]],
            "extend": tables["extends"][block[0x55]],
            "players": block[0x56],
            "stage_select": block[0x57] + 1,
            "area_select": block[0x58],
            "buttons": {key: tables["actions"][block[0x59 + i]] for i, key in enumerate("ABLR")},
            "rapid_punch": bool(block[0x5D]),
            "colours": {who(2 * i): block[0x5E + i] + 1 for i in range(5)},
        },
        "game": {
            "score": number(block[0x63:0x6B]),
            "suspended": stage != 0xFF,
            "stage": None if stage == 0xFF else tables["stages"][stage],
            "continues": block[0x6C],
            "character": who(block[0x6D]),
            "lives": block[0x6E],
        },
    }


def decode(data, tables, source):
    assert len(data) >= 2 * COPY, "too short"
    image = reorder(data[:2 * COPY])
    blocks = [image[:COPY], image[COPY:]]
    good = [i for i, b in enumerate(blocks) if valid(b)]
    assert good, "no copy passes its checksum"
    decoded = {i: fields(blocks[i], tables) for i in good}
    order = sorted(good, key=lambda i: decoded[i]["write_count"], reverse=True)
    current = decoded[order[0]]
    unlocked = sum(current["defeated"] >= t for t in tables["thresholds"])
    return {
        "source": source,
        "sha256": hashlib.sha256(data).hexdigest(),
        "size": len(data),
        "copies_ok": [i in good for i in range(2)],
        "current_copy": order[0],
        **current,
        "unlocked": unlocked,
        "previous": decoded[order[1]] if len(order) > 1 else None,
    }


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/final-fight-one.sav"
    tables = json.loads((HERE / "data/tables.json").read_text())
    save = decode(path.read_bytes(), tables, path.name)
    (HERE / "data/save.json").write_text(json.dumps(save, indent=1) + "\n")
    print(f"wrote data/save.json: {save['defeated']} defeated, top score {save['ranking'][0]['score']}")


if __name__ == "__main__":
    main()
