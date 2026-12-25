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
        return fail("No Advance Wars save was found in that file.")
    except Exception as error:
        return fail(f"The save was found but could not be decoded ({type(error).__name__}). "
                    "It may be from a different region or game version.")
    try:
        markdown, page = render.build(save, None)
    except Exception as error:
        return fail(f"The save was read but the report could not be made ({type(error).__name__}).")
    count = len(save["battles"])
    return True, f"Read the profile and {count} saved battle{'' if count == 1 else 's'}.", page, markdown, json.dumps(save, indent=1)
