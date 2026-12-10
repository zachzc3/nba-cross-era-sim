"""A modeled map of NBA fan bases, county by county (an estimate, not a survey), after the college football site's
build_fanmap.py. NBA fandom follows winning, so a team's size and reach depend on the season: run for every season from
1976-77 (the ABA merger) on, plus a fuller estimate of today that adds Wikipedia pageviews.

Usage: python -I scripts/build_fanmap.py <site_dir> <counties-10m.json> <co-est2024-alldata.csv> <wiki_views.json> <county_births.json>
- counties-10m.json: us-atlas 3 (https://github.com/topojson/us-atlas, ISC; Census cartographic boundaries), unprojected.
- co-est2024-alldata.csv: Census Bureau county population estimates, July 2024 (public domain). Used for every season.
- wiki_views.json: fetch_wiki_views.py's monthly English Wikipedia pageviews of each team's article (Wikimedia, CC0).
- county_births.json: the college football site's build_county_births.py output: each county's residents by state of
  birth (2024 ACS public use microdata by PUMA, split to counties by 2020 tract populations; Census Bureau, public domain).

SIZE. Each team gets a popularity index, a weighted geometric mean of signals against the average team:
  market   people around the arena (county populations x 1 / (1 + (miles / 40)^3)), US counties only;
  legacy   the franchise's record in its current city, every season counting less with age (half after HL seasons):
           3 for a title, 1 for reaching the Finals, 0.4 for a playoff season, plus its season-end Elo edge per 100 points;
  winning  the last three seasons (weights 3, 2, 1): Elo edge per 100 points, 1.5 for a title, 0.5 for the Finals;
  views    (today only) Wikipedia pageviews of the team's article, the last 36 months. The Raptors' are cut to RAPTORS of
           their total, since most of their readers (and fans) are in Canada and this map counts US fans.
Weights: market 1.5, legacy 1, winning 1 by season; today views 2, market 1, legacy 1, winning 0.5. A team's share of US
fans is that index to the power G, normalized, with G set so the 8 biggest hold half of all fans.
SPREAD. A team's fans split between a local base and a national following. The local base spreads by population times
1 / (1 + (miles / D')^K) (distance counted as at least FLOOR miles; D' = D x (share / 3.3%)^SB, never under D, so a big
team's region is wider), times OUT outside the arena's state, except near the arena (no penalty within NEAR[0] miles,
fading to the full cut by NEAR[1]). The national following spreads by population times 1 / (1 + (miles / d2)^K2), d2 from
D2 to D2 x R2 miles the more national the team. How national (its share of fans in the national following) rises with
winning and legacy: LAM0 + 0.08 x winning z + 0.05 x legacy z (today plus 0.08 x its Wikipedia interest beyond what its
market predicts), between LAMLO and LAMHI. That is the bandwagon: a winner's fans turn up far from home.
TRANSPLANTS. KEEP of a county's residents born in another state keep that state's fan mix; people born abroad take up the
local mix; ADOPT of the transplants who drop their old team take up the local mix's in-state teams only. Every team keeps
its size. Each county's fans split in proportion to every team's fans living there.
Writes fanmap.json (today, as the college football site: teams [id, name, color, popularity x100, fan share %, counties led,
people in counties led, national %, Wikipedia views a year]; c {fips: [population, [[team index, share %], ...]]}),
fanhist.json (every season: per season the teams [id, share %, counties led, people in counties led, national %] and a
string of two characters per county, in the order of `f`: the leader's index (chr(48 + i)) and its lead over second, in
5-point steps, as a digit), and counties.json (the county map trimmed to what the page draws).
"""
import csv, datetime, json, math, os, sys
import numpy as np

