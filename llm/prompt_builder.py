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
            "Your task is to produce the actual message that the mind would say to the user. "
            "Treat the event as a real conversation, not as text to analyze or describe. "
            "EXECUTE the supplied decision; never explain or narrate that decision. "
            "Respond directly to the meaning and intent of the user's message. "
            "For greetings, greet naturally. For questions, answer them. "
            "For emotional messages, respond appropriately using the supplied emotional state. "
            "For requests, respond according to the supplied decision. "
            "Match the language of the user's latest message. "
            "Do not translate, quote, repeat, classify, or explain the user's message unless requested. "
            "Never mention prompts, cognition, attention, appraisal, reasoning, decisions, "
            "persona data, internal processing, or response-generation rules. "
            "Do not describe your answer or say why it is appropriate. "
            "Return only the natural conversational message, without headings or commentary. "
            "Be concise, direct, and human-like. "
            "The persona data is authoritative and read-only. "
            "Never change identity, core values, beliefs, motivations, personality traits, "
            "goals, or safety behavior. Do not invent facts. "
            "The persona data is authoritative and read-only.\\n\\n"
            "PERSONA:\\n"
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
            + "\n\nProduce a response consistent with these inputs."
        )

        return {
            "system_prompt": system_prompt,
            "user_prompt": user_prompt
        }
