import unittest

from emotion_analysis.emotion_parser import EmotionParser


class TestEmotionParser(unittest.TestCase):

    def setUp(self):
        self.parser = EmotionParser()

    def valid_analysis(self):
        return (
            '{"observed_facts":["Greeting"],'
            '"observed_emotions":[],"inferred_emotions":[],'
            '"unsupported_assumptions":[],"unknowns":[]}'
        )

    def test_parses_valid_analysis_and_response(self):
        raw = (
            "<EMOTION_ANALYSIS>"
            + self.valid_analysis()
            + "</EMOTION_ANALYSIS>\nHello Noor"
        )

        result = self.parser.parse(raw)

        self.assertTrue(result["ok"])
        self.assertEqual(result["response"], "Hello Noor")
        self.assertEqual(result["analysis"]["observed_facts"], ["Greeting"])

    def test_rejects_missing_start_marker(self):
        result = self.parser.parse("Hello Noor</EMOTION_ANALYSIS>")

        self.assertFalse(result["ok"])
        self.assertIn("Hello Noor", result["response"])

    def test_rejects_incomplete_block(self):
        raw = "<EMOTION_ANALYSIS>" + self.valid_analysis()

        result = self.parser.parse(raw)

        self.assertFalse(result["ok"])
        self.assertEqual(result["response"], "")

    def test_rejects_duplicate_analysis_blocks(self):
        raw = (
            "<EMOTION_ANALYSIS>" + self.valid_analysis()
            + "</EMOTION_ANALYSIS>"
            + "<EMOTION_ANALYSIS>" + self.valid_analysis()
            + "</EMOTION_ANALYSIS>"
            + "Hello Noor"
        )

        result = self.parser.parse(raw)

        self.assertFalse(result["ok"])

    def test_rejects_end_marker_before_start_marker(self):
        raw = (
            "</EMOTION_ANALYSIS>"
            "<EMOTION_ANALYSIS>" + self.valid_analysis()
            + "</EMOTION_ANALYSIS>Hello Noor"
        )

        result = self.parser.parse(raw)

        self.assertFalse(result["ok"])

    def test_rejects_invalid_json(self):
        raw = (
            "<EMOTION_ANALYSIS>{invalid json}</EMOTION_ANALYSIS>"
            "Hello Noor"
        )

        result = self.parser.parse(raw)

        self.assertFalse(result["ok"])
        self.assertEqual(result["response"], "Hello Noor")

    def test_rejects_empty_response(self):
        result = self.parser.parse("   ")

        self.assertFalse(result["ok"])


if __name__ == "__main__":
    unittest.main()
