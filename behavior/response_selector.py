from copy import deepcopy


class ResponseSelector:

    RESPONSES = {
        "engage": "direct",
        "support": "empathetic",
        "deescalate": "calming",
        "cautious": "careful",
        "neutral": "neutral",
        "defer": "deferred"
    }

    def __init__(self):
        self.last_response = None
        self.history = []

    def select(self, behavior_result):
        if not isinstance(behavior_result, dict):
            raise TypeError("Behavior result must be a dictionary")

        behavior = behavior_result.get("behavior")

        if behavior not in self.RESPONSES:
            raise ValueError("Unknown behavior")

        response = {
            "behavior": behavior,
            "response_type": self.RESPONSES[behavior],
            "reason": behavior_result.get("reason"),
            "event": deepcopy(behavior_result.get("event"))
        }

        self.last_response = response
        self.history.append(deepcopy(response))

        return deepcopy(response)

    def get_last(self):
        return deepcopy(self.last_response)

    def get_history(self):
        return deepcopy(self.history)

    def reset(self):
        self.last_response = None
        self.history.clear()
