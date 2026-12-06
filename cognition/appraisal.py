from copy import deepcopy


class Appraisal:

    def __init__(self):
        self.last_appraisal = None
        self.history = []

    def evaluate(
        self,
        event,
        relevance=50,
        relationship_impact=0,
        value_alignment=0,
        expected=True,
        controllability=50
    ):

        values = {
            "relevance": relevance,
            "relationship_impact": relationship_impact,
            "value_alignment": value_alignment
        }

        for name, value in values.items():
            if not isinstance(value, (int, float)):
                raise TypeError(f"{name} must be numeric")

            if not -100 <= value <= 100:
                raise ValueError(f"Invalid value: {name}")

        if not isinstance(controllability, (int, float)):
            raise TypeError("Controllability must be numeric")

        if not 0 <= controllability <= 100:
            raise ValueError("Controllability must be 0-100")

        if not isinstance(expected, bool):
            raise TypeError("Expected must be boolean")

        if event is None:
            raise ValueError("Event cannot be empty")

        result = {
            "event": deepcopy(event),
            "relevance": relevance,
            "relationship_impact": relationship_impact,
            "value_alignment": value_alignment,
            "expected": expected,
            "controllability": controllability,
            "significance": round(
                (
                    relevance * 0.4
                    + abs(relationship_impact) * 0.3
                    + abs(value_alignment) * 0.2
                    + (10 if not expected else 0)
                ),
                2
            )
        }

        self.last_appraisal = result
        self.history.append(deepcopy(result))

        return deepcopy(result)

    def get_last(self):
        return deepcopy(self.last_appraisal)

    def get_history(self):
        return deepcopy(self.history)

    def reset(self):
        self.last_appraisal = None
        self.history.clear()
