"""Le rendement de chaque requête de la recherche d'actualités, en JSONL, la moins utile d'abord :
les articles qu'elle a trouvés depuis --since (les partages copiés par shares.py), ceux que les
bots recommandent aujourd'hui, ceux que les éditions de tous les bots ont envoyés depuis --since.
Les requêtes sont les sources `query` collectées. Un article trouvé par deux requêtes ne compte
que pour la première : l'attribution de `query` est censurée (methode.md)."""
import argparse, collections, concurrent.futures, datetime, gzip, json, sys, urllib.request
import ref

def get(path):
    req = urllib.request.Request(f'{ref.API}/{path}', headers=ref.api_headers())
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def all_bots():
    bots, cursor = [], None
    while True:
        page = get('bots?limit=500' + (f'&cursor={cursor}' if cursor else ''))
        bots += page['bots']
        cursor = page['next_cursor']
        if not cursor:
            return bots


def used_documents(bot, since):
    """(liste, document) pour chaque article qu'un bot recommande aujourd'hui ou a envoyé."""
    out = []
    if bot['active']:
        out += [('recommended', r['document_id']) for r in get(f'bots/{bot["id"]}/recommendations')['recommendations']]
    for edition in get(f'bots/{bot["id"]}/editions?limit=30')['editions']:
        if edition['day'] >= since:
            out += [('sent', d['document_id']) for d in edition['documents']]
    return bot['id'], out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--since', default=str(datetime.date.today() - datetime.timedelta(days=10)),
                        help='les partages et les éditions à partir de cette date, dix jours par défaut')
    args = parser.parse_args()

    queries = {(s['identifier'], s['lang']): s for s in get('sources') if s['type'] == 'query' and not s['excluded']}
    found = {}
    for path in ref.share_files(args.since):
        for line in gzip.open(path, 'rt'):
            share = json.loads(line)
            value = share.get('query')
            if value and share['id'] not in found:
                key = (value, share['lang'])
                found[share['id']] = key if key in queries else next((k for k in queries if k[0] == value), None)

    stats = {k: collections.Counter() for k in queries}
    sent_bots = collections.defaultdict(set)
    for key in found.values():
        if key:
            stats[key]['documents'] += 1
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        for bot_id, used in pool.map(lambda b: used_documents(b, args.since), all_bots()):
            for name, document_id in used:
                key = found.get(document_id)
                if key:
                    stats[key][name] += 1
                    if name == 'sent':
                        sent_bots[key].add(bot_id)

    rows = [{'id': q['id'], 'lang': q['lang'], 'value': q['identifier'],
             'documents': stats[k]['documents'], 'recommended': stats[k]['recommended'],
             'sent': stats[k]['sent'], 'sent_bots': len(sent_bots[k])} for k, q in queries.items()]
    rows.sort(key=lambda r: (r['recommended'] + r['sent'], r['documents']))
    for row in rows:
        print(json.dumps(row, ensure_ascii=False))
    print(f'{len(rows)} requêtes, {len(found)} articles trouvés depuis le {args.since}', file=sys.stderr)


if __name__ == '__main__':
    main()
