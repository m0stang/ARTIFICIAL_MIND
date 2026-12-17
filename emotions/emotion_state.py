from datetime import datetime
from copy import deepcopy
from emotions.emotion_library import EmotionLibrary


class EmotionState:

    def __init__(self):
        self.active_emotions = {}

    def activate(
        self,
        emotion,
        intensity,
        trigger=None,
        target=None,
        decay_rate=0.0
    ):
        if not EmotionLibrary.exists(emotion):
            raise ValueError(f"Unknown emotion: {emotion}")

        if (
            not isinstance(intensity, (int, float))
            or isinstance(intensity, bool)
            or not 0 <= intensity <= 100
        ):
            raise ValueError("Intensity must be between 0 and 100")

        if (
            not isinstance(decay_rate, (int, float))
            or isinstance(decay_rate, bool)
            or decay_rate < 0
        ):
            raise ValueError("Decay rate must be non-negative")

        now = datetime.now().isoformat()
        current = self.active_emotions.get(emotion)

        if current:
            current["intensity"] = max(
                current["intensity"], intensity
            )
            current["last_updated"] = now
            current["decay_rate"] = decay_rate

            if trigger is not None:
                current["trigger"] = trigger

            if target is not None:
                current["target"] = target

            return

        self.active_emotions[emotion] = {
            "intensity": intensity,
            "initial_intensity": intensity,
            "started_at": now,
            "last_updated": now,
            "duration": 0,
            "trigger": trigger,
            "target": target,
            "decay_rate": decay_rate
        }

    def export_state(self):
        return {
            "active_emotions": self.get_all()
        }

    def restore_state(self, data):
        if not isinstance(data, dict):
            raise ValueError("Invalid emotion state")

        active = data.get("active_emotions")
        if not isinstance(active, dict):
            raise ValueError("Invalid active_emotions")

        for name, item in active.items():
            if not isinstance(name, str) or not isinstance(item, dict):
                raise ValueError("Invalid emotion record")

            intensity = item.get("intensity")
            if (
                not isinstance(intensity, (int, float))
                or isinstance(intensity, bool)
                or not 0 <= intensity <= 100
            ):
                raise ValueError(f"Invalid intensity for {name}")

            for key in ("started_at", "last_updated"):
                value = item.get(key)
                if not isinstance(value, str):
                    raise ValueError(f"Missing {key} for {name}")
                datetime.fromisoformat(value)

        self.active_emotions = deepcopy(active)

    def get(self, emotion):
        return deepcopy(self.active_emotions.get(emotion))

    def get_all(self):
        return deepcopy(self.active_emotions)

    def deactivate(self, emotion):
        self.active_emotions.pop(emotion, None)

    def clear(self):
        self.active_emotions.clear()
