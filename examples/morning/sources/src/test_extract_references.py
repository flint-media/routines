import unittest
from extract_references import References, parse_feed


class ExtractTest(unittest.TestCase):
    def test_rss_content_preferred(self):
        xml = b'''<rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>
        <item><title>Texte</title><link>https://example.org/post</link>
        <description>Extrait</description><content:encoded><![CDATA[
        Corps <a href="/paper?utm_source=x&amp;refId=42">original</a>
        ]]></content:encoded></item></channel></rss>'''
        item = parse_feed(xml, 'https://example.org/feed')[0]
        self.assertEqual(item['body'], 'Corps original')
        self.assertEqual(item['links'][0]['url'], 'https://example.org/paper?refId=42')

    def test_atom_empty_content_falls_back(self):
        xml = b'''<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Veille</title>
        <link rel="self" href="/entry"/><link href="https://publisher.org/post"/>
        <content/><summary type="html">Commentaire &lt;a href="/about"&gt;auteur&lt;/a&gt;</summary>
        <updated>2026-10-12</updated></entry></feed>'''
        item = parse_feed(xml, 'https://curator.org/atom')[0]
        self.assertEqual(item['url'], 'https://publisher.org/post')
        self.assertEqual(item['links'][0]['url'], 'https://publisher.org/about')
        self.assertEqual(item['date'], '2026-10-12')

    def test_script_and_private_proxy_ignored(self):
        parser = References('https://example.org/')
        parser.feed('<script>ignore()</script><a href="https://paper.idm.oclc.org/a">proxy</a>'
                    '<a href="https://public.org/a?token=secret&amp;doi=abc">public</a>')
        self.assertEqual(parser.links, [{'url': 'https://public.org/a?doi=abc', 'text': 'public'}])
        self.assertNotIn('ignore()', parser.parts)

    def test_affiliate_target_without_request(self):
        parser = References('https://curator.org/')
        parser.feed('<a href="http://go.redirectingat.com/?url=https%3A%2F%2Fartist.org%2Fwork">artiste</a>')
        self.assertEqual(parser.links, [{'url': 'https://artist.org/work', 'text': 'artiste'}])

    def test_invalid_document_rejected(self):
        with self.assertRaises(Exception):
            parse_feed(b'<rss><channel/></rss>extra', 'https://example.org/')


if __name__ == '__main__':
    unittest.main()
