"""Season awards from Wikipedia's award articles (CC BY-SA), raw/wiki_awards.json.

Each winner: [award key, season (end year: 1956 = 1955-56), winner, winner's article ('' if same as name), franchise id or '']
"""
import json
import os
import re
from collections import Counter

from draft import cells_of, plain, player, team_names

# article -> [(award key, section-heading word that picks its table, or '')]
AWARDS = {
    'NBA Most Valuable Player Award': [('mvp', '')],
    'Bill Russell NBA Finals Most Valuable Player Award': [('fmvp', '')],
    'NBA Rookie of the Year Award': [('roy', '')],
    'NBA Defensive Player of the Year Award': [('dpoy', '')],
    'NBA Sixth Man of the Year Award': [('6moy', '')],
    'NBA Most Improved Player Award': [('mip', '')],
    'NBA Clutch Player of the Year Award': [('clutch', '')],
    'NBA Coach of the Year Award': [('coy', '')],
    'NBA Executive of the Year Award': [('eoy', '')],
    'Larry Bird Trophy': [('ecfmvp', 'eastern'), ('wcfmvp', 'western')],
    'NBA All-Star Game Kobe Bryant Most Valuable Player Award': [('asmvp', '')],
    'Twyman–Stokes Teammate of the Year Award': [('team', '')],
    'J. Walter Kennedy Citizenship Award': [('cit', '')],
    'ABA Most Valuable Player Award': [('abamvp', '')],
    'ABA Rookie of the Year Award': [('abaroy', 'rookie of the year'), ('abaasmvp', 'all-star game mvp'), ('abaeoy', 'executive of the year')],
    'ABA Playoffs Most Valuable Player Award': [('abapmvp', '')],
    'ABA Coach of the Year Award': [('abacoy', '')],
}
# awards named for the calendar year of the event rather than the season
EVENT_YEAR = {'fmvp', 'ecfmvp', 'wcfmvp', 'asmvp', 'abapmvp', 'abaasmvp'}


def season_of(cell, key):
    c = re.sub(r'<ref.*?</ref>|<ref[^>]*/>', '', cell, flags=re.S)
    m = re.search(r'\{\{\s*(?:nbay|abay|baay)\s*\|\s*(\d{4})', c, flags=re.I)
    if m:
        return int(m.group(1)) + 1
    m = re.search(r'(\d{4})\s*[–-]\s*(\d{2,4})', plain(c))
    if m:
        a, b = int(m.group(1)), m.group(2)
        return int(str(a)[:4 - len(b)] + b) if len(b) < 4 else int(b)
    m = re.search(r'(\d{4})', c)
    if m:
        y = int(m.group(1))
        return y if key in EVENT_YEAR else y + 1
    return None


