class EmotionInteractions:

    RULES = {
        "love": {
            "anger": -0.15,
            "fear": -0.10
        },

        "longing": {
            "sadness": 0.20,
            "loneliness": 0.25
        },

        "jealousy": {
            "anxiety": 0.25,
            "anger": 0.15
        },

        "relief": {
            "fear": -0.30,
            "anxiety": -0.20
        },

        "joy": {
            "sadness": -0.10
        }
    }

    @classmethod
    def calculate_effects(cls, emotions):
        effects = {}

        for source, targets in cls.RULES.items():

            if source not in emotions:
                continue

            source_intensity = emotions[source]["intensity"]

            for target, influence in targets.items():

                change = source_intensity * influence

                effects[target] = (
                    effects.get(target, 0) + change
                )

        return effects
