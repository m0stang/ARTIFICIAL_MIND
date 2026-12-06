from copy import deepcopy
from collections import Counter
from datetime import datetime
import math
from functools import lru_cache
import re
import unicodedata


class MemoryRetrieval:
    STOP_WORDS = {
        "the", "a", "an", "is", "are", "was", "were", "to",
        "of", "in", "on", "at", "and", "or", "for", "with",
        "this", "that", "it", "i", "you", "he", "she", "we",
        "they", "me", "my", "your", "his", "her", "our",
        "من", "في", "على", "الى", "إلى", "عن", "مع", "هذا",
        "هذه", "ذلك", "تلك", "هو", "هي", "انا", "أنا",
        "انت", "أنت", "كان", "كانت", "يكون", "تكون",
        "و", "او", "أو", "ثم", "ما", "لا", "لم", "لن",
        "قد", "كل", "بعد", "قبل", "بين", "عند", "كما"
    }

    def __init__(self, storage):
        if storage is None:
            raise ValueError("Memory storage is required")
        self.storage = storage

    @staticmethod
    def _normalize(text):
        text = unicodedata.normalize("NFKC", str(text)).lower()
        text = re.sub(r"[\u064B-\u065F\u0670]", "", text)
        text = re.sub(r"[إأآٱ]", "ا", text)
        text = text.replace("ى", "ي").replace("ة", "ه")
        return text

    @classmethod
    @lru_cache(maxsize=8192)
    def _tokenize(cls, text):
        normalized = cls._normalize(text)
        words = re.findall(r"[a-z0-9_]+|[\u0621-\u064A]+", normalized)
        return [
            word for word in words
            if len(word) > 1 and word not in cls.STOP_WORDS
        ]

    @classmethod
    def _searchable_text(cls, memory):
        return (
            str(memory.get("content", "")) + " " +
            str(memory.get("context", ""))
        )

    @staticmethod
    def _recency_factor(created_at):
        try:
            created = datetime.fromisoformat(str(created_at))
            age_days = max(
                0,
                (datetime.now(created.tzinfo) - created).total_seconds()
                / 86400
            )
            return 1.0 / (1.0 + age_days / 90.0)
        except (ValueError, TypeError):
            return 0.5

    @classmethod
    def _score(cls, query_tokens, memory, document_frequency, total_docs):
        tokens = cls._tokenize(cls._searchable_text(memory))
        if not tokens:
            return 0.0

        frequencies = Counter(tokens)
        length_factor = 1 + math.log1p(len(tokens)) / 10
        score = 0.0

        for token in query_tokens:
            frequency = frequencies.get(token, 0)
            if not frequency:
                continue

            df = document_frequency.get(token, 0)
            inverse_frequency = math.log(
                1 + (total_docs - df + 0.5) / (df + 0.5)
            )
            score += inverse_frequency * (
                frequency / (frequency + 1.2)
            )

        importance = memory.get("importance", 50)
        if not isinstance(importance, (int, float)):
            importance = 50

        importance_factor = 0.75 + max(
            0, min(100, importance)
        ) / 200

        recency_factor = cls._recency_factor(
            memory.get("created_at")
        )

        return score / length_factor * importance_factor * (
            0.85 + 0.15 * recency_factor
        )

    def retrieve(self, query=None, memory_type=None, limit=10):
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            raise ValueError("Limit must be a positive integer")

        if query is not None and not isinstance(query, str):
            raise TypeError("Query must be a string")

        if memory_type is not None:
            memories = self.storage.get_by_type(memory_type, limit=1000)
        else:
            memories = self.storage.get_all(limit=1000)

        if not query or not query.strip():
            memories.sort(
                key=lambda memory: (
                    memory.get("importance", 0),
                    memory.get("created_at", "")
                ),
                reverse=True
            )
            return deepcopy(memories[:limit])

        query_tokens = list(dict.fromkeys(self._tokenize(query)))
        if not query_tokens:
            return []

        document_frequency = Counter()
        for memory in memories:
            document_frequency.update(
                set(self._tokenize(self._searchable_text(memory)))
            )

        scored = []
        for memory in memories:
            score = self._score(
                query_tokens, memory, document_frequency, len(memories)
            )
            if score > 0:
                scored.append((score, memory))

        scored.sort(
            key=lambda item: (
                item[0],
                item[1].get("importance", 0),
                item[1].get("created_at", "")
            ),
            reverse=True
        )

        return deepcopy([memory for _, memory in scored[:limit]])

    def retrieve_by_id(self, memory_id):
        return deepcopy(self.storage.get(memory_id))

    def retrieve_recent(self, limit=10):
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            raise ValueError("Limit must be a positive integer")

        return deepcopy(self.storage.get_all(limit=limit))
