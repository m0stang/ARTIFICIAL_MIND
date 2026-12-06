from datetime import datetime
from copy import deepcopy


class StateManager:
    def __init__(self):
        self.state = {
            "persona": {},
            "emotions": {},
            "mood": {},
            "creator_bond": {},
            "memory_context": [],
            "cognition": {},
            "behavior": {},
            "last_updated": None
        }
        self._persona_locked = False

    def update(self, section, data):
        if section not in self.state:
            raise ValueError(f"Unknown state section: {section}")

        if section == "last_updated":
            raise ValueError("Cannot update last_updated directly")

        if not isinstance(data, dict):
            raise TypeError("Data must be a dictionary")

        if section == "persona":
            if self._persona_locked:
                raise PermissionError(
                    "Core personality state is locked"
                )

            self.state["persona"] = deepcopy(data)
            self._persona_locked = True
        else:
            self.state[section].update(deepcopy(data))

        self.state["last_updated"] = datetime.now().isoformat()

    def get(self, section):
        if section not in self.state:
            raise ValueError(f"Unknown state section: {section}")

        return deepcopy(self.state[section])

    def get_all(self):
        return deepcopy(self.state)

    def reset(self):
        if self._persona_locked:
            raise PermissionError(
                "Cannot reset state while core personality is locked"
            )

        for key in self.state:
            self.state[key] = (
                [] if key == "memory_context"
                else None if key == "last_updated"
                else {}
            )
