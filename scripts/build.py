"""Build games.json, seasons.json, champions.json, teams.json and meta.json.

python -I scripts/build.py raw .

raw/nba_elo.csv  FiveThirtyEight, CC BY 4.0 (Internet Archive copy of projects.fivethirtyeight.com/nba-model/nba_elo.csv)
                 every BAA, NBA and ABA game from 1946-47 to the 2023 Finals
raw/wiki/*.json  Wikipedia team-season articles, 2022-23 on (CC BY-SA 4.0), from scripts/fetch_wiki.py;
                 2022-23 is used only as a check against 538

Only dates, teams, scores, neutral-site and playoff flags are read. 538's Elo, CARM-Elo and RAPTOR columns are
ignored: Elo is computed here.
"""
import csv
import glob
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from awards import load_awards  # noqa: E402
from draft import load_drafts  # noqa: E402
from franchises import CODE, FRANCHISES, WIKI_SHORT, WIKI_TEAMS, colours, league, name, names  # noqa: E402

LAST_538 = 2023
K = 20.0
HFA = 100.0         # Elo points of home court (FiveThirtyEight's NBA value)
REGRESS = 0.25      # share of the gap to the mean closed each offseason
MEAN = 1505.0
NEW_TEAM = 1300.0
MONTHS = {m: i for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
                                      'September', 'October', 'November', 'December'], 1)}
# neutral sites of the 2020s: NBA Cup knockout games in Las Vegas and games abroad
NEUTRAL_ARENAS = ['T-Mobile Arena', 'Accor Arena', 'Mexico City Arena', 'Arena CDMX', 'O2 Arena', 'O<sub>2</sub> Arena', 'Uber Arena', 'Mercedes-Benz Arena', 'Ciudad de M']
WROUND = {'1': 'q', '2': 's', '3': 'c', '4': 'f'}


def load_538(raw):
    games = []
    pmap = {'': '', 'p': 'p', 'q': 'q', 's': 's', 'c': 'c', 'f': 'f', 't': 't'}
    for g in csv.DictReader(open(os.path.join(raw, 'nba_elo.csv'), encoding='utf8')):
        s = int(g['season'])
        if s > LAST_538 or g['score1'] == '':
            continue
        games.append(dict(season=s, date=g['date'], home=CODE[g['team1']], away=CODE[g['team2']], hs=int(g['score1']),
                          as_=int(g['score2']), neutral=int(g['neutral'] or 0), po=pmap[g['playoff']]))
    return games


def strip_links(s):
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = re.sub(r'\[\[[^|\]]*\|([^\]]*)\]\]', r'\1', s)
    s = re.sub(r'\[\[([^\]]*)\]\]', r'\1', s)
    s = re.sub(r'\{\{[^}]*\}\}', '', s)
    return s.strip()


