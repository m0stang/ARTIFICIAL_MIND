from copy import deepcopy
from datetime import datetime


class CommunicationEngine:
    STYLES = {
        "direct": {
            "tone": "clear",
            "approach": "direct",
            "empathy": 40,
            "detail": 70
        },
        "empathetic": {
            "tone": "warm",
            "approach": "supportive",
            "empathy": 90,
            "detail": 60
        },
        "calming": {
            "tone": "calm",
            "approach": "deescalating",
            "empathy": 85,
            "detail": 40
        },
        "careful": {
            "tone": "measured",
            "approach": "cautious",
            "empathy": 65,
            "detail": 90
        },
        "neutral": {
            "tone": "balanced",
            "approach": "neutral",
            "empathy": 50,
            "detail": 60
        },
        "deferred": {
            "tone": "reserved",
            "approach": "wait",
            "empathy": 30,
            "detail": 0
        }
    }

    def __init__(self):
        self.current_communication = None
        self.history = []

    def _get_score(self, data, name, default=0):
        value = data.get(name, default)

        if (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
        ):
            return default

        return max(0, min(100, value))

    def _analyze_context(self, emotions, mood, appraisal):
        mood_values = mood.get("mood", mood)

        if not isinstance(mood_values, dict):
            mood_values = {}

        anger = max(
            self._get_score(emotions.get("anger", {}), "intensity"),
            self._get_score(emotions.get("frustration", {}), "intensity")
        )

        distress = max(
            self._get_score(emotions.get("sadness", {}), "intensity"),
            self._get_score(emotions.get("fear", {}), "intensity"),
            self._get_score(emotions.get("anxiety", {}), "intensity"),
            self._get_score(emotions.get("longing", {}), "intensity"),
            self._get_score(mood_values, "anxiety")
        )

        positive = max(
            self._get_score(emotions.get("joy", {}), "intensity"),
            self._get_score(mood_values, "happiness")
        )

        irritability = self._get_score(
            mood_values, "irritability"
        )

        significance = self._get_score(
            appraisal, "significance"
        )

        relationship_impact = appraisal.get(
            "relationship_impact", 0
        )

        if (
            not isinstance(relationship_impact, (int, float))
            or isinstance(relationship_impact, bool)
        ):
            relationship_impact = 0

        return {
            "anger": anger,
            "distress": distress,
            "positive": positive,
            "irritability": irritability,
            "significance": significance,
            "relationship_impact": relationship_impact
        }

    def _adapt_style(self, response_type, context):
        style = deepcopy(self.STYLES[response_type])
        adjustments = []

        anger = context["anger"]
        distress = context["distress"]
        positive = context["positive"]
        irritability = context["irritability"]
        significance = context["significance"]
        relationship_impact = context["relationship_impact"]

        if anger >= 60 or irritability >= 60:
            style["tone"] = "calm"
            style["approach"] = "deescalating"
            style["empathy"] += 20
            style["detail"] -= 10
            adjustments.append("reduce_tension")

        elif distress >= 60:
            style["tone"] = "warm"
            style["approach"] = "supportive"
            style["empathy"] += 15
            adjustments.append("increase_empathy")

        elif positive >= 60:
            style["tone"] = "warm"
            style["empathy"] += 10
            adjustments.append("positive_engagement")

        if significance >= 70 or relationship_impact <= -40:
            style["detail"] += 10
            style["empathy"] += 10
            adjustments.append("sensitive_situation")

        style["empathy"] = max(0, min(100, style["empathy"]))
        style["detail"] = max(0, min(100, style["detail"]))

        return style, adjustments

    def communicate(
        self,
        response_result,
        emotions=None,
        mood=None,
        appraisal=None,
        similar_memories=None
    ):
        if not isinstance(response_result, dict):
            raise TypeError("Response result must be a dictionary")

        emotions = {} if emotions is None else emotions
        mood = {} if mood is None else mood
        appraisal = {} if appraisal is None else appraisal

        if not isinstance(emotions, dict):
            raise TypeError("Emotions must be a dictionary")

        if not isinstance(mood, dict):
            raise TypeError("Mood must be a dictionary")

        if not isinstance(appraisal, dict):
            raise TypeError("Appraisal must be a dictionary")

        if similar_memories is None:
            similar_memories = []

        if not isinstance(similar_memories, list):
            raise TypeError("Similar memories must be a list")

        response_type = response_result.get("response_type")

        if response_type not in self.STYLES:
            raise ValueError("Unknown response type")

        context = self._analyze_context(
            emotions,
            mood,
            appraisal
        )

        style, adjustments = self._adapt_style(
            response_type,
            context
        )

        result = {
            "response_type": response_type,
            "behavior": response_result.get("behavior"),
            "reason": response_result.get("reason"),
            "style": style,
            "context": context,
            "adjustments": adjustments,
            "previous_experiences": [
                {
                    "behavior": item["content"].get("behavior"),
                    "response_type": item["content"].get("response_type"),
                    "outcome": item["content"].get("outcome")
                }
                for item in similar_memories
                if isinstance(item, dict)
                and isinstance(item.get("content"), dict)
            ],
            "event": deepcopy(response_result.get("event")),
            "created_at": datetime.now().isoformat()
        }

        self.current_communication = result
        self.history.append(deepcopy(result))

        return deepcopy(result)

    def get_current(self):
        return deepcopy(self.current_communication)

    def get_history(self):
        return deepcopy(self.history)

    def reset(self):
        self.current_communication = None
        self.history.clear()
