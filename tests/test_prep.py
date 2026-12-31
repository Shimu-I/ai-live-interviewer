"""The preparation questions fit the interviewer's topics: python -m unittest tests.test_prep"""
import re
import unittest
from pathlib import Path

from app.services import prep
from app.services.roles import BEHAVIORAL, HR, ROLES, topics_for
from app.voice.director import make_plan


class Prep(unittest.TestCase):
    def test_every_topic_has_a_question(self):
        self.assertEqual(set(prep.QUESTIONS), {r.id for r in ROLES})
        for role in ROLES:
            self.assertEqual(len(prep.QUESTIONS[role.id]), len(role.topics), role.id)
        self.assertEqual((len(prep.BEHAVIORAL), len(prep.HR)), (len(BEHAVIORAL), len(HR)))

    def test_every_question_is_whole_and_has_a_source(self):
        for name, asked in [*prep.QUESTIONS.items(), ("behavioral", prep.BEHAVIORAL), ("hr", prep.HR)]:
            self.assertEqual(len({q.short for q in asked}), len(asked), name)
            for q in asked:
                self.assertTrue(8 < len(q.question) <= 110 and q.question[-1] in "?.", q.question)
                self.assertTrue(len(q.points) == 3 and all(0 < len(p) <= 40 for p in q.points), q.question)
                self.assertLessEqual(len(q.short), 16, q.short)
                self.assertIn(q.source, prep.SOURCES)

    def test_every_role_and_topic_has_an_icon(self):
        parts = Path(__file__).resolve().parents[1] / "frontend" / "src" / "components"
        named = set(re.findall(r'"([^"]+)": [A-Z]', (parts / "topicIcons.tsx").read_text() + (parts / "roleIcons.tsx").read_text()))
        used = {q.short for asked in [*prep.QUESTIONS.values(), prep.BEHAVIORAL, prep.HR] for q in asked} | set(prep.QUESTIONS)
        self.assertEqual(used - named, set())

    def test_every_source_is_used_and_is_a_link(self):
        used = {q.source for asked in [*prep.QUESTIONS.values(), prep.BEHAVIORAL, prep.HR] for q in asked}
        self.assertEqual(used, set(prep.SOURCES))
        self.assertTrue(all(x.url.startswith("https://") for x in prep.SOURCES.values()))

    def test_a_long_interview_has_enough_to_talk_about(self):
        for kind in ("MIXED", "TECHNICAL", "BEHAVIORAL", "HR"):
            plan = make_plan("Data Scientist", kind, 90 * 60)
            self.assertGreaterEqual(len(plan), 15, kind)
            self.assertEqual(len(plan), len(set(plan)), kind)

    def test_a_short_one_keeps_to_its_kind(self):
        self.assertEqual(topics_for("Data Scientist", "HR")[:8], list(HR))
        self.assertTrue(set(make_plan("Data Scientist", "TECHNICAL", 15 * 60)[1:]) <= set(ROLES[3].topics))


if __name__ == "__main__":
    unittest.main()