def load_wiki(raw):
    rows = defaultdict(list)  # game id -> rows from each team's page
    for f in sorted(glob.glob(os.path.join(raw, 'wiki', '*.json'))):
        d = json.load(open(f, encoding='utf8'))
        m = re.match(r'(\d{4})–(\d\d) (.+) season$', d['title'])
        team = WIKI_TEAMS[m.group(3)]
        for row in re.split(r'\n\|-', d['text']):
            gm = re.search(r'\{\{NBA game\|([^}]*)\}\}', row)
            if not gm:
                continue
            kv = {}
            for part in gm.group(1).split('|'):
                if '=' in part:
                    k, v = part.split('=', 1)
                    kv[k.strip()] = v.strip()
                elif re.fullmatch(r'\s*\d{10}\s*', part):
                    kv['id'] = part.strip()
            gid = kv.get('id', '')
            if not re.fullmatch(r'\d{10}', gid) or gid[2] not in '245' or not kv.get('pf') or not kv.get('pa'):
                continue  # preseason, All-Star, NBA Cup final (not in the standings), or not played yet
            cells = [c.strip() for c in re.split(r'\n\s*\|(?!\|)', row[:gm.start()])]
            cells = [c for c in cells if c and not c.startswith('{{Game-')]
            after = [c.strip() for c in re.split(r'\n\s*\|(?!\|)', row[gm.end():])]
            opp_raw, date_raw = cells[-1], cells[-2]
            date_txt = strip_links(date_raw)
            dm = re.search(r'([A-Z][a-z]+)\s+(\d{1,2})', date_txt)
            start = 2000 + int(gid[3:5])
            mon = MONTHS[dm.group(1)]
            date = f'{start if mon >= 8 else start + 1}-{mon:02d}-{int(dm.group(2)):02d}'
            road = opp_raw.lstrip().startswith('@')
            link = re.search(r'\[\[\d{4}[–-]\d\d (.+?) +season', opp_raw)
            opp = WIKI_TEAMS.get(link.group(1).strip()) if link else None
            if not opp:
                opp = WIKI_SHORT.get(re.sub(r'^@\s*', '', strip_links(opp_raw)).strip())
            arena = strip_links(re.split(r'<br', after[4], flags=re.I)[0]) if len(after) > 4 else ''
            mk = re.match(r'\s*\{\{Game-(won|lost)', row)
            rows[gid].append(dict(team=team, road=road, opp=opp, pf=int(kv['pf']), pa=int(kv['pa']), date=date, arena=arena,
                                  won=None if not mk else mk.group(1) == 'won', gid=gid))
    problems = Counter()
    # home arena of each team-season: the most common arena of its home rows
    cnt = defaultdict(Counter)
    for rs in rows.values():
        for r in rs:
            if not r['road'] and r['arena']:
                cnt[r['team'], r['gid'][3:5]][r['arena']] += 1
    usual = {k: c.most_common(1)[0][0] for k, c in cnt.items()}

    # pair the two teams' rows: same game id and each names the other; leftovers by teams, score and date
    pairs, loose = [], []
    for gid, rs in rows.items():
        rs = list({r['team']: r for r in rs}.values())
        if len(rs) == 2 and all(r['opp'] in (None, o['team']) for r, o in ((rs[0], rs[1]), (rs[1], rs[0]))):
            pairs.append(rs)
        else:
            loose.extend(rs)
    used = set()
    for i, a in enumerate(loose):
        if i in used:
            continue
        for j in range(i + 1, len(loose)):
            b = loose[j]
            if j in used or a['opp'] != b['team'] or b['opp'] != a['team']:
                continue
            if abs((np.datetime64(a['date']) - np.datetime64(b['date'])).astype(int)) <= 3 and {a['pf'], a['pa']} & {b['pf'], b['pa']}:
                used |= {i, j}
                pairs.append([a, b])
                problems['paired despite a game-id typo'] += 1
                break
    singles = [r for i, r in enumerate(loose) if i not in used]

    def ok(r):  # a row's own result marker agrees with its own score
        return r['won'] is None or r['won'] == (r['pf'] > r['pa'])

    games = []
    for a, b in pairs:
        if a['road'] == b['road']:
            problems['home/road disagree'] += 1
            ua, ub = usual.get((a['team'], a['gid'][3:5])), usual.get((b['team'], b['gid'][3:5]))
            arena = a['arena'] or b['arena']
            a_home = arena == ua if arena in (ua, ub) else not a['road']
            home, away = (a, b) if a_home else (b, a)
        else:
            home, away = (b, a) if a['road'] else (a, b)
        hs, as_ = home['pf'], home['pa']
        if (home['pf'], home['pa']) != (away['pa'], away['pf']):
            problems['scores disagree'] += 1
            if (home['pf'] > home['pa']) != (away['pa'] > away['pf']):
                problems['winners disagree'] += 1
            if not ok(home) and ok(away):
                hs, as_ = away['pa'], away['pf']
        if a['date'] != b['date']:
            problems['dates disagree'] += 1
        games.append((home['gid'], home['date'], home['team'], away['team'], hs, as_, home['arena'] or away['arena']))
    for r in singles:
        problems['one side only'] += 1
        if not r['opp']:
            problems['unknown opponent'] += 1
            print('  unknown opponent', r)
            continue
        if r['road']:
            games.append((r['gid'], r['date'], r['opp'], r['team'], r['pa'], r['pf'], r['arena']))
        else:
            games.append((r['gid'], r['date'], r['team'], r['opp'], r['pf'], r['pa'], r['arena']))
    out, seen = [], set()
    for gid, date, h, a, hs, as_, arena in games:  # pairs come first, so a stray single row of a paired game is dropped
        if (date, frozenset((h, a))) in seen:
            problems['duplicate row dropped'] += 1
            continue
        seen.add((date, frozenset((h, a))))
        po = 'p' if gid[2] == '5' else WROUND.get(gid[7], 't') if gid[2] == '4' else ''
        neutral = int(any(v in arena for v in NEUTRAL_ARENAS))
        out.append(dict(season=2001 + int(gid[3:5]), date=date, home=h, away=a, hs=hs, as_=as_, neutral=neutral, po=po, gid=gid))
    games = out
    for g in games:
        if g['neutral']:
            print(f"  neutral: {g['date']} {g['away']} at {g['home']}")
    print(f'wikipedia: {len(games)} games;', dict(problems))
    return games


