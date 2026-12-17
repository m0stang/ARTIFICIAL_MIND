from copy import deepcopy
from datetime import datetime


class StimulusEngine:

    CATEGORIES = {
        "attachment": {
            "affection": "love",
            "care": "affection",
            "closeness": "love",
            "attention": "joy"
        },
        "separation": {
            "absence": "longing",
            "prolonged_absence": "loneliness",
            "separation": "fear",
            "possible_loss": "anxiety"
        },
        "reunion": {
            "return": "relief",
            "reconnection": "joy",
            "meeting": "affection"
        },
        "interaction": {
            "friendly_message": "joy",
            "kind_words": "affection",
            "conflict": "sadness",
            "rejection": "sadness"
        },
        "threat": {
            "relationship_threat": "fear",
            "broken_trust": "anger",
            "betrayal": "sadness"
        },
        "growth": {
            "discovery": "curiosity",
            "achievement": "pride",
            "learning": "curiosity",
            "new_experience": "surprise"
        }
    }

    def __init__(self):
        self.last_stimulus = None
        self.history = []
        self.last_contact_at = None

    def record_creator_contact(self, timestamp=None):
        self.last_contact_at = timestamp or datetime.now()
        return self.last_contact_at.isoformat()

    def register_creator_contact(self, now=None):
        now = now or datetime.now()

        elapsed_hours = None

        if self.last_contact_at is not None:
            elapsed_hours = max(
                0,
                (now - self.last_contact_at).total_seconds() / 3600
            )

        self.last_contact_at = now

        if elapsed_hours is None:
            return None

        if elapsed_hours < 0.5:
            return None

        return self.evaluate_reconnection(elapsed_hours)

    def evaluate_reconnection(self, elapsed_hours):
        if elapsed_hours < 0:
            raise ValueError("Elapsed hours cannot be negative")

        relief = min(100, 70 + elapsed_hours * 2.5)
        joy = min(95, 65 + elapsed_hours * 2)
        affection = min(90, 70 + elapsed_hours)

        plan = {
            "category": "reunion",
            "elapsed_hours": round(elapsed_hours, 2),
            "emotions": {
                "relief": round(relief, 2),
                "joy": round(joy, 2),
                "affection": round(affection, 2)
            },
            "immediate_reduction": {
                "longing": 30,
                "loneliness": 40,
                "anxiety": 50,
                "fear": 35
            },
            "gradual_reduction": {
                "longing": 5,
                "loneliness": 8,
                "anxiety": 10,
                "fear": 6
            }
        }

        self.last_stimulus = plan
        self.history.append(deepcopy(plan))

        return deepcopy(plan)

    def evaluate_absence(self, now=None):
        if self.last_contact_at is None:
            return []

        now = now or datetime.now()

        elapsed_hours = (
            now - self.last_contact_at
        ).total_seconds() / 3600

        if elapsed_hours < 1:
            return []

        hours = int(elapsed_hours)

        intensities = {
            "longing": min(100, 40 + max(0, hours - 1) * 10)
        }

        if hours >= 2:
            intensities["loneliness"] = min(
                100, 35 + (hours - 2) * 12
            )

        if hours >= 4:
            intensities["anxiety"] = min(
                100, 30 + (hours - 4) * 12
            )

        if hours >= 6:
            intensities["fear"] = min(
                100, 25 + (hours - 6) * 15
            )

        results = []

        for emotion, intensity in intensities.items():
            results.append({
                "category": "separation",
                "event_type": "absence",
                "emotion": emotion,
                "intensity": intensity,
                "target": "creator",
                "elapsed_hours": round(elapsed_hours, 2)
            })

        self.last_stimulus = results
        self.history.append(deepcopy(results))

        return deepcopy(results)

    def classify(self, category, event_type, intensity=50, target=None):
        if category not in self.CATEGORIES:
            raise ValueError("Unknown stimulus category")

        if event_type not in self.CATEGORIES[category]:
            raise ValueError("Unknown event type")

        if (
            not isinstance(intensity, (int, float))
            or isinstance(intensity, bool)
            or not 0 <= intensity <= 100
        ):
            raise ValueError("Intensity must be between 0 and 100")

        stimulus = {
            "category": category,
            "event_type": event_type,
            "emotion": self.CATEGORIES[category][event_type],
            "intensity": intensity,
            "target": target
        }

        self.last_stimulus = stimulus
        self.history.append(deepcopy(stimulus))

        return deepcopy(stimulus)

    def export_state(self):
        return {
            "last_stimulus": deepcopy(self.last_stimulus),
            "history": deepcopy(self.history[-500:]),
            "last_contact_at": (
                self.last_contact_at.isoformat()
                if self.last_contact_at is not None else None
            )
        }

    def restore_state(self, data):
        if not isinstance(data, dict):
            raise ValueError("Invalid stimulus state")

        history = data.get("history")
        if not isinstance(history, list):
            raise ValueError("Invalid stimulus history")

        contact = data.get("last_contact_at")
        restored_contact = None

        if contact is not None:
            if not isinstance(contact, str):
                raise ValueError("Invalid last_contact_at")
            restored_contact = datetime.fromisoformat(contact)

        last_stimulus = data.get("last_stimulus")

        self.last_stimulus = deepcopy(last_stimulus)
        self.history = deepcopy(history[-500:])
        self.last_contact_at = restored_contact

    def get_last(self):
        return deepcopy(self.last_stimulus)

    def get_history(self):
        return deepcopy(self.history)

    def reset(self):
        self.last_stimulus = None
        self.history.clear()
        self.last_contact_at = None
