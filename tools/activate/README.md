# Activate report

Page: `/report/adhoc/activate/`

## Update after a visit

```sh
git switch main && git pull
git switch -c activate-snapshot-$(date +%F)

uv run tools/activate/fetch.py   # fetch everyone, save a snapshot, check the build
hugo server                      # preview at http://localhost:1313/report/adhoc/activate/

git add data/activate
git commit -m "Activate snapshot $(date +%F)"
git push -u origin HEAD          # then open and merge a PR to publish
```

No login is needed. Wait until your new scores show on playactivate.com before
fetching, because only one snapshot can be taken per day.

## What the script does

- Sends 4 requests per player, 3 seconds apart (20 for five players).
- Saves them to `data/activate/raw/<today>/`. Older snapshots are never changed,
  and "Changes over time" on the page compares them.
- Copies the games, rooms, badges and rewards lists from the last snapshot.
- Stops at the first failed request. Run it again the same day to fetch only
  what is missing (finished files wait in `tools/activate/.partial/`).
- Commits nothing.

| Option | Use |
|---|---|
| `--dry-run` | List the requests without sending them |
| `--location` | Also refetch games, rooms, badges and rewards (4 more requests), for example after Activate adds games |

Use these endpoints sparingly: they are the site's own, not a public API.

## Add a player

Add a line to `data/activate/players.json`:

```json
{ "dir": "folder-name", "account": "Name In The Profile URL", "name": "First name" }
```

`account` is the part after `/scores/` in their profile URL, with `%20` written
as a space. `dir` is a folder name without spaces. The next snapshot includes them.

## Limits

- The script and report cover location 49 only. The script says so if someone
  has played elsewhere.
- The site gives current best scores, not a play history, so changes are only
  visible between snapshots.
