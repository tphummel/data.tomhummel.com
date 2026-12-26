# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown"]
# ///
"""Build index.html and report.md from data/, screens/ and METHODOLOGY.md.

Usage: uv run render.py
"""
import base64
import importlib.util
import json
from collections import Counter
from html import escape
from pathlib import Path

import markdown

HERE = Path(__file__).parent
# The page style and the Markdown-and-HTML writer are the FFTA report's.
spec = importlib.util.spec_from_file_location("ffta_render", HERE.parent / "ffta/render.py")
ffta = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ffta)

SERIES = ["Pawn", "Knight", "Bishop", "Queen", "Championship"]
CLASSES = ["Beginner", "Standard", "Expert", "Master"]
SCREENS = [("replay", "The Champion Replay of the record run, with the buttons pressed"),
           ("finish", "The replay crossing the line in 1'47\"35"),
           ("ghost", "The Champion Ghost stored on the cartridge"),
           ("rankings", "BIGTOM's Championship ranking"),
           ("vermilion", "Jet Vermilion, one press up from the first machine"),
           ("files", "The two files")]


def clock(t):
    minutes, rest = divmod(t, 6000)
    return f"{minutes}'{rest // 100:02}\"{rest % 100:02}" if minutes else f"{rest // 100}\"{rest % 100:02}"


def timed(e):
    return f"{clock(e['time'])} {e['machine']}" if e else ""


EXTRAS = ["Sly Joker", "The Stingray", "Silver Thunder", "Falcon Mk-II", "Fighting Comet", "Jet Vermilion"]


def extras(f):
    """The extra machines a file can pick. The Jet Vermilion flag adds it whatever the count."""
    have = EXTRAS[:f["extra_machines"]]
    return have + ["Jet Vermilion"] if f["vermilion_flag"] and f["extra_machines"] < 6 else have


def hero(doc, d):
    g = d["ghost"]
    times = sum(len(c["times"]) for f in d["files"] for c in f["courses"])
    facts = [("Files", len(d["files"])), ("Times in the files' rankings", times),
             ("Championship record", clock(g["time"])), ("Championship best lap", clock(g["best_lap"])),
             ("Grand Prix clears", sum(len(c) for f in d["files"] for m in f["clears"].values() for c in m.values())),
             ("BIGTOM's extra machines", f"{len(extras(d['files'][0]))} of 6")]
    doc.both("# F-Zero: Maximum Velocity\n\n*One cartridge save · BIGTOM and TOM2010*\n",
             '<header><p class="kicker">F-Zero: Maximum Velocity</p><h1>BIGTOM</h1><p>and TOM2010</p><dl>'
             + "".join(f"<div><dt>{k}</dt><dd>{escape(str(v))}</dd></div>" for k, v in facts) + "</dl></header>")
    doc.md.append("\n".join(["| Field | Value |", "|---|---|"] + [f"| {k} | {v} |" for k, v in facts]) + "\n")


def screens(doc):
    md, html = [], []
    for name, caption in SCREENS:
        data = base64.b64encode((HERE / f"screens/{name}.png").read_bytes()).decode()
        md.append(f"![{caption}](screens/{name}.png)\n")
        html.append(f'<figure style="margin:0"><img style="width:100%;image-rendering:pixelated" '
                    f'src="data:image/png;base64,{data}" alt="{escape(caption)}">'
                    f"<figcaption>{escape(caption)}</figcaption></figure>")
    doc.both("\n".join(md), '<div style="display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(20rem,1fr))">'
             + "".join(html) + "</div>")


def racing_line(replay, best):
    """The car's path through the five laps, with the fastest one drawn on top."""
    trace = [p for p in replay["trace"] if p[2] < 5]
    start = next(i for i, p in enumerate(trace) if p[:2] != trace[0][:2])
    trace = trace[max(start - 1, 0):]
    xs, ys = [p[0] for p in trace], [p[1] for p in trace]
    pad = .4
    box = f"{min(xs) - pad:.2f} {min(ys) - pad:.2f} {max(xs) - min(xs) + 2 * pad:.2f} {max(ys) - min(ys) + 2 * pad:.2f}"
    lines = []
    for lap in sorted(range(5), key=lambda n: n == best):
        points = " ".join(f"{x},{y}" for x, y, n in trace if n == lap)
        style = 'stroke="#e8467c" stroke-width=".09"' if lap == best else 'stroke="#888" stroke-width=".05" opacity=".55"'
        lines.append(f'<polyline fill="none" {style} stroke-linejoin="round" points="{points}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" role="img" aria-label="Racing line of the '
            f'record run" style="max-height:36rem;width:100%">{"".join(lines)}</svg>')


