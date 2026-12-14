import argparse, collections, functools, gzip, json, re, urllib.request

import ref

FEED_TYPES = ('rss', 'page', 'web')


@functools.cache
def catalog():
    req = urllib.request.Request(ref.API + '/sources', headers=ref.api_headers())
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def snapshot():
    hosts = set()
    for r in catalog():
        m = re.match(r'https?://([^/:?#]+)', r['identifier'])
        if r['type'] in FEED_TYPES and not r['excluded'] and m:
            hosts.add(ref.norm(m.group(1)))
    return hosts, ' '.join(r['identifier'].lower() for r in catalog())


def key(row):
    type_, identifier = row['type'], (row.get('identifier') or '').strip()
    if type_ == 'web':
        return f"web:{row['id']}"
    if type_ == 'rss':
        return 'rss:' + identifier
    if type_ == 'bluesky':
        return 'bsky:' + identifier.lower()
    if type_ == 'mastodon':
        m = re.match(r'https?://([^/]+)/@([^/]+)', identifier)
        return m and f'masto:{m.group(2).lower()}@{m.group(1).lower()}'


def curators(ids):
    rows = {str(r['id']): r for r in catalog()}
    return {key(rows[i]): i for i in ids}


PLATFORMS = ('substack.com', 'blogspot.com', 'wordpress.com', 'medium.com', 'ghost.io', 'bearblog.dev')


def label(domain):
    parts = domain.split('.')
    # Sur une plateforme, c'est le sous-domaine qui nomme l'auteur, pas « substack ».
    if domain.endswith(PLATFORMS) and len(parts) > 2:
        return parts[-3]
    return parts[-3] if len(parts) > 2 and len(parts[-2]) <= 3 else parts[-2] if len(parts) > 1 else domain


def main():
    p = argparse.ArgumentParser(description="Les domaines que citent des curateurs et que nous ne suivons pas, "
                                "avec leurs partages copiés par shares.py, les plus cités d'abord.")
    p.add_argument('ids', nargs='*', help='des sources que nous suivons, dont lire les liens dans les partages copiés')
    p.add_argument('--links', help='ou les liens d\'un curateur, un JSONL {url, text, page} de links.py, entries.py '
                   'ou bsky_accounts.py --links')
    p.add_argument('--since', default='', help='les partages copiés à partir de cette date')
    p.add_argument('--min', type=int, default=2, help='le nombre de citations au moins pour rendre un domaine')
    a = p.parse_args()
    if bool(a.ids) == bool(a.links):
        p.error('des ids ou --links')
    hosts, identifiers = snapshot()
    wake = curators(a.ids)
    files = ref.share_files(a.since)
    cited, seen, title = collections.defaultdict(collections.Counter), set(), {}
    shares, sharers, french = collections.Counter(), collections.defaultdict(set), collections.Counter()
    for f in files:
        for l in gzip.open(f, 'rt'):
            j = json.loads(l)
            d = ref.norm(j.get('domain'))
            shares[d] += 1
            sharers[d].add(j.get('sharer'))
            french[d] += j.get('lang') == 'fr'
            i = wake.get(ref.source(j))
            if i and j['url'] not in seen:
                seen.add(j['url'])
                cited[d][i] += 1
                title.setdefault(d, j.get('title') or '')
    for l in open(a.links) if a.links else []:
        j = json.loads(l)
        m = re.match(r'https?://([^/:?#]+)', j['url'])
        if m and j['url'] not in seen:
            seen.add(j['url'])
            d = ref.norm(m.group(1))
            cited[d][j.get('page')] += 1
            title.setdefault(d, j.get('text') or j['url'])
    print(f'{len(files)} jours de partages, {len(seen)} liens, {len(cited)} domaines')
    for d, c in sorted(cited.items(), key=lambda x: -sum(x[1].values())):
        n = sum(c.values())
        if n < a.min or d in hosts or d in ref.REJECTED or ref.kind(d) in ('ignored', 'mainstream'):
            continue
        maybe = '~' if label(d) in identifiers else ' '
        lang = 'FR' if french[d] * 2 > shares[d] > 0 else '  '
        where = f'{len(c)} pages' if a.links else dict(c)
        print(f'{maybe} {lang} {n:4} {d:32} {where} partages={shares[d]} partageurs={len(sharers[d])} | {title[d][:70]}')

if __name__ == '__main__':
    main()
