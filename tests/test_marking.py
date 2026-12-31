"""The scores in a report: python -m unittest tests.test_marking"""
import json
import unittest

from app.services import marking as m
from app.services.text_utils import INTERRUPT_TEXTS

LONG = "We looked at every customer who left last year and compared their calls with the ones who stayed"


def note(answered="yes", detail="some", reason=False, result="none"):
    return {"number": 1, "answered": answered, "detail": detail, "reason": reason, "result": result}


def read(answer, **kw):
    return m.read_notes(json.dumps({"answers": [note(**kw)]}), [("Why?", answer)])[0]


class Marking(unittest.TestCase):
    def test_pairs_questions_with_answers(self):
        pairs = [("AI", "Who are you?"), ("USER", "I'm Sam."), ("USER", "I build models."), ("AI", "Why?"),
                 ("USER", "Could you say that again?"), ("AI", "Why models?"), ("USER", "They help.")]
        self.assertEqual(m.question_answers(pairs), [("Who are you?", "I'm Sam. I build models."), ("Why models?", "They help.")])

    def test_a_warning_about_the_time_is_not_a_question(self):
        for kind in ("wrap_up", "time_up"):
            pairs = [("AI", "Why models?"), ("USER", "They help."), ("AI", INTERRUPT_TEXTS[kind][0]), ("USER", "I'm done.")]
            self.assertEqual(m.question_answers(pairs), [("Why models?", "They help. I'm done.")])

    def test_a_long_answer_about_the_question_is_not_no_answer(self):
        def answered(question):
            raw = json.dumps({"answers": [note("no")]})
            return m.read_notes(raw, [(question, LONG + " and we did that for each of the regions we sell in")])[0]["answered"]
        self.assertEqual(answered("Why did a customer leave last year?"), "partly")
        self.assertEqual(answered("Do you like football?"), "no")

    def test_better_answers_score_higher(self):
        steps = [note("no"), note("partly", "none"), note(), note(reason=True), note("yes", "specific", True, "measured")]
        scores = [m.score(n) for n in steps]
        self.assertEqual(scores, sorted(set(scores)))
        self.assertLess(scores[1], 40)
        self.assertGreaterEqual(scores[-1], 90)

    def test_a_result_needs_a_number_in_the_answer(self):
        self.assertEqual(read(LONG, result="measured")["result"], "vague")
        self.assertEqual(read(LONG + ", and recall reached eighty percent", result="measured")["result"], "measured")

    def test_a_reason_that_is_really_there_counts(self):
        self.assertTrue(read(LONG + " because calls are cheap")["reason"])

    def test_a_few_words_are_never_a_full_answer(self):
        self.assertEqual(read("It was fine.", detail="specific"), {"answered": "partly", "detail": "some", "reason": False, "result": "none"})

    def test_unusable_notes_are_refused(self):
        for raw in ("", "[]", '{"answers": []}', '{"answers": [{"number": 1}]}', json.dumps({"answers": [note("maybe")]})):
            with self.assertRaises(ValueError, msg=raw):
                m.read_notes(raw, [("Why?", LONG)])

    def test_scores_in_the_report_come_from_the_marks(self):
        report = {"overall_score": 62, "category_scores": {"communication": 90, "role_knowledge": 50, "problem_solving": 50, "structure_clarity": 50, "examples_evidence": 90},
                  "question_feedback": [{"question": "How did you test it?", "score": 5}, {"question": "Something else entirely", "score": 40},
                                        {"question": INTERRUPT_TEXTS["wrap_up"][1], "score": 10}]}
        answers = [("Right. And how did you test it with real users?", LONG), ("Tell me about yourself", "I don't know")]
        out = m.apply(report, answers, [note("yes", "specific", True, "measured"), note("no")])
        self.assertEqual(out["overall_score"], 52)
        self.assertEqual(out["category_scores"]["communication"], 64)      # the strongest skill, but not far from the total
        self.assertEqual([q["score"] for q in out["question_feedback"]], [95, 40])
        self.assertEqual(out["question_feedback"][0]["found"]["result"], "measured")


if __name__ == "__main__":
    unittest.main()
