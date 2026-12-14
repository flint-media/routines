import argparse, datetime as D, json, re, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

import ref
from links import links
from rss import OPENER, UA, parse_date, tag


def get(url):
    with OPENER.open(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read(200_000_000)


def child(e, *names):
    return next((c for c in e if tag(c) in names), None)


def text(e, *names):
    c = child(e, *names)
    return (c.text or '').strip() if c is not None else ''


def feed_entries(root):
    for it in (e for e in root.iter() if tag(e) in ('item', 'entry')):
        # Une entrée Atom a plusieurs liens (Blogger met d'abord celui des commentaires) : l'article est l'alternate.
        links = [c for c in it if tag(c) == 'link' and c.get('rel', 'alternate') == 'alternate']
        link = links[0] if links else None
        url = (link.get('href') or link.text or '').strip() if link is not None else ''
        content = text(it, 'encoded') or text(it, 'content') or text(it, 'description', 'summary')
        yield {'url': url, 'title': text(it, 'title'), 'page': text(it, 'guid', 'id') or url,
               'date': parse_date(text(it, 'pubDate', 'published', 'updated', 'date')), 'content': content}


def feed_pages(source, root, since, pause=1):
    # Un flux WordPress se feuillette (?paged=2) : c'est l'archive d'un site dont l'API et le plan
    # du site sont derrière un défi Cloudflare (marginalrevolution.com). Un autre flux ignore le
    # paramètre et rend la même page, qui n'apporte rien de neuf. Blogger se feuillette autrement
    # (start-index, 150 entrées au plus par page) : son ?paged= rendrait toujours les 25 premières.
    channel = child(root, 'channel')
    blogger = 'Blogger' in (text(root, 'generator'), text(channel, 'generator') if channel is not None else '')
    seen, n = set(), 1
    while True:
        new = [e for e in feed_entries(root) if e['url'] not in seen]
        if not new:
            return
        seen.update(e['url'] for e in new)
        yield from new
        dates = [e['date'] for e in new if e['date']]
        if not since or not dates or min(dates) < since:
            return
        n += 1
        parts = urllib.parse.urlsplit(source)
        paging = [('start-index', len(seen) + 1), ('max-results', 150)] if blogger else [('paged', n)]
        query = urllib.parse.urlencode(urllib.parse.parse_qsl(parts.query) + paging)
        time.sleep(pause)
        try:
            root = ET.fromstring(get(parts._replace(query=query).geturl()).lstrip())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return
            raise


def sitemap_entries(root):
    if tag(root) == 'sitemapindex':
        maps = [text(s, 'loc') for s in root if tag(s) == 'sitemap']
        # Un index WordPress sépare billets, pages et catégories : les billets suffisent
        # (post-sitemap.xml de Rank Math, wp-sitemap-posts-post-1.xml de WordPress).
        maps = [m for m in maps if re.search(r'post-sitemap|posts-post', m)] or maps
        for m in maps:
            yield from sitemap_entries(ET.fromstring(get(m).lstrip()))
        return
    for u in root:
        loc = text(u, 'loc')
        if urllib.parse.urlsplit(loc).path.strip('/'):
            yield {'url': loc, 'page': loc, 'date': parse_date(text(u, 'lastmod')), 'content': None}


def wordpress_entries(site, since):
    api = urllib.parse.urljoin(site, '/wp-json/wp/v2/posts')
    for n in range(1, 1000):
        query = {'per_page': 100, 'page': n, '_fields': 'link,date_gmt,content'}
        if since:
            query['after'] = since.strftime('%Y-%m-%dT00:00:00')
        try:
            posts = json.loads(get(api + '?' + urllib.parse.urlencode(query)))
        except urllib.error.HTTPError as e:
            # WordPress répond 400 au-delà de la dernière page.
            if e.code == 400 and n > 1:
                return
            raise
        if not posts:
            return
        for p in posts:
            yield {'url': p['link'], 'page': p['link'], 'date': parse_date(p['date_gmt'] + 'Z'), 'content': p['content']['rendered']}


def robots_sitemap(site):
    robots = get(urllib.parse.urljoin(site, '/robots.txt')).decode('utf-8', 'replace')
    found = re.search(r'(?im)^sitemap:\s*(\S+)', robots)
    if not found:
        raise ValueError('ni API WordPress ouverte, ni plan du site dans robots.txt')
    return sitemap_entries(ET.fromstring(get(found.group(1)).lstrip()))


def site_entries(site, since):
    try:
        yield from wordpress_entries(site, since)
    except urllib.error.HTTPError as e:
        # Une API WordPress fermée (framablog.org : 401) n'empêche pas de lire le plan du site.
        print(f'API WordPress : {e.code}, plan du site de robots.txt', file=sys.stderr)
        yield from robots_sitemap(site)


def entries(source, since=None):
    body = get(source)
    try:
        root = ET.fromstring(body.lstrip())
    except ET.ParseError:
        return site_entries(source, since)
    if tag(root) in ('rss', 'feed', 'RDF'):
        return feed_pages(source, root, since)
    if tag(root) in ('urlset', 'sitemapindex'):
        return sitemap_entries(root)
    raise ValueError(f'ni flux, ni plan du site : <{tag(root)}>')


def entry_links(entry, carnet, pause):
    if carnet:
        yield {'url': entry['url'], 'text': entry.get('title', '')}
        return
    content = entry['content']
    if content is None:
        time.sleep(pause)
        content = get(entry['url']).decode('utf-8', 'replace')
    yield from links(content, entry['url'])


def main():
    p = argparse.ArgumentParser(description="Les liens des entrées d'un curateur, en JSONL {url, text, page} pour wake.py --links : "
                                            "un flux RSS ou Atom (feuilleté jusqu'à --since), un plan du site, ou un site WordPress (son API REST).")
    p.add_argument('source')
    p.add_argument('--since', type=D.date.fromisoformat, help='entrées publiées depuis cette date (AAAA-MM-JJ)')
    p.add_argument('--carnet', action='store_true', help="chaque entrée est le lien partagé (Shaarli, Lobsters), pas un billet qui cite")
    p.add_argument('--match', help="regex sur l'URL de l'entrée : ne garder que ces entrées (une rubrique d'un blog)")
    p.add_argument('--pause', type=float, default=1, help='secondes entre deux pages lues (plan du site)')
    a = p.parse_args()
    since = D.datetime.combine(a.since, D.time(), D.timezone.utc) if a.since else None
    seen, n = set(), 0
    for entry in entries(a.source, since):
        if since and entry['date'] and entry['date'] < since:
            continue
        if a.match and not re.search(a.match, entry['url']):
            continue
        n += 1
        try:
            for link in entry_links(entry, a.carnet, a.pause):
                key = ref.norm_url(link['url'])
                if key not in seen:
                    seen.add(key)
                    print(json.dumps(link | {'page': entry['page']}, ensure_ascii=False), flush=True)
        except Exception as e:
            print(f"{entry['url']}: {e}", file=sys.stderr)
    print(f'{n} entrées, {len(seen)} liens', file=sys.stderr)


if __name__ == '__main__':
    main()
