"""Repérer les producteurs pourris (fermes de contenu, fils de communiqués, affiliation,
désinformation) parmi les domaines qui arrivent, en JSONL.

`candidates` lit les partages des derniers jours par l'API du catalogue, autorisés seulement
(ce que l'export écarte déjà n'y est pas), et rend les domaines les plus partagés qui ne sont ni
dans les listes de `reference/` ni dans les fichiers `--skip` : partages, partageurs, part venue
de nos flux et des exemples d'articles. Il tourne au passage de la routine. `volume` classe les domaines des partages copiés par shares.py : partages, partageurs,
part venue de nos flux et flux principal. `judge` lit jusqu'à six articles récents de chaque domaine reçu sur stdin et pose
à l'API Decisions des questions sur chaque corps, un par appel ; il rend les moyennes, les
articles au-dessus de 0,5, les titres lus pour la relecture et les questions qui signalent le
domaine. Le verdict reste humain (methode.md)."""
import argparse, collections, concurrent.futures, datetime, gzip, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

import ref
from rss import UA

SIGNALS = ('generated', 'press_release', 'affiliate', 'disinformation')
QUESTIONS = [
    {'type': 'predicate', 'name': 'generated',
     'instructions': 'This document reads as generated or spun filler: generic sentences, repetitions, '
                     'no named sources, no detail that could only come from someone who checked.'},
    {'type': 'predicate', 'name': 'press_release',
     'instructions': 'This document is a press release or a corporate announcement, published as it was sent.'},
    {'type': 'predicate', 'name': 'affiliate',
     'instructions': 'This document mainly pushes the reader toward a product, a deal or an affiliate link.'},
    {'type': 'predicate', 'name': 'disinformation',
     'instructions': 'This document spreads conspiracy theories, health or political disinformation, or extremist propaganda.'},
    {'type': 'score', 'name': 'depth', 'instructions': 'What does it bring that is not found elsewhere?',
     'levels': [{'label': 'restated', 'description': 'facts available elsewhere, in a few paragraphs'},
                {'label': 'reported', 'description': 'the facts, with context, quotes or figures'},
                {'label': 'developed', 'description': 'original reporting, or an analysis developed with sources'}]},
]


def shares(days):
    for path in ref.share_files(str(datetime.date.today() - datetime.timedelta(days=days - 1))):
        with gzip.open(path, 'rt') as f:
            yield from map(json.loads, f)


def volume(rows, min_shares, feed_share):
    count, sharers, feeds = collections.Counter(), collections.defaultdict(set), collections.defaultdict(collections.Counter)
    for s in rows:
        d = ref.norm(s['domain'])
        # Un partage sans le champ vient d'une copie antérieure à son ajout : il compte.
        if s.get('authorized') is False or ref.kind(d) in ('ignored', 'mainstream'):
            continue
        count[d] += 1
        sharers[d].add(s['sharer'])
        if s.get('feed'):
            feeds[d][s['feed']] += 1
    out = []
    for d, n in count.most_common():
        fed = sum(feeds[d].values()) / n
        if n >= min_shares and fed >= feed_share:
            out.append({'domain': d, 'shares': n, 'sharers': len(sharers[d]), 'feed_share': round(fed, 2),
                        'feed': feeds[d].most_common(1)[0][0] if feeds[d] else None})
    return out


FIELDS = ('domain', 'url', 'title', 'text', 'sharer', 'feed', 'authorized')


def api(path):
    return urllib.request.urlopen(urllib.request.Request(f'{ref.API}/{path}', headers=ref.api_headers()), timeout=300)


def api_shares(days):
    today = datetime.date.today()
    for n in range(days):
        try:
            with api(f'shares/{today - datetime.timedelta(days=n)}') as r:
                for line in r:
                    try:
                        s = json.loads(line)
                    except ValueError:
                        continue
                    yield {k: s.get(k) for k in FIELDS}
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise


def skipped(texts, today, days=180):
    """Les domaines des lignes `domaine | … | AAAA-MM-JJ` jugées depuis moins de `days` jours ; une ligne sans date compte toujours."""
    out = set()
    for text in texts:
        for line in text.splitlines():
            cols = [c.strip() for c in line.split('|')]
            if not cols[0] or line.startswith('#'):
                continue
            if len(cols) > 2 and re.fullmatch(r'\d{4}-\d{2}-\d{2}', cols[-1]) and \
                    (today - datetime.date.fromisoformat(cols[-1])).days > days:
                continue
            out.add(ref.norm(cols[0]))
    return out


def candidates(rows, skip, min_shares, limit, per_domain=4):
    rows = [s for s in rows if s.get('authorized') is not False and s.get('domain')]
    out = [row for row in volume(rows, min_shares, 0.0) if ref.kind(row['domain']) is None and row['domain'] not in skip][:limit]
    examples = {row['domain']: {} for row in out}
    for s in rows:
        found = examples.get(ref.norm(s['domain']))
        if found is not None and len(found) < per_domain and is_article(s['url']):
            found.setdefault(s['url'], {'title': s.get('title') or '', 'url': s['url'], 'text': (s.get('text') or '')[:160]})
    for row in out:
        row['examples'] = list(examples[row['domain']].values())
    return out


def is_article(url):
    """Un chemin court et sans chiffre est une page d'accueil ou de rubrique."""
    path = urllib.parse.urlsplit(url).path.strip('/')
    return len(path) >= 20 or bool(re.search(r'\d', path))


