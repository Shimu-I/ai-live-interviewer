import unittest
from datetime import datetime, timedelta

from app.services.analytics import summarize, score_class, duration_label
from app.services.transcript_export import to_markdown, to_text

NOW = datetime(2026, 11, 28, 12, 0, 0)


def row(i, role, status, days_ago, minutes, score=None, cats=None, weak=None, tips=None):
    return {
        "id": f"i{i}", "job_role": role, "interview_type": "MIXED", "status": status,
        "when": NOW - timedelta(days=days_ago), "actual_duration": minutes * 60 if minutes else None,
        "eval_status": "COMPLETED" if score is not None else None, "overall_score": score,
        "category_scores": cats or {}, "strengths": ["Clear"], "weaknesses": weak or [], "tips": tips or [],
    }


ROWS = [
    row(1, "Data Scientist", "COMPLETED", 10, 10, 50, {"communication": 60, "problem_solving": 40}, ["Vague answers"], ["Use STAR"]),
    row(2, "Data Scientist", "COMPLETED", 5, 10, 60, {"communication": 70, "problem_solving": 50}, ["vague answers", "No metrics"], ["Quantify results"]),
    row(3, "Software Engineer", "QUIT", 1, 3),
    row(4, "Software Engineer", "COMPLETED", 0, 20, 80, {"communication": 90, "problem_solving": 60}, [], ["Use STAR"]),
    row(5, "Software Engineer", "CREATED", 0, None),
]


class Summary(unittest.TestCase):
    def setUp(self):
        self.d = summarize(ROWS, now=NOW)

    def test_totals_ignore_not_started(self):
        self.assertEqual(self.d["totals"]["given"], 4)
        self.assertEqual(self.d["totals"]["completed"], 3)
        self.assertEqual(self.d["totals"]["quit"], 1)
        self.assertEqual(self.d["completion_rate"], 75)

    def test_minutes(self):
        self.assertEqual(self.d["minutes_total"], 43.0)

    def test_scores_and_trend(self):
        s = self.d["scores"]
        self.assertEqual((s["avg"], s["best"], s["latest"], s["count"]), (63, 80, 80, 3))
        self.assertEqual(s["trend"], 30.0)  # 80 - 50 with only three evaluated interviews
        self.assertEqual([p["score"] for p in self.d["score_history"]], [50, 60, 80])

    def test_weakest_category_first(self):
        self.assertEqual(self.d["categories"][0]["key"], "problem_solving")
        self.assertEqual(self.d["categories"][0]["avg"], 50)
        self.assertEqual(self.d["weakest"][0], "Problem solving")

    def test_weaknesses_tips_deduped_newest_first(self):
        self.assertEqual(self.d["weaknesses"], ["vague answers", "No metrics"])  # row 2 (newer) first, dup removed
        self.assertEqual(self.d["tips"], ["Use STAR", "Quantify results"])

    def test_roles(self):
        roles = {r["role"]: r for r in self.d["roles"]}
        self.assertEqual(roles["Software Engineer"]["count"], 2)
        self.assertEqual(roles["Data Scientist"]["avg_score"], 55)

    def test_activity_and_streak(self):
        a = self.d["activity"]
        self.assertEqual(len(a["days"]), 14)
        self.assertEqual(a["streak"], 2)  # today + yesterday
        self.assertEqual(a["week_interviews"], 3)

    def test_history_filter(self):
        quit_only = summarize(ROWS, now=NOW, status_filter="quit")
        self.assertEqual([h["id"] for h in quit_only["history"]], ["i3"])
        self.assertEqual(len(summarize(ROWS, now=NOW)["history"]), 5)

    def test_timezone_shifts_days(self):
        late = [row(9, "X", "COMPLETED", 0, 5, 70)]
        late[0]["when"] = datetime(2026, 11, 27, 20, 0, 0)  # 20:00 UTC
        east = summarize(late, tz_offset_minutes=-360, now=datetime(2026, 11, 28, 2, 0, 0))  # Dhaka: UTC+6
        self.assertEqual(east["activity"]["days"][-1]["count"], 1)  # counted on the 28th local day

    def test_empty(self):
        d = summarize([], now=NOW)
        self.assertFalse(d["has_data"])
        self.assertEqual(d["scores"]["avg"], None)

    def test_helpers(self):
        self.assertEqual(score_class(80), "score-high")
        self.assertEqual(score_class(60), "score-mid")
        self.assertEqual(score_class(20), "score-low")
        self.assertEqual(duration_label(600), "10 min")
        self.assertEqual(duration_label(45), "45 s")
        self.assertEqual(duration_label(None), "—")


class Export(unittest.TestCase):
    META = {"role": "Data Scientist", "type": "Mixed", "difficulty": "Adaptive", "planned_minutes": 10,
            "date": "28 Nov 2026", "status": "Completed"}
    MSGS = [("AI", "Tell me about yourself."), ("USER", "I am a student.")]

    def test_markdown(self):
        md = to_markdown(self.META, self.MSGS)
        self.assertIn("### AI Interviewer\n\nTell me about yourself.", md)
        self.assertIn("### Candidate\n\nI am a student.", md)

    def test_text(self):
        txt = to_text(self.META, self.MSGS)
        self.assertIn("AI INTERVIEWER:\n\nTell me about yourself.", txt)
        self.assertIn("CANDIDATE:", txt)


if __name__ == "__main__":
    unittest.main()
