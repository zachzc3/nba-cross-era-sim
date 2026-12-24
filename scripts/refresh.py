"""Weekly refresh of the current season: results, Elo, ratings, coaches and TV audiences. Works from a fresh clone.

python3 -I scripts/refresh.py            # check, then update the site files
python3 -I scripts/refresh.py --dry-run  # check and report, change nothing
python3 -I scripts/refresh.py --since 2024  # also re-read finished seasons (2023-24 on) from ESPN

Needs numpy. Everything is built in raw/stage and checked there; the site files are only written if every check passes.

- Earlier seasons come from the games.json and seasons.json already in this repo and are never changed (but for --since).
- This season's results come from ESPN's scoreboard, a month at a time, and are compared with the game logs in Wikipedia's
  team-season articles: those are typed in by hand, and each one has a few wrong scores. Differences are reported.
- Coaches: the infoboxes of the same Wikipedia articles. If Wikipedia can't be read, published coaches are kept.
- TV audiences: Sports Media Watch's newest 100 ratings articles. Other seasons' rows in smw.json are kept as they are,
  and a figure already published for this season is never dropped.

Exit code 0: updated, or nothing new (the last line says which). Anything else: nothing was changed.
"""
import concurrent.futures
import glob
import html as htmllib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from datetime import date, datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
try:
    import build  # noqa: E402
except ImportError as e:
    raise SystemExit(f'STOPPED, nothing changed: {e} (pip install numpy)')
import fetch_smw  # noqa: E402
import fetch_wiki  # noqa: E402

ROOT = os.path.dirname(HERE)
STAGE = os.path.join(ROOT, 'raw', 'stage')
RAW = os.path.join(STAGE, 'raw')
ESPN = 'https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={}&limit=1000'
ESPN_NAME = {'LA Clippers': 'Los Angeles Clippers'}
DATA = ['games.json', 'seasons.json', 'champions.json', 'teams.json', 'meta.json', 'coaches.json']
REGULAR = 82


def fail(msg):
    raise SystemExit(f'STOPPED, nothing changed: {msg}')


def load(folder, f):
    return json.load(open(os.path.join(folder, f), encoding='utf8'))


def save(f, o):
    json.dump(o, open(os.path.join(STAGE, f), 'w', encoding='utf8'), separators=(',', ':'), ensure_ascii=False)


def espn_month(month):
    for k in range(4):
        try:
            req = urllib.request.Request(ESPN.format(month), headers={'User-Agent': 'sports-history-data-builder/1.0'})
            return json.loads(urllib.request.urlopen(req, timeout=60).read())['events']
        except Exception as e:
            err = e
            time.sleep(3 * (k + 1))
    raise RuntimeError(f'could not read {ESPN.format(month)}: {err}')


def playoff_round(slug, note):
    """The site's round codes: p play-in, q first round, s conference semifinals, c conference finals, f Finals."""
    if slug == 'play-in-season':
        return 'p'
    for pat, code in ((r'1st Round', 'q'), (r'(East|West) Semifinals', 's'), (r'(East|West) Finals', 'c'), (r'NBA Finals', 'f')):
        if re.search(pat, note):
            return code
    fail(f'unknown playoff round: {note!r}')


def espn_games(cur):
    """This season's finished games that count: no preseason, All-Star games or NBA Cup final."""
    now = date.today()
    months = [f'{y}{m:02}' for y, m in [(cur - 1, m) for m in (10, 11, 12)] + [(cur, m) for m in range(1, 7)]
              if (y, m) <= (now.year, now.month)]
    with concurrent.futures.ThreadPoolExecutor(3) as x:
        events = {e['id']: e for es in x.map(espn_month, months) for e in es}
    out = []
    for e in events.values():
        slug, st, c = e['season']['slug'], e['status']['type']['name'], e['competitions'][0]
        if e['season']['year'] != cur or st != 'STATUS_FINAL' or slug not in ('regular-season', 'play-in-season', 'post-season'):
            continue
        note = ' '.join(n.get('headline') or '' for n in c.get('notes', []))
        side = {x['homeAway']: x for x in c['competitors']}
        nm = [side[s]['team']['displayName'] for s in ('home', 'away')]
        h, a = (build.WIKI_TEAMS.get(ESPN_NAME.get(n, n)) for n in nm)
        if (not h and not a) or 'All-Star' in note or re.search(r'(Cup|Tournament) Championship', note):
            continue
        if not h or not a:
            fail(f'unknown team in {nm}')
        d = datetime.fromisoformat(e['date'].replace('Z', '+00:00')).astimezone(ZoneInfo('America/New_York')).date()
        out.append(dict(season=cur, date=d.isoformat(), home=h, away=a, hs=int(side['home']['score']),
                        as_=int(side['away']['score']), neutral=int(bool(c.get('neutralSite'))),
                        po='' if slug == 'regular-season' else playoff_round(slug, note)))
    return out


