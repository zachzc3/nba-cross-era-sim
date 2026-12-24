"""Game-by-game NBA viewers from Sports Media Watch's articles (raw/smw/posts.jsonl, from fetch_smw.py).

python -I scripts/build_smw.py [--debug [--why <reason>]] [--ctx <team ids>]

For each matchup named in an article ("Celtics-Sixers"), takes the audience in the same sentence: "4.4 million for
Celtics-Sixers" or "Celtics-Sixers ... averaged a 1.0 rating and 2.02 million". Only games played 0-10 days before the
article count (its recap). When the two teams met more than once in that span, "Game 5" or the weekday named
("Tuesday's") must pick one; otherwise the figure is dropped. A figure is skipped when the words around it make it
something else: a comparison (last year, since, from, than), a peak or quarter-hour, a Spanish-language or altcast
add-on, a series or season average, another year. "Window", "most markets", "featuring" mark the average of a regional
window the game led. Figures that include Adobe-tracked streaming (NBC and Peacock, from 2025-26) are marked. When
articles give a game different figures, the one most of them agree on (within 8%) wins, a single game's figure counting
double against a window's; a tie drops the game. The earliest article with the winning figure is credited.

Writes smw.json: {g:[[season, date, away, home, viewers M, network, window?, adobe?, playoff round, article index]],
a:[[date, title, url]], latest:[[date, title, url]] (the 12 newest NBA ratings articles), built: date}
"""
import json
import os
import re
import sys
from collections import defaultdict
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEBUG = '--debug' in sys.argv
games = json.load(open(os.path.join(ROOT, 'games.json'), encoding='utf8'))

NICK = {'Hawks': 'ATL', 'Celtics': 'BOS', 'Nets': 'BKN', 'Hornets': 'CHA|NOP', 'Bobcats': 'CHA', 'Bulls': 'CHI',
        'Cavaliers': 'CLE', 'Cavs': 'CLE', 'Mavericks': 'DAL', 'Mavs': 'DAL', 'Nuggets': 'DEN', 'Pistons': 'DET',
        'Warriors': 'GSW', 'Rockets': 'HOU', 'Pacers': 'IND', 'Clippers': 'LAC', 'Lakers': 'LAL',
        'Grizzlies': 'MEM', 'Heat': 'MIA', 'Bucks': 'MIL', 'Timberwolves': 'MIN', 'Wolves': 'MIN',
        'T-Wolves': 'MIN', 'Pelicans': 'NOP', 'Knicks': 'NYK', 'Thunder': 'OKC', 'SuperSonics': 'OKC',
        'Sonics': 'OKC', 'Magic': 'ORL', '76ers': 'PHI', 'Sixers': 'PHI', 'Suns': 'PHX', 'Trail Blazers': 'POR',
        'Blazers': 'POR', 'Kings': 'SAC', 'Spurs': 'SAS', 'Raptors': 'TOR', 'Jazz': 'UTA', 'Wizards': 'WAS'}
nk = '|'.join(sorted(map(re.escape, NICK), key=len, reverse=True))
MATCH = re.compile(rf'\b({nk})\s*(?:-|–|—|/| vs\.? | at )\s*({nk})\b')
NUM = re.compile(r'(\d{1,3}(?:\.\d{1,3})?)\s*(million|M)\b|(\d{3})\s*K\b|(\d{3}),(\d{3}) viewers')
NET = re.compile(r'\b(ABC|ESPN|TNT|TBS|NBC|Peacock|Prime Video|Amazon|NBA TV|CBS)\b')
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
          'November', 'December']
MONTHDAY = re.compile(rf"\b({'|'.join(MONTHS)}) (\d{{1,2}})\b")
WD = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

pair_games = defaultdict(list)          # frozenset(ids) -> games since 2005
for g in games:
    if g[0] >= 2005:
        pair_games[frozenset((g[2], g[3]))].append(g)


def val(n):
    if n.group(1):
        return float(n.group(1))
    if n.group(3):
        return int(n.group(3)) / 1000
    return (int(n.group(4)) * 1000 + int(n.group(5))) / 1e6


posts = [json.loads(l) for l in open(os.path.join(ROOT, 'raw', 'smw', 'posts.jsonl'), encoding='utf8')]
posts = [p for p in {p['id']: p for p in posts}.values()]
posts.sort(key=lambda p: p['date'])
found = defaultdict(list)   # game key -> [(article date, viewers, net, window, adobe, post index)]
stats = defaultdict(int)
CTX = {}
SKIP = re.compile(r'last (year|season)|a year (ago|earlier)|previous|\bsince\b|peak|quarter-hour|'
                  r'outdr|doubl|compet|opposite|\bthan\b|lead-in|share of|\bover\b|Spanish|Deportes|ESPN2|ESPN\+|'
                  r'\balt|simulcast|season average|averaging|\bfrom\b|%|trail|behind|\brank|\bvs\.? (the )?same|same (week|night|game)', re.I)