def merge(g538, gw):
    check = [g for g in gw if g['season'] <= LAST_538]
    have = {(g['date'], frozenset((g['home'], g['away']))): g for g in g538}
    miss = bad = 0
    for r in check:
        g = have.get((r['date'], frozenset((r['home'], r['away']))))
        if not g:
            miss += 1
            print('  not in 538:', r['date'], r['away'], r['home'], r['as_'], r['hs'])
        elif {(g['home'], g['hs']), (g['away'], g['as_'])} != {(r['home'], r['hs']), (r['away'], r['as_'])}:
            bad += 1
            print('  other score:', r, g)
    n538 = sum(1 for g in g538 if g['season'] == LAST_538)
    print(f'overlap {LAST_538}: {len(check)} Wikipedia games vs {n538} in 538, {miss} not in 538, {bad} with other scores')
    games = g538 + [g for g in gw if g['season'] > LAST_538]
    games.sort(key=lambda g: (g['date'], g['home']))
    return games


def game_league(g):
    return league(g['home'], g['season'])


def assign_rounds(games):
    """538 marks playoff rounds only from 2016 ('t' before). Rebuild them from the series structure:
    the last series of each league's postseason is the Finals, each series before it on a finalist's path is one round earlier."""
    by = defaultdict(list)
    for g in games:
        if g['po'] == 't':
            by[g['season'], game_league(g)].append(g)
    for key, gs in by.items():
        series = {}
        for g in gs:
            k = frozenset((g['home'], g['away']))
            s = series.setdefault(k, dict(teams=k, games=[], first=g['date'], last=g['date']))
            s['games'].append(g)
            s['last'] = max(s['last'], g['date'])
        path = defaultdict(list)
        for s in sorted(series.values(), key=lambda s: s['first']):
            for t in s['teams']:
                path[t].append(s)
        fin = max(series.values(), key=lambda s: s['last'])
        depth = {id(fin): 0}
        todo = [fin]
        while todo:
            s = todo.pop()
            for t in s['teams']:
                i = path[t].index(s)
                if i > 0:
                    p = path[t][i - 1]
                    if id(p) not in depth:
                        depth[id(p)] = depth[id(s)] + 1
                        todo.append(p)
        for s in series.values():
            d = depth.get(id(s), 3)
            code = 'fcsq'[min(d, 3)]
            for g in s['games']:
                g['po'] = code


def start_elo(fid, season):
    if season <= 1950 or (season == 1968 and league(fid, season) == 'ABA'):
        return 1500.0
    return NEW_TEAM


