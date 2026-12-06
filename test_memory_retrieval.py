import unittest
from memory.memory_retrieval import MemoryRetrieval


class FakeStorage:
    def __init__(self, memories):
        self.memories = memories

    def get_all(self, limit=1000):
        return self.memories[:limit]

    def get_by_type(self, memory_type, limit=1000):
        return [
            item for item in self.memories
            if item.get("memory_type") == memory_type
        ][:limit]

    def get(self, memory_id):
        return next(
            (item for item in self.memories if item.get("id") == memory_id),
            None
        )


class TestMemoryRetrieval(unittest.TestCase):
    def setUp(self):
        self.storage = FakeStorage([
            {
                "id": 1,
                "memory_type": "experience",
                "content": "The user discussed artificial intelligence",
                "context": {},
                "importance": 70,
                "created_at": "2026-12-01T10:00:00"
            },
            {
                "id": 2,
                "memory_type": "experience",
                "content": "المستخدم تحدث عن الذكاء الاصطناعي",
                "context": {},
                "importance": 80,
                "created_at": "2026-12-02T10:00:00"
            },
            {
                "id": 3,
                "memory_type": "experience",
                "content": "Cooking and Japanese food",
                "context": {},
                "importance": 50,
                "created_at": "2026-12-02T10:00:00"
            }
        ])
        self.engine = MemoryRetrieval(self.storage)

    def test_english_search(self):
        result = self.engine.retrieve("artificial intelligence")
        self.assertEqual(result[0]["id"], 1)

    def test_arabic_normalization(self):
        result = self.engine.retrieve("الذكاء الاصطناعي")
        self.assertEqual(result[0]["id"], 2)

    def test_irrelevant_query(self):
        self.assertEqual(
            self.engine.retrieve("space rockets"), []
        )

    def test_memory_type_filter(self):
        result = self.engine.retrieve(
            "artificial intelligence", memory_type="experience"
        )
        self.assertTrue(all(
            item["memory_type"] == "experience" for item in result
        ))

    def test_limit_validation(self):
        with self.assertRaises(ValueError):
            self.engine.retrieve("test", limit=0)

    def test_query_type_validation(self):
        with self.assertRaises(TypeError):
            self.engine.retrieve(123)

    def test_results_are_copies(self):
        result = self.engine.retrieve("artificial intelligence")
        result[0]["content"] = "changed"
        self.assertNotEqual(
            self.storage.memories[0]["content"], "changed"
        )


if __name__ == "__main__":
    unittest.main()
