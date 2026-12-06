from datetime import datetime
from math import exp


class EmotionDynamics:

    @staticmethod
    def update(emotion_data):
        now = datetime.now()

        last = datetime.fromisoformat(
            emotion_data["last_updated"]
        )

        elapsed = max(0, (now - last).total_seconds())

        emotion_data["duration"] += elapsed

        decay_rate = emotion_data["decay_rate"]

        if decay_rate > 0 and elapsed > 0:
            decay_factor = exp(
                -decay_rate * elapsed / 3600
            )

            emotion_data["intensity"] *= decay_factor

        emotion_data["last_updated"] = now.isoformat()

        emotion_data["intensity"] = round(
            max(0, min(100, emotion_data["intensity"])),
            2
        )

        return emotion_data
