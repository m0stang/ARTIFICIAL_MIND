from copy import deepcopy
from datetime import datetime


class BehaviorEngine:

    THRESHOLDS = {
        "high_emotion": 65,
        "high_mood": 60,
        "high_significance": 70,
        "high_priority": 70,
        "negative_impact": -40
    }

    def __init__(self):
        self.current_behavior = None
        self.history = []

    def evaluate(
        self,
        event,
        attention,
        appraisal,
        emotions,
        mood,
        decision=None
    ):
        if not isinstance(event, dict):
            raise TypeError("Event must be a dictionary")

        if not isinstance(attention, dict):
            raise TypeError("Attention must be a dictionary")

        if not isinstance(appraisal, dict):
            raise TypeError("Appraisal must be a dictionary")

        if not isinstance(emotions, dict):
            raise TypeError("Emotions must be a dictionary")

        if not isinstance(mood, dict):
            raise TypeError("Mood must be a dictionary")

        if decision is not None and not isinstance(decision, dict):
            raise TypeError("Decision must be a dictionary or None")

        selected_decision = None
        if decision is not None:
            selected_decision = decision.get("selected")
            if not isinstance(selected_decision, str) or not selected_decision.strip():
                raise ValueError("Decision must contain a valid selected option")

        if not attention.get("selected", False):
            behavior = "defer"
            reason = "Event did not receive attention"

        else:
            mood_values = mood.get("mood", mood)

            anxiety = mood_values.get("anxiety", 0)
            irritability = mood_values.get("irritability", 0)
            happiness = mood_values.get("happiness", 0)

            significance = appraisal.get("significance", 0)
            relationship_impact = appraisal.get(
                "relationship_impact", 0
            )

            priority = attention.get("attention", {}).get(
                "priority", 50
            )

            emotional_intensity = {
                name: data.get("intensity", 0)
                for name, data in emotions.items()
            }

            negative_emotions = max(
                emotional_intensity.get("sadness", 0),
                emotional_intensity.get("fear", 0),
                emotional_intensity.get("anxiety", 0),
                emotional_intensity.get("longing", 0)
            )

            anger = max(
                emotional_intensity.get("anger", 0),
                emotional_intensity.get("frustration", 0)
            )

            if (
                irritability >= self.THRESHOLDS["high_mood"]
                or anger >= self.THRESHOLDS["high_emotion"]
            ):
                behavior = "deescalate"
                reason = "High irritability or anger"

            elif (
                relationship_impact
                <= self.THRESHOLDS["negative_impact"]
                or negative_emotions
                >= self.THRESHOLDS["high_emotion"]
            ):
                behavior = "support"
                reason = "Negative emotional or relationship impact"

            elif (
                significance
                >= self.THRESHOLDS["high_significance"]
                and anxiety >= self.THRESHOLDS["high_mood"]
            ):
                behavior = "cautious"
                reason = "High significance with elevated anxiety"

            elif (
                happiness >= self.THRESHOLDS["high_mood"]
                or priority >= self.THRESHOLDS["high_priority"]
            ):
                behavior = "engage"
                reason = "Positive mood or high event priority"

            else:
                behavior = "neutral"
                reason = "No dominant behavioral signal"

        result = {
            "behavior": behavior,
            "reason": reason,
            "event": deepcopy(event),
            "selected_decision": selected_decision,
            "evaluated_at": datetime.now().isoformat()
        }

        self.current_behavior = result
        self.history.append(deepcopy(result))

        return deepcopy(result)

    def get_current(self):
        return deepcopy(self.current_behavior)

    def get_history(self):
        return deepcopy(self.history)

    def reset(self):
        self.current_behavior = None
        self.history.clear()
