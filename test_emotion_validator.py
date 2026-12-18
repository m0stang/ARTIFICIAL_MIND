import unittest

from emotion_analysis.emotion_validator import EmotionValidator


class TestEmotionValidator(unittest.TestCase):

    def setUp(self):
        self.validator = EmotionValidator()

    def make_analysis(self):
        return {
            "observed_facts": [],
            "observed_emotions": [],
            "inferred_emotions": [],
            "unsupported_assumptions": [],
            "unknowns": [],
        }

    def test_normalizes_observed_emotions(self):
        data = self.make_analysis()
        data["observed_emotions"] = ["ANGER", "Sadness"]

        result = self.validator.validate(data)

        self.assertEqual(
            result["observed_emotions"],
            ["anger", "sadness"]
        )

    def test_rejects_unknown_observed_emotion(self):
        data = self.make_analysis()
        data["observed_emotions"] = ["disappointment"]

        result = self.validator.validate(data)

        self.assertEqual(
            len(result["rejected_observed_emotions"]), 1
        )

    def test_rejects_inference_already_observed(self):
        data = self.make_analysis()
        data["observed_emotions"] = ["anger"]
        data["inferred_emotions"] = [{
            "emotion": "ANGER",
            "confidence": 0.9,
            "intensity": 50,
            "evidence": "Explicitly stated."
        }]

        result = self.validator.validate(data)

        self.assertEqual(result["inferred_emotions"], [])
        self.assertEqual(len(result["rejected_inferences"]), 1)

    def test_rejects_duplicate_inferences(self):
        data = self.make_analysis()
        item = {
            "emotion": "sadness",
            "confidence": 0.7,
            "intensity": 50,
            "evidence": "Possible evidence."
        }
        data["inferred_emotions"] = [item, item.copy()]

        result = self.validator.validate(data)

        self.assertEqual(len(result["inferred_emotions"]), 1)
        self.assertEqual(len(result["rejected_inferences"]), 1)

    def test_rejects_unknown_inference(self):
        data = self.make_analysis()
        data["inferred_emotions"] = [{
            "emotion": "disappointment",
            "confidence": 0.8,
            "intensity": 50,
            "evidence": "Possible evidence."
        }]

        result = self.validator.validate(data)

        self.assertEqual(result["inferred_emotions"], [])
        self.assertEqual(len(result["rejected_inferences"]), 1)

    def test_rejects_invalid_confidence(self):
        data = self.make_analysis()
        data["inferred_emotions"] = [{
            "emotion": "sadness",
            "confidence": 80,
            "intensity": 50,
            "evidence": "Test evidence."
        }]

        with self.assertRaises(ValueError):
            self.validator.validate(data)

    def test_deduplication_of_observed_emotions(self):
        data = self.make_analysis()
        data["observed_emotions"] = [
            "anger", "ANGER", "sadness", "anger", "SADNESS"
        ]

        result = self.validator.validate(data)

        self.assertEqual(
            result["observed_emotions"],
            ["anger", "sadness"]
        )


    def test_rejects_non_dictionary_input(self):
        invalid_inputs = ["invalid", [], None, 123]

        for data in invalid_inputs:
            with self.subTest(data=data):
                with self.assertRaises(TypeError):
                    self.validator.validate(data)



    def test_rejects_empty_dictionary(self):
        with self.assertRaises(ValueError):
            self.validator.validate({})



    def test_rejects_missing_required_fields(self):
        data = self.make_analysis()
        del data["unknowns"]

        with self.assertRaises(ValueError):
            self.validator.validate(data)



    def test_rejects_extra_fields(self):
        data = self.make_analysis()
        data["extra_data"] = "unexpected"

        with self.assertRaises(ValueError):
            self.validator.validate(data)



    def test_rejects_none_in_list_fields(self):
        list_fields = [
            "observed_facts",
            "observed_emotions",
            "unsupported_assumptions",
            "unknowns",
        ]

        for field in list_fields:
            with self.subTest(field=field):
                data = self.make_analysis()
                data[field] = None

                with self.assertRaises(TypeError):
                    self.validator.validate(data)



    def test_rejects_invalid_observed_fact_types(self):
        invalid_values = [123, True, [], {}, None]

        for value in invalid_values:
            with self.subTest(value=value):
                data = self.make_analysis()
                data["observed_facts"] = [value]

                with self.assertRaises(ValueError):
                    self.validator.validate(data)



    def test_rejects_invalid_observed_emotion_types(self):
        for value in [123, True, [], {}, None]:
            with self.subTest(value=value):
                data = self.make_analysis()
                data["observed_emotions"] = [value]
                with self.assertRaises(ValueError):
                    self.validator.validate(data)


    def test_rejects_invalid_inferred_item_types(self):
        for value in [123, "sadness", None, []]:
            with self.subTest(value=value):
                data = self.make_analysis()
                data["inferred_emotions"] = [value]
                with self.assertRaises(ValueError):
                    self.validator.validate(data)


    def test_rejects_missing_inferred_fields(self):
        for field in ["emotion", "confidence", "intensity", "evidence"]:
            with self.subTest(field=field):
                data = self.make_analysis()
                item = {
                    "emotion": "sadness",
                    "confidence": 0.8,
                    "intensity": 50,
                    "evidence": "The person described sadness"
                }
                del item[field]
                data["inferred_emotions"] = [item]
                with self.assertRaises(ValueError):
                    self.validator.validate(data)


    def test_rejects_extra_inferred_fields(self):
        data = self.make_analysis()
        data["inferred_emotions"] = [{
            "emotion": "sadness",
            "confidence": 0.8,
            "intensity": 50,
            "evidence": "The person described sadness",
            "extra": "unexpected"
        }]
        with self.assertRaises(ValueError):
            self.validator.validate(data)


    def test_rejects_boolean_confidence(self):
        for value in [True, False]:
            with self.subTest(value=value):
                data = self.make_analysis()
                data["inferred_emotions"] = [{
                    "emotion": "sadness",
                    "confidence": value,
                    "intensity": 50,
                    "evidence": "The person described sadness"
                }]
                with self.assertRaises(ValueError):
                    self.validator.validate(data)


    def test_rejects_out_of_range_and_nonfinite_confidence(self):
        for value in [-0.1, 1.1, float("nan"), float("inf"), float("-inf")]:
            with self.subTest(value=value):
                data = self.make_analysis()
                data["inferred_emotions"] = [{
                    "emotion": "sadness",
                    "confidence": value,
                    "intensity": 50,
                    "evidence": "The person described sadness"
                }]
                with self.assertRaises(ValueError):
                    self.validator.validate(data)


    def test_rejects_invalid_intensity(self):
        for value in [-0.1, 100.1, float("nan"), float("inf"),
                      float("-inf"), True, False, "50", None]:
            with self.subTest(value=value):
                data = self.make_analysis()
                data["inferred_emotions"] = [{
                    "emotion": "sadness",
                    "confidence": 0.8,
                    "intensity": value,
                    "evidence": "Test evidence"
                }]
                with self.assertRaises(ValueError):
                    self.validator.validate(data)

    def test_rejects_empty_evidence(self):
        for evidence in ["", "   "]:
            with self.subTest(evidence=evidence):
                data = self.make_analysis()
                data["inferred_emotions"] = [{
                    "emotion": "sadness",
                    "confidence": 0.8,
                    "intensity": 50,
                    "evidence": evidence
                }]
                with self.assertRaises(ValueError):
                    self.validator.validate(data)


    def test_accepts_empty_emotion_lists(self):
        data = self.make_analysis()
        data["observed_emotions"] = []
        data["inferred_emotions"] = []

        result = self.validator.validate(data)

        self.assertEqual(result["observed_emotions"], [])
        self.assertEqual(result["inferred_emotions"], [])


    def test_deduplicates_facts_and_unknowns(self):
        data = self.make_analysis()
        data["observed_facts"] = [" Fact A ", "fact a", "Fact B"]
        data["unknowns"] = [" Unknown A ", "unknown a", "Unknown B"]

        result = self.validator.validate(data)

        self.assertEqual(result["observed_facts"], ["Fact A", "Fact B"])
        self.assertEqual(result["unknowns"], ["Unknown A", "Unknown B"])


    def test_rejects_unknown_emotion_labels_with_special_characters(self):
        data = self.make_analysis()
        data["observed_emotions"] = ["anger123", "!!!"]

        result = self.validator.validate(data)

        self.assertEqual(len(result["rejected_observed_emotions"]), 2)


    def test_rejects_non_list_inferred_emotions(self):
        for value in [None, {}, "sadness", 123]:
            with self.subTest(value=value):
                data = self.make_analysis()
                data["inferred_emotions"] = value

                with self.assertRaises(TypeError):
                    self.validator.validate(data)


    def test_rejects_invalid_inferred_emotion_names(self):
        for value in [123, "", "   ", None]:
            with self.subTest(value=value):
                data = self.make_analysis()
                data["inferred_emotions"] = [{
                    "emotion": value,
                    "confidence": 0.8,
                    "intensity": 50,
                    "evidence": "Some evidence"
                }]

                with self.assertRaises(ValueError):
                    self.validator.validate(data)


    def test_emotion_library_primary_category(self):
        from emotions.emotion_library import EmotionLibrary

        self.assertEqual(EmotionLibrary.category("joy"), "primary")


    def test_emotion_library_secondary_and_unknown_categories(self):
        from emotions.emotion_library import EmotionLibrary

        self.assertEqual(EmotionLibrary.category("longing"), "secondary")
        self.assertIsNone(EmotionLibrary.category("unknown_emotion"))


    def test_emotion_library_get_all(self):
        from emotions.emotion_library import EmotionLibrary

        result = EmotionLibrary.get_all()

        self.assertEqual(
            result,
            {
                "primary": sorted(EmotionLibrary.PRIMARY),
                "secondary": sorted(EmotionLibrary.SECONDARY)
            }
        )
        self.assertEqual(set(result["primary"]) | set(result["secondary"]),
                         EmotionLibrary.ALL)


if __name__ == "__main__":
    unittest.main()
