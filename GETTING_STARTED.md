# AI Agent System — Getting Started Guide

> Complete guide to running, testing, and using the AI Agent System.
> Includes sample test cases, expected outputs, and configuration.

---

## Prerequisites

| Requirement | Version | Required? |
|-------------|---------|-----------|
| Python | 3.14+ | ✅ Yes |
| Ollama | Latest | ✅ For local LLM (default) |
| Git | Any | Optional |
| ChromaDB | Latest | Optional (for production vector store) |
| Google API Client | Latest | Optional (for Drive sync) |

---

## Step 1: Clone & Setup

```bash
# Navigate to the project
cd c:\Users\adity\OneDrive\Desktop\PROJECTS\ai-agent-system

# Create virtual environment (if not exists)
python -m venv venv

# Activate it
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

### requirements.txt contents:
```
requests>=2.31.0
ollama>=0.4.0
pydantic>=2.0.0
rich>=13.0.0
pytest>=8.0.0
python-dateutil>=2.8.0
```

### Optional dependencies:
```bash
# For ChromaDB vector store (production-grade semantic search)
pip install chromadb

# For Google Drive memory sync
pip install google-api-python-client google-auth

# For OpenAI embeddings/models
pip install openai

# For Phase 7: Voice Agent (local STT/TTS)
pip install openai-whisper pyttsx3 sounddevice numpy scipy

# For Phase 7: Desktop UI
pip install customtkinter
```

---

## Step 2: Start Ollama (Local LLM)

The default configuration uses Ollama with the `qwen3.6` model:

```bash
# In a separate terminal:
ollama serve

# Pull the default model (first time only):
ollama pull qwen3.6
```

> **No Ollama?** You can switch to OpenAI, Groq, or other providers.
> Set the API key and change the model in `app/config.py`:
> ```python
> LLM_PROVIDER = "openai"
> LLM_MODEL = "gpt-4o-mini"
> ```

---

## Step 3: Run the Agent

```bash
cd c:\Users\adity\OneDrive\Desktop\PROJECTS\ai-agent-system
venv\Scripts\activate
python app\main.py
```

### Expected Startup Output:

```
╔═══════════════════ Autonomous Modular AI Agent Framework ═══════════════════╗
║                                                                             ║
║                 █████╗  ██████╗ ███████╗███╗   ██╗████████╗                 ║
║                ██╔══██╗██╔════╝ ██╔════╝████╗  ██║╚══██╔══╝                 ║
║                  ███████║██║  ███╗█████╗  ██╔██╗ ██║   ██║                  ║
║                  ██╔══██║██║   ██║██╔══╝  ██║╚██╗██║   ██║                  ║
║                  ██║  ██║╚██████╔╝███████╗██║ ╚████║   ██║                  ║
║                  ╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═══╝   ╚═╝                  ║
║                                                                             ║
╚═══════════════════════════ v5.1 • ollama/qwen3.6 ═══════════════════════════╝
  ✓ Loaded 1 plugins
  ✓ Semantic memory: tfidf embeddings, JSONVectorStore
  ✓ Multi-agent: 4 specialists ready
  ✓ Executive orchestrator: workflow engine + browser agent ready
  ✓ Model orchestrator: 1 local + 0 cloud models discovered
┌────────────────────────────────── Session ──────────────────────────────────┐
│   Session    743760bd                                                       │
│   Memory     36                                                             │
│   Tools      5                                                              │
│   Model      ollama/qwen3.6                                                 │
│   Persona    default                                                        │
│   Policy     balanced                                                       │
└─────────────────────────────────────────────────────────────────────────────┘
                                     Tools

  #     Tool        Category    Safety     Description
 ─────────────────────────────────────────────────────────────────────────────
  1     search      search      ✓          Search information from Wikipedia
  2     summarize   reasoning   ✓          Summarize given text concisely
  3     answer      reasoning   ✓          Answer questions using LLM reasoning
  4     calculate   utility     ✓          Evaluate mathematical expressions safely
  5     greet       utility     ✓          Greets the user (example plugin tool)

  Type help for commands, exit to quit.

