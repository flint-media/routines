import unittest

import datetime

from rotten import candidates, is_article, same_page, skipped, verdict, volume


def share(domain, user='u', feed=None, authorized=True):
    return {'domain': domain, 'url': f'https://{domain}/a/b/c', 'sharer': user, 'feed': feed, 'authorized': authorized}


class VolumeTest(unittest.TestCase):
    def test_keeps_the_domains_our_feeds_bring(self):
        rows = [share('ferme.example.net', feed='https://ferme.example.net/feed')] * 12 + [share('ferme.example.net', user='alice')]
        self.assertEqual(volume(rows, 10, 0.9), [{'domain': 'ferme.example.net', 'shares': 13, 'sharers': 2, 'feed_share': 0.92, 'feed': 'https://ferme.example.net/feed'}])

    def test_drops_what_people_share_more_than_our_feeds(self):
        rows = [share('blog.example.net', user=f'u{i}') for i in range(12)]
        self.assertEqual(volume(rows, 10, 0.9), [])

    def test_drops_what_the_darklist_already_rejects_and_the_platforms(self):
        rows = [share('ferme.example.net', feed='f', authorized=False)] * 12 + [share('forge.example.org', feed='f')] * 12
        self.assertEqual(volume(rows, 10, 0.9), [])


class CandidatesTest(unittest.TestCase):
    def test_ranks_the_unjudged_domains_with_examples(self):
        rows = [dict(share('ferme.example.net', feed='f'), url='https://ferme.example.net/2026/11/une-ferme', title='Une ferme')] * 12 + [share('blog.example.net', user=f'u{i}') for i in range(11)] + \
            [share('quotidien.example.net')] * 30 + [share('connu.example.net')] * 20 + [share('ecarte.example.net', authorized=False)] * 20
        out = candidates(rows, {'connu.example.net'}, 10, 40)
        self.assertEqual([r['domain'] for r in out], ['ferme.example.net', 'blog.example.net'])
        self.assertEqual(out[0]['examples'], [{'title': 'Une ferme', 'url': 'https://ferme.example.net/2026/11/une-ferme', 'text': ''}])

    def test_skips_what_was_judged_in_the_last_six_months(self):
        text = '# jugés\nold.fr | sain | 2026-01-02\nrecent.fr | sain | 2026-10-01\nundated.fr | sain\n'
        self.assertEqual(skipped([text], datetime.date(2026, 11, 17)), {'recent.fr', 'undated.fr'})


class IsArticleTest(unittest.TestCase):
    def test_a_slug_at_the_root_is_an_article(self):
        self.assertTrue(is_article('https://www.ferme.example.net/un-acteur-pret-a-reprendre-son-role'))

    def test_home_and_sections_are_not(self):
        self.assertFalse(is_article('https://ferme.example.net/'))
        self.assertFalse(is_article('https://ferme.example.net/category/tech'))

    def test_a_short_path_with_an_id_is_an_article(self):
        self.assertTrue(is_article('https://news.org/a/123'))


class SamePageTest(unittest.TestCase):
    def test_a_decoy_text_does_not_match_the_shared_title(self):
        self.assertFalse(same_page('Your guide to astroturf fake anti-AI groups', 'Human bodies. O’Brien had drawn back for a long flexible.'))

    def test_the_article_matches_its_title(self):
        self.assertTrue(same_page('Your guide to astroturf fake anti-AI groups', 'Your guide to astroturf fake anti-AI groups – A Blog'))


class VerdictTest(unittest.TestCase):
    def answers(self, generated):
        return [{'generated': g, 'press_release': 0.1, 'affiliate': 0.1, 'disinformation': 0.0, 'depth': 0.5} for g in generated]

    def test_flags_a_question_most_articles_pass(self):
        self.assertEqual(verdict(self.answers([0.9, 0.8, 0.7, 0.3, 0.9, 0.8]))[2], ['generated'])

    def test_one_bad_article_does_not_flag_the_domain(self):
        self.assertEqual(verdict(self.answers([0.99, 0.99, 0.99, 0.1, 0.1, 0.1]))[2], [])


if __name__ == '__main__':
    unittest.main()
