import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

from due import done, due, records

FRIDAY = date(2026, 11, 20)


class DueTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def routine(self, slug, when, last=None, model="sonnet", effort=None):
        folder = self.root / slug
        folder.mkdir()
        extra = f"effort: {effort}\n" if effort else ""
        (folder / "PROMPT.md").write_text(f"---\nwhen: {when}\nmodel: {model}\n{extra}---\n\n# {slug}\n")
        if last:
            (folder / "last_run").write_text(f"{last}\n")

    def test_weekly_routine_runs_on_its_day(self):
        self.routine("dmarc", "vendredi", "2026-11-13T04:45:44Z")
        self.assertEqual(due(self.root, FRIDAY), [("dmarc", "sonnet", None)])

    def test_weekly_routine_waits_on_other_days(self):
        self.routine("dmarc", "vendredi", "2026-11-13T04:45:44Z")
        self.assertEqual(due(self.root, date(2026, 11, 19)), [])

    def test_missed_day_is_caught_up_the_next_day(self):
        self.routine("dmarc", "vendredi", "2026-11-13T04:45:44Z")
        self.assertEqual(due(self.root, date(2026, 11, 21)), [("dmarc", "sonnet", None)])

    def test_routine_already_run_today_is_not_due_again(self):
        self.routine("dmarc", "vendredi", "2026-11-20T02:40:00Z")
        self.assertEqual(due(self.root, FRIDAY), [])

    def test_last_run_is_dated_in_paris(self):
        self.routine("sourcing", "chaque jour", "2026-11-19T23:30:00Z", model="opus")
        self.assertEqual(due(self.root, FRIDAY), [])

    def test_several_days_and_order_by_slug(self):
        self.routine("sourcing", "chaque jour", "2026-11-19T02:41:00Z", model="opus")
        self.routine("emails-en-attente", "lundi et jeudi", "2026-11-16T04:50:00Z")
        self.assertEqual(
            due(self.root, FRIDAY), [("emails-en-attente", "sonnet", None), ("sourcing", "opus", None)]
        )

    def test_never_run_routine_runs_at_the_next_wake(self):
        self.routine("emails-en-attente", "lundi, jeudi")
        self.assertEqual(due(self.root, FRIDAY), [("emails-en-attente", "sonnet", None)])

    def test_bad_front_matter_is_refused(self):
        self.routine("dmarc", "vendredy")
        with self.assertRaisesRegex(ValueError, "unknown day"):
            due(self.root, FRIDAY)

    def test_unknown_model_is_refused(self):
        self.routine("dmarc", "vendredi", model="gpt")
        with self.assertRaisesRegex(ValueError, "model must be"):
            due(self.root, FRIDAY)

    def test_effort_is_given_when_declared(self):
        self.routine("dmarc", "vendredi", model="opus", effort="high")
        self.assertEqual(due(self.root, FRIDAY), [("dmarc", "opus", "high")])

    def test_unknown_effort_is_refused(self):
        self.routine("dmarc", "vendredi", model="opus", effort="extreme")
        with self.assertRaisesRegex(ValueError, "effort must be"):
            due(self.root, FRIDAY)

    def test_malformed_last_run_is_refused(self):
        self.routine("dmarc", "vendredi", "Dernier passage : 2026-11-13T04:45:44Z")
        with self.assertRaisesRegex(ValueError, "one UTC timestamp"):
            due(self.root, FRIDAY)

    def test_done_routine_is_not_due_again_the_same_day(self):
        self.routine("sourcing", "chaque jour", model="opus")
        done(self.root, "sourcing", datetime(2026, 11, 20, 2, 41, 7, tzinfo=timezone.utc))
        stamp = (self.root / "sourcing" / "last_run").read_text()
        self.assertEqual(stamp, "2026-11-20T02:41:07Z\n")
        self.assertEqual(due(self.root, FRIDAY), [])
        self.assertEqual(due(self.root, date(2026, 11, 21)), [("sourcing", "opus", None)])

    def test_records_name_every_routine_due_or_not_in_the_order_of_the_page(self):
        self.routine("dmarc", "vendredi", "2026-11-20T02:40:00Z")
        self.routine("production", "dimanche", model="opus", effort="high")
        self.assertEqual(
            records(self.root),
            [{"id": "dmarc", "title": "dmarc", "when": "vendredi", "order": 0},
             {"id": "production", "title": "production", "when": "dimanche", "order": 1}],
        )

    def test_done_refuses_an_unknown_routine(self):
        with self.assertRaisesRegex(ValueError, "no routine"):
            done(self.root, "sourcing", datetime(2026, 11, 20, tzinfo=timezone.utc))


if __name__ == "__main__":
    unittest.main()
