"""Draw the game's area maps from data/tables.json, marked up with one file's progress.

The tiles, colours and layouts are the pause menu's own. As the game does, a visited square is drawn
with one palette bit cleared. A square not visited is faded here, so that what was missed stays visible.
"""
import base64, json, struct, zlib
from pathlib import Path

BLANK = 0x1F
BACKGROUND = (8, 8, 24)
MISSING, FOUND, EDGE = (255, 224, 64), (255, 255, 255), (0, 0, 0)
TABLES = json.loads((Path(__file__).parent / "data/tables.json").read_text())
GFX = base64.b64decode(TABLES["gfx"])
COLOURS = [((v & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v >> 10 & 31) * 255 // 31)
           for (v,) in struct.iter_unpack("<H", base64.b64decode(TABLES["palette"]))]
LAYOUTS = [struct.unpack("<2048H", base64.b64decode(a["tiles"])) for a in TABLES["maps"]]


def squares(area):
    """{(x, y): tile entry} of every square that is part of an area's map."""
    out = {}
    for n, entry in enumerate(LAYOUTS[area]):
        if entry & 0x3FF != BLANK:
            out[(n % 32 + 32 * (n // 1024), n % 1024 // 32)] = entry
    return out


def bit(rows, x, y):
    """One square of a 256-byte map bitmap: two 32x32 pages, most significant bit leftmost."""
    return rows[y * 4 + x % 32 // 8 + 128 * (x >= 32)] & (0x80 >> (x & 7)) != 0


def explored(area, hex_rows):
    """(visited, total) squares."""
    rows = bytes.fromhex(hex_rows)
    all_squares = squares(area)
    return sum(bit(rows, x, y) for x, y in all_squares), len(all_squares)


def pixel(tile, x, y):
    at = tile * 32 + y * 2
    shift = 7 - x
    return sum((GFX[at + k] >> shift & 1) << n for n, k in enumerate((0, 1, 16, 17)))


def png(pixels, width, height, palette):
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    raw = b"".join(b"\0" + bytes(pixels[y * width:(y + 1) * width]) for y in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 3, 0, 0, 0))
            + chunk(b"PLTE", bytes(c for rgb in palette for c in rgb))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def draw(area, visited=None, collected=()):
    """(data: URI, width, height), cropped to the area. visited=None shows everything as visited.

    Items still to collect are yellow squares; collected ones are a small white dot.
    """
    rows = None if visited is None else bytes.fromhex(visited)
    tiles = squares(area)
    left, right = min(x for x, _ in tiles) - 1, max(x for x, _ in tiles) + 2
    top, bottom = min(y for _, y in tiles) - 1, max(y for _, y in tiles) + 2
    width, height = (right - left) * 8, (bottom - top) * 8
    n = len(COLOURS)
    background, missing, found, edge = 2 * n, 2 * n + 1, 2 * n + 2, 2 * n + 3
    out = [background] * (width * height)
    for (x, y), entry in tiles.items():
        seen = rows is None or bit(rows, x, y)
        if seen:
            entry &= ~0x400
        tile, palette = entry & 0x3FF, entry >> 10 & 7
        for py in range(8):
            for px in range(8):
                sx = 7 - px if entry & 0x4000 else px
                sy = 7 - py if entry & 0x8000 else py
                value = pixel(tile, sx, sy)
                if value:
                    index = palette * 16 + value + (0 if seen else n)
                    out[((y - top) * 8 + py) * width + (x - left) * 8 + px] = index
    here = {}
    for item in (i for i in TABLES["items"] if TABLES["rooms"][i["room"]]["area"] == area):
        x, y = item["cell"]
        k = here[(x, y)] = here.get((x, y), -1) + 1
        ox, oy = (x - left) * 8 + 2 + (k % 2) * 2, (y - top) * 8 + 2 + (k // 2) * 2
        size, colour = (2, found) if item["bit"] in collected else (4, missing)
        ox, oy = (ox + 1, oy + 1) if size == 2 else (ox, oy)
        for py in range(-1, size + 1):
            for px in range(-1, size + 1):
                out[(oy + py) * width + ox + px] = colour if 0 <= px < size and 0 <= py < size else edge
    dim = [tuple((c + 2 * b) // 3 for c, b in zip(rgb, BACKGROUND)) for rgb in COLOURS]
    colours = COLOURS + dim + [BACKGROUND, MISSING, FOUND, EDGE]
    used = sorted(set(out))  # a PNG palette holds 256; a map uses far fewer
    index = {c: i for i, c in enumerate(used)}
    data = png(bytearray(index[c] for c in out), width, height, [colours[c] for c in used])
    return "data:image/png;base64," + base64.b64encode(data).decode(), width, height
