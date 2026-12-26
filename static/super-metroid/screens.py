#!/usr/bin/env python3
"""Play each save in snes9x (via emu.c): capture the report's screenshots and read every file back
from the game's working memory into input/ram.json.

Usage: uv run screens.py --rom GAME.sfc --emu ./emu --core snes9x_libretro.so

Works on temporary copies of the save. The damaged file (cartridge 2, file C) is loaded from a copy
with its one flipped bit put back; on the unaltered save the game shows it as NO DATA.
"""
import argparse, json, struct, subprocess, tempfile, zlib
from pathlib import Path

HERE = Path(__file__).parent
REPAIR = {("cart-2.srm", 2): [(0xCC8 + 0x3C1, 0x04)]}  # (cartridge, slot): (offset, bit to flip back)
# Work RAM address and length of the values compared.
RAM = {"equipment": (0x09A2, 0x48), "time": (0x09DA, 8), "events": (0xD820, 3), "bosses": (0xD828, 7),
       "item_bits": (0xD870, 0x40), "door_bits": (0xD8B0, 0x40), "save_stations": (0xD8F8, 16),
       "map_stations": (0xD908, 7), "area": (0x079F, 2), "explored_current_area": (0x07F7, 0x100)}
BOOT = ["run 600", "tap START 6 200", "tap START 6 200"]
# From the file list: the option menu, the planet, the area map, then into the save room.
LOAD = ["tap A 6 200", "tap A 6 250", "tap A 6 400", "tap A 6 500", "run 600"]


def png(ppm, out):
    """Convert an emulator PPM to a PNG, doubling each pixel."""
    head = ppm.read_bytes().split(b"\n", 3)
    w, h = map(int, head[1].split())
    px = head[3]
    raw = b"".join((b"\0" + b"".join(px[i:i + 3] * 2 for i in range(y * w * 3, (y + 1) * w * 3, 3))) * 2
                   for y in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    out.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * 2, h * 2, 8, 2, 0, 0, 0))
                    + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def run(args, save, commands, tmp):
    (tmp / "play.srm").write_bytes(save)
    subprocess.run([str(Path(args.emu).resolve()), str(Path(args.core).resolve()), str(Path(args.rom).resolve()),
                    "play.srm"], input="".join(c + "\n" for c in commands), text=True, cwd=tmp, check=True,
                   timeout=600, capture_output=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", required=True)
    ap.add_argument("--emu", required=True)
    ap.add_argument("--core", required=True)
    args = ap.parse_args()
    (HERE / "screens").mkdir(exist_ok=True)
    ram = {}
    for path in sorted((HERE / "input").glob("*.srm")):
        data = path.read_bytes()
        chosen = struct.unpack_from("<H", data, 0x1FEC)[0]
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            run(args, data, BOOT + ["shot files.ppm"], tmp)
            png(tmp / "files.ppm", HERE / f"screens/{path.stem}-files.png")
        for slot in range(3):
            save = bytearray(data)
            for offset, bit in REPAIR.get((path.name, slot), []):
                save[offset] ^= bit
            move = slot - chosen
            steps = ["tap DOWN 4 30" if move > 0 else "tap UP 4 30"] * abs(move)
            shots = path.stem == "cart-2" and slot == 2
            commands = BOOT + steps + LOAD[:3] + (["shot map.ppm"] if shots else []) + LOAD[3:] + ["dump ram.bin"]
            if shots:
                commands += ["shot ingame.ppm", "tap START 4 120", "tap R 6 150", "shot equipment.ppm"]
            with tempfile.TemporaryDirectory() as tmp:
                tmp = Path(tmp)
                run(args, bytes(save), commands, tmp)
                memory = (tmp / "ram.bin").read_bytes()
                ram[f"{path.name} {'ABC'[slot]}"] = {k: memory[a:a + n].hex() for k, (a, n) in RAM.items()}
                if shots:
                    for name in ("map", "ingame", "equipment"):
                        png(tmp / f"{name}.ppm", HERE / f"screens/{name}.png")
            print(path.name, "ABC"[slot])
    (HERE / "input/ram.json").write_text(json.dumps(ram, indent=1) + "\n")


if __name__ == "__main__":
    main()
