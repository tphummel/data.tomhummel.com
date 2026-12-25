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
    if len(data) < decode.SIZE:
        return fail("That file is too small to be a Tetris DX save, which is 8 KB.")
    try:
        save = decode.decode(data, json.loads(TABLES.read_text()), name)
    except AssertionError:
        return fail("No Tetris DX save was found in that file. If it is a dump of a Tetris DX cartridge, "
                    "the cartridge has probably lost its saved data (often a flat battery).")
    except Exception as error:
        return fail(f"The save was found but could not be decoded ({type(error).__name__}).")
    try:
        markdown, page = render.build(save, None, screens=False)
    except Exception as error:
        return fail(f"The save was read but the report could not be made ({type(error).__name__}).")
    made = sum(p["checksum_ok"] for p in save["profiles"][:3])
    return True, f"Read {made} profile{'' if made == 1 else 's'}.", page, markdown, json.dumps(save, indent=1)
