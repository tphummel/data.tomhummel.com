# Immaculate Grid report

Page: `/report/adhoc/immaculate-grid/`

The stats need a login, so you capture them in your own browser and a script
reads the file. Nothing here logs in or contacts Sports Reference.

## 1. Capture a HAR

1. Log in and open
   <https://www.sports-reference.com/immaculate-grid/baseball/stats>.
2. Open developer tools (F12), go to the **Network** tab, and reload the page.
3. Wait for the stats and player names to finish loading.
4. Save as HAR. In Chrome, use the export button and keep the default
   "sanitized" option, which leaves out cookies.

Keep the HAR outside the repo. A Firefox HAR, or an unsanitized Chrome one,
contains your login, so delete it after importing.

## 2. Import and publish

```sh
git switch main && git pull
git switch -c immaculate-grid-snapshot-$(date +%F)

uv run tools/immaculate-grid/import.py ~/Downloads/immaculate-grid.har
hugo server   # preview at http://localhost:1313/report/adhoc/immaculate-grid/

git add data/immaculate-grid
git commit -m "Immaculate Grid snapshot $(date +%F)"
git push -u origin HEAD   # then open and merge a PR to publish
```

## What gets saved

`data/immaculate-grid/raw/<capture date>/`:

- `attempts.json`: grid number, date, score and rarity for every attempt
- `stats.json`: the site's summary, streaks, top players, teams and categories
- `players.json`: names and links for the top players

Nothing else is copied from the HAR. Older snapshots are never changed, and a
second import with the same capture date writes nothing.

## How the report counts

- Only the first attempt at a grid counts.
- Attempts with no score are left out of score and rarity figures.
- A playing streak counts consecutive grids that have a rarity, which matched
  the site's streak when this was built.
- Your picks for each square and past grids' categories are not in the HAR.

Data is from [Sports Reference](https://www.sports-reference.com/), whose
[terms](https://www.sports-reference.com/termsofuse.html) restrict automated
access. Keep this a manual capture.
