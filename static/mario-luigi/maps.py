#!/usr/bin/env python3
"""Draw the rooms that still hold something for one file, from the ROM, into maps/.

Usage: uv run maps.py --rom GAME.gba

Follows the map loader in https://github.com/jellees/mlss (src/text080575C8.cpp and
asm/decompress.s). Only the room itself is drawn; render.py places the markers. Moving
background layers, and the water in front of underwater rooms, are left out.
"""
import argparse, json, struct, zlib
from pathlib import Path

HERE = Path(__file__).parent


class Rom:
    def __init__(self, data):
        self.d = data

    def u16(self, o):
        return struct.unpack_from("<H", self.d, o)[0]

    def entry(self, archive, i):
        """An archive starts with each file's offset from the archive's start."""
        return archive + struct.unpack_from("<I", self.d, archive + i * 4)[0]

    def unpack(self, o):
        d, out = self.d, bytearray()
        o += 1 + (d[o] >> 6)                      # the stored size
        while True:
            c = d[o]
            o += 1
            if c < 0x80:                          # copy from earlier output
                low = d[o]
                o += 1
                if c == 0x7F and low == 0xFF:
                    return out
                back = 0x400 - (((c & 3) << 8) | low)
                for _ in range((c >> 2) + 2):
                    out.append(out[-back])
                continue
            n, mode = (c & 0x1F) + 1, c & 0x60
            if mode == 0:                         # literal bytes
                out += d[o:o + n]
                o += n
            elif mode == 0x20:                    # literals with a zero before each
                for _ in range(n):
                    out += bytes((0, d[o]))
                    o += 1
            elif mode == 0x40:                    # one byte repeated
                out += d[o:o + 1] * (n + 1)
                o += 1
            else:                                 # zeros
                if c == 0xFF:
                    n = d[o] + 32
                    o += 1
                out += bytes(n)


def room(rom, r):
    """(width, height, palette indexes, palette) of one room."""
    d = rom.d
    head = 0x3A78D4 + r * 0x18
    flags, image, tileset, palette = d[head + 2:head + 6]
    scroll, offsets = rom.u16(head + 12), rom.u16(head + 18)
    vram = bytearray(0x6000)
    for k in range(3):
        f = d[0x3AAA6C + image * 4 + k]
        if f != 0xFF:
            tiles = rom.unpack(rom.entry(0x6527F4, f))[:0x6000 - k * 0x2000]
            vram[k * 0x2000:k * 0x2000 + len(tiles)] = tiles
    colours = d[rom.entry(0x8C8730, d[0x3AAD68 + palette]):][:480]
    cells = b"".join(d[rom.entry(0x6FFC20, rom.u16(0x3AAC4C + tileset * 4 + j)):][:0x1000] for j in (0, 2))
    layers = [rom.u16(0x3AAE08 + r * 8 + j * 2) for j in range(3)]

    def size(f):
        at = rom.entry(0x754D74, f)
        return d[at] * 15, d[at + 1] * 10, at

    used = [size(f) for f in layers if f != 0xFFFF]      # a backdrop can be smaller than the ground
    wide, high = max(u[0] for u in used), max(u[1] for u in used)
    image_out = bytearray(wide * 16 * high * 16)
    order = {0x20: (1, 3, 2), 0x40: (2, 3, 1)}.get(flags & 0x60, (1, 2, 3))
    for i in sorted(range(3), key=lambda i: (-order[i], -i)):
        f = layers[2 - i]
        if f == 0xFFFF or (i == 0 and flags & 0x10):     # underwater, the front layer is the water
            continue
        if i < 2:
            moving = scroll & (0xC000 if i == 0 else 0x3000) or scroll & (0x300 if i == 0 else 0xC0)
            if moving or (offsets >> (8 if i == 0 else 0)) & 0xFF:
                continue
        w, h, at = size(f)
        p = at + 2
        for ty in range(h):
            for x0 in range(0, (w + 3) // 4 * 4, 4):
                high_bits = d[p]
                p += 1
                for k in range(4):
                    cell = ((high_bits << (2 * k)) & 0xC0) << 2 | d[p]
                    p += 1
                    tx = x0 + k
                    if tx < wide and ty < high:
                        draw(image_out, wide * 16, tx * 16, ty * 16, cells, cell, vram)
    return wide * 16, high * 16, image_out, colours


def draw(image, stride, left, top, cells, cell, vram):
    """One 16 by 16 map cell: four 8 by 8 tiles with their flips and palette banks."""
    for q in range(4):
        e = struct.unpack_from("<H", cells, cell * 8 + q * 2)[0]
        tile, bank = (e & 0x3FF) * 32, (e >> 12) * 16
        for y in range(8):
            sy = 7 - y if e & 0x800 else y
            row = vram[tile + sy * 4:tile + sy * 4 + 4]
            if len(row) < 4:
                continue
            base = (top + (q >> 1) * 8 + y) * stride + left + (q & 1) * 8
            for x in range(8):
                sx = 7 - x if e & 0x400 else x
                v = row[sx >> 1] >> (4 * (sx & 1)) & 15
                if v:
                    image[base + x] = bank + v


def write_png(path, width, height, image, colours):
    values = struct.unpack(f"<{len(colours) // 2}H", colours)
    palette = bytes((c >> shift & 31) * 255 // 31 for c in values for shift in (0, 5, 10))
    chunk = lambda t, body: struct.pack(">I", len(body)) + t + body + struct.pack(">I", zlib.crc32(t + body))
    raw = b"".join(b"\0" + bytes(image[y * width:(y + 1) * width]) for y in range(height))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 3, 0, 0, 0))
                     + chunk(b"PLTE", palette) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", required=True)
    args = ap.parse_args()
    rom = Rom(Path(args.rom).read_bytes())
    save = json.loads((HERE / "data/save.json").read_text())
    blocks = save["slots"][0]["blocks"]
    (HERE / "maps").mkdir(exist_ok=True)
    sizes = {}
    for r in sorted({b["room"] for b in blocks if not b["taken"] and not b["outside"]}):
        width, height, image, colours = room(rom, r)
        write_png(HERE / f"maps/room-{r}.png", width, height, image, colours)
        sizes[r] = [width, height]
    (HERE / "data/maps.json").write_text(json.dumps(sizes) + "\n")
    print(len(sizes), "rooms")


if __name__ == "__main__":
    main()
