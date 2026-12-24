"""What the browser page calls: decode an uploaded save and render its report."""
import json
from pathlib import Path

import decode
import render

TABLES = Path(decode.__file__).parent / "data/tables.json"


def build(data, name):
    """(ok, message, html, markdown, json) for the bytes of a .sav file."""
    data = bytes(data.to_py() if hasattr(data, "to_py") else data)
    fail = lambda message: (False, message, "", "", "")
    try:
        save = decode.decode(data, json.loads(TABLES.read_text()), name)
    except AssertionError:
        return fail("No Fire Emblem: The Sacred Stones save was found in that file.")
    except Exception as error:
        return fail(f"The save was found but could not be decoded ({type(error).__name__}). "
                    "It may be from a different region or game version.")
    used = [str(s["slot"]) for s in save["slots"] if s["used"]]
    if not used:
        return fail("No Fire Emblem: The Sacred Stones file with a valid checksum was found in that save.")
    try:
        markdown, page = render.build(save, None, screens=False)
    except Exception as error:
        return fail(f"The save was read but the report could not be made ({type(error).__name__}).")
    return True, "Read " + ("file " if len(used) == 1 else "files ") + ", ".join(used) + ".", page, markdown, json.dumps(save, indent=1)