def run_elo(games):
    elo, last_season = {}, {}
    for g in games:
        s = g['season']
        for t in (g['home'], g['away']):
            if t not in elo:
                elo[t] = start_elo(t, s)
            elif last_season[t] != s:
                elo[t] = elo[t] + (MEAN - elo[t]) * REGRESS * min(4, s - last_season[t])
            last_season[t] = s
        h, a = elo[g['home']], elo[g['away']]
        hfa = 0 if g['neutral'] else HFA
        p = 1 / (1 + 10 ** (-(h - a + hfa) / 400))
        m = g['hs'] - g['as_']
        res = 1.0 if m > 0 else 0.0
        wdiff = (h + hfa - a) if m > 0 else (a - h - hfa)
        mult = (abs(m) + 3) ** 0.8 / (7.5 + 0.006 * wdiff)
        d = K * mult * (res - p)
        g.update(hpre=h, apre=a, prob=p, hpost=h + d, apost=a - d)
        elo[g['home']], elo[g['away']] = h + d, a - d


def points_ratings(games):
    """Per league-season: points = mu + home + off(team) - def(opp), ridge-fitted; margins capped at 40."""
    by = defaultdict(list)
    for g in games:
        by[g['season'], game_league(g)].append(g)
    out = {}
    for key, gs in by.items():
        teams = sorted({t for g in gs for t in (g['home'], g['away'])})
        ix = {t: i for i, t in enumerate(teams)}
        n = len(teams)
        rows, y = [], []
        for g in gs:
            m = g['hs'] - g['as_']
            tot = g['hs'] + g['as_']
            if abs(m) > 40:
                m = math.copysign(40, m)
            hs, as_ = (tot + m) / 2, (tot - m) / 2
            hf = 0 if g['neutral'] else 1
            for pts, o, dteam, home in ((hs, g['home'], g['away'], hf), (as_, g['away'], g['home'], 0)):
                r = np.zeros(2 * n + 2)
                r[0] = 1
                r[1] = home
                r[2 + ix[o]] = 1
                r[2 + n + ix[dteam]] = -1
                rows.append(r)
                y.append(pts)
        X, y = np.array(rows), np.array(y)
        lam = 3.0
        R = np.zeros((2 * n, 2 * n + 2))
        for i in range(2 * n):
            R[i, 2 + i] = math.sqrt(lam)
        beta, *_ = np.linalg.lstsq(np.vstack([X, R]), np.concatenate([y, np.zeros(2 * n)]), rcond=None)
        for t in teams:
            out[t, key[0]] = dict(mu=float(beta[0]), off=float(beta[2 + ix[t]]), deff=float(beta[2 + n + ix[t]]))
    return out


RES = {'f': 'Lost Finals', 'c': 'Lost conference finals', 's': 'Lost conference semifinals', 'q': 'Lost first round', 'p': 'Lost play-in'}
RES_OLD = {'c': 'Lost division finals', 's': 'Lost division semifinals'}


def season_title(name, end):
    yy = str(end) if end % 100 == 0 else str(end)[2:]
    return f'{end - 1}–{yy} {name} season'