PRESKIP = re.compile(r'(last (year|season)|a year (ago|earlier)|previous|\bsince\b|\b(?:from|than|by|behind|trailing|'
                     r'surpass\w*|top\w*|compared to|versus|vs\.?|like|over)\s+(?:the\s+)?(?:\w+\s+)?)$', re.I)
RECORD = re.compile(r'\b(previous|prior|former|old)\b[^.;,]{0,30}$', re.I)
YEAR = re.compile(r'\b(19[5-9]\d|20[0-3]\d)\b')
AFTER = re.compile(r'^\s*(viewers\s*)?(for|rising)\b|^[^.;]{0,25}\b(Spanish|ESPN Deportes|peak)', re.I)
WINDOW = re.compile(r'\b(most markets|window|doubleheader|regional|Coast 2 Coast|featuring)\b', re.I)
SERIES = re.compile(r'\b(series|round|through Game|through \w+ games|per game|for the (playoffs|postseason|season))\b',
                    re.I)


def candidates(a, b, d):
    out = []
    for x in NICK[a].split('|'):
        for y in NICK[b].split('|'):
            for g in pair_games.get(frozenset((x, y)), []):
                if 0 <= (d - date.fromisoformat(g[1])).days <= 10 and {g[2], g[3]} == {x, y}:
                    out.append(g)
    return sorted(out, key=lambda g: g[1])


def pick(c, near, d):
    if len(c) <= 1:
        return c[0] if c else None
    gm = re.search(r'\bGame (\d)\b', near)
    if gm and all(g[7] for g in c):                     # playoff series game number
        g0 = c[0]
        ser = sorted((g for g in pair_games[frozenset((g0[2], g0[3]))] if g[0] == g0[0] and g[7] == g0[7]),
                     key=lambda g: g[1])
        k = int(gm.group(1)) - 1
        return ser[k] if k < len(ser) and ser[k] in c else None
    days = [w for w in WD if re.search(rf'\b{w}', near)]
    if len(days) == 1:
        m = [g for g in c if WD[date.fromisoformat(g[1]).weekday()] == days[0]]
        if len(m) == 1:
            return m[0]
    if re.search(r'\b(Christmas)\b', near):
        m = [g for g in c if g[1][5:] == '12-25']
        if len(m) == 1:
            return m[0]
    return None


