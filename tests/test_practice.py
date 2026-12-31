import json
import unittest

from app.services.practice import _same, read_feedback


class Feedback(unittest.TestCase):
    def test_reads_a_good_reply(self):
        raw = json.dumps({"good": "Clear  start.", "missing": "No result.", "stronger": "I cut it by [your number].", "score": "72"})
        self.assertEqual(read_feedback(raw), {"score": 72, "good": "Clear start.", "missing": "No result.", "stronger": "I cut it by [your number]."})

    def test_refuses_an_unusable_reply(self):
        for raw in ("sorry", "{}", json.dumps({"score": 50}), json.dumps({"good": "x", "missing": "y"})):
            with self.assertRaises(ValueError, msg=raw):
                read_feedback(raw)

    def test_same_question_despite_punctuation(self):
        self.assertEqual(_same("How did you test it?"), _same("how did you  test it"))


if __name__ == "__main__":
    unittest.main()