site, topo_p, pop_p, wiki_p, births_p = sys.argv[1:6]
D, K, FLOOR, SB = 100.0, 2.4, 20.0, 0.25
OUT, NEAR = 0.5, (50.0, 140.0)
D2, R2, K2 = 800.0, 3.0, 1.5
LAM0, LAMLO, LAMHI = 0.15, 0.06, 0.66
HL = 30.0
KEEP, ADOPT = 0.5, 0.5
RAPTORS = 0.35
TOPN = 7
GFIX = 0.0
INERT = 0.4                         # share of last season's fan base (size and national reach) carried into this one
# Seattle lost the SuperSonics in 2008 (to Oklahoma City, the same franchise id): its fans took up no neighbour's team and
# want nothing to do with the Thunder (r/nba fans in Washington: "mostly still Sonics fans"; Trends never puts Portland
# first in Washington). Within r miles, other teams' local bases count ORPHL, the departed team's national following ORPHN.
ORPHANS = [(47.62, -122.35, 2009, 'OKC', 90.0)]
ORPHL, ORPHN = 0.25, 0.2
FIRST = 1977
AWW, FAN = 0.3, 5.0                 # star points: awards (MVP 4, Finals MVP 2, All-NBA 3/2/1) times AWW; a fan-voted All-Star start FAN to 2 x FAN
WF, LF, SPOTHL = 0.3, 0.06, 4.0     # Finals spotlight: weight in size and in national reach, fade (seasons)
ICON, ICONHL = 0.6, 30.0            # icon glory: a share ICON of a star's points stays with the team he won them for, halving every ICONHL seasons
STARHL = 8.0                        # a star's fame (MVPs, Finals MVPs, All-NBA teams) halves every STARHL seasons
WS, WSN = 3.0, 0.15                 # weight of star power in a team's size, and in how national its following is
GLOB = (1980, 2020, 0.08, 0.22)     # globalization: LAM0 runs from GLOB[2] in GLOB[0] to GLOB[3] by GLOB[1] (cable, League Pass, social media)
LNEG = 0.0                          # a losing stretch shrinks a national following this much as winning grows it
LL = 0.20                           # how much legacy makes a following national (old fans scattered everywhere)
LR = 0.12                           # how much recent winning makes a following national (the bandwagon)
RW = (5, 2, 1)                      # weights of this season and the two before in recent winning
WM, WL, WR = 1.5, 2.0, 1.0          # by season: weights of market, legacy, recent winning
TW, TM_, TL, TR, TS = 4.0, 0.5, 2.0, 1.0, 1.5   # today: pageviews, market, legacy, recent winning, stars
TSTARHL, TRW = 8.0, (5, 2, 1)       # today: how fast stars fade, and the recent-winning weights
TLR = 0.25                          # today: how much recent winning makes a following national
for _k in ('D', 'K', 'FLOOR', 'SB', 'OUT', 'D2', 'R2', 'K2', 'LAMLO', 'LAMHI', 'HL', 'KEEP', 'ADOPT', 'RAPTORS', 'STARHL', 'WS', 'WSN',
           'WM', 'WL', 'WR', 'LR', 'TOPN', 'GFIX', 'TSTARHL', 'TLR', 'LL', 'LNEG', 'INERT', 'AWW', 'FAN', 'ICON', 'ICONHL', 'WF', 'LF', 'SPOTHL', 'ORPHL', 'ORPHN', 'TW', 'TM_', 'TL', 'TR', 'TS'):   # FM_<name>=value overrides, for tuning
    if os.environ.get('FM_' + _k): globals()[_k] = float(os.environ['FM_' + _k])
if os.environ.get('FM_TRW'): TRW = tuple(float(x) for x in os.environ['FM_TRW'].split(','))
if os.environ.get('FM_RW'): RW = tuple(float(x) for x in os.environ['FM_RW'].split(','))
if os.environ.get('FM_GLOB'): GLOB = tuple(float(x) for x in os.environ['FM_GLOB'].split(','))
def lam0(y): return GLOB[2] + (GLOB[3] - GLOB[2]) * min(1.0, max(0.0, (y - GLOB[0]) / (GLOB[1] - GLOB[0])))

S = json.load(open(os.path.join(site, 'seasons.json'), encoding='utf8'))
TM = {t['id']: t for t in json.load(open(os.path.join(site, 'teams.json'), encoding='utf8'))}
WV = json.load(open(wiki_p, encoding='utf8'))
BIRTHS = json.load(open(births_p))

