import argparse
import collections as C

from bsky import call

parser = argparse.ArgumentParser(description='Les comptes Bluesky suivis par plusieurs comptes graines.')
parser.add_argument('seeds', nargs='+', metavar='compte')
counts, profiles = C.Counter(), {}
for seed in parser.parse_args().seeds:
    cursor, n = None, 0
    while n < 500:
        params = {'actor': seed, 'limit': 100}
        if cursor:
            params['cursor'] = cursor
        try:
            r = call('app.bsky.graph.getFollows', **params)
        except Exception as e:
            print('ERROR', seed, e)
            break
        for f in r['follows']:
            counts[f['handle']] += 1
            profiles[f['handle']] = (f.get('displayName') or '') + ' — ' + (f.get('description') or '').replace('\n', ' ')[:110]
            n += 1
        cursor = r.get('cursor')
        if not cursor:
            break
    print('#', seed, n)
for h, c in counts.most_common(120):
    if c >= 2:
        print(c, h, '|', profiles[h])
