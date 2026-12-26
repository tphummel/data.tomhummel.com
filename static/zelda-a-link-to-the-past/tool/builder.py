"""What the browser page calls: decode an uploaded save and render its report."""
import json
from pathlib import Path

import decode
import render

TABLES = Path(decode.__file__).parent / "data/tables.json"


def build(data, name):
    """(ok, message, html, markdown, json) for the bytes of an .srm or .sav file."""
    data = bytes(data.to_py() if hasattr(data, "to_py") else data)
    fail = lambda message: (False, message, "", "", "")
    tables = json.loads(TABLES.read_text())
    try:
        save = decode.decode(data, tables, name)
    except ValueError:
        return fail("No A Link to the Past file with a valid checksum was found. This reads the 8 KB .srm of the "
                    "SNES game or the 8 KB .sav of the GBA cartridge.")
    except Exception as error:
        return fail(f"The save was found but could not be decoded ({type(error).__name__}).")
    try:
        markdown, page = render.build(save, None, tables, None, screens=False)
    except Exception as error:
        return fail(f"The save was read but the report could not be made ({type(error).__name__}).")
    used = [str(f["slot"]) for f in save["files"]]
    return (True, f"Read {save['release']} " + ("file " if len(used) == 1 else "files ") + ", ".join(used) + ".",
            page, markdown, json.dumps(save, indent=1))
