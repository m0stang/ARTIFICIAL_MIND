import math
from emotions.emotion_library import EmotionLibrary


class EmotionValidator:
    REQUIRED_FIELDS = {
        "observed_facts",
        "observed_emotions",
        "inferred_emotions",
        "unsupported_assumptions",
        "unknowns",
    }

    @staticmethod
    def _unique(items):
        result = []
        seen = set()

        for item in items:
            value = item.strip()
            key = value.casefold()

            if key not in seen:
                seen.add(key)
                result.append(value)

        return result

    def validate(self, analysis):
        if not isinstance(analysis, dict):
            raise TypeError("Analysis must be a dictionary")

        if set(analysis) != self.REQUIRED_FIELDS:
            raise ValueError("Invalid analysis fields")

        list_fields = (
            "observed_facts",
            "observed_emotions",
            "unsupported_assumptions",
            "unknowns",
        )

        for field in list_fields:
            if not isinstance(analysis[field], list):
                raise TypeError(f"{field} must be a list")

            if not all(
                isinstance(item, str) and item.strip()
                for item in analysis[field]
            ):
                raise ValueError(f"{field} contains invalid items")

        if not isinstance(analysis["inferred_emotions"], list):
            raise TypeError("inferred_emotions must be a list")

        observed = []
        rejected_observed = []
        observed_names = set()

        for item in analysis["observed_emotions"]:
            name = item.strip().casefold()

            if not EmotionLibrary.exists(name):
                rejected_observed.append({
                    "emotion": item.strip(),
                    "reason": "Unknown emotion",
                })
                continue

            if name not in observed_names:
                observed_names.add(name)
                observed.append(name)

        inferred = []
        rejected = []
        seen_inferred = set()

        for item in analysis["inferred_emotions"]:
            if not isinstance(item, dict):
                raise ValueError("Invalid inferred emotion item")

            if set(item) != {"emotion", "confidence", "intensity", "evidence"}:
                raise ValueError("Invalid inferred emotion fields")

            emotion = item["emotion"]
            confidence = item["confidence"]
            intensity = item["intensity"]
            evidence = item["evidence"]

            if not isinstance(emotion, str) or not emotion.strip():
                raise ValueError("Invalid emotion name")

            if (
                not isinstance(confidence, (int, float))
                or isinstance(confidence, bool)
                or not math.isfinite(confidence)
                or not 0 <= confidence <= 1
            ):
                raise ValueError("Confidence must be between 0 and 1")

            if (
                not isinstance(intensity, (int, float))
                or isinstance(intensity, bool)
                or not math.isfinite(intensity)
                or not 0 <= intensity <= 100
            ):
                raise ValueError("Intensity must be between 0 and 100")

            if not isinstance(evidence, str) or not evidence.strip():
                raise ValueError("Inference evidence is required")

            name = emotion.strip().casefold()

            if not EmotionLibrary.exists(name):
                rejected.append({
                    "emotion": emotion,
                    "reason": "Unknown emotion",
                })
                continue

            if name in observed_names:
                rejected.append({
                    "emotion": emotion,
                    "reason": "Already explicitly observed",
                })
                continue

            if name in seen_inferred:
                rejected.append({
                    "emotion": emotion,
                    "reason": "Duplicate inference",
                })
                continue

            seen_inferred.add(name)

            inferred.append({
                "emotion": name,
                "confidence": float(confidence),
                "intensity": float(intensity),
                "evidence": evidence.strip(),
            })

        return {
            "observed_facts": self._unique(analysis["observed_facts"]),
            "observed_emotions": observed,
            "inferred_emotions": inferred,
            "unsupported_assumptions": self._unique(
                analysis["unsupported_assumptions"]
            ),
            "unknowns": self._unique(analysis["unknowns"]),
            "rejected_observed_emotions": rejected_observed,
            "rejected_inferences": rejected,
        }
