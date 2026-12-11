"""Fetch Sports Media Watch's NBA ratings posts and history pages through the site's public WordPress API, one request
at a time.

python -I scripts/fetch_smw.py posts       # every post tagged "NBA Ratings" -> raw/smw/posts.jsonl (skips ones fetched)
python -I scripts/fetch_smw.py pages       # the Finals, conference finals, All-Star, Christmas and ABC history pages

posts.jsonl rows: {id, date, link, title, text}. Pages are saved as raw/smw/pages/<slug>.html. The site's figures are
published on the TV ratings tab credited and linked to each article (see README); raw/smw is not committed.
"""
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'raw', 'smw')
UA = 'sports-history-site-builder/1.0'
API = 'https://www.sportsmediawatch.com/wp-json/wp/v2/'
TAG = 141            # "NBA Ratings"
PAGES = ['nba-finals-ratings-viewership-history', 'nba-conference-finals-ratings-eastern-western',
         'nba-all-star-ratings-viewership-history', 'nba-christmas-ratings-viewership-chart',
         'nba-ratings-on-abc-2002-present']


def get(path, **q):
    url = API + path + '?' + urllib.parse.urlencode(q)
    for attempt in range(6):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60)
            return json.loads(r.read()), int(r.headers.get('X-WP-TotalPages', '1'))
        except urllib.error.HTTPError as e:
            if e.code == 400:                      # past the last page
                return [], 0
            print('retry', e, file=sys.stderr)
        except Exception as e:
            print('retry', e, file=sys.stderr)
        time.sleep(5 * (attempt + 1))
    raise SystemExit('API kept failing')


def text_of(h):
    h = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', h, flags=re.S)
    h = re.sub(r'</(p|li|h\d|tr)>', '\n', h)
    h = re.sub(r'</t[dh]>', ' | ', h)
    h = re.sub(r'<[^>]+>', ' ', h)
    return re.sub(r'[ \t]+', ' ', html.unescape(h)).strip()


def posts():
    os.makedirs(OUT, exist_ok=True)
    op = os.path.join(OUT, 'posts.jsonl')
    have = set()
    if os.path.exists(op):
        have = {json.loads(l)['id'] for l in open(op, encoding='utf8')}
    n, page = 0, 1
    with open(op, 'a', encoding='utf8') as f:
        while True:
            ps, pages = get('posts', tags=TAG, per_page=100, page=page, _fields='id,date,link,title,content')
            new = 0
            for p in ps:
                if p['id'] in have:
                    continue
                f.write(json.dumps({'id': p['id'], 'date': p['date'], 'link': p['link'],
                                    'title': html.unescape(p['title']['rendered']),
                                    'text': text_of(p['content']['rendered'])}, ensure_ascii=False) + '\n')
                n += 1
                new += 1
            print('page', page, 'of', pages, file=sys.stderr)
            if page >= pages or not ps or (have and not new):   # newest first: stop once a page is all known
                break
            page += 1
            time.sleep(3)
    print('new posts', n, file=sys.stderr)


def pages():
    od = os.path.join(OUT, 'pages')
    os.makedirs(od, exist_ok=True)
    for s in PAGES:
        ps, _ = get('pages', slug=s, _fields='id,link,title,modified,content')
        if not ps:
            print('missing', s, file=sys.stderr)
            continue
        p = ps[0]
        json.dump({'link': p['link'], 'title': html.unescape(p['title']['rendered']), 'modified': p['modified'],
                   'html': p['content']['rendered']}, open(os.path.join(od, s + '.json'), 'w', encoding='utf8'),
                  ensure_ascii=False)
        print(s, file=sys.stderr)
        time.sleep(3)


if __name__ == '__main__':
    {'posts': posts, 'pages': pages}[sys.argv[1]]()
