# Architecture Overview

## System Architecture

The AI Agent System is organized into 11 major subsystems:

```
┌──────────────────────────────────────────────────────┐
│                    CLI Interface                       │
│           (Rich panels, graphs, personas)              │
├──────────────────────────────────────────────────────┤
│               Executive Orchestrator                    │
│        (Intent classification, smart routing)           │
├──────────────────────────────────────────────────────┤
│               Model Orchestrator                        │
│  Discovery → Capability → Assignment → Fallback        │
│  (Auto-detect models, score capabilities, route)       │
├────────┬────────┬────────┬───────────────────────────┤
│Workflow│Browser │ Agent  │     Core Infrastructure    │
│Engine  │ Agent  │ Coord. │                            │
│        │        │        │ Events    Metrics  Safety   │
│Planner │Navigate│ Route  │ State     Logger   Retry    │
│Executor│Extract │ Specl. │ Executor  Prompts  Plugins  │
│Checkpt │Screensht│       │ TaskQueue Graph    Bench    │
├────────┴────────┴────────┴───────────────────────────┤
│                   Agent Layer                           │
│     Researcher │ Coder │ Analyst │ Critic               │
├────────┬────────┬────────┬────────┬──────────────────┤
│  Core  │Reason  │ Memory │ Models │  Provider Layer    │
│        │  -ing  │        │        │                    │
│Registry│ LLM    │ Store  │ Ollama │ Singleton Manager  │
│Session │ Reflect│ Context│ OpenAI │ Multi-model        │
│Valid.  │ Planner│ Advanc.│ Groq   │ Fallback chains    │
│Preproc │ Policy │ Vector │ Claude │                    │
│Knowldg │        │ Embed  │ HF     │                    │
│Persona │        │ Sync   │        │                    │
├────────┴────────┴────────┴────────┴──────────────────┤
│                    Tool Layer                          │
│         (Search, Summarize, Answer, Calculate)         │
└──────────────────────────────────────────────────────┘
```

## Key Design Patterns

1. **Registry Pattern** — Tools register themselves for dynamic discovery
2. **Strategy Pattern** — Reasoning policies and personas swap behavior
3. **Observer Pattern** — Event bus for decoupled communication
4. **State Machine** — Validated execution state transitions
5. **Provider Pattern** — Model and knowledge providers are interchangeable
6. **Plugin Architecture** — External tools load dynamically
7. **Circuit Breaker** — Fallback router disables failing models automatically
8. **Orchestrator Pattern** — Executive layer classifies intent and delegates

## Data Flow

```
User Query
    ↓
Executive Orchestrator (classify intent: direct / workflow / browse)
    ↓
Model Orchestrator (select optimal model for agent)
    ↓
┌─── Direct ──────────────────────────────────────────┐
│ Preprocessor (normalize, expand abbreviations)       │
│    ↓                                                 │
│ Session Context (conversation history)               │
│    ↓                                                 │
│ Planner (complexity analysis, decomposition)         │
│    ↓                                                 │
│ LLM Decision Engine (tool selection + confidence)    │
│    ↓                                                 │
│ Tool Registry (execute with timing, safety)          │
│    ↓                                                 │
│ Result Validator (quality, length, failure patterns)  │
│    ↓                                                 │
│ Reflection Engine (self-evaluate, retry if needed)   │
│    ↓                                                 │
│ Memory System (store across 4 tiers)                 │
│    ↓                                                 │
│ Event Bus (notify subscribers)                       │
│    ↓                                                 │
│ Response (Rich CLI panel)                            │
└──────────────────────────────────────────────────────┘

┌─── Workflow ────────────────────────────────────────┐
│ RecursivePlanner (decompose goal into steps)         │
│    ↓                                                 │
│ AutonomousExecutor (execute → reflect → re-plan)    │
│    ↓                                                 │
│ CheckpointManager (save state after each step)      │
│    ↓                                                 │
│ Result Synthesis (merge all step outputs)            │
└──────────────────────────────────────────────────────┘

┌─── Browse ──────────────────────────────────────────┐
│ BrowserAgent (navigate → extract → return)          │
└──────────────────────────────────────────────────────┘
```

## Model Orchestration Flow

```
Startup
    ↓
HardwareAnalyzer (detect GPU, VRAM, RAM, CPU)
    ↓
ModelDiscovery
  ├── scan_ollama() → local models
  ├── scan_lmstudio() → LM Studio models
  └── scan_cloud_providers() → env API keys
    ↓
CapabilityEngine (score each model on 7 dimensions)
    ↓
Auto-Assignment
  ├── Researcher → best reasoning model
  ├── Coder → best coding model
  ├── Critic → best reasoning model
  ├── Analyst → best analysis model
  └── Default → best overall model
    ↓
FallbackRouter (build ordered chains per capability)
    ↓
Runtime: get_model_for(agent) → optimal model key
```

## Package Structure

```
app/
├── main.py, agent.py, config.py, provider.py
├── core/                  (15 modules — registry, session, events, state, metrics...)
├── reasoning/             (4 modules — decisions, reflection, planning, policies)
├── memory/                (8 modules — store, embeddings, vector, retrieval, sync...)
├── agents/                (6 modules — 4 specialists, coordinator, protocols)
├── workflow/              (6 modules — planner, executor, checkpoint, engine, monitor)
├── browser/               (3 modules — agent, actions, models)
├── executive/             (2 modules — orchestrator, init)
├── model_orchestration/   (5 modules — discovery, capability, hardware, fallback, orchestrator)
├── models/                (8 modules — 5 providers, base, manager, data models)
├── tools/                 (4 modules — search, answer, summarize, calculate)
├── plugins/               (2 modules — loader, example)
├── streaming/             (1 module — token streaming)
└── observability/         (1 module — structured logging)
```