# where each team played: (lat, lon, state), by team name and season
CITY = {
    'Atlanta': (33.757, -84.396, 'GA'), 'Boston': (42.366, -71.062, 'MA'), 'Brooklyn': (40.683, -73.976, 'NY'),
    'Buffalo': (42.885, -78.876, 'NY'), 'Charlotte': (35.225, -80.839, 'NC'), 'Chicago': (41.881, -87.674, 'IL'),
    'Cleveland': (41.497, -81.688, 'OH'), 'Dallas': (32.790, -96.810, 'TX'), 'Denver': (39.749, -105.008, 'CO'),
    'Detroit': (42.697, -83.245, 'MI'), 'Houston': (29.751, -95.362, 'TX'), 'Indiana': (39.764, -86.155, 'IN'),
    'Kansas City': (39.097, -94.580, 'MO'), 'Los Angeles': (34.043, -118.267, 'CA'), 'Memphis': (35.138, -90.051, 'TN'),
    'Miami': (25.781, -80.188, 'FL'), 'Milwaukee': (43.045, -87.917, 'WI'), 'Minnesota': (44.980, -93.276, 'MN'),
    'New Jersey': (40.800, -74.100, 'NJ'), 'New York Nets': (40.723, -73.590, 'NY'), 'New York': (40.750, -73.993, 'NY'),
    'New Orleans/Oklahoma City': (35.463, -97.515, 'OK'), 'New Orleans': (29.949, -90.082, 'LA'),
    'Oklahoma City': (35.463, -97.515, 'OK'), 'Orlando': (28.539, -81.384, 'FL'), 'Philadelphia': (39.901, -75.172, 'PA'),
    'Phoenix': (33.446, -112.071, 'AZ'), 'Portland': (45.532, -122.667, 'OR'), 'Sacramento': (38.580, -121.500, 'CA'),
    'San Antonio': (29.427, -98.437, 'TX'), 'San Diego': (32.755, -117.212, 'CA'), 'Seattle': (47.622, -122.354, 'WA'),
    'Toronto': (43.643, -79.379, 'ON'), 'Utah': (40.768, -111.901, 'UT'), 'Vancouver': (49.278, -123.109, 'BC'),
    'Washington': (38.907, -76.864, 'MD'),
}


def where(nm, y):
    if nm.startswith('Golden State'):
        return (37.768, -122.388, 'CA') if y >= 2020 else (37.750, -122.203, 'CA')
    if nm.startswith('Washington') and y >= 1998:
        return (38.898, -77.021, 'DC')
    if nm.startswith('Detroit') and y < 1979:
        return (42.341, -83.055, 'MI')
    for k in sorted(CITY, key=len, reverse=True):
        if nm.startswith(k):
            return CITY[k]
    return (0.0, 0.0, '')   # ABA and early names: only matched for legacy


def miles(a1, o1, a2, o2):
    p1, p2 = np.radians(a1), np.radians(a2)
    h = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(o2 - o1) / 2) ** 2
    return 3958.8 * 2 * np.arcsin(np.sqrt(h))


# ---- counties: centers, states, populations (as the college football site)
T = json.load(open(topo_p, encoding='utf8'))
sc, tr = T['transform']['scale'], T['transform']['translate']
arcs = []
for a in T['arcs']:
    x = y = 0; pts = []
    for dx, dy in a: x += dx; y += dy; pts.append((x * sc[0] + tr[0], y * sc[1] + tr[1]))
    arcs.append(pts)
def ring_pts(ring):
    out = []
    for i in ring: out += arcs[i] if i >= 0 else arcs[~i][::-1]
    return out
STN = {g['id']: g['properties']['name'] for g in T['objects']['states']['geometries']}
ABBR = {'Alabama':'AL','Alaska':'AK','Arizona':'AZ','Arkansas':'AR','California':'CA','Colorado':'CO','Connecticut':'CT','Delaware':'DE','District of Columbia':'DC','Florida':'FL','Georgia':'GA','Hawaii':'HI','Idaho':'ID','Illinois':'IL','Indiana':'IN','Iowa':'IA','Kansas':'KS','Kentucky':'KY','Louisiana':'LA','Maine':'ME','Maryland':'MD','Massachusetts':'MA','Michigan':'MI','Minnesota':'MN','Mississippi':'MS','Missouri':'MO','Montana':'MT','Nebraska':'NE','Nevada':'NV','New Hampshire':'NH','New Jersey':'NJ','New Mexico':'NM','New York':'NY','North Carolina':'NC','North Dakota':'ND','Ohio':'OH','Oklahoma':'OK','Oregon':'OR','Pennsylvania':'PA','Rhode Island':'RI','South Carolina':'SC','South Dakota':'SD','Tennessee':'TN','Texas':'TX','Utah':'UT','Vermont':'VT','Virginia':'VA','Washington':'WA','West Virginia':'WV','Wisconsin':'WI','Wyoming':'WY','Puerto Rico':'PR'}
pops = {}
with open(pop_p, encoding='latin-1') as f:
    for row in csv.DictReader(f):
        if row['SUMLEV'] == '050': pops[row['STATE'] + row['COUNTY']] = int(row['POPESTIMATE2024'])