def parse(text, key, section, names, stats):
    heads = [(m.start(), m.group(1).strip().lower()) for m in re.finditer(r'\n==+ *([^=\n]+?) *==+', text)]
    out = []
    for tm in re.finditer(r'\n\{\|.*?\n\|\}', text, flags=re.S):
        tbl = tm.group(0)
        sec = ([h for pos, h in heads if pos < tm.start()] or [''])[-1]
        if (section and section not in sec) or 'unofficial' in sec:
            continue
        rows = re.split(r'\n\|-[^\n]*', tbl)
        hrow = next((r for r in rows if len(cells_of('\n'.join(x for x in r.split('\n') if x.startswith('!')))) >= 3), '')
        head = [plain(v).lower() for a, v in cells_of('\n'.join(ln for ln in hrow.split('\n') if ln.startswith('!')))]
        col = {}
        for i, h in enumerate(head):
            for k, pat in (('yr', r'^(season|year|all-star game|game)'), ('who', r'^(player|coach|executive|recipient|winner|name)'), ('tm', r'^team')):
                if k not in col and re.search(pat, h):
                    col[k] = i
        if not {'yr', 'who'} <= col.keys():
            continue
        last = None
        for row in rows:
            if row is hrow or not re.search(r'\{\{sortname|\[\[', row):
                continue
            cs = cells_of(row.split('\n', 1)[1] if row.startswith('{|') else row)
            if not cs:
                continue
            yr = season_of(cs[0][1], key) if col['yr'] == 0 else None
            shift = 0
            if yr is None and last and len(cs) == len(head) - 1:   # co-winner row under a shared season cell
                yr, shift = last, 1
            if yr is None or len(cs) <= col['who'] - shift:
                continue
            last = yr
            nm, link, _ = player(cs[col['who'] - shift][1])
            nm = re.sub(r'\s*\(\d+\)$', '', nm).strip()
            if not nm or re.search(r'lockout|pandemic', link + nm, flags=re.I) or re.match(r'^\d', nm) or nm.lower() in ('not awarded', 'none'):
                continue
            fid = ''
            if 'tm' in col and col['tm'] - shift < len(cs):
                tc = re.split(r'<small|<ref|<br|\{\{(?:refn|efn|small)|\(', cs[col['tm'] - shift][1], flags=re.I)[0]
                for lk in re.findall(r'\[\[([^|\]]+)', tc) or [plain(tc)]:
                    t = re.sub(r'^\d{4}[–-]\d{2,4} (.*) season$', lambda m: m.group(1), lk.strip()).replace('–', '-')
                    t = re.sub(r'#.*$', '', t).strip()
                    fid = names.get(t) or names.get(re.sub(r'\s*\(.*\)$', '', t)) or ''
                    if t.startswith('Baltimore Bullets (19'):
                        fid = 'BLB' if '(194' in t else 'WAS'
                    if fid:
                        break
                if not fid:
                    stats['unknown team: ' + plain(tc)[:40]] += 1
            out.append([key, yr, nm, '' if link == nm else link, fid])
    return out


def load_awards(raw):
    path = os.path.join(raw, 'wiki_awards.json')
    if not os.path.exists(path):
        print('no raw/wiki_awards.json: awards left out')
        return []
    pages = json.load(open(path, encoding='utf8'))['pages']
    names, stats, out = team_names(), Counter(), []
    names.update({'Anaheim Amigos': 'ANA', 'Kentucky Colonels': 'KEN', 'Indiana Pacers': 'IND', 'Denver Rockets': 'DEN',
                  'New York Nets': 'BKN', 'New Jersey Americans': 'BKN', 'San Antonio Spurs': 'SAS', 'Dallas Chaparrals': 'SAS'})
    for title, specs in AWARDS.items():
        if title not in pages:
            stats['missing article: ' + title] += 1
            continue
        for key, section in specs:
            got = parse(pages[title], key, section, names, stats)
            seen, keep = set(), []
            for g in got:
                if (g[1], g[2]) not in seen:
                    seen.add((g[1], g[2]))
                    keep.append(g)
            stats[key] = len(keep)
            out += keep
    if 'All-NBA Team' in pages:
        got = parse_all_nba(pages['All-NBA Team'], names, stats)
        stats['all-nba'] = len(got)
        out += got
    if 'NBA All-Defensive Team' in pages:
        got = parse_all_nba(pages['NBA All-Defensive Team'], names, stats, 'alld')
        stats['all-defensive'] = len(got)
        out += got
    if 'ABA Rookie of the Year Award' in pages:
        got = parse_aba_defense(pages['ABA Rookie of the Year Award'])
        stats['aba all-defensive'] = len(got)
        out += got
    if 'ABA Rookie of the Year Award' in pages:
        got = parse_all_aba(pages['ABA Rookie of the Year Award'], names, stats)
        stats['all-aba'] = len(got)
        out += got
    print('awards:', dict(stats))
    return out


POSITIONS = {'forward', 'center', 'guard', 'forwards', 'guards', 'centers'}


def team_id(cell, names):
    tc = re.split(r'<small|<ref|<br|\{\{(?:refn|efn|small)', cell, flags=re.I)[0]
    for t in re.findall(r'\[\[([^|\]]+)', tc) or [plain(tc)]:
        t = re.sub(r'\s*\(\d+\)\s*$', '', t.strip()).replace('–', '-')
        t = re.sub(r'#.*$', '', t).strip()
        if t.startswith('Baltimore Bullets (19'):
            return 'BLB' if '(194' in t else 'WAS'
        fid = names.get(t) or names.get(re.sub(r'\s*\(.*\)$', '', t))
        if fid:
            return fid
    return ''


