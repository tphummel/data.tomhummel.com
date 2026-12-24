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
        copy = decode.ordinary_save(data)
    except Exception:
        return fail("No ordinary Final Fantasy Tactics Advance save was found in that file.")
    try:
        latest = decode.decode(copy["buf"], decode.Tables(TABLES))
        save = {"save_file": name, "copy": {k: v for k, v in copy.items() if k != "buf"}, "latest": latest}
        markdown, page = render.build(save)
    except Exception as error:
        return fail(f"The save was found but could not be decoded ({type(error).__name__}). "
                    "It may be from a different region or game version.")
    message = f"Read clan {latest['clan']}, {latest['play_time']} played."
    if not copy["crc_ok"]:
        message += " Warning: the save's checksum does not match, so values may be wrong."
    return True, message, page, markdown, json.dumps(save, indent=1)
