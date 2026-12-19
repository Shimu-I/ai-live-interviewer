import math
import unittest
from datetime import datetime, timedelta

from app.services.analytics import (
    build_insights, build_radar, classify, next_goal, short, summarize,
)

# Real feedback sentences, as the AI wrote them for one user's interviews.
W1 = "Your answers were very brief and lacked specific examples or details, making it difficult to assess your skills."
W2 = "You struggled to elaborate on your points, particularly when asked to finish your last point, and seemed to run out of steam."
W3 = "Your responses were somewhat superficial and lacked depth or insight, which is a concern for a machine learning engineer role."
W4 = "You failed to provide any concrete evidence or examples to support your claims, which is an important aspect of demonstrating expertise."
W5 = "failed to provide specific examples or evidence of their skills"
W6 = "answer was not well-structured"
T1 = "Practice providing more detailed and specific examples to illustrate your skills and experience."
T2 = "Work on structuring your answers to clearly convey your thoughts"
S1 = "You provided a clear and concise summary of your educational background, highlighting your major in data science."
S2 = "Your answers were generally well-structured and easy to follow, with a clear beginning, middle, and end."
S3 = "You showed enthusiasm for applying your skills in a real-world setting."

NOW = datetime(2026, 12, 5, 12, 0, 0)


def row(i, days_ago, score, cats, weak=(), tips=(), strengths=()):
    return {"id": f"i{i}", "job_role": "Machine Learning Engineer", "interview_type": "MIXED", "status": "COMPLETED",
            "when": NOW - timedelta(days=days_ago), "actual_duration": 600, "eval_status": "COMPLETED",
            "overall_score": score, "category_scores": cats, "weaknesses": list(weak), "tips": list(tips),
            "strengths": list(strengths)}


def cats(c, r, p, s, e):
    return {"communication": c, "role_knowledge": r, "problem_solving": p, "structure_clarity": s, "examples_evidence": e}


class Classify(unittest.TestCase):
    def test_real_feedback_lands_in_the_right_theme(self):
        self.assertEqual(classify(W1), "examples")
        self.assertEqual(classify(W2), "depth")
        self.assertEqual(classify(W3), "depth")
        self.assertEqual(classify(W4), "examples")
        self.assertEqual(classify(W5), "examples")
        self.assertEqual(classify(W6), "structure")
        self.assertEqual(classify(T1), "examples")
        self.assertEqual(classify("Completely unrelated sentence about lunch"), "other")

    def test_short_keeps_short_text_and_cuts_long_text_cleanly(self):
        self.assertEqual(short("Short sentence."), "Short sentence.")
        cut = short(W1, 60)
        self.assertTrue(cut.endswith("…") and len(cut) <= 61, cut)
        self.assertNotIn("  ", cut)
        self.assertEqual(short("word " * 50, 20).count("…"), 1)

    def test_goals_are_the_next_milestone(self):
        self.assertEqual([next_goal(x) for x in (10, 59, 60, 74, 75, 89, 90, 100)], [60, 60, 75, 75, 90, 90, 100, 100])


