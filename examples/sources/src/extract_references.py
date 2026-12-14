import argparse
import json
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

from rss import UA

ATOM = '{http://www.w3.org/2005/Atom}'
CONTENT = '{http://purl.org/rss/1.0/modules/content/}encoded'


class References(HTMLParser):
    def __init__(self, base):
        super().__init__()
        self.base = base
        self.parts = []
        self.links = []
        self.anchor = None
        self.label = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ['script', 'style']:
            self.skip += 1
        if tag == 'a' and not self.skip:
            self.anchor = attrs.get('href')
            self.label = []

    def handle_endtag(self, tag):
        if tag in ['script', 'style']:
            self.skip = max(0, self.skip - 1)
        if tag == 'a' and self.anchor:
            url = urllib.parse.urlsplit(urllib.parse.urljoin(self.base, self.anchor))
            if url.hostname == 'go.redirectingat.com':
                target = urllib.parse.parse_qs(url.query).get('url', [])
                if target:
                    url = urllib.parse.urlsplit(target[0])
            if url.scheme in ['http', 'https'] and not (url.hostname or '').endswith('.idm.oclc.org'):
                query = [(k, v) for k, v in urllib.parse.parse_qsl(url.query)
                         if not k.lower().startswith('utm_') and k.lower() not in
                         ['fbclid', 'token', 'key', 'nonce', 'jsc_token', 'js_challenge', 'solution']]
                href = urllib.parse.urlunsplit((url.scheme, url.netloc, url.path,
                                               urllib.parse.urlencode(query), url.fragment))
                item = {'url': href, 'text': ' '.join(' '.join(self.label).split())}
                if item not in self.links:
                    self.links.append(item)
            self.anchor = None

    def handle_data(self, text):
        if not self.skip:
            self.parts.append(text)
            if self.anchor:
                self.label.append(text)


def parse_feed(xml, base):
    root = ET.fromstring(xml)
    if root.tag not in ['rss', ATOM + 'feed']:
        raise ValueError('Format de flux non pris en charge')
    entries = []
    for node in root.findall('channel/item') + root.findall(ATOM + 'entry'):
        url = node.findtext('link')
        if not url:
            link = next((x for x in node.findall(ATOM + 'link')
                         if x.get('rel', 'alternate') == 'alternate'), None)
            url = link.get('href') if link is not None else None
        if not url:
            raise ValueError('Entrée sans lien')
        url = urllib.parse.urljoin(base, url)
        body = node.findtext(CONTENT) or node.findtext('description') or \
            node.findtext(ATOM + 'content') or node.findtext(ATOM + 'summary') or ''
        parser = References(url)
        parser.feed(body)
        entries.append({'title': node.findtext('title') or node.findtext(ATOM + 'title'),
                        'url': url,
                        'date': node.findtext('pubDate') or node.findtext(ATOM + 'published') or
                                node.findtext(ATOM + 'updated'),
                        'body': ' '.join(' '.join(parser.parts).split()),
                        'links': parser.links})
    return entries


if __name__ == '__main__':
    args = argparse.ArgumentParser(description="Le corps et les liens sortants de chaque entrée d'un flux.")
    args.add_argument('url', help='le flux RSS ou Atom')
    args.add_argument('--out', type=Path, required=True, help='le fichier JSON des entrées')
    opts = args.parse_args()
    request = urllib.request.Request(opts.url, headers=UA)
    with urllib.request.urlopen(request, timeout=30) as response:
        entries = parse_feed(response.read(), response.url)
    opts.out.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + '\n')