❯:
```

---

## Step 4: Run All Tests

```bash
cd c:\Users\adity\OneDrive\Desktop\PROJECTS\ai-agent-system
venv\Scripts\activate
python -m pytest tests/ -v
```

### Expected Test Output (155/155 passing):

```
============================= test session starts =============================
platform win32 -- Python 3.14.4, pytest-9.0.3

tests/test_calculator.py         ... 7 passed
tests/test_memory.py             ... 7 passed
tests/test_new_systems.py        ... 19 passed
tests/test_phase3_memory.py      ... 18 passed
tests/test_phase4_agents.py      ... 18 passed
tests/test_phase5_workflow.py    ... 29 passed
tests/test_model_orchestration.py ... passed
tests/test_phase6_cognitive.py   ... passed
tests/test_preprocessor.py       ... 10 passed
tests/test_registry.py           ... 7 passed

============================= 155 passed ======================================
```

> **Note:** Tests do NOT require Ollama to be running.
> All tests use mocks or offline components (TF-IDF, JSON stores).

---

## Step 5: Sample CLI Interactions

### 5.1 Ask a factual question
```
❯: What is machine learning?
```
**What happens internally:**
1. QueryPreprocessor expands abbreviations
2. LLM Decision Engine selects `search` tool (confidence: ~0.85)
3. WikipediaSearch fetches summary
4. Result Validator checks quality
5. MemoryProcessor creates a markdown document in `data/memory/documents/research/`
6. EmbeddingEngine generates a 256-dim TF-IDF vector
7. Vector indexed into JSONVectorStore for future semantic retrieval
8. Document synced to local sync folder

### 5.2 Do math
```
❯: Calculate 25 * 4 + 10
```
**Expected response:** `110`
Tool: `calculate`, Confidence: high

### 5.3 Ask an opinion question
```
❯: Why is Python popular for AI?
```
**What happens:** LLM Decision Engine routes to `answer` tool (opinion = no search needed)

### 5.4 Switch persona
```
❯: persona research
  ✓ Switched to persona: research
❯: What is retrieval augmented generation?
```
**What happens:** Research persona uses deeper reasoning, prefers search tool

### 5.5 Switch model at runtime
```
❯: model ollama llama3
  ✓ Model switched to: ollama/llama3
```

### 5.6 Recall past memories (semantic search)
```
❯: recall machine learning
  a1b2c3d4 (score=0.72) machine learning algorithms learn patterns from data...
  e5f6g7h8 (score=0.58) deep learning is a subset of machine learning...
```

### 5.7 Check knowledge stats
```
❯: knowledge
  Documents: 15
  Categories: {'research': 5, 'sessions': 8, 'coding': 2}
  Vectors: 15
  Embeddings: tfidf (256d)
```

### 5.8 View performance metrics
```
❯: metrics
                        Performance Metrics
  Metric              Value
  Total Queries       12
  Total Tokens        0
  Tool Executions     12
  Avg Latency         1.23s
```

### 5.9 Delegate to specialist agent (Phase 4)
```
❯: delegate What is machine learning?
  Agent: researcher
  Confidence: 85%
  Duration: 1200ms
  ┌── Researcher Response ─────────────────────────────────────────────┐
  │ Machine learning is a subset of AI...                 │
  └───────────────────────────────────────────────────────────────┘
  ┌── Critic Evaluation ──────────────────────────────────────────────┐
  │ Quality: 8/10 | Strengths: ...                          │
  └───────────────────────────────────────────────────────────────┘
```

### 5.10 Run multi-agent team (Phase 4)
```
❯: team compare Python vs Java for AI
  Agents used: Researcher, Analyst
  Primary: merged
  Confidence: 85%
  ┌── Multi-Agent Response ────────────────────────────────────────────┐
  │ Merged analysis from multiple specialists...            │
  └───────────────────────────────────────────────────────────────┘
```

### 5.11 List specialist agents (Phase 4)
```
❯: agents
  Researcher (research) — Gathers information from external sources...
  Coder (coding) — Writes, explains, debugs, and analyzes code...
  Critic (critique) — Evaluates responses for accuracy...
  Analyst (analysis) — Performs structured analysis, comparisons...
