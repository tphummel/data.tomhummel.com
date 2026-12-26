"""The save containers of both releases: checksums, slots and offsets. Data blocks use SNES offsets."""
import struct

SLOT = 0x500          # size of one file on both releases
SNES_MIRROR = 0xF00
GBA_COPY = 0x1000

# SNES offset held by each GBA byte from 0x320: the GBA stores the items in the order of its item screen,
# four rows of five and a bottle. The shovel has a slot of its own (SHOVEL); SNES keeps it in the flute byte.
GBA_ITEMS = [0x340, 0x341, 0x342, 0x343, 0x344, 0x35C, 0x345, 0x346, 0x347, 0x348, 0x349, 0x35D,
             0x34A, 0x34B, 0x34C, 0x34D, 0x34E, 0x35E, None, 0x350, 0x351, 0x352, 0x353, 0x35F,
             0x354, 0x355, 0x356, 0x357, 0x358, 0x359, 0x35A, 0x35B]
FLUTE, SHOVEL = 0x32E, 0x332


def gba_map():
    """[(gba offset, snes offset, length)] for every part of a GBA slot whose meaning is known."""
    pairs = [(0, 0, 0x320)]
    pairs += [(0x320 + i, s, 1) for i, s in enumerate(GBA_ITEMS) if s is not None]
    pairs += [(0x340, 0x360, 0x1C), (0x35C, 0x37C, 0x0E)]
    return pairs


def swap8(data):
    """The cartridge's EEPROM dump holds every 8 bytes back to front."""
    return b"".join(data[i:i + 8][::-1] for i in range(0, len(data), 8))


def snes_sum(block):
    return sum(struct.unpack("<640H", block)) & 0xFFFF


def snes_ok(block):
    return snes_sum(block) == 0x5A5A


def gba_sum(data):
    total, left = 0, len(data)
    for i in range(0, len(data), 2):
        total += (data[i] | data[i + 1] << 8) ^ left
        left -= 2
    return total & 0xFFFF


# (name, directory entry, block offset, block length)
GBA_BLOCKS = ([("Four Swords record", 0x20, 0xE0, 0x10)]
              + [(f"File {k + 1} game data", 0x40 + 0x10 * k, 0x100 + SLOT * k, 0x480) for k in range(3)]
              + [(f"File {k + 1} header", 0x70 + 0x20 * k, 0x580 + SLOT * k, 0x40) for k in range(3)])


def gba_checksum(data, entry, start, length):
    """(stored sum, computed sum) of one GBA block. The stored pair is the sum and its negation."""
    stored, negated = struct.unpack_from("<HH", data, entry)
    want = (gba_sum(data[entry + 4:entry + 8]) + gba_sum(data[start:start + length])) & 0xFFFF
    ok = negated == -stored & 0xFFFF and stored == want
    return ok


def gba_to_snes(block):
    out = bytearray(SLOT)
    for g, s, n in gba_map():
        out[s:s + n] = block[g:g + n]
    if not out[0x34C] and block[SHOVEL]:
        out[0x34C] = 1
    return out


def snes_into_gba(save, snes_block, slot=0):
    """A GBA save (unswapped) with the known parts of an SNES file written into one of its files."""
    g = bytearray(save)
    base = 0x100 + SLOT * slot
    for go, so, n in gba_map():
        g[base + go:base + go + n] = snes_block[so:so + n]
    if snes_block[0x34C] == 1:
        g[base + FLUTE], g[base + SHOVEL] = 0, 1
    entry = 0x40 + 0x10 * slot
    total = (gba_sum(g[entry + 4:entry + 8]) + gba_sum(g[base:base + 0x480])) & 0xFFFF
    struct.pack_into("<HH", g, entry, total, -total & 0xFFFF)
    g[GBA_COPY:GBA_COPY + 0x1000] = g[:0x1000]
    return bytes(g)
