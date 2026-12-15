import argparse, json, re, sys, time, urllib.parse, urllib.request
from html.parser import HTMLParser
from pathlib import Path

import ref
from rss import OPENER, UA

SHARE = re.compile(r'(^|\.)(facebook\.com|x\.com|twitter\.com|linkedin\.com|lnkd\.in|bsky\.app|threads\.net|'
                   r'instagram\.com|tiktok\.com|whatsapp\.com|pinterest\.com|reddit\.com|t\.me)$')
# Substack et d'autres entourent chaque image d'un lien vers son fichier : ce n'est pas une citation.
IMAGE = re.compile(r'(^|\.)substackcdn\.com$|\.(jpe?g|png|gif|webp|avif|svg)$', re.I)


class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.href, self.text, self.skip = [], None, [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.skip += 1
        elif tag == 'a' and not self.skip:
            self.href, self.text = dict(attrs).get('href'), []

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self.skip = max(0, self.skip - 1)
        elif tag == 'a' and self.href:
            self.links.append((self.href, ' '.join(' '.join(self.text).split())))
            self.href = None

    def handle_data(self, data):
        if self.href and not self.skip:
            self.text.append(data)


def read(page):
    if Path(page).exists():
        return Path(page).read_text(errors='replace'), None
    with OPENER.open(urllib.request.Request(page, headers=UA), timeout=30) as r:
        return r.read().decode('utf-8', 'replace'), page


def links(html, base, match=None, drop=None, text=None):
    parser = Anchors()
    parser.feed(html)
    own = ref.norm(urllib.parse.urlsplit(base).hostname) if base else None
    for href, link_text in parser.links:
        url = urllib.parse.urljoin(base or '', href)
        host = ref.norm(urllib.parse.urlsplit(url).hostname)
        if not url.startswith(('http://', 'https://')) or SHARE.search(host) or IMAGE.search(host) or IMAGE.search(urllib.parse.urlsplit(url).path):
            continue
        if match and not re.search(match, url):
            continue
        if text and not re.search(text, link_text):
            continue
        if drop and (re.search(drop, url) or re.search(drop, link_text)):
            continue
        # Une page qui cite son propre site ne dit rien de son sillage, sauf quand on cherche ses numéros.
        if host == own and not (match or text):
            continue
        yield {'url': url, 'text': link_text}


def pages(args):
    for a in args:
        if a != '-':
            yield a
            continue
        for line in sys.stdin:
            line = line.strip()
            if line:
                yield json.loads(line)['url'] if line.startswith('{') else line


def main():
    p = argparse.ArgumentParser(description='Les liens de pages (URL ou fichier ; - lit des URL ou du JSONL sur stdin), en JSONL.')
    p.add_argument('pages', nargs='+')
    p.add_argument('--match', help="regex sur l'URL : ne garder que ces liens")
    p.add_argument('--text', help='regex sur le texte : ne garder que ces liens')
    p.add_argument('--drop', help="regex sur l'URL ou le texte : écarter ces liens")
    p.add_argument('--pause', type=float, default=1, help='secondes entre deux pages')
    a = p.parse_args()
    seen = set()
    for page in pages(a.pages):
        try:
            html, base = read(page)
        except Exception as e:
            print(f'{page}: {e}', file=sys.stderr)
            continue
        for link in links(html, base, a.match, a.drop, a.text):
            key = ref.norm_url(link['url'])
            if key not in seen:
                seen.add(key)
                print(json.dumps(link | {'page': page}, ensure_ascii=False), flush=True)
        if base:
            time.sleep(a.pause)


if __name__ == '__main__':
    main()
