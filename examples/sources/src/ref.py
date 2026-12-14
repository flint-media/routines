import os
import re
import sys
import urllib.parse as up
from pathlib import Path

SOURCES = Path(__file__).resolve().parents[1]
SHARES = Path('/tmp/sources/shares')


def _load(name):
    lines = (SOURCES / 'reference' / name).read_text().splitlines()
    return {l.split('|')[0].strip() for l in lines if l.strip() and not l.startswith('#')}


REFERENCE = _load('domains.txt')
MAINSTREAM = _load('mainstream.txt')
IGNORED = _load('ignored.txt')
REJECTED = _load('rejected.txt')


API = 'https://catalogue.example.com/api'


def share_files(since=''):
    files = [p for p in sorted(SHARES.glob('shares_*.jsonl.gz')) if p.name[7:17] >= since]
    if not files:
        sys.exit(f"aucun partage copié dans {SHARES} depuis {since or 'toujours'} : lance d'abord "
                 f"`python3 shares.py {since}`")
    return files


def api_headers():
    # Sans FLINT_API_KEY, dans une session cloud, le proxy du conteneur ajoute la clé à chaque requête.
    key = os.environ.get('FLINT_API_KEY')
    return {'Authorization': f'Bearer {key}'} if key else {}


def norm(domain):
    d = (domain or '').lower()
    for p in ('www.', 'm.', 'amp.'):
        d = d.removeprefix(p)
    return d


def kind(domain):
    d = norm(domain)
    if d in IGNORED:
        return 'ignored'
    if d in MAINSTREAM:
        return 'mainstream'
    if d in REFERENCE or d.endswith('.hypotheses.org'):
        return 'reference'
    return None


def source(share):
    if share.get('feed'):
        return 'rss:' + share['feed']
    sharer = share.get('sharer') or ''
    network, _, name = sharer.partition(':')
    if network in ('bsky', 'masto'):
        return f"{network}:{name.lower().lstrip('@')}"
    if network == 'web':
        return sharer
    return None


def social(s):
    return bool(s) and s.startswith(('bsky:', 'masto:'))


_TRACKING = re.compile(r'^(utm_|fbclid|gclid|mc_|ref$|ref_|source$|s$|smid|cmp|at_|xtor|sr_share|share)', re.I)


def norm_url(url):
    try:
        p = up.urlsplit(url.strip())
    except ValueError:
        return None
    path = re.sub(r'/+$', '', p.path) or '/'
    q = [(k, v) for k, v in up.parse_qsl(p.query) if not _TRACKING.match(k)]
    return norm(p.netloc) + path + ('?' + up.urlencode(q) if q else '')