```

---

## Step 6: Run Individual Test Suites

```bash
# All tests
python -m pytest tests/ -v

# Only calculator tests
python -m pytest tests/test_calculator.py -v

# Only Phase 3 memory tests
python -m pytest tests/test_phase3_memory.py -v

# Only Phase 4 multi-agent tests
python -m pytest tests/test_phase4_agents.py -v

# Run with coverage (if installed)
pip install pytest-cov
python -m pytest tests/ --cov=app --cov-report=term-missing
```

---

## Configuration Reference

All settings are in `app/config.py`:

### LLM Settings
```python
LLM_MODEL = "mistral"           # Model name
LLM_PROVIDER = "ollama"         # ollama, openai, groq, anthropic, huggingface
LLM_TEMPERATURE = 0.3
LLM_MAX_TOKENS = 2048
```

### Agent Settings
```python
MAX_REASONING_STEPS = 5
CONFIDENCE_THRESHOLD = 0.7      # Above this → auto-execute
LOW_CONFIDENCE_THRESHOLD = 0.3  # Below this → ask for clarification
DEFAULT_PERSONA = "default"     # default, research, coder, analyst, concise
DEFAULT_REASONING_POLICY = "balanced"  # balanced, thorough, fast, cautious
```

### Phase 3: Memory Settings
```python
VECTOR_STORE_BACKEND = "auto"   # auto, json, chromadb
EMBEDDING_PROVIDER = "auto"     # auto, ollama, openai, tfidf
SEMANTIC_WEIGHT = 0.6           # Retrieval ranking weights
IMPORTANCE_WEIGHT = 0.2
RECENCY_WEIGHT = 0.2
MEMORY_DECAY_RATE = 0.05        # Importance loss per day
MEMORY_AUTO_INDEX = True        # Auto-index every interaction
```

---

## Google Drive Setup

By default, memory documents sync to `data/memory/sync/` (local filesystem).
To enable Google Drive cloud sync:

### 1. Google Cloud Setup
- Go to [console.cloud.google.com](https://console.cloud.google.com)
- Create project → Enable **Google Drive API**
- Create **Service Account** → Download JSON credentials

### 2. Google Drive Setup
- Create folder `ai-agent-memory` in your Drive
- Share it with the service account email
- Copy folder ID from the URL

### 3. Set Environment Variables
```bash
set GOOGLE_DRIVE_CREDENTIALS_PATH=C:\path\to\credentials.json
set GOOGLE_DRIVE_FOLDER_ID=your_folder_id_here
```

### 4. Install dependency
```bash
pip install google-api-python-client google-auth
```

The system auto-detects on startup. No code changes needed.

---

## Project Structure Overview

```
ai-agent-system/
├── app/
│   ├── main.py              ← Entry point (run this)
│   ├── agent.py             ← Core orchestrator
│   ├── config.py            ← All settings
│   ├── provider.py          ← Model switching singleton
│   ├── core/                ← 15 infrastructure modules
│   │   ├── registry.py      ← Tool registration
│   │   ├── events.py        ← Event bus
│   │   ├── state_machine.py ← Workflow states
│   │   ├── personas.py      ← Agent personalities
│   │   ├── metrics.py       ← Performance tracking
│   │   └── ...
│   ├── reasoning/           ← Intelligence layer
│   │   ├── llm.py           ← Tool decision engine
│   │   ├── reflection.py    ← Self-evaluation
│   │   ├── planner.py       ← Task decomposition
│   │   └── policy.py        ← Reasoning presets
│   ├── memory/              ← Persistent memory (Phase 3)
│   │   ├── store.py         ← JSON-backed storage
│   │   ├── advanced.py      ← 4-tier memory system
│   │   ├── schemas.py       ← Document schemas
│   │   ├── processor.py     ← Interaction → document
│   │   ├── embeddings.py    ← Vector generation
│   │   ├── vectorstore.py   ← Similarity search
│   │   ├── retrieval.py     ← Ranked retrieval
│   │   ├── compression.py   ← Memory summarization
│   │   └── gdrive.py        ← Cloud sync
│   ├── agents/              ← Multi-Agent System (Phase 4)
│   │   ├── protocols.py     ← Inter-agent messages/tasks
│   │   ├── base.py          ← Abstract specialist base
│   │   ├── researcher.py    ← Research specialist
│   │   ├── coder.py         ← Coding specialist
│   │   ├── critic.py        ← Quality evaluator
│   │   ├── analyst.py       ← Analysis specialist
│   │   └── coordinator.py   ← Multi-agent orchestrator
│   ├── models/              ← 5 LLM providers
│   ├── tools/               ← search, answer, summarize, calculate
│   ├── plugins/             ← Dynamic tool loading
│   ├── streaming/           ← Token-by-token output
│   └── observability/       ← Logging & tracing
├── tests/                   ← 86 test cases
├── prompts/                 ← Versioned prompt templates
├── data/
│   ├── memory/              ← Persistent storage
│   │   ├── documents/       ← Markdown memory files
│   │   ├── vectors/         ← Embedding vectors
│   │   └── sync/            ← Cloud sync mirror
│   ├── logs/                ← Agent logs
│   └── cognitive/           ← Phase 6 cognitive data
├── docs/                    ← Architecture docs (phases 1-6)
├── benchmarks/              ← Performance evaluation
├── PROJECT_CONTEXT.md       ← Full project context
├── GETTING_STARTED.md       ← This file
└── requirements.txt         ← Dependencies
```

---

## Phases Completed

| Phase | Status | What It Does |
|-------|--------|-------------|
| **Phase 1** — Architectural Foundation | ✅ Done | Tool registry, structured memory, sessions, validation, logging, Rich CLI |
| **Phase 2** — Intelligent Reasoning | ✅ Done | Confidence-based tool selection, self-reflection, dynamic planning |
| **17 Expansions** | ✅ Done | Multi-model, async, prompts, safety, metrics, benchmarks, retry, knowledge, state machine, plugins, advanced memory, task queue, personas, graphs, events, policies, docs |
| **Phase 3** — Persistent Memory | ✅ Done | Semantic embeddings, vector store, retrieval pipeline, markdown documents, importance scoring, memory compression, Google Drive sync |
| **Phase 4** — Multi-Agent System | ✅ Done | 4 specialists (Researcher, Coder, Critic, Analyst), coordinator with single/parallel/critique modes, event integration |
| **Phase 5** — Autonomous Execution | ✅ Done | Workflow engine, recursive planner, autonomous executor, checkpoints, browser agent, executive orchestrator |
| **Model Orchestration** | ✅ Done | Auto-discovery, capability scoring, hardware analysis, fallback routing, dynamic agent-to-model assignment |
| **Phase 6** — Cognitive Optimization | ✅ Done | Memory evolution, failure analysis, strategy optimization, knowledge graph, reflection analytics, autonomous reflector, meta-learning agent |

## Phases Upcoming

| Phase | Status | What It Will Do |
|-------|--------|-----------------|
| **Phase 7** — Production Runtime | 🔲 Planned | Dashboard, API layer, enterprise integrations, production monitoring |

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `UnicodeEncodeError` | Already fixed — if it reappears, run `chcp 65001` before launching |
| `module 'logging' has no attribute 'getLogger'` | Already fixed — `app/logging/` was renamed to `app/observability/` |
| Ollama not running | Start with `ollama serve` in a separate terminal |
| No model pulled | Run `ollama pull mistral` (or whichever model you want) |
| Tests fail with index error | Clear `data/memory/index.json` and re-run |
| Want to use OpenAI instead of Ollama | Set `OPENAI_API_KEY` env var + change `LLM_PROVIDER = "openai"` in config |

---

## Quick Reference Commands

```bash
# Run the agent
python app\main.py

# Run all tests (155)
python -m pytest tests/ -v

# Run only Phase 5 tests
python -m pytest tests/test_phase5_workflow.py -v

# Run only Phase 6 cognitive tests
python -m pytest tests/test_phase6_cognitive.py -v

# Run only Model orchestration tests
python -m pytest tests/test_model_orchestration.py -v

# Run tests with short output
python -m pytest tests/ --tb=short

# Check what files exist in memory
dir data\memory\documents /s

# Check cognitive data
dir data\cognitive
```
