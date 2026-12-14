import datetime as D
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import xml.etree.ElementTree as ET

import bsky_accounts
from bsky_accounts import account_links, post_links
import entries
from entries import entry_links, feed_entries, feed_pages, sitemap_entries
from links import links
import ref
import rss
from rss import discover
from wake import key, label


class LinksTest(unittest.TestCase):
    PAGE = '''<nav><a href="/about">À propos</a></nav>
    <p>Essai <a href="https://essays.org/a?utm_source=tldr">Lire (3 minute read)</a></p>
    <p><a href="https://vendor.com/x?utm_source=tldr">Offre (Sponsor)</a></p>
    <a href="https://twitter.com/intent/tweet">Partager</a><a href="https://blog.org/b">more »</a>'''

    def test_drops_its_own_site_and_share_buttons(self):
        urls = [l['url'] for l in links(self.PAGE, 'https://curator.org/')]
        self.assertEqual(urls, ['https://essays.org/a?utm_source=tldr', 'https://vendor.com/x?utm_source=tldr', 'https://blog.org/b'])

    def test_keeps_by_url_drops_by_text(self):
        urls = [l['url'] for l in links(self.PAGE, 'https://curator.org/', match='utm_source=tldr', drop=r'\(Sponsor\)')]
        self.assertEqual(urls, ['https://essays.org/a?utm_source=tldr'])

    def test_drops_links_to_images(self):
        page = '<a href="https://substackcdn.com/image/fetch/w_1456/x"><img></a><a href="https://site.org/a.JPG">photo</a><a href="https://essays.org/a">essai</a>'
        self.assertEqual([l['url'] for l in links(page, None)], ['https://essays.org/a'])

    def test_keeps_by_text(self):
        self.assertEqual([l['url'] for l in links(self.PAGE, None, text='^more')], ['https://blog.org/b'])


class WakeKeyTest(unittest.TestCase):
    def test_a_curator_of_any_kind_has_the_key_of_its_documents(self):
        self.assertEqual(key({'id': 101, 'type': 'web', 'identifier': 'https://veille.example.org/api/latest'}), 'web:101')
        self.assertEqual(key({'id': 1, 'type': 'rss', 'identifier': 'https://www.carnet.example.net/rss'}), 'rss:https://www.carnet.example.net/rss')
        self.assertEqual(key({'id': 2, 'type': 'bluesky', 'identifier': 'Curatrice.bsky.social'}), 'bsky:curatrice.bsky.social')
        self.assertEqual(key({'id': 3, 'type': 'mastodon', 'identifier': 'https://instance.example.org/@Veilleur'}), 'masto:veilleur@instance.example.org')

    def test_a_share_names_the_source_that_brought_it(self):
        self.assertEqual(ref.source({'feed': 'https://www.carnet.example.net/rss', 'sharer': 'rss'}), 'rss:https://www.carnet.example.net/rss')
        self.assertEqual(ref.source({'sharer': 'bsky:Curatrice.bsky.social'}), 'bsky:curatrice.bsky.social')
        self.assertEqual(ref.source({'sharer': 'masto:@Veilleur@instance.example.org'}), 'masto:veilleur@instance.example.org')
        self.assertEqual(ref.source({'sharer': 'web:101'}), 'web:101')
        self.assertIsNone(ref.source({'sharer': 'query'}))


class WakeLabelTest(unittest.TestCase):
    def test_a_newsletter_is_named_by_its_author_not_its_platform(self):
        self.assertEqual([label(d) for d in ('autrice.substack.com', 'quotidien.fr', 'radio.co.uk')], ['autrice', 'quotidien', 'radio'])


class DiscoverTest(unittest.TestCase):
    def test_finds_feeds_with_or_without_quotes_but_not_comments(self):
        html = '''<link href=https://carnet.example.net/blog/feed rel=alternate type=application/rss+xml>
        <link rel="alternate" type="application/atom+xml" href="/atom.xml">
        <link rel="alternate" type="application/rss+xml" href="/comments/feed">'''
        self.assertEqual(discover(html, 'https://site.org/'), ['https://carnet.example.net/blog/feed', 'https://site.org/atom.xml'])


class ChallengeTest(unittest.TestCase):
    def test_an_anubis_challenge_is_named_not_read_as_a_broken_feed(self):
        page = mock.MagicMock()
        page.__enter__.return_value.read.return_value = b'<html><script id="anubis_challenge">{}</script></html>'
        with mock.patch.object(rss.OPENER, 'open', return_value=page), mock.patch.object(rss.time, 'sleep'):
            with self.assertRaisesRegex(ValueError, 'Anubis'):
                rss.check('https://institut.example.org/rss.xml')