def wikipedia(cur):
    """Fetch this season's 30 team articles; returns their game logs, or None if Wikipedia can't be read."""
    fetch_wiki.FIRST = fetch_wiki.LAST = cur
    try:
        fetch_wiki.main(RAW)
    except Exception as e:
        print('Wikipedia:', e)
        return None
    if len(glob.glob(os.path.join(RAW, 'wiki', '*.json'))) != 30:
        return None
    return build.load_wiki(RAW)


def compare(games, wiki):
    """Report lines for games where Wikipedia differs from ESPN, matching on the two teams within three days."""
    lines, left = [], list(wiki)
    num = lambda d: date.fromisoformat(d).toordinal()
    show = lambda g: f"{g['date']} {g['away']} {g['as_']} at {g['home']} {g['hs']}"
    absent = 0
    for g in games:
        near = [w for w in left if {w['home'], w['away']} == {g['home'], g['away']} and abs(num(w['date']) - num(g['date'])) <= 3]
        if not near:
            absent += 1
            continue
        w = min(near, key=lambda w: (abs(num(w['date']) - num(g['date'])), w['home'] != g['home']))
        left.remove(w)
        g['neutral'] = int(g['neutral'] or w['neutral'])
        if any(w[k] != g[k] for k in ('date', 'home', 'hs', 'as_')):
            lines.append(f'{show(g)}  (Wikipedia: {show(w)})')
    lines += [f'only on Wikipedia, left out: {show(w)}' for w in left]
    if len(lines) > max(10, len(games) * 0.05):
        fail(f'ESPN and Wikipedia disagree on {len(lines)} of {len(games)} games, e.g. {lines[0]}')
    return lines, absent


def coaches(cur, seasons, old):
    """This season's head coaches from the infoboxes; the articles of coaches who split a season give their records."""
    pages = {d['title']: d['text'] for d in (json.load(open(f, encoding='utf8')) for f in glob.glob(os.path.join(RAW, 'wiki', '*.json')))}
    json.dump({'pages': pages}, open(os.path.join(RAW, 'wiki_lead.json'), 'w', encoding='utf8'))
    mine = [r for r in seasons if r['s'] == cur]
    split = sorted({c[0] for r in mine for cs in [build.parse_coaches(pages.get(build.season_title(r['nm'], cur), ''))] if len(cs) > 1 for c in cs})
    if split:
        try:
            fetch_wiki.fetch_titles(split, os.path.join(RAW, 'wiki_coaches.json'))
        except Exception as e:
            print('coach articles:', e)
    names = build.add_coaches(RAW, mine)
    for r in mine:                                      # an unreadable infobox: keep the published coach
        o = old.get((r['id'], cur), {}).get('co', [])
        if not r['co']:
            r['co'] = o
    return names


def carry_coaches(cur, seasons, old):
    for r in seasons:
        if r['s'] == cur:
            co = old.get((r['id'], cur), {}).get('co', [])
            r['co'] = [[co[0][0], r['w'], r['l']]] if len(co) == 1 else [[c[0], None, None] for c in co]


