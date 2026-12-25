#!/usr/bin/env python3
"""Decode a Mario Kart: Super Circuit (USA) cartridge save into data/save.json.

Usage: uv run decode.py [input/mario-kart-super-circuit.sav]
"""
import hashlib, json, struct, sys
from pathlib import Path

HERE = Path(__file__).parent
SECTOR = 0x1000
KEY = 0x2CB4
RECORDS = (0x10, 0x11)
GHOSTS = range(0x20, 0x2C)
LENGTH = {0x10: 0xBF4, 0x11: 0xBF4}


def checksum(data):
    return (sum(struct.unpack(f"<{len(data) // 2}H", data)) & 0xFFFF) ^ KEY


def sectors(data):
    """Every sector that holds a file with a passing checksum."""
    out = []
    for n in range(len(data) // SECTOR):
        raw = data[n * SECTOR:(n + 1) * SECTOR]
        stored, order, writes, ident = struct.unpack_from("<4H", raw)
        if ident not in RECORDS and ident not in GHOSTS:
            continue
        if checksum(raw[2:LENGTH.get(ident, SECTOR)]) == stored:
            out.append({"sector": n, "id": ident, "writes": writes, "order": order, "raw": raw})
    return out


def entry(raw, offset, tables):
    code, time = struct.unpack_from("<HH", raw, offset)
    factory = bool(code & 0x10)
    return {"character": None if factory else tables["characters"][code & 7], "time": time}


def records(raw, tables):
    courses = []
    for i, name in enumerate(tables["tracks"]):
        at = 0x64 + 32 * i
        courses.append({"track": name, "extra": i >= 20, "cup": tables["cups"][i % 20 // 4],
                        "top": [entry(raw, at + 4 * k, tables) for k in range(5)],
                        "lap": entry(raw, at + 20, tables)})

    def cups(trophy_at, rank_at, coins_apply):
        flags = struct.unpack_from("<H", raw, 0xBEC)[0]
        out = []
        for c, cup in enumerate(tables["cups"]):
            row = {"cup": cup}
            for k, cc in enumerate(tables["classes"]):
                trophy, rank = raw[trophy_at + 3 * c + k], raw[rank_at + 3 * c + k]
                row[cc] = {"trophy": None if trophy == 0xFF else tables["trophies"][trophy],
                           "rank": None if rank >= 8 else tables["ranks"][rank]}
                if coins_apply:
                    row[cc]["unlocked"] = not flags >> (3 * c + k) & 1
            out.append(row)
        return out

    return {"courses": courses, "grand_prix": cups(0x28, 0x46, False), "extra_grand_prix": cups(0x37, 0x55, True),
            "saved_grand_prix": bool(raw[0x564])}


def decode(data, tables, source):
    assert len(data) == 0x10000, "not a 64 KiB save"
    files = sectors(data)
    newest = lambda ident: max((f for f in files if f["id"] == ident), key=lambda f: f["writes"], default=None)
    current = newest(0x10) or newest(0x11)
    assert current, "no record file passes its checksum"
    out = records(current["raw"], tables)
    ghosts = []
    for ident in GHOSTS:
        f = newest(ident)
        if not f:
            continue
        code, time = struct.unpack_from("<HH", f["raw"], 8)
        character = tables["characters"][code & 7]
        match = [c for c in out["courses"] if {"character": character, "time": time} in c["top"]]
        ghosts.append({"slot": ident - 0x20, "character": character, "time": time,
                       "track": match[0]["track"] if match else None, "extra": match[0]["extra"] if match else None,
                       "writes": f["writes"]})
    history = []
    older = sorted((f for f in files if f["id"] == current["id"]), key=lambda f: f["writes"])
    for before, after in zip(older, older[1:]):
        a, b = records(before["raw"], tables), records(after["raw"], tables)
        changed = [y["track"] + (" (extra)" if y["extra"] else "")
                   for x, y in zip(a["courses"], b["courses"]) if x != y]
        history.append({"from": before["writes"], "to": after["writes"], "courses": changed,
                        "grand_prix": (a["grand_prix"], a["extra_grand_prix"]) != (b["grand_prix"], b["extra_grand_prix"])})
    return {"source": source, "sha256": hashlib.sha256(data).hexdigest(), "size": len(data),
            "sectors_ok": len(files), "record_writes": current["writes"], **out, "ghosts": ghosts, "history": history}


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "input/mario-kart-super-circuit.sav"
    tables = json.loads((HERE / "data/tables.json").read_text())
    save = decode(path.read_bytes(), tables, path.name)
    (HERE / "data/save.json").write_text(json.dumps(save, indent=1) + "\n")
    print(f"wrote data/save.json: {save['sectors_ok']} sectors, {len(save['ghosts'])} ghosts")


if __name__ == "__main__":
    main()
