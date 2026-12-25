"""Find which rooms' scripts write each saved flag and variable. Used by tables.py.

The command format follows CommonEvent::readCommand in https://github.com/jellees/mlss
(src/event/event.cpp): an opcode byte, then arguments packed high bit first, with sizes read from
tables in the ROM.
"""
import struct

OPCODES = 189
TEXT = {21, 22, 23}          # their pointers lead to dialogue, not to more script
STOP = {0, 1, 76}            # end, return, jump
CALCULATE = 54
# Flags then variables are numbered from 61 in a command's result, after the registers.
FIRST, FLAGS, SAVED_BYTES, TEMPORARY = 61, 7056, 296, 32
HALFWORDS = 64


class Scripts:
    def __init__(self, rom):
        self.rom = rom
        tables = [self.pointer(a) for a in (0x3B9704, 0x3B98C4, 0x3B9D00, 0x3BA13C, 0x3BA4A8)]
        self.has_result = rom[tables[0]:tables[0] + OPCODES]
        count = rom[tables[1]:tables[1] + OPCODES]
        first = struct.unpack_from(f"<{OPCODES}H", rom, tables[4])
        self.formats = [list(zip(rom[tables[2] + first[i]:][:count[i]], rom[tables[3] + first[i]:][:count[i]]))
                        for i in range(OPCODES)]

    def u16(self, o):
        return struct.unpack_from("<H", self.rom, o)[0]

    def pointer(self, o):
        return struct.unpack_from("<I", self.rom, o)[0] - 0x8000000

    def command(self, at):
        """(opcode, result or None, [(kind, value)], next position), or None if not a command."""
        rom, op, pos, bit = self.rom, self.rom[at], at + 1, 8
        if op >= OPCODES:
            return None

        def read(n):
            nonlocal pos, bit
            v = 0
            while bit < n:
                v = (v << 8) + (rom[pos] & ((1 << bit) - 1))
                n, bit, pos = n - bit, 8, pos + 1
            bit -= n
            return (v << n) + (rom[pos] >> bit & ((1 << n) - 1))

        variables = read(len(self.formats[op])) if self.formats[op] else 0
        result = read(13) if self.has_result[op] else None
        arguments = []
        for i, (size, signed) in enumerate(self.formats[op]):
            if size & 0x80:                      # a whole aligned word
                pos += bit != 8
                arguments.append(("pointer", struct.unpack_from("<I", rom, pos)[0]))
                pos, bit = pos + 4, 8
                continue
            v = read(size)
            if variables >> i & 1:
                arguments.append(("variable", v))
            else:
                arguments.append(("value", v - (1 << size) if signed == 1 and v >> (size - 1) else v))
        return op, result, arguments, pos + (bit != 8)

    def walk(self, start, seen):
        """Decode from start, following every pointer to code, adding to seen."""
        todo = [start]
        while todo:
            at = todo.pop()
            while 0 < at < len(self.rom) - 40 and at not in seen:
                command = self.command(at)
                if command is None:
                    raise ValueError(f"not a script at {at:#x}")
                op, _, arguments, after = seen[at] = command
                if op not in TEXT:
                    todo += [v - 0x8000000 for k, v in arguments if k == "pointer" and 0x8000000 < v < 0x9000000]
                if op in STOP:
                    break
                at = after
        return seen

    def writers(self):
        """({flag or variable: rooms}, number of commands decoded). Writes of a constant 0 are left out."""
        rom = self.rom
        rooms = range(0x200)
        header = lambda r: 0x3A78D4 + r * 0x18
        block = {r: self.pointer(0x3D7458 + 4 * self.u16(header(r) + 14)) for r in rooms}
        entry = {r: self.pointer(d) for r, d in block.items()}
        low, high = min(entry.values()), max(entry.values())
        starts = sorted(set(block.values()))
        ends = dict(zip(starts, starts[1:] + [starts[-1] + 0x400]))

        # 1. Each room's script block: the main script and the other scripts it points to.
        commands, owners = {}, {}
        for r in rooms:
            d, seen = block[r], {}
            found = [entry[r]] + [self.pointer(o) for o in range(d, ends[d] - 3)
                                  if rom[o + 3] == 8 and low - 0x2000 <= self.pointer(o) <= high + 0x4000]
            for start in found:
                self.walk(start, seen)
            commands.update(seen)
            for at in seen:
                owners.setdefault(at, set()).add(r)

        # 2. Scripts reached only from object data, which lies just before each room's object header.
        heads = sorted((self.pointer(0x3D6C58 + 4 * self.u16(header(r) + 16)), r) for r in rooms)
        head, index = 0, {}
        linked = set(owners)
        for o in range(0x2E6000, heads[-1][0] + 1):
            while heads[head][0] < o:
                head += 1
            if rom[o + 3] != 8:
                continue
            start = self.pointer(o)
            if not 0x21D000 <= start < 0x281000 or start in linked:
                continue
            for at, command in self.walk(start, {}).items():
                if at not in linked:
                    commands[at] = command
                    owners.setdefault(at, set()).add(heads[head][1])

        out = {}
        for at, (op, result, arguments, _) in commands.items():
            if result is None or not FIRST <= result < FIRST + FLAGS + SAVED_BYTES + TEMPORARY + HALFWORDS:
                continue
            if op == CALCULATE and arguments[0] == ("value", 0) and arguments[1] == ("value", 0):
                continue
            out.setdefault(result - FIRST, set()).update(owners[at])
        return out, len(commands)
