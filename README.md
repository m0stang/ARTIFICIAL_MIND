# ARTIFICIAL_MIND

An experimental human-like stimulus and persona architecture,
designed to run locally on Android using Termux.

## Overview

ARTIFICIAL_MIND is a modular Python project that explores:

- Persona and identity management
- Emotional state and mood simulation
- Stimulus processing
- Event-driven cognitive workflows
- Memory storage and retrieval
- Feedback-based learning
- Skill development
- Optional local LLM integration

## Design Principles

The architecture separates core persona identity from adaptive learning.

Learning may improve skills and adaptive strategies, but must not
modify core identity, values, beliefs, motivations, or personality
without explicit creator authorization.

## Environment

- Android with Termux
- Python 3.14+
- PyYAML
- Optional local llama.cpp server for LLM integration

## Installation

```bash
git clone https://github.com/m0stang/ARTIFICIAL_MIND.git
cd ARTIFICIAL_MIND

python -m venv venv
source venv/bin/activate

pip install -r requirements.txt
```

## Configuration

Review `config.yaml` before running the project.

Configure your local model separately if you want to enable
llama.cpp integration.

Model files and private runtime data are not included in this repository.

## Project Status

Experimental research and development project.
Not intended to be a production-ready autonomous AI system.

## License

No license has been selected yet.