class DiscoverPodcastTest(unittest.TestCase):
    def test_a_podcast_feed_comes_after_the_full_feed(self):
        html = '<link rel="alternate" type="application/rss+xml" href="/feed/podcast/show/"><link rel="alternate" type="application/rss+xml" href="/feed/">'
        self.assertEqual(discover(html, 'https://site.org/'), ['https://site.org/feed/', 'https://site.org/feed/podcast/show/'])


class ParseDateTest(unittest.TestCase):
    def test_reads_an_iso_date_whose_offset_has_no_colon(self):
        self.assertEqual(rss.parse_date('2026-11-01T09:36:43+0300').isoformat(), '2026-11-01T06:36:43+00:00')

    def test_reads_rfc_822_and_iso_dates(self):
        self.assertEqual(rss.parse_date('Sun, 01 Nov 2026 09:36:43 +0300').isoformat(), '2026-11-01T06:36:43+00:00')
        self.assertEqual(rss.parse_date('2026-11-01T06:36:43Z').isoformat(), '2026-11-01T06:36:43+00:00')
        self.assertIsNone(rss.parse_date('le 1er novembre'))


class EntriesTest(unittest.TestCase):
    RSS = '''<rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel><item>
    <title>Un billet</title><link>https://blog.org/billet</link><guid>https://blog.org/?p=1</guid>
    <pubDate>Fri, 30 Oct 2026 10:00:00 +0100</pubDate><description>Résumé</description>
    <content:encoded><![CDATA[<p>Selon <a href="https://recherche.org/etude">une étude</a>, voir <a href="/autre">ici</a>.</p>]]></content:encoded>
    </item></channel></rss>'''

    def test_a_post_gives_the_links_it_cites_and_a_carnet_entry_gives_itself(self):
        entry = next(feed_entries(ET.fromstring(self.RSS)))
        self.assertEqual((entry['page'], entry['date'].isoformat()), ('https://blog.org/?p=1', '2026-10-30T09:00:00+00:00'))
        self.assertEqual(list(entry_links(entry, False, 0)), [{'url': 'https://recherche.org/etude', 'text': 'une étude'}])
        self.assertEqual(list(entry_links(entry, True, 0)), [{'url': 'https://blog.org/billet', 'text': 'Un billet'}])

    def test_reads_atom_links_in_their_href(self):
        atom = '<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>A</title><link href="https://lien.org/a"/><id>1</id></entry></feed>'
        self.assertEqual(next(feed_entries(ET.fromstring(atom)))['url'], 'https://lien.org/a')

    def test_an_atom_entry_gives_its_article_not_its_comments(self):
        atom = '''<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>1</id>
        <link rel="replies" type="application/atom+xml" href="https://blog.org/feeds/1/comments/default"/>
        <link rel="alternate" type="text/html" href="https://blog.org/2026/10/billet.html"/></entry></feed>'''
        self.assertEqual(next(feed_entries(ET.fromstring(atom)))['url'], 'https://blog.org/2026/10/billet.html')

    def test_a_feed_is_paged_back_to_since_and_a_feed_that_ignores_paging_stops(self):
        def page(*days):
            items = ''.join(f'<item><link>https://blog.org/{d}</link><pubDate>{d} Oct 2026 10:00:00 +0000</pubDate></item>' for d in days)
            return f'<rss><channel>{items}</channel></rss>'
        pages = {'https://blog.org/feed?paged=2': page(20, 18), 'https://blog.org/feed?paged=3': page(16, 14)}
        since = D.datetime(2026, 10, 17, tzinfo=D.timezone.utc)
        with mock.patch.object(entries, 'get', lambda url: pages[url].encode()):
            urls = [e['url'] for e in feed_pages('https://blog.org/feed', ET.fromstring(page(28, 24)), since, pause=0)]
        self.assertEqual(urls, [f'https://blog.org/{d}' for d in (28, 24, 20, 18, 16, 14)])
        with mock.patch.object(entries, 'get', lambda url: page(28, 24).encode()):
            self.assertEqual(len(list(feed_pages('https://blog.org/feed', ET.fromstring(page(28, 24)), since, pause=0))), 2)

    def test_a_blogger_feed_is_paged_by_start_index(self):
        def page(*days):
            entries_ = ''.join(f'<entry><link rel="alternate" href="https://b.blogspot.com/{d}"/><published>2026-10-{d}T10:00:00Z</published></entry>' for d in days)
            return f'<feed xmlns="http://www.w3.org/2005/Atom"><generator>Blogger</generator>{entries_}</feed>'
        pages = {'https://b.blogspot.com/feeds/posts/default?start-index=3&max-results=150': page(20, 14)}
        since = D.datetime(2026, 10, 17, tzinfo=D.timezone.utc)
        with mock.patch.object(entries, 'get', lambda url: pages[url].encode()):
            urls = [e['url'] for e in feed_pages('https://b.blogspot.com/feeds/posts/default', ET.fromstring(page(28, 24)), since, pause=0)]
        self.assertEqual(urls, [f'https://b.blogspot.com/{d}' for d in (28, 24, 20, 14)])

    def test_a_sitemap_lists_its_pages_but_not_the_home(self):
        sitemap = '''<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://blog.org/</loc></url>
        <url><loc>https://blog.org/billet/</loc><lastmod>2026-10-23T08:53:41+00:00</lastmod></url></urlset>'''
        self.assertEqual([e['url'] for e in sitemap_entries(ET.fromstring(sitemap))], ['https://blog.org/billet/'])


