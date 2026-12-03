import json
import unittest

from app.services.metrics import compute_speaking_metrics, is_real_answer, NO_SPEECH
from app.services.eval_parse import parse_evaluation, format_transcript, build_eval_messages, CATEGORY_KEYS


class Metrics(unittest.TestCase):
    def test_counts_words_and_fillers(self):
        m = compute_speaking_metrics(["Um I built a web app, you know, basically for ordering food.", "I like Python."])
        self.assertEqual(m["answers_given"], 2)
        self.assertEqual(m["filler_total"], 3)  # um + you know + basically
        self.assertEqual(m["filler_breakdown"]["um"], 1)
        self.assertEqual(m["longest_answer_words"], 12)

    def test_no_speech_is_not_an_answer(self):
        self.assertFalse(is_real_answer(NO_SPEECH))
        m = compute_speaking_metrics([NO_SPEECH, "Hello there everyone"])
        self.assertEqual(m["answers_given"], 1)
        self.assertEqual(m["skipped_answers"], 1)

    def test_empty(self):
        m = compute_speaking_metrics([])
        self.assertEqual(m["total_words"], 0)
        self.assertEqual(m["avg_words_per_answer"], 0)


GOOD = {
    "overall_score": 72,
    "category_scores": {"communication": 80, "role_knowledge": "65", "problem_solving": 70,
                        "structure_clarity": 75, "examples_evidence": 60},
    "summary": "Solid interview.",
    "strengths": ["Clear explanations", "clear explanations", "Good Python"],
    "weaknesses": ["Little depth on SQL"],
    "improvement_tips": ["Practice STAR answers"],
    "question_feedback": [{"question": "Tell me about yourself", "answer_summary": "Student", "feedback": "Add detail", "score": 70}],
}


class EvalParse(unittest.TestCase):
    def test_parses_clean_json_and_dedupes(self):
        r = parse_evaluation(json.dumps(GOOD))
        self.assertEqual(r["overall_score"], 72)
        self.assertEqual(r["category_scores"]["role_knowledge"], 65)
        self.assertEqual(r["strengths"], ["Clear explanations", "Good Python"])
        self.assertEqual(r["question_feedback"][0]["score"], 70)

    def test_parses_json_inside_code_fence_and_chatter(self):
        raw = "Sure! Here you go:\n```json\n" + json.dumps(GOOD) + "\n```\nHope that helps."
        self.assertEqual(parse_evaluation(raw)["overall_score"], 72)

    def test_clamps_and_fills_missing(self):
        r = parse_evaluation(json.dumps({"overall_score": "150/100", "category_scores": {"communication": -5}}))
        self.assertEqual(r["overall_score"], 100)
        self.assertEqual(r["category_scores"]["communication"], 0)
        for key in CATEGORY_KEYS:
            self.assertIn(key, r["category_scores"])
        self.assertEqual(r["strengths"], [])

    def test_overall_derived_from_categories_when_missing(self):
        r = parse_evaluation(json.dumps({"category_scores": {"communication": 80, "role_knowledge": 60}}))
        self.assertEqual(r["overall_score"], 70)

    def test_rejects_garbage(self):
        with self.assertRaises(ValueError):
            parse_evaluation("I think you did great!")
        with self.assertRaises(ValueError):
            parse_evaluation("{}")

    def test_transcript_formatting_and_truncation(self):
        pairs = [("AI", "Q1?"), ("USER", "A1")]
        self.assertEqual(format_transcript(pairs), "Interviewer: Q1?\nCandidate: A1")
        big = format_transcript([("USER", "x" * 1200)] * 20, max_chars=5000)
        self.assertIn("omitted", big)

    def test_prompt_mentions_role_and_transcript(self):
        msgs = build_eval_messages("Data Scientist", "Junior", "MIXED", 10, "QUIT", {"answers_given": 2}, "Interviewer: Hi")
        self.assertIn("Data Scientist (Junior)", msgs[0]["content"])
        self.assertIn("TRANSCRIPT:\nInterviewer: Hi", msgs[1]["content"])
        self.assertIn("early", msgs[1]["content"])


if __name__ == "__main__":
    unittest.main()
