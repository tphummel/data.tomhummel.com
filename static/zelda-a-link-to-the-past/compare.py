#!/usr/bin/env python3
"""Measure what the SNES and GBA ROMs (neither included) share; write data/compare.json.

Usage: uv run compare.py SNES.sfc GBA.gba
Takes about a minute. Only counts, offsets and hashes are written, never game data.
"""
import hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).parent


def at(a):
    """File offset of an SNES LoROM address."""
    return ((a >> 16) & 0x7F) * 0x8000 + (a & 0x7FFF)


def word(d, o):
    return d[o] | d[o + 1] << 8


def decompress(rom, o, little=False):
    """The SNES game's own compression."""
    out = bytearray()
    while True:
        b = rom[o]; o += 1
        if b == 0xFF:
            return bytes(out)
        if b & 0xE0 != 0xE0:
            n, c = b & 0x1F, b & 0xE0
        else:
            c, n = (b << 3) & 0xE0, (b & 3) << 8 | rom[o]; o += 1
        n += 1
        if c == 0:
            out += rom[o:o + n]; o += n
        elif c & 0x80:
            first, second = rom[o], rom[o + 1]; o += 2
            back = second << 8 | first if little else first << 8 | second
            for k in range(n):
                out.append(out[back + k])
        elif not c & 0x40:
            out += bytes([rom[o]]) * n; o += 1
        elif not c & 0x20:
            out += (bytes(rom[o:o + 2]) * n)[:n]; o += 2
        else:
            out += bytes((rom[o] + k) & 255 for k in range(n)); o += 1


def lz77(rom, o):
    """The GBA BIOS's LZ77; None if the bytes at o are not a stream."""
    n = int.from_bytes(rom[o + 1:o + 4], "little")
    out, p = bytearray(), o + 4
    try:
        while len(out) < n:
            flags = rom[p]; p += 1
            for bit in range(8):
                if len(out) >= n:
                    break
                if flags & 0x80 >> bit:
                    length, back = (rom[p] >> 4) + 3, ((rom[p] & 15) << 8 | rom[p + 1]) + 1
                    p += 2
                    if back > len(out):
                        return None
                    for _ in range(length):
                        out.append(out[-back])
                else:
                    out.append(rom[p]); p += 1
    except IndexError:
        return None
    return bytes(out[:n])


def lz_blocks(rom):
    for o in range(0, len(rom) - 8, 4):
        n = int.from_bytes(rom[o + 1:o + 4], "little")
        if rom[o] == 0x10 and 0x200 <= n <= 0x8000 and n % 32 == 0:
            d = lz77(rom, o)
            if d:
                yield d


def tile(data, depth, high=0):
    """One 8x8 SNES tile (3 or 4 bits a pixel, planar) as GBA 4bpp."""
    out = bytearray()
    for y in range(8):
        planes = [data[2 * y], data[2 * y + 1], data[16 + y] if depth == 3 else data[16 + 2 * y],
                  0 if depth == 3 else data[17 + 2 * y]]
        px = [sum((p >> (7 - x) & 1) << i for i, p in enumerate(planes)) for x in range(8)]
        if high:
            px = [v + 8 if v else 0 for v in px]
        out += bytes(px[x] | px[x + 1] << 4 for x in range(0, 8, 2))
    return bytes(out)


def verbatim(snes, gba, least=24):
    """A mask of the SNES bytes found in the GBA ROM in runs of at least `least`."""
    index = {}
    for i in range(0, len(snes) - least, 8):
        piece = snes[i:i + least]
        if len(set(piece)) > 6:
            index.setdefault(piece, i)
    covered = bytearray(len(snes))
    j = 0
    while j < len(gba) - least:
        i = index.get(gba[j:j + least])
        if i is None:
            j += 1
            continue
        a, b, e, f = i, j, i + least, j + least
        while a and b and snes[a - 1] == gba[b - 1]:
            a -= 1; b -= 1
        while e < len(snes) and f < len(gba) and snes[e] == gba[f]:
            e += 1; f += 1
        covered[a:e] = b"\1" * (e - a)
        j = max(j + 1, f - least + 1)
    return covered


def room_objects(snes, i):
    p = at(0x1F8000 + 3 * i)
    start = at(int.from_bytes(snes[p:p + 3], "little"))
    q, layers = start + 2, 0
    while layers < 3:
        w = word(snes, q)
        if w == 0xFFFF:
            q += 2; layers += 1
        elif w == 0xFFF0:
            q += 2
            while word(snes, q) != 0xFFFF:
                q += 2
            q += 2; layers += 1
        else:
            q += 3
    return snes[start:q]


def sprite_list(snes, table, i):
    o = q = at(0x890000 | word(snes, at(table + 2 * i)))
    if table == 0x89D62E:
        q += 1
    while snes[q] != 0xFF:
        q += 3
    return snes[o:q + 1]


# file offsets in the SNES ROM of the per-sprite tables, and their lengths
STATS = [("Sprite hit points", 0x6B173, 243), ("Sprite bump damage", 0x6B266, 243),
         ("Damage Link takes, by class and mail", 0x37427, 30), ("Damage enemies take, by class", 0x6B8F1, 128),
         ("Sprite flags, table 1", 0x6B53F, 243), ("Sprite flags, table 2", 0x6B080, 243),
         ("Sprite flags, table 3", 0x6B359, 243), ("Sprite flags, table 4", 0x6B44C, 243),
         ("Sprite flags, table 5", 0x6B632, 243)]