def parse_all_nba(text, names, stats, prefix='alln'):
    """All-NBA Team article: per season, rows of [position] (player, team) x 2 or 3; season and position cells span rows."""
    out = []
    for tm in re.finditer(r'\n\{\|.*?\n\|\}', text, flags=re.S):
        tbl = tm.group(0)
        if 'First team' not in tbl and 'First Team' not in tbl:
            continue
        season = None
        for row in re.split(r'\n\|-[^\n]*', tbl):
            if row.lstrip().startswith('!') or not re.search(r'\[\[', row):
                continue
            cs = cells_of(row.split('\n', 1)[1] if row.startswith('{|') else row)
            rest = []
            for attrs, val in cs:
                if re.search(r'\{\{\s*nbay', val, flags=re.I):
                    season = season_of(val, 'alln')
                elif plain(val).strip().lower() in POSITIONS:
                    continue
                else:
                    rest.append(val)
            if season is None:
                continue
            for k in range(0, len(rest) - 1, 2):
                nm, link, _ = player(rest[k])
                nm = re.sub(r'\s*\(\d+\)$', '', nm).strip()
                if not nm:
                    continue
                fid = team_id(rest[k + 1], names)
                if not fid:
                    stats['all-nba unknown team: ' + plain(rest[k + 1])[:40]] += 1
                out.append([f'{prefix}{k // 2 + 1}', season, nm, '' if link == nm else link, fid])
    return out


def parse_all_aba(text, names, stats):
    """ABA awards article, All-ABA Team section: per season one row of ten 'Player, Team' cells (first team, then second)."""
    i = text.find('All-ABA Team')
    m = re.search(r'\n\{\|.*?\n\|\}', text[i:], flags=re.S) if i >= 0 else None
    out = []
    while m and 'First Team' not in m.group(0):
        i += m.end()
        m = re.search(r'\n\{\|.*?\n\|\}', text[i:], flags=re.S)
    if not m:
        return out
    for row in re.split(r'\n\|-[^\n]*', m.group(0)):
        cs = cells_of(row)
        if not cs or not re.search(r'\{\{\s*abay', cs[0][1], flags=re.I):
            continue
        season = season_of(cs[0][1], 'alla')
        for j, (attrs, val) in enumerate(cs[1:11]):
            nm_part, _, tm_part = plain(val).rpartition(',')
            nm, link, _ = player(val)
            nm = re.sub(r'\s*\(\d+\)$', '', nm if '[[' in val else nm_part).strip()
            fid = names.get(re.sub(r'\s*\((?:\d+|tie)\)\s*$', '', tm_part).strip(), '')
            if not fid:
                stats['all-aba unknown team: ' + tm_part.strip()] += 1
            out.append([f'alla{j // 5 + 1}', season, nm, '' if link == nm or '[[' not in val else link, fid])
    return out


def parse_aba_defense(text):
    """ABA awards article, All-Defensive Team section: one row per season of six names, teams not given."""
    m = re.search(r'\n==+ *All-Defensive Team *==+', text)
    t = re.search(r'\n\{\|.*?\n\|\}', text[m.end():], flags=re.S) if m else None
    out = []
    for row in re.split(r'\n\|-[^\n]*', t.group(0) if t else ''):
        cs = cells_of(row)
        if not cs or not re.search(r'\{\{\s*abay', cs[0][1], flags=re.I):
            continue
        season = season_of(cs[0][1], 'alldaba')
        for attrs, val in cs[1:]:
            if 'not selected' in val:
                continue
            nm, link, _ = player(val)
            nm = re.sub(r'\s*\(\d+\)\s*$', '', nm.replace('*', '')).strip()
            if re.search(r'[A-Za-z]', nm):
                out.append(['abaalld', season, nm, '' if link == nm or '[[' not in val else link, ''])
    return out