CT20 = {'09001': 957419, '09003': 899498, '09005': 185186, '09007': 164245, '09009': 864835, '09011': 268555, '09013': 149788, '09015': 116418}
ct_tot = sum(v for k, v in pops.items() if k.startswith('09'))
US = []
for g in T['objects']['counties']['geometries']:
    st = ABBR.get(STN.get(g['id'][:2], ''), '')
    if st in ('AK', 'HI', 'PR', ''): continue
    rings = g['arcs'] if g['type'] == 'Polygon' else [r for p in g['arcs'] for r in p]
    pts = ring_pts(rings[0]) if g['type'] == 'Polygon' else [q for r in rings for q in ring_pts(r)]
    p = pops.get(g['id'])
    if p is None and g['id'] in CT20: p = round(ct_tot * CT20[g['id']] / sum(CT20.values()))
    US.append({'f': g['id'], 'lat': sum(q[1] for q in pts) / len(pts), 'lon': sum(q[0] for q in pts) / len(pts), 'st': st, 'pop': p or 0})
NC = len(US)
LAT = np.array([c['lat'] for c in US]); LON = np.array([c['lon'] for c in US]); POP = np.array([c['pop'] for c in US], float)
CST = [c['st'] for c in US]
print(NC, 'counties,', int(POP.sum()), 'people')

# transplants: B[j, s] = share of county j's residents born in state s (0-50), and the share born in their own state
ABBR2 = ['AL','AK','AZ','AR','CA','CO','CT','DE','DC','FL','GA','HI','ID','IL','IN','IA','KS','KY','LA','ME','MD','MA','MI','MN','MS','MO','MT','NE','NV','NH','NJ','NM','NY','NC','ND','OH','OK','OR','PA','RI','SC','SD','TN','TX','UT','VT','VA','WA','WV','WI','WY']
SI = {a: i for i, a in enumerate(ABBR2)}
B = np.zeros((NC, 51))
for j, c in enumerate(US):
    for b, w in BIRTHS.get(c['f'], []):
        if b < 51 and b != SI.get(c['st']): B[j, b] += w
TB = B.sum(1)
CSI = np.array([SI.get(s, -1) for s in CST])
STATE_ROWS = [np.where(CSI == s)[0] for s in range(51)]

# ---- seasons: each franchise's record
SX = {(r['id'], r['s']): r for r in S}
def q_season(r):
    """legacy points for one season"""
    edge = max(-0.5, (r['eloEnd'] - 1500) / 100)
    po = r['res'].startswith(('Lost', 'Won')) and 'play-in' not in r['res']
    fin = r['res'] in ('Lost Finals', 'Won NBA title', 'Won BAA title', 'Lost ABA Finals', 'Won ABA title')
    return 3 * bool(r['champ']) + 1 * fin + 0.4 * po + edge
def q_recent(r):
    if not r: return -0.5
    fin = r['res'] in ('Lost Finals', 'Won NBA title')
    return (r['eloEnd'] - 1500) / 100 + 1.5 * bool(r['champ']) + 0.5 * fin

