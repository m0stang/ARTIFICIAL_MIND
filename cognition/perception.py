from datetime import datetime
from copy import deepcopy


class Perception:

    def __init__(self):
        self.last_perception = None
        self.history = []

    def perceive(self, source, content, metadata=None):

        if not isinstance(source, str) or not source.strip():
            raise ValueError("Source must be a non-empty string")

        if content is None:
            raise ValueError("Content cannot be empty")

        event = {
            "id": len(self.history) + 1,
            "source": source,
            "content": content,
            "metadata": metadata or {},
            "timestamp": datetime.now().isoformat()
        }

        self.last_perception = event
        self.history.append(event)

        return deepcopy(event)

    def get_last(self):
        return deepcopy(self.last_perception)

    def get_history(self):
        return deepcopy(self.history)

    def clear_history(self):
        self.history.clear()
        self.last_perception = None
