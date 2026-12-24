"""Draw the game's area maps from data/maps.json, marked up with one file's progress.

Colouring follows MinimapSetVisitedTiles and MinimapSetCollectedItems in the
decompilation: a visited square takes the visited palette, secret squares keep their own, and each
item collected in a square moves its tile on by one (a dot becomes a ring).
"""
import base64, json, struct, zlib
from pathlib import Path

BLANK = 0xA0                   # the empty grid square
SECRET = 2                     # the palette of rooms the map station does not show
MAIN_DECK_AFTER = 7            # second Main Deck layout, after the restricted laboratory detaches
DETACHED = "ESCAPED_RESTRICTED_LABORATORY"
BACKGROUND = (16, 30, 28)
BLOCK = (0, 0, 0)              # the mark for a block broken for good


def load():
    d = json.loads((Path(__file__).parent / "data/maps.json").read_text())
    pal = base64.b64decode(d["palette"])
    colours = [((v & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v >> 10 & 31) * 255 // 31)
               for (v,) in struct.iter_unpack("<H", pal)]
    areas = [{"tiles": struct.unpack("<1024H", base64.b64decode(a["tiles"])), "rooms": a["rooms"]}
             for a in d["areas"]]
    return base64.b64decode(d["gfx"]), colours, areas


GFX, COLOURS, AREAS = load()
NAMES = ["Main Deck", "Sector 1 (SRX)", "Sector 2 (TRO)", "Sector 3 (PYR)", "Sector 4 (AQA)", "Sector 5 (ARC)",
         "Sector 6 (NOC)", "Main Deck, after the laboratory detaches"]


def png(pixels, width, height, palette):
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    raw = b"".join(b"\0" + bytes(pixels[y * width:(y + 1) * width]) for y in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 3, 0, 0, 0))
            + chunk(b"PLTE", bytes(c for rgb in palette for c in rgb))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def item_squares(area, items):
    """Map square of each collected item: a screen is 15 by 10 blocks, after a 2 block margin."""
    out = []
    for item in items:
        x, y = AREAS[area]["rooms"][item["room"]]
        out.append((x + (item["x"] - 2) // 15, y + (item["y"] - 2) // 10))
    return out


def layout(file, area):
    """Which map a file shows for an area."""
    detached = next(e["id"] for e in file["story"] if e["name"] == DETACHED)
    return MAIN_DECK_AFTER if area == 0 and file["story_step"] >= detached else area


def block_squares(area, blocks):
    """(map square, pixel within it) of each block."""
    out = []
    for b in blocks:
        x, y = AREAS[area]["rooms"][b["room"]]
        (sx, px), (sy, py) = divmod(b["x"] - 2, 15), divmod(b["y"] - 2, 10)
        out.append(((x + sx, y + sy), (px * 8 // 15, py * 8 // 10)))
    return out


def draw(area, visited_rows=None, items=(), blocks=()):
    """(data: URI, width, height) of an area, cropped to its rooms.

    Without visited_rows, every square is shown as visited.
    """
    tiles = list(AREAS[area]["tiles"])
    for x, y in item_squares(area, items):
        tiles[y * 32 + x] += 1
    pixels = bytearray(256 * 256)
    for n, entry in enumerate(tiles):
        col, row = n % 32, n // 32
        tile, flip, palette = entry & 0x3FF, entry >> 10 & 3, entry >> 12
        seen = visited_rows is None or int(visited_rows[row], 16) >> col & 1
        faded = False
        if tile != BLANK:
            if seen:
                palette = palette or 1
            elif palette >= SECRET:
                faded = True
            else:
                palette = 0
        for y in range(8):
            for x in range(8):
                sx, sy = 7 - x if flip & 1 else x, 7 - y if flip & 2 else y
                value = GFX[tile * 32 + sy * 4 + sx // 2] >> (4 if sx & 1 else 0) & 15
                index = palette * 16 + value if value else len(COLOURS)
                if faded:
                    index += len(COLOURS) + 1
                pixels[(row * 8 + y) * 256 + col * 8 + x] = index
    plain = COLOURS + [BACKGROUND]
    dim = [tuple((c + 3 * b) // 4 for c, b in zip(rgb, BACKGROUND)) for rgb in plain]
    mark = 2 * len(plain)
    for (x, y), (px, py) in block_squares(area, blocks):
        pixels[(y * 8 + py) * 256 + x * 8 + px] = mark
    used = [n for n, e in enumerate(tiles) if e & 0x3FF != BLANK]
    left, right = max(min(n % 32 for n in used) - 1, 0), min(max(n % 32 for n in used) + 2, 32)
    top, bottom = max(min(n // 32 for n in used) - 1, 0), min(max(n // 32 for n in used) + 2, 32)
    width, height = (right - left) * 8, (bottom - top) * 8
    cut = b"".join(bytes(pixels[y * 256 + left * 8:y * 256 + right * 8]) for y in range(top * 8, bottom * 8))
    uri = "data:image/png;base64," + base64.b64encode(png(cut, width, height, plain + dim + [BLOCK])).decode()
    return uri, width, height


def explored(area, visited_rows):
    """(visited, total) map squares of an area, secret rooms included."""
    squares = [n for n, e in enumerate(AREAS[area]["tiles"]) if e & 0x3FF != BLANK]
    return sum(int(visited_rows[n // 32], 16) >> (n % 32) & 1 for n in squares), len(squares)