# CHECK (not an input): Google Trends search interest by state for the 30 team topics, in 2008-09, 2011-12, 2015-16 and
# Dec 2025-Nov 2026, each state's top four teams. These settings (LR, LAMHI, WR, RW, TOPN, TR, TW) cut the gap from 1.04
# to 0.88 and match the state leader in 38, 37, 25 and 26 of 49 states. Search runs hotter for the season's big story (the
# 73-9 Warriors top 37 states in 2015-16) than fandom does, so the model is left short of it on purpose.
# CHECK 2 (not an input), today's map only: subreddit sizes of the 30 teams (Dec 2026; the Raptors left out, their readers
# are mostly Canadian). Members rarely leave, so they show a following built over years, where Trends shows this season's
# buzz. Today's weights (TW, TM_, TL, TR, TS) were set between the two: correlation with subreddit size 0.69 -> 0.78,
# Trends gap 0.198 -> 0.20.
# CHECK 3 (not an input), season by season: two published county fan maps, read by eye at state level (New York Times
# 2014, Facebook likes; a 2022 map of the most-followed team on Twitter). Both build up over years, so they keep the Lakers
# in teamless regions after bad seasons and don't hand them to each new champion. That led to INERT (inertia), LNEG = 0
# (a losing stretch doesn't shrink a national following) and more weight on legacy: state leaders missed 16 -> 10 of 56 (12 before the Finals spotlight) (more since icons were added: the 2018-21 media-market map backs Lakers in MS/AR/SC where the 2022 Twitter map has Grizzlies/Hornets) (with fan-vote star appeal),
# El Paso back to the Lakers in 2022-23, at a cost on the Trends check (0.876 -> 0.977), which follows the moment.
# CHECK 4 (not an input): conference finals TV audiences 2000-2023 (Sports Media Watch's game-by-game Nielsen figures,
# averaged per series). Each year, does the series whose two teams have more modelled fans draw the bigger rating? 19 of 24
# (17 without the Finals spotlight; log-ratio correlation 0.64). Misses: Spurs series drawing less than modelled (2005,
# 2007), Iverson's 2001 Sixers more, 2003 and a 2009 near-tie. No setting tried improved it without hurting checks 1-3.
# star power: NBA is player-led. Each player's fame is his MVPs (4), Finals MVPs (2) and All-NBA teams (3, 2, 1), every
# season counting half after STARHL seasons; it counts for the team he plays for that season (known from his honours that
# season, or between two honours with the same team), so LeBron's following goes to Miami in 2011 and back in 2015.
AW = json.load(open(os.path.join(site, 'awards.json'), encoding='utf8'))
PTS = {'mvp': 4, 'fmvp': 2, 'alln1': 3, 'alln2': 2, 'alln3': 1}
HON, PTEAM = {}, {}
for k, y, nm, link, fid in AW:
    if k in PTS:
        HON.setdefault(nm, {}); HON[nm][y] = HON[nm].get(y, 0) + AWW * PTS[k]
    if k.startswith('alln') and fid:
        PTEAM.setdefault(nm, {})[y] = fid
# appeal: fans vote in the All-Star starters (from 1975; half the vote since 2017), so a starter is a star the public loves,
# not only one the voters for MVP rate. FAN points a start, up to FAN more by share of the year's top vote count.
ASJ = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'allstar_starters.json'), encoding='utf8'))
for y, rows in ASJ.items():
    y = int(y); top = max([v for _, _, v in rows] + [1])
    for nm, fid, v in rows:
        HON.setdefault(nm, {}); HON[nm][y] = HON[nm].get(y, 0) + FAN * (1 + (v / top if top > 1 else 0.5))
        PTEAM.setdefault(nm, {})[y] = fid
for nm, ys in PTEAM.items():                        # fill gaps between two honours with the same team
    s_ = sorted(ys)
    for a, b in zip(s_, s_[1:]):
        if ys[a] == ys[b]:
            for y in range(a + 1, b): ys[y] = ys[a]
LASTS = max(r['s'] for r in S)
def star(tid, y):
    tot = 0.0
    for nm, ys in PTEAM.items():
        if (ys.get(y) if y < LASTS else ys.get(y, ys.get(y - 1))) == tid:   # season in progress: no honours yet, so last season's team
            tot += sum(p * 0.5 ** ((y - s) / STARHL) for s, p in HON.get(nm, {}).items() if s <= y)
        if ICON:                      # an icon's glory stays with the team he earned it for, fading slowly (Jordan's Bulls), retired or not
            tot += ICON * sum(p * 0.5 ** ((y - s) / ICONHL) for s, p in HON.get(nm, {}).items() if s <= y and ys.get(s) == tid)
    return tot

