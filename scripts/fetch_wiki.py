"""Download Wikipedia team-season articles.

python -I scripts/fetch_wiki.py raw            game logs: whole articles from 2022-23 on, into raw/wiki/
python -I scripts/fetch_wiki.py raw coaches    head coaches: the lead section (with the infobox) of every
                                               team-season article in seasons.json, into raw/wiki_lead.json
python -I scripts/fetch_wiki.py raw drafts     every BAA (1947-49) and NBA (1950 on) draft article, into raw/wiki_drafts.json
python -I scripts/fetch_wiki.py raw awards     the season-award articles (MVP, Finals MVP, ROY...), into raw/wiki_awards.json
python -I scripts/fetch_wiki.py raw coachpages articles of coaches who shared a season (their season-by-season
                                               coaching records), into raw/wiki_coaches.json; run build.py first

Wikipedia text is CC BY-SA 4.0. Only the game-log templates are read later (date, opponent, home/road,
score and the game id that pairs the two teams' rows). 2022-23 is fetched only to check against 538.
Requests: 25 titles each, one at a time, generic User-Agent.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.error
import urllib.request

TEAMS = ['Atlanta Hawks', 'Boston Celtics', 'Brooklyn Nets', 'Charlotte Hornets', 'Chicago Bulls', 'Cleveland Cavaliers',
         'Dallas Mavericks', 'Denver Nuggets', 'Detroit Pistons', 'Golden State Warriors', 'Houston Rockets',
         'Indiana Pacers', 'Los Angeles Clippers', 'Los Angeles Lakers', 'Memphis Grizzlies', 'Miami Heat',
         'Milwaukee Bucks', 'Minnesota Timberwolves', 'New Orleans Pelicans', 'New York Knicks',
         'Oklahoma City Thunder', 'Orlando Magic', 'Philadelphia 76ers', 'Phoenix Suns', 'Portland Trail Blazers',
         'Sacramento Kings', 'San Antonio Spurs', 'Toronto Raptors', 'Utah Jazz', 'Washington Wizards']
FIRST, LAST = 2023, 2027   # season end years
API = 'https://en.wikipedia.org/w/api.php'
UA = 'sports-history-site-builder/1.0 (static site build script)'


def title(team, end):
    return f'{end - 1}–{str(end)[2:]} {team} season'


def season_title(name, end):
    yy = str(end) if end % 100 == 0 else str(end)[2:]
    return f'{end - 1}–{yy} {name} season'


def get(titles, lead=False):
    q = dict(action='query', prop='revisions', rvprop='content|timestamp', rvslots='main', format='json',
             formatversion='2', redirects='1', titles='|'.join(titles))
    if lead:
        q['rvsection'] = '0'
    req = urllib.request.Request(API + '?' + urllib.parse.urlencode(q), headers={'User-Agent': UA})
    for wait in (10, 30, 60, 120, 240):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503):
                raise
            delay = int(e.headers.get('Retry-After') or wait)
            print(f'  {e.code}, waiting {delay}s')
            time.sleep(delay)
    raise RuntimeError('Wikipedia kept refusing; try again later')


def coaches(raw):
    seasons = json.load(open('seasons.json', encoding='utf8'))
    want = sorted({season_title(r['nm'], r['s']) for r in seasons})
    out, missing = {}, []
    for i in range(0, len(want), 25):
        pending = set(want[i:i + 25])
        tries = 0
        while pending and tries < 4:
            d = get(sorted(pending), lead=True)
            back = {}
            for n in d['query'].get('normalized', []) + d['query'].get('redirects', []):
                back[n['to']] = back.get(n['from'], n['from'])
            for p in d['query']['pages']:
                src = back.get(p['title'], p['title'])
                if 'missing' in p or 'invalid' in p:
                    missing.append(src)
                    pending.discard(src)
                elif 'revisions' in p:
                    out[src] = p['revisions'][0]['slots']['main']['content']
                    pending.discard(src)
            tries += 1
            time.sleep(3)
        print(f'{min(i + 25, len(want))}/{len(want)}, {len(missing)} missing')
    json.dump(dict(pages=out, missing=missing), open(os.path.join(raw, 'wiki_lead.json'), 'w', encoding='utf8'), ensure_ascii=False)


def coachpages(raw):
    seasons = json.load(open('seasons.json', encoding='utf8'))
    want = sorted({c[0] for r in seasons if len(r.get('co', [])) > 1 for c in r['co']})
    out, missing = {}, []
    for i in range(0, len(want), 25):
        pending = set(want[i:i + 25])
        tries = 0
        while pending and tries < 4:
            d = get(sorted(pending))
            back = {}
            for n in d['query'].get('normalized', []) + d['query'].get('redirects', []):
                back[n['to']] = back.get(n['from'], n['from'])
            for p in d['query']['pages']:
                src = back.get(p['title'], p['title'])
                if 'missing' in p or 'invalid' in p:
                    missing.append(src)
                    pending.discard(src)
                elif 'revisions' in p:
                    out[src] = p['revisions'][0]['slots']['main']['content']
                    pending.discard(src)
            tries += 1
            time.sleep(3)
        print(f'{min(i + 25, len(want))}/{len(want)}, {len(missing)} missing', flush=True)
    json.dump(dict(pages=out, missing=missing), open(os.path.join(raw, 'wiki_coaches.json'), 'w', encoding='utf8'), ensure_ascii=False)


def fetch_titles(want, path, per=10):
    out, missing = {}, []
    for i in range(0, len(want), per):
        pending = set(want[i:i + per])
        tries = 0
        while pending and tries < 4:
            d = get(sorted(pending))
            back = {}
            for n in d['query'].get('normalized', []) + d['query'].get('redirects', []):
                back[n['to']] = back.get(n['from'], n['from'])
            for p in d['query']['pages']:
                src = back.get(p['title'], p['title'])
                if 'missing' in p or 'invalid' in p:
                    missing.append(src)
                    pending.discard(src)
                elif 'revisions' in p:
                    out[src] = p['revisions'][0]['slots']['main']['content']
                    pending.discard(src)
            tries += 1
            time.sleep(5)
        print(f'{min(i + per, len(want))}/{len(want)}, {len(missing)} missing', flush=True)
    json.dump(dict(pages=out, missing=missing), open(path, 'w', encoding='utf8'), ensure_ascii=False)


def drafts(raw):
    last = json.load(open('meta.json'))['lastSeason'] - 1   # the draft held before the current season
    want = [f'{y} BAA draft' for y in (1947, 1948, 1949)] + [f'{y} NBA draft' for y in range(1950, last + 1)]
    fetch_titles(want, os.path.join(raw, 'wiki_drafts.json'))


AWARD_PAGES = [
    'NBA Most Valuable Player Award', 'Bill Russell NBA Finals Most Valuable Player Award', 'NBA Rookie of the Year Award',
    'NBA Defensive Player of the Year Award', 'NBA Sixth Man of the Year Award', 'NBA Most Improved Player Award',
    'NBA Clutch Player of the Year Award', 'NBA Coach of the Year Award', 'NBA Executive of the Year Award',
    'Larry Bird Trophy', 'Magic Johnson Trophy', 'NBA Cup Most Valuable Player',
    'Twyman–Stokes Teammate of the Year Award', 'J. Walter Kennedy Citizenship Award',
    'ABA Most Valuable Player Award', 'ABA Rookie of the Year Award', 'ABA Playoffs Most Valuable Player Award',
    'ABA Coach of the Year Award', 'NBA All-Star Game Kobe Bryant Most Valuable Player Award', 'All-NBA Team',
    'NBA All-Defensive Team',
]


def awards(raw):
    fetch_titles(AWARD_PAGES, os.path.join(raw, 'wiki_awards.json'))


def allstar(raw):
    """the yearly All-Star Game articles: starters are chosen by fan vote (from 1975), often with the vote totals"""
    last = json.load(open('meta.json'))['lastSeason'] - 1
    fetch_titles([f'{y} NBA All-Star Game' for y in range(1975, last + 1)], os.path.join(raw, 'wiki_allstar.json'))


def main(raw):
    out = os.path.join(raw, 'wiki')
    os.makedirs(out, exist_ok=True)
    want = [(t, e) for e in range(FIRST, LAST + 1) for t in TEAMS]
    for i in range(0, len(want), 25):
        chunk = want[i:i + 25]
        titles = [title(t, e) for t, e in chunk]
        pending = set(titles)
        tries = 0
        while pending and tries < 4:
            d = get(sorted(pending))
            norm = {n['to']: n['from'] for n in d['query'].get('redirects', []) + d['query'].get('normalized', [])}
            for p in d['query']['pages']:
                src = norm.get(p['title'], p['title'])
                if 'missing' in p:
                    print('missing', src)
                    pending.discard(src)
                    continue
                if 'revisions' not in p:
                    continue  # content held back for the next request
                rev = p['revisions'][0]
                with open(os.path.join(out, src.replace('–', '-').replace(' ', '_') + '.json'), 'w', encoding='utf8') as f:
                    json.dump(dict(title=p['title'], ts=rev['timestamp'], text=rev['slots']['main']['content']), f, ensure_ascii=False)
                pending.discard(src)
            tries += 1
            time.sleep(1)
        print(f'{i + len(chunk)}/{len(want)} done, {len(pending)} left over')


if __name__ == '__main__':
    {'coaches': coaches, 'coachpages': coachpages, 'drafts': drafts, 'awards': awards, 'allstar': allstar}.get((sys.argv[2:] or [''])[0], main)(sys.argv[1])
