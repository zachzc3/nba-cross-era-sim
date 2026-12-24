# Refreshing the NBA sim

`scripts/refresh.py` does the work for the current season: results, Elo, ratings, coaches and TV audiences. It runs from a fresh clone, needs Python 3 and `numpy`, and takes one to four minutes (Wikipedia sometimes asks it to wait).

Only these files may change: `games.json`, `seasons.json`, `champions.json`, `teams.json`, `meta.json`, `coaches.json`, `smw.json`, the `DATA_V` line in `index.html` and the "data runs through" date in `README.md`.

## 1. Start clean

`git status --short`, then `git pull --ff-only` on `main`. If tracked files have uncommitted changes, stop and report.

## 2. Run it

```
python3 -I scripts/refresh.py
```

Don't add `--since` on a scheduled run: it changes earlier seasons.

Read the last line:

- **`UPDATED`**: go on to step 3.
- **`NOTHING NEW`**: stop and report that. Make no commit.
- **`STOPPED, nothing changed`**: report the message exactly. Don't edit the data by hand or loosen a check to get past it.
- **`SEASON OVER`** (above the last line): publish any update, then report that the weekly schedule can stop until a new season is set up.

If the report says Wikipedia or Sports Media Watch could not be read, still publish, and say what was skipped.

## 3. Check before committing

- `git diff --stat` lists only the files named above.
- For at least five teams, wins and losses match ESPN's standings (`https://site.api.espn.com/apis/v2/sports/basketball/nba/standings?season=2027`).
- Every new TV figure is really about that game: open the article it links to if the number looks odd. If a figure is wrong, run `git checkout -- smw.json`, publish the rest and report the figure.
- Any "Corrected" result, coaching change or changed TV figure in the report is mentioned in yours.
- Serve the folder (`python3 -m http.server`) and open it in a real browser at 375 px and at desktop width: `#sim`, `#elo/BOS,LAL,CHI/1947-2027`, `#season/BOS/2027`, `#coaches`, `#tv`. No console errors and no sideways scrolling. A missing `/projects.js` is expected locally; it belongs to the main site. If no browser is available, say the check was not done.

If a check fails, run `git checkout -- .` and report instead of publishing.

## 4. Publish

Stage the changed files by name, commit as "Weekly data refresh: games through <Month D, YYYY>", and push to `main`. If the push is refused, stop and report the exact error. Never force-push, and don't leave the update on another branch without saying so.

Then fetch https://zachzc3.github.io/nba-cross-era-sim/meta.json every 15 seconds, for up to 5 minutes, until `lastDate` is the new date.

## 5. Report

A few plain lines: how many games and TV figures were added, corrections and coaching changes, the date the data runs through, what was checked, whether anything was pushed, whether the live page was confirmed, and anything skipped.

## Not covered

Done by hand, as before: the draft, awards, the fan map, rivalries, the NBA Finals audiences in `ratings.json`, and starting a new season (set `lastSeason` in `meta.json`; the script reads only that season).
