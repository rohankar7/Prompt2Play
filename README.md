# Prompt2Play

**Prompt-to-playable-game AI generation pipeline built with Python, FastAPI, React, and local LLM inference.**

Prompt2Play turns a natural-language game description into a validated game specification, automatically repairs invalid or semantically incorrect generations, evaluates the result, checks runtime compatibility, caches successful generations, and launches the playable game.

> **Prompt → Generate → Validate → Repair → Evaluate → Cache → Play**

## Demo

![Prompt2Play Demo](assets/prompt2play-demo.gif)

Describe the game you want:

> "Make a hard asteroid game with a very fast player."

Prompt2Play generates the structured game configuration and launches the corresponding playable runtime.

### Current Runtime

* 🚀 Asteroid Dodge
* 🪙 Collect Coins

The backend schema also supports additional game types for experimentation.

---

## Architecture

```text
                        User Prompt
                             │
                             ▼
                    ┌─────────────────┐
                    │  Model Router   │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │   LLM Generate  │
                    │   Qwen2.5 3B    │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │ JSON / Schema   │
                    │   Validation    │
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │ Intent / Runtime│
                    │    Evaluation   │
                    └────────┬────────┘
                             │
                       Failed / Invalid
                             │
                             ▼
                    ┌─────────────────┐
                    │  LLM Repair     │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │ Valid GameSpec  │
                    └────────┬────────┘
                             │
                ┌────────────┴────────────┐
                ▼                         ▼
        ┌───────────────┐        ┌────────────────┐
        │ Cache Result  │        │ Runtime Check  │
        └───────────────┘        └───────┬────────┘
                                         │
                                         ▼
                                  ┌──────────────┐
                                  │ Playable Game│
                                  └──────────────┘
```

## Key Engineering Features

### Structured Game Generation

LLM output is constrained into a strict Pydantic `GameSpec` rather than directly executing arbitrary generated code.

### Validation & Repair

Invalid JSON, schema violations, and semantic intent failures are detected automatically.

The system can send failed generations through a repair pass before returning the final game.

### Intent Evaluation

Generated specifications are evaluated against the original prompt for requested features and game intent.

### Runtime Capability Checks

The system separates:

* **Schema-valid**
* **Semantically valid**
* **Runtime-supported**

This prevents the backend from claiming that every generated game can actually be played.

### Model Routing

A routing layer selects the model based on prompt complexity.

### Generation Cache

Validated generations are cached by prompt/model combination.

Repeated prompts can therefore bypass LLM generation entirely.

### Telemetry

Each generation records:

* Generation ID
* Model
* Generation latency
* Repair attempts
* Validation status
* Cache hit/miss
* Deterministic evaluation score
* Runtime compatibility

---

## Benchmark

Current local benchmark:

| Metric                     |       Result |
| -------------------------- | -----------: |
| Test prompts               |           10 |
| Validation success         |     **100%** |
| Runtime-supported          |      **80%** |
| Deterministic intent score | **9.5 / 10** |
| Repair rate                |      **20%** |
| Average repairs            |      **0.3** |
| Average generation latency |    **5.43s** |
| LLM judge                  |     Disabled |

The runtime-supported rate is lower than validation success because the benchmark intentionally includes game types that are currently represented in the schema but not implemented in the playable runtime.

---

## Tech Stack

**Backend**

* Python
* FastAPI
* Pydantic
* Ollama
* Qwen2.5 3B
* SQLite
* Custom validation/evaluation pipeline

**Frontend**

* React
* Vite
* TypeScript
* Three.js

**Game Runtime**

* Browser-based React game runtimes
* Procedural game configuration from generated specifications

---

## Project Structure

```text
Prompt2Play/
├── backend/
│   ├── services/
│   │   ├── game_generator.py
│   │   ├── evaluator.py
│   │   ├── router.py
│   │   ├── cache.py
│   │   ├── benchmark.py
│   │   └── telemetry.py
│   ├── game_schema.py
│   └── main.py
│
└── frontend/
    ├── src/
    │   ├── game/
    │   │   ├── AsteroidDodge.tsx
    │   │   └── CollectCoins.tsx
    │   └── App.tsx
    └── ...
```

## Running Locally

### Backend

```bash
cd backend

python -m venv .venv
```

Activate the environment and install dependencies:

```bash
pip install -r requirements.txt
```

Make sure Ollama is running with the required model:

```bash
ollama pull qwen2.5:3b
```

Start FastAPI:

```bash
uvicorn main:app --reload
```

Backend:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend:

```text
http://localhost:5173
```

---

## Current Status

**Working prototype.**

Implemented:

* Natural-language game generation
* Structured game schemas
* Pydantic validation
* LLM repair loop
* Semantic intent evaluation
* Runtime capability validation
* Model routing
* Generation caching
* Telemetry
* Benchmarking
* Playable Asteroid Dodge runtime
* Playable Collect Coins runtime
* React frontend

### Roadmap

* More playable game templates
* Browser game generation beyond fixed runtimes
* Procedural content generation
* Asset generation/retrieval
* Automated playability testing
* More advanced model routing
* Generation-cost optimization
* Larger benchmark suite

---

## Why Prompt2Play?

Prompt2Play explores a practical problem in generative game development:

**How do you turn unreliable LLM generations into structured, validated, playable game experiences?**

Instead of treating generation as a single LLM call, Prompt2Play treats it as a pipeline with **generation, validation, repair, evaluation, runtime constraints, caching, and telemetry**.