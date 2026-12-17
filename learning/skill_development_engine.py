from copy import deepcopy
import threading


class SkillDevelopmentEngine:
    DEFAULT_SKILLS = {
        "social_understanding": "Understanding social situations",
        "communication": "Communication and response quality",
        "conflict_resolution": "Managing disagreements",
        "decision_making": "Decision quality",
        "emotional_awareness": "Understanding emotional context"
    }

    SKILL_AXES = {
        "communication": "other_satisfaction",
        "decision_making": "decision_quality"
    }

    def __init__(
        self,
        memory,
        minimum_confidence=70,
        minimum_reliability=70
    ):
        self.memory = memory
        self.minimum_confidence = minimum_confidence
        self.minimum_reliability = minimum_reliability
        self.skills = {}
        self._lock = threading.RLock()
        self._load_skills()

    def _load_skills(self):
        records = self.memory.recall(
            memory_type="skill_development",
            limit=1000
        )

        for record in reversed(records):
            if not isinstance(record, dict):
                continue

            content = record.get("content", {})
            if not isinstance(content, dict):
                continue

            name = content.get("skill")
            if name in self.DEFAULT_SKILLS:
                self.skills[name] = deepcopy(content)

        for name, description in self.DEFAULT_SKILLS.items():
            if name not in self.skills:
                self.skills[name] = {
                    "skill": name,
                    "description": description,
                    "level": 0.0,
                    "confidence": 0.0,
                    "evidence_count": 0,
                    "evidence_ids": [],
                    "evidence_weight": 0.0
                }

    def develop_from_feedback(self, skill_name, feedback_record):
        with self._lock:
            return self._develop_from_feedback_locked(
                skill_name, feedback_record
            )

    def _develop_from_feedback_locked(self, skill_name, feedback_record):
        if skill_name not in self.DEFAULT_SKILLS:
            raise ValueError("Unknown skill")

        if skill_name not in self.SKILL_AXES:
            return {
                "updated": False,
                "reason": "Skill requires dedicated evidence"
            }

        if not isinstance(feedback_record, dict):
            raise TypeError("Feedback record must be a dictionary")

        feedback_id = feedback_record.get("id")
        if feedback_id is None:
            return {
                "updated": False,
                "reason": "Feedback ID is required"
            }

        content = feedback_record.get("content", {})
        if not isinstance(content, dict):
            return {
                "updated": False,
                "reason": "Invalid feedback content"
            }

        other = content.get("other_satisfaction", {})
        if not isinstance(other, dict):
            return {
                "updated": False,
                "reason": "Missing feedback source"
            }

        source = other.get("source")
        if source not in {"explicit", "behavioral"}:
            return {
                "updated": False,
                "reason": "Feedback source is not reliable"
            }

        axis_name = self.SKILL_AXES[skill_name]
        axis = content.get(axis_name, {})

        if not isinstance(axis, dict):
            return {
                "updated": False,
                "reason": "Missing skill score"
            }

        score = axis.get("score")
        confidence = axis.get("confidence")

        if (
            not isinstance(score, (int, float))
            or isinstance(score, bool)
            or not 0 <= score <= 100
        ):
            return {
                "updated": False,
                "reason": "Invalid feedback score"
            }

        if (
            not isinstance(confidence, (int, float))
            or isinstance(confidence, bool)
            or not 0 <= confidence <= 100
            or confidence < self.minimum_confidence
        ):
            return {
                "updated": False,
                "reason": "Insufficient confidence"
            }

        reliability = other.get("evidence_reliability")

        if (
            not isinstance(reliability, (int, float))
            or isinstance(reliability, bool)
            or not 0 <= reliability <= 100
            or reliability < self.minimum_reliability
        ):
            return {
                "updated": False,
                "reason": "Insufficient evidence reliability"
            }

        current = self.skills[skill_name]

        if feedback_id in current["evidence_ids"]:
            return {
                "updated": False,
                "reason": "Duplicate feedback ignored"
            }

        weight = (confidence / 100) * (reliability / 100)
        old_weight = current["evidence_weight"]
        new_weight = old_weight + weight

        if old_weight == 0:
            new_level = float(score)
            new_confidence = float(confidence)
        else:
            new_level = (
                current["level"] * old_weight + score * weight
            ) / new_weight

            new_confidence = (
                current["confidence"] * old_weight
                + confidence * weight
            ) / new_weight

        updated = deepcopy(current)
        updated["level"] = round(new_level, 2)
        updated["confidence"] = round(new_confidence, 2)
        updated["evidence_count"] += 1
        updated["evidence_weight"] = new_weight
        updated["evidence_ids"].append(feedback_id)

        _, inserted = self.memory.remember_once(
            memory_type="skill_development",
            content=updated,
            idempotency_key=(
                f"skill:{skill_name}:feedback:{feedback_id}"
            ),
            context={"feedback_id": feedback_id},
            importance=70
        )

        if not inserted:
            return {
                "updated": False,
                "reason": "Duplicate feedback ignored"
            }

        self.skills[skill_name] = updated

        return {
            "updated": True,
            "skill": skill_name,
            "level": updated["level"],
            "confidence": updated["confidence"],
            "evidence_count": updated["evidence_count"]
        }

    def get_skill(self, skill_name):
        if skill_name not in self.skills:
            raise ValueError("Unknown skill")

        return deepcopy(self.skills[skill_name])

    def get_all_skills(self):
        return deepcopy(self.skills)

    def get_history(self, skill_name=None):
        records = self.memory.recall(
            memory_type="skill_development",
            limit=1000
        )

        history = [
            deepcopy(record.get("content", {}))
            for record in records
            if isinstance(record, dict)
            and isinstance(record.get("content"), dict)
        ]

        if skill_name is not None:
            history = [
                item for item in history
                if item.get("skill") == skill_name
            ]

        return history
