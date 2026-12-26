"""What the browser page calls: decode an uploaded save and render its report."""
import json

import decode
import mapview
import render


def build(data, name):
    """(ok, message, html, markdown, json) for the bytes of a .srm file."""
    data = bytes(data.to_py() if hasattr(data, "to_py") else data)
    fail = lambda message: (False, message, "", "", "")
    if len(data) != decode.SIZE:
        return fail("A Super Metroid save is exactly 8 KiB, and that file is not.")
    try:
        cart = decode.decode_cart(data, mapview.TABLES, name)
    except AssertionError:
        return fail("No Super Metroid save was found in that file.")
    except Exception as error:
        return fail(f"The save was found but could not be decoded ({type(error).__name__}).")
    good = [s["slot"] for s in cart["slots"] if s["state"] == "ok"]
    if not good:
        return fail("No Super Metroid file with a valid checksum was found in that save.")
    cart["slots"] = [s if s["state"] == "ok" else dict(s, state="empty") for s in cart["slots"]]
    save = {"carts": [cart]}
    try:
        markdown, page = render.build(save, None, screens=False)
    except Exception as error:
        return fail(f"The save was read but the report could not be made ({type(error).__name__}).")
    return True, "Read " + ("file " if len(good) == 1 else "files ") + ", ".join(good) + ".", page, markdown, json.dumps(save, indent=1)
