"""How to approach a question, and what a resume or job description gives to ask about."""
import json
import unittest

from app.services import focus, strategy
from app.voice.director import OPENING, Director, make_plan


class Flows(unittest.TestCase):
    def test_the_question_decides_the_flow(self):
        for question, kind in {
            "Tell me about a conflict you had in a team.": "story",
            "How did you check that it worked?": "story",
            "That sounds tricky. How would you notice the model getting worse?": "approach",
            "Why did you choose gradient boosting instead of logistic regression?": "choice",
            "Can you explain the difference between correlation and cause?": "concept",
            "What is overfitting?": "concept",
            "Hi, I'm Maya. What are you working on at the moment?": "you",
            "Why do you want this job?": "you",
            "What is your biggest weakness?": "you",
            "": "approach",
        }.items():
            self.assertEqual(strategy.kind_of(question), kind, question)

    def test_every_flow_has_a_step_for_every_fact(self):
        for flow in strategy.FLOWS.values():
            self.assertEqual([s.shows for s in flow.steps], ["answered", "detail", "reason", "result"])

    def cues(self, **steps):
        given = {key: ["something useful"] if key == "step1" else [] for key in strategy.STEPS} | steps
        plan = strategy.read_plans(json.dumps({"plans": [given]}), ["How did you check that it worked?"])[0]
        return [s["cues"] for s in plan["steps"]]

    def test_cues_are_kept_when_short(self):
        self.assertEqual(self.cues(step2=["recall per week.", "a small test group"])[1], ["recall per week", "a small test group"])

    def test_ready_made_answers_and_made_up_numbers_are_dropped(self):
        self.assertEqual(self.cues(step2=["I compared both models", "we used our data", "recall rose to 80 percent", "a very long cue that goes on and on for far too long"])[1], [])

    def test_the_example_and_repeats_are_dropped(self):
        self.assertEqual(self.cues(step2=["a plan for rain", "something useful"])[1], [])

    def test_an_unreadable_reply_leaves_the_plain_flow(self):
        for raw in ("", "{}", '{"plans": [3]}', "nonsense"):
            self.assertEqual(strategy.read_plans(raw, ["What is recall?"]), [strategy.plain("What is recall?")])

    def test_the_model_hears_what_was_talked_about(self):
        text = strategy.build_messages("Data Scientist", ["How did you check it?"], "A churn model.")[1]["content"]
        self.assertTrue(text.startswith("They talked about: A churn model."))

    def test_a_report_gets_one_for_every_question(self):
        asked = []
        out = strategy.add("Data Scientist", [{"question": f"What is number {i}?", "score": i} for i in range(5)],
                           lambda messages, schema, words: asked.append(words) or "{}")
        self.assertEqual([f["score"] for f in out], [0, 1, 2, 3, 4])
        self.assertTrue(all(len(f["strategy"]["steps"]) == 4 for f in out))
        self.assertEqual(len(asked), 5)


JOB = "About us: free lunch.\n- Forecast electricity demand for 400,000 households with time series models\n- Design and read A/B tests with the product team"


class Topics(unittest.TestCase):
    def read(self, *topics):
        return focus.read_topics("job", json.dumps({"topics": [{"topic": t, "quote": q} for t, q in topics]}), JOB)

    def test_a_topic_must_come_from_the_text(self):
        found = self.read(("time series", "Forecast electricity demand"), ("kubernetes", "Run our Kubernetes clusters"))
        self.assertEqual([t["topic"] for t in found], ["time series"])

    def test_half_a_line_is_completed(self):
        self.assertEqual(self.read(("time series", "Forecast electricity demand"))[0]["quote"],
                         "Forecast electricity demand for 400,000 households with time series models")

    def test_the_same_topic_twice_counts_once(self):
        self.assertEqual(len(self.read(("reading A/B tests", "Design and read A/B tests"), ("A/B tests", "read A/B tests with the product team"))), 1)

    def test_an_unreadable_reply_is_an_error(self):
        with self.assertRaises(ValueError):
            focus.read_topics("job", "nonsense", JOB)

    def test_own_topics_take_turns_with_the_usual_ones(self):
        own = [{"source": "job", "topic": "j1", "quote": "a"}, {"source": "job", "topic": "j2", "quote": "b"}, {"source": "resume", "topic": "r1", "quote": "c"}]
        self.assertEqual(focus.mix(own, ["u1", "u2", "u3"]), ["j1", "r1", "u1", "j2", "u2", "u3"])
        self.assertEqual(focus.mix([], ["u1", "u2"]), ["u1", "u2"])
        self.assertEqual(make_plan("Data Scientist", "MIXED", 600, own)[:4], [OPENING, "j1", "r1", "designing an experiment"])

    def test_the_interviewer_is_told_the_line_it_comes_from(self):
        own = [{"source": "job", "topic": "forecasting", "quote": "Forecast electricity demand"}]
        director = Director([OPENING, "forecasting"], [], "MEDIUM", resume="Forecasting sales in a shop with forecasting tools", own=own)
        note = director._next_topic()
        self.assertIn("Ask about: forecasting", note)
        self.assertIn('The job needs: "Forecast electricity demand"', note)
        self.assertEqual(director.basis["source"], "job description")


if __name__ == "__main__":
    unittest.main()
