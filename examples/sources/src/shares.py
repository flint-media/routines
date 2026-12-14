"""Copier les partages de chaque jour (GET /api/shares/<date>) par l'API du catalogue, dans
/tmp/sources/shares, réduits aux champs que lisent les primitives. Les jours de plus de huit jours
déjà copiés ne se recopient pas."""
import argparse, datetime as dt, gzip, json, os, urllib.request

import ref

FIELDS = ('id', 'url', 'domain', 'title', 'text', 'lang', 'sharer', 'feed', 'query', 'authorized', 'shared_at')
FRESH = 8


def fetch(day):
    req = urllib.request.Request(f'{ref.API}/shares/{day}', headers=ref.api_headers())
    tmp, n = ref.SHARES / f'shares_{day}.jsonl.gz.tmp', 0
    with urllib.request.urlopen(req, timeout=300) as r, gzip.open(tmp, 'wt') as out:
        for line in r:
            try:
                j = json.loads(line)
            except ValueError:
                continue
            out.write(json.dumps({k: j.get(k) for k in FIELDS}, ensure_ascii=False) + '\n')
            n += 1
    os.replace(tmp, ref.SHARES / f'shares_{day}.jsonl.gz')
    return n


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('since', nargs='?', type=dt.date.fromisoformat, help=f'le premier jour, il y a {FRESH} jours par défaut')
    today = dt.date.today()
    day = p.parse_args().since or today - dt.timedelta(days=FRESH)
    ref.SHARES.mkdir(parents=True, exist_ok=True)
    failed = False
    while day <= today:
        if not ((ref.SHARES / f'shares_{day}.jsonl.gz').exists() and (today - day).days > FRESH):
            try:
                print(day, fetch(day), flush=True)
            except Exception as e:
                failed = True
                print(day, 'FAIL', type(e).__name__, getattr(e, 'code', ''), flush=True)
        day += dt.timedelta(days=1)
    raise SystemExit(1 if failed else 0)