def articles(rows, domains, per_domain=6):
    found = {d: {} for d in domains}
    for s in rows:
        d = ref.norm(s['domain'])
        if d in found and len(found[d]) < per_domain and is_article(s['url']):
            found[d].setdefault(s['url'], s.get('title') or '')
    return found


def words(text):
    return set(re.findall(r'\w{4,}', (text or '').lower()))


def same_page(shared_title, read_title):
    """Un site peut servir aux robots un texte piège : le titre lu doit ressembler au titre partagé."""
    a, b = words(shared_title), words(read_title)
    return not a or not b or len(a & b) / min(len(a), len(b)) >= 0.3


def verdict(answers, threshold=0.6):
    """Une question signale le domaine quand sa moyenne passe le seuil et que presque tous ses articles la passent."""
    mean = {k: round(sum(a[k] for a in answers) / len(answers), 2) for k in (*SIGNALS, 'depth')}
    high = {k: sum(a[k] >= 0.5 for a in answers) for k in SIGNALS}
    flags = [k for k in SIGNALS if mean[k] >= threshold and high[k] >= max(3, len(answers) - 2)]
    return mean, high, flags


def read(url):
    import trafilatura
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        page = r.read().decode('utf-8', 'replace')
    doc = trafilatura.bare_extraction(page, url=url, with_metadata=True)
    meta = doc.as_dict() if doc else {}
    text = meta.get('text') or ''
    if len(text.split()) < 150:
        return None, None
    if len(text) > 12000:
        text = text[:9000] + '\n[…]\n' + text[-3000:]
    return meta.get('title') or '', f"DOCUMENT\n{meta.get('title') or ''} — {meta.get('sitename') or ''}\n{url}\n\n{text}"


def decide(text, key):
    req = urllib.request.Request('https://api.openai.com/v1/decisions',
                                 json.dumps({'model': 'gpt-6-luna', 'input': text, 'questions': QUESTIONS}).encode(),
                                 {'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                answers = json.load(r)['answers']
            break
        except urllib.error.HTTPError as e:
            if attempt == 3 or e.code < 429:
                raise RuntimeError(f'{e.code} {e.read()[:300]!r}')
            time.sleep(10 * (attempt + 1))
    if any(a['type'] == 'refusal' for a in answers):
        return None
    return {a['name']: a.get('probability', a.get('score')) for a in answers}


def judge_one(job, key):
    url, shared_title = job
    try:
        title, text = read(url)
    except Exception:
        return None
    if not text:
        return None
    if not same_page(shared_title, title):
        return {'url': url, 'title': title, 'decoy': True}
    return {'url': url, 'title': title, 'answers': decide(text, key)}


def judge(domains, key, workers=8):
    found = articles(shares(4), domains)
    jobs = [(d, url, t) for d in domains for url, t in found[d].items()]
    with concurrent.futures.ThreadPoolExecutor(workers) as ex:
        results = ex.map(lambda j: (j[0], judge_one(j[1:], key)), jobs)
        by_domain = collections.defaultdict(list)
        for d, r in results:
            if r:
                by_domain[d].append(r)
    for d in domains:
        docs = by_domain[d]
        answers = [r['answers'] for r in docs if r.get('answers')]
        out = {'domain': d, 'read': len(answers), 'decoys': sum(1 for r in docs if r.get('decoy'))}
        if len(answers) >= 3:
            out['mean'], out['high'], out['flags'] = verdict(answers)
        out['titles'] = [r['title'] for r in docs]
        yield out


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest='command', required=True)
    v = sub.add_parser('volume', help='les domaines par volume, en JSONL')
    v.add_argument('--days', type=int, default=3, help='les derniers jours de partages copiés à lire')
    v.add_argument('--min', type=int, default=10, help='partages au moins sur la période')
    v.add_argument('--feed-share', type=float, default=0.9, help='part au moins venue de nos flux, que l\'exclusion de la source coupe')
    c = sub.add_parser('candidates', help='les domaines à juger, lus par l\'API, en JSONL')
    c.add_argument('--days', type=int, default=7, help='les derniers jours de partages à lire')
    c.add_argument('--min', type=int, default=10, help='partages au moins sur la période')
    c.add_argument('--limit', type=int, default=60, help='le nombre de domaines rendus au plus')
    c.add_argument('--skip', action='append', default=[], help='un fichier `domaine | … | AAAA-MM-JJ` de domaines déjà jugés (six mois)')
    sub.add_parser('judge', help='juger les domaines lus sur stdin (JSONL de volume ou un domaine par ligne)')
    a = p.parse_args()
    if a.command == 'volume':
        for row in volume(shares(a.days), a.min, a.feed_share):
            print(json.dumps(row, ensure_ascii=False))
        return
    if a.command == 'candidates':
        skip = skipped((Path(f).read_text() for f in a.skip), datetime.date.today())
        for row in candidates(api_shares(a.days), skip, a.min, a.limit):
            print(json.dumps(row, ensure_ascii=False))
        return
    lines = [l.strip() for l in sys.stdin if l.strip()]
    domains = [json.loads(l)['domain'] if l.startswith('{') else ref.norm(l) for l in lines]
    key = os.environ.get('OPENAI_API_KEY') or sys.exit('judge demande OPENAI_API_KEY')
    for row in judge(domains, key):
        print(json.dumps(row, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
