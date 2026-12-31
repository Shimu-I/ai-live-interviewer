import unittest
from datetime import datetime, timedelta

from app.services.timing import wrap_up_seconds, remaining_seconds, time_note, is_wrap_up, TIME_UP_NOTE


class Timing(unittest.TestCase):
    def test_wrap_up_window_scales_but_is_bounded(self):
        self.assertEqual(wrap_up_seconds(60), 20)      # 1 min interview -> floor of 20 s
        self.assertEqual(wrap_up_seconds(300), 45)     # 5 min -> 15%
        self.assertEqual(wrap_up_seconds(600), 60)     # 10 min -> capped at 60 s
        self.assertEqual(wrap_up_seconds(3600), 60)

    def test_remaining_before_start_is_full_duration(self):
        self.assertEqual(remaining_seconds(None, 600), 600)

    def test_remaining_counts_down_and_never_negative(self):
        start = datetime(2026, 1, 1, 12, 0, 0)
        self.assertEqual(remaining_seconds(start, 600, now=start + timedelta(seconds=100)), 500)
        self.assertEqual(remaining_seconds(start, 600, now=start + timedelta(seconds=9999)), 0)

    def test_notes_by_phase(self):
        self.assertIn("6 min 40 s left", time_note(400, 600))
        self.assertIn("ALMOST UP", time_note(30, 600))
        self.assertEqual(time_note(0, 600), TIME_UP_NOTE)

    def test_is_wrap_up_boundary(self):
        self.assertTrue(is_wrap_up(60, 600))
        self.assertFalse(is_wrap_up(61, 600))


if __name__ == "__main__":
    unittest.main()
