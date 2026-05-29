# AI Agent System v5.1

> Autonomous Modular AI Agent Framework with Intelligent Model Orchestration, Multi-Agent Coordination, Autonomous Workflow Execution, Persistent Semantic Memory, and Local LLM Decision Engine

A production-grade agentic AI runtime built from scratch — not a chatbot, not an API wrapper, but a **reusable AI systems runtime** that reasons, plans, executes, validates, self-corrects, remembers, coordinates specialized agents, and intelligently orchestrates across multiple models.

## Key Highlights

| Metric | Value |
|--------|-------|
| Python files | 90+ |
| Lines of code | ~14,000+ |
| Test cases | 155 (all passing) |
| Specialist agents | 4 (Researcher, Coder, Critic, Analyst) |
| Model providers | 5 (Ollama, OpenAI, Groq, Anthropic, HuggingFace) |
| Model families profiled | 15+ |
| Embedding providers | 3 (Ollama, OpenAI, TF-IDF) |
| Phases completed | 5 of 7 |

## Architecture

```
User Query
    ↓
┌─────────────────────────────────────────────────────────────┐
│  Executive Orchestrator     Intent classification & routing │
├─────────────────────────────────────────────────────────────┤
│  Model Orchestrator         Auto-discovery, capability      │
│  ├── Discovery Engine       scoring, hardware-aware         │
│  ├── Capability Engine      assignment, smart fallback      │
│  └── Fallback Router        chains with circuit breakers    │
├──────────┬─────────────────┬────────────────────────────────┤
│  Agent   │  Workflow Engine │  Browser Agent                │
│  Coord.  │  (Autonomous)   │  (Playwright/requests)        │
├──────────┴─────────────────┴────────────────────────────────┤
│  Multi-Agent Coordinator    Route to specialists if needed  │
│    ├── Researcher           Facts & knowledge               │
│    ├── Coder                Code generation & debugging     │
│    ├── Analyst              Comparisons & analysis          │
│    └── Critic               Quality evaluation              │
├─────────────────────────────────────────────────────────────┤
│  LLM Decision Engine        Confidence-based tool selection │
├─────────────────────────────────────────────────────────────┤
│  Tool Registry              Dynamic execution with timing   │
├─────────────────────────────────────────────────────────────┤
│  Memory Pipeline            Index → Embed → Store → Sync    │
├─────────────────────────────────────────────────────────────┤
│  Reflection Engine          Self-evaluation & retry logic   │
└─────────────────────────────────────────────────────────────┘
    ↓
Final Response (streamed)
```

## Features

### Phase 1 — Architectural Foundation
- **Dynamic Tool Registry** — register, discover, auto-generate LLM prompts
- **Structured Memory** — Pydantic models, session awareness, keyword search
- **Plugin System** — drop `.py` files into `plugins/` to extend tools
- **Beautiful Rich CLI** — panels, tables, spinners, syntax-highlighted output
- **Execution Logging** — structured logs, per-query reasoning traces

### Phase 2 — Intelligent Reasoning
- **Confidence-based decisions** — LLM returns `{tool, confidence, reasoning}` JSON
- **Self-reflection** — agent evaluates its own outputs and retries if needed
- **Dynamic planning** — complex queries auto-decomposed into subtask chains
- **Reasoning policies** — balanced, thorough, fast, cautious presets

### Phase 3 — Persistent Semantic Memory
- **Structured knowledge pipeline** — every interaction → markdown document with tags, topic, importance
- **Embedding engine** — Ollama (768d), OpenAI (1536d), TF-IDF fallback (256d)
- **Vector store** — JSON (dev) or ChromaDB (prod) with cosine similarity search
- **Ranked retrieval** — `similarity × 0.6 + importance × 0.2 + recency × 0.2`
- **Memory compression** — tag grouping, time-decay, LLM summarization
- **Google Drive sync** — service account upload or local filesystem mirror

### Phase 4 — Multi-Agent System
- **4 Specialist Agents** — Researcher, Coder, Critic, Analyst with domain prompts
- **Agent Coordinator** — smart routing, parallel execution, critique loops
- **3 Execution Modes** — single (best agent), parallel (merge results), critique (agent + review)
- **Event Integration** — all delegations tracked through EventBus

### 17 Architectural Expansions
- Multi-model support (5 providers), async executor, state machine (11 states)
- Persona system (5 personalities), metrics collector, event bus
- Retry policies, task queue, prompt versioning, knowledge providers
- Benchmarking framework, safety system, execution graphs

## Quick Start

```bash
# Install
pip install -r requirements.txt

# Start Ollama (first time: ollama pull qwen3.6)
ollama serve

# Run
python app/main.py
```

## CLI Commands

