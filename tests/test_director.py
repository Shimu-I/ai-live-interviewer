import unittest

from app.services.grounding import best_chunk, chunks
from app.services.roles import ROLES, topics_for
from app.voice.director import OPENING, Director, make_plan, strength_of

STRONG = ("We picked gradient boosting instead of a neural network because the data was small, about 20,000 rows, and it trained in "
          "4 minutes. For example, when recall dropped to 71 percent we looked at the features, which meant dropping two that leaked "
          "the answer, and after that it held up on the next month of data.")
RESUME = """Machine Learning Engineer, TeleCo, 2024 to 2026
- Built a churn model with XGBoost, recall 82% on a held-out month
- Deployed it behind a FastAPI service with Docker and Kubernetes
- Mentored two interns
Education: BSc Computer Science"""


class Plan(unittest.TestCase):
    def test_every_role_has_enough_topics(self):
        self.assertEqual(sum(r.group.startswith("AI") for r in ROLES), 7)
        for role in ROLES:
            self.assertEqual(len(set(role.topics)), 8, role.title)
            for kind in ("TECHNICAL", "HR", "BEHAVIORAL", "MIXED", "CUSTOM"):
                self.assertGreaterEqual(len(topics_for(role.title, kind)), 8)

    def test_plan_grows_with_the_time(self):
        self.assertEqual(len(make_plan("AI Engineer", "MIXED", 60)), 2)
        self.assertEqual(len(make_plan("AI Engineer", "MIXED", 600)), 5)
        self.assertEqual(make_plan("Beekeeper", "TECHNICAL", 600)[0], OPENING)


class Direction(unittest.TestCase):
    def director(self, **kw):
        return Director([OPENING, "putting a model into production", "handling imbalanced or messy data"], [], "ADAPTIVE", **kw)

    def test_digs_then_moves_on(self):
        d = self.director()
        self.assertIn("Follow up", d.direct("I have worked on churn models at a phone company for two years now.", 400))
        notes = [d.direct("I have worked on churn models at a phone company for two years now.", 300) for _ in range(3)]
        self.assertTrue(any("Change the subject" in n for n in notes))
        self.assertEqual(d.done, [OPENING])

    def test_two_blanks_move_on(self):
        d = self.director()
        self.assertIn("don't know", d.direct("I don't know, sorry.", 900))
        self.assertIn("Change the subject", d.direct("I'm not sure either.", 900))

    def test_answers_a_question_without_counting_it(self):
        d = self.director()
        self.assertIn("They asked you", d.direct("Sorry, could you repeat that?", 900))
        self.assertEqual(d.follow_ups, 0)

    def test_difficulty_follows_the_answers(self):
        d = self.director()
        d.direct(STRONG, 2000)
        self.assertIn("harder", d.direct(STRONG, 2000))
        weak = self.director()
        weak.direct("Yes.", 2000)
        self.assertIn("simple", weak.direct("No.", 2000))
        self.assertEqual([strength_of(STRONG), strength_of("Yes."), strength_of("I trained a model on sales data last year at work.")], [1, -1, 0])

    def test_links_to_the_resume(self):
        d = self.director(resume=RESUME)
        note = d._next_topic()
        self.assertIn("Docker", note)
        self.assertEqual(d.basis["source"], "resume")

    def test_never_runs_dry(self):
        d = Director([OPENING], [], "EASY")
        for _ in range(12):
            self.assertTrue(d.direct("I worked on several different things at that company over time.", 100))


class Grounding(unittest.TestCase):
    def test_picks_the_right_piece_or_none(self):
        self.assertIn("XGBoost", best_chunk("choosing a metric and validating a model", RESUME.replace("\n", "\n\n")))
        self.assertIsNone(best_chunk("handling several languages", RESUME))
        self.assertIsNone(best_chunk("caching", ""))
        self.assertTrue(all(len(c) <= 600 for c in chunks("word " * 1000)))


if __name__ == "__main__":
    unittest.main()
