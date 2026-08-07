# Architecture Overview

## System Architecture

The AI Agent System is organized into 14 major subsystems:

```
┌──────────────────────────────────────────────────────┐
│              🎙️ Voice Agent (Commander)                 │
│    Whisper STT → Intent Parser → Commander → TTS      │
│    (40+ voice commands, routes to ALL subsystems)     │
├──────────────────────────────────────────────────────┤
│      Desktop UI (CustomTkinter)  │  CLI (Rich)        │
│    Chat, VoiceBtn, CogPanel      │  Panels, Graphs    │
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
├────────┴────────┴────────┴────────────────────────────┤
│             Cognitive Optimization (Phase 6)                │
│  MemoryEvolution │ FailureAnalyzer │ StrategyOptimizer      │
│  KnowledgeGraph  │ ReflectionAnalytics │ AutonomousReflector│
│                  MetaLearningAgent (Supervisor)              │
├──────────────────────────────────────────────────────┤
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

┌─── Cognitive Feedback Loop ───────────────────────────┐
│ MetaLearningAgent (supervises all subsystems)         │
│   └─→ MemoryEvolution (decay, reinforce, anchor)      │
│   └─→ FailureAnalyzer (patterns, recovery)            │
│   └─→ StrategyOptimizer (tool×persona×policy)        │
│   └─→ KnowledgeGraph (concepts, relationships)       │
│   └─→ ReflectionAnalytics (quality trends)           │
│   └─→ AutonomousReflector (self-review)              │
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
├── core/                  (14 modules — registry, session, events, state, metrics...)
├── reasoning/             (4 modules — decisions, reflection, planning, policies)
├── memory/                (10 modules — store, embeddings, vector, retrieval, sync...)
├── agents/                (7 modules — 4 specialists, coordinator, protocols, base)
├── workflow/              (6 modules — planner, executor, checkpoint, engine, monitor)
├── browser/               (3 modules — agent, actions, init)
├── executive/             (2 modules — orchestrator, init)
├── model_orchestration/   (6 modules — discovery, capability, hardware, fallback, orchestrator)
├── cognitive/             (8 modules — meta_agent, memory_evolution, failure_analysis, strategy, knowledge_graph, reflection_analytics, autonomous_reflection)
├── models/                (9 modules — 5 providers, base, manager, data models)
├── tools/                 (4 modules — search, answer, summarize, calculate)
├── plugins/               (2 modules — loader, example)
├── streaming/             (1 module — token streaming)
└── observability/         (1 module — structured logging)
```
