"""A time in the question: "last week", "in March", read with no model, and what recall does with it. Run: brain test"""
import datetime
import json
import unittest

from support import TODAY, TempBrain, ago, page, run_brain, vaultlib

import timeref  # noqa: E402  (support puts engine/lib on the path)

D = datetime.date
WEDNESDAY = D(2026, 12, 16)


class TheWindow(unittest.TestCase):
    def read(self, text, today=WEDNESDAY):
        found = timeref.window(text, today)
        return found and (found[0].isoformat(), found[1].isoformat(), found[2])

    def test_each_form_is_read_as_the_days_it_names(self):
        for text, want in (
                ("what did I note today", ("2026-12-16", "2026-12-16", "today")),
                ("and Yesterday?", ("2026-12-15", "2026-12-15", "Yesterday")),
                ("what came in last week", ("2026-12-07", "2026-12-13", "last week")),       # Monday to Sunday
                ("this week so far", ("2026-12-14", "2026-12-16", "this week")),             # ends today
                ("last  month", ("2026-11-01", "2026-11-30", "last  month")),
                ("this month", ("2026-12-01", "2026-12-16", "this month")),
                ("last year", ("2025-01-01", "2025-12-31", "last year")),
                ("this year", ("2026-01-01", "2026-12-16", "this year")),
                ("what did I decide in March", ("2026-03-01", "2026-03-31", "in March")),
                ("notes of sept", ("2026-09-01", "2026-09-30", "of sept")),
                ("March 2025 only", ("2025-03-01", "2025-03-31", "March 2025")),
                ("on 2026-11-03", ("2026-11-03", "2026-11-03", "2026-11-03")),
                ("in 2026-11", ("2026-11-01", "2026-11-30", "2026-11")),
                ("during 2025", ("2025-01-01", "2025-12-31", "during 2025")),
                ("since 2026-11-01", ("2026-11-01", "2026-12-16", "since 2026-11-01")),
                ("since last week", ("2026-12-07", "2026-12-16", "since last week")),
                ("between 2026-11-01 and 2026-11-10", ("2026-11-01", "2026-11-10", "between 2026-11-01 and 2026-11-10")),
                ("from 2026-11-10 to 2026-11-01", ("2026-11-01", "2026-11-10", "from 2026-11-10 to 2026-11-01")),
                ("from March to May", ("2026-03-01", "2026-05-31", "from March to May")),
                ("in 2027", ("2027-01-01", "2027-12-31", "in 2027"))):               # all ahead: left as it is
            self.assertEqual(self.read(text), want, text)

    def test_a_month_or_a_year_alone_must_be_asked_as_one(self):
        for text in ("what may change", "march on", "the 2026 plan", "how do I study", ""):
            self.assertIsNone(self.read(text), text)

    def test_a_month_not_begun_this_year_is_last_year_s_and_january_looks_back_to_december(self):
        self.assertEqual(self.read("in May", today=D(2026, 2, 10))[:2], ("2025-05-01", "2025-05-31"))
        self.assertEqual(self.read("last month", today=D(2026, 1, 5))[:2], ("2025-12-01", "2025-12-31"))

    def test_a_question_asks_for_a_list_only_when_nothing_but_the_doing_is_left(self):
        stop = vaultlib.STOP_WORDS
        self.assertTrue(timeref.listing("What did I read last week?", "last week", stop))
        self.assertTrue(timeref.listing("show me everything added in March", "in March", stop))
        self.assertFalse(timeref.listing("what did I read about spacing last week", "last week", stop))
        self.assertFalse(timeref.listing("why do I lose what I learned last week", "last week", stop))


class InRecall(TempBrain):
    """The pages that came in at the time a question names: listed when it asks for them, lifted when reached."""

    def setUp(self):
        super().setUp()
        for name, title, body, days in (("cards", "Card decks", "A post on spaced card decks.", 3),
                                        ("cram", "Cramming", "A post on cramming before a test.", 4),
                                        ("old-talk", "Old talk", "A talk on spaced card decks.", 60)):
            self.write(f"cortex/episodes/{name}.md", page("episode", body + "\n", title=title, summary=body,
                                                          created=ago(days), updated=ago(days)))
        self.write("cortex/concepts/spacing.md", page("concept", "Spaced card decks beat cramming.\n", title="Spacing",
                                                      status="established", created=ago(90), updated=ago(90)))

    def recall(self, question, **tuning):
        return [(r["page"].stem, "dated" in r["flags"])
                for r in vaultlib.Vault(self.root, today=TODAY, tuning=tuning).recall(question, abstain=True)]

    def test_a_question_that_asks_what_came_in_lists_it_and_does_not_abstain(self):
        # TODAY is a Saturday: "this week" runs from Monday, 5 days back, so the two posts are in it, the talk not.
        self.assertEqual(sorted(self.recall("what did I read this week")), [("cards", True), ("cram", True)])
        self.assertEqual(self.recall("what did I read this week", time_seed=0.0, time_boost=0.0), [])  # switched off

    def test_a_question_about_a_topic_is_searched_as_asked_and_the_dated_pages_it_reaches_are_lifted(self):
        asked = self.recall("spaced card decks this week")
        self.assertIn(("old-talk", False), asked)                     # the words still reach the old talk
        self.assertEqual(asked[0], ("cards", True))                   # and the post of this week leads
        plain = self.recall("spaced card decks this week", time_boost=0.0, time_seed=0.0)
        self.assertEqual({stem for stem, _ in asked}, {stem for stem, _ in plain})

    def test_a_time_in_which_nothing_came_in_changes_nothing(self):
        self.assertEqual(self.recall("spaced card decks in 2020"), self.recall("spaced card decks in 2020", time_boost=0.0,
                                                                                time_seed=0.0))
        self.assertFalse(any(dated for _, dated in self.recall("spaced card decks in 2020")))

    def test_the_command_says_which_window_it_read(self):
        r = run_brain(self.root, "recall", "what did I read this week", today=TODAY)
        self.assertIn('\n  dated 2026-09-28 to 2026-10-03 ("this week"): 2 episodes or decisions came in then, flagged '
                      "dated\n", r.stdout)
        found = json.loads(run_brain(self.root, "recall", "what did I read this week", "--json", today=TODAY).stdout)
        self.assertEqual(found["window"], {"from": "2026-09-28", "to": "2026-10-03", "read": "this week", "pages": 2})
        self.assertNotIn("window", json.loads(run_brain(self.root, "recall", "spaced card decks", "--json",
                                                        today=TODAY).stdout))
        one = run_brain(self.root, "recall", "what did I read on " + ago(3), today=TODAY).stdout
        self.assertIn(": 1 episode or decision came in then, flagged dated", one)
