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
    tables = json.loads(TABLES.read_text())
    try:
        save = decode.decode(data, tables, name)
    except AssertionError:
        return fail("No Super Mario Advance 4 save was found in that file.")
    except Exception as error:
        return fail(f"The save was found but could not be decoded ({type(error).__name__}). "
                    "It may be from a different region or game version.")
    used = [str(f["file"]) for f in save["files"] if f["copies"]]
    if not used:
        return fail("The cartridge's records were found, but no game file with a valid checksum.")
    try:
        markdown, page = render.build([save], tables, None, screens=False)
    except Exception as error:
        return fail(f"The save was read but the report could not be made ({type(error).__name__}).")
    return True, "Read " + ("file " if len(used) == 1 else "files ") + ", ".join(used) + ".", page, markdown, json.dumps(save, indent=1)
