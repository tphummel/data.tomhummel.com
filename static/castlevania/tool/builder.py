"""What the browser pages call: decode an uploaded save and render its report.

One game is loaded per page, so `decode` and `render` are that game's modules.
"""
import json

import decode
import render

# header text, slots in the file, bytes a save must have
GAMES = {
    "circle-of-the-moon": ("Circle of the Moon", b"DRACULA AGB", 8, 0x1E90),
    "harmony-of-dissonance": ("Harmony of Dissonance", b"CASTLEVANIA1", 3, 0xC44),
    "aria-of-sorrow": ("Aria of Sorrow", b"CASTLEVANIA2", 6, 0x1AF0),
}


def only_slot(data, slots, keep):
    """A copy of the save with every slot but `keep` blanked."""
    out = bytearray(data)
    for n in range(slots):
        if n != keep:
            at = decode.FIRST_SLOT + n * decode.SLOT_SIZE
            out[at:at + decode.SLOT_SIZE] = bytes(decode.SLOT_SIZE)
    return bytes(out)


def report(data):
    decoded = decode.decode(data, decode.load_reference())
    if not decoded["files"]:
        return decoded, "", ""
    title = next(title for title, magic, *_ in GAMES.values() if data.startswith(magic))
    return (decoded, *render.build(decoded, own=False).output(title))


def build(data, game):
    """(ok, message, html, markdown, json) for the bytes of a .sav file."""
    data = bytes(data.to_py() if hasattr(data, "to_py") else data)
    fail = lambda message: (False, message, "", "", "")
    title, magic, slots, size = GAMES[game]
    if not data.startswith(magic) or len(data) < size:
        other = [t for t, m, _, _ in GAMES.values() if data.startswith(m) and t != title]
        if other:
            return fail(f"That save is for {other[0]}. Use the {other[0]} builder.")
        return fail(f"No Castlevania: {title} save was found in that file.")
    # A slot that cannot be decoded (never used, erased or damaged) is left out, not fatal.
    skipped = 0
    for n in range(slots):
        at = decode.FIRST_SLOT + n * decode.SLOT_SIZE
        if not any(data[at:at + decode.SLOT_SIZE]):
            continue
        try:
            report(only_slot(data, slots, n))
        except Exception:
            data = data[:at] + bytes(decode.SLOT_SIZE) + data[at + decode.SLOT_SIZE:]
            skipped += 1
    try:
        decoded, markdown, page = report(data)
    except Exception as error:
        return fail(f"The save was found but could not be decoded ({type(error).__name__}). "
                    "It may be from a different region or game version.")
    files = decoded["files"]
    if not files:
        return fail("No save file that could be read was found. It may be from a different region.")
    message = "Read " + ", ".join(f"{f['name'] or 'unnamed'} ({f['play_time']})" for f in files) + "."
    if skipped:
        message += f" {skipped} slot{'s' if skipped > 1 else ''} could not be read and were left out."
    if any(f.get("checksum_ok") is False for f in files):
        message += " Warning: a checksum does not match, so values may be wrong."
    return True, message, page, markdown, json.dumps(decoded)
