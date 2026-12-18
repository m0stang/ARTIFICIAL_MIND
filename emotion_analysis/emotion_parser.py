import json
import re

from emotion_analysis.emotion_validator import EmotionValidator


class EmotionParser:
    MARKER_START = "<EMOTION_ANALYSIS>"
    MARKER_END = "</EMOTION_ANALYSIS>"

    def __init__(self):
        self.validator = EmotionValidator()

    def _result(self, ok, analysis, response, error):
        return {
            "ok": ok,
            "analysis": analysis,
            "response": response.strip(),
            "error": error,
        }

    def parse(self, response):
        if not isinstance(response, str) or not response.strip():
            return self._result(
                False, None, "", "Empty model response"
            )

        start_count = response.count(self.MARKER_START)
        end_count = response.count(self.MARKER_END)

        if start_count != 1 or end_count != 1:
            if start_count == 0:
                safe_response = response.replace(
                    self.MARKER_END, ""
                ).strip()
            elif end_count == 0:
                safe_response = response.split(
                    self.MARKER_START, 1
                )[0].strip()
            else:
                last_end = response.rfind(self.MARKER_END)
                safe_response = response[
                    last_end + len(self.MARKER_END):
                ].strip()

            return self._result(
                False, None, safe_response,
                "Expected exactly one emotion analysis block"
            )

        start = response.find(self.MARKER_START)
        end = response.find(self.MARKER_END)

        if start < 0:
            safe_response = response.replace(
                self.MARKER_END, ""
            ).strip()

            return self._result(
                False, None, safe_response,
                "Emotion analysis block not found"
            )

        if end < 0 or end <= start:
            safe_response = response[:start].strip()

            return self._result(
                False, None, safe_response,
                "Emotion analysis block is incomplete"
            )

        raw = response[
            start + len(self.MARKER_START):end
        ].strip()

        safe_response = response[
            end + len(self.MARKER_END):
        ].strip()

        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

        try:
            data = json.loads(raw)
            analysis = self.validator.validate(data)
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            return self._result(
                False, None, safe_response, str(exc)
            )

        return self._result(
            True, analysis, safe_response, None
        )
