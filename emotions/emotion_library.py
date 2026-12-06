class EmotionLibrary:

    PRIMARY = {
        "joy",
        "sadness",
        "fear",
        "anger",
        "love",
        "affection",
        "curiosity",
        "surprise",
        "disgust",
        "trust"
    }

    SECONDARY = {
        "longing",
        "jealousy",
        "loneliness",
        "anxiety",
        "relief",
        "gratitude",
        "guilt",
        "shame",
        "pride",
        "frustration"
    }

    ALL = PRIMARY | SECONDARY

    @classmethod
    def exists(cls, emotion):
        return emotion in cls.ALL

    @classmethod
    def category(cls, emotion):
        if emotion in cls.PRIMARY:
            return "primary"

        if emotion in cls.SECONDARY:
            return "secondary"

        return None

    @classmethod
    def get_all(cls):
        return {
            "primary": sorted(cls.PRIMARY),
            "secondary": sorted(cls.SECONDARY)
        }
