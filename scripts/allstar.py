"""Fan-voted All-Star starters from Wikipedia's yearly "YYYY NBA All-Star Game" articles (CC BY-SA).

Starters have been chosen by fan vote since 1975 (since 2017 fans are half the vote, with players and media). Returns
{season: [(player, franchise id, votes or 0)]}, season = the year the game is played in.
"""
import json, re

def team_ids(site):
    names = {}
    for t in json.load(open(site + '/teams.json', encoding='utf8')):
        for n in t.get('names', []) + [t['nm']]:
            names[(n if isinstance(n, str) else n[-1]).lower()] = t['id']
    return names

LINK = re.compile(r'\[\[([^\]|#]+)(?:\|([^\]]*))?\]\]')

def parse(text, names):
    out = []
    for tbl in re.findall(r'\{\|.*?\n\|\}', text, re.S):
        i = re.search(r'colspan="?\d"?\s*\|\s*\'*Starters', tbl)
        if not i: continue
        j = re.search(r'colspan="?\d"?\s*\|\s*\'*Reserves', tbl[i.end():])
        part = tbl[i.end(): i.end() + j.start() if j else len(tbl)]
        for row in part.split('\n|-')[1:]:
            links = LINK.findall(row)
            if len(links) < 2: continue
            player = links[0][0].strip()
            fid = ''
            for l, _ in links[1:]:
                k = re.sub(r'^\d{4}[–-]\d{2,4}\s+', '', l).replace(' season', '').strip().lower()
                if k in names: fid = names[k]; break
            if not fid: continue
            v = [int(x.replace(',', '')) for x in re.findall(r'(?<![\d,])(\d{1,3}(?:,\d{3})+)(?![\d,])', row)]
            out.append((player, fid, max(v) if v else 0))
    return out

def load_allstar(raw_path, site):
    P = json.load(open(raw_path, encoding='utf8'))['pages']
    names = team_ids(site)
    return {int(t[:4]): parse(x, names) for t, x in P.items()}

if __name__ == '__main__':
    import sys
    A = load_allstar(sys.argv[1], sys.argv[2])
    for y in sorted(A): print(y, len(A[y]), sum(1 for r in A[y] if r[2]), ' '.join(f'{r[0].split()[-1]}/{r[1]}' for r in A[y][:10]))
