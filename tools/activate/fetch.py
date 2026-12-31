#!/usr/bin/env python3
"""Take a new Activate snapshot for everyone in data/activate/players.json.

    uv run tools/activate/fetch.py               # 4 requests per player
    uv run tools/activate/fetch.py --location    # plus 4: games, rooms, badges, rewards
    uv run tools/activate/fetch.py --dry-run     # list the requests, send nothing

Each URL is requested once, with a pause between requests, and the first
failure stops the run. Finished files are kept in tools/activate/.partial/, so
running again fetches only what is missing. The snapshot moves into
data/activate/raw/<today>/ only when it is complete, then the site is built
as a check. Nothing is committed.
"""

import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "activate"
PARTIAL = Path(__file__).resolve().parent / ".partial"
BASE = os.environ.get("ACTIVATE_API", "https://playactivate.com/api")
LOCATION = 49
PAUSE_SECONDS = 3

PLAYER_FILES = {
    "player": "player/{account}",
    f"player-location-{LOCATION}": f"player/{{account}}/location/{LOCATION}",
    "player-locations": "player/{account}/locations",
    f"player-badges-{LOCATION}": f"player/{{account}}/badges/{LOCATION}",
}
SHARED_FILES = {
    f"location-{LOCATION}-{name}": f"location/{LOCATION}/{name}"
    for name in ("games", "rooms", "badges", "rewards")
}


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read(path):
    return json.loads(path.read_text())


def fetch(url, out):
    tmp = out.with_suffix(".tmp")
    result = subprocess.run(
        ["curl", "-sS", "--max-time", "30", "-o", str(tmp), "-w", "%{http_code}", url],
        capture_output=True,
        text=True,
    )
    try:
        if result.returncode != 0 or result.stdout != "200":
            raise ValueError(result.stderr.strip() or f"HTTP {result.stdout}")
        read(tmp)
    except ValueError as error:
        tmp.unlink(missing_ok=True)
        sys.exit(f"Stopped at {url}: {error}\nNothing was retried. Run again later to resume.")
    tmp.rename(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--location", action="store_true", help="also refetch games, rooms, badges, rewards")
    parser.add_argument("--dry-run", action="store_true", help="list requests without sending them")
    args = parser.parse_args()

    today = datetime.date.today().isoformat()
    final = DATA / "raw" / today
    if final.exists():
        sys.exit(f"{final.relative_to(ROOT)} already exists, so nothing was fetched.")
    snapshots = sorted(p for p in (DATA / "raw").iterdir() if p.is_dir())
    previous = snapshots[-1]
    stage = PARTIAL / today

    wanted = []  # (relative file, endpoint)
    for player in read(DATA / "players.json"):
        for name, endpoint in PLAYER_FILES.items():
            wanted.append((f"players/{player['dir']}/{name}.json", endpoint.format(account=quote(player["account"]))))
    if args.location:
        wanted += [(f"{name}.json", endpoint) for name, endpoint in SHARED_FILES.items()]
    missing = [(f, e) for f, e in wanted if not (stage / f).exists()]

    if args.dry_run:
        for _, endpoint in missing:
            print(f"{BASE}/{endpoint}")
        print(f"{len(missing)} requests")
        return

    stage.mkdir(parents=True, exist_ok=True)
    log = stage / "manifest.json"
    entries = {e["file"]: e for e in read(log)} if log.exists() else {}
    for number, (file, endpoint) in enumerate(missing, 1):
        if number > 1:
            time.sleep(PAUSE_SECONDS)
        out = stage / file
        out.parent.mkdir(parents=True, exist_ok=True)
        url = f"{BASE}/{endpoint}"
        print(f"[{number}/{len(missing)}] {url}", flush=True)
        fetch(url, out)
        entries[file] = {"file": file, "endpoint": url, "fetched_utc": now()}
        log.write_text(json.dumps(list(entries.values()), indent=2) + "\n")

    # Carry unchanged location data forward, keeping its original fetch time.
    old = {e["file"]: e for e in read(previous / "manifest.json")}
    for name in SHARED_FILES:
        file = f"{name}.json"
        if not (stage / file).exists():
            shutil.copy2(previous / file, stage / file)
            entries[file] = old[file]
    log.write_text(json.dumps(list(entries.values()), indent=2) + "\n")

    stage.rename(final)
    print(f"Saved {final.relative_to(ROOT)}")

    report(previous, final)
    with tempfile.TemporaryDirectory() as site:
        subprocess.run(["hugo", "--quiet", "-d", site], cwd=ROOT, check=True)
    print("Site builds. Preview with `hugo server`, then commit data/activate to publish.")


def report(previous, final):
    """Print what changed per player, and flag data the report can't show."""
    games = {g["id"] for g in read(final / f"location-{LOCATION}-games.json")}
    for player in read(DATA / "players.json"):
        new = final / "players" / player["dir"]
        old = previous / "players" / player["dir"]
        scores = read(new / f"player-location-{LOCATION}.json")["scores"]
        line = f"{player['name']}: {len(scores)} levels with a score"
        if old.exists():
            before = {(s["gameId"], s["levelId"]): s["highScore"] for s in read(old / f"player-location-{LOCATION}.json")["scores"]}
            added = sum((s["gameId"], s["levelId"]) not in before for s in scores)
            better = sum(s["highScore"] > before.get((s["gameId"], s["levelId"]), s["highScore"]) for s in scores)
            line += f", {added} new, {better} improved"
        print(line)
        if any(s["gameId"] not in games for s in scores):
            print("  Has a game missing from the saved list. Next time, use --location.")
        others = [x for x in read(new / "player-locations.json") if x != LOCATION]
        if others:
            print(f"  Has also played location {others}, which the report does not cover.")


if __name__ == "__main__":
    main()
