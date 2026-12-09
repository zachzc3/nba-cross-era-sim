"""Download KnowRivalry's NBA team pages (UMass Amherst fan-rivalry survey) into raw/knowrivalry/.

python -I scripts/fetch_knowrivalry.py raw

KnowRivalry: "Data are free for use by others with attribution under the Creative Commons
Attribution-ShareAlike license (CC BY-SA)". Each team page lists its fans' rivalry points (out of 100)
for each rival, and the rival's fans' points back. One request at a time, generic User-Agent.
"""
import os
import re
import sys
import time
import urllib.request

BASE = 'https://knowrivalry.com'
UA = 'sports-history-site-builder/1.0 (static site build script)'


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode('utf8')


def main(raw):
    out = os.path.join(raw, 'knowrivalry')
    os.makedirs(out, exist_ok=True)
    league = get(BASE + '/league/nba/')
    open(os.path.join(out, 'league.html'), 'w', encoding='utf8').write(league)
    teams = sorted(set(re.findall(r'href="(/team/[a-z0-9-]+-\d+/)"', league)))
    for t in teams:
        name = t.strip('/').split('/')[-1]
        open(os.path.join(out, name + '.html'), 'w', encoding='utf8').write(get(BASE + t))
        time.sleep(2)
    print(len(teams), 'team pages')


if __name__ == '__main__':
    main(sys.argv[1])
