# ARTIFICIAL_MIND
## Human-like Stimulus Architecture

An experimental modular artificial-mind architecture designed to run locally on Android through Termux.

مشروع تجريبي لبناء بنية عقل اصطناعي معيارية تعمل محلياً، تجمع بين معالجة المحفزات والإدراك والذاكرة والانفعالات والسلوك والتواصل.

---

## 1. Project Goals

- Build a modular artificial-mind architecture.
- Process external and internal stimuli.
- Maintain persistent memory and runtime state.
- Model emotional states and mood dynamics.
- Preserve core persona identity during adaptive learning.
- Support local LLM inference through llama.cpp.
- Run on Android devices using Termux.

The project is experimental and does not claim to reproduce human consciousness.

## 2. Architecture Overview

| Component | Responsibility |
|---|---|
| MindController | Coordinates the processing pipeline |
| Stimulus | Receives and processes incoming events |
| Attention | Selects relevant events |
| Cognition | Coordinates cognitive processing |
| Reasoning | Supports reasoning operations |
| Emotion | Manages emotional states and dynamics |
| Mood | Maintains the overall mood state |
| Memory | Stores and retrieves persistent information |
| Behavior | Handles behavioral processing |
| Communication | Generates conversational responses |
| Learning | Supports adaptive development |
| LLM | Connects to a local language model |

## 3. Project Structure

```text
ARTIFICIAL_MIND/
├── core/
│   └── mind_controller.py
├── emotion_analysis/
│   ├── emotion_parser.py
│   └── emotion_validator.py
├── llm/
│   ├── model_loader.py
│   └── prompt_builder.py
├── persona/
│   └── data/
├── memory/
├── cognition/
├── behavior/
├── learning/
├── database/
├── data/
├── backups/
├── main.py
├── chat.py
├── requirements.txt
├── test_emotion_parser.py
├── test_emotion_validator.py
└── test_mood_engine.py
```

---

## 4. Core Controller — MindController

`core/mind_controller.py` is the central coordinator of the artificial-mind architecture.

Its responsibilities include:
- Initializing and coordinating system components.
- Receiving and processing incoming events.
- Coordinating attention and cognitive processing.
- Connecting emotional appraisal with the emotion system.
- Coordinating memory, mood, behavior, and communication.
- Managing the flow between model output and internal processing.

The controller coordinates components rather than replacing their individual responsibilities.

## 5. Local Language Model Integration

The `llm/` directory contains the local language-model integration layer.

### `llm/model_loader.py`
- Handles interaction with the configured language-model backend.
- Provides the model-generation interface used by the controller.
- Supports local inference through a llama.cpp server.
- Keeps model execution separate from the cognitive and emotional components.

### `llm/prompt_builder.py`
- Builds the prompt supplied to the language model.
- Combines relevant persona and system instructions with event context.
- Includes response and emotional-appraisal instructions.
- Supports responding in the language used by the latest user message.

### Current Model Configuration

The model used during current development is:

`Llama-3.1-8B-Instruct-Uncensored-Complete.Q4_K_M.gguf`

The local llama.cpp server is configured to use `127.0.0.1:8080`. The model file is stored separately and is not included in this repository.

## 6. Processing Flow

1. An event enters the system.
2. The controller coordinates event handling and attention selection.
3. Relevant context is prepared for cognitive processing.
4. The prompt builder prepares the model input.
5. The local language model generates its output.
6. The controller processes the response and any available emotional appraisal.
7. Relevant internal states and persistent data are updated.

This is an experimental architecture. The exact processing path depends on the active components and event type.

---

## 7. Persona Architecture — Noor

The project uses a defined artificial persona named Noor (نور). The persona configuration is stored under `persona/data/`.

The persona architecture separates core identity from adaptive development.

### Core Identity Protection

The following constraints are part of the persona design:

- `personality_can_evolve: false`
- `beliefs_can_change: false`
- `motivations_can_evolve: false`
- `preserves_core_identity: true`
- `changes_require_creator_permission: true`
- `memories_cannot_modify_core_personality: true`

Learning may support improved experiences, skills, and adaptive strategies without independently rewriting core identity, values, beliefs, motivations, or personality traits.

## 8. Emotion Architecture

The emotion subsystem models emotional responses and their evolution over time.

Its main concepts include:

- **EmotionEngine:** Coordinates emotional processing.
- **EmotionState:** Represents an individual emotional state and its intensity.
- **EmotionDynamics:** Handles time-dependent emotional changes and decay.
- **EmotionInteractions:** Supports interactions between emotional states.
- **EmotionLibrary:** Defines the available emotion categories and their properties.

Emotional activation can be associated with processed events and their contextual meaning.

