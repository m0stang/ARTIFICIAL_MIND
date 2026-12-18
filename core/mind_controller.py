import threading
from datetime import datetime

from core.state_manager import StateManager
from persona.loader import PersonaLoader
from persona.persona_state import PersonaState

from emotions.emotion_engine import EmotionEngine
from emotions.mood_engine import MoodEngine
from emotions.stimulus_engine import StimulusEngine

from cognition.perception import Perception
from cognition.attention import Attention
from cognition.reasoning import Reasoning
from cognition.knowledge_engine import KnowledgeEngine
from cognition.goal_engine import GoalEngine
from cognition.appraisal import Appraisal
from cognition.decision import Decision
from core.trigger_engine import TriggerEngine
from behavior.behavior_engine import BehaviorEngine
from behavior.response_selector import ResponseSelector
from behavior.communication import CommunicationEngine
from llm.prompt_builder import PromptBuilder
from emotion_analysis.emotion_parser import EmotionParser
from llm.model_loader import ModelLoader
from memory.memory_engine import MemoryEngine
from memory.feedback_engine import FeedbackEngine
from learning.learning_engine import LearningEngine
from learning.skill_development_engine import SkillDevelopmentEngine


class MindController:

    def __init__(self):
        self.state = StateManager()
        self.persona = PersonaState()

        self.emotions = EmotionEngine()
        self.mood = MoodEngine()
        self.stimulus = StimulusEngine()

        self.perception = Perception()
        self.attention = Attention()
        self.reasoning = Reasoning()
        self.appraisal = Appraisal()
        self.decision = Decision()
        self.behavior = BehaviorEngine()
        self.response_selector = ResponseSelector()
        self.communication = CommunicationEngine()
        self.prompt_builder = PromptBuilder()
        self.emotion_parser = EmotionParser()
        self.model_loader = ModelLoader()
        self.memory = MemoryEngine()
        self.knowledge = KnowledgeEngine()
        self.goals = GoalEngine(self.memory)
        self.feedback = FeedbackEngine()
        self.learning = LearningEngine(self.memory)
        self.skill_development = SkillDevelopmentEngine(self.memory)

        self.triggers = TriggerEngine()
        self.triggers.register(
            "mind_event", self._handle_mind_event,
            pass_event_id=True
        )

        self.running = False
        self._closed = False
        self.reconnection_active = False
        self.reconnection_last_updated_at = None
        self._mind_state_lock = threading.RLock()
        self._state_transaction_depth = 0


    def _handle_mind_event(self, payload, event_id=None):
        return self.process_event(**payload, event_id=event_id)

    def submit_trigger_event(self, **event_data):
        with self._mind_state_lock:
            if not self.running:
                raise RuntimeError("Mind is not running")

            if "event_id" in event_data:
                raise ValueError(
                    "event_id is reserved for TriggerEngine"
                )

            return self.triggers.submit_event(
                event_type="mind_event",
                payload=event_data,
                conversation_id="mind",
                priority=5
            )

    def process_trigger_queue(self):
        with self._mind_state_lock:
            if not self.running:
                raise RuntimeError("Mind is not running")

            return self.triggers.process_next()

    def _export_runtime_state(self):
        return {
            "version": 1,
            "emotions": self.emotions.export_state(),
            "mood": self.mood.export_state(),
            "stimulus": self.stimulus.export_state(),
            "reconnection_active": self.reconnection_active,
            "reconnection_last_updated_at": self.reconnection_last_updated_at
        }

    def _restore_runtime_snapshot(self, snapshot):
        if not isinstance(snapshot, dict):
            raise ValueError("Invalid mind snapshot")

        if snapshot.get("version") != 1:
            raise ValueError("Unsupported mind snapshot version")

        reconnection_active = snapshot.get("reconnection_active")
        if not isinstance(reconnection_active, bool):
            raise ValueError("Invalid reconnection_active state")

        recovery_timestamp = snapshot.get(
            "reconnection_last_updated_at"
        )
        if recovery_timestamp is not None:
            if not isinstance(recovery_timestamp, str):
                raise ValueError("Invalid reconnection timestamp")
            datetime.fromisoformat(recovery_timestamp)

        # Validate all components before changing the live state.
        from emotions.emotion_state import EmotionState
        from emotions.emotion_engine import EmotionEngine
        from emotions.mood_engine import MoodEngine
        from emotions.stimulus_engine import StimulusEngine

        staged_emotions = EmotionEngine()
        staged_mood = MoodEngine()
        staged_stimulus = StimulusEngine()

        staged_emotions.restore_state(snapshot.get("emotions"))
        staged_mood.restore_state(snapshot.get("mood"))
        staged_stimulus.restore_state(snapshot.get("stimulus"))

        self.emotions.restore_state(staged_emotions.export_state())
        self.mood.restore_state(staged_mood.export_state())
        self.stimulus.restore_state(staged_stimulus.export_state())
        self.reconnection_active = reconnection_active
        self.reconnection_last_updated_at = recovery_timestamp

    def _restore_runtime_state(self):
        stored = self.triggers.storage.load_mind_state()
        if stored is None:
            return False

        self._restore_runtime_snapshot(stored["snapshot"])
        return True

    def _persist_runtime_state(self, event_id=None, effect_id=None):
        snapshot = self._export_runtime_state()
        return self.triggers.storage.save_mind_state(
            snapshot,
            event_id=event_id,
            effect_id=effect_id
        )

    def start(self):
        with self._mind_state_lock:
            if self._closed:
                raise RuntimeError(
                    "MindController is closed; create a new instance"
                )

            if self.running:
                return

            try:
                loader = PersonaLoader()
                persona_data = loader.load()

                self.persona.load_data(persona_data)
                self.persona.lock()

                restored = self._restore_runtime_state()
                if not restored:
                    if not self._persist_runtime_state():
                        raise RuntimeError(
                            "Failed to initialize persistent mind state"
                        )

                self.state.update("persona", persona_data)
                self.state.update(
                    "emotions", self.emotions.get_emotions()
                )
                self.state.update("mood", self.mood.get_all())

                self.running = True

            except Exception:
                self.running = False
                self.memory.close()
                self._closed = True
                raise

            print("ARTIFICIAL MIND: ONLINE")
            print("PERSONA: LOADED")
            print("EMOTIONS: INITIALIZED")
            print("MOOD: INITIALIZED")
            print("COGNITION: INITIALIZED")
            print("STIMULUS: INITIALIZED")

    def reduce_emotions(self, reductions):
        with self._mind_state_lock:
            if not self.running:
                raise RuntimeError("Mind is not running")

            if self._state_transaction_depth > 0:
                return self._reduce_emotions_impl(reductions)

            self._restore_runtime_state()
            self._state_transaction_depth += 1

            try:
                result = self._reduce_emotions_impl(reductions)

                if not self._persist_runtime_state():
                    self._restore_runtime_state()
                    raise RuntimeError("Failed to persist emotion state")

                return result

            except Exception:
                self._restore_runtime_state()
                raise
            finally:
                self._state_transaction_depth -= 1

    def _reduce_emotions_impl(self, reductions):
        for emotion, amount in reductions.items():
            current = self.emotions.state.get(emotion)

            if current is None:
                continue

            new_intensity = max(
                0,
                current["intensity"] - amount
            )

            if new_intensity <= 0.1:
                self.emotions.remove(emotion)
            else:
                self.emotions.state.active_emotions[
                    emotion
                ]["intensity"] = round(new_intensity, 2)
                self.emotions.state.active_emotions[
                    emotion
                ]["last_updated"] = datetime.now().isoformat()

    def apply_reconnection(self, plan):
        with self._mind_state_lock:
            if not self.running:
                raise RuntimeError("Mind is not running")

            if self._state_transaction_depth > 0:
                return self._apply_reconnection_impl(plan)

            self._restore_runtime_state()
            self._state_transaction_depth += 1

            try:
                result = self._apply_reconnection_impl(plan)

                if not self._persist_runtime_state():
                    self._restore_runtime_state()
                    raise RuntimeError("Failed to persist reconnection state")

                return result

            except Exception:
                self._restore_runtime_state()
                raise
            finally:
                self._state_transaction_depth -= 1

    def _apply_reconnection_impl(self, plan):
        for emotion, intensity in plan["emotions"].items():
            self.emotions.trigger(
                emotion=emotion,
                intensity=intensity,
                trigger="creator_return",
                target="creator"
            )

        self.reduce_emotions(
            plan["immediate_reduction"]
        )

        remaining = any(
            (self.emotions.state.get(name) or {}).get("intensity", 0) > 0.1
            for name in ("longing", "loneliness", "anxiety", "fear")
        )
        self.reconnection_active = remaining
        self.reconnection_last_updated_at = (
            datetime.now().isoformat() if remaining else None
        )

        return self.process_emotions()

    def advance_reconnection(self):
        with self._mind_state_lock:
            if not self.running:
                raise RuntimeError("Mind is not running")

            if not self.reconnection_active:
                return None

            if self._state_transaction_depth > 0:
                return self._advance_reconnection_impl()

            self._restore_runtime_state()
            self._state_transaction_depth += 1

            try:
                result = self._advance_reconnection_impl()

                if not self._persist_runtime_state():
                    self._restore_runtime_state()
                    raise RuntimeError("Failed to persist reconnection state")

                return result

            except Exception:
                self._restore_runtime_state()
                raise
            finally:
                self._state_transaction_depth -= 1

    def _advance_reconnection_impl(self):
        if not self.reconnection_active:
            return None

        now = datetime.now()
        timestamp = self.reconnection_last_updated_at

        # Old v1 snapshots may not contain a recovery timestamp.
        if timestamp is None:
            self.reconnection_last_updated_at = now.isoformat()
            return None

        previous = datetime.fromisoformat(timestamp)
        elapsed = max(0.0, (now - previous).total_seconds())
        if elapsed <= 0:
            return None

        # Existing gradual reductions are the rates per five minutes.
        factor = elapsed / 300.0
        rates = {
            "longing": 5,
            "loneliness": 8,
            "anxiety": 10,
            "fear": 6
        }
        reductions = {
            emotion: amount * factor
            for emotion, amount in rates.items()
        }

        self.reconnection_last_updated_at = now.isoformat()
        self.reduce_emotions(reductions)
        self.process_emotions()

        remaining = any(
            (self.emotions.state.get(name) or {}).get("intensity", 0) > 0.1
            for name in rates
        )
        if not remaining:
            self.reconnection_active = False
            self.reconnection_last_updated_at = None

        return True

    def process_event(
        self, source, content, priority=50, relevance=50,
        relationship_impact=0, value_alignment=0, expected=True,
        controllability=50, facts=None, assumptions=None, options=None,
        stimulus_category=None, stimulus_type=None,
        stimulus_intensity=50, target=None, rules=None,
        event_id=None
    ):
        with self._mind_state_lock:
            # Reconcile memory with the last committed snapshot before
            # attempting this event. This also discards partial in-memory
            # mutations left by a failed attempt.
            self._restore_runtime_state()

            if event_id is not None and self.triggers.storage.mind_effect_exists(
                event_id, "process_event"
            ):
                return {
                    "event_id": event_id,
                    "duplicate": True,
                    "state_restored": True
                }

            self._state_transaction_depth += 1
            try:
                result = self._process_event_impl(
                    source=source,
                    content=content,
                    priority=priority,
                    relevance=relevance,
                    relationship_impact=relationship_impact,
                    value_alignment=value_alignment,
                    expected=expected,
                    controllability=controllability,
                    facts=facts,
                    assumptions=assumptions,
                    options=options,
                    stimulus_category=stimulus_category,
                    stimulus_type=stimulus_type,
                    stimulus_intensity=stimulus_intensity,
                    target=target,
                    rules=rules,
                    event_id=event_id
                )

                saved = self._persist_runtime_state(
                    event_id=event_id,
                    effect_id="process_event" if event_id is not None else None
                )

                if not saved:
                    self._restore_runtime_state()
                    return {
                        "event_id": event_id,
                        "duplicate": True,
                        "state_restored": True
                    }

                return result

            except Exception:
                self._restore_runtime_state()
                raise
            finally:
                self._state_transaction_depth -= 1

    def _process_event_impl(
        self, source, content, priority=50, relevance=50,
        relationship_impact=0, value_alignment=0, expected=True,
        controllability=50, facts=None, assumptions=None, options=None,
        stimulus_category=None, stimulus_type=None,
        stimulus_intensity=50, target=None, rules=None,
        event_id=None
    ):
        if not self.running:
            raise RuntimeError("Mind is not running")

        event = self.perception.perceive(source, content)

        reconnection_result = None

        if isinstance(source, str) and source.lower() == "creator":
            reconnection_result = self.stimulus.register_creator_contact()

        if reconnection_result is not None:
            self.apply_reconnection(reconnection_result)

        appraisal_result = self.appraisal.evaluate(
            event=event,
            relevance=relevance,
            relationship_impact=relationship_impact,
            value_alignment=value_alignment,
            expected=expected,
            controllability=controllability
        )

        attention_result = self.attention.evaluate(
            event=event,
            priority=priority,
            significance=max(0, appraisal_result["significance"])
        )

        stimulus_result = None

        if stimulus_category is not None or stimulus_type is not None:
            if stimulus_category is None or stimulus_type is None:
                raise ValueError(
                    "Both stimulus_category and stimulus_type are required"
                )

            stimulus_result = self.stimulus.classify(
                stimulus_category,
                stimulus_type,
                stimulus_intensity,
                target
            )

            self.emotions.trigger(
                emotion=stimulus_result["emotion"],
                intensity=stimulus_result["intensity"],
                trigger=stimulus_type,
                target=target
            )

            self.process_emotions()

        if facts is None:
            facts = [f"Source: {source}", f"Content: {content}"]

        if assumptions is None:
            assumptions = []

        reasoning_result = None
        knowledge_result = None
        decision_result = None

        if attention_result["selected"]:
            reasoning_result = self.reasoning.analyze(
                facts=facts,
                assumptions=assumptions
            )
            knowledge_result = self.knowledge.analyze(
                facts=facts,
                assumptions=assumptions,
                rules=rules
            )

            if options is not None:
                decision_result = self.decision.evaluate_options(options)

        behavior_result = self.behavior.evaluate(
            event=event,
            attention=attention_result,
            appraisal=appraisal_result,
            emotions=self.emotions.get_emotions(),
            mood=self.mood.get_all(),
            decision=decision_result
        )

        baseline_behavior = behavior_result.get("behavior")

        learning_result = self.learning.recommend_behavior(
            event=event,
            baseline_behavior=baseline_behavior,
            event_id=event_id
        )

        if learning_result["learning_applied"]:
            behavior_result["behavior"] = (
                learning_result["recommended_behavior"]
            )

        behavior_result["learning"] = learning_result

        response_result = self.response_selector.select(
            behavior_result
        )
        similar_memories = self.memory.recall_similar_communications(
            event,
            limit=5
        )

        communication_result = self.communication.communicate(
            response_result,
            emotions=self.emotions.get_emotions(),
            mood=self.mood.get_all(),
            appraisal=appraisal_result,
            similar_memories=similar_memories
        )

        communication_memory_id = self.memory.remember_communication(
            communication_result,
            importance=appraisal_result.get("significance", 60),
            event_id=event_id
        )

        language_prompt = None
        generated_response = {
            "ok": False,
            "text": None,
            "skipped": True,
            "reason": "attention_not_selected"
        }

        if attention_result["selected"]:
            language_prompt = self.prompt_builder.build(
                persona=self.persona.get_all(),
                event=event,
                cognition={
                    "attention": attention_result,
                    "appraisal": appraisal_result,
                    "reasoning": reasoning_result,
                    "knowledge": knowledge_result,
                    "decision": decision_result,
                    "behavior": behavior_result,
                    "response": response_result,
                    "communication": communication_result,
                    "emotions": self.emotions.get_emotions(),
                    "mood": self.mood.get_all()
                }
            )

            prompt_text = (
                "<|im_start|>system\n" + language_prompt["system_prompt"] +
                "<|im_end|>\n<|im_start|>user\n" + language_prompt["user_prompt"] +
                "<|im_end|>\n<|im_start|>assistant\n"
            )
            with open("data/artificial_mind_prompt.txt", "w", encoding="utf-8") as f:
                f.write(prompt_text)
            print("REAL PROMPT SAVED:", len(prompt_text), "characters")

            try:
                generated_response = self.model_loader.generate(language_prompt)
            except Exception as exc:
                generated_response = {
                    "ok": False,
                    "text": None,
                    "error": str(exc)
                }

        # Parse the structured appraisal from the same model response.
        if isinstance(generated_response, dict):
            raw_text = generated_response.get("text")
            if isinstance(raw_text, str) and raw_text.strip():
                generated_response["raw_model_text"] = raw_text
                parsed = self.emotion_parser.parse(raw_text)

                generated_response["emotion_analysis_status"] = parsed["ok"]
                generated_response["emotion_analysis_error"] = parsed["error"]
                generated_response["emotion_analysis"] = parsed["analysis"]
                generated_response["text"] = parsed["response"]

                accepted_inferences = []
                if parsed["ok"]:
                    for item in parsed["analysis"]["inferred_emotions"]:
                        if item["confidence"] < 0.60:
                            continue
                        if item["intensity"] <= 0:
                            continue

                        self.emotions.trigger(
                            emotion=item["emotion"],
                            intensity=item["intensity"],
                            trigger="semantic_event_appraisal",
                            target=source
                        )
                        accepted_inferences.append(item["emotion"])

                generated_response["applied_inferred_emotions"] = (
                    accepted_inferences
                )

                if accepted_inferences:
                    # Explicit stimulus events already processed emotion
                    # dynamics earlier in this event. Do not process them twice.
                    if stimulus_result is None:
                        self.emotions.update()
                        self.emotions.apply_interactions()

                    self.mood.process_emotions(self.emotions.get_emotions())

        self.state.update("emotions", self.emotions.get_emotions())
        self.state.update("mood", self.mood.get_all())
        self.state.update("behavior", behavior_result)

        if not attention_result["selected"]:
            cognition_data = {
                "last_event": event,
                "attention": attention_result,
                "appraisal": appraisal_result,
                "reasoning": None,
                "knowledge": None,
                "decision": None,
                "behavior": behavior_result,
                "response": response_result,
                "communication": communication_result,
                "language_prompt": language_prompt,
                "generated_response": generated_response,
                "communication_memory_id": communication_memory_id,
                "stimulus": stimulus_result,
                "reconnection": reconnection_result
            }

            self.state.update("cognition", cognition_data)
            return cognition_data

        cognition_data = {
            "last_event": event,
            "attention": attention_result,
            "appraisal": appraisal_result,
            "reasoning": reasoning_result,
            "knowledge": knowledge_result,
            "decision": decision_result,
            "behavior": behavior_result,
            "response": response_result,
            "communication": communication_result,
              "language_prompt": language_prompt,
              "generated_response": generated_response,
                "communication_memory_id": communication_memory_id,
            "stimulus": stimulus_result,
            "reconnection": reconnection_result
        }

        self.state.update("cognition", cognition_data)
        return cognition_data

    def update_absence(self, now=None):
        with self._mind_state_lock:
            if not self.running:
                raise RuntimeError("Mind is not running")

            self._restore_runtime_state()

            self._state_transaction_depth += 1
            try:
                result = self._update_absence_impl(now=now)

                if not self._persist_runtime_state():
                    self._restore_runtime_state()
                    raise RuntimeError(
                        "Failed to persist absence state"
                    )

                return result

            except Exception:
                self._restore_runtime_state()
                raise
            finally:
                self._state_transaction_depth -= 1

    def _update_absence_impl(self, now=None):
        if not self.running:
            raise RuntimeError("Mind is not running")

        stimuli = self.stimulus.evaluate_absence(now)
        if stimuli and self.reconnection_active:
            self.reconnection_active = False
            self.reconnection_last_updated_at = None

        activated = {}

        for stimulus in stimuli:
            emotion = stimulus["emotion"]
            intensity = stimulus["intensity"]

            current = self.emotions.state.get(emotion)

            if current and current["intensity"] >= intensity:
                continue

            self.emotions.trigger(
                emotion=emotion,
                intensity=intensity,
                trigger="creator_absence",
                target="creator",
                decay_rate=0.0
            )

            activated[emotion] = intensity

        if activated:
            self.process_emotions()

        self.state.update(
            "cognition",
            {
                "absence": {
                    "stimuli": stimuli,
                    "activated": activated
                }
            }
        )

        return {
            "stimuli": stimuli,
            "activated": activated,
            "emotions": self.emotions.get_emotions(),
            "mood": self.mood.get_all()
        }

    def process_emotions(self):
        with self._mind_state_lock:
            if self._state_transaction_depth > 0:
                return self._process_emotions_impl()

            self._restore_runtime_state()
            self._state_transaction_depth += 1

            try:
                result = self._process_emotions_impl()

                if not self._persist_runtime_state():
                    self._restore_runtime_state()
                    raise RuntimeError(
                        "Failed to persist emotion state"
                    )

                return result

            except Exception:
                self._restore_runtime_state()
                raise

            finally:
                self._state_transaction_depth -= 1

    def _process_emotions_impl(self):
        if not self.running:
            raise RuntimeError("Mind is not running")

        self.emotions.update()
        interaction_effects = self.emotions.apply_interactions()
        current_emotions = self.emotions.get_emotions()

        self.mood.process_emotions(current_emotions)

        self.state.update("emotions", current_emotions)
        self.state.update("mood", self.mood.get_all())

        return {
            "emotions": current_emotions,
            "mood": self.mood.get_all(),
            "interaction_effects": interaction_effects
        }

    def evaluate_feedback(
        self,
        self_satisfaction=None,
        decision_quality=None,
        other_satisfaction=None,
        self_confidence=0,
        decision_confidence=0,
        other_confidence=0,
        evidence_reliability=0,
        reasons=None,
        decision_reasons=None,
        evidence=None,
        source="unknown",
        context=None,
        importance=70,
        feedback_id=None
    ):
        with self._mind_state_lock:
            if not self.running:
                raise RuntimeError("Mind is not running")

            return self._evaluate_feedback_impl(
                self_satisfaction=self_satisfaction,
                decision_quality=decision_quality,
                other_satisfaction=other_satisfaction,
                self_confidence=self_confidence,
                decision_confidence=decision_confidence,
                other_confidence=other_confidence,
                evidence_reliability=evidence_reliability,
                reasons=reasons,
                decision_reasons=decision_reasons,
                evidence=evidence,
                source=source,
                context=context,
                importance=importance,
                feedback_id=feedback_id
            )

    def _evaluate_feedback_impl(
        self,
        self_satisfaction=None,
        decision_quality=None,
        other_satisfaction=None,
        self_confidence=0,
        decision_confidence=0,
        other_confidence=0,
        evidence_reliability=0,
        reasons=None,
        decision_reasons=None,
        evidence=None,
        source="unknown",
        context=None,
        importance=70,
        feedback_id=None
    ):
        if not self.running:
            raise RuntimeError("Mind is not running")

        if feedback_id is not None:
            if not isinstance(feedback_id, str) or not feedback_id.strip():
                raise ValueError("Invalid feedback ID")

        if context is None:
            feedback_context = {}
        elif isinstance(context, dict):
            feedback_context = dict(context)
        else:
            raise TypeError("Feedback context must be a dictionary")

        cognition = self.state.get_all().get("cognition", {})
        if isinstance(cognition, dict):
            event = cognition.get("last_event")
            if event is not None:
                feedback_context.setdefault("event", event)

            communication_memory_id = cognition.get(
                "communication_memory_id"
            )
            if communication_memory_id is not None:
                feedback_context["communication_memory_id"] = (
                    communication_memory_id
                )

        result = self.feedback.evaluate(
            self_satisfaction=self_satisfaction,
            decision_quality=decision_quality,
            other_satisfaction=other_satisfaction,
            self_confidence=self_confidence,
            decision_confidence=decision_confidence,
            other_confidence=other_confidence,
            evidence_reliability=evidence_reliability,
            reasons=reasons,
            decision_reasons=decision_reasons,
            evidence=evidence,
            source=source
        )

        memory_id = self.memory.remember_feedback(
            result,
            context=feedback_context,
            importance=importance,
            feedback_id=feedback_id
        )

        feedback_record = self.memory.recall_by_id(memory_id)
        skill_results = {}

        if feedback_record is not None:
            for skill_name in ("communication", "decision_making"):
                skill_results[skill_name] = (
                    self.skill_development.develop_from_feedback(
                        skill_name,
                        feedback_record
                    )
                )

        return {
            "feedback_id": memory_id,
            "feedback": result,
            "context": feedback_context,
            "skill_development": skill_results
        }

    def get_trigger_statistics(self):
        return self.triggers.get_event_statistics()

    def get_failed_triggers(self, limit=100):
        return self.triggers.get_failed_events(limit)

    def retry_failed_trigger(self, event_id):
        with self._mind_state_lock:
            if not self.running:
                raise RuntimeError("Mind is not running")
            return self.triggers.retry_failed_event(event_id)

    def stop(self):
        with self._mind_state_lock:
            if self._closed:
                return

            was_running = self.running
            self.running = False

            self.memory.close()
            self._closed = True

            if was_running:
                print("ARTIFICIAL MIND: OFFLINE")

    def update_state(self, section, data):
        with self._mind_state_lock:
            if not self.running:
                raise RuntimeError("Mind is not running")

            if self._state_transaction_depth > 0:
                self.state.update(section, data)
                return

            self._restore_runtime_state()
            self._state_transaction_depth += 1

            try:
                self.state.update(section, data)

                if not self._persist_runtime_state():
                    self._restore_runtime_state()
                    raise RuntimeError("Failed to persist mind state")

            except Exception:
                self._restore_runtime_state()
                raise

            finally:
                self._state_transaction_depth -= 1

    def get_state(self):
        with self._mind_state_lock:
            return self.state.get_all()
