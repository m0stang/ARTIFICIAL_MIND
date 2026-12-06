from copy import deepcopy


class Reasoning:
    def __init__(self):
        self.last_analysis = None
        self.analysis_history = []

    def analyze(self, facts, assumptions=None):
        if not isinstance(facts, list):
            raise TypeError("Facts must be a list")

        if not all(isinstance(item, str) and item.strip() for item in facts):
            raise ValueError("Every fact must be a non-empty string")

        if assumptions is None:
            assumptions = []

        if not isinstance(assumptions, list):
            raise TypeError("Assumptions must be a list")

        if not all(
            isinstance(item, str) and item.strip()
            for item in assumptions
        ):
            raise ValueError(
                "Every assumption must be a non-empty string"
            )

        unique_facts = list(dict.fromkeys(facts))
        unique_assumptions = list(dict.fromkeys(assumptions))

        if not unique_facts:
            confidence = 0
            confidence_reason = "No verified facts provided"
        else:
            confidence = 50
            confidence_reason = (
                "Initial confidence based on supplied facts; "
                "independent verification is unavailable"
            )

        analysis = {
            "facts": deepcopy(unique_facts),
            "assumptions": deepcopy(unique_assumptions),
            "conclusions": [],
            "confidence": confidence,
            "confidence_reason": confidence_reason,
            "reasoning": []
        }

        if unique_facts:
            analysis["reasoning"].append(
                "Analysis based on supplied facts"
            )

        if unique_assumptions:
            analysis["reasoning"].append(
                "Assumptions are unverified and are not treated as facts"
            )

        if len(unique_facts) != len(facts):
            analysis["reasoning"].append(
                "Duplicate facts were excluded"
            )

        self.last_analysis = analysis
        self.analysis_history.append(deepcopy(analysis))

        return deepcopy(analysis)

    def add_conclusion(self, conclusion, confidence, reason):
        if not isinstance(conclusion, str) or not conclusion.strip():
            raise ValueError("Conclusion cannot be empty")

        if (
            not isinstance(confidence, (int, float))
            or isinstance(confidence, bool)
            or not 0 <= confidence <= 100
        ):
            raise ValueError("Confidence must be between 0 and 100")

        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Reason cannot be empty")

        if self.last_analysis is None:
            raise RuntimeError("No analysis available")

        result = {
            "conclusion": conclusion,
            "confidence": confidence,
            "reason": reason
        }

        self.last_analysis["conclusions"].append(result)
        self.analysis_history[-1] = deepcopy(self.last_analysis)

        return deepcopy(result)

    def get_last_analysis(self):
        return deepcopy(self.last_analysis)

    def get_history(self):
        return deepcopy(self.analysis_history)

    def reset(self):
        self.last_analysis = None
        self.analysis_history.clear()