def ghost(doc, d, replay):
    g = d["ghost"]
    totals = replay["lap_totals"]
    laps = [b - a for a, b in zip([0] + totals, totals)]
    best = laps.index(min(laps))
    doc.heading(2, "The record run", "record-run")
    doc.para(f"The cartridge keeps a recording of the best Championship run: {g['name']} in {g['machine']}, "
             f"{clock(g['time'])} on Synobazz. It is the buttons held on every frame, so the game can drive the race "
             "again. These lap times come from replaying it.")
    doc.table(["Lap", "Time", "Total"], [[n + 1, clock(t), clock(total)] for n, (t, total) in
                                         enumerate(zip(laps, totals))], numeric=(0, 1, 2))
    doc.heading(3, "Racing line", "racing-line")
    doc.para(f"The car's position through all five laps. Lap {best + 1}, the fastest, is in pink.")
    doc.both("*The drawing is in `index.html`.*\n", racing_line(replay, best))
    doc.heading(3, "What was pressed", "inputs")
    held, frames = g["frames_held"], g["frames"]
    boost = g["l_and_r_together"]
    doc.para(f"{frames:,} frames were recorded, including the countdown and a little after the finish. The brake "
             f"(B) was never touched. L and R together, the boost control, were held {boost['presses']} separate times.")
    doc.table(["Button", "Frames held", "Share"],
              [[k, f"{v:,}", f"{v / frames:.0%}"] for k, v in held.items()], numeric=(1, 2))


def records(doc, d):
    doc.heading(2, "Course records", "records")
    doc.para("The best time each file holds on each course, and the best single lap on the cartridge.")
    for series in SERIES:
        rows = []
        for i, course in enumerate(d["mixed"]):
            if course["series"] == series:
                best = [f["courses"][i]["times"] for f in d["files"]]
                lap = course["best_lap"]
                rows.append([f"{course['area']}, {course['circuit']}"] + [timed(t[0]) if t else "" for t in best]
                            + [f"{timed(lap)} ({lap['name']})" if lap else ""])
        doc.heading(3, series, "records-" + series.lower())
        doc.table(["Course"] + [f["name"] for f in d["files"]] + ["Best lap"], rows)


def clears(doc, d):
    doc.heading(2, "Grand Prix clears", "grand-prix")
    doc.para("Which classes each machine has cleared: B Beginner, S Standard, E Expert, M Master.")
    for f in d["files"]:
        doc.heading(3, f["name"], "clears-" + f["name"].lower())
        rows = [[machine] + [" ".join(c[0] for c in series[s]) for s in SERIES[:4]]
                for machine, series in f["clears"].items() if any(series.values())]
        doc.table(["Machine"] + SERIES[:4], rows)


def settings(doc, d):
    doc.heading(2, "Unlocks and settings", "unlocks")
    rows = [[f["name"], f"{len(extras(f))} of 6", "open" if f["queen_open"] else "locked",
             "open" if f["championship_open"] else "locked", f"x{f['options']['spare_machines']}",
             f"Type {f['options']['controller_type']}", "on" if f["options"]["music"] else "off"]
            for f in d["files"]]
    doc.table(["File", "Extra machines", "Queen", "Championship", "Spare machines", "Controller", "Music"], rows)
    b = d["files"][0]
    doc.para(f"On top of the four machines every file starts with, BIGTOM has {', '.join(extras(b)[:-1])} and {extras(b)[-1]}. "
             "Jet Vermilion came from its password. It is not in the list until you go backwards past the first "
             "machine: press Up on the Grand Prix screen, or Left in Training.")
    doc.heading(3, "How machines unlock", "unlock-rules")
    doc.para("The game counts how many of five conditions a file meets, with any machines, and hands out that "
             "many machines in a fixed order. Which condition was met does not matter.")
    doc.table(["Condition"] + [f["name"] for f in d["files"]],
              [[label] + ["met" if f["conditions"][n][1] else "" for f in d["files"]]
               for n, (label, _) in enumerate(b["conditions"])])
    doc.table(["Conditions met", "Adds"], [[n + 1, name] for n, name in enumerate(EXTRAS[:5])], numeric=(0,))
    doc.para("Jet Vermilion joins the normal list only once the other five are unlocked, and then needs one of: "
             "its password, a Master clear of every series with each of the other nine machines, or 255 "
             "Championship clears. Queen opens with Expert or better in Pawn, Knight and Bishop. The "
             "Championship opens once all three have been cleared in any class. The game counts Championship "
             "clears only after all five conditions are met, so both files show none.")