def parse_coaches(text):
    """Head coaches from a team-season infobox: [(article title, shown name, wins or None, losses or None), ...]."""
    m = re.search(r'\n\s*\|\s*(?:head_coach|coach)\s*=(.*?)(?=\n\s*\||\n\}\})', text, flags=re.S)
    if not m:
        return []
    v = re.sub(r'<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->', '', m.group(1), flags=re.S)
    v = re.sub(r'\{\{\s*(?:efn|refn|sfn|cite)[^{}]*(?:\{\{[^{}]*\}\}[^{}]*)*\}\}', '', v, flags=re.I | re.S)  # footnotes
    v = re.sub(r'\{\{(?:nowrap|small|plainlist|ubl|unbulleted list)\s*\|', '', v, flags=re.I)
    has_links = '[[' in v
    v = re.sub(r'\[\[[^\]]*\]\]', lambda x: x.group(0).replace('|', '@@PIPE@@'), v)  # keep piped links whole
    parts = [x.replace('@@PIPE@@', '|') for x in re.split(r'<br\s*/?>|\n\s*\*|\n|\||;|\band\b', v)]
    out = []
    for part in parts:
        lk = re.search(r'\[\[([^|\]]+)(?:\|([^\]]+))?\]\]', part)
        if lk:
            key, shown = lk.group(1).strip(), (lk.group(2) or lk.group(1)).strip()
        elif has_links:
            continue  # with linked coaches, unlinked text is a note, not a coach
        else:
            shown = re.sub(r'\(.*?\)|\{\{.*?\}\}|[{}\[\]*]', '', part).strip(' ,')
            if not re.match(r"^[A-Z][A-Za-z.'\- ]+$", shown) or len(shown.split()) < 2:
                continue
            key = shown
        key = key.replace('_', ' ')
        shown = re.sub(r'\s*\(.*?\)\s*$', '', shown)
        rec = re.search(r'(\d+)\s*[–−-]\s*(\d+)', part[lk.end():] if lk else part)
        if any(o[0] == key for o in out):
            continue
        out.append((key, shown, int(rec.group(1)) if rec else None, int(rec.group(2)) if rec else None))
    return out


def coach_records(text):
    """Season-by-season records from a coach's article: {team-season article title: (wins, losses)}.
    Rows of the 'Head coaching record' table link each team-season and give G || W || L."""
    out = {}
    for row in re.split(r'\n\|-', text):
        lk = re.search(r'\[\[(\d{4}–\d{2,4} [^|\]]+? season)[|\]]', row)
        if not lk:
            continue
        rest = re.sub(r'\[\[[^\]]*\]\]|\{\{[^{}]*\}\}|style="[^"]*"\|?', ' ', row[lk.end():])
        nums = [int(x) for x in re.findall(r'(?:^|\|\|?|\n\|)\s*(\d{1,3})\s*(?=\|\||\n|$)', rest)]
        if len(nums) >= 3 and nums[0] == nums[1] + nums[2] and nums[0] > 0:
            out.setdefault(lk.group(1).replace('_', ' '), (nums[1], nums[2]))
    return out


# The NBA credits these seasons to one coach although Wikipedia's infobox lists an interim too
SOLE_COACH = {('GSW', 2017): 'Steve Kerr'}
# Different article titles (redirects) for the same coach
ALIAS = {'Bill Van Breda Kolff': 'Butch van Breda Kolff'}


def add_coaches(raw, seasons):
    path = os.path.join(raw, 'wiki_lead.json')
    if not os.path.exists(path):
        print('no raw/wiki_lead.json: coaches left out')
        return {}
    pages = json.load(open(path, encoding='utf8'))['pages']
    cpath = os.path.join(raw, 'wiki_coaches.json')
    cpages = json.load(open(cpath, encoding='utf8'))['pages'] if os.path.exists(cpath) else {}
    crec = {k: coach_records(t) for k, t in cpages.items()}
    names, stats, canon = {}, Counter(), {}
    for r in seasons:
        title = season_title(r['nm'], r['s'])
        cs = parse_coaches(pages.get(title, ''))
        if (r['id'], r['s']) in SOLE_COACH:
            cs = [c for c in cs if c[0] == SOLE_COACH[r['id'], r['s']]]
        cs = [(canon.setdefault(ALIAS.get(c[0], c[0]).lower(), ALIAS.get(c[0], c[0])),) + c[1:] for c in cs]  # one key per coach, whatever the capitals
        if not cs:
            stats['no coach found' if title in pages else 'no article'] += 1
            r['co'] = []
            continue
        if len(cs) == 1:
            r['co'] = [[cs[0][0], r['w'], r['l']]]
        else:
            recs = [(c[2], c[3]) if c[2] is not None else crec.get(c[0], {}).get(title) for c in cs]
            known = all(x is not None for x in recs) and sum(a + b for a, b in recs) == r['w'] + r['l']
            r['co'] = [[c[0], x[0], x[1]] if known else [c[0], None, None] for c, x in zip(cs, recs)]
            stats['split season' + ('' if known else ', records unknown')] += 1
        for c in cs:
            names[c[0]] = c[1]
        stats['with coach'] += 1
    print('coaches:', dict(stats), len(names), 'coaches')
    return names


