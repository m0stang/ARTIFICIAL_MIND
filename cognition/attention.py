from datetime import datetime
from copy import deepcopy


class Attention:

    FOCUS_DECAY_PER_MINUTE = 2.0
    FOCUS_TIMEOUT_MINUTES = 30
    PRIORITY_WEIGHT = 0.65
    SIGNIFICANCE_WEIGHT = 0.35

    def __init__(self):
        self.focus = None
        self.focus_history = []

    def _validate_score(self, name, value):
        if (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            or not 0 <= value <= 100
        ):
            raise ValueError(f"{name} must be between 0 and 100")

    def _current_focus_score(self, now=None):
        if self.focus is None:
            return None

        now = now or datetime.now()
        selected_at = datetime.fromisoformat(
            self.focus["selected_at"]
        )

        elapsed_minutes = max(
            0,
            (now - selected_at).total_seconds() / 60
        )

        if elapsed_minutes >= self.FOCUS_TIMEOUT_MINUTES:
            self.release()
            return None

        decay = elapsed_minutes * self.FOCUS_DECAY_PER_MINUTE

        return max(
            0,
            self.focus["base_score"] - decay
        )

    def evaluate(
        self,
        event,
        priority=50,
        significance=0,
        now=None
    ):
        if not isinstance(event, dict):
            raise TypeError("Event must be a dictionary")

        self._validate_score("Priority", priority)
        self._validate_score("Significance", significance)

        now = now or datetime.now()

        candidate_score = (
            priority * self.PRIORITY_WEIGHT
            + significance * self.SIGNIFICANCE_WEIGHT
        )

        current_score = self._current_focus_score(now)

        attention = {
            "event": deepcopy(event),
            "priority": priority,
            "significance": significance,
            "base_score": round(candidate_score, 2),
            "selected_at": now.isoformat()
        }

        if (
            self.focus is None
            or candidate_score >= current_score
        ):
            self.focus = attention
            self.focus_history.append(deepcopy(attention))

            return {
                "selected": True,
                "score": round(candidate_score, 2),
                "previous_score": current_score,
                "attention": deepcopy(attention)
            }

        return {
            "selected": False,
            "score": round(candidate_score, 2),
            "current_score": round(current_score, 2),
            "attention": deepcopy(self.focus)
        }

    def get_focus(self):
        if self.focus is None:
            return None

        current = deepcopy(self.focus)
        current["current_score"] = self._current_focus_score()

        if self.focus is None:
            return None

        return current

    def release(self):
        previous = deepcopy(self.focus)
        self.focus = None
        return previous

    def get_history(self):
        return deepcopy(self.focus_history)

    def reset(self):
        self.focus = None
        self.focus_history.clear()
