"""Draft picks from Wikipedia's yearly BAA / NBA draft articles (CC BY-SA), raw/wiki_drafts.json.

Each pick: [draft year, round, overall pick, player, player's article, position, franchise id, school or club, marks,
extra draft ('' regular; 'hardship' 1971, 'supplementary' 1975, 'dispersal' 1976 ABA dispersal draft)]
Marks, read from each article's own key (symbols and cell colours): H Hall of Fame, A All-Star,
N All-NBA, R Rookie of the Year, D never played an NBA game. Territorial picks have round 'T' and no number.
"""
import json
import os
import re
from collections import Counter

from franchises import DEFUNCT, FRANCHISES

ROUND_WORDS = {'first': 1, 'second': 2, 'third': 3, 'fourth': 4, 'fifth': 5, 'sixth': 6, 'seventh': 7, 'eighth': 8,
               'ninth': 9, 'tenth': 10, 'eleventh': 11, 'twelfth': 12, 'thirteenth': 13, 'fourteenth': 14,
               'fifteenth': 15, 'sixteenth': 16, 'seventeenth': 17, 'eighteenth': 18, 'nineteenth': 19, 'twentieth': 20,
               'territorial': 'T'}
EXTRA_NAMES = {  # names used in draft articles that differ from the franchise list
    'Fort Wayne Zollner Pistons': 'DET', 'Tri-Cities Blackhawks': 'ATL', 'New Orleans Hornets': 'NOP',
    'Charlotte Bobcats': 'CHA', 'Seattle SuperSonics': 'OKC', 'Washington Bullets': 'WAS',
    'Kansas City-Omaha Kings': 'SAC', 'Cincinnati Royals': 'SAC', 'New York Nets': 'BKN',
    'New Orleans/Oklahoma City Hornets': 'NOP', 'Philadelphia Warriors': 'GSW', 'San Diego Clippers': 'LAC',
}


SYMBOLS = {'{{double dagger}}': '‡', '{{dagger}}': '†', '{{dagger|alt=Dagger}}': '†', '{{double-dagger}}': '‡'}
DEFAULT_SYM = {'^': 'H', '*': 'AN', '+': 'A', 'x': 'N', '~': 'R', '#': 'D'}
DEFAULT_COL = {'ffff99': 'H', 'fbceb1': 'AN', 'ffcc00': 'A', 'ccffcc': 'N', 'c0c0c0': 'D', 'ccccff': 'R'}


def flags_of(meaning):
    m = meaning.lower()
    f = ''
    if 'hall of fame' in m:
        f += 'H'
    if 'all-star' in m:
        f += 'A'
    if 'all-nba' in m:
        f += 'N'
    if 'rookie of the year' in m:
        f += 'R'
    if 'never' in m or 'did not play' in m or 'not appeared' in m:
        f += 'D'
    return f


def legend(text):
    """This article's own key: symbol -> flags and background colour -> flags."""
    sym, col = dict(DEFAULT_SYM), dict(DEFAULT_COL)
    for t, s in SYMBOLS.items():
        text = text.replace(t, s)
    for m in re.finditer(r'(?:background(?:-color)?\s*:\s*|bgcolor\s*=\s*"?)#?([0-9A-Fa-f]{6})[^|\n]*\|\s*([^|\n]*?)\s*\n?\|\|?\s*Denotes(.*?)(?=\n\s*\||\n\|\}|$)', text, flags=re.S):
        f = flags_of(m.group(3))
        if not f:
            continue
        col[m.group(1).lower()] = f
        s = re.sub(r'</?sup>', '', m.group(2)).strip()
        if s:
            sym[s] = f
    return sym, col


def team_names():
    m = {}
    for fid, v in FRANCHISES.items():
        for a, b, n in v[3]:
            m[n] = fid
    for fid, v in DEFUNCT.items():
        for a, b, n in v[2]:
            m.setdefault(n, fid)
    m.update(EXTRA_NAMES)
    return {k.replace('–', '-'): v for k, v in m.items()}


