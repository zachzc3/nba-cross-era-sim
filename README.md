# Cross-Era NBA Simulator

Pick any two pro basketball team-seasons from 1946–47 to today (say, the 1995–96 Bulls vs the 2016–17 Warriors) and simulate the game 10,000 times. A companion to the [Cross-Era NFL Simulator](https://zachzc3.github.io/nfl-cross-era-sim/) and the [Cross-Era College Football Simulator](https://zachzc3.github.io/cfb-cross-era-sim/), with the same look.

Live: https://zachzc3.github.io/nba-cross-era-sim/

## Tabs

- **Head to head** (`#sim/CHI-1996/GSW-2017/n`): scoreboard, win odds, projected spread and total, a histogram of the 10,000 margins, a tale of the tape and the best team-seasons by Elo. Site (neutral or either team at home) and model (Elo, points rating or a blend) can be switched. Every matchup has its own link. Seasons are named by the year they end (`1996` = 1995–96).
- **Elo by team** (`#elo/BOS,LAL,CHI/1947-2027`): up to three franchises game by game, with each one's best (★) and worst (▼) Elo and its titles (◆) in the seasons shown; hover for each game.
- **Team history** (`#team/OKC`): all-time and playoff records, titles, Finals and every season with its record, points, offense and defense ratings, Elo and finish.
- **Season** (`#season/BKN/1974`): every game with the pregame Elo win chance and the Elo change, plus that season's whole league ranked by Elo.
- **Playoffs & Finals** (`#playoffs`): every BAA, NBA and ABA champion, sortable by the champion's Elo, and each franchise's titles, Finals and playoff record.
- **Coaches** (`#coaches/Phil Jackson`): every head coach since 1946 with regular-season and playoff records, titles and the average Elo of the teams they finished seasons with; search, filter by team, and open any coach's season-by-season page. Coaches also appear on the Season and Team history pages and in the tale of the tape.
- **Rivalries** (`#rivals/PHI/NYK`): any two franchises, every game they have played under every name: the all-time series, regular season and playoffs, playoff series and Finals meetings, current and longest streaks, decade-by-decade records, the biggest wins each way and the last 10 meetings. Below it, the 86 team pairs in KnowRivalry's NBA fan survey, ranked by their rivalry points, each with its all-time series.
- **Rankings** (`#rankings/1977-2027`): today's 30 franchises ranked in twelve categories (win %, wins, NBA titles, Finals, playoff seasons, playoff wins, series won, .600 seasons, seasons and weeks ranked No. 1 by Elo, peak Elo, average end-of-season Elo) and by their average rank, for any span of seasons. The idea of an average rank across categories is Winsipedia's; every number is computed here from this site's own data, none taken from Winsipedia.
- **Draft** (`#draft/1984`, `#draft/all/BOS`): every BAA and NBA draft pick since 1947 (7,530 of them), by year, franchise, round and honour (Hall of Fame, All-Star, All-NBA, Rookie of the Year, never played), with player names linking to Wikipedia. The 1971 hardship, 1975 supplemental and 1976 ABA dispersal drafts are kept apart from the regular draft. A franchise table counts each team's picks, No. 1 picks, Hall of Famers and the share of its first-round picks who became stars.
- **Awards** (`#awards/mvp`, `#awards/all/CHI`): every winner of 20 season awards: NBA MVP, Finals MVP, Rookie, Defensive Player, Sixth Man, Most Improved, Clutch Player, Coach and Executive of the Year, conference finals MVPs, All-Star Game MVP, Teammate of the Year and the Citizenship Award, plus the ABA's MVP, Playoffs MVP, Rookie, Coach, Executive and All-Star Game MVP. Every All-NBA Team since 1946–47 (991 selections), All-Defensive Team since 1968–69 (592), All-ABA Team (90) and ABA All-Defensive Team (22, without teams), with a season-by-season grid of the teams and counts of selections by player and franchise. Each winner is shown with their team that season (record, end-of-season Elo, finish), with tables of awards by franchise and the most-honoured people.
- **Fan map** (`#fans`, `#fans/1998`): every US county colored by the NBA team estimated to have the most fans there, or one team's share county by county, with a table of each team's estimated share of US fans. **A model, not a survey** (`scripts/build_fanmap.py`), built the way the college football site's fan map is. *Size:* each team's popularity index is a weighted geometric mean of its market (people around the arena), its legacy in its current city (3 for a title, 1 for a Finals trip, 0.4 for a playoff season, plus its season-end Elo edge, each season counting half as much after 15 years; weighted 2, against 1.5 for market), its winning over the last three seasons (weighted 5–2–1, counted 1.5) and its stars (weighted 2; every player's MVPs ×4, Finals MVPs ×2 and All-NBA teams ×3/2/1 from `awards.json`, fading by half every 8 seasons, counted for the team he played for that season, so LeBron's following moves with him); today's map adds Wikipedia pageviews of the team's article (last 36 complete months; the Raptors' cut to 35%, since most of their readers are in Canada). Shares are that index to a power set so the 7 biggest teams hold half of all fans. *Spread:* a local base thins with distance (1/(1 + (miles/100)^2.4), wider for bigger teams) and is cut to half across a state line except within 50 to 140 miles of the arena; a national following thins slowly (half strength at 800 to 2,400 miles). The national part (6% to 66% of a team's fans, up to 80% with globalization) rises with recent winning, stars and legacy, and today with Wikipedia interest beyond what the market predicts: the **bandwagon**. **Globalization:** its base grows from 8% in 1980 to 22% by 2020, and the ceiling with it. **Checked against Google Trends** search interest by state (team topics; 2008–09, 2011–12, 2015–16 and Dec 2025–Nov 2026; each state's top four teams), a check and not an input: the bandwagon and concentration settings were tuned to it, The model matches the state's top team in 39, 31, 20 and 26 of 49 states (mean gap 0.92, from 1.04 untuned); search runs hotter for the season's big story than loyalty does. The season-by-season map was also checked, by eye at state level, against two published county fan maps (New York Times 2014, Facebook likes; a 2022 map of most-followed teams on Twitter), which build up over years: it now carries 40% of each fan base into the next season (**inertia**), a losing stretch no longer shrinks a team's national following, legacy and stars count more in a team's size, and each new champion no longer sweeps every region without a team (the 2022–23 Nuggets had taken El Paso and the Plains). State leaders missed against those maps fell from 16 to 11 of 56; the Trends gap rose from 0.88 to 0.92, the price of favouring lasting fan bases over the season's buzz. Today's map was also checked against the member counts of the 30 teams' subreddits (December 2026, Raptors left out): members rarely leave, so they show a following built over years. Today's weights (pageviews 4, legacy 2, recent winning 1, market 0.5, stars 0.4) sit between the two checks: correlation with subreddit size up from 0.69 to 0.78, the Trends gap about the same. Neither check's numbers are used or shown. Two r/nba threads about where fans live were read the same way, as checks: most of their claims already held (Lakers in New Mexico and Las Vegas, Celtics in eastern and Knicks in western Connecticut, Jazz in southeast Idaho, Blazers in Clark County, Grizzlies in DeSoto County, Pelicans on the Mississippi coast); the one the model missed, Seattle, led to the **orphan** rule: from 2008–09 other teams' local pull within 90 miles of Seattle is cut to a quarter and the Thunder's following there to a fifth. Social media follower counts were left out (not openly licensed, and mostly worldwide). *Transplants:* 50% of people born in another state keep that state's mix and half of the rest adopt their new state's team (2024 ACS birthplaces, from the college football site's `county_births.json`). **Season by season** runs the same model (without pageviews) after every season from 1976–77 on, with a slider and Play button: Bulls country in 1997–98, the Lakers in 2009–10, the Warriors in 2015–16. It uses today's populations and birthplaces throughout, so it shows how winning moves fans, not how the country moved.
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
| [KnowRivalry](https://knowrivalry.com/league/nba/) (UMass Amherst fan-rivalry survey), NBA team pages | Rivalry points: how many of 100 points each fan base gives each rival | CC BY-SA 4.0 ("Data are free for use by others with attribution") |
| [us-atlas](https://github.com/topojson/us-atlas) (Census cartographic boundaries) | County and state shapes (`counties.json`) | ISC |
| US Census Bureau: county population estimates (July 2024) and 2024 ACS public use microdata (birthplaces, via the college football site's `scripts/county_births.json`) | Fan map populations and transplants | Public domain |
| Wikimedia pageviews API | Monthly English Wikipedia pageviews of each team's article (`scripts/wiki_views.json`) | CC0 |
| Wikipedia, the yearly "BAA draft" and "NBA draft" articles | Every pick: round, number, player, position, team, school, and the honours each article's key marks | CC BY-SA 4.0 |
| Wikipedia, the award articles ("NBA Most Valuable Player Award" and so on, "All-NBA Team", "NBA All-Defensive Team", and "ABA awards and honors") | Winner, season and team of each award and All-NBA / All-Defensive / All-ABA selection | CC BY-SA 4.0 |
| Wikipedia, team-season articles' infoboxes, and head coaches' articles | Head coach of every team-season; each coach's record when a team changed coaches mid-season | CC BY-SA 4.0 |

FiveThirtyEight's data notes that its game information came from Basketball-Reference; FiveThirtyEight publishes the file under CC BY 4.0. 538's own Elo, CARM-Elo and RAPTOR columns are not read: Elo is computed here. No betting data is used. No openly licensed dataset of NBA results after June 2023 was found (NBA.com, ESPN and Basketball-Reference are not openly licensed), so 2023–24 onward comes from Wikipedia's game logs. Raw downloads live in `raw/` (git-ignored).

**How good is the Wikipedia data?** Every game appears on both teams' pages, so the build pairs the two rows and compares them. For 2023–24 to 2026–27 so far: 5,614 games, every team at 82 regular-season games in each finished season, and the playoff game counts match each series. The two pages disagree on the score in 48 games (on the winner in 6), on home and road in 42 (settled by which team's arena it was) and on the date in 13; in a score disagreement the page whose own win/loss marker matches its score wins, otherwise the home team's page. 122 games appear on one page only, most of them recent games of 2026–27 not yet entered on the other page. As a check, the 2022–23 pages were compared with 538: 1,314 games match, 7 have a different score (most by 1 to 3 points). The NBA Cup final is left out, since it does not count in the standings.

```
mkdir raw
curl -L -o raw/nba_elo.csv "https://web.archive.org/web/20250306125344id_/https://projects.fivethirtyeight.com/nba-model/nba_elo.csv"
curl -L -o raw/nbaallelo.csv "https://raw.githubusercontent.com/fivethirtyeight/data/master/nba-elo/nbaallelo.csv"
python -I scripts/fetch_wiki.py raw
python -I scripts/build.py raw .
python -I scripts/fetch_wiki.py raw coaches      # infoboxes of every team-season (needs seasons.json)
python -I scripts/fetch_wiki.py raw coachpages   # articles of coaches who shared a season (needs coaches in seasons.json)
python -I scripts/fetch_knowrivalry.py raw       # 30 KnowRivalry team pages, 2 seconds apart
python -I scripts/fetch_wiki.py raw drafts       # 80 draft articles into raw/wiki_drafts.json
python -I scripts/fetch_wiki.py raw awards       # 21 award articles into raw/wiki_awards.json
python -I scripts/fetch_wiki_views.py scripts/wiki_titles.json scripts/wiki_views.json 201601 202612   # pageviews, one request every 4 s
python -I scripts/build_fanmap.py . raw/geo/counties-10m.json raw/geo/co-est2024-alldata.csv scripts/wiki_views.json scripts/county_births.json   # fanmap.json, fanhist.json, counties.json
python -I scripts/build.py raw .
```

**Coaches.** Every one of the 1,847 team-seasons has a Wikipedia article naming its head coach. In 241 seasons a team changed coaches; for 204 of them each coach's share comes from the season-by-season record table in the coach's own article (it must add up to the team's record), and for the other 37, mostly before 1970, the split is unknown and shown as "part" (marked * in coach totals). Playoffs, titles and the season's Elo go to the coach who finished the season. The NBA credits the 2016–17 Warriors to Steve Kerr although Mike Brown coached part of the playoffs; the site does the same.

**Logos.** None are included: team logos are trademarks and not openly licensed. The site shows `logos/<franchise id>.svg` (or `.png`, `.webp`) for any file placed there by the site owner, after a rebuild.

`scripts/fetch_wiki.py` downloads the team-season articles' wikitext from the Wikipedia API (25 titles a request, one request at a time). `scripts/build.py` writes `coaches.json` (coach names), `rivals.json` (KnowRivalry pairs: team, rival, each fan base's points), `draft.json` (picks, parsed by `scripts/draft.py`; the page loads it only on the Draft tab), `awards.json` (award winners, parsed by `scripts/awards.py`; loaded only on the Awards tab), `games.json` (every game: season, date, home, away, scores, neutral, playoff round, both teams' Elo before and after, home win chance), `seasons.json` (every team-season), `champions.json`, `teams.json` and `meta.json`. `scripts/franchises.py` holds franchise names by season, team codes, colours and leagues. After changing any `.json` file, bump `DATA_V` near the top of `index.html`.

## How the ratings are built

- **Elo**: teams that started by 1949–50 start at 1500, as do the ABA's first teams in 1967–68; later expansion teams start at 1300. K = 20 with 538's NBA margin-of-victory multiplier, 100 Elo of home court, and a quarter of the way back to 1505 each offseason. Franchises keep their rating through moves and renames (the 1988–2002 Charlotte Hornets count as today's Charlotte franchise, as the NBA counts them).
- **Playoff rounds**: 538 labels rounds only from 2016; before that the build rebuilds them from the series (the last series is the Finals, the series before it on each finalist's path is one round earlier, and so on).
- **Points rating**: per season and league, a ridge fit of every team's points scored and allowed, adjusted for opponent and home court, margins capped at 40. Offense and defense are points per game better than an average team that season.
- **Simulation**: the Elo spread is the Elo gap × 0.035 points (1 point ≈ 28 Elo), fitted to all games since the 1976 merger; the blend averages it with the points-rating spread. Margins are drawn from a normal curve with the residual spread of real results since 1976 (12.2 points); a tied game goes to overtime.

**Caveat:** every rating measures a team against its own league that season, so comparing eras assumes the average team stayed equally good. 2026–27 data runs through games of December 8, 2026.

## Next steps

1. **Coaching tree**: mentor and assistant links from coaches' Wikipedia articles, Elo change in each coach's first and last seasons.
2. **Draft**: every pick from Wikipedia's yearly NBA draft articles, and how much each draft class moved its team's Elo.
3. **Arenas and home-court advantage**: arenas by season from Wikipedia, home-court Elo by team, arena and era (altitude in Denver and Utah, the 2020 bubble), an arena map.
4. **Rivalries, more**: Elo-based "best game of the rivalry", the rivalry's Elo gap over time, and division rivalries.
5. **Schedules**: strength of schedule from opponents' Elo; back-to-backs and rest.
6. **Era adjustment**: an optional pace and scoring adjustment so a 1960s team and a 2020s team meet at a common pace.
7. **ABA vs NBA**: how the ABA's four teams did against the NBA after 1976, as a check on how strong the ABA was.
8. **Team twins**: the most similar team-seasons from other eras, as on the college site.
9. Retro playoffs and what-ifs (for example, the play-in in every season, or a 16-team field before 1984).
10. **Fanbase**: Wikipedia page views and openly licensed survey data only.

Not affiliated with the NBA.
