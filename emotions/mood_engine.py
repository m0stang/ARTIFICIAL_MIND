from copy import deepcopy
from datetime import datetime
from math import pow


class MoodEngine:
    SMOOTHING_RATE = 0.20
    REFERENCE_INTERVAL_SECONDS = 60

    def __init__(self):
        self.mood = {
            "happiness": 65,
            "sadness": 10,
            "anxiety": 25,
            "calmness": 65,
            "irritability": 20,
            "loneliness": 20
        }

        self.baseline_mood = deepcopy(self.mood)
        self.last_updated = datetime.now().isoformat()

    def update(self, changes, now=None):
        now = now or datetime.now()

        for dimension, change in changes.items():
            if dimension not in self.mood:
                raise ValueError(
                    f"Unknown mood dimension: {dimension}"
                )

            if (
                not isinstance(change, (int, float))
                or isinstance(change, bool)
            ):
                raise ValueError("Mood change must be numeric")

            self.mood[dimension] = round(
                max(
                    0,
                    min(100, self.mood[dimension] + change)
                ),
                2
            )

        self.last_updated = now.isoformat()

    def set(self, dimension, value):
        if dimension not in self.mood:
            raise ValueError(
                f"Unknown mood dimension: {dimension}"
            )

        if (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            or not 0 <= value <= 100
        ):
            raise ValueError("Mood value must be 0-100")

        self.mood[dimension] = value
        self.last_updated = datetime.now().isoformat()

    def get(self, dimension):
        return self.mood.get(dimension)

    def export_state(self):
        return {
            "mood": deepcopy(self.mood),
            "baseline_mood": deepcopy(self.baseline_mood),
            "last_updated": self.last_updated
        }

    def restore_state(self, data):
        if not isinstance(data, dict):
            raise ValueError("Invalid mood state")

        mood = data.get("mood")
        baseline = data.get("baseline_mood")
        timestamp = data.get("last_updated")

        if not isinstance(mood, dict) or not isinstance(baseline, dict):
            raise ValueError("Invalid mood dictionaries")

        if set(mood) != set(self.mood):
            raise ValueError("Mood dimensions do not match")

        if set(baseline) != set(self.baseline_mood):
            raise ValueError("Baseline dimensions do not match")

        for values in (mood, baseline):
            for name, value in values.items():
                if (
                    not isinstance(value, (int, float))
                    or isinstance(value, bool)
                    or not 0 <= value <= 100
                ):
                    raise ValueError(f"Invalid mood value: {name}")

        if not isinstance(timestamp, str):
            raise ValueError("Invalid mood timestamp")

        from datetime import datetime
        datetime.fromisoformat(timestamp)

        self.mood = deepcopy(mood)
        self.baseline_mood = deepcopy(baseline)
        self.last_updated = timestamp

    def get_all(self):
        return {
            "mood": deepcopy(self.mood),
            "last_updated": self.last_updated
        }

    def process_emotions(self, emotions, now=None):
        now = now or datetime.now()

        previous_update = datetime.fromisoformat(
            self.last_updated
        )

        elapsed_seconds = max(
            0,
            (now - previous_update).total_seconds()
        )

        if elapsed_seconds == 0:
            return {}

        time_factor = elapsed_seconds / self.REFERENCE_INTERVAL_SECONDS

        smoothing = 1 - pow(
            1 - self.SMOOTHING_RATE,
            time_factor
        )

        mapping = {
            "joy": {"happiness": 0.15},
            "love": {"happiness": 0.10},
            "affection": {"happiness": 0.10},
            "sadness": {"sadness": 0.15},
            "fear": {"anxiety": 0.15},
            "anxiety": {"anxiety": 0.15},
            "relief": {"calmness": 0.15},
            "anger": {"irritability": 0.15},
            "frustration": {"irritability": 0.15},
            "loneliness": {"loneliness": 0.15},
            "longing": {"loneliness": 0.10}
        }

        targets = deepcopy(self.baseline_mood)

        for emotion, data in emotions.items():
            intensity = data["intensity"]

            for dimension, factor in mapping.get(
                emotion, {}
            ).items():
                targets[dimension] += intensity * factor

        changes = {}

        for dimension, target in targets.items():
            difference = target - self.mood[dimension]
            changes[dimension] = round(
                difference * smoothing, 4
            )

        self.update(changes, now=now)

        return changes

    def reset(self):
        self.mood = deepcopy(self.baseline_mood)
        self.last_updated = datetime.now().isoformat()
