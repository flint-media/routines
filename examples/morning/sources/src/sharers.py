import argparse, collections, json, time, urllib.parse, urllib.request

import ref
import wake

# public.api.bsky.app refuse la recherche (403) ; api.bsky.app l'accepte sans compte.
SEARCH = 'https://api.bsky.app/xrpc/app.bsky.feed.searchPosts'


def posts(domain, limit):
    url = SEARCH + '?' + urllib.parse.urlencode({'q': '*', 'domain': domain, 'limit': limit, 'sort': 'latest'})
    req = urllib.request.Request(url, headers={'User-Agent': 'flint-sourcing'})
    with urllib.request.urlopen(req, timeout=20) as r:
        result = json.load(r).get('posts', [])
    time.sleep(3)
    return result


def known():
    return {r['identifier'].lower() for r in wake.catalog() if r['type'] == 'bluesky'}


def main():
    p = argparse.ArgumentParser(description="Les comptes Bluesky qui partagent plusieurs domaines donnés : des curateurs.")
    p.add_argument('domains', nargs='+')
    p.add_argument('--min', type=int, default=2, help='domaines distincts partagés, au moins')
    p.add_argument('--limit', type=int, default=100, help='publications lues par domaine')
    a = p.parse_args()
    domains = [ref.norm(d) for d in a.domains]
    followed = known()
    shared, names = collections.defaultdict(set), {}
    for d in domains:
        try:
            found = posts(d, a.limit)
        except Exception as e:
            print(f'{d}: {e}')
            continue
        for post in found:
            handle = post['author']['handle'].lower()
            # Le compte du site lui-même relaie ses billets : son flux suffit.
            if d in handle or handle in ref.REJECTED:
                continue
            shared[handle].add(d)
            names[handle] = post['author'].get('displayName') or ''
    print(f'{len(domains)} domaines, {len(shared)} comptes')
    for handle, ds in sorted(shared.items(), key=lambda x: -len(x[1])):
        if len(ds) >= a.min:
            mark = 'suivi' if handle in followed else '-'
            print(f'{mark:6} {len(ds):3} {handle:40} {names[handle][:30]:30} | {" ".join(sorted(ds))[:120]}')


if __name__ == '__main__':
    main()
