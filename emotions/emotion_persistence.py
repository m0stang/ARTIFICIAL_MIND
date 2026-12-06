class EmotionPersistence:

    LEVELS = {
        "persistent": {
            "love",
            "trust",
            "affection"
        },

        "long_term": {
            "longing",
            "jealousy",
            "loneliness"
        },

        "medium_term": {
            "sadness",
            "fear",
            "anxiety",
            "joy",
            "gratitude",
            "guilt",
            "shame",
            "pride",
            "frustration",
            "relief"
        },

        "short_term": {
            "surprise",
            "anger",
            "disgust",
            "curiosity"
        }
    }

    @classmethod
    def get_level(cls, emotion):
        for level, emotions in cls.LEVELS.items():
            if emotion in emotions:
                return level

        return None

    @classmethod
    def is_persistent(cls, emotion):
        return cls.get_level(emotion) == "persistent"