class Insights(unittest.TestCase):
    def setUp(self):
        self.rows = [
            row(1, 9, 50, cats(60, 55, 40, 60, 45), weak=[W1, W3], tips=[T1], strengths=[S1]),
            row(2, 5, 55, cats(65, 55, 45, 58, 50), weak=[W2, W4], tips=[T2], strengths=[S1, S2]),
            row(3, 1, 62, cats(70, 60, 50, 66, 55), weak=[W5, W6], tips=[T1], strengths=[S3]),
        ]
        self.d = summarize(self.rows, now=NOW)["insights"]

    def test_recurring_issues_are_counted_per_interview(self):
        themes = {t["key"]: t for t in self.d["themes"]}
        self.assertEqual(themes["examples"]["interviews"], 3)      # in all three reports
        self.assertEqual(themes["examples"]["pct"], 100)
        self.assertEqual(themes["depth"]["interviews"], 2)
        self.assertEqual(themes["structure"]["interviews"], 1)
        self.assertEqual(self.d["themes"][0]["key"], "examples")   # most frequent first
        self.assertEqual(self.d["themes"][1]["key"], "depth")

    def test_cards_have_short_headlines_and_one_default_tip(self):
        top = self.d["themes"][0]
        self.assertLessEqual(len(top["headline"]), 96)
        self.assertTrue(top["tip"])
        self.assertGreaterEqual(len(top["issues"]), 2)             # the full sentences stay available
        self.assertEqual(top["tips"], [T1])                        # duplicates removed

    def test_at_most_four_cards(self):
        self.assertLessEqual(len(self.d["themes"]), 4)

    def test_focus_plan_lists_the_three_weakest_skills_with_goals(self):
        plan = self.d["focus_plan"]
        self.assertEqual([p["key"] for p in plan], ["problem_solving", "examples_evidence", "role_knowledge"])
        self.assertEqual([p["avg"] for p in plan], [45, 50, 57])
        self.assertEqual([p["goal"] for p in plan], [60, 60, 60])
        self.assertEqual(plan[0]["gap"], 15)
        self.assertTrue(all(p["action"] for p in plan))

    def test_strength_chips_count_interviews_not_sentences(self):
        chips = {c["label"]: c["count"] for c in self.d["strength_chips"]}
        self.assertEqual(chips["Clear communication"], 2)          # S1 appears in two reports
        self.assertEqual(chips["Clear structure"], 1)

    def test_skills_at_or_above_90_need_no_focus(self):
        strong = [row(1, 1, 95, cats(95, 92, 91, 99, 94))]
        self.assertEqual(summarize(strong, now=NOW)["insights"]["focus_plan"], [])

    def test_nothing_evaluated_gives_empty_insights(self):
        d = summarize([], now=NOW)["insights"]
        self.assertEqual((d["themes"], d["focus_plan"], d["strength_chips"], d["radar"]), ([], [], [], None))

    def test_unclassifiable_feedback_is_not_lost(self):
        only_other = [row(1, 1, 60, cats(60, 60, 60, 60, 60), weak=["Seemed distracted by lunch plans"])]
        d = summarize(only_other, now=NOW)["insights"]
        self.assertEqual(d["themes"], [])
        self.assertEqual(d["other_issues"], ["Seemed distracted by lunch plans"])


class Radar(unittest.TestCase):
    AVG = {"communication": 70, "role_knowledge": 55, "problem_solving": 40, "structure_clarity": 65, "examples_evidence": 100}

    def test_geometry_is_inside_the_canvas_and_matches_the_scores(self):
        r = build_radar(self.AVG)
        self.assertEqual(len(r["rings"]), 4)
        self.assertEqual(len(r["poly"].split()), 5)
        self.assertEqual(len(r["dots"]), 5)
        self.assertEqual(len(r["labels"]), 5)
        for x, y in (p.split(",") for p in r["poly"].split()):
            self.assertTrue(0 <= float(x) <= 300 and 0 <= float(y) <= 270)
        for lab in r["labels"]:
            self.assertTrue(0 <= lab["x"] <= 300 and 0 <= lab["y"] <= 270, lab)
        # the 100-point skill sits on the outer ring, 82 units from the centre
        dist = lambda d: math.hypot(d["x"] - r["cx"], d["y"] - r["cy"])
        self.assertAlmostEqual(dist(r["dots"][4]), 82, delta=0.2)
        self.assertAlmostEqual(dist(r["dots"][2]), 82 * 0.40, delta=0.2)
        self.assertIsNone(r["latest_poly"])

    def test_first_axis_points_straight_up(self):
        r = build_radar(self.AVG)
        self.assertAlmostEqual(r["axes"][0]["x"], r["cx"], delta=0.1)
        self.assertLess(r["axes"][0]["y"], r["cy"])

    def test_latest_polygon_appears_when_there_are_two_or_more_reports(self):
        rows = [row(1, 5, 50, cats(60, 55, 40, 60, 45)), row(2, 1, 60, cats(70, 60, 50, 66, 55))]
        r = summarize(rows, now=NOW)["insights"]["radar"]
        self.assertIsNotNone(r["latest_poly"])
        self.assertEqual(len(r["legend"]), 5)

    def test_too_few_axes_gives_no_radar(self):
        self.assertIsNone(build_radar({"communication": 50, "role_knowledge": 60}))


if __name__ == "__main__":
    unittest.main()
