"""Read the game's Huffman-compressed text."""
import struct


def u16(rom, o):
    return struct.unpack_from("<H", rom, o)[0]


def u32(rom, o):
    return struct.unpack_from("<I", rom, o)[0]


def message(rom, game, number):
    tree, root = game.HUFFMAN_TREE, u32(rom, game.HUFFMAN_ROOT) - 0x8000000
    at = u32(rom, game.TEXT_TABLE + 4 * number) - 0x8000000
    out, node, bit = bytearray(), root, 0
    while len(out) < 200:
        branch = rom[at] >> bit & 1
        bit += 1
        if bit == 8:
            bit, at = 0, at + 1
        pair = u32(rom, node)
        node = tree + 4 * (pair >> 16 if branch else pair & 0xFFFF)
        value = u32(rom, node)
        if value & 0x80000000:
            char, extra = value & 0xFF, value >> 8 & 0xFF
            out.append(char)
            if extra:
                out.append(extra)
            if not char or (extra == 0 and value & 0xFFFF == 0):
                break
            node = root
    text = out.split(b"\0")[0].decode("latin1")
    return "".join(c for c in text if c >= " " and c != "\x7f")