def reread(since, cur, old):
    """The published games with the finished seasons from `since` on corrected from ESPN, and the corrections.
    Every game must pair up; ESPN misses some neutral sites, so published flags stay."""
    num = lambda d: date.fromisoformat(d).toordinal()
    out, fixed = [g for g in old if g[0] < since or g[0] >= cur], []
    for y in range(since, cur):
        left = [g for g in old if g[0] == y]
        for e in espn_games(y):
            near = [g for g in left if {g[2], g[3]} == {e['home'], e['away']} and abs(num(g[1]) - num(e['date'])) <= 3]
            if not near:
                fail(f'{y}: a game on ESPN is not published: {e}')
            g = min(near, key=lambda g: (abs(num(g[1]) - num(e['date'])), g[2] != e['home']))
            left.remove(g)
            n = [y, e['date'], e['home'], e['away'], e['hs'], e['as_'], int(e['neutral'] or g[6]), e['po']]
            if n != g[:8]:
                fixed.append((g, n))
            out.append(n + g[8:])
        if left:
            fail(f'{y}: {len(left)} published games are not on ESPN, e.g. {left[0][:8]}')
    return sorted(out, key=lambda g: (g[1], g[2])), fixed


def stage_games(cur, old, since):
    """Build the score files in raw/stage and check them against the published ones."""
    old, repaired = reread(since, cur, old) if since < cur else (old, [])
    try:
        games = espn_games(cur)
    except RuntimeError as e:
        fail(e)
    wiki = wikipedia(cur)
    diffs, absent = compare(games, wiki) if wiki is not None else ([], 0)
    past = [dict(season=g[0], date=g[1], home=g[2], away=g[3], hs=g[4], as_=g[5], neutral=g[6], po=g[7]) for g in old if g[0] < cur]
    names = {}
    oldS = load(ROOT, 'seasons.json')
    pub = {(r['id'], r['s']): r for r in oldS}
    last538 = build.LAST_538
    build.LAST_538 = cur - 1
    build.load_538 = lambda raw: past
    build.load_wiki = lambda raw: games
    parse = build.add_coaches

    def add(raw, seasons):
        if wiki is None:
            carry_coaches(cur, seasons, pub)
        else:
            build.add_coaches = parse
            names.update(coaches(cur, seasons, pub))
        return {}
    build.add_coaches = add
    build.main(RAW, STAGE)

    new, S, meta = load(STAGE, 'games.json'), load(STAGE, 'seasons.json'), load(STAGE, 'meta.json')
    meta['last538'] = last538
    save('meta.json', meta)
    save('coaches.json', {**load(ROOT, 'coaches.json'), **names})
    # earlier seasons: rebuilt the same (bar rounding on another computer), then kept exactly as published
    a, b = [g for g in old if g[0] < since], [g for g in new if g[0] < since]
    if len(a) != len(b) or any(x[:8] != y[:8] or max(abs(p - q) for p, q in zip(x[8:], y[8:])) > 0.11 for x, y in zip(a, b)):
        fail('games before this season would change')
    num = ('w', 'l', 'pw', 'pl', 'pf', 'pa', 'g', 'eloStart', 'eloEnd', 'peak', 'low', 'off', 'def', 'mu')
    for r in S:
        o = pub.get((r['id'], r['s']))
        if since <= r['s'] < cur:
            if not o or r['res'] != o['res'] or (len(o['co']) != 1 and (r['w'], r['l']) != (o['w'], o['l'])):
                fail(f'a finished season would change its result: {o} -> {r}')
            r['co'] = [[o['co'][0][0], r['w'], r['l']]] if len(o['co']) == 1 else o['co']
        elif r['s'] < cur and (not o or r['res'] != o['res'] or any(abs(r[k] - o[k]) > 0.11 for k in num)):
            fail(f'an earlier season would change: {o} -> {r}')
    save('games.json', a + [g for g in new if g[0] >= since])
    mine = [r for r in S if r['s'] == cur]
    save('seasons.json', [r for r in oldS if r['s'] < since] + [r for r in S if since <= r['s'] < cur] + mine)

    today = date.today().isoformat()
    season = [g for g in new if g[0] == cur]
    if any(g[1] > today for g in season):
        fail('a game dated in the future has a score')
    if len({(g[1], t) for g in season for t in g[2:4]}) != 2 * len(season):
        fail('a team has two games on one day')
    if any(g[4] == g[5] or min(g[4], g[5]) < 50 for g in season):
        fail('a tied or impossible score')
    if len(mine) != 30 or sum(r['w'] for r in mine) != sum(r['l'] for r in mine) or any(r['w'] + r['l'] > REGULAR for r in mine):
        fail(f'{cur}: {len(mine)} teams; wins and losses do not balance, or a team has over {REGULAR} games')
    left = list(season)
    fixed = []
    order = lambda g, o: (abs(date.fromisoformat(g[1]).toordinal() - date.fromisoformat(o[1]).toordinal()), g[2] != o[2])
    for o in [g for g in old if g[0] == cur]:
        near = [g for g in left if {g[2], g[3]} == {o[2], o[3]} and order(g, o)[0] <= 3]
        if not near:
            fail(f'a published game is missing from the new data: {o[:8]}')
        g = min(near, key=lambda g: order(g, o))
        left.remove(g)
        if g[1:8] != o[1:8]:
            fixed.append((o, g))
    was = {r['id']: [c[0] for c in r['co']] for r in oldS if r['s'] == cur}
    moved = [f"{r['nm']}: {', '.join(was.get(r['id'], []))} -> {', '.join(c[0] for c in r['co'])}" for r in mine
             if [c[0] for c in r['co']] != was.get(r['id'])]
    return dict(added=left, fixed=fixed, coaches=moved, wiki=wiki is not None, diffs=diffs, absent=absent, meta=meta,
                other=mine != [r for r in oldS if r['s'] == cur], repaired=repaired)


