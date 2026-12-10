"""Monthly English Wikipedia pageviews of each NBA team article (e.g. "Boston Celtics"),
a measure of national interest for build_fanmap.py. Wikimedia's pageviews API (CC0 data), human readers only ("user"),
one request at a time.
Usage: python fetch_wiki_views.py <titles.json> <out.json> [first YYYYMM] [last YYYYMM]
titles.json: {team id: article title}. Writes {team id: {"title": ..., "m": {YYYYMM: views}}}; titles that fail are listed.
"""
import json, sys, time, urllib.error, urllib.parse, urllib.request

tp, outp = sys.argv[1:3]
a = sys.argv[3] if len(sys.argv) > 3 else '201601'
b = sys.argv[4] if len(sys.argv) > 4 else '202512'
UA = 'sports-history-site-builder/1.0 (one request at a time)'
T = json.load(open(tp, encoding='utf8'))
try: out = json.load(open(outp, encoding='utf8'))
except Exception: out = {}
fail = []
for tid, title in T.items():
    if tid in out: continue
    u = ('https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/'
         + urllib.parse.quote(title.replace(' ', '_'), safe='') + f'/monthly/{a}0100/{b}3100')
    for attempt in range(3):                     # on 429 (too many requests), wait as asked (Retry-After) and try again
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=30))
            out[tid] = {'title': title, 'm': {it['timestamp'][:6]: it['views'] for it in d.get('items', [])}}; break
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2: time.sleep(int(e.headers.get('Retry-After') or 60)); continue
            fail.append(f'{title}: {e}'); break
        except Exception as e:
            fail.append(f'{title}: {e}'); break
    json.dump(out, open(outp, 'w', encoding='utf8'), separators=(',', ':'))
    time.sleep(4)
print(len(out), 'articles;', len(fail), 'failed'); print('\n'.join(fail))
