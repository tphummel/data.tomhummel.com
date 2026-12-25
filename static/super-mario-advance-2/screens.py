#!/usr/bin/env python3
# /// script
# dependencies = ["pillow"]
# ///
"""Capture the report's screenshots and overworld maps by running the game in mGBA.

Usage: uv run screens.py --rom GAME.gba --emu ./emu   (build emu first, see emu.c)

Works on temporary copies. Writes screens/*.png, maps/*.png and data/positions.json.
Two kinds of altered save are used, only for the maps:
  - every exit but one marked found, to draw the full overworld and read where levels sit;
  - that save with the player moved into each map region, to read its colours.
"""
import argparse
import json
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

from decode import file_checksum, reorder

HERE = Path(__file__).parent
SAVE = HERE / "input/super-mario-advance-2.sav"
TITLE = ["run 300"]
FILES = TITLE + ["tap START 6 180", "tap A 6 180", "tap A 6 180", "tap A 6 240"]
# A level in each map region, used to move there: region -> level.
REGIONS = {1: 0x29, 2: 0x3E, 3: 0x44, 4: 0x3A, 5: 0x4E, 6: 0x58}
# Each region's corner inside the 512x512 region tilemap.
CROPS = {1: (0, 0), 4: (240, 0), 2: (0, 168), 5: (240, 168), 3: (0, 336), 6: (240, 336)}


def run(args, save, commands):
    """Run commands on a copy of `save`; returns (stdout, {name: bytes of files made})."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        shutil.copyfile(args.rom, tmp / "game.gba")
        (tmp / "play.sav").write_bytes(save)
        out = subprocess.run([str(Path(args.emu).resolve()), "game.gba", "play.sav"],
                             input="\n".join(commands).encode() + b"\n", cwd=tmp, check=True,
                             capture_output=True, timeout=600).stdout.decode()
        return out, {p.name: p.read_bytes() for p in tmp.iterdir() if p.suffix in (".ppm", ".bin", ".sav")}


def peeks(out):
    """{address: bytes} from the output of peek commands."""
    found = {}
    for line in out.splitlines():
        parts = line.split()
        if parts and len(parts[0]) == 8:
            found[int(parts[0], 16)] = bytes(int(x, 16) for x in parts[1:])
    return found


def shot(files, name, out):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "a.ppm"
        path.write_bytes(files[name])
        image = Image.open(path)
        image.resize((image.width * 2, image.height * 2), Image.NEAREST).save(out, optimize=True)


def altered(edit):
    """The save with file A's block changed by edit(block), checksummed, in both copies."""
    data = bytearray(reorder(SAVE.read_bytes()))
    block = bytearray(data[0x100:0x1F0])
    edit(block)
    struct.pack_into("<H", block, 4, file_checksum(bytes(block)))
    data[0x100:0x1F0] = data[0x280:0x370] = block
    return reorder(bytes(data))


def reveal(block):
    block[6:0x66] = bytes([0x8F]) * 0x60
    block[0xB2:0xC0] = b"\xff" * 14
    block[0xD4] = 0xF0
    block[0xD5] = block[0xE6] = 95   # 96 would start the ending scene