def load_rivalry_points(raw):
    """KnowRivalry fan survey (CC BY-SA): [[team, rival, team fans' points for rival, rival fans' points for team], ...]."""
    folder = os.path.join(raw, 'knowrivalry')
    if not os.path.isdir(folder):
        print('no raw/knowrivalry: rivalry points left out')
        return []
    slug = {re.sub(r'[^a-z0-9]+', '-', n.lower()).strip('-'): fid for n, fid in WIKI_TEAMS.items()}
    slug['okc-thunder'] = 'OKC'
    pairs = {}
    for f in glob.glob(os.path.join(folder, '*-*.html')):
        team = slug.get(re.sub(r'-\d+$', '', os.path.basename(f)[:-5]))
        if not team:
            continue
        t = open(f, encoding='utf8').read()
        for rv, a, _, b in re.findall(r'href="/team/[a-z0-9-]+/rival/([a-z0-9-]+)-\d+/".*?team-a-pts">([\d.]+)<.*?'
                                      r'total-pts">([\d.]+)<.*?team-b-pts">([\d.]+)<', t, flags=re.S):
            r = slug.get(rv)
            if r:
                key = tuple(sorted((team, r)))
                pts = (float(a), float(b)) if key[0] == team else (float(b), float(a))
                pairs[key] = list(key) + list(pts)
    out = sorted(pairs.values(), key=lambda x: -(x[2] + x[3]))
    print(f'knowrivalry: {len(out)} team pairs')
    return out


