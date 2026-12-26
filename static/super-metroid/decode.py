#!/usr/bin/env python3
"""Decode Super Metroid cartridge saves (8 KiB .srm) into data/save.json.

Usage: uv run decode.py
"""
import base64, hashlib, json, struct
from pathlib import Path

HERE = Path(__file__).parent
SIZE = 0x2000
SLOT_AT = (0x10, 0x66C, 0xCC8)
SLOT_SIZE = 0x65C
FLAG_AT, SELECTED_AT = 0x1FE0, 0x1FEC
ITEM_BITS = [(0x0004, "Morphing Ball"), (0x1000, "Bombs"), (0x0002, "Spring Ball"), (0x0001, "Varia Suit"),
             (0x0020, "Gravity Suit"), (0x0100, "Hi-Jump Boots"), (0x0200, "Space Jump"), (0x0008, "Screw Attack"),
             (0x2000, "Speed Booster"), (0x4000, "Grappling Beam"), (0x8000, "X-Ray Scope")]
BEAM_BITS = [(0x1000, "Charge Beam"), (0x0002, "Ice Beam"), (0x0001, "Wave Beam"), (0x0004, "Spazer"),
             (0x0008, "Plasma Beam")]
BUTTONS = {0x0080: "A", 0x8000: "B", 0x0040: "X", 0x4000: "Y", 0x0020: "L", 0x0010: "R", 0x2000: "Select",
           0x1000: "Start"}
ACTIONS = ["Shot", "Jump", "Dash", "Item cancel", "Item select", "Aim down", "Aim up"]
EVENTS = ["Zebes is awake", "The giant Metroid drained a Sidehopper", "Mother Brain's glass case is broken",
          "Zebetite count, bit 0", "Zebetite count, bit 1", "Zebetite count, bit 2", "Phantoon statue greyed",
          "Ridley statue greyed", "Draygon statue greyed", "Kraid statue greyed", "The way into Tourian is open",
          "The glass tube in Maridia is broken", "A Chozo statue has lowered the acid in Lower Norfair",
          "Shaktool has cleared its path", "The self-destruct is running", "The animals are saved",
          "First Metroid room cleared", "Second Metroid room cleared", "Third Metroid room cleared",
          "Fourth Metroid room cleared", "Unused", "Outran the rising lava after Speed Booster"]
# (area, bit) -> boss
BOSSES = [("Bomb Torizo", 0, 4), ("Spore Spawn", 1, 2), ("Kraid", 1, 1), ("Crocomire", 2, 2), ("Phantoon", 3, 1),
          ("Botwoon", 4, 2), ("Draygon", 4, 1), ("Golden Torizo", 2, 4), ("Ridley", 2, 1), ("Mother Brain", 5, 2),
          ("Ridley on the space colony", 6, 1)]


def word(data, at):
    return struct.unpack_from("<H", data, at)[0]


def bits(block):
    return [i for i in range(len(block) * 8) if block[i >> 3] >> (i & 7) & 1]


def checksums(data, n):
    """(computed, stored copies that agree with it) for one slot."""
    total = sum(word(data, SLOT_AT[n] + i) for i in range(0, SLOT_SIZE, 2)) & 0xFFFF
    stored = [word(data, 2 * n), word(data, 0x1FF0 + 2 * n)]
    inverse = [word(data, 8 + 2 * n), word(data, 0x1FF8 + 2 * n)]
    return total, stored, sum(s == total and i == total ^ 0xFFFF for s, i in zip(stored, inverse))


def explored_maps(slot, tables):
    """256 bytes per area: the map squares the save keeps, as hex."""
    packed = slot[0x15C:]
    out = []
    for area in tables["map_packing"]:
        full = bytearray(256)
        for n, offset in enumerate(area["offsets"]):
            full[offset] = packed[area["packed"] + n]
        out.append(full.hex())
    return out