| Command | Description |
|---------|-------------|
| `help` | Show all commands |
| `tools` | Show registered tools with safety indicators |
| `memory` | Show recent memory entries |
| `session` | Show session info |
| `persona <name>` | Switch persona (default/research/coder/analyst/concise) |
| `model <provider> <name>` | Switch model at runtime |
| `recall <query>` | Semantic search across past memories |
| `knowledge` | Show memory stats |
| `agents` | List specialist agents |
| `delegate <query>` | Route to best specialist + critic evaluation |
| `team <query>` | Run multiple agents in parallel |
| `goal <description>` | Start autonomous workflow execution |
| `browse <url>` | Navigate browser agent to scrape/extract |
| `workflows` | List completed workflows & checkpoints |
| `resume <id>` | Resume an interrupted workflow |
| `executive` | Executive orchestrator stats |
| `models` | Show discovered models & capability scores |
| `model-assign` | Show agent-to-model assignments & fallback chains |
| `metrics` | Performance metrics |
| `graph` | Last execution's reasoning graph |

## Project Structure

```
ai-agent-system/
├── app/
│   ├── main.py              # Rich CLI entrypoint
│   ├── agent.py             # Core orchestrator
│   ├── config.py            # All settings
│   ├── provider.py          # Model switching singleton
│   ├── core/                # 15 infrastructure modules
│   ├── reasoning/           # LLM decisions, reflection, planning, policies
│   ├── memory/              # Structured + semantic + vector + sync
│   ├── agents/              # Researcher, Coder, Critic, Analyst, Coordinator
│   ├── workflow/            # WorkflowEngine, RecursivePlanner, Executor, Checkpoints
│   ├── browser/             # BrowserAgent (Playwright/requests)
│   ├── executive/           # ExecutiveOrchestrator
│   ├── model_orchestration/ # Discovery, Capability, Hardware, Fallback
│   ├── models/              # 5 LLM providers
│   ├── tools/               # search, answer, summarize, calculate
│   ├── plugins/             # Dynamic tool loading
│   ├── streaming/           # Token streaming
│   └── observability/       # Logging & tracing
├── tests/                   # 155 test cases (9 files)
├── docs/                    # Phase docs (1-5)
├── prompts/                 # Versioned prompt templates
├── data/memory/             # Documents, vectors, sync
├── PROJECT_CONTEXT.md       # Full project context
├── GETTING_STARTED.md       # Setup & test guide
├── FEATURES.md              # Complete feature list
└── requirements.txt
```

## Example Interactions

```
❯ What is machine learning?               # → search tool → Wikipedia
❯ Calculate 25 * 4 + 10                   # → calculate tool → 110
❯ delegate What is deep learning?         # → Researcher agent + Critic
❯ team compare Python vs Java for AI      # → multi-agent merge
❯ goal Research AI trends and summarize   # → autonomous workflow
❯ browse https://python.org               # → browser agent scrape
❯ models                                  # → model orchestration matrix
❯ recall machine learning                 # → semantic memory search
❯ persona research                        # → switch personality
❯ model ollama llama3                     # → switch model
```

## Running Tests

```bash
# All 155 tests
python -m pytest tests/ -v

# Phase 5 workflow tests
python -m pytest tests/test_phase5_workflow.py -v

# Model orchestration tests
python -m pytest tests/test_model_orchestration.py -v
```

## Technologies

- **Python 3.14** — Core runtime
- **Ollama + Qwen3.6** — Default local LLM (auto-discovered, swappable)
- **Pydantic v2** — Data validation & models
- **Rich** — Terminal UI
- **Playwright** — Browser automation (optional, fallback to requests)
- **ChromaDB** — Production vector store (optional)
- **Google Drive API** — Cloud memory sync (optional)
- **pytest** — Testing (155 cases)

## Documentation

| File | Contents |
|------|----------|
| [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) | Full project context, file map, architecture |
| [GETTING_STARTED.md](GETTING_STARTED.md) | Setup, test cases, sample outputs, config |
| [FEATURES.md](FEATURES.md) | Complete feature checklist (every feature) |
| [docs/phase_1.md](docs/phase_1.md) | Phase 1 architecture details |
| [docs/phase_2.md](docs/phase_2.md) | Phase 2 reasoning details |
| [docs/phase_3.md](docs/phase_3.md) | Phase 3 memory architecture |
| [docs/phase_4.md](docs/phase_4.md) | Phase 4 multi-agent system |
| [docs/phase_5.md](docs/phase_5.md) | Phase 5 autonomous execution |

## Roadmap

- [x] **Phase 1** — Architectural Foundation (tool registry, memory, CLI)
- [x] **Phase 2** — Intelligent Reasoning (confidence decisions, reflection, planning)
- [x] **17 Expansions** — Multi-model, async, personas, events, metrics, plugins, etc.
- [x] **Phase 3** — Persistent Semantic Memory (embeddings, vector store, retrieval, Drive sync)
- [x] **Phase 4** — Multi-Agent System (4 specialists, coordinator, critique loops)
- [x] **Phase 5** — Autonomous Execution (workflow engine, browser agent, executive orchestrator)
- [ ] **Phase 6** — Cognitive Meta-Learning (failure learning, knowledge graphs, self-improvement)
- [ ] **Phase 7** — Production Runtime & AI Control Center (dashboard, API, enterprise integrations)