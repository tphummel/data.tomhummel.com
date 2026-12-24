#!/usr/bin/env python3
"""Repeat the emulator experiments in METHODOLOGY.md and record what happened.

Usage: uv run experiments.py --rom GAME.gba --emu ./emu   (build emu first, see emu.c)

Works on temporary copies of the ROM and save. Writes data/experiments.json.
Takes a few minutes.
"""
import argparse
import json
import shutil
import struct
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

import decode
from screens import BOOT

HERE = Path(__file__).parent
LOAD = BOOT + ["tap DOWN 6 30", "tap A 6 300", "tap A 6 400", "run 800"]  # to the world map
LAW = "tap L 6 90"
REPORT = ["restore map.st", "tap START 6 90", "tap DOWN 6 30", "tap A 6 120", "tap DOWN 6 20", "tap A 6 150"]
UNIT_PAGE = ["restore map.st", "tap START 6 90", "tap A 6 150", "tap A 6 90"]
LIZA = 5  # unit slot, counted from 0; three pages right of the first unit shown


class Emulator:
    def __init__(self, emu, rom):
        self.emu = Path(emu).resolve()
        self.dir = Path(tempfile.mkdtemp())
        shutil.copyfile(rom, self.dir / "game.gba")
        shutil.copyfile(HERE / "input/ffta.sav", self.dir / "play.sav")

    def run(self, commands):
        script = "".join(c + "\n" for c in commands).encode()
        subprocess.run([str(self.emu), "game.gba", "play.sav"], input=script, cwd=self.dir,
                       check=True, timeout=900)

    def read(self, name):
        return (self.dir / name).read_bytes()


def pixels(ppm):
    return ppm.split(b"\n", 3)[3]


def cleared_on_screen(pages):
    """Report entries drawn with a white number (cleared) rather than a grey one."""
    done = []
    for page, ppm in enumerate(pages):
        px = pixels(ppm)
        for row, cy in enumerate((84, 116, 148)):
            for col, cx in enumerate((39, 71, 103, 135, 167, 199)):
                n = page * 18 + row * 6 + col + 1
                white = sum(min(px[(y * 240 + x) * 3:(y * 240 + x) * 3 + 3]) > 225
                            for y in range(cy - 5, cy + 6) for x in range(cx - 10, cx + 11))
                if n <= 300 and white > 20:
                    done.append(n)
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", required=True)
    ap.add_argument("--emu", required=True)
    args = ap.parse_args()
    e = Emulator(args.emu, args.rom)
    save = decode.ordinary_save((HERE / "input/ffta.sav").read_bytes())["buf"]
    out = {}

    def copies():
        return [c["slot_byte"] for c in decode.slots(e.read("play.sav"))]

    # What resuming the quicksave, or loading the regular save, leaves in the file.
    resume = BOOT + ["tap A 6 300", "tap A 6 200", "tap A 6 200", "tap LEFT 6 30", "tap A 6 900", "run 600"]
    out["save_copy_types_before"] = copies()
    e.run(resume)
    out["save_copy_types_after_resume"] = copies()
    shutil.copyfile(HERE / "input/ffta.sav", e.dir / "play.sav")

    e.run(LOAD + ["state map.st", "dump map.ram"])
    out["save_copy_types_after_load"] = copies()
    ram = e.read("map.ram")
    out["bytes_that_differ_after_loading"] = [f"0x{o:04X}" for o in range(0x2FC4) if ram[o] != save[o]]

    # Where each unit's name pointer leads, against the table byte 0x106 picks.
    rom = Path(args.rom).read_bytes()
    pointers = []
    for i in range(24):
        at = 0x80 + i * 0x108
        if save[at + 9]:
            p = struct.unpack_from("<I", ram, at)[0]
            kind, index = save[at + 0x106], struct.unpack_from("<H", save, at)[0]
            table = {0: decode.RECRUITS, 1: decode.STORY_NAMES}.get(kind)
            want = 0x02001F1C if table is None else struct.unpack_from("<I", rom, table + 4 * index)[0]
            pointers.append({"slot": i + 1, "byte_0x106": kind, "pointer": f"0x{p:08X}", "matches": p == want})
    out["name_pointers"] = pointers

    pages = REPORT[:]
    for n in range(17):
        pages += [f"shot r{n}.ppm", "tap R 6 60"]
    e.run(pages)
    out["mission_report_cleared"] = cleared_on_screen([e.read(f"r{n}.ppm") for n in range(17)])

    def changes(offsets):
        """Which bytes, raised by one, alter the Law screen."""
        cmds = ["restore map.st", LAW, "shot base.ppm"]
        for o in offsets:
            cmds += ["restore map.st", f"poke {0x02000000 + o:x} {(ram[o] + 1) & 255:x}", LAW, f"shot p{o}.ppm"]
        e.run(cmds)
        return [f"0x{o:04X}" for o in offsets if e.read(f"p{o}.ppm") != e.read("base.ppm")]

    block = [o for o in range(0x2E3A, 0x2E72) if ram[o]]
    out["law_screen_poke_0x2E3A_block"] = {"tried": len(block), "changed": changes(block)}
    out["law_screen_poke_date_bytes"] = {"tried": 4, "changed": changes([0x1F68, 0x1F69, 0x1F6A, 0x1F6B])}

    cmds = []
    for s in range(7):
        cmds += ["restore map.st", f"poke 2001f6a {s:x}", LAW, f"shot set{s}.ppm"]
    e.run(cmds)
    out["distinct_law_screens_for_sets_0_to_6"] = len({e.read(f"set{s}.ppm") for s in range(7)})

    # Take off each of Liza's items and watch bytes 0x0C to 0x14.
    base = UNIT_PAGE + ["tap RIGHT 6 40", "tap RIGHT 6 40", "tap RIGHT 6 60", "tap A 6 90"]
    cmds = []
    for item in range(5):
        cmds += base + ["tap DOWN 6 20"] * item + ["tap L 6 90", f"dump item{item}.ram"]
    e.run(cmds)
    at = 0x80 + LIZA * 0x108
    out["remove_equipment"] = [
        {"item": n + 1, "removed": e.read(f"item{n}.ram")[at + 0x2A:at + 0x34] != save[at + 0x2A:at + 0x34],
         "bytes_0x0C_to_0x14": e.read(f"item{n}.ram")[at + 0x0C:at + 0x15].hex(" ")} for n in range(5)]
    out["bytes_0x0C_to_0x14_in_save"] = save[at + 0x0C:at + 0x15].hex(" ")

    # Travel to a town, open its pub and accept a mission, watching the quest entries.
    def entries(name):
        ram_ = e.read(name)
        found = {}
        for at in range(0x21C8, 0x25C8, 16):
            mission = struct.unpack_from("<H", ram_, at)[0] & 0x1FF
            if mission:
                found[mission] = ram_[at:at + 16]
        return found

    e.run(["restore map.st", "tap RIGHT 50 30", "tap A 6 400", "dump arrive.ram",
           "tap A 6 200", "tap A 6 200", "run 300", "tap B 6 150", "tap DOWN 6 40",
           "tap A 6 200", "dump pub.ram", "state pub.st"])
    e.run(["restore pub.st", "tap DOWN 4 20"] + ["tap A 6 200"] * 8 + ["dump accept.ram"])
    before, arrive, pub, accept = (entries(n) for n in ("map.ram", "arrive.ram", "pub.ram", "accept.ram"))

    def moves(a, b):
        return dict(sorted(Counter(f"{a[q][2]:02x}>{b[q][2]:02x}" for q in a if q in b).items()))

    taken = [q for q in pub if q in accept and accept[q][2] == 0 and pub[q][2] != 0]
    ram_ = e.read("accept.ram")
    out["quests"] = {
        "state_changes_on_the_road": moves(before, arrive),
        "state_changes_on_opening_the_pub_list": moves(arrive, pub),
        "waiting_entries_dropped_on_the_road": sorted(
            {before[q][3] for q in before if q not in arrive and before[q][2] == 0x0C}),
        "accepted": [{"mission": q, "before": pub[q][:8].hex(" "), "after": accept[q][:8].hex(" ")} for q in taken],
        "units_dispatched_to_it": sum(struct.unpack_from("<H", ram_, 0x80 + i * 0x108 + 0x16)[0] in taken
                                      for i in range(24)) if taken else 0,
    }

    def job_elements(job):
        packed = struct.unpack_from("<I", rom, decode.JOBS + 52 * job + 18)[0]
        return [(packed >> 3 * k) & 7 for k in range(1, 9)]

    # Re-equip an item, then change job, and watch Liza's affinities.
    liza = 0x80 + LIZA * 0x108
    page = UNIT_PAGE + ["tap RIGHT 6 40", "tap RIGHT 6 40", "tap RIGHT 6 60"]
    e.run(page + ["tap A 6 90", "tap L 6 90", "tap A 6 120", "tap A 6 120", "dump equip.ram"])
    e.run(page + ["tap DOWN 6 20", "tap DOWN 6 20", "tap A 6 150", "tap RIGHT 6 90", "tap A 6 120",
                  "tap LEFT 6 40", "tap A 6 150", "tap A 6 150", "tap A 6 150", "dump job.ram"])
    equip, job = e.read("equip.ram"), e.read("job.ram")
    out["affinities"] = {
        "liza_in_save": list(save[liza + 0x0D:liza + 0x15]),
        "after_re_equipping": list(equip[liza + 0x0D:liza + 0x15]),
        "job_before_and_after": [save[liza + 7], job[liza + 7]],
        "after_changing_job": list(job[liza + 0x0D:liza + 0x15]),
        "the_new_job_in_the_rom": job_elements(job[liza + 7]),
    }

    # Meet a clan on the road, set the enemies' health to zero, and see what winning changes.
    e.run(["restore map.st", "tap RIGHT 50 30", "tap A 6 400", "tap B 6 90", "tap LEFT 50 20",
           "tap UP 15 40", "tap A 6 600", "run 300", "dump meet.ram"]
          + ["tap A 6 120"] * 3 + ["tap A 6 90"] * 14
          + ["tap START 6 90", "tap A 6 600", "run 600", "tap A 6 600", "tap A 6 600"]
          + [f"poke {0x02002FC4 + n * 0x108 + 0x18 + b:x} 0" for n in range(6) for b in (0, 1)]
          + ["tap A 6 300"] * 6 + ["run 300", "dump won.ram"])
    met, won = e.read("meet.ram"), e.read("won.ram")
    out["win_a_battle"] = {
        "battle_counter_0x1F6C": [met[0x1F6C], won[0x1F6C]],
        "units_whose_turn_count_reset": sum(met[at + 0x101] > 0 and won[at + 0x101] == 0
                                            for at in range(0x80, 0x80 + 24 * 0x108, 0x108)),
        "bytes_changed_in_the_saved_area": sum(a != b for a, b in zip(met[:0x2FC4], won[:0x2FC4])),
        "gil_gained": struct.unpack_from("<I", won, 0x1F64)[0] - struct.unpack_from("<I", met, 0x1F64)[0],
        "enemies_matching_their_job_affinities": sum(
            list(met[at + 0x0D:at + 0x15]) == job_elements(met[at + 7])
            for at in range(0x2FC4, 0x2FC4 + 6 * 0x108, 0x108)),
        "units_with_changed_bytes_0x0C_to_0x14": sum(met[at + 0x0C:at + 0x15] != won[at + 0x0C:at + 0x15]
                                                    for at in range(0x80, 0x80 + 24 * 0x108, 0x108)),
    }

    shutil.rmtree(e.dir)
    (HERE / "data/experiments.json").write_text(json.dumps(out, indent=1) + "\n")
    print("wrote data/experiments.json")


if __name__ == "__main__":
    main()
