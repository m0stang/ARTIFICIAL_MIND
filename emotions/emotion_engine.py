from copy import deepcopy
from datetime import datetime
from emotions.emotion_state import EmotionState
from emotions.emotion_dynamics import EmotionDynamics
from emotions.emotion_persistence import EmotionPersistence
from emotions.emotion_interactions import EmotionInteractions


class EmotionEngine:

    DECAY_RATES = {
        "short_term": 1.0,
        "medium_term": 0.15,
        "long_term": 0.0,
        "persistent": 0.0
    }

    def __init__(self):
        self.state = EmotionState()
        self.last_interaction_at = datetime.now()

    def trigger(
        self,
        emotion,
        intensity,
        trigger=None,
        target=None,
        decay_rate=None
    ):
        if (
            not isinstance(intensity, (int, float))
            or isinstance(intensity, bool)
            or not 0 <= intensity <= 100
        ):
            raise ValueError("Intensity must be between 0 and 100")

        current = self.state.active_emotions.get(emotion)

        if current:
            updated = EmotionDynamics.update(current)

            if updated["intensity"] <= 0.1:
                self.state.deactivate(emotion)
                current = None

        if decay_rate is None:
            level = EmotionPersistence.get_level(emotion)
            decay_rate = self.DECAY_RATES.get(level, 0.0)

        if current:
            intensity = max(current["intensity"], intensity)

        self.state.activate(
            emotion=emotion,
            intensity=intensity,
            trigger=trigger,
            target=target,
            decay_rate=decay_rate
        )

    def update(self):
        for emotion, data in list(
            self.state.active_emotions.items()
        ):
            updated = EmotionDynamics.update(data)

            if updated["intensity"] <= 0.1:
                self.state.deactivate(emotion)

    def apply_interactions(self, now=None):
        now = now or datetime.now()

        elapsed_hours = max(
            0,
            (now - self.last_interaction_at).total_seconds() / 3600
        )

        self.last_interaction_at = now

        if elapsed_hours == 0:
            return {}

        emotions = self.state.get_all()

        raw_effects = EmotionInteractions.calculate_effects(
            emotions
        )

        effects = {
            emotion: round(change * elapsed_hours, 4)
            for emotion, change in raw_effects.items()
        }

        for emotion, change in effects.items():
            current = self.state.active_emotions.get(emotion)

            if current is None:
                continue

            new_intensity = max(
                0,
                min(100, current["intensity"] + change)
            )

            current["intensity"] = round(new_intensity, 2)
            current["last_updated"] = now.isoformat()

            if current["intensity"] <= 0.1:
                self.state.deactivate(emotion)

        return effects

    def export_state(self):
        return {
            "state": self.state.export_state(),
            "last_interaction_at": self.last_interaction_at.isoformat()
        }

    def restore_state(self, data):
        if not isinstance(data, dict):
            raise ValueError("Invalid emotion engine state")

        timestamp = data.get("last_interaction_at")
        if not isinstance(timestamp, str):
            raise ValueError("Invalid last_interaction_at")

        restored_time = datetime.fromisoformat(timestamp)
        self.state.restore_state(data.get("state"))
        self.last_interaction_at = restored_time

    def get_emotions(self):
        return self.state.get_all()

    def remove(self, emotion):
        self.state.deactivate(emotion)

    def reset(self):
        self.state.clear()
