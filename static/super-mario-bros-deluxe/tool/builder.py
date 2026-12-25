"""What the browser page calls: decode an uploaded save and render its report."""
import json

import decode
import render


def build(data):
    """(ok, message, html, markdown, json) for the bytes of a .sav file."""
    data = bytes(data.to_py() if hasattr(data, "to_py") else data)
    fail = lambda message: (False, message, "", "", "")
    try:
        save = decode.decode(data, decode.load_tables())
        markdown, page = render.build(save)
    except decode.NotASave as error:
        return fail(str(error))
    except Exception as error:
        return fail(f"The save was found but could not be decoded ({type(error).__name__}). "
                    "It may be damaged or from a different game version.")
    bad = [name for name, ok in save["checks"].items() if not ok]
    message = "Read the save."
    if bad:
        message += f" Blocks with a bad checksum are left out: {', '.join(bad)}."
    return True, message, page, markdown, json.dumps(save, indent=1)
