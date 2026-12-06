from copy import deepcopy
from datetime import datetime
from uuid import uuid4


class GoalEngine:
    """Persistent goal and step tracking. Does not modify persona identity."""

    def __init__(self, memory=None):
        self.memory = memory
        self.goals = {}
        self._load()

    def _load(self):
        if self.memory is None:
            return
        records = self.memory.recall(memory_type="goal", limit=500)
        for record in records:
            content = record.get("content", {})
            if (
                isinstance(content, dict)
                and content.get("id")
                and content["id"] not in self.goals
            ):
                self.goals[content["id"]] = deepcopy(content)

    def _save(self, goal):
        self.goals[goal["id"]] = deepcopy(goal)
        if self.memory is not None:
            self.memory.remember(
                memory_type="goal",
                content=goal,
                context={"goal_id": goal["id"]},
                importance=80
            )

    def create_goal(self, title, steps=None, priority=50):
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Goal title cannot be empty")
        if (
            not isinstance(priority, (int, float))
            or isinstance(priority, bool)
            or not 0 <= priority <= 100
        ):
            raise ValueError("Priority must be between 0 and 100")

        steps = [] if steps is None else steps
        if not isinstance(steps, list) or not all(
            isinstance(step, str) and step.strip() for step in steps
        ):
            raise ValueError("Steps must be non-empty strings")

        now = datetime.now().isoformat()
        goal = {
            "id": str(uuid4()),
            "title": title.strip(),
            "priority": priority,
            "status": "pending",
            "steps": [
                {"id": index + 1, "description": step.strip(),
                 "status": "pending"}
                for index, step in enumerate(steps)
            ],
            "created_at": now,
            "updated_at": now
        }
        self._save(goal)
        return deepcopy(goal)

    def update_step(self, goal_id, step_id, status):
        if status not in ("pending", "in_progress", "completed", "blocked"):
            raise ValueError("Invalid step status")

        goal = self.goals.get(goal_id)
        if goal is None:
            raise KeyError("Goal not found")

        step = next(
            (item for item in goal["steps"] if item["id"] == step_id),
            None
        )
        if step is None:
            raise KeyError("Step not found")

        step["status"] = status
        statuses = [item["status"] for item in goal["steps"]]

        if statuses and all(x == "completed" for x in statuses):
            goal["status"] = "completed"
        elif "blocked" in statuses:
            goal["status"] = "blocked"
        elif "in_progress" in statuses or "completed" in statuses:
            goal["status"] = "in_progress"
        else:
            goal["status"] = "pending"

        goal["updated_at"] = datetime.now().isoformat()
        self._save(goal)
        return deepcopy(goal)

    def get_goal(self, goal_id):
        goal = self.goals.get(goal_id)
        return deepcopy(goal)

    def get_all(self, status=None):
        goals = list(self.goals.values())
        if status is not None:
            goals = [goal for goal in goals if goal["status"] == status]
        goals.sort(
            key=lambda goal: (
                goal["priority"], goal["updated_at"]
            ),
            reverse=True
        )
        return deepcopy(goals)