# spotlight: the NBA Finals put two teams in front of the whole country, and how many watched varies a lot (a 18.7 rating
# for Bulls-Jazz 1998, 6.2 for Spurs-Cavaliers 2007). From ratings.json (Wikipedia's "NBA Finals television ratings",
# Nielsen figures): a finalist gets its series' rating over the median, the runner-up half, fading by half every SPOTHL seasons.
RAT = {int(k): v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'ratings.json'))).items()}
_rs = sorted((v['rating'] or v['viewers'] / 1.6) for v in RAT.values() if v['rating'] or v['viewers'])
RMED = _rs[len(_rs) // 2]

def spot(tid, y):
    tot = 0.0
    for s, v in RAT.items():
        if s > y or tid not in v['teams']: continue
        r = (v['rating'] or (v['viewers'] or 0) / 1.6) / RMED
        tot += r * (1.0 if v['teams'][0] == tid else 0.5) * 0.5 ** ((y - s) / SPOTHL)
    return tot

def teams_of(y):
    out = []
    for r in S:
        if r['s'] != y or r['lg'] != 'NBA': continue
        lat, lon, st = where(r['nm'], y)
        here = (round(lat), round(lon))
        leg = 0.0
        for s in range(1947, y + 1):          # legacy in its current city; seasons elsewhere count 30%
            rr = SX.get((r['id'], s))
            if not rr: continue
            la, lo, _ = where(rr['nm'], s)
            k = 1.0 if (round(la), round(lo)) == here or abs(la - lat) + abs(lo - lon) < 1.5 else 0.3
            leg += k * 0.5 ** ((y - s) / HL) * q_season(rr)
        rec = (RW[0] * q_recent(r) + RW[1] * q_recent(SX.get((r['id'], y - 1))) + RW[2] * q_recent(SX.get((r['id'], y - 2)))) / sum(RW)
        out.append({'id': r['id'], 'n': r['nm'], 'lat': lat, 'lon': lon, 'st': st, 'leg': max(0.3, leg), 'rec': rec, 'star': star(r['id'], y), 'spot': spot(r['id'], y)})
    return out

def views(tid):
    m = WV.get(tid, {}).get('m', {})
    ks = [k for k in sorted(m) if k < datetime.date.today().strftime('%Y%m')][-36:]   # complete months only
    v = sum(m[k] for k in ks) / max(1, len(ks)) * 12
    return v * (RAPTORS if tid == 'TOR' else 1)

def model(teams, today, y, prev=None):
    n = len(teams)
    DM = np.stack([miles(LAT, LON, t['lat'], t['lon']) for t in teams])        # teams x counties
    for t, d in zip(teams, DM):
        t['mkt'] = float((POP / (1 + (d / 40.0) ** 3)).sum())
    z = lambda v: (np.array(v) - np.mean(v)) / (np.std(v) or 1)
    zM, zL, zR = z([math.log(t['mkt']) for t in teams]), z([math.log(t['leg'] + 1) for t in teams]), z([t['rec'] for t in teams])
    zS = z([math.log(1 + t['star']) for t in teams])
    hi = LAMHI + (lam0(y) - GLOB[2])                 # globalization lifts the ceiling too
    if today:
        lv = np.array([math.log(views(t['id'])) for t in teams]); lm = np.array([math.log(t['mkt']) for t in teams])
        zW = z(lv)
        sl = np.polyfit(lm, lv, 1); resid = z(lv - np.polyval(sl, lm))
        lix = (TW * zW + TM_ * zM + TL * zL + TR * zR + TS * zS) / (TW + TM_ + TL + TR + TS)
        lam = np.clip(lam0(y) + 0.08 * resid + TLR * np.maximum(zR, LNEG * zR) + LL * zL + WSN * zS, LAMLO, hi)
    else:
        lix = (WM * zM + WL * zL + WR * zR + WS * zS) / (WM + WL + WR + WS)
        sp = np.array([t['spot'] for t in teams]); lix = lix + WF * sp
        lam = np.clip(lam0(y) + LR * np.maximum(zR, LNEG * zR) + LL * zL + WSN * zS + LF * sp, LAMLO, hi)
    def shares(G):
        w = np.exp(G * lix); return w / w.sum()
    lo, hi = 0.05, 10.0
    for _ in range(60):
        G = (lo + hi) / 2
        if np.sort(shares(G))[::-1][:int(TOPN)].sum() < 0.5: lo = G
        else: hi = G
    if GFIX: G = GFIX                                # a fixed concentration instead: a runaway favourite can take more than its usual share
    size = shares(G)
    if prev:                                          # inertia: fans built up over years don't leave after one bad season
        size = np.array([INERT * prev[0].get(t['id'], size[i]) + (1 - INERT) * size[i] for i, t in enumerate(teams)]); size /= size.sum()
        lam = np.array([INERT * prev[1].get(t['id'], lam[i]) + (1 - INERT) * lam[i] for i, t in enumerate(teams)])
    F = np.zeros((NC, n))
    for i, t in enumerate(teams):
        d = np.maximum(FLOOR, DM[i])
        dl = D * max(1.0, (size[i] / (1 / 30)) ** SB)
        out_st = np.array([s != t['st'] for s in CST])
        near = np.clip((NEAR[1] - d) / (NEAR[1] - NEAR[0]), 0, 1)
        stf = np.where(out_st, OUT + (1 - OUT) * near, 1.0)
        orph = np.ones(NC)                             # a city that lost its team adopts no neighbour, and spurns the team that left
        for (oa, oo, gone, fid, r) in ORPHANS:
            if y >= gone:
                near_o = miles(LAT, LON, oa, oo) < r
                orph = np.where(near_o, ORPHL if t['id'] != fid else 0.0, orph)
                if t['id'] == fid: spurn = near_o
        stf = stf * orph
        lw = stf / (1 + (d / dl) ** K); lw /= (lw * POP).sum()
        d2 = D2 * R2 ** min(1.0, (lam[i] - LAMLO) / (LAMHI - LAMLO))
        nw = 1 / (1 + (d / d2) ** K2); nw /= (nw * POP).sum()
        if any(t['id'] == o[3] and y >= o[2] for o in ORPHANS): nw = np.where(spurn, nw * ORPHN, nw); nw /= (nw * POP).sum()
        F[:, i] = size[i] * (lam[i] * nw + (1 - lam[i]) * lw)
    # transplants
    stmix = np.zeros((51, n))
    for s in range(51):
        rows = STATE_ROWS[s]
        if len(rows): stmix[s] = (F[rows] * POP[rows, None]).sum(0) / max(POP[rows].sum(), 1)
    tst = [t['st'] for t in teams]
    own = np.zeros_like(F)
    for j in range(NC):
        m = np.array([s == CST[j] for s in tst])
        if m.any():
            o = np.where(m, F[j] ** 2, 0); own[j] = o * F[j].sum() / o.sum()
        else:
            own[j] = F[j]
    keep = KEEP * TB[:, None]; ad = (ADOPT * (1 - KEEP) * TB)[:, None]
    F2 = (1 - keep - ad) * F + KEEP * (B @ stmix) + ad * own
    F2 *= size / (F2 * POP[:, None]).sum(0)
    return F2, size, lam, G

def summary(F2):
    sh = F2 / F2.sum(1, keepdims=True)
    order = np.argsort(-sh, 1)
    lead = order[:, 0]; marg = sh[np.arange(NC), lead] - sh[np.arange(NC), order[:, 1]]
    return sh, order, lead, marg

EPI = next(j for j, c in enumerate(US) if c['f'] == '48141')   # El Paso, for the check
CAL = {}                                          # FM_CAL=file: each team's share by state, for checking against search interest
def cal(key, teams, F2):
    if not os.environ.get('FM_CAL'): return
    for k, a in enumerate(ABBR2):
        r = STATE_ROWS[k]
        if not len(r): continue
        v = (F2[r] * POP[r, None]).sum(0); v /= v.sum()
        CAL.setdefault(key, {})[a] = {t['id']: round(float(v[i]), 5) for i, t in enumerate(teams)}
# ---- every season
hist = {'f': [c['f'] for c in US], 'pop': [int(p) for p in POP], 'y': {}}
last = max(r['s'] for r in S)
PREV = None
for y in range(FIRST, last + 1):
    teams = teams_of(y)
    F2, size, lam, G = model(teams, False, y, PREV)
    PREV = ({t['id']: float(size[i]) for i, t in enumerate(teams)}, {t['id']: float(lam[i]) for i, t in enumerate(teams)})
    sh, order, lead, marg = summary(F2)
    if y in (2009, 2012, 2014, 2016, 2022, 2023): cal(str(y), teams, F2)
    if y == 2023 and os.environ.get('FM_CAL'): CAL['ep2023'] = {T_['id']: round(float(F2[EPI, i] / F2[EPI].sum()), 4) for i, T_ in enumerate(teams)}
    n = len(teams)
    led = np.bincount(lead, minlength=n); ledp = np.bincount(lead, weights=POP, minlength=n)
    hist['y'][y] = {'t': [[t['id'], round(float(size[i]) * 100, 2), int(led[i]), int(ledp[i]), round(float(lam[i]) * 100)] for i, t in enumerate(teams)],
                    'l': ''.join(chr(48 + int(i)) + str(min(9, int(m * 20))) for i, m in zip(lead, marg))}
    top = sorted(hist['y'][y]['t'], key=lambda r: -r[1])[:5]
    if y % 5 == 0 or y in (1998, 2012, 2013) or y == last: print(y, 'G', round(G, 2), ', '.join(f'{r[0]} {r[1]}%/{r[2]}' for r in top))

# ---- today, with pageviews
STARHL, RW = TSTARHL, TRW                          # today's map remembers differently
teams = teams_of(last)
F2, size, lam, G = model(teams, True, last)   # today's map has its own weights (pageviews), no inertia
sh, order, lead, marg = summary(F2)
cal('2026', teams, F2)
if CAL: json.dump(CAL, open(os.environ['FM_CAL'], 'w'))
n = len(teams)
led = np.bincount(lead, minlength=n); ledp = np.bincount(lead, weights=POP, minlength=n)
outc = {}
for j, c in enumerate(US):
    outc[c['f']] = [c['pop'], [[int(i), round(float(sh[j, i]) * 100, 1)] for k, i in enumerate(order[j]) if k < 4 or sh[j, i] >= 0.006]]
# popularity index x100, against the average team
pix = np.exp(np.log(size) - np.log(size).mean())
out_t = [[t['id'], TM[t['id']]['nm'], TM[t['id']].get('c1', '#888').lstrip('#'), round(float(pix[i]) * 100), round(float(size[i]) * 100, 2),
          int(led[i]), int(ledp[i]), round(float(lam[i]) * 100), round(views(t['id']) / (RAPTORS if t['id'] == 'TOR' else 1))] for i, t in enumerate(teams)]
meta = {'season': last, 'G': round(G, 2), 'D': D, 'K': K, 'FLOOR': FLOOR, 'SB': SB, 'OUT': OUT, 'NEAR': NEAR, 'D2': D2, 'R2': R2,
        'K2': K2, 'LAM': [LAMLO, LAMHI], 'GLOB': GLOB, 'INERT': INERT, 'STARHL': STARHL, 'WF': WF, 'LF': LF, 'SPOTHL': SPOTHL, 'ICON': ICON, 'ICONHL': ICONHL, 'WS': WS, 'HL': HL, 'KEEP': KEEP, 'ADOPT': ADOPT, 'RAPTORS': RAPTORS, 'TOPN': TOPN, 'births': 2024,
        'views': [k for k in sorted(WV['BOS']['m']) if k < datetime.date.today().strftime('%Y%m')][-36::35]}
json.dump({'teams': out_t, 'c': outc, 'meta': meta}, open(os.path.join(site, 'fanmap.json'), 'w', encoding='utf8'), separators=(',', ':'))
json.dump(hist, open(os.path.join(site, 'fanhist.json'), 'w', encoding='utf8'), separators=(',', ':'))
T['objects'] = {k: T['objects'][k] for k in ('counties', 'states')}
json.dump(T, open(os.path.join(site, 'counties.json'), 'w', encoding='utf8'), separators=(',', ':'))
print('today G', round(G, 2))
print('fan share:', ', '.join(f'{r[1]} {r[4]}%' for r in sorted(out_t, key=lambda r: -r[4])[:12]))
print('counties led:', ', '.join(f'{r[1]} {r[5]}' for r in sorted(out_t, key=lambda r: -r[5])[:12]))
print('national %:', ', '.join(f'{r[1]} {r[7]}' for r in sorted(out_t, key=lambda r: -r[7])[:8]))
