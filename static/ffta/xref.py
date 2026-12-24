#!/usr/bin/env python3
"""List the ROM instructions that read or write given offsets of the save.

Usage: uv run xref.py GAME.gba 1f6c 2c08-2c10      (save offsets, hex; end excluded)

A rough constant propagation over the Thumb code: it follows addresses built
from literals and small additions. It misses accesses through pointers passed
between functions, and data read as code can produce false hits. Use it to find
routines worth disassembling with disasm.py, not as proof.
"""
import collections
import struct
import sys
from pathlib import Path

END = 0x14C000  # end of the code searched


def scan(R):
    """Map save offset -> {(ROM offset of instruction, access kind)}."""
    H = lambda i: R[i] | R[i + 1] << 8
    refs = collections.defaultdict(set)
    reg = {}  # register -> constant, or ("off", save offset added to an unknown base)

    def note(addr, pc, kind):
        if 0x02000000 <= addr < 0x02003000:
            refs[addr - 0x02000000].add((pc, kind))

    def note(addr,pc,kind):
        if 0x02000000<=addr<0x02003000: refs[addr-0x02000000].add((pc,kind))
    i=0
    while i<END:
        h=H(i); op=h>>11
        if h&0xFE00==0xB400: reg={}; func=i            # push
        rd=h&7; rs=(h>>3)&7
        if op==9: reg[(h>>8)&7]=struct.unpack_from('<I',R,((i+4)&~3)+(h&255)*4)[0]
        elif op==4: reg[(h>>8)&7]=h&255                  # movs imm
        elif op==0: 
            if isinstance(reg.get(rs),int): reg[rd]=(reg[rs]<<((h>>6)&31))&0xffffffff
            else: reg.pop(rd,None)
        elif op in(1,2): reg.pop(rd,None)
        elif op==3:                                      # add/sub reg or imm3
            x=(h>>6)&7; imm=h&0x400; sub=h&0x200
            a=reg.get(rs); b=x if imm else reg.get(x)
            if isinstance(a,int) and isinstance(b,int): reg[rd]=(a-b if sub else a+b)&0xffffffff
            elif not sub and not imm and any(isinstance(v,int) and 0x1000<=v<0x3000 for v in (a,b)):
                reg[rd]=("off",next(v for v in (a,b) if isinstance(v,int) and 0x1000<=v<0x3000))
            else: reg.pop(rd,None)
        elif op in(6,7):                                 # adds/subs imm8
            r=(h>>8)&7; v=reg.get(r); d=(h&255)*(1 if op==6 else -1)
            if isinstance(v,int): reg[r]=(v+d)&0xffffffff
            elif isinstance(v,tuple): reg[r]=('off',v[1]+d)
            else: reg.pop(r,None)
        elif h&0xFF00==0x4400:                           # add hi
            d=(h&7)|((h>>4)&8); s=(h>>3)&15
            a,b=reg.get(d),reg.get(s)
            if isinstance(a,int) and isinstance(b,int): reg[d]=(a+b)&0xffffffff
            elif isinstance(a,int) and 0x1000<=a<0x3000: reg[d]=('off',a)
            elif isinstance(b,int) and 0x1000<=b<0x3000: reg[d]=('off',b)
            else: reg.pop(d,None)
        elif h&0xFF00==0x4600:
            d=(h&7)|((h>>4)&8); s=(h>>3)&15
            if s in reg: reg[d]=reg[s]
            else: reg.pop(d,None)
        elif h&0xE000==0x6000 or h&0xF000==0x8000:      # ldr/str imm offset
            load=h&0x800; imm=(h>>6)&31
            size=2 if h&0xF000==0x8000 else (1 if h&0x1000 else 4)
            v=reg.get(rs); k=('r' if load else 'w')+str(size)
            if isinstance(v,int): note(v+imm*size,i,k)
            elif isinstance(v,tuple): refs[v[1]+imm*size].add((i,k))
            if load: reg.pop(rd,None)
        elif h&0xF000==0x5000:                           # reg offset
            ro=(h>>6)&7; a,b=reg.get(rs),reg.get(ro); load=(h>>9)&7>=3
            k=('r' if load else 'w')+'x'
            if isinstance(a,int) and isinstance(b,int): note(a+b,i,k)
            else:
                for v in (a,b):
                    if isinstance(v,int) and 0x1F00<=v<0x3000: refs[v].add((i,k))
                    if isinstance(v,int) and 0x02001F00<=v<0x02003000: note(v,i,k)
            if load: reg.pop(rd,None)
        elif h&0xF800==0xF000:                          # bl
            for r in (0,1,2,3): 
                v=reg.get(r)
                if isinstance(v,int): note(v,i,'arg')
                elif isinstance(v,tuple): refs[v[1]].add((i,'arg'))
                reg.pop(r,None)
            i+=4; continue
        i+=2
    return refs


def main():
    refs = scan(Path(sys.argv[1]).read_bytes())
    for arg in sys.argv[2:]:
        lo, _, hi = arg.partition("-")
        lo = int(lo, 16)
        for o in range(lo, int(hi, 16) if hi else lo + 1):
            if o in refs:
                hits = sorted(refs[o])
                print(f"{o:04x} {len(hits):4}  " + " ".join(f"{p:x}:{k}" for p, k in hits[:8]))


if __name__ == "__main__":
    main()