def habits(doc, d):
    doc.heading(2, "Where the times came from", "modes")
    doc.para("Each ranking entry records its machine and race mode. Only the best ten per course survive, so this "
             "counts the surviving times, not every race.")
    for f in d["files"]:
        counts = Counter((e["machine"], e["mode"]) for c in f["courses"] for e in c["times"])
        machines = [m for m in f["clears"] if any(k[0] == m for k in counts)]
        modes = ["Grand Prix", "Training", "Link"]
        doc.heading(3, f["name"], "modes-" + f["name"].lower())
        doc.table(["Machine"] + modes + ["All"],
                  [[m] + [counts[m, k] for k in modes] + [sum(counts[m, k] for k in modes)] for m in machines],
                  numeric=(1, 2, 3, 4))


def rankings(doc, d):
    doc.heading(2, "Every ranking", "rankings")
    doc.para("All the tables: each file's own, then the Mixed Rankings, which also hold other players' times. "
             "G marks a Grand Prix or Championship time, T Training, L link.")
    short = lambda e: f"{clock(e['time'])} {e['machine']} {e['mode'][0]}" if e else ""
    for i, course in enumerate(d["mixed"]):
        columns = [f["courses"][i]["times"] for f in d["files"]] + [course["times"]]
        depth = max(len(c) for c in columns)
        rows = []
        for p in range(depth):
            row = [p + 1] + [short(c[p]) if p < len(c) else "" for c in columns[:-1]]
            row.append(f"{short(columns[-1][p])}, {columns[-1][p]['name']}" if p < len(columns[-1]) else "")
            rows.append(row)
        doc.heading(3, f"{course['area']}, {course['circuit']} ({course['series']} {course['number']})",
                    f"course-{course['series'].lower()}-{course['number']}")
        doc.table(["Place"] + [f["name"] for f in d["files"]] + ["Mixed"], rows, numeric=(0,))


def save_file(doc, d):
    doc.heading(2, "What is in the save", "save-file")
    last = next(f["name"] for f in d["files"] if f["slot"] == d["last_file_selected"])
    doc.para(f"The save counter reads {d['save_counter']}. It goes up as the game saves and wraps around at 256, "
             f"so it is not a total. The last file selected was {last}. Nothing decoded records a date or a play time.")
    doc.para("Almost every byte that is not zero or filler is explained. These are not:")
    b = d["files"][0]
    doc.table(["Where", "Value", "Note"], [
        ["BIGTOM, +0x10", b["unknown_0x10"], f"Reads as the name {b['unknown_0x10_as_name']}"],
        ["BIGTOM, +0x2F", b["unknown_0x2f"], "0 for TOM2010"],
        ["Ghost, +0x0E", d["ghost"]["unknown_0x0e"], "First two bytes match the default ghost"]])


def left(doc, d):
    doc.heading(2, "What is left", "what-is-left")
    f = d["files"][0]
    missing = [f"{s} {c}" for s in SERIES[:4] for c in CLASSES
               if not any(c in m[s] for m in f["clears"].values())]
    doc.para(f"For BIGTOM. Series and class pairs never cleared with any machine: {', '.join(missing)}.")
    doc.bullets([
        "Falcon Mk-II: clear Queen on Expert or Master.",
        "Fighting Comet: after that, a Master clear in each of Knight, Bishop and Queen (Pawn is done).",
        "Jet Vermilion then appears in its normal place, after Fighting Comet, since the password is already in.",
    ])
    total = len(f["clears"]) * 16
    done = sum(len(c) for m in f["clears"].values() for c in m.values())
    doc.para(f"Clearing every class of every series with all ten machines would be {total} clears; "
             f"BIGTOM has {done}.")


def main():
    d = json.loads((HERE / "data/save.json").read_text())
    replay = json.loads((HERE / "data/replay.json").read_text())
    doc = ffta.Doc()
    hero(doc, d)
    nav_at = len(doc.html)
    screens(doc)
    ghost(doc, d, replay)
    for section in (records, clears, settings, habits, rankings, save_file, left):
        section(doc, d)

    appendix = (HERE / "METHODOLOGY.md").read_text()
    doc.toc.append(("appendix", "Appendix"))
    doc.both(appendix, '<section id="appendix">'
             + markdown.markdown(appendix, extensions=["tables", "fenced_code"]) + "</section>")

    doc.html.insert(nav_at, "<nav>" + "".join(f'<a href="#{a}">{escape(t)}</a>' for a, t in doc.toc) + "</nav>")
    (HERE / "report.md").write_text("\n".join(doc.md))
    (HERE / "index.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>F-Zero: Maximum Velocity</title><style>{ffta.CSS}</style><body>"
        + "\n".join(doc.html) + "</body></html>\n")
    import sys
    sys.path.insert(0, str(HERE.parent / "shared"))
    import reportkit
    reportkit.finish(HERE)
    print("wrote report.md and index.html")


if __name__ == "__main__":
    main()
