from memory.memory_storage import MemoryStorage
from memory.memory_retrieval import MemoryRetrieval


class MemoryEngine:
    def __init__(self, db_path="data/memory.db"):
        self.storage = MemoryStorage(db_path)
        self.retrieval = MemoryRetrieval(self.storage)

    def remember(
        self,
        memory_type,
        content,
        context=None,
        importance=50
    ):
        return self.storage.save(
            memory_type=memory_type,
            content=content,
            context=context,
            importance=importance
        )

    def remember_once(
        self,
        memory_type,
        content,
        idempotency_key,
        context=None,
        importance=50
    ):
        return self.storage.save_once(
            memory_type=memory_type,
            content=content,
            idempotency_key=idempotency_key,
            context=context,
            importance=importance
        )

    def recall(
        self,
        query=None,
        memory_type=None,
        limit=10
    ):
        return self.retrieval.retrieve(
            query=query,
            memory_type=memory_type,
            limit=limit
        )

    def recall_by_id(self, memory_id):
        return self.retrieval.retrieve_by_id(memory_id)

    def recall_recent(self, limit=10):
        return self.retrieval.retrieve_recent(limit)

    def remember_communication(
        self,
        communication_result,
        outcome=None,
        importance=60,
        event_id=None
    ):
        if not isinstance(communication_result, dict):
            raise TypeError("Communication result must be a dictionary")

        content = {
            "behavior": communication_result.get("behavior"),
            "response_type": communication_result.get("response_type"),
            "style": communication_result.get("style"),
            "adjustments": communication_result.get("adjustments", []),
            "outcome": outcome
        }

        context = {
            "event": communication_result.get("event"),
            "emotional_context": communication_result.get("context")
        }

        if event_id is not None:
            if not isinstance(event_id, str) or not event_id.strip():
                raise ValueError("Invalid event ID")

            memory_id, _ = self.remember_once(
                memory_type="communication",
                content=content,
                context=context,
                importance=importance,
                idempotency_key=f"communication:{event_id}"
            )
            return memory_id

        return self.remember(
            memory_type="communication",
            content=content,
            context=context,
            importance=importance
        )


    def recall_similar_communications(self, event, limit=5):
        if not isinstance(event, dict):
            raise TypeError("Event must be a dictionary")

        search_terms = []

        source = event.get("source")
        event_content = event.get("content")

        if isinstance(source, str) and source.strip():
            search_terms.append(source)

        if isinstance(event_content, str) and event_content.strip():
            search_terms.append(event_content)

        if not search_terms:
            return []

        return self.recall(
            query=" ".join(search_terms),
            memory_type="communication",
            limit=limit
        )

    def remember_feedback(
        self,
        feedback_result,
        context=None,
        importance=70,
        feedback_id=None
    ):
        if not isinstance(feedback_result, dict):
            raise TypeError("Feedback result must be a dictionary")

        if context is None:
            context = {}

        if not isinstance(context, dict):
            raise TypeError("Feedback context must be a dictionary")

        if feedback_id is not None:
            if not isinstance(feedback_id, str) or not feedback_id.strip():
                raise ValueError("Invalid feedback ID")

            memory_id, _ = self.remember_once(
                memory_type="feedback",
                content=feedback_result,
                idempotency_key=f"feedback:{feedback_id}",
                context=context,
                importance=importance
            )
            return memory_id

        return self.remember(
            memory_type="feedback",
            content=feedback_result,
            context=context,
            importance=importance
        )

    def recall_feedback(self, limit=10):
        return self.recall(
            memory_type="feedback",
            limit=limit
        )

    def close(self):
        self.storage.close()
