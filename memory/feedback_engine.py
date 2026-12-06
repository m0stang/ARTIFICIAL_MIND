from copy import deepcopy


class FeedbackEngine:
    SOURCES = {
        "explicit",
        "behavioral",
        "inferred",
        "unknown"
    }

    def __init__(self):
        self.history = []

    def _validate_score(self, name, score):
        if score is None:
            return
        if (
            not isinstance(score, (int, float))
            or isinstance(score, bool)
            or not 0 <= score <= 100
        ):
            raise ValueError(f"{name} must be between 0 and 100")

    def _validate_list(self, name, value):
        if value is None:
            return []
        if not isinstance(value, list):
            raise TypeError(f"{name} must be a list")
        return deepcopy(value)

    def evaluate(
        self,
        self_satisfaction=None,
        decision_quality=None,
        other_satisfaction=None,
        self_confidence=0,
        decision_confidence=0,
        other_confidence=0,
        evidence_reliability=0,
        reasons=None,
        decision_reasons=None,
        evidence=None,
        source="unknown"
    ):
        scores = {
            "Self satisfaction": self_satisfaction,
            "Decision quality": decision_quality,
            "Other satisfaction": other_satisfaction,
            "Self confidence": self_confidence,
            "Decision confidence": decision_confidence,
            "Other confidence": other_confidence,
            "Evidence reliability": evidence_reliability
        }

        for name, score in scores.items():
            self._validate_score(name, score)

        if source not in self.SOURCES:
            raise ValueError("Unknown feedback source")

        result = {
            "self_satisfaction": {
                "score": self_satisfaction,
                "confidence": self_confidence,
                "reasons": self._validate_list("Reasons", reasons)
            },
            "decision_quality": {
                "score": decision_quality,
                "confidence": decision_confidence,
                "reasons": self._validate_list(
                    "Decision reasons", decision_reasons
                )
            },
            "other_satisfaction": {
                "score": other_satisfaction,
                "confidence": other_confidence,
                "evidence": self._validate_list("Evidence", evidence),
                "source": source,
                "evidence_reliability": evidence_reliability
            }
        }

        self.history.append(deepcopy(result))
        return deepcopy(result)

    def get_history(self):
        return deepcopy(self.history)

    def reset(self):
        self.history.clear()
