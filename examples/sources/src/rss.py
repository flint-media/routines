import argparse
import datetime as D
import email.utils
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

# Un agent nommé passe là où ceux de curl, de Python ou un « Mozilla/5.0 » nu sont refusés (403),
# et voit ce que voient Superfeedr et la collecte ; un en-tête de plus ne passe pas un défi en JavaScript.
UA = {'User-Agent': 'Mozilla/5.0 (flint-sourcing; feed check)'}
GUESSES = ('/feed', '/rss', '/rss.xml', '/feed.xml', '/index.xml', '/atom.xml', '?format=rss')


# Python 3.10 ne suit pas les 308, qui feraient croire à un site sans flux.
class Redirect(urllib.request.HTTPRedirectHandler):
    def http_error_308(self, req, fp, code, msg, headers):
        return self.http_error_307(req, fp, code, msg, headers)

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if code == 308:
            code = 307
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Challenge(urllib.request.HTTPDefaultErrorHandler):
    def http_error_default(self, req, fp, code, msg, hdrs):
        if hdrs.get('cf-mitigated') == 'challenge':
            msg = f'{msg} (défi Cloudflare en JavaScript)'
        raise urllib.error.HTTPError(req.full_url, code, msg, hdrs, fp)


OPENER = urllib.request.build_opener(Redirect, Challenge)


def fetch(u):
    time.sleep(2)
    with OPENER.open(urllib.request.Request(u, headers=UA), timeout=20) as r:
        url, body = r.geturl(), r.read(30_000_000)
    # Anubis répond 200 avec sa page de défi, qui passerait pour un flux mal formé ou un site sans flux.
    if b'id="anubis_challenge"' in body:
        raise ValueError('défi Anubis (il ne défie que les agents qui contiennent « Mozilla »)')
    return url, body


def parse_date(s):
    s = (s or '').strip()
    try:
        return email.utils.parsedate_to_datetime(s).astimezone(D.timezone.utc)
    except (TypeError, ValueError):
        pass
    # Python 3.10 ne lit pas un décalage sans deux-points (2026-11-01T09:36:43+0300, Al Jazeera Studies).
    s = re.sub(r'([+-]\d{2})(\d{2})$', r'\1:\2', s.replace('Z', '+00:00'))
    try:
        return D.datetime.fromisoformat(s).astimezone(D.timezone.utc)
    except ValueError:
        return None


def tag(e):
    return e.tag.split('}')[-1]


def check(feed):
    url, body = fetch(feed)
    # Superfeedr accepte un blanc avant la déclaration XML (le flux de la LRB).
    root = ET.fromstring(body.lstrip())
    if tag(root) not in ('rss', 'feed', 'RDF'):
        raise ValueError(f'not a feed: <{tag(root)}>')
    items = [e for e in root.iter() if tag(e) in ('item', 'entry')]
    dates = []
    for it in items:
        d = next((parse_date(c.text) for c in it if tag(c) in ('pubDate', 'published', 'updated', 'date') and parse_date(c.text)), None)
        if d:
            dates.append(d)
    now = D.datetime.now(D.timezone.utc)
    last = max(dates).date() if dates else None
    n30 = sum(1 for d in dates if (now - d).days <= 30)
    title = next((t.text for t in root.iter() if tag(t) == 'title'), '') or ''
    return url, tag(root), len(items), last, n30, title[:50]


def guess(site):
    errors = []
    for path in GUESSES:
        feed = site.rstrip('/') + path if path.startswith('?') else urllib.parse.urljoin(site, path)
        try:
            return [feed, *check(feed)]
        except Exception as e:
            errors.append(f'{path} {e}')
    return ['ERROR', *errors]


def discover(html, base):
    feeds = []
    for m in re.finditer(r'<link[^>]+>', html):
        # Un attribut HTML peut se passer de guillemets : href=https://…/feed
        h = re.search(r'href=["\']?([^"\'\s>]+)', m.group(0))
        if re.search(r'application/(rss|atom)\+xml', m.group(0)) and h and not re.search('comment', h.group(1), re.I):
            feeds.append(urllib.parse.urljoin(base, h.group(1)))
    # Un site peut annoncer d'abord un flux de podcast (specterops.io, Next) : le flux complet passe devant.
    return sorted(feeds, key=lambda f: bool(re.search(r'podcast|/mp3', f, re.I)))


def main():
    parser = argparse.ArgumentParser(description="Trouver le flux d'un site (sinon les chemins usuels) "
                                     "et vérifier qu'il publie.")
    parser.add_argument('sites', nargs='+', metavar='site', help='un domaine, une URL, ou feed:<url du flux>')
    for site in parser.parse_args().sites:
        feeds = []
        if site.startswith('feed:'):
            feeds = [site[5:]]
        else:
            # Les domaines viennent sans www (ref.norm) ; beaucoup ne répondent qu'avec (DNS, TLS, 403).
            bare = '://' not in site
            if bare:
                site = 'https://' + site
            for attempt in [site, site.replace('https://', 'https://www.', 1)] if bare else [site]:
                try:
                    base, html = fetch(attempt)
                    site, feeds = attempt, discover(html.decode('utf-8', 'ignore'), base)
                    break
                except Exception as e:
                    print('SITE ERROR', attempt, e)
        if not feeds:
            print(site, '-> guess', *guess(site), sep=' | ')
        for f in feeds[:2]:
            try:
                print(site, '->', *check(f), sep=' | ')
            except Exception as e:
                print(site, '-> ERROR', f, e)


if __name__ == '__main__':
    main()