def protect(s):
    """Hide the pipes inside links and templates so a row can be split on its own pipes."""
    out, depth = [], 0
    i = 0
    while i < len(s):
        two = s[i:i + 2]
        if two in ('[[', '{{'):
            depth += 1
            out.append(two)
            i += 2
            continue
        if two in (']]', '}}') and depth:
            depth -= 1
            out.append(two)
            i += 2
            continue
        out.append('\x01' if s[i] == '|' and depth else s[i])
        i += 1
    return ''.join(out)


def cells_of(row):
    row = protect(row)
    parts = []
    for line in row.split('\n'):
        line = line.strip()
        if not line.startswith('|') and not line.startswith('!'):
            if parts:
                parts[-1] += ' ' + line
            continue
        sep = '!!' if line.startswith('!') else '||'
        for c in line[1:].split(sep):
            parts.append(c)
    out = []
    for c in parts:
        attrs, val = ('', c)
        if '|' in c:                       # attributes | value
            attrs, val = c.rsplit('|', 1)
        out.append((attrs.replace('\x01', '|'), val.replace('\x01', '|').strip()))
    return out


def plain(s):
    s = re.sub(r'<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->', '', s, flags=re.S)
    s = re.sub(r'\{\{(?:Cref|ref label|refn|efn|small)[^{}]*\}\}', '', s, flags=re.I)
    s = re.sub(r'\{\{(?:tooltip|abbr)\|([^|}]*)[^}]*\}\}', r'\1', s, flags=re.I)
    s = re.sub(r'\[\[[^|\]]*\|([^\]]*)\]\]', r'\1', s)
    s = re.sub(r'\[\[([^\]]*)\]\]', r'\1', s)
    s = re.sub(r'\{\{[^{}]*\}\}', '', s)
    s = re.sub(r'<[^>]+>', '', s)
    return s.replace("'''", '').replace("''", '').strip()


def player(s):
    def marks_after(end):
        rest = s[end:]
        for t, sy in SYMBOLS.items():
            rest = rest.replace(t, sy)
        rest = re.sub(r'\{\{[^{}]*\}\}|<ref.*?</ref>|<ref[^>]*/>', '', rest, flags=re.S)
        rest = re.sub(r'</?sup>', '', rest).split('<br')[0]
        return ''.join(sorted(set(re.findall(r'[\^*+~#x†‡§¶]', rest[:8]))))
    sn = re.search(r'\{\{sortname\|([^|}]*)\|([^|}]*)(?:\|([^|}=]*)(?=[|}]))?[^}]*\}\}', s, flags=re.I)
    if sn:
        first, last = plain(sn.group(1)), plain(sn.group(2))
        nm = f'{first} {last}'.strip()
        dab = re.search(r'dab=([^|}]*)', sn.group(0))
        link = sn.group(3).strip() if sn.group(3) else (f'{nm} ({dab.group(1)})' if dab else nm)
        return nm, link, marks_after(sn.end())
    lk = re.search(r'\[\[([^|\]]+)(?:\|([^\]]+))?\]\]', s)
    if lk:
        return plain(lk.group(2) or lk.group(1)), lk.group(1).strip(), marks_after(lk.end())
    m = re.match(r"\s*([^\^*+~#<{]+)", plain(s))
    nm = m.group(1).strip() if m else ''
    return nm, '', marks_after(len(s) - len(s.lstrip()) + len(nm)) if nm else ''


