from collections import defaultdict
from copy import deepcopy
import hashlib
import json


class LearningEngine:
    AXIS_WEIGHTS = {
        "self_satisfaction": 0.30,
        "decision_quality": 0.40,
        "other_satisfaction": 0.30
    }

    ALLOWED_BEHAVIORS = {
        "engage",
        "support",
        "deescalate",
        "cautious",
        "neutral",
        "defer"
    }

    def __init__(
        self,
        memory,
        min_samples=2,
        minimum_score=65,
        improvement_margin=10
    ):
        self.memory = memory
        self.min_samples = min_samples
        self.minimum_score = minimum_score
        self.improvement_margin = improvement_margin
        self.history = []
        self._load_history()

    def _event_key(self, event):
        serialized = json.dumps(
            event,
            sort_keys=True,
            ensure_ascii=False,
            default=str
        )
        return hashlib.sha256(
            serialized.encode("utf-8")
        ).hexdigest()

    def _load_history(self):
        recall = getattr(self.memory, "recall", None)

        if not callable(recall):
            return

        records = recall(memory_type="learning", limit=1000)

        for record in reversed(records):
            if not isinstance(record, dict):
                continue

            content = record.get("content")

            if isinstance(content, dict):
                self.history.append(deepcopy(content))

    def _evaluate_feedback(self, feedback):
        if not isinstance(feedback, dict):
            return None

        content = feedback.get("content", {})
        if not isinstance(content, dict):
            return None

        other = content.get("other_satisfaction", {})
        if not isinstance(other, dict):
            return None

        source = other.get("source", "unknown")

        if source not in {"explicit", "behavioral"}:
            return None

        weighted_score = 0
        total_weight = 0

        for axis, axis_weight in self.AXIS_WEIGHTS.items():
            result = content.get(axis, {})

            if not isinstance(result, dict):
                continue

            score = result.get("score")
            confidence = result.get("confidence", 0)

            if (
                not isinstance(score, (int, float))
                or isinstance(score, bool)
                or not 0 <= score <= 100
            ):
                continue

            if (
                not isinstance(confidence, (int, float))
                or isinstance(confidence, bool)
                or not 0 <= confidence <= 100
            ):
                continue

            reliability = 1

            if axis == "other_satisfaction":
                evidence_reliability = other.get(
                    "evidence_reliability", 0
                )

                if (
                    not isinstance(evidence_reliability, (int, float))
                    or isinstance(evidence_reliability, bool)
                    or not 0 <= evidence_reliability <= 100
                ):
                    continue

                reliability = evidence_reliability / 100

            weight = axis_weight * (confidence / 100) * reliability

            weighted_score += score * weight
            total_weight += weight

        if total_weight == 0:
            return None

        return weighted_score / total_weight

    def recommend_behavior(
        self, event, baseline_behavior, event_id=None
    ):
        if not isinstance(event, dict):
            raise TypeError("Event must be a dictionary")

        if baseline_behavior not in self.ALLOWED_BEHAVIORS:
            raise ValueError("Unknown baseline behavior")

        result = {
            "baseline_behavior": baseline_behavior,
            "recommended_behavior": baseline_behavior,
            "learning_applied": False,
            "learning_recorded": False,
            "evidence_count": 0,
            "reason": "Insufficient reliable experience"
        }

        if baseline_behavior in {"deescalate", "defer"}:
            result["reason"] = "Protective behavior preserved"
            return result

        similar = self.memory.recall_similar_communications(
            event,
            limit=30
        )

        if not similar:
            return result

        communication_map = {}

        for item in similar:
            if not isinstance(item, dict):
                continue

            memory_id = item.get("id")
            content = item.get("content", {})

            if not isinstance(content, dict):
                continue

            behavior = content.get("behavior")

            if behavior in self.ALLOWED_BEHAVIORS:
                communication_map[memory_id] = behavior

        if not communication_map:
            return result

        feedback_records = self.memory.recall_feedback(limit=100)
        behavior_scores = defaultdict(list)

        for feedback in feedback_records:
            if not isinstance(feedback, dict):
                continue

            context = feedback.get("context", {})
            if not isinstance(context, dict):
                continue

            communication_id = context.get("communication_memory_id")

            if communication_id not in communication_map:
                continue

            behavior = communication_map[communication_id]
            score = self._evaluate_feedback(feedback)

            if score is not None:
                behavior_scores[behavior].append(
                    (communication_id, score)
                )

        candidates = []

        for behavior, records in behavior_scores.items():
            unique_records = {}

            for communication_id, score in records:
                unique_records[communication_id] = score

            if len(unique_records) < self.min_samples:
                continue

            average = sum(unique_records.values()) / len(unique_records)

            candidates.append({
                "behavior": behavior,
                "score": round(average, 2),
                "samples": len(unique_records)
            })

        baseline = next(
            (
                item for item in candidates
                if item["behavior"] == baseline_behavior
            ),
            None
        )

        if baseline is None:
            result["reason"] = (
                "Insufficient reliable baseline evidence for comparison"
            )
            return result

        result["baseline_score"] = baseline["score"]
        result["baseline_evidence"] = baseline["samples"]

        best = max(
            candidates,
            key=lambda item: (item["score"], item["samples"])
        )

        result["evidence_count"] = best["samples"]
        result["learned_score"] = best["score"]

        if best["score"] < self.minimum_score:
            result["reason"] = (
                "Previous outcomes were not sufficiently positive"
            )
            return result

        if best["behavior"] == baseline_behavior:
            result["reason"] = (
                "Experience supports the original behavior"
            )
            return result

        improvement = best["score"] - baseline["score"]
        result["improvement"] = round(improvement, 2)

        if improvement < self.improvement_margin:
            result["reason"] = (
                "Alternative behavior did not outperform baseline enough"
            )
            return result

        result["recommended_behavior"] = best["behavior"]
        result["learning_applied"] = True
        result["reason"] = (
            "Alternative behavior has stronger reliable outcomes"
        )

        if event_id is not None:
            if not isinstance(event_id, str) or not event_id.strip():
                raise ValueError("Invalid event ID")
            event_key = f"event:{event_id}"
            result["event_id"] = event_id
        else:
            event_key = self._event_key(event)

        result["event_key"] = event_key

        if event_id is not None:
            duplicate = any(
                item.get("event_id") == event_id
                for item in self.history
            )
        else:
            duplicate = any(
                item.get("event_key") == event_key
                and item.get("baseline_behavior") == baseline_behavior
                and item.get("recommended_behavior") == best["behavior"]
                and item.get("improvement") == result["improvement"]
                for item in self.history
            )

        if duplicate:
            result["reason"] = "Duplicate learning decision suppressed"
            return result

        result["learning_recorded"] = True

        context = {"event": event}
        if event_id is not None:
            context["event_id"] = event_id

        if event_id is not None:
            remember_once = getattr(self.memory, "remember_once", None)
            if not callable(remember_once):
                raise RuntimeError(
                    "Memory engine does not support idempotent learning storage"
                )

            _, inserted = remember_once(
                memory_type="learning",
                content=result,
                context=context,
                importance=70,
                idempotency_key=f"learning:{event_id}"
            )

            if not inserted:
                result["learning_recorded"] = False
                result["reason"] = "Duplicate learning decision suppressed"
                return result
        else:
            remember = getattr(self.memory, "remember", None)
            if callable(remember):
                remember(
                    memory_type="learning",
                    content=result,
                    context=context,
                    importance=70
                )

        self.history.append(deepcopy(result))
        return result

    def get_history(self):
        return deepcopy(self.history)

    def reset_history(self):
        self.history.clear()