TABLES = [("Chest contents (168 chests)", 0x81E96E, 504), ("Rooms where pits hurt", 0x80990C, 114),
          ("Exit: rooms", 0x82DD8A, 158), ("Exit: screens", 0x82DE28, 79),
          ("Overworld entrances: areas", 0x9BB96F, 258), ("Overworld entrances: destinations", 0x9BBB73, 129),
          ("Overworld graphics set per area", 0x80FC9C, 128), ("Indoor entrances: rooms", 0x82C813, 266),
          ("Indoor entrances: Link's position", 0x82CF59, 266), ("Overworld sign messages", 0x87F51D, 256),
          ("Overworld 16x16 block definitions", 0x8F8000, 30016), ("Overworld 32x32 block definitions", 0x838000, 8192),
          ("Room header pointers", 0x84F502, 640)]


def near(gba, data):
    """A copy of `data` in the GBA ROM that differs in a few bytes: (offset, bytes differing) or None."""
    for p in range(0, len(data) - 16, 8):
        k = gba.find(data[p:p + 16])
        if k >= p:
            other = gba[k - p:k - p + len(data)]
            diff = sum(a != b for a, b in zip(data, other))
            if diff <= len(data) // 20:
                return k - p, diff
    return None


def measure(snes, gba):
    out = {"roms": [{"release": r, "bytes": len(d), "title": d[t[0]:t[1]].decode("ascii", "replace").strip("\0 "),
                     "sha256": hashlib.sha256(d).hexdigest()}
                    for r, d, t in (("SNES", snes, (0x7FC0, 0x7FD5)), ("GBA", gba, (0xA0, 0xB0)))]}
    covered = verbatim(snes, gba)
    out["verbatim_bytes"] = sum(covered)
    out["banks"] = [sum(covered[b * 0x8000:(b + 1) * 0x8000]) for b in range(32)]
    blocks = list(lz_blocks(gba))
    have = {gba[i:i + 32] for i in range(0, len(gba) - 31, 4)}
    have |= {d[i:i + 32] for d in blocks for i in range(0, len(d) - 31, 32)}
    pointers = json.loads((HERE / "input/gfx.json").read_text())
    out["graphics"] = []
    link = snes[at(0x108000):at(0x108000) + 0x7000]
    tiles = [(tile(link[k:k + 32], 4),) for k in range(0, len(link), 32)]
    sheets = [("Link", tiles)]
    for name, key, raw in (("Enemies, people and objects", "sprite_sheets", 12), ("Backgrounds", "bg_sheets", 0)):
        tiles = []
        for i, p in enumerate(pointers[key]):
            d = snes[at(p):at(p) + 0x600] if i < raw else decompress(snes, at(p), little=True)
            tiles += [(tile(d[k:k + 24], 3), tile(d[k:k + 24], 3, 8)) for k in range(0, len(d) - 23, 24)]
        sheets.append((name, tiles))
    for name, tiles in sheets:
        unique = {v[0]: v for v in tiles if len(set(v[0])) > 1}
        out["graphics"].append({"name": name, "tiles": len(unique),
                                "found": sum(any(x in have for x in v) for v in unique.values())})
    out["stats"], out["tables"] = [], []
    for name, o, n in STATS:
        d = snes[o:o + n]
        assert len(d) == n
        hit = gba.find(d)
        close = None if hit >= 0 else near(gba, d)
        out["stats"].append({"name": name, "bytes": n, "differs": 0 if hit >= 0 else close[1] if close else None})
    for name, a, n in TABLES:
        d = snes[at(a):at(a) + n]
        assert len(d) == n
        pieces = [d[i:i + 16] for i in range(0, n - 15, 16)]
        out["tables"].append({"name": name, "bytes": n, "whole": gba.find(d) >= 0,
                              "pieces": len(pieces), "pieces_found": sum(gba.find(p) >= 0 for p in pieces)})
    lists = [sprite_list(snes, 0x89D62E, i) for i in range(296)]
    lists = [x for x in lists if len(x) >= 11]
    out["room_sprites"] = {"lists": len(lists), "found": sum(x in gba for x in lists)}
    lists = [sprite_list(snes, t, i) for t, n in ((0x89C881, 64), (0x89C901, 144), (0x89CA21, 144)) for i in range(n)]
    lists = [x for x in lists if len(x) >= 10]
    out["overworld_sprites"] = {"lists": len(lists), "found": sum(x in gba for x in lists)}
    rooms = [r for r in (room_objects(snes, i) for i in range(320)) if len(r) > 12]
    joined = b"\0\0\0\0".join(blocks)
    out["room_layouts"] = {"rooms": len(rooms), "found": sum(r in gba or r in joined for r in rooms)}
    return out


def main():
    snes, gba = (Path(a).read_bytes() for a in sys.argv[1:])
    out = measure(snes, gba)
    (HERE / "data/compare.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