def parse_article(year, text, names, stats):
    picks = []
    sym, colmap = legend(text)
    heads = [(m.start(), m.group(1).strip().lower()) for m in re.finditer(r'\n==+ *([^=\n]+?) *==+', text)]
    for tm in re.finditer(r'\n\{\|.*?\n\|\}', text, flags=re.S):
        tbl = tm.group(0)
        sec = ([h for pos, h in heads if pos < tm.start()] or [''])[-1]
        kind = next((k for k in ('hardship', 'supplementary', 'dispersal') if k in sec), '')
        rows = re.split(r'\n\|-[^\n]*', tbl)
        hrow = next((r for r in rows if len(cells_of('\n'.join(x for x in r.split('\n') if x.startswith('!')))) >= 3), '')
        head = [plain(v).lower() for a, v in cells_of('\n'.join(l for l in hrow.split('\n') if l.startswith('!')))]
        col = {}
        for i, h in enumerate(head):
            for key, pat in (('rd', r'^(rnd|round|rd)'), ('pk', r'^(pick|overall|no\.?$|#)'), ('pl', r'^player'),
                             ('pos', r'^pos'), ('tm', r'^(team|nba team|drafted by)'), ('sc', r'(school|college|club)')):
                if key not in col and re.search(pat, h):
                    col[key] = i
        if not {'pl', 'tm'} <= col.keys() or ('pk' not in col and 'rd' not in col):
            continue
        for row in rows:
            if row is hrow or not re.search(r'\{\{sortname|\[\[', row):
                continue
            cs = cells_of(row.split('\n', 1)[1] if row.startswith('{|') else row)
            if len(cs) < len(head) - 1 or len(cs) <= max(col.values()):
                continue
            get = lambda k: cs[col[k]] if k in col else ('', '')
            nm, link, raw_marks = player(get('pl')[1])
            if not nm:
                continue
            flags = ''.join(sym.get(m, '') for m in raw_marks)
            bg = re.search(r'(?:bgcolor|background(?:-color)?)\s*[:=]\s*"?#?([0-9a-fA-F]{6})', ' '.join(a for a, _ in cs))
            if bg:
                flags += colmap.get(bg.group(1).lower(), '')
            marks = ''.join(sorted(set(flags)))
            rd_txt, pk_txt = plain(get('rd')[1]), plain(get('pk')[1])
            rd = int(rd_txt) if rd_txt.isdigit() else ('T' if rd_txt.upper().startswith('T') else None)
            pk = int(pk_txt) if pk_txt.isdigit() else None
            if pk_txt.upper().startswith('T'):
                rd = 'T'
            tm_cell = get('tm')[1]
            tm_cell = re.split(r'<small|<ref|<br|\{\{(?:refn|efn|#tag|ref label|cref|small|nowrap\|\()|\(', tm_cell, flags=re.I)[0]
            lk = re.search(r'\[\[([^|\]]+)', tm_cell)
            tname = (lk.group(1) if lk else plain(tm_cell)).strip().replace('–', '-')
            tname = re.sub(r'^\d{4}-\d{2,4} (.*) season$', lambda m: m.group(1), tname)
            tname = re.sub(r'#.*$', '', tname).strip()
            fid = names.get(tname) or names.get(re.sub(r'\s*\(.*\)$', '', tname)) if not tname.startswith('Baltimore Bullets (19') else ('BLB' if '(194' in tname else 'WAS')
            if not fid:
                stats['unknown team: ' + tname] += 1
                continue
            sc = plain(re.sub(r'\{\{small\|.*?\}\}', '', get('sc')[1]))
            picks.append([year, rd, pk, nm, '' if link == nm else link, plain(get('pos')[1]), fid, sc, marks, kind])
    # round numbers missing: count from pick order (round restarts when the pick number drops)
    if picks and all(p[1] is None for p in picks if not p[9]):
        r, last = 1, 0
        for p in picks:
            if p[2] is not None and p[2] < last:
                r += 1
            p[1] = r
            last = p[2] or last
    return picks


def load_drafts(raw):
    path = os.path.join(raw, 'wiki_drafts.json')
    if not os.path.exists(path):
        print('no raw/wiki_drafts.json: draft left out')
        return []
    pages = json.load(open(path, encoding='utf8'))['pages']
    names, stats, out = team_names(), Counter(), []
    for title, text in sorted(pages.items()):
        year = int(title[:4])
        picks = parse_article(year, text, names, stats)
        seen = set()
        for p in picks:   # a pick listed twice (e.g. in a summary table) is kept once
            k = (p[1], p[2], p[3], p[9])
            if k not in seen:
                seen.add(k)
                out.append(p)
        stats['picks'] += len(seen)
        if not picks:
            stats['no picks parsed: ' + title] += 1
    print('draft:', {k: v for k, v in stats.items() if not k.startswith('unknown')},
          sorted((k, v) for k, v in stats.items() if k.startswith('unknown'))[:20])
    return out
