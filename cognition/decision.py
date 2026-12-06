from copy import deepcopy


class Decision:

    def __init__(self):
        self.last_decision = None
        self.history = []

    def evaluate_options(self, options):

        if not isinstance(options, list) or not options:
            raise ValueError("Options must be a non-empty list")

        results = []
        option_names = set()

        for option in options:

            if not isinstance(option, dict):
                raise TypeError("Each option must be a dictionary")

            name = option.get("name")

            if not isinstance(name, str) or not name.strip():
                raise ValueError("Every option needs a name")

            normalized_name = name.strip().casefold()
            if normalized_name in option_names:
                raise ValueError("Option names must be unique")

            option_names.add(normalized_name)

            values = {
                "value_alignment": option.get("value_alignment", 50),
                "motivation": option.get("motivation", 50),
                "emotional_impact": option.get("emotional_impact", 50),
                "risk": option.get("risk", 50),
                "consequences": option.get("consequences", 50)
            }

            for key, value in values.items():
                if (
                    not isinstance(value, (int, float))
                    or isinstance(value, bool)
                    or not 0 <= value <= 100
                ):
                    raise ValueError(f"Invalid score: {key}")

            score = round(
                values["value_alignment"] * 0.30
                + values["motivation"] * 0.20
                + values["emotional_impact"] * 0.15
                + (100 - values["risk"]) * 0.20
                + values["consequences"] * 0.15,
                2
            )

            results.append({
                "name": name,
                "scores": values,
                "final_score": score
            })

        results.sort(
            key=lambda item: item["final_score"],
            reverse=True
        )

        tie_detected = (
            len(results) > 1
            and results[0]["final_score"] == results[1]["final_score"]
        )

        selection_reason = (
            "Selected by input order among options with equal top scores"
            if tie_detected
            else "Selected because it achieved the highest final score"
        )

        self.last_decision = {
            "ranked_options": results,
            "selected": results[0]["name"],
            "tie_detected": tie_detected,
            "selection_reason": selection_reason
        }

        self.history.append(deepcopy(self.last_decision))

        return deepcopy(self.last_decision)

    def get_last_decision(self):
        return deepcopy(self.last_decision)

    def get_history(self):
        return deepcopy(self.history)

    def reset(self):
        self.last_decision = None
        self.history.clear()
