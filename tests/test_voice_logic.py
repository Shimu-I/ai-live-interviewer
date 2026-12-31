import random
import unittest

from app.services.text_utils import pop_first_clause
from app.voice.say import pause_after, spoken
from app.voice.turns import (
    REACTIONS, drop_leading_reaction, heard_text, is_backchannel, is_empty_praise, is_off_script, last_question,
    pick_reaction, silence_needed, wants_repeat,
)
from app.voice.vad import FRAME_SECONDS, BargeIn, SpeechTracker


def feed(tracker, prob, seconds):
    return [e for e in (tracker.feed(prob) for _ in range(round(seconds / FRAME_SECONDS))) if e]


class Hearing(unittest.TestCase):
    def test_start_pause_resume(self):
        t = SpeechTracker()
        self.assertEqual(feed(t, 0.05, 1), [])
        self.assertEqual(feed(t, 0.9, 1), ["start"])
        self.assertEqual(feed(t, 0.05, 0.5), ["pause"])
        self.assertGreater(t.silence, 0.4)
        self.assertEqual(feed(t, 0.9, 0.5), ["resume"])

    def test_a_click_is_not_speech(self):
        t = SpeechTracker()
        self.assertEqual([t.feed(p) for p in (0.9, 0.9, 0.1, 0.9)], [None] * 4)
        self.assertFalse(t.heard)

    def test_a_dip_between_words_is_not_a_pause(self):
        t = SpeechTracker()
        feed(t, 0.9, 0.5)
        self.assertEqual(feed(t, 0.1, 0.2) + feed(t, 0.9, 0.2), [])

    def test_cutting_in_needs_sustained_speech(self):
        cough, words = BargeIn(), BargeIn()
        self.assertFalse(any(cough.feed(p) for p in [0.9] * 6 + [0.1] * 10 + [0.9] * 6))
        self.assertTrue(any(words.feed(0.9) for _ in range(20)))


class TakingTurns(unittest.TestCase):
    def test_unfinished_sentences_get_more_time(self):
        self.assertGreater(silence_needed("I used Python and"), silence_needed("I used Python for the pipeline."))
        self.assertGreater(silence_needed("Well, um"), 2)
        self.assertGreater(silence_needed("First, we cleaned it,"), 2)
        self.assertLessEqual(silence_needed("Yes."), 1.0)

    def test_nodding_along(self):
        for text in ("Okay.", "Mm-hmm.", "Yeah, right.", "I see."):
            self.assertTrue(is_backchannel(text), text)
        for text in ("Yes, I built it.", "Sorry, what?", "", "No."):
            self.assertFalse(is_backchannel(text), text)

    def test_reactions_fit_and_do_not_repeat(self):
        rng = random.Random(4)
        self.assertIn(pick_reaction("I don't really know.", [], rng), REACTIONS["unsure"])
        self.assertIn(pick_reaction("Could you repeat that?", [], rng), REACTIONS["asked"])
        recent = []
        for _ in range(40):
            r = pick_reaction("I trained the model on two years of data and then checked it on the last month", recent, rng)
            if r:
                self.assertNotIn(r, recent[-3:])
                recent.append(r)

    def test_repeating_a_question_needs_no_model(self):
        self.assertTrue(wants_repeat("Sorry, could you say that again?"))
        self.assertTrue(wants_repeat("I didn't quite catch that."))
        self.assertFalse(wants_repeat("I had to repeat the experiment three times before the numbers settled down and we trusted them."))
        self.assertEqual(last_question("Okay, got it. When it broke, what did you do first?"), "When it broke, what did you do first?")

    def test_talking_about_its_instructions(self):
        self.assertTrue(is_off_script("To answer your note, I think the candidate is saying it leaked."))
        self.assertFalse(is_off_script("What did you do about the leak?"))

    def test_only_what_was_heard_is_kept(self):
        lines = ["Okay.", "Tell me how you tested the model on new data."]
        self.assertEqual(heard_text(lines, 1, 0.5), "Okay. Tell me how you tested…")
        self.assertEqual(heard_text(lines, 1, 1), " ".join(lines))
        self.assertEqual(heard_text(lines, 1, 0.05), "Okay.")


class SoundingNatural(unittest.TestCase):
    def test_no_double_reaction(self):
        self.assertEqual(drop_leading_reaction("Great! So what did you do next?"), "So what did you do next?")
        self.assertEqual(drop_leading_reaction("Okay."), "")
        for kept in ("Right now, what would you change?", "That is good news for the team.", "Great teams differ. How was yours?"):
            self.assertEqual(drop_leading_reaction(kept), kept)

    def test_empty_praise(self):
        for text in ("That's a great choice for a churn model.", "Feature drift, that's a good approach.", "Good point."):
            self.assertTrue(is_empty_praise(text), text)
        for text in ("What made that a good approach?", "How did you pick a good threshold?", "You mentioned recall."):
            self.assertFalse(is_empty_praise(text), text)

    def test_spoken_form(self):
        self.assertEqual(spoken("C++ and SQL at 95% (roughly)"), "C plus plus and sequel at 95 percent roughly")
        self.assertEqual(spoken("CI/CD — e.g. GitHub"), "C I, C D, for example, GitHub")
        self.assertLess(pause_after("On the churn model,"), pause_after("Tell me about the churn model."))

    def test_first_clause_starts_early(self):
        self.assertEqual(pop_first_clause("When you moved to the new model, what "), ("When you moved to the new model,", " what "))
        self.assertEqual(pop_first_clause("So, what"), (None, "So, what"))


if __name__ == "__main__":
    unittest.main()