def stage_tv(cur):
    """Merge this season's TV audiences into the published smw.json, in raw/stage. Returns (new, changed, headlines) or None."""
    old = load(ROOT, 'smw.json')
    os.makedirs(os.path.join(RAW, 'smw'))
    try:
        posts, _ = fetch_smw.get('posts', tags=fetch_smw.TAG, per_page=100, page=1, _fields='id,date,link,title,content')
    except SystemExit as e:
        print('Sports Media Watch:', e)
        return None
    if not posts:
        return None
    with open(os.path.join(RAW, 'smw', 'posts.jsonl'), 'w', encoding='utf8') as f:
        for p in posts:
            f.write(json.dumps({'id': p['id'], 'date': p['date'], 'link': p['link'], 'title': htmllib.unescape(p['title']['rendered']),
                                'text': fetch_smw.text_of(p['content']['rendered'])}, ensure_ascii=False) + '\n')
    r = subprocess.run([sys.executable, '-I', os.path.join(STAGE, 'scripts', 'build_smw.py')], capture_output=True, text=True, encoding='utf8')
    print((r.stdout + r.stderr).strip())
    if r.returncode:
        return None
    fresh = load(STAGE, 'smw.json')
    key = lambda o: (o[1], o[2], o[3])
    fig = lambda o, arts: (o[4:9], arts[o[9]][2])
    rows, arts = {key(o): o for o in old['g']}, [list(a) for a in old['a']]
    at = {a[2]: i for i, a in enumerate(arts)}
    new, changed = [], []
    for o in fresh['g']:
        k = key(o)
        if o[0] != cur or (k in rows and fig(rows[k], old['a']) == fig(o, fresh['a'])):
            continue
        a = fresh['a'][o[9]]
        if a[2] not in at:
            at[a[2]] = len(arts)
            arts.append(a)
        (changed if k in rows else new).append((rows.get(k), o))
        rows[k] = o[:9] + [at[a[2]]]
    cited = sorted({o[9] for o in rows.values()})       # drop articles nothing cites any more, keeping the order
    pos = {i: n for n, i in enumerate(cited)}
    g = sorted((o[:9] + [pos[o[9]]] for o in rows.values()), key=lambda o: (o[1], o[3]))
    headlines = fresh['latest'] != old['latest']
    dirty = bool(new or changed or headlines)
    save('smw.json', {'g': g, 'a': [arts[i] for i in cited], 'latest': fresh['latest'],
                      'built': date.today().isoformat() if dirty else old['built']})
    return new, changed, headlines


def sub_once(text, pattern, repl, what):
    text, n = re.subn(pattern, repl, text)
    if n != 1:
        fail(f'expected one {what}, found {n}')
    return text


