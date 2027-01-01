#!/usr/bin/env python3
"""Save an Immaculate Grid snapshot from a HAR of your stats page. No network access.

    uv run tools/immaculate-grid/import.py ~/Downloads/immaculate-grid.har

To capture: log in, open https://www.sports-reference.com/immaculate-grid/baseball/stats
with the browser's Network tab recording, reload, and save as HAR. Keep the HAR
out of the repo: it can contain your login cookie.

Only the fields listed below are copied, into
data/immaculate-grid/raw/<capture date>/. Existing snapshots are never changed.
"""

import base64
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "immaculate-grid" / "raw"
ATTEMPT_FIELDS = ("gridId", "score", "rarity")
STATS_FIELDS = ("overallStats", "streaks", "topPlayers", "topTeams", "topCategories")


def body(entry):
    content = entry["response"]["content"]
    text = content.get("text", "")
    if content.get("encoding") == "base64":
        text = base64.b64decode(text).decode()
    return text


def find(entries, pattern):
    """Latest successful response whose path matches pattern."""
    for entry in reversed(entries):
        path = entry["request"]["url"].split("?")[0]
        if entry["response"]["status"] == 200 and re.search(pattern, path) and body(entry):
            return entry
    sys.exit(f"The HAR has no response matching {pattern!r}. Reload the stats page while recording.")


def grid_dates(html):
    """Grid id -> date, from the page's embedded Nuxt data."""
    match = re.search(r'id="__NUXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not match:
        sys.exit("The stats page has no embedded grid list.")
    raw = json.loads(match.group(1))
    # Each object holds indexes into the flat array.
    dates = {}
    for value in raw:
        if isinstance(value, dict) and "gridId" in value and "date" in value:
            dates[str(raw[value["gridId"]])] = raw[value["date"]]
    return dates


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    entries = json.loads(Path(sys.argv[1]).read_text())["log"]["entries"]

    grids = find(entries, r"/immaculate-grid/api/br/users/[^/]+/grids$")
    stats = json.loads(body(find(entries, r"/api/br/users/[^/]+/stats/\d+/all$")))
    dates = grid_dates(body(find(entries, r"/immaculate-grid/baseball/stats$")))

    captured = datetime.datetime.fromisoformat(grids["startedDateTime"].replace("Z", "+00:00"))
    out = DATA / captured.astimezone().date().isoformat()
    if out.exists():
        sys.exit(f"{out.relative_to(ROOT)} already exists, so nothing was written.")

    # Oldest attempt first, so the report can take the first attempt at a grid.
    raw = sorted(json.loads(body(grids)), key=lambda a: (a["gridId"], a["attemptId"]))
    attempts = [{k: a[k] for k in ATTEMPT_FIELDS if k in a} for a in raw]
    missing = [a["gridId"] for a in attempts if str(a["gridId"]) not in dates]
    if missing:
        sys.exit(f"No date for grids {missing[:5]}.")
    for attempt in attempts:
        attempt["date"] = dates[str(attempt["gridId"])]

    names = {}
    for player in stats["topPlayers"]:
        for entry in entries:
            if entry["request"]["url"].split("?")[0].endswith(f"/players/{player['id']}") and body(entry):
                info = json.loads(body(entry))
                names[player["id"]] = {"name": info["name"], "link": info["link"]}
                break

    out.mkdir(parents=True)
    for name, value in (
        ("attempts", attempts),
        ("stats", {k: stats[k] for k in STATS_FIELDS}),
        ("players", names),
    ):
        (out / f"{name}.json").write_text(json.dumps(value, separators=(",", ":")) + "\n")
    print(f"Saved {out.relative_to(ROOT)}: {len(attempts)} attempts, "
          f"{attempts[0]['date']} to {attempts[-1]['date']}, {len(names)} player names")


if __name__ == "__main__":
    main()