### Emotion Dynamics

The system uses time-dependent decay for emotional intensity. The implemented decay calculation uses an exponential factor based on elapsed time and the configured decay rate.

## 9. Mood Architecture

The mood subsystem maintains a broader mood state influenced by emotional activity and other system inputs.

Mood processing is distinct from individual emotion states. It provides a mechanism for representing changes in the overall affective condition over time.

## 10. Single-Pass Semantic Emotional Appraisal

The current design uses the same language-model generation to produce both the conversational response and a structured emotional appraisal.

The system does not require a separate LLM call solely to analyze emotions. This avoids adding another model-inference request to the response pipeline.

The model output contains an `<EMOTION_ANALYSIS>` section with structured JSON fields:

- `observed_facts`
- `observed_emotions`
- `inferred_emotions`
- `unsupported_assumptions`
- `unknowns`

`observed_emotions` describes emotions expressed by the user. `inferred_emotions` describes Noor emotional responses inferred from the event and relevant context.

Each inferred emotion can include:

- `emotion`
- `confidence`
- `intensity`
- `evidence`

The appraisal is parsed and validated before being applied to the emotion system.

### Acceptance Rules

The current controller applies inferred emotional triggers when:

- Confidence is at least `0.60`.
- Intensity is greater than `0`.

The semantic appraisal is processed after the current response has been generated. Its effects therefore influence subsequent internal states and processing, not the response that has already been generated.

## 11. Emotion Analysis Components

### `emotion_analysis/emotion_parser.py`

Extracts the structured emotional appraisal from the model output and separates it from the conversational response.

### `emotion_analysis/emotion_validator.py`

Validates the structure and values of emotional appraisal data before the controller uses it.

These components help prevent malformed or unsupported appraisal data from being treated as valid emotional input.

---

## 12. Memory and Persistence

The architecture uses persistent storage to retain information and system state across sessions.

Storage areas include:

- `data/` — runtime data, prompts, measurements, and memory-related files.
- `database/` — SQLite databases used by system components.
- `persona/data/` — persona identity, values, traits, motivations, and related configuration.
- `backups/` — selected local backup snapshots of project files.

SQLite is used for persistent structured storage. Database files are runtime data and may contain development or test records.

## 13. Cognition, Behavior, and Learning

### Cognition

Coordinates cognitive processing and supports the handling of relevant events and context.

### Behavior

Provides the behavioral processing layer that participates in the system response pipeline.

### Communication

Connects internal processing with conversational output.

### Learning

Provides a place for adaptive development. Learning is constrained by the persona identity-protection rules described above.

The exact capabilities depend on the modules currently implemented and enabled in the project configuration.

## 14. Runtime and Configuration

The project is developed for Android devices using Termux and Python.

Main runtime technologies include:

- Python 3.14.x
- PyYAML
- SQLite
- llama.cpp server for optional local LLM inference

The project configuration is maintained separately from the model weights. The local model must be downloaded and configured by the user.

## 15. Installation

Clone the repository and enter the project directory:

```bash
git clone https://github.com/m0stang/ARTIFICIAL_MIND.git
cd ARTIFICIAL_MIND
```

Create and activate a virtual environment:

```bash
python -m venv venv
source venv/bin/activate
```

Install Python dependencies:

```bash
pip install -r requirements.txt
```

Review `config.yaml` and configure the local model server if LLM integration is required.

## 16. Running the Project

The project entry points are `main.py` and `chat.py`. Review their configuration and dependencies before running them.

For local model inference, start the configured llama.cpp server separately and ensure that its address matches the project configuration.

## 17. Tests and Verification

The following focused test results were recorded during development:

| Test area | Recorded result |
|---|---:|
| Emotion parser | 7 passed |
| Emotion validator | 29 passed |
| Parser and validator combined | 36 passed |
| Mood engine | 2 passed |

These are focused component test results. They do not establish that every subsystem or the complete architecture has passed end-to-end integration testing.

## 18. Current Limitations

- This is an experimental research and development project.
- The architecture does not claim to implement human consciousness.
- Local LLM response speed depends on the device, model, and inference configuration.
- Emotional appraisal depends on model-generated structured output and subsequent validation.
- The appraisal generated alongside a response affects subsequent state processing, not the already-generated response.
- Not every component has been verified through complete end-to-end integration tests.
- Model weights are not included in the repository.

## 19. Development Status

ARTIFICIAL_MIND is under active development. Architecture, internal interfaces, persistence behavior, and component capabilities may change as development continues.

Contributions, code review, and technical feedback are welcome.

## 20. License

No license has been selected yet. All rights remain with the project owner until a license is added.