for pi, p in enumerate(posts):
    d = date.fromisoformat(p['date'][:10])
    txt = p['text'].replace('’', "'")
    ms = list(MATCH.finditer(txt))
    for k, m in enumerate(ms):
        a, b = m.group(1), m.group(2)
        if NICK[a] == NICK[b]:
            continue
        stats['matchups'] += 1
        start = ms[k - 1].end() if k else 0
        end = ms[k + 1].start() if k + 1 < len(ms) else len(txt)
        pre = txt[max(start, m.start() - 160):m.start()]
        post = txt[m.end():min(end, m.end() + 200)]
        pre = re.split(r'[.!?]\s|\n', pre)[-1]         # same sentence and paragraph only
        post = re.split(r'(?<!\d)[.!?]\s|\n', post)[0]
        near = pre[-70:] + ' ' + post[:70]
        c = candidates(a, b, d)
        if not c:
            stats['not a recap'] += 1
            continue
        g = pick(c, near, d)
        if not g:
            stats['ambiguous game'] += 1
            continue
        if '|' in near:                                 # a table row flattened to text: columns cannot be told apart
            stats['table'] += 1
            continue
        if re.search(r"last (year|season)'s|'\d\d\b", pre[-45:]) or \
                any(int(y) not in (d.year, d.year - 1) for y in YEAR.findall(pre[-45:])):
            stats['other year'] += 1                     # "last year's Pacers/Heat Game 1", "the '06 Heat/Mavericks"
            continue
        md = MONTHDAY.search(pre[-45:])
        if md and (MONTHS.index(md.group(1)) + 1, int(md.group(2))) != (int(g[1][5:7]), int(g[1][8:])):
            stats['other date'] += 1                     # "the November 22 Warriors-Thunder game" in an April article
            continue
        if SERIES.search(near) and not re.search(r'\bGame \d\b', near):
            stats['series/season'] += 1
            continue
        if ('Christmas' in near) != (g[1][5:] == '12-25') and 'Christmas' in near:
            stats['wrong game'] += 1
            continue
        v, why, forced_window, adobe = None, '', False, False
        f = re.search(r'(\d{1,3}(?:\.\d{1,3})?)\s*(?:million|M)\b(?: viewers)?(?: on \w+(?: \w+)?)? (?:for|with) (?:the )?$', pre)
        fw = None if f else re.search(r'(\d{1,3}(?:\.\d{1,3})?)\s*(?:million|M)\b([^.;%]{0,90}?)(?:featuring|mostly|\()\s*$', pre)
        if fw and re.search(r'window|doubleheader|Coast|Tuesday|package|coverage|slate', fw.group(2)) \
                and not SKIP.search(fw.group(2)):
            v, forced_window = float(fw.group(1)), True
            adobe = bool(re.search(r'Adobe', fw.group(2) + post[:120]))
        elif f:
            why = 'pre skip' if SKIP.search(pre[f.start():]) else ''
            if RECORD.search(pre[:f.start()]) or any(int(y) not in (d.year, d.year - 1) for y in YEAR.findall(post)):
                why = 'earlier game'                     # "the previous high of 2.17 million for Pelicans-Lakers ... in 2023"
            if not why:
                v = float(f.group(1))
        else:
            n = NUM.search(post[:150])
            if PRESKIP.search(pre[-45:]):
                why = 'comparison before'
            elif any(int(y) not in (d.year, d.year - 1) for y in YEAR.findall(pre[-45:] + post[:60])):
                why = 'other year'
            elif not n:
                why = 'no figure'
            elif SKIP.search(post[:n.start()]) or YEAR.search(post[:n.start()]):
                why = 'skip between'
            elif re.search(r'(^|[^\d\s])\s*\band\s*$', post[:n.start()]):
                why = 'and'
            elif re.search(r'\(\s*$', post[:n.start()]) and not re.search(r'averag', post[:n.start()]):
                why = 'parenthetical'
            elif AFTER.search(post[n.end():]):
                why = 'after'
            else:
                v = val(n)
                adobe = bool(re.search(r'Adobe|streaming data', post[n.end():n.end() + 120]))
        if why:
            stats[why] += 1
            if DEBUG and '--why' in sys.argv and why == sys.argv[-1]:
                print(why, '|', (pre[-80:] + ' [[' + m.group(0) + ']] ' + post[:110]), file=sys.stderr)
        if v is None or not 0.1 <= v <= 60:
            continue
        window = forced_window or bool(WINDOW.search(pre[-60:] + post[:50]))
        net = NET.search(post[:160]) or NET.search(pre[-70:])
        key = (g[0], g[1], g[2], g[3], g[7])
        found[key].append((p['date'][:10], v, net.group(1) if net else '', window, adobe, pi))
        CTX[(g[1], g[3], v)] = (pre[-90:] + ' [[' + m.group(0) + ']] ' + post[:90])
        stats['matched'] += 1

out, used, dropped = [], {}, 0
for (s, gd, away, home, rnd), c in sorted(found.items()):
    vs = sorted(c, key=lambda x: x[1])
    groups = [[vs[0]]]
    for x in vs[1:]:
        if x[1] <= groups[-1][0][1] * 1.08:
            groups[-1].append(x)
        else:
            groups.append([x])
    groups.sort(key=lambda gr: (-sum(2 - x[3] for x in gr), min(x[0] for x in gr)))
    if len(groups) > 1 and sum(2 - x[3] for x in groups[0]) == sum(2 - x[3] for x in groups[1]):
        dropped += 1
        if DEBUG:
            print('drop', s, gd, away, home, file=sys.stderr)
            for x in vs:
                print('     ', x[0], CTX.get((gd, home, x[1])), file=sys.stderr)
        continue
    best = sorted(groups[0])[0]
    pi = best[5]
    if pi not in used:
        used[pi] = len(used)
    net = best[2].replace('Amazon', 'Prime Video')
    if not net:
        net = next((x[2] for x in groups[0] if x[2]), '').replace('Amazon', 'Prime Video')
    out.append([s, gd, away, home, best[1], net, int(best[3]), int(best[4]), rnd, used[pi]])
arts = [None] * len(used)
for pi, k in used.items():
    p = posts[pi]
    arts[k] = [p['date'][:10], p['title'], p['link']]
latest = [[p['date'][:10], p['title'], p['link']] for p in posts[::-1][:12]]
out.sort(key=lambda o: (o[1], o[3]))
json.dump({'g': out, 'a': arts, 'latest': latest, 'built': date.today().isoformat()},
          open(os.path.join(ROOT, 'smw.json'), 'w', encoding='utf8'), separators=(',', ':'), ensure_ascii=False)
print(dict(stats), 'dropped', dropped, 'games', len(out), 'articles', len(arts), file=sys.stderr)
for s in sorted({o[0] for o in out}):
    print(s, sum(1 for o in out if o[0] == s), 'games', file=sys.stderr)
if '--ctx' in sys.argv:
    for o in out:
        if o[2] in sys.argv or o[3] in sys.argv:
            print(o[1], o[2], o[3], o[4], o[5], '|', CTX.get((o[1], o[3], o[4]), '')[-200:].replace('\n', ' '),
                  file=sys.stderr)
