import unittest
from cognition.knowledge_engine import KnowledgeEngine
from cognition.goal_engine import GoalEngine


class FakeMemory:
    def __init__(self):
        self.records = []

    def remember(self, memory_type, content, context=None, importance=50):
        self.records.append({
            "content": content,
            "memory_type": memory_type
        })
        return len(self.records)

    def recall(self, memory_type=None, limit=10):
        return [
            item for item in self.records
            if memory_type is None or item["memory_type"] == memory_type
        ][:limit]


class TestKnowledgeEngine(unittest.TestCase):
    def setUp(self):
        self.engine = KnowledgeEngine()

    def test_facts_and_assumptions_are_separate(self):
        result = self.engine.analyze(
            ["The server is offline"],
            ["The network may be unavailable"]
        )
        self.assertEqual(result["evidence_count"], 1)
        self.assertEqual(result["conclusions"], [])
        self.assertEqual(len(result["unverified_assumptions"]), 1)

    def test_rule_inference_requires_all_evidence(self):
        rule = {
            "if_all": ["server is offline", "backup is unavailable"],
            "then": "service outage risk",
            "confidence": 85
        }
        result = self.engine.analyze(
            ["The server is offline"], rules=[rule]
        )
        self.assertEqual(result["inference_count"], 0)

    def test_rule_inference_with_evidence(self):
        rule = {
            "if_all": ["server is offline", "backup is unavailable"],
            "then": "service outage risk",
            "confidence": 85
        }
        result = self.engine.analyze(
            ["The server is offline", "The backup is unavailable"],
            rules=[rule]
        )
        self.assertEqual(result["inference_count"], 1)
        self.assertEqual(result["confidence"], 85)

    def test_invalid_confidence_rejected(self):
        with self.assertRaises(ValueError):
            self.engine.analyze(
                ["evidence"],
                rules=[{"if_all": ["evidence"], "then": "result",
                        "confidence": 120}]
            )


class TestGoalEngine(unittest.TestCase):
    def setUp(self):
        self.memory = FakeMemory()
        self.engine = GoalEngine(self.memory)

    def test_create_goal(self):
        goal = self.engine.create_goal(
            "Build system", ["Design", "Test"], priority=80
        )
        self.assertEqual(goal["status"], "pending")
        self.assertEqual(len(goal["steps"]), 2)

    def test_complete_goal(self):
        goal = self.engine.create_goal("Build", ["Design", "Test"])
        self.engine.update_step(goal["id"], 1, "completed")
        result = self.engine.update_step(
            goal["id"], 2, "completed"
        )
        self.assertEqual(result["status"], "completed")

    def test_goal_is_persisted_and_reloaded(self):
        goal = self.engine.create_goal("Persistent goal", ["Step"])
        restored = GoalEngine(self.memory)
        self.assertEqual(
            restored.get_goal(goal["id"])["title"], "Persistent goal"
        )

    def test_invalid_step_status(self):
        goal = self.engine.create_goal("Goal", ["Step"])
        with self.assertRaises(ValueError):
            self.engine.update_step(goal["id"], 1, "unknown")

    def test_invalid_priority(self):
        with self.assertRaises(ValueError):
            self.engine.create_goal("Goal", priority=150)


if __name__ == "__main__":
    unittest.main()
