import random
import unittest

from app.services.text_utils import clean_for_speech, pop_sentences, pick_interrupt, INTERRUPT_TEXTS, slugify


class CleanForSpeech(unittest.TestCase):
    def test_stray_quotes_are_removed(self):
        self.assertEqual(clean_for_speech('"Hi, I am Maya.'), "Hi, I am Maya.")
        self.assertEqual(clean_for_speech('What was it like?"'), "What was it like?")
        self.assertEqual(clean_for_speech('You said "good enough" earlier.'), 'You said "good enough" earlier.')

    def test_strips_markdown_and_labels(self):
        self.assertEqual(clean_for_speech("Interviewer: **Welcome** to the `interview`."), "Welcome to the interview.")

    def test_removes_stage_directions(self):
        self.assertEqual(clean_for_speech("*smiles* Hello there."), "Hello there.")

    def test_removes_list_markers(self):
        self.assertEqual(clean_for_speech("1. Tell me about yourself"), "Tell me about yourself")


class PopSentences(unittest.TestCase):
    def test_splits_complete_sentences_and_keeps_remainder(self):
        sentences, rest = pop_sentences("Welcome to the interview today. Tell me about your last project and")
        self.assertEqual(sentences, ["Welcome to the interview today."])
        self.assertEqual(rest.strip(), "Tell me about your last project and")

    def test_merges_short_fragment_into_next_sentence(self):
        sentences, _ = pop_sentences("Hello! I'm glad you could make it today. Next")
        self.assertEqual(sentences, ["Hello! I'm glad you could make it today."])

    def test_does_not_split_on_abbreviations_or_decimals(self):
        sentences, rest = pop_sentences("Have you used tools e.g. pandas or numpy for about 3.5 years? Great. More")
        self.assertEqual(sentences[0], "Have you used tools e.g. pandas or numpy for about 3.5 years?")

    def test_final_flushes_remainder(self):
        sentences, rest = pop_sentences("What was the hardest part", final=True)
        self.assertEqual(sentences, ["What was the hardest part"])
        self.assertEqual(rest, "")

    def test_streaming_token_by_token_matches_one_shot(self):
        text = "Thanks for joining me today. Could you walk me through a project you are proud of? Take your time."
        buf, got = "", []
        for ch in text:
            buf += ch
            sents, buf = pop_sentences(buf)
            got += sents
        sents, buf = pop_sentences(buf, final=True)
        got += sents
        self.assertEqual(got, ["Thanks for joining me today.",
                               "Could you walk me through a project you are proud of?",
                               "Take your time."])

    def test_newline_is_a_boundary(self):
        sentences, _ = pop_sentences("Here is my first question for you\nAnd then another one", final=True)
        self.assertEqual(len(sentences), 2)


class Interrupts(unittest.TestCase):
    def test_every_kind_has_text(self):
        for kind in INTERRUPT_TEXTS:
            self.assertTrue(pick_interrupt(kind, random.Random(1)))

    def test_time_up_says_sorry_and_cannot_continue(self):
        for text in INTERRUPT_TEXTS["time_up"]:
            self.assertIn("sorry", text.lower())

    def test_closing_thanks_and_concludes_without_cutting_off(self):
        for text in INTERRUPT_TEXTS["closing"]:
            lowered = text.lower()
            self.assertIn("thank", lowered)
            self.assertIn("time", lowered)
            self.assertNotIn("sorry", lowered)      # the candidate was allowed to finish, so no apology

    def test_slugify(self):
        self.assertEqual(slugify("Machine Learning Engineer!"), "machine-learning-engineer")


if __name__ == "__main__":
    unittest.main()
