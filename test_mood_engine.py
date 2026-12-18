import unittest
from datetime import datetime, timedelta

from emotions.mood_engine import MoodEngine


class TestMoodEngine(unittest.TestCase):

    def test_emotions_change_mood_after_reference_interval(self):
        mood = MoodEngine()
        start = datetime(2026, 12, 18, 12, 0, 0)
        mood.last_updated = start.isoformat()

        emotions = {
            "joy": {"intensity": 80},
            "fear": {"intensity": 60},
            "loneliness": {"intensity": 40},
        }

        changes = mood.process_emotions(
            emotions,
            now=start + timedelta(seconds=60)
        )

        self.assertAlmostEqual(changes["happiness"], 2.4, places=4)
        self.assertAlmostEqual(changes["anxiety"], 1.8, places=4)
        self.assertAlmostEqual(changes["loneliness"], 1.2, places=4)

        self.assertAlmostEqual(mood.get("happiness"), 67.4, places=2)
        self.assertAlmostEqual(mood.get("anxiety"), 26.8, places=2)
        self.assertAlmostEqual(mood.get("loneliness"), 21.2, places=2)

    def test_zero_elapsed_time_does_not_change_mood(self):
        mood = MoodEngine()
        start = datetime(2026, 12, 18, 12, 0, 0)
        mood.last_updated = start.isoformat()

        before = mood.get_all()

        changes = mood.process_emotions(
            {"joy": {"intensity": 80}},
            now=start
        )

        self.assertEqual(changes, {})
        self.assertEqual(mood.get_all(), before)


if __name__ == "__main__":
    unittest.main()
