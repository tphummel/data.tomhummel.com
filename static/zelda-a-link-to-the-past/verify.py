#!/usr/bin/env python3
"""Check data/save.json against the screens, the checksums and the game's own arithmetic.

Usage: uv run verify.py
"""
import json
from pathlib import Path

import decode, layout

HERE = Path(__file__).parent
failures = []


def check(label, got, want):
    if got != want:
        failures.append(f"{label}: got {got!r}, want {want!r}")


def main():
    save = json.loads((HERE / "data/save.json").read_text())
    screen = json.loads((HERE / "input/screen.json").read_text())
    tables = json.loads((HERE / "data/tables.json").read_text())
    for release, name in (("snes", "alttp.srm"), ("gba", "alttp-gba.sav")):
        fresh = decode.decode((HERE / f"input/{name}").read_bytes(), tables, name)
        check(f"{release} save.json is current", fresh, save[release])
        check(f"{release} checksums", [c for c in save[release]["checks"] if not c["ok"]], [])
        check(f"{release} only the first file is published", [f["slot"] for f in save[release]["files"]], [1])
        f, s = save[release]["files"][0], screen[release]
        for key in ("name", "rupees", "bombs", "arrows", "hearts", "heart_pieces_held"):
            check(f"{release} {key}", f[key], s[key])
        for item, key in (("Sword", "sword"), ("Shield", "shield"), ("Mail", "mail")):
            check(f"{release} {key}", f["items"][item], s[key])
        carried = {v for k, v in f["items"].items() if v and k not in ("Sword", "Shield", "Mail")}
        check(f"{release} item screen", sorted(carried), sorted(s["items_shown"]))
        # hearts: three to start, one a boss, one in the Sanctuary chest, one for every four pieces
        done = [x for x in f["locations"] if x["done"]]
        pieces = sum(x["item"] == "Piece of Heart" for x in done)
        bosses = sum(x["kind"] == "boss" for x in done)
        sanctuary = any(x["name"] == "Sanctuary" for x in done)
        check(f"{release} heart containers", f["hearts"], 3 + bosses + sanctuary + pieces // 4)
        check(f"{release} loose pieces", f["heart_pieces_held"], pieces % 4)
    snes = save["snes"]["files"][0]
    check("snes crystals", len(snes["crystals"]), screen["snes"]["crystals"])
    check("snes mirrors identical", save["snes"]["copies"], {"1": True})
    check("gba copies identical", save["gba"]["copies_identical"], True)
    # a file written into the GBA layout must read back unchanged, checksums and all
    srm = (HERE / "input/alttp.srm").read_bytes()
    gba = layout.swap8((HERE / "input/alttp-gba.sav").read_bytes())
    crossed = decode.decode(layout.swap8(layout.snes_into_gba(gba, srm[:0x500])), tables, "crossed")
    check("crossed checksums", [c for c in crossed["checks"] if not c["ok"]], [])
    got = crossed["files"][0]
    for key in ("items", "rupees", "hearts", "pendants", "crystals", "locations", "rooms", "bottles", "dungeons"):
        check(f"crossed {key}", got[key], snes[key])
    if failures:
        raise SystemExit("\n".join(failures))
    print("all checks pass")


if __name__ == "__main__":
    main()
