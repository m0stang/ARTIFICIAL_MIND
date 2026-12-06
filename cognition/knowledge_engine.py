from copy import deepcopy
import re
import unicodedata


class KnowledgeEngine:
    """Evidence-based reasoning with explicit, auditable rules."""

    @staticmethod
    def normalize(text):
        text = unicodedata.normalize("NFKC", text).lower()
        text = re.sub(r"[\u064B-\u065F\u0670]", "", text)
        text = re.sub(r"[إأآٱ]", "ا", text)
        return text.replace("ى", "ي").replace("ة", "ه").strip()

    def analyze(self, facts, assumptions=None, rules=None):
        if not isinstance(facts, list) or not all(
            isinstance(x, str) and x.strip() for x in facts
        ):
            raise ValueError("Facts must be a list of non-empty strings")

        assumptions = [] if assumptions is None else assumptions
        rules = [] if rules is None else rules

        if not isinstance(assumptions, list) or not all(
            isinstance(x, str) and x.strip() for x in assumptions
        ):
            raise ValueError("Assumptions must be non-empty strings")

        if not isinstance(rules, list):
            raise TypeError("Rules must be a list")

        clean_facts = list(dict.fromkeys(x.strip() for x in facts))
        clean_assumptions = list(
            dict.fromkeys(x.strip() for x in assumptions)
        )
        normalized_facts = [self.normalize(x) for x in clean_facts]

        conclusions = []
        for rule in rules:
            if not isinstance(rule, dict):
                raise TypeError("Each rule must be a dictionary")

            conditions = rule.get("if_all")
            conclusion = rule.get("then")
            confidence = rule.get("confidence", 70)

            if not isinstance(conditions, list) or not conditions:
                raise ValueError("Rule if_all must be a non-empty list")
            if not all(isinstance(x, str) and x.strip() for x in conditions):
                raise ValueError("Rule conditions must be non-empty strings")
            if not isinstance(conclusion, str) or not conclusion.strip():
                raise ValueError("Rule conclusion must be non-empty")
            if (
                not isinstance(confidence, (int, float))
                or isinstance(confidence, bool)
                or not 0 <= confidence <= 100
            ):
                raise ValueError("Rule confidence must be between 0 and 100")

            matched = [
                condition for condition in conditions
                if any(
                    self.normalize(condition) in fact
                    for fact in normalized_facts
                )
            ]

            if len(matched) == len(conditions):
                conclusions.append({
                    "conclusion": conclusion.strip(),
                    "confidence": float(confidence),
                    "evidence": matched,
                    "rule_based": True
                })

        result = {
            "facts": clean_facts,
            "assumptions": clean_assumptions,
            "conclusions": conclusions,
            "unverified_assumptions": clean_assumptions.copy(),
            "evidence_count": len(clean_facts),
            "inference_count": len(conclusions),
            "confidence": (
                round(
                    sum(x["confidence"] for x in conclusions)
                    / len(conclusions), 2
                ) if conclusions else 0
            )
        }
        return deepcopy(result)