class BlueskyLinksTest(unittest.TestCase):
    def test_reads_links_in_the_text_and_in_the_card_once(self):
        post = {'record': {'facets': [{'features': [{'$type': 'app.bsky.richtext.facet#link', 'uri': 'https://revue.example.net/a'},
                                                    {'$type': 'app.bsky.richtext.facet#tag', 'tag': 'ActuLibre'}]}]},
                'embed': {'external': {'uri': 'https://revue.example.net/a'}}}
        self.assertEqual(post_links(post), ['https://revue.example.net/a'])
        post['embed'] = {'media': {'external': {'uri': 'https://blog.org/b'}}}
        self.assertEqual(post_links(post), ['https://revue.example.net/a', 'https://blog.org/b'])

    def test_an_account_gives_its_own_links_page_after_page_up_to_the_limit(self):
        def post(author, url):
            return {'post': {'author': {'handle': author}, 'record': {'text': 'lu', 'facets': [{'features': [{'uri': url}]}]}}}
        pages = [{'feed': [post('rh.example.org', 'https://a.fr/1'), post('autre.example.org', 'https://b.fr/repost')], 'cursor': 'c'},
                 {'feed': [post('rh.example.org', 'https://a.fr/2'), post('rh.example.org', 'https://a.fr/3')], 'cursor': 'd'}]
        with mock.patch.object(bsky_accounts, 'call', side_effect=pages) as call:
            urls = [l['url'] for l in account_links('rh.example.org', 2, pause=0)]
        self.assertEqual(urls, ['https://a.fr/1', 'https://a.fr/2', 'https://a.fr/3'])
        self.assertEqual(call.call_count, 2)


    def test_an_account_gives_only_its_links_since_a_date_past_an_old_pinned_post(self):
        def post(day, url):
            return {'post': {'author': {'handle': 'rh.example.org'},
                             'record': {'text': 'lu', 'createdAt': f'{day}T08:00:00Z', 'facets': [{'features': [{'uri': url}]}]}}}
        pages = [{'feed': [post('2025-01-01', 'https://a.fr/epingle'), post('2026-11-14', 'https://a.fr/1')], 'cursor': 'c'},
                 {'feed': [post('2026-11-12', 'https://a.fr/2'), post('2026-11-09', 'https://a.fr/vieux')], 'cursor': 'd'},
                 {'feed': [post('2026-11-01', 'https://a.fr/jamais-lu')], 'cursor': 'e'}]
        with mock.patch.object(bsky_accounts, 'call', side_effect=pages) as call:
            urls = [l['url'] for l in account_links('rh.example.org', 500, pause=0, since='2026-11-11')]
        self.assertEqual(urls, ['https://a.fr/1', 'https://a.fr/2'])
        self.assertEqual(call.call_count, 2)


class CopiedSharesTest(unittest.TestCase):
    def test_without_copied_shares_the_tools_stop_and_say_how_to_get_them(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(ref, 'SHARES', Path(tmp)):
            with self.assertRaisesRegex(SystemExit, 'shares.py 2026-11-20'):
                ref.share_files('2026-11-20')
            (Path(tmp) / 'shares_2026-11-19.jsonl.gz').touch()
            (Path(tmp) / 'shares_2026-11-21.jsonl.gz').touch()
            self.assertEqual([p.name for p in ref.share_files('2026-11-20')], ['shares_2026-11-21.jsonl.gz'])


if __name__ == '__main__':
    unittest.main()
