"""What the browser page calls: decode an uploaded save and render its report."""
import json

import decode
import render



def build(data, name):
    """(ok, message, html, markdown, json) for the bytes of a .sav file."""
    data = bytes(data.to_py() if hasattr(data, "to_py") else data)
    fail = lambda message: (False, message, "", "", "")
    try:
        save = decode.decode(data, name)
    except AssertionError:
        return fail("No Super Mario Advance save was found in that file.")
    except Exception as error:
        return fail(f"The save was found but could not be decoded ({type(error).__name__}).")
    if not save["shared"] and not any(f["used"] for f in save["files"]):
        return fail("The save was found, but none of its records pass their checksums.")
    try:
        markdown, page = render.build(save, None, screens=False)
    except Exception as error:
        return fail(f"The save was read but the report could not be made ({type(error).__name__}).")
    used = [f["file"] for f in save["files"] if f["used"]]
    message = "Read " + ("file " if len(used) == 1 else "files ") + ", ".join(used) + "." if used \
        else "Read the save. All three files are new."
    return True, message, page, markdown, json.dumps(save, indent=1)
