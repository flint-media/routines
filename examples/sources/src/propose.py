import argparse, json, sys, urllib.error, urllib.request

import ref

API = ref.API + '/sources'
BATCH = 20


def post(sources):
    req = urllib.request.Request(API, data=json.dumps({'sources': sources}).encode(), method='POST', headers={
        **ref.api_headers(), 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f'{e.code} {e.read().decode()[:300]}')


def main():
    p = argparse.ArgumentParser(description='Propose des sources en production (JSONL {type, identifier, description, url_pattern}), par lots de 20.')
    p.add_argument('file', nargs='?', type=argparse.FileType(), default=sys.stdin)
    a = p.parse_args()
    sources = [json.loads(l) for l in a.file if l.strip()]
    for i in range(0, len(sources), BATCH):
        # Après une erreur, relire le catalogue avant de relancer : un lot peut être passé en partie.
        result = post(sources[i:i + BATCH])
        for s in result['created']:
            print('created ', s['id'], s['identifier'])
        for s in result['existing']:
            print('existing', s['id'], s['identifier'], 'EXCLUDED ' + (s['excluded_reason'] or '') if s['excluded_at'] else '')
        for s in result['invalid']:
            print('invalid ', s['identifier'], '; '.join(s['errors']))


if __name__ == '__main__':
    main()
