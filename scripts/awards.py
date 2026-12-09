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
    print('awards:', dict(stats))
    return out
