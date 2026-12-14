import unittest
from datetime import datetime, timezone

from check import Refused, run

NOW = datetime(2026, 11, 24, 2, 40, tzinfo=timezone.utc)
TABLE = "<style>.t{color:var(--fg)}</style><table class=t><tr><td>Marc</td><td>12 nov.</td></tr></table>"


class CheckTest(unittest.TestCase):
    def test_a_message_becomes_the_run_of_the_day_in_paris(self):
        doc_id, doc = run("citation", NOW, "act", "Marc ne  répond pas.", TABLE)
        self.assertEqual(doc_id, "citation-2026-11-24")
        self.assertEqual(doc, {"routine": "citation", "date": "2026-11-24", "at": "2026-11-24T02:40:00Z",
                               "level": "act", "gist": "Marc ne répond pas.", "html": TABLE})

    def test_a_silent_run_says_nothing(self):
        self.assertEqual(run("citation", NOW, "silent")[1]["gist"], None)
        with self.assertRaises(Refused):
            run("citation", NOW, "silent", "Rien.")

    def test_what_the_reader_must_do_needs_a_body(self):
        for level in ("act", "urgent"):
            with self.assertRaisesRegex(Refused, "--body"):
                run("citation", NOW, level, "Le disque passe 90 %.")
        self.assertIsNone(run("citation", NOW, "read", "« Retranchez. »")[1]["html"])

    def test_a_gist_holds_in_two_hundred_characters(self):
        with self.assertRaisesRegex(Refused, "200"):
            run("citation", NOW, "read", "x" * 201)

    def test_a_failed_run_says_where_it_stopped(self):
        self.assertEqual(run("citation", NOW, "failed", "Gmail ne répond pas.")[1]["level"], "failed")
        with self.assertRaises(Refused):
            run("citation", NOW, "failed")

    def test_a_run_belongs_to_a_routine_of_the_repository(self):
        with self.assertRaisesRegex(Refused, "aucune routine"):
            run("relances", NOW, "silent")

    def test_a_body_loads_and_runs_nothing(self):
        for bad in ('<script>alert(1)</script>', '<img src="https://x.io/a.png">', '<a onclick="x()">x</a>',
                    '<style>@import "https://x.io/a.css";</style>', '<div style="background:url(https://x.io/a)">',
                    '<html><body>x</body></html>', '<img src="data:image/svg+xml;base64,AAAA">', '<style>p{}</style>'):
            with self.assertRaises(Refused):
                run("citation", NOW, "act", "Le disque passe 90 %.", bad)
        ok = ('<p>Voir <a href="https://example.com/notes">les notes</a>.</p><svg><rect style="fill:url(#g)"/></svg>'
              '<a href="https://www.youtube.com/watch?v=x"><img src="data:image/jpeg;base64,/9j/AA==" alt="x"></a>')
        self.assertEqual(run("citation", NOW, "act", "Le disque passe 90 %.", ok)[1]["html"], ok)

    def test_a_chart_is_a_vega_lite_spec_that_carries_its_data(self):
        spec = '{"data":{"values":[{"j":"lun.","m":71}]},"mark":"line","encoding":{"x":{"field":"j"},"y":{"field":"m"}}}'
        ok = f'<p>La mémoire monte.</p><script type="application/vnd.vegalite+json">{spec}</script>'
        self.assertEqual(run("citation", NOW, "read", "La mémoire monte.", ok)[1]["html"], ok)
        for bad, why in (('{"data":{"url":"https://x.io/d.csv"},"mark":"bar"}', "URL"), ('{"mark":', "JSON"),
                         ('[1, 2]', "objet")):
            with self.assertRaisesRegex(Refused, why):
                run("citation", NOW, "read", "La mémoire monte.",
                    f'<p>x</p><script type="application/vnd.vegalite+json">{bad}</script>')
        with self.assertRaisesRegex(Refused, "aucun texte"):
            run("citation", NOW, "read", "La mémoire monte.", f'<script type="application/vnd.vegalite+json">{spec}</script>')
        with self.assertRaisesRegex(Refused, "script"):
            run("citation", NOW, "read", "x", '<p>x</p><script type="application/vnd.vegalite+json" src="https://x.io/a.js"></script>')

    def test_a_diagram_is_dot_source(self):
        ok = ('<p>La chaîne casse à SQS.</p><script type="text/vnd.graphviz">digraph {\n  collecte -> SNS -> SQS\n'
              '  SQS -> collecte [label="−"]\n}</script>')
        self.assertEqual(run("citation", NOW, "read", "La chaîne casse à SQS.", ok)[1]["html"], ok)
        for bad in ('  ', 'flowchart LR\n  A --> B'):
            with self.assertRaisesRegex(Refused, "digraph"):
                run("citation", NOW, "read", "x", f'<p>x</p><script type="text/vnd.graphviz">{bad}</script>')
        with self.assertRaisesRegex(Refused, "DOT"):
            run("citation", NOW, "read", "x", '<p>x</p><script type="text/x-mermaid">flowchart LR\n  A --> B</script>')
        with self.assertRaisesRegex(Refused, "script"):
            run("citation", NOW, "read", "x", '<p>x</p><script type="text/vnd.graphviz" src="https://x.io/a.js"></script>')

    def test_an_interactive_figure_carries_its_own_code(self):
        play = ('<template data-play data-height="300"><canvas></canvas><style>canvas{width:100%}</style>'
                '<script>const c=document.querySelector("canvas");if(1<2){c.width=300}</script></template>')
        ok = '<p>Un jeu pour la pause.</p>' + play
        self.assertEqual(run("citation", NOW, "read", "Un jeu pour la pause.", ok)[1]["html"], ok)
        with self.assertRaisesRegex(Refused, "aucun texte"):
            run("citation", NOW, "read", "x", play)
        with self.assertRaisesRegex(Refused, "vide"):
            run("citation", NOW, "read", "x", '<p>x</p><template data-play> </template>')
        with self.assertRaisesRegex(Refused, "script"):
            run("citation", NOW, "read", "x", '<p>x</p><template><script>x()</script></template>')


if __name__ == "__main__":
    unittest.main()
