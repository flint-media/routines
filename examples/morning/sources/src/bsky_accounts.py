import argparse
import collections as C
import datetime as dt
import json
import time
import urllib.parse
from pathlib import Path

from bsky import call
from ref import MAINSTREAM, IGNORED, kind, norm


# Comme le collecteur : les liens du texte (facets) et celui de la carte.
def post_links(post):
    e = post.get('embed') or {}
    card = (e.get('external') or {}).get('uri') or ((e.get('media') or {}).get('external') or {}).get('uri')
    facets = [f['uri'] for facet in post['record'].get('facets') or [] for f in facet.get('features', []) if f.get('uri')]
    return list(dict.fromkeys(facets + [card] if card else facets))


def account_links(account, limit, pause=3, since=''):
    cursor, n = None, 0
    while n < limit:
        r = call('app.bsky.feed.getAuthorFeed', actor=account, limit=100, filter='posts_no_replies', **({'cursor': cursor} if cursor else {}))
        own = [f['post'] for f in r.get('feed', []) if f['post']['author']['handle'] == account]
        for post in own:
            if post['record'].get('createdAt', '') < since:
                continue
            n += 1
            for u in post_links(post):
                yield {'url': u, 'text': post['record'].get('text', '')[:80], 'page': account}
        cursor = r.get('cursor')
        # Un message épinglé, ancien, ouvre souvent la première page : seul le dernier dit qu'on a dépassé since.
        if not cursor or not r.get('feed') or (own and own[-1]['record'].get('createdAt', '') < since):
            return
        time.sleep(pause)


def main():
    p = argparse.ArgumentParser(description="L'activité et les domaines des 60 dernières publications de comptes Bluesky.")
    p.add_argument('accounts', nargs='+')
    p.add_argument('--links', type=int, metavar='N', help='les liens des N dernières publications, en JSONL pour wake.py --links')
    p.add_argument('--since', default='', help='avec --links, seulement les publications depuis cette date (AAAA-MM-JJ)')
    a = p.parse_args()
    if a.links:
        for account in a.accounts:
            for link in account_links(account, a.links, since=a.since):
                print(json.dumps(link, ensure_ascii=False), flush=True)
        return
    since = str(dt.date.today() - dt.timedelta(days=30))
    for account in a.accounts:
        try:
            r = call('app.bsky.feed.getAuthorFeed', actor=account, limit=60, filter='posts_no_replies')
        except Exception as e:
            print('ERROR', account, e)
            continue
        posts = [f['post'] for f in r['feed'] if f['post']['author']['handle'] == account]
        if not posts:
            print(account, 'empty')
            continue
        links, recent, fr, long = [], 0, 0, 0
        for p in posts:
            rec = p['record']
            recent += rec.get('createdAt', '')[:10] >= since
            fr += 'fr' in (rec.get('langs') or [])
            long += len(rec.get('text', '')) > 150
            links += [norm(urllib.parse.urlparse(u).netloc) for u in post_links(p)]
        main = sum(1 for d in links if d in MAINSTREAM or d in IGNORED)
        ref = sum(1 for d in links if kind(d) == 'reference')
        print(f'{account:32} n={len(posts):2} 30d={recent:2} links={len(links):2} main={main:2} ref={ref:2} '
              f'domains={len(set(links)):2} fr={fr:2} long={long:2} {C.Counter(links).most_common(5)}')


if __name__ == '__main__':
    main()
