# Cross-Era NBA Simulator

Pick any two pro basketball team-seasons from 1946–47 to today (say, the 1995–96 Bulls vs the 2016–17 Warriors) and simulate the game 10,000 times. A companion to the [Cross-Era NFL Simulator](https://zachzc3.github.io/nfl-cross-era-sim/) and the [Cross-Era College Football Simulator](https://zachzc3.github.io/cfb-cross-era-sim/), with the same look.

Live: https://zachzc3.github.io/nba-cross-era-sim/

## Tabs

- **Head to head** (`#sim/CHI-1996/GSW-2017/n`): scoreboard, win odds, projected spread and total, a histogram of the 10,000 margins, a tale of the tape and the best team-seasons by Elo. Site (neutral or either team at home) and model (Elo, points rating or a blend) can be switched. Every matchup has its own link. Seasons are named by the year they end (`1996` = 1995–96).
- **Elo by team** (`#elo/BOS,LAL,CHI/1947-2027`): up to three franchises game by game, with each one's best (★) and worst (▼) Elo and its titles (◆) in the seasons shown; hover for each game.
- **Team history** (`#team/OKC`): all-time and playoff records, titles, Finals and every season with its record, points, offense and defense ratings, Elo and finish.
- **Season** (`#season/BKN/1974`): every game with the pregame Elo win chance and the Elo change, plus that season's whole league ranked by Elo.
- **Playoffs & Finals** (`#playoffs`): every BAA, NBA and ABA champion, sortable by the champion's Elo, and each franchise's titles, Finals and playoff record.
- **Upsets** (`#upsets`): the 100 biggest upsets by the winner's pregame Elo chance, by team, span or playoffs only, and the share of games won by the Elo underdog each season.

## Leagues

- **BAA, 1946–49.** The Basketball Association of America is the NBA's first three seasons; the NBA counts its champions as its own. The NBL teams that joined in 1948 and 1949 (Lakers, Royals, Pistons, Nationals and others) start in the data the season they joined.
- **ABA, 1967–76.** Included as its own league, as the NFL site does with the AFL: ABA teams have their own Elo pool (starting at 1500 in 1967–68), ABA champions are listed apart, and the four teams that joined the NBA in 1976 (Nets, Nuggets, Pacers, Spurs) keep their Elo. ABA titles are shown with those franchises but not counted as NBA titles.

## Data

| Source | Used for | License |
| --- | --- | --- |
| FiveThirtyEight, [`nba_elo.csv`](https://github.com/fivethirtyeight/data/tree/master/nba-elo) (the Internet Archive's copy of March 2025, since the original link now redirects) | Game dates, teams, scores, neutral-site and playoff flags, 1946–47 to the 2023 Finals, BAA, NBA and ABA | CC BY 4.0 |
| FiveThirtyEight, [`nbaallelo.csv`](https://github.com/fivethirtyeight/data/tree/master/nba-elo) | Which team codes belong to which franchise (`fran_id`) | CC BY 4.0 |
| Wikipedia, team-season articles (for example *2024–25 Boston Celtics season*) | Game logs from 2023–24 on: date, opponent, home or road, score, playoff round | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Wikipedia, franchise articles | Franchise names by season | CC BY-SA 4.0 |

FiveThirtyEight's data notes that its game information came from Basketball-Reference; FiveThirtyEight publishes the file under CC BY 4.0. 538's own Elo, CARM-Elo and RAPTOR columns are not read: Elo is computed here. No betting data is used. No openly licensed dataset of NBA results after June 2023 was found (NBA.com, ESPN and Basketball-Reference are not openly licensed), so 2023–24 onward comes from Wikipedia's game logs. Raw downloads live in `raw/` (git-ignored).

**How good is the Wikipedia data?** Every game appears on both teams' pages, so the build pairs the two rows and compares them. For 2023–24 to 2026–27 so far: 5,614 games, every team at 82 regular-season games in each finished season, and the playoff game counts match each series. The two pages disagree on the score in 48 games (on the winner in 6), on home and road in 42 (settled by which team's arena it was) and on the date in 13; in a score disagreement the page whose own win/loss marker matches its score wins, otherwise the home team's page. 122 games appear on one page only, most of them recent games of 2026–27 not yet entered on the other page. As a check, the 2022–23 pages were compared with 538: 1,314 games match, 7 have a different score (most by 1 to 3 points). The NBA Cup final is left out, since it does not count in the standings.

```
mkdir raw
curl -L -o raw/nba_elo.csv "https://web.archive.org/web/20250306125344id_/https://projects.fivethirtyeight.com/nba-model/nba_elo.csv"
curl -L -o raw/nbaallelo.csv "https://raw.githubusercontent.com/fivethirtyeight/data/master/nba-elo/nbaallelo.csv"
python -I scripts/fetch_wiki.py raw
python -I scripts/build.py raw .
```

`scripts/fetch_wiki.py` downloads the team-season articles' wikitext from the Wikipedia API (25 titles a request, one request at a time). `scripts/build.py` writes `games.json` (every game: season, date, home, away, scores, neutral, playoff round, both teams' Elo before and after, home win chance), `seasons.json` (every team-season), `champions.json`, `teams.json` and `meta.json`. `scripts/franchises.py` holds franchise names by season, team codes, colours and leagues. After changing any `.json` file, bump `DATA_V` near the top of `index.html`.

## How the ratings are built

- **Elo**: teams that started by 1949–50 start at 1500, as do the ABA's first teams in 1967–68; later expansion teams start at 1300. K = 20 with 538's NBA margin-of-victory multiplier, 100 Elo of home court, and a quarter of the way back to 1505 each offseason. Franchises keep their rating through moves and renames (the 1988–2002 Charlotte Hornets count as today's Charlotte franchise, as the NBA counts them).
- **Playoff rounds**: 538 labels rounds only from 2016; before that the build rebuilds them from the series (the last series is the Finals, the series before it on each finalist's path is one round earlier, and so on).
- **Points rating**: per season and league, a ridge fit of every team's points scored and allowed, adjusted for opponent and home court, margins capped at 40. Offense and defense are points per game better than an average team that season.
- **Simulation**: the Elo spread is the Elo gap × 0.035 points (1 point ≈ 28 Elo), fitted to all games since the 1976 merger; the blend averages it with the points-rating spread. Margins are drawn from a normal curve with the residual spread of real results since 1976 (12.2 points); a tied game goes to overtime.

**Caveat:** every rating measures a team against its own league that season, so comparing eras assumes the average team stayed equally good. 2026–27 data runs through games of December 8, 2026.

## Next steps

1. **Coaches and a coaching tree**: head coaches by season from Wikipedia's team-season and coach articles, Elo by coach, and mentor trees.
2. **Draft**: every pick from Wikipedia's yearly NBA draft articles, and how much each draft class moved its team's Elo.
3. **Arenas and home-court advantage**: arenas by season from Wikipedia, home-court Elo by team, arena and era (altitude in Denver and Utah, the 2020 bubble), an arena map.
4. **Rivalries**: series records, playoff meetings, streaks and upsets for the big rivalries (Celtics–Lakers, Knicks–Heat, Bulls–Pistons…).
5. **Schedules**: strength of schedule from opponents' Elo; back-to-backs and rest.
6. **Era adjustment**: an optional pace and scoring adjustment so a 1960s team and a 2020s team meet at a common pace.
7. **ABA vs NBA**: how the ABA's four teams did against the NBA after 1976, as a check on how strong the ABA was.
8. **Team twins**: the most similar team-seasons from other eras, as on the college site.
9. Retro playoffs and what-ifs (for example, the play-in in every season, or a 16-team field before 1984).
10. **Fanbase**: Wikipedia page views and openly licensed survey data only.

Not affiliated with the NBA.
