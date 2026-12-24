"""Layout of the F-Zero: Maximum Velocity cartridge save, shared by the other scripts.

Offsets are file offsets in the first of the two identical 16 KiB copies.
"""
import struct

COPY = 0x4000
GLOBAL, GLOBAL_END = 0x0000, 0x08B0
SLOT, SLOT_SIZE = 0x08B0, 0x330
GHOST, GHOST_END = 0x1240, 0x3650
COMMIT = 0x3650
BLOCKS = [(GLOBAL, GLOBAL_END)] + [(SLOT + i * SLOT_SIZE, SLOT + (i + 1) * SLOT_SIZE) for i in range(3)] + [(GHOST, GHOST_END)]
NAMES = 0x001E                       # three packed names, 6 bytes each
MIXED_TIMES, MIXED_LAPS = 0x0030, 0x02A6
MIXED_NAMES, MIXED_LAP_NAMES = 0x02E5, 0x07D1
TIMES, LAPS = 0x30, 0x2A6            # offsets inside a file's block
COURSES, PLACES = 21, 10
STREAM = 0x0106                      # inputs, from the start of the ghost data

CHARS = {0x00: " ", 0x01: "!", 0x06: "_", 0x07: "'", 0x0C: ",", 0x0D: "-", 0x0E: ".", 0x0F: "/", 0x1F: "?", 0x20: " "}
CHARS.update({0x10 + i: str(i) for i in range(10)})
CHARS.update({0x21 + i: chr(65 + i) for i in range(26)})
CODES = {c: k for k, c in sorted(CHARS.items(), reverse=True)}


def u16(data, at):
    return struct.unpack_from("<H", data, at)[0]


def u32(data, at):
    return struct.unpack_from("<I", data, at)[0]


def name(data, at):
    """Eight 6-bit characters in six bytes."""
    packed = int.from_bytes(data[at:at + 6], "little")
    return "".join(CHARS.get(packed >> (6 * i) & 63, "?") for i in range(8)).rstrip()


def pack_name(text):
    packed = sum(CODES[c] << (6 * i) for i, c in enumerate(text.ljust(8)))
    return packed.to_bytes(6, "little")


def checksums(data, start, end):
    """A block's two checksums: the sum of its words and the count of non-zero words."""
    words = [u32(data, i) for i in range(start + 0x10, end, 4)]
    return sum(words) & 0xFFFFFFFF, sum(1 for w in words if w)


def commit_checksums(data, base=0):
    pairs = [(u32(data, base + s + 8), u32(data, base + s + 12)) for s, _ in BLOCKS]
    return sum(a for a, _ in pairs) & 0xFFFFFFFF, sum(b for _, b in pairs) & 0xFFFFFFFF
