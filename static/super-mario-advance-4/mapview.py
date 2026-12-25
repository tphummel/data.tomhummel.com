"""Draw a world map as SVG from the game's tile table, with a file's marks on it."""
import decode

SIZE = 20
NAMES = ["Grass Land", "Desert Land", "Water Land", "Giant Land", "Sky Land", "Ice Land", "Pipe Land", "Dark Land"]
# Tiles drawn as walkable path
PATHS = {0x44, 0x45, 0x46, 0x47, 0x48, 0x49, 0x4A, 0x4B, 0xAE, 0xAF, 0xB3, 0xB7, 0xB8, 0xB9, 0xBC, 0xC9}
SHORT = {"fortress": "F", "tower": "Tw", "quicksand": "Q", "pyramid": "Py", "plant": "PP", "hand": "H",
         "spade": "♠", "house": "T", "lock": "×"}


def between_paths(world, col, row):
    """Whether the tile interrupts a path. Some lock tiles are also used in blocks, as scenery."""
    def path(c, r):
        if not (0 <= c < 16 * world["screens"] and 16 <= r <= 27):
            return False
        return int(world["rows"][r - 16][2 * c:2 * c + 2], 16) in PATHS

    return (path(col - 1, row) and path(col + 1, row)) or (path(col, row - 1) and path(col, row + 1))


def draw(world, number, marks=None):
    """marks: the decoded marks of one world, or None for the untouched map."""
    width = 16 * world["screens"]
    at = {(m["col"], m["row"]): m for m in marks or []}
    mask = bytes.fromhex(world["mask"])
    stages = set()  # the places of the spots that count; the same tiles elsewhere are scenery
    for col in range(width):
        stages.update((col, decode.tile_at(world, col, bit)[1]) for bit in range(8) if mask[col] >> bit & 1)
    out = [f'<svg class="map" viewBox="0 0 {width * SIZE} {9 * SIZE}" width="{width * SIZE}" height="{9 * SIZE}" '
           f'role="img" aria-label="World {number} map">']
    for row in range(17, 26):
        for col in range(width):
            tile = int(world["rows"][row - 16][2 * col: 2 * col + 2], 16)
            kind, label = decode.spot(tile)
            x, y = col * SIZE, (row - 17) * SIZE
            mark = at.get((col, row))
            if tile == 0xE5:
                kind = "start"
            elif kind == "lock" and not (mark or tile in (0x54, 0x56, 0xE4) or between_paths(world, col, row)):
                kind = "path"
            elif kind not in ("path", "lock", "spade", "house") and (col, row) not in stages:
                kind = "path"
            if kind == "path":
                if tile in PATHS:
                    out.append(f'<circle class="path" cx="{x + SIZE / 2}" cy="{y + SIZE / 2}" r="3"/>')
                continue
            text = label if kind == "level" else "S" if kind == "start" else SHORT[kind]
            by = mark["by"] if mark else None
            css = {"Mario": "mario", "Luigi": "luigi", "cleared": "done"}.get(by, "todo" if kind not in ("spade", "house", "lock", "start") else "extra")
            if by and kind == "level":
                text += by[0]
            if by and kind in ("spade", "house"):
                css = "used"
            if by and kind == "lock":
                css, text = "opened", "·"
            out.append(f'<g class="{css}"><rect x="{x + 1}" y="{y + 1}" width="{SIZE - 2}" height="{SIZE - 2}" rx="4"/>'
                       f'<text x="{x + SIZE / 2}" y="{y + SIZE / 2 + 3.5}">{text}</text></g>')
    out.append("</svg>")
    return "".join(out)
