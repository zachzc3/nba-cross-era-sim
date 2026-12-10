"""NBA Finals TV audiences (US, Nielsen figures as listed on Wikipedia's "NBA Finals television ratings", CC BY-SA).

python -I scripts/ratings.py raw/wiki_ratings.json .  ->  ratings.json
{year: {net, teams:[franchise ids, winner first], games, rating, share, viewers (M, series average), g:[viewers per game]}}
"""
import json, re, sys

def team_ids(site):
    names = {}                                   # name -> [(first, last, id)]: the same name can belong to two franchises
    for t in json.load(open(site + '/teams.json', encoding='utf8')):
        for n in t.get('names', []):
            names.setdefault(n[-1].lower(), []).append((n[0], n[1], t['id']))
        names.setdefault(t['nm'].lower(), []).append((0, 9999, t['id']))
    return names

def tid(names, k, y):
    for a, b, i in names.get(k, []):
        if a <= y <= b: return i
    return (names.get(k) or [(0, 0, '')])[0][2]

def cell(c):
    c = c.split('|', 1)[-1].replace("'''", '')                # drop the cell's style and bold
    r = re.match(r'\s*(\d+(?:\.\d+)?)(?:\s*/\s*(\d+))?', c)
    v = re.search(r'(\d+(?:\.\d+)?)\s*M(?:illion)?\s*(?:<br\s*/?>)?\s*[Vv]iewers', c)
    return (float(r.group(1)) if r else None, int(r.group(2)) if r and r.group(2) else None, float(v.group(1)) if v else None)


def parse(text, names):
    i = text.find('! width="30" | Year'); body = text[i: text.find('\n|}', i)]
    out = {}
    for row in body.split('\n|-')[1:]:
        y = re.search(r'\[\[(\d{4}) NBA Finals', row)
        if not y: continue
        y = int(y.group(1))
        lines = [l for l in row.split('\n')[1:] if l.strip()]   # the first line is the row's own style
        net = re.sub(r'\[\[[^|\]]*\|([^\]]*)\]\]', r'\1', lines[1].lstrip('|')).replace('[[', '').replace(']]', '').strip()
        res = lines[2]
        teams, wins = [], []
        for m in re.finditer(r'\[\[(?:\d{4}[–-]\d{2,4} )?([^|\]]+?)(?: season)?(?:\|[^\]]*?)?\s*(\d)?\]\]\s*(\d)?', res):
            k = m.group(1).strip().lower(); w = m.group(2) or m.group(3)
            if w is None: continue
            if k in names: teams.append(tid(names, k, y)); wins.append(int(w))
        rest = re.sub(r'<ref[^>]*/>|<ref.*?</ref>', '', '\n'.join(lines[3:]), flags=re.S)
        cells = [cell(c) for c in re.split(r'(?:^|\n)[!|]', rest)[1:]]
        if not cells or len(teams) != 2: continue
        avg, games = cells[0], [c[2] for c in cells[1:] if c[2]]
        if wins[1] > wins[0]: teams.reverse()
        out[y] = dict(net=net, teams=teams, games=sum(wins), rating=avg[0], share=avg[1], viewers=avg[2], g=games)
    return out

if __name__ == '__main__':
    raw, site = sys.argv[1], sys.argv[2]
    R = parse(json.load(open(raw, encoding='utf8'))['NBA Finals television ratings'], team_ids(site))
    json.dump(R, open(site + '/ratings.json', 'w', encoding='utf8'), separators=(',', ':'))
    for y in sorted(R): print(y, R[y]['net'], R[y]['teams'], R[y]['rating'], R[y]['viewers'], len(R[y]['g']))