def main(raw, out):
    sys.stdout.reconfigure(encoding='utf8')
    g538 = load_538(raw)
    gw = load_wiki(raw)
    games = merge(g538, gw)
    assign_rounds(games)
    run_elo(games)
    pr = points_ratings(games)

    # Elo gap -> points, and the spread of results around it, from games since 1977 (the merger)
    xs, ys = [], []
    for g in games:
        if g['season'] >= 1977:
            xs.append(g['hpre'] - g['apre'] + (0 if g['neutral'] else HFA))
            ys.append(g['hs'] - g['as_'])
    xs, ys = np.array(xs), np.array(ys)
    per = float((xs @ ys) / (xs @ xs))
    sd = float(np.std(ys - per * xs))
    print(f'points per Elo point {per:.4f} (1 point = {1 / per:.1f} Elo), residual sd {sd:.2f}')

    # champions: winner of each league's last series
    champs = []
    fin = defaultdict(list)
    for g in games:
        if g['po'] == 'f':
            fin[g['season'], game_league(g)].append(g)
    top = {}
    for (s, lg), gs in sorted(fin.items()):
        wins = Counter()
        for g in gs:
            wins[g['home'] if g['hs'] > g['as_'] else g['away']] += 1
        teams = {gs[0]['home'], gs[0]['away']}
        w = wins.most_common(1)[0][0]
        l = (teams - {w}).pop()
        if s == games[-1]['season'] and wins[w] < 4:
            continue  # Finals under way
        champs.append(dict(s=s, lg=lg, w=w, l=l, sc=f'{wins[w]}–{wins[l]}', date=max(g['date'] for g in gs)))
        top[w, s] = lg

    ts = {}
    for g in games:
        for side, opp in (('home', 'away'), ('away', 'home')):
            t, s = g[side], g['season']
            key = (t, s)
            if key not in ts:
                ts[key] = dict(id=t, s=s, w=0, l=0, pw=0, pl=0, pf=0, pa=0, g=0, eloStart=g['hpre' if side == 'home' else 'apre'], peak=-1, low=9999, po=[])
            r = ts[key]
            mine, theirs = (g['hs'], g['as_']) if side == 'home' else (g['as_'], g['hs'])
            post = g['hpost'] if side == 'home' else g['apost']
            r['eloEnd'] = post
            r['peak'] = max(r['peak'], post)
            r['low'] = min(r['low'], post)
            if g['po']:
                r['po'].append((g['po'], mine > theirs))
                if g['po'] != 'p':
                    r['pw' if mine > theirs else 'pl'] += 1
                continue
            r['pf'] += mine
            r['pa'] += theirs
            r['g'] += 1
            r['w' if mine > theirs else 'l'] += 1

    seasons = []
    for (t, s), r in sorted(ts.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        p = pr[t, s]
        po = r.pop('po')
        lg = league(t, s)
        if (t, s) in top:
            res = f'Won {lg} title'
        elif not po:
            res = ''
        else:
            last = po[-1]
            if last[1] and last[0] == 'p':
                res = 'Won play-in, then out'  # should not happen: a play-in winner plays on
            elif last[1]:
                res = 'Playoffs under way' if s == max(x[1] for x in ts) else 'Won playoff'
            else:
                res = (RES_OLD.get(last[0]) if s < 1971 or lg == 'ABA' else None) or RES[last[0]]
                if lg == 'ABA' and last[0] == 'f':
                    res = 'Lost ABA Finals'
        r.update(nm=name(t, s), lg=lg, off=round(p['off'], 2), def_=round(p['deff'], 2), mu=round(p['mu'], 2), res=res,
                 champ=int((t, s) in top), eloStart=round(r['eloStart'], 1), eloEnd=round(r['eloEnd'], 1),
                 peak=round(r['peak'], 1), low=round(r['low'], 1))
        r['def'] = r.pop('def_')
        seasons.append(r)

    gout = [[g['season'], g['date'], g['home'], g['away'], g['hs'], g['as_'], g['neutral'], g['po'],
             round(g['hpre'], 1), round(g['apre'], 1), round(g['hpost'], 1), round(g['apost'], 1), round(g['prob'], 4)] for g in games]
    teams = {}
    for (t, s) in ts:
        e = teams.setdefault(t, dict(id=t, first=s, last=s))
        e['first'], e['last'] = min(e['first'], s), max(e['last'], s)
    for t, e in teams.items():
        e['nm'] = name(t, e['last'])
        e['active'] = t in FRANCHISES
        e['c1'], e['c2'] = colours(t)
        e['names'] = [[max(a, e['first']), min(b, e['last']), n] for a, b, n in names(t)]
        for ext in ('svg', 'png', 'webp'):  # logo files supplied by the site owner, logos/<franchise id>.<ext>
            if os.path.exists(os.path.join(out, 'logos', f'{t}.{ext}')):
                e['logo'] = f'logos/{t}.{ext}'
                break
    coach_names = add_coaches(raw, seasons)
    meta = dict(K=K, HFA=HFA, regress=REGRESS, mean=MEAN, perElo=round(per, 5), sd=round(sd, 2),
                lastDate=max(g['date'] for g in games), games=len(games), firstSeason=games[0]['season'],
                lastSeason=games[-1]['season'], last538=LAST_538)
    w = lambda f, o: json.dump(o, open(os.path.join(out, f), 'w', encoding='utf8'), separators=(',', ':'), ensure_ascii=False)
    w('games.json', gout)
    w('seasons.json', seasons)
    w('champions.json', champs)
    w('teams.json', sorted(teams.values(), key=lambda e: (not e['active'], e['nm'])))
    w('meta.json', meta)
    w('coaches.json', coach_names)
    w('rivals.json', load_rivalry_points(raw))
    w('draft.json', load_drafts(raw))
    w('awards.json', load_awards(raw))
    print(f"{len(gout)} games, {len(seasons)} team-seasons, {len(champs)} champions, through {meta['lastDate']}")
    for c in champs:
        print(c['s'], c['lg'], c['w'], c['sc'], c['l'], end=' | ')
    print()


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