def next_version(html):
    m = re.search(r"const DATA_V='(\d{8})([a-z])'", html)
    if not m:
        fail('DATA_V not found in index.html')
    today = date.today().strftime('%Y%m%d')
    return today + 'a' if m.group(1) < today else m.group(1) + chr(ord(m.group(2)) + 1)


def main():
    dry = '--dry-run' in sys.argv
    shutil.rmtree(STAGE, ignore_errors=True)
    os.makedirs(RAW)
    shutil.copytree(HERE, os.path.join(STAGE, 'scripts'), ignore=shutil.ignore_patterns('__pycache__'))
    if os.path.isdir(os.path.join(ROOT, 'logos')):
        shutil.copytree(os.path.join(ROOT, 'logos'), os.path.join(STAGE, 'logos'))
    old = load(ROOT, 'games.json')
    cur = load(ROOT, 'meta.json')['lastSeason']
    since = int(sys.argv[sys.argv.index('--since') + 1]) if '--since' in sys.argv else cur
    if not build.LAST_538 < since <= cur:
        fail(f'--since takes a season from {build.LAST_538 + 1} to {cur}')
    r = stage_games(cur, old, since)
    tv = stage_tv(cur)

    print('\n=== Report ===')
    line = lambda g: f'{g[1]}  {g[3]} {g[5]} at {g[2]} {g[4]}' + (f'  ({g[7]})' if g[7] else '')
    print(f"New games: {len(r['added'])}")
    for g in r['added'][-10:]:
        print('  ' + line(g))
    if len(r['added']) > 10:
        print('  (the last 10)')
    for o, g in r['repaired'] + r['fixed']:
        print(f'Corrected: {line(o)}  ->  {line(g)}')
    if r['wiki']:
        print(f"Wikipedia differs from ESPN in {len(r['diffs'])} games and lacks {r['absent']}")
        print('\n'.join('  ' + d for d in r['diffs']))
        print(f"Coaches: {len(r['coaches'])} changes")
        print('\n'.join('  ' + c for c in r['coaches']))
    else:
        print('Wikipedia could not be read: results were not cross-checked and coaches were not updated')
    if tv is None:
        print('TV audiences: Sports Media Watch could not be read, so smw.json was left alone')
    else:
        print(f'TV audiences: {len(tv[0])} new, {len(tv[1])} changed' + (', newer headlines' if tv[2] else ''))
        for a, b in tv[0] + tv[1]:
            print(f'  {b[1]}  {b[2]} at {b[3]}  {b[4]}M {b[5]}' + (f'  (was {a[4]}M {a[5]})' if a else ''))
    last = r['meta']['lastDate']
    if any(c['s'] == cur for c in load(STAGE, 'champions.json')):
        print(f'SEASON OVER: the {cur} Finals are done, so the weekly schedule can stop.')
    games, seen = bool(r['added'] or r['fixed'] or r['repaired'] or r['other']), bool(tv and any(tv))
    if not (games or seen):
        print(f'NOTHING NEW: data already runs through {last}')
        return
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf8', newline='').read()
    readme = open(os.path.join(ROOT, 'README.md'), encoding='utf8', newline='').read()
    ver = next_version(html)
    html = sub_once(html, r"const DATA_V='[^']*'", f"const DATA_V='{ver}'", 'DATA_V')
    d = date.fromisoformat(last)
    readme = sub_once(readme, r'data runs through games of \w+ \d+, \d{4}', f'data runs through games of {d:%B} {d.day}, {d.year}',
                      '"data runs through" date in the README')
    if dry:
        print(f'DRY RUN: would update through {last}, DATA_V {ver}')
        return
    for f in (DATA if games else []) + (['smw.json'] if seen else []):
        shutil.copyfile(os.path.join(STAGE, f), os.path.join(ROOT, f))
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf8', newline='').write(html)
    open(os.path.join(ROOT, 'README.md'), 'w', encoding='utf8', newline='').write(readme)
    print(f'UPDATED: games through {last}, DATA_V {ver}')


if __name__ == '__main__':
    main()