def move(region, level, x, y):
    def edit(block):
        reveal(block)
        for at, value in ((0x8C, x), (0x8E, x), (0x90, y), (0x92, y), (0x94, x // 16),
                          (0x96, x // 16), (0x98, y // 16), (0x9A, y // 16), (0xA0, level)):
            struct.pack_into("<H", block, at, value)
        block[0xDE] = region
    return edit


def overworld(args, save, menu_downs):
    """RAM, video memory and tile pointers on the map of one file."""
    commands = FILES + ["tap DOWN 6 30"] * menu_downs + [
        "tap A 6 400", "dump ew.bin", "peek 0x06000000 16384", "peek 0x03004460 2048",
        "peek 0x05000000 512"]
    out, files = run(args, save, commands)
    memory = peeks(out)
    return files["ew.bin"], memory[0x06000000], memory[0x03004460], memory[0x05000000]


def colours(palette):
    return [tuple((v >> s & 31) * 255 // 31 for s in (0, 5, 10)) + (255,)
            for v in struct.unpack("<256H", palette)]


def draw(image, vram, palette, entry, x, y):
    number, bank = entry & 0x3FF, entry >> 12
    for ty in range(8):
        for tx in range(8):
            sx = 7 - tx if entry & 0x400 else tx
            sy = 7 - ty if entry & 0x800 else ty
            byte = vram[number * 32 + sy * 4 + sx // 2]
            colour = byte >> 4 if sx & 1 else byte & 15
            if colour:
                image.putpixel((x + tx, y + ty), palette[bank * 16 + colour])


def render_map(rom, ew, vram, pointers, palette, half):
    """Half 0 is the main map, half 1 the six smaller regions. Terrain, then paths."""
    image = Image.new("RGBA", (512, 512), palette[0])
    for quarter in range(4):
        left, top = quarter % 2 * 256, quarter // 2 * 256
        base = 0xD800 + half * 0x2000 + quarter * 0x800
        for i in range(1024):
            draw(image, vram, palette, struct.unpack_from("<H", ew, base + 2 * i)[0],
                 left + i % 32 * 8, top + i // 32 * 8)
        for i in range(256):
            tile = ew[0x2800 + (half * 4 + quarter) * 0x100 + i]
            at = struct.unpack_from("<I", pointers, 4 * tile)[0]
            source, offset = (rom, at & 0x1FFFFFF) if at >> 24 == 8 else (ew, at & 0x3FFFF)
            for k, entry in enumerate(struct.unpack_from("<4H", source, offset)):
                draw(image, vram, palette, entry, left + i % 16 * 16 + k // 2 * 8,
                     top + i // 16 * 16 + k % 2 * 8)
    return image


def region_of(x, y):
    """Region number of a point in the 512x512 region tilemap."""
    return next(r for r, (cx, cy) in CROPS.items() if cx <= x < cx + 240 + 16 * (cx > 0) and cy <= y < cy + 168 + 8 * (cy > 300))


def positions_from(ew):
    """{level: [region, x, y]} from the map's table of level numbers, built at load."""
    found = {}
    for quarter in range(8):
        for i in range(256):
            level = ew[0x3000 + quarter * 256 + i]
            if level:
                x = quarter % 2 * 256 + i % 16 * 16 + 8
                y = quarter % 4 // 2 * 256 + i // 16 * 16 + 8
                if quarter < 4:
                    found[level] = [0, x, y]
                else:
                    region = region_of(x, y)
                    found[level] = [region, x - CROPS[region][0], y - CROPS[region][1]]
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", required=True)
    ap.add_argument("--emu", required=True)
    args = ap.parse_args()
    rom = Path(args.rom).read_bytes()
    for folder in ("screens", "maps"):
        (HERE / folder).mkdir(exist_ok=True)

    # Screenshots, all of the save as it is.
    real = SAVE.read_bytes()
    out, files = run(args, real, TITLE + ["tap START 6 180", "shot title.ppm", "tap A 6 180",
                     "tap A 6 180", "tap A 6 240", "tap DOWN 6 30", "shot files.ppm", "tap A 6 400",
                     "shot map.ppm", "state map.st", "tap SELECT 6 166", "shot status.ppm",
                     "restore map.st", "tap A 6 420", "shot ingame.ppm"])
    for name in ("title", "files", "map", "status", "ingame"):
        shot(files, name + ".ppm", HERE / f"screens/{name}.png")

    # Colours of each map region, and level positions, from altered saves.
    ew, _, _, main_palette = overworld(args, altered(reveal), 0)
    positions = positions_from(ew)
    (HERE / "data/positions.json").write_text(json.dumps(positions, sort_keys=True) + "\n")
    palettes = {0: colours(main_palette)}
    for region, level in REGIONS.items():
        _, x, y = positions[level]
        _, _, _, palette = overworld(args, altered(move(region, level, x + CROPS[region][0], y + CROPS[region][1])), 0)
        palettes[region] = colours(palette)

    def save_maps(label, ew, vram, pointers, regions):
        main = render_map(rom, ew, vram, pointers, palettes[0], 0)
        main.convert("P", palette=Image.ADAPTIVE).save(HERE / f"maps/{label}-0.png", optimize=True)
        for region in regions:
            x, y = CROPS[region]
            picture = render_map(rom, ew, vram, pointers, palettes[region], 1).crop((x, y, x + 240 + 16 * (x > 0), y + 168))
            picture.convert("P", palette=Image.ADAPTIVE).save(HERE / f"maps/{label}-{region}.png", optimize=True)

    ew, vram, pointers, _ = overworld(args, altered(reveal), 0)
    save_maps("all", ew, vram, pointers, REGIONS)
    tables = json.loads((HERE / "data/tables.json").read_text())
    save = json.loads((HERE / "data/save.json").read_text())
    for index, f in enumerate(save["files"]):
        if not f["used"]:
            continue
        ew, vram, pointers, _ = overworld(args, real, index)
        visited = {positions[v["id"]][0] for v in f["levels"] if v["beaten"] and v["id"] in positions}
        visited.add(f["map"]["region"])
        save_maps(f["file"], ew, vram, pointers, sorted(visited - {0}))
    print("screens, maps and positions written")


if __name__ == "__main__":
    main()