def decode_slot(data, n, tables):
    slot = data[SLOT_AT[n]:SLOT_AT[n] + SLOT_SIZE]
    total, stored, good = checksums(data, n)
    out = {"slot": "ABC"[n], "offset": SLOT_AT[n], "checksum": f"{total:04X}",
           "stored_checksum": f"{stored[0]:04X}", "copies_ok": good}
    if not any(slot):
        return dict(out, state="empty")
    w = lambda at: word(slot, at)
    items, beams = w(0x02), w(0x06)
    frames, seconds, minutes, hours = (w(0x38 + 2 * i) for i in range(4))
    out["state"] = "ok" if good else "damaged"
    out["time"] = {"hours": hours, "minutes": minutes, "seconds": seconds, "frames": frames,
                   "text": f"{hours}:{minutes:02}:{seconds:02}"}
    out["energy"] = {"current": w(0x20), "maximum": w(0x22)}
    out["ammo"] = {name: {"current": w(0x24 + 4 * i), "maximum": w(0x26 + 4 * i)}
                   for i, name in enumerate(["Missiles", "Super Missiles", "Power Bombs"])}
    out["reserve"] = {"current": w(0x34), "maximum": w(0x32), "mode": {0: "not owned", 1: "auto", 2: "manual"}
                      .get(w(0x1E), str(w(0x1E)))}
    out["items"] = [name for bit, name in ITEM_BITS if beams is not None and w(0x02) & bit]
    out["switched_off"] = ([name for bit, name in ITEM_BITS if items & bit and not w(0x00) & bit]
                           + [name for bit, name in BEAM_BITS if beams & bit and not w(0x04) & bit])
    out["beams"] = [name for bit, name in BEAM_BITS if beams & bit]
    out["percent"] = ((w(0x22) - 99) // 100 + w(0x26) // 5 + w(0x2A) // 5 + w(0x2E) // 5 + w(0x32) // 100
                      + len(out["items"]) + len(out["beams"]))
    out["buttons"] = {a: BUTTONS.get(w(0x10 + 2 * i), f"0x{w(0x10 + 2 * i):04X}") for i, a in enumerate(ACTIONS)}
    out["options"] = {"Japanese text": bool(w(0x40)), "Moonwalk": bool(w(0x42)), "Automatic item cancel": bool(w(0x48))}
    out["events"] = [i for i in bits(slot[0x60:0x63])]
    out["bosses"] = [name for name, area, bit in BOSSES if slot[0x68 + area] & bit]
    out["opened_orbs"] = bits(slot[0x70:0xB0])
    out["item_bits"] = bits(slot[0xB0:0xF0])
    out["door_bits"] = bits(slot[0xF0:0x130])
    out["save_stations_used"] = [bits(slot[0x138 + 2 * a:0x13A + 2 * a]) for a in range(8)]
    out["map_stations"] = [bool(slot[0x148 + a]) for a in range(7)]
    out["game_state"] = w(0x154)
    out["station"] = {"index": w(0x156), "area": w(0x158)}
    out["items_loaded_counter"] = w(0x15A)
    out["map"] = explored_maps(slot, tables)
    return out


def decode_cart(data, tables, name):
    data = bytes(data)
    assert len(data) >= SIZE, "too short"
    data = data[:SIZE]
    slots = [decode_slot(data, n, tables) for n in range(3)]
    assert any(s.get("copies_ok") for s in slots) or data[FLAG_AT:FLAG_AT + 12] == b"supermetroid", "no save"
    chosen = word(data, SELECTED_AT)
    return {"source": name, "sha256": hashlib.sha256(data).hexdigest(),
            "completed": data[FLAG_AT:FLAG_AT + 12] == b"supermetroid",
            "selected": "ABC"[chosen] if chosen < 3 and word(data, SELECTED_AT + 2) == chosen ^ 0xFFFF else None,
            "slots": slots}


def main():
    tables = json.loads((HERE / "data/tables.json").read_text())
    carts = [decode_cart(p.read_bytes(), tables, p.name) for p in sorted((HERE / "input").glob("*.srm"))]
    (HERE / "data/save.json").write_text(json.dumps({"carts": carts}, indent=1) + "\n")
    for c in carts:
        print(c["source"], "completed" if c["completed"] else "", "selected", c["selected"])
        for s in c["slots"]:
            if s["state"] == "empty":
                print(" ", s["slot"], "empty")
                continue
            print(" ", s["slot"], s["state"], s["time"]["text"], f'{s["percent"]}%', s["energy"], s["ammo"], s["reserve"])
            print("    ", s["items"], s["beams"], "off:", s["switched_off"])
            print("    ", s["bosses"], [EVENTS[e] for e in s["events"]])
            print("     items", len(s["item_bits"]), "orbs", len(s["opened_orbs"]), "doors", len(s["door_bits"]),
                  "station", s["station"], "state", s["game_state"], "ctr", s["items_loaded_counter"], s["buttons"], s["options"])
            print("     saves", s["save_stations_used"], "maps", s["map_stations"])


if __name__ == "__main__":
    main()
