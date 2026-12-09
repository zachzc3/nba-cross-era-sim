"""Download the wikitext of every NBA team-season article from 2022-23 on into raw/wiki/.

python -I scripts/fetch_wiki.py raw

Wikipedia text is CC BY-SA 4.0. Only the game-log templates are read later (date, opponent, home/road,
score and the game id that pairs the two teams' rows). 2022-23 is fetched only to check against 538.
Requests: 25 titles each, one at a time, generic User-Agent.
"""
import json
import os
import sys
import time
import urllib.parse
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


def get(titles):
    q = dict(action='query', prop='revisions', rvprop='content|timestamp', rvslots='main', format='json',
             formatversion='2', redirects='1', titles='|'.join(titles))
    req = urllib.request.Request(API + '?' + urllib.parse.urlencode(q), headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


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
    main(sys.argv[1])
