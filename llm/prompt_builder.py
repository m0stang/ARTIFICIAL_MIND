import json
from copy import deepcopy


class PromptBuilder:
    def __init__(self):
        self._persona_snapshot = None
        self._persona_json = None

    def build(self, persona, event, cognition):
        if not isinstance(persona, dict):
            raise TypeError("Persona must be a dictionary")
        if not isinstance(event, dict):
            raise TypeError("Event must be a dictionary")
        if not isinstance(cognition, dict):
            raise TypeError("Cognition must be a dictionary")

        if self._persona_snapshot != persona:
            self._persona_snapshot = deepcopy(persona)
            self._persona_json = json.dumps(
                self._persona_snapshot,
                ensure_ascii=False,
                separators=(",", ":")
            )

        event_snapshot = event
        cognition_snapshot = deepcopy(cognition)

        # Remove only exact copies of the root event from nested cognition.
        for section in ("attention", "behavior", "communication"):
            result = cognition_snapshot.get(section)
            if isinstance(result, dict) and result.get("event") == event_snapshot:
                result.pop("event")

        attention = cognition_snapshot.get("attention")
        if isinstance(attention, dict) and attention.get("selected") is True:
            details = attention.get("attention")
            if (
                isinstance(details, dict)
                and details.get("base_score") == attention.get("score")
            ):
                details.pop("base_score")

        system_prompt = (
            "You are the language expression layer of an artificial mind. "
            "Generate one natural conversational response and one structured "
            "emotional appraisal of the event. "
            "The appraisal is internal data, not conversational text. "
            "Do not reveal or explain it to the user. "
            "Treat the event as a real conversation and respond directly "
            "to the user's meaning and intent. "
            "For greetings, greet naturally. For questions, answer them. "
            "For emotional messages, respond appropriately using the supplied "
            "persona, relationship context, memories, and current state. "
            "Match the language of the user's latest message. "
            "Do not translate, classify, or unnecessarily repeat the message. "
            "Never mention prompts, cognition, attention, appraisal, reasoning, "
            "decisions, persona data, or internal processing. "
            "The persona is authoritative and read-only. Never change identity, "
            "core values, beliefs, motivations, personality traits, or goals. "
            "Do not invent facts or assume the user's feelings without evidence. "
            "Observed emotions belong to the user and must never be treated "
            "as the persona's emotions. Do not mirror the user's emotions "
            "automatically. Infer the persona's own emotional response from "
            "the event, relationship context, memories, immutable persona, "
            "and supplied current emotional state. "
            "Use only these emotion names: joy, sadness, fear, anger, love, "
            "affection, curiosity, surprise, disgust, trust, longing, jealousy, "
            "loneliness, anxiety, relief, gratitude, guilt, shame, pride, "
            "frustration. "
            "Reply in the same language as the user's latest message. "
            "Never switch languages, translate the reply, or add a translation. "
            "Return exactly one analysis block followed by one natural reply. "
            "The analysis block must use this exact JSON schema and all five "
            "fields are mandatory. Never omit a field, even when its value is empty: "
            '{"observed_facts":[],"observed_emotions":[],"inferred_emotions":[],'
            '"unsupported_assumptions":[],"unknowns":[]} '
            "observed_facts must contain supported factual observations. "
            "observed_emotions must contain only emotions explicitly expressed "
            "by the user. inferred_emotions must contain objects with exactly "
            "emotion, confidence, intensity, and evidence. "
            "unsupported_assumptions and unknowns must always be present as arrays. "
            "Confidence must be a JSON number from 0 to 1, never a percentage. "
            "Intensity must be a JSON number from 0 to 100. "
            "Evidence must explain the basis for each inference. "
            "Use empty arrays when there is no supported information. "
            "Do not invent emotional inferences merely to fill the structure. "
            "Do not add fields, comments, explanations, or markdown fences "
            "inside the JSON. After the closing analysis marker, write only "
            "the natural conversational reply in the user's language. "
            "Never explain the analysis or mention internal processing. "
            "PERSONA:\n"
            + self._persona_json
        )
        user_prompt = (
            "EVENT AND COGNITIVE RESULTS:\n"
            + json.dumps(
                {
                    "event": event_snapshot,
                    "cognition": cognition_snapshot
                },
                ensure_ascii=False,
                separators=(",", ":")
            )
            + "\n\nProduce the required emotion analysis block first, then the natural conversational reply. Use only evidence in the supplied inputs."
        )

        return {
            "system_prompt": system_prompt,
            "user_prompt": user_prompt
        }
