<div align="center">

# 🤖 AI Agent System

### Autonomous Modular AI Agent Framework

*Intelligent Model Orchestration · Multi-Agent Coordination · Desktop Automation · Voice Assistant · Telegram Bot · Cognitive Meta-Learning*

[![Python 3.14](https://img.shields.io/badge/python-3.14-3776AB?style=flat-square&logo=python&logoColor=white)](#technologies)
[![Tests](https://img.shields.io/badge/tests-280%20passing-22c55e?style=flat-square)](#running-tests)
[![Lines of Code](https://img.shields.io/badge/lines-17%2C000%2B-8b5cf6?style=flat-square)](#project-metrics)
[![Phase](https://img.shields.io/badge/phase-8%20of%208-22c55e?style=flat-square)](#roadmap)

---

A production-grade agentic AI runtime built from scratch — not a chatbot, not an API wrapper, but a **reusable AI systems runtime** that reasons, plans, executes, validates, self-corrects, remembers, coordinates specialized agents, orchestrates across multiple models, learns from failures, controls your desktop, and accepts voice/Telegram commands.

</div>

---

## Table of Contents

- [Project Metrics](#project-metrics)
- [Architecture Overview](#architecture-overview)
- [System Architecture Diagram](#system-architecture-diagram)
- [Data Flow](#data-flow)
- [Module Deep Dive](#module-deep-dive)
  - [Executive Layer](#executive-layer)
  - [Model Orchestration](#model-orchestration)
  - [Agent Core](#agent-core)
  - [Multi-Agent System](#multi-agent-system)
  - [Reasoning Engine](#reasoning-engine)
  - [Memory Pipeline](#memory-pipeline)
  - [Workflow Engine](#workflow-engine)
  - [Cognitive Optimization](#cognitive-optimization-phase-6)
  - [Infrastructure](#infrastructure)
- [State Machine](#state-machine)
- [Features by Phase](#features-by-phase)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [CLI Commands](#cli-commands)
- [Example Interactions](#example-interactions)
- [Running Tests](#running-tests)
- [Technologies](#technologies)
- [Project Structure](#project-structure)
- [Documentation](#documentation)
- [Roadmap](#roadmap)
- [Design Philosophy](#design-philosophy)

---

## Project Metrics

| Metric | Value |
|---|---|
| **Python source files** | 115+ |
| **Application code** | ~15,000 lines |
| **Test code** | ~2,500 lines |
| **Test cases** | 280+ (all passing) |
| **Specialist agents** | 4 (Researcher, Coder, Critic, Analyst) |
| **LLM providers** | 5 (Ollama, OpenAI, Groq, Anthropic, HuggingFace) |
| **Model families profiled** | 15+ |
| **Embedding providers** | 3 (Ollama, OpenAI, TF-IDF fallback) |
| **Agent states** | 11 (finite state machine) |
| **Cognitive subsystems** | 7 (Phase 6) |
| **Voice + desktop intents** | 70+ (Phase 7 + 8) |
| **Desktop apps registered** | 17+ (Phase 8) |
| **Telegram commands** | 15+ (Phase 8) |
| **Phases completed** | 8 of 8 ✅ |

---

## Architecture Overview

The system is organized as a layered architecture where each layer handles a distinct concern. Queries flow top-down through increasing levels of specialization, while observations and learning flow bottom-up through the cognitive feedback loop.

```mermaid
graph TB
    subgraph Voice["🎙️ Voice Agent (Phase 7)"]
        VA["Voice Agent Commander"]
        STT["Whisper STT"]
        TTS["pyttsx3 TTS"]
        IP["Intent Parser"]
        STT --> IP --> VA
        VA --> TTS
    end

    subgraph Interface["🖥️ Interface Layer"]
        DUI["Desktop UI<br/><i>CustomTkinter</i>"]
        CLI["Rich CLI<br/><i>main.py</i>"]
    end

    subgraph Executive["🎯 Executive Layer"]
        EO["Executive Orchestrator<br/><i>Intent classification & routing</i>"]
    end

    subgraph Orchestration["⚡ Orchestration Layer"]
        MO["Model Orchestrator"]
        DE["Discovery Engine"]
        CE["Capability Engine"]
        HA["Hardware Analyzer"]
        FR["Fallback Router"]
        MO --> DE
        MO --> CE
        MO --> HA
        MO --> FR
    end

    subgraph Execution["🔧 Execution Layer"]
        AG["Agent Core<br/><i>Reasoning Pipeline</i>"]
        WF["Workflow Engine<br/><i>Autonomous Goals</i>"]
        BA["Browser Agent<br/><i>Web Scraping</i>"]
    end

    subgraph MultiAgent["👥 Multi-Agent System"]
        AC["Agent Coordinator"]
        RS["Researcher"]
        CD["Coder"]
        AN["Analyst"]
        CR["Critic"]
        AC --> RS
        AC --> CD
        AC --> AN
        AC --> CR
    end

    subgraph Reasoning["🧠 Reasoning Engine"]
        LD["LLM Decision Engine<br/><i>Confidence-based tool selection</i>"]
        RE["Reflection Engine<br/><i>Self-evaluation & retry</i>"]
        DP["Dynamic Planner<br/><i>Task decomposition</i>"]
        RP["Reasoning Policies<br/><i>balanced / thorough / fast / cautious</i>"]
    end

    subgraph Memory["💾 Memory Pipeline"]
        SM["Structured Memory"]
        MP["Memory Processor"]
        EE["Embedding Engine"]
        VS["Vector Store"]
        SR["Semantic Retriever"]
        GD["Google Drive Sync"]
        MP --> EE --> VS
        SR --> VS
        SM --> MP
        MP --> GD
    end

    subgraph Cognitive["🧬 Cognitive Optimization (Phase 6)"]
        MA["Meta-Learning Agent"]
        ME["Memory Evolution"]
        FA["Failure Analyzer"]
        SO["Strategy Optimizer"]
        KG["Knowledge Graph"]
        RA["Reflection Analytics"]
        AR["Autonomous Reflector"]
        MA --> ME
        MA --> FA
        MA --> SO
        MA --> KG
        MA --> RA
        MA --> AR
    end

    subgraph Infra["⚙️ Infrastructure"]
        TR["Tool Registry"]
        EB["Event Bus"]
        SSM["State Machine"]
        MC["Metrics Collector"]
        PM["Persona Manager"]
        LOG["Logger & Tracer"]
        PL["Plugin System"]
    end

    VA --> EO
    VA --> AG
    VA --> AC
    VA --> WF
    VA --> MA
    DUI --> VA
    CLI --> EO
    EO --> AG
    EO --> WF
    EO --> BA
    EO --> AC
    MO -.- |assigns models| AG
    MO -.- |assigns models| AC
    AG --> LD
    AG --> RE
    AG --> DP
    AG --> RP
    AG --> TR
    AC --> AG
    WF --> AC
    AG --> SM
    AG --> SR
    Cognitive -.- |optimizes| AG
    EB -.- |events| MC
    EB -.- |events| LOG

    style Voice fill:#f43f5e,stroke:#e11d48,color:#fff
    style Interface fill:#a855f7,stroke:#7c3aed,color:#fff
    style Executive fill:#06b6d4,stroke:#0891b2,color:#fff
    style Orchestration fill:#f59e0b,stroke:#d97706,color:#fff
    style Execution fill:#22c55e,stroke:#16a34a,color:#fff
    style MultiAgent fill:#3b82f6,stroke:#2563eb,color:#fff
    style Reasoning fill:#8b5cf6,stroke:#7c3aed,color:#fff
    style Memory fill:#ec4899,stroke:#db2777,color:#fff
    style Cognitive fill:#ef4444,stroke:#dc2626,color:#fff
    style Infra fill:#6b7280,stroke:#4b5563,color:#fff
```

---

## System Architecture Diagram

A lower-level view showing every module, file, and their inter-dependencies:

```mermaid
graph LR
    subgraph app/main.py
        MAIN["CLI Entrypoint<br/>936 lines"]
    end

    subgraph app/agent.py
        AGENT["Agent Orchestrator<br/>468 lines"]
    end

    subgraph app/executive/
        EXEC_ORCH["orchestrator.py<br/>ExecutiveOrchestrator"]
    end

    subgraph app/model_orchestration/
        MO_ORCH["orchestrator.py<br/>ModelOrchestrator"]
        MO_DISC["discovery.py<br/>DiscoveryEngine"]
        MO_CAP["capability_engine.py<br/>CapabilityEngine"]
        MO_HW["hardware_analyzer.py<br/>HardwareAnalyzer"]
        MO_FB["fallback_router.py<br/>FallbackRouter"]
    end

    subgraph app/agents/
        AG_COORD["coordinator.py<br/>AgentCoordinator"]
        AG_BASE["base.py<br/>BaseSpecialist"]
        AG_RES["researcher.py"]
        AG_COD["coder.py"]
        AG_CRI["critic.py"]
        AG_ANA["analyst.py"]
        AG_PROTO["protocols.py"]
    end

    subgraph app/reasoning/
        RS_LLM["llm.py<br/>LLM Decision Engine"]
        RS_REF["reflection.py<br/>ReflectionEngine"]
        RS_PLN["planner.py<br/>DynamicPlanner"]
        RS_POL["policy.py<br/>ReasoningPolicies"]
    end

    subgraph app/memory/
        MEM_STORE["store.py<br/>StructuredMemory"]
        MEM_ADV["advanced.py<br/>MemorySystem"]
        MEM_PROC["processor.py<br/>MemoryProcessor"]
        MEM_EMB["embeddings.py<br/>EmbeddingEngine"]
        MEM_VEC["vectorstore.py<br/>VectorStore"]
        MEM_RET["retrieval.py<br/>SemanticRetriever"]
        MEM_GD["gdrive.py<br/>MemorySyncManager"]
        MEM_CTX["context.py<br/>ContextBuilder"]
        MEM_CMP["compression.py"]
        MEM_SCH["schemas.py"]
    end

    subgraph app/workflow/
        WF_ENG["engine.py<br/>WorkflowEngine"]
        WF_EXEC["executor.py<br/>AutonomousExecutor"]
        WF_PLAN["planner.py<br/>RecursivePlanner"]
        WF_CP["checkpoint.py<br/>CheckpointManager"]
        WF_MON["monitor.py<br/>ExecutionMonitor"]
        WF_MOD["models.py<br/>WorkflowGoal/Result"]
    end

    subgraph app/cognitive/
        COG_META["meta_agent.py<br/>MetaLearningAgent"]
        COG_ME["memory_evolution.py"]
        COG_FA["failure_analysis.py"]
        COG_SO["strategy_optimizer.py"]
        COG_KG["knowledge_graph.py"]
        COG_RA["reflection_analytics.py"]
        COG_AR["autonomous_reflection.py"]
    end

    subgraph app/models/
        MOD_MGR["model_manager.py"]
        MOD_OLL["ollama_model.py"]
        MOD_OAI["openai_model.py"]
        MOD_GRQ["groq_model.py"]
        MOD_ANT["anthropic_model.py"]
        MOD_HF["huggingface_model.py"]
    end

    subgraph app/core/
        CORE_REG["registry.py"]
        CORE_EVT["events.py"]
        CORE_SM["state_machine.py"]
        CORE_MET["metrics.py"]
        CORE_PER["personas.py"]
        CORE_SES["session.py"]
        CORE_GR["graph.py"]
        CORE_PRE["preprocessor.py"]
        CORE_VAL["validator.py"]
        CORE_PRM["prompts.py"]
        CORE_RET["retry.py"]
        CORE_TQ["task_queue.py"]
        CORE_KNW["knowledge.py"]
        CORE_EXE["executor.py"]
    end

    MAIN --> EXEC_ORCH
    MAIN --> AGENT
    MAIN --> MO_ORCH
    EXEC_ORCH --> AG_COORD
    EXEC_ORCH --> WF_ENG
    EXEC_ORCH --> CORE_REG
    AGENT --> RS_LLM
    AGENT --> RS_REF
    AGENT --> RS_PLN
    AGENT --> CORE_REG
    AGENT --> MEM_STORE
    AGENT --> MEM_CTX
    AG_COORD --> AG_RES
    AG_COORD --> AG_COD
    AG_COORD --> AG_CRI
    AG_COORD --> AG_ANA
    WF_ENG --> WF_EXEC
    WF_ENG --> WF_CP
    WF_EXEC --> AG_COORD
    MEM_PROC --> MEM_EMB
    MEM_EMB --> MEM_VEC
    MEM_RET --> MEM_VEC
    COG_META --> COG_ME
    COG_META --> COG_FA
    COG_META --> COG_SO
    COG_META --> COG_KG
    MO_ORCH --> MO_DISC
    MO_ORCH --> MO_CAP
    MO_ORCH --> MO_HW
    MO_ORCH --> MO_FB
```

---

## Data Flow

### Query Processing Pipeline

```mermaid
sequenceDiagram
    actor User
    participant CLI as Rich CLI
    participant EO as Executive Orchestrator
    participant SM as State Machine
    participant PP as Preprocessor
    participant PL as Dynamic Planner
    participant LLM as LLM Decision Engine
    participant TR as Tool Registry
    participant VL as Validator
    participant RF as Reflection Engine
    participant MEM as Memory Pipeline
    participant EB as Event Bus

    User->>CLI: Natural language query
    CLI->>EO: Route query
    EO->>EO: Classify intent & complexity

    alt Simple Query
        EO->>SM: IDLE → PREPROCESSING
        SM->>PP: Clean & expand abbreviations
        PP->>SM: PREPROCESSING → DECIDING
        SM->>LLM: Get tool decision (JSON)
        LLM-->>SM: {tool, confidence, reasoning}

        alt confidence ≥ 0.7
            SM->>TR: DECIDING → EXECUTING
            TR->>TR: Execute tool with timing
            TR-->>SM: ToolResult
            SM->>VL: EXECUTING → VALIDATING
            VL-->>SM: Validation result
            SM->>RF: VALIDATING → REFLECTING
            RF-->>SM: Accept / Retry / Refine

            alt Accept
                SM->>MEM: REFLECTING → COMPLETED
                MEM->>MEM: Index → Embed → Store → Sync
                MEM-->>CLI: Response
            else Retry
                SM->>LLM: REFLECTING → RETRYING → DECIDING
            end
        else confidence < 0.7
            SM->>LLM: Fallback to "answer" tool
        end

    else Complex Query
        EO->>PL: Decompose into subtasks
        PL-->>EO: [subtask₁, subtask₂, ..., subtaskₙ]
        loop Each subtask
            EO->>LLM: Process subtask
            LLM->>TR: Execute
            TR-->>EO: Subtask result
        end
        EO-->>CLI: Merged response

    else Multi-Agent Query
        EO->>EO: Route to Agent Coordinator
        Note over EO: See Multi-Agent Flow

    else Autonomous Goal
        EO->>EO: Route to Workflow Engine
        Note over EO: See Workflow Flow
    end

    EB->>EB: Emit events throughout
    CLI->>User: Formatted response panel
```

### Memory Indexing Pipeline

```mermaid
flowchart LR
    A["Raw Interaction<br/>(query + response)"] --> B["MemoryProcessor<br/>classify, tag, score"]
    B --> C["Markdown Document<br/>structured with frontmatter"]
    C --> D["EmbeddingEngine<br/>text → vector"]
    D --> E{"Vector Store"}
    E -->|dev| F["JSON Store<br/>cosine similarity"]
    E -->|prod| G["ChromaDB<br/>optimized ANN"]
    C --> H["Google Drive Sync<br/>(optional)"]
    
    I["Recall Query"] --> J["SemanticRetriever"]
    J --> K["Embed query"]
    K --> E
    E --> L["Rank by<br/>similarity × 0.6<br/>importance × 0.2<br/>recency × 0.2"]
    L --> M["Top-K Results"]

    style A fill:#a855f7,stroke:#7c3aed,color:#fff
    style E fill:#f59e0b,stroke:#d97706,color:#fff
    style M fill:#22c55e,stroke:#16a34a,color:#fff
```

---

## Module Deep Dive

### Executive Layer

**`app/executive/orchestrator.py`** — The top-level intelligence layer that classifies incoming requests and routes them to the optimal execution path.

| Route | Trigger | Handler |
|---|---|---|
| `direct` | Simple factual questions | Agent Core (single tool) |
| `agent` | Domain-specific tasks | Agent Coordinator (specialist selection) |
| `parallel` | Complex analysis | Agent Coordinator (multi-agent merge) |
| `critique` | Quality-sensitive tasks | Agent Coordinator (specialist + Critic) |
| `workflow` | Multi-step autonomous goals | Workflow Engine |
| `browser` | Web URLs or scraping | Browser Agent |

Intent classification uses keyword analysis and complexity estimation to score queries across dimensions: factual, analytical, creative, technical, and web.

---

### Model Orchestration

**`app/model_orchestration/`** — Intelligent hybrid model routing that dynamically assigns the best available model to each agent and task.

```mermaid
flowchart TB
    subgraph Discovery
        D1["Scan Ollama<br/>(local models)"]
        D2["Check OpenAI<br/>(API key)"]
        D3["Check Groq<br/>(API key)"]
        D4["Check Anthropic<br/>(API key)"]
        D5["Check HuggingFace<br/>(API key)"]
    end

    subgraph Capability["Capability Scoring"]
        C1["Reasoning Score"]
        C2["Coding Score"]
        C3["Analysis Score"]
        C4["Speed Score"]
        C5["Context Window"]
    end

    subgraph Hardware["Hardware Analysis"]
        H1["VRAM Detection"]
        H2["RAM Available"]
        H3["CPU Cores"]
        H4["Model Size Filter"]
    end

    subgraph Assignment["Agent Assignment"]
        A1["Researcher → best reasoning"]
        A2["Coder → best coding"]
        A3["Analyst → best analysis"]
        A4["Critic → best reasoning"]
        A5["Default → balanced"]
    end

    subgraph Fallback["Fallback Chains"]
        F1["Primary Model"]
        F2["Secondary Model"]
        F3["Tertiary Model"]
        F4["Emergency Fallback"]
        F1 -->|fail| F2 -->|fail| F3 -->|fail| F4
    end

    Discovery --> Capability
    Hardware --> Capability
    Capability --> Assignment
    Assignment --> Fallback
```

**Key components:**

| File | Class | Responsibility |
|---|---|---|
| `discovery.py` | `DiscoveryEngine` | Auto-discover available models across all providers |
| `capability_engine.py` | `CapabilityEngine` | Score each model's capabilities (reasoning, coding, speed, etc.) |
| `hardware_analyzer.py` | `HardwareAnalyzer` | Detect VRAM, RAM, CPU — filter models that won't fit |
| `fallback_router.py` | `FallbackRouter` | Build ordered fallback chains with circuit breakers |
| `orchestrator.py` | `ModelOrchestrator` | Coordinate all above into agent → model assignments |

---

### Agent Core

**`app/agent.py`** — The central orchestrator that processes each query through a multi-step reasoning pipeline with self-correction.

**Processing pipeline:**
1. **Preprocess** — Expand abbreviations, normalize query
2. **Build context** — Retrieve session history for conversational awareness
3. **Check memory** — Direct recall for "remember" queries
4. **Analyze complexity** — Simple vs. complex classification
5. **Plan** (if complex) — Decompose into subtask chains
6. **LLM Decision** — Structured JSON: `{tool, confidence, reasoning}`
7. **Execute** — Run selected tool with timing and error handling
8. **Validate** — Check result length, relevance, coherence
9. **Reflect** — Self-evaluate quality; retry or accept
10. **Store** — Persist to structured memory with session linkage

---

### Multi-Agent System

**`app/agents/`** — Four domain-specialized agents coordinated by a routing system.

```mermaid
flowchart TB
    Q["Incoming Query"] --> AC["Agent Coordinator"]
    
    AC --> MODE{"Execution Mode?"}
    
    MODE -->|single| BEST["Route to Best Agent"]
    MODE -->|parallel| PAR["Run All Relevant Agents"]
    MODE -->|critique| CRIT["Agent + Critic Review"]
    
    BEST --> RS["🔬 Researcher<br/><i>Facts, knowledge,<br/>literature</i>"]
    BEST --> CD["💻 Coder<br/><i>Code generation,<br/>debugging, algorithms</i>"]
    BEST --> AN["📊 Analyst<br/><i>Comparisons, trends,<br/>data analysis</i>"]
    
    PAR --> RS
    PAR --> CD
    PAR --> AN
    PAR --> MERGE["Merge Results<br/><i>LLM synthesis</i>"]
    
    CRIT --> RS
    CRIT --> CD
    CRIT --> AN
    RS --> CR["🔍 Critic<br/><i>Quality evaluation,<br/>accuracy scoring</i>"]
    CD --> CR
    AN --> CR
    
    CR --> VERDICT{"Quality ≥ 7/10?"}
    VERDICT -->|Yes| ACCEPT["Accept Response"]
    VERDICT -->|No| REVISE["Revise & Retry"]

    style Q fill:#a855f7,stroke:#7c3aed,color:#fff
    style AC fill:#3b82f6,stroke:#2563eb,color:#fff
    style CR fill:#ef4444,stroke:#dc2626,color:#fff
```

| Agent | Domain Expertise | System Prompt Focus |
|---|---|---|
| **Researcher** | Facts, knowledge, literature review | Accuracy, citations, comprehensive coverage |
| **Coder** | Code generation, debugging, algorithms | Clean code, best practices, explanations |
| **Analyst** | Comparisons, trends, data interpretation | Structured analysis, pros/cons, data-driven |
| **Critic** | Quality evaluation, accuracy review | Scoring (1-10), identifying gaps, improvement suggestions |

---

### Reasoning Engine

**`app/reasoning/`** — The intelligence layer that makes tool selection, self-evaluation, and planning decisions.

| Module | Responsibility |
|---|---|
| `llm.py` | Prompts the LLM for structured JSON tool decisions with confidence scores |
| `reflection.py` | Self-evaluates responses: useful? relevant? sufficient? Decides accept/retry/refine |
| `planner.py` | Decomposes complex queries into ordered subtask chains with dependencies |
| `policy.py` | Reasoning presets that tune confidence thresholds and retry behavior |

**Reasoning Policies:**

| Policy | Confidence Threshold | Max Retries | Use Case |
|---|---|---|---|
| `balanced` | 0.7 | 2 | General-purpose (default) |
| `thorough` | 0.8 | 3 | Research, accuracy-critical tasks |
| `fast` | 0.5 | 1 | Quick answers, low-stakes queries |
| `cautious` | 0.9 | 3 | Safety-critical, high-importance tasks |

---

### Memory Pipeline

**`app/memory/`** — A full semantic memory system with embeddings, vector search, and cloud sync.

| Module | Class | Responsibility |
|---|---|---|
| `store.py` | `StructuredMemory` | Pydantic-validated storage, session history, keyword search |
| `processor.py` | `MemoryProcessor` | Classify, tag, score interactions → markdown documents |
| `embeddings.py` | `EmbeddingEngine` | Multi-provider text → vector conversion |
| `vectorstore.py` | `VectorStore` | Cosine similarity search (JSON dev / ChromaDB prod) |
| `retrieval.py` | `SemanticRetriever` | Weighted ranking: `similarity×0.6 + importance×0.2 + recency×0.2` |
| `compression.py` | — | Tag grouping, time-decay, LLM summarization |
| `context.py` | `ContextBuilder` | Build conversational context from session history |
| `schemas.py` | — | Pydantic schemas for memory documents |
| `gdrive.py` | `MemorySyncManager` | Google Drive upload via service account (local fallback) |
| `advanced.py` | `MemorySystem` | High-level façade coordinating all memory subsystems |

**Embedding Providers:**

| Provider | Dimensions | Requires |
|---|---|---|
| Ollama (`nomic-embed-text`) | 768 | Ollama running locally |
| OpenAI (`text-embedding-3-small`) | 1536 | `OPENAI_API_KEY` |
| TF-IDF (built-in) | 256 | Nothing (zero-dependency fallback) |

---

### Workflow Engine

**`app/workflow/`** — Autonomous multi-step goal execution with checkpointing and monitoring.

```mermaid
flowchart TB
    GOAL["🎯 User Goal<br/><i>'Research AI trends<br/>and summarize'</i>"] --> PLAN["Recursive Planner<br/><i>Decompose goal into steps</i>"]
    
    PLAN --> STEPS["Execution Steps"]
    
    STEPS --> S1["Step 1: Research"]
    STEPS --> S2["Step 2: Analyze"]
    STEPS --> S3["Step 3: Synthesize"]
    STEPS --> S4["Step 4: Summarize"]
    
    S1 --> EXEC["Autonomous Executor"]
    S2 --> EXEC
    S3 --> EXEC
    S4 --> EXEC
    
    EXEC --> MON["Execution Monitor<br/><i>Progress, timing, health</i>"]
    EXEC --> CP["Checkpoint Manager<br/><i>Save state after each step</i>"]
    
    CP --> RESUME["Resume from<br/>checkpoint on failure"]
    
    EXEC --> RESULT["Workflow Result<br/><i>Final output + metadata</i>"]

    style GOAL fill:#a855f7,stroke:#7c3aed,color:#fff
    style RESULT fill:#22c55e,stroke:#16a34a,color:#fff
```

| Module | Class | Responsibility |
|---|---|---|
| `engine.py` | `WorkflowEngine` | High-level API: submit goals, list workflows, resume |
| `executor.py` | `AutonomousExecutor` | Execute multi-step plans with retry and error recovery |
| `planner.py` | `RecursivePlanner` | LLM-powered goal → step decomposition |
| `checkpoint.py` | `CheckpointManager` | Persist execution state for resume-on-failure |
| `monitor.py` | `ExecutionMonitor` | Track progress, timing, and health metrics |
| `models.py` | `WorkflowGoal` / `WorkflowResult` | Data models for goal definitions and results |

---

### Cognitive Optimization (Phase 6)

**`app/cognitive/`** — Adaptive AI systems that learn from experience, optimize strategies, and build semantic knowledge structures.

```mermaid
flowchart TB
    META["🧬 MetaLearningAgent<br/><i>Supervisor</i>"]
    
    META --> ME["Memory Evolution<br/><i>Decay, reinforcement,<br/>semantic anchors</i>"]
    META --> FA["Failure Analyzer<br/><i>Pattern detection,<br/>recovery strategies</i>"]
    META --> SO["Strategy Optimizer<br/><i>Tool/persona/policy<br/>learning</i>"]
    META --> KG["Knowledge Graph<br/><i>Concept relationships,<br/>graph-enhanced retrieval</i>"]
    META --> RA["Reflection Analytics<br/><i>Quality trends,<br/>performance tracking</i>"]
    META --> AR["Autonomous Reflector<br/><i>Self-review,<br/>improvement plans</i>"]
    
    META --> CYCLE["Optimization Cycle<br/><i>Every N queries</i>"]
    CYCLE --> REPORT["Cognitive Health Report<br/><i>Dashboard + recommendations</i>"]

    style META fill:#ef4444,stroke:#dc2626,color:#fff
    style CYCLE fill:#f59e0b,stroke:#d97706,color:#fff
```

| Module | Class | What it Learns |
|---|---|---|
| `memory_evolution.py` | `MemoryEvolution` | Which memories remain important over time (decay + reinforcement) |
| `failure_analysis.py` | `FailureAnalyzer` | Recurring failure patterns and which recovery actions work |
| `strategy_optimizer.py` | `StrategyOptimizer` | Best tool/persona/policy combinations per query type |
| `knowledge_graph.py` | `KnowledgeGraph` | Semantic concept relationships (`related_to`, `part_of`, `causes`) |
| `reflection_analytics.py` | `ReflectionAnalytics` | Quality score trends and reflection effectiveness |
| `autonomous_reflection.py` | `AutonomousReflector` | Self-initiated review cycles with improvement plans |
| `meta_agent.py` | `MetaLearningAgent` | Orchestrates all cognitive subsystems in optimization cycles |

---

### Infrastructure

**`app/core/`** — 14 infrastructure modules providing the foundational services.

| Module | Class | Responsibility |
|---|---|---|
| `registry.py` | `ToolRegistry`, `Tool` | Register, discover, and execute tools with timing and metadata |
| `events.py` | `EventBus`, `Event` | Decoupled pub/sub event system for cross-component communication |
| `state_machine.py` | `AgentStateMachine` | 11-state FSM with validated transitions |
| `metrics.py` | `MetricsCollector` | Track latency, success rates, tool usage, token counts |
| `personas.py` | `PersonaManager` | 5 personality presets (default, research, coder, analyst, concise) |
| `session.py` | `SessionManager` | Session lifecycle, context window management |
| `graph.py` | `ExecutionGraph` | Visual reasoning chain graphs |
| `preprocessor.py` | `QueryPreprocessor` | Abbreviation expansion, query normalization |
| `validator.py` | `ResultValidator` | Output quality checks (length, relevance, coherence) |
| `prompts.py` | `PromptManager` | Versioned prompt template management |
| `retry.py` | `RetryPolicy` | Configurable retry with exponential backoff |
| `task_queue.py` | `TaskQueue` | Priority-based async task scheduling |
| `knowledge.py` | `KnowledgeProvider` | External knowledge source integration |
| `executor.py` | `AsyncExecutor` | Thread-pool based parallel execution |

### Voice Agent & Desktop UI (Phase 7)

**`app/voice/`** — 5 modules forming the voice-controlled assistant layer.

| Module | Class | Responsibility |
|---|---|---|
| `listener.py` | `MicrophoneListener` | Mic capture with energy-based VAD; push-to-talk, continuous, wake word modes |
| `transcriber.py` | `WhisperTranscriber` | Local Whisper STT with lazy model loading and confidence scoring |
| `speaker.py` | `VoiceSpeaker` | Queue-based pyttsx3 TTS with sentence splitting and interruption |
| `commander.py` | `VoiceCommander` | Intent parsing (40+ patterns) and routing to all agent subsystems |
| `agent.py` | `VoiceAgent` | Pipeline coordinator: Mic → STT → Commander → TTS with event callbacks |

**`app/ui/`** — 3 modules providing the desktop application.

| Module | Class | Responsibility |
|---|---|---|
| `theme.py` | *(constants)* | Dark theme palette, typography, spacing, status colors |
| `widgets.py` | `ChatBubble`, `VoiceButton`, `MetricCard`, etc. | 7 reusable CustomTkinter widgets with animations |
| `app.py` | `AgentDesktopApp` | Main window with sidebar, chat area, voice input, cognitive panel |

---

## State Machine

The agent operates through a finite state machine with 11 states and validated transitions:

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> PREPROCESSING
    PREPROCESSING --> PLANNING
    PREPROCESSING --> DECIDING
    PLANNING --> EXECUTING
    PLANNING --> DECIDING
    DECIDING --> EXECUTING
    DECIDING --> AWAITING_INPUT
    EXECUTING --> VALIDATING
    VALIDATING --> REFLECTING
    VALIDATING --> COMPLETED
    VALIDATING --> RETRYING
    REFLECTING --> COMPLETED
    REFLECTING --> RETRYING
    RETRYING --> DECIDING
    RETRYING --> EXECUTING
    COMPLETED --> IDLE
    FAILED --> IDLE
    AWAITING_INPUT --> IDLE
    AWAITING_INPUT --> COMPLETED

    IDLE --> FAILED
    PREPROCESSING --> FAILED
    PLANNING --> FAILED
    DECIDING --> FAILED
    EXECUTING --> FAILED
    VALIDATING --> FAILED
    REFLECTING --> FAILED
```

---

## Features by Phase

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

### Phase 5 — Autonomous Execution
- **Workflow Engine** — submit natural language goals for autonomous execution
- **Recursive Planner** — LLM decomposes goals into ordered step chains
- **Checkpoint System** — persist state after each step, resume on failure
- **Browser Agent** — Playwright (or requests fallback) for web scraping
- **Executive Orchestrator** — top-level intent classification and routing

### 17 Architectural Expansions
- Multi-model support (5 providers), async executor, state machine (11 states)
- Persona system (5 personalities), metrics collector, event bus
- Retry policies, task queue, prompt versioning, knowledge providers
- Benchmarking framework, safety system, execution graphs

### Phase 6 — Cognitive Optimization
- **Memory Evolution** — dynamic importance decay, reinforcement on recall, semantic anchors
- **Failure Analyzer** — track hallucinations, empty results, low confidence; learn recovery patterns
- **Strategy Optimizer** — learn best tool/persona/policy per query type from historical outcomes
- **Knowledge Graph** — concept nodes with `related_to`, `part_of`, `causes` edges; graph-enhanced retrieval
- **Reflection Analytics** — track reflection quality trends, measure self-evaluation effectiveness
- **Autonomous Reflector** — self-initiated review cycles with improvement plans
- **Meta-Learning Agent** — supervisor that orchestrates all cognitive subsystems

### Phase 7 — Voice Agent & Desktop UI *(current)*
- **Voice Agent Commander** — top-level controller that commands all agents via natural language
- **Whisper STT** — local speech-to-text (offline, no API costs)
- **pyttsx3 TTS** — local text-to-speech using OS-native engine
- **Intent Parser** — 40+ regex patterns mapping spoken commands to subsystem actions
- **Microphone Listener** — energy-based VAD with push-to-talk, continuous, and wake word modes
- **CustomTkinter Desktop UI** — dark-themed app with chat, sidebar, cognitive panel, voice button
- **Event-Driven UI** — voice agent events update the UI in real-time via callbacks

### Model Orchestration *(cross-cutting)*
- **Discovery Engine** — auto-detect local Ollama models + probe cloud API availability
- **Capability Engine** — score 15+ model families across reasoning, coding, analysis, speed
- **Hardware Analyzer** — detect VRAM/RAM/CPU, filter models that won't fit
- **Fallback Router** — ordered fallback chains with circuit breakers and health tracking

---

## Quick Start

### Prerequisites

- **Python 3.14+**
- **Ollama** installed and running (for local LLM inference)

### Installation

```bash
# Clone the repository
git clone https://github.com/your-username/ai-agent-system.git
cd ai-agent-system

# Create a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Pull a model (first time only)
ollama pull qwen3.6

# Start Ollama
ollama serve

# Run the agent
python app/main.py
```

### Optional Dependencies

```bash
# For ChromaDB vector store (production)
pip install chromadb

# For browser automation
pip install playwright
playwright install chromium

# For cloud model providers
pip install openai anthropic groq

# For Google Drive sync
pip install google-api-python-client google-auth
```

---

## Configuration

All settings are centralized in `app/config.py`:

| Setting | Default | Description |
|---|---|---|
| `LLM_MODEL` | `qwen3.6` | Default language model |
| `LLM_PROVIDER` | `ollama` | LLM provider (ollama, openai, groq, anthropic, huggingface) |
| `LLM_TEMPERATURE` | `0.3` | Generation temperature |
| `LLM_STREAM` | `True` | Enable token streaming |
| `CONFIDENCE_THRESHOLD` | `0.7` | Minimum confidence for tool execution |
| `MAX_REASONING_STEPS` | `5` | Maximum reasoning loop iterations |
| `MAX_RETRY_ATTEMPTS` | `2` | Maximum retry attempts per query |
| `DEFAULT_PERSONA` | `default` | Starting persona |
| `DEFAULT_REASONING_POLICY` | `balanced` | Starting reasoning policy |
| `VECTOR_STORE_BACKEND` | `auto` | Vector store (auto, json, chromadb) |
| `EMBEDDING_PROVIDER` | `auto` | Embedding provider (auto, ollama, openai, tfidf) |
| `MEMORY_AUTO_INDEX` | `True` | Auto-index every interaction into vector store |
| `SEMANTIC_WEIGHT` | `0.6` | Retrieval ranking: semantic similarity weight |
| `IMPORTANCE_WEIGHT` | `0.2` | Retrieval ranking: importance score weight |
| `RECENCY_WEIGHT` | `0.2` | Retrieval ranking: recency weight |
| `MEMORY_DECAY_RATE` | `0.05` | Importance loss per day |
| `AUTO_OPTIMIZATION_INTERVAL` | `50` | Run cognitive optimization every N queries |

---

## CLI Commands

| Command | Description |
|---|---|
| `help` | Show all commands |
| `tools` | Show registered tools with safety indicators |
| `memory` | Show recent memory entries |
| `session` | Show session info |
| `persona <name>` | Switch persona (default / research / coder / analyst / concise) |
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
| `cognitive` | Cognitive health dashboard |
| `optimize` | Run cognitive optimization cycle |
| `failures` | Failure analysis summary |
| `strategies` | Learned strategy performance |
| `cognitive-report` | Full cognitive optimization report |
| `ui` | Launch desktop UI with voice control |
| `voice` | Enable voice mode in terminal |
| `screenshot` | Take a screenshot |
| `sysinfo` | Show system info (CPU, RAM, battery, disk) |
| `launch <app>` | Launch an application (e.g., `launch chrome`) |
| `desktop` | Show desktop automation status |
| `telegram` | Start Telegram bot |

---

## Example Interactions

```
❯ What is machine learning?                 # → search tool → Wikipedia
❯ Calculate 25 * 4 + 10                     # → calculate tool → 110
❯ delegate What is deep learning?           # → Researcher agent + Critic
❯ team compare Python vs Java for AI        # → multi-agent parallel merge
❯ goal Research AI trends and summarize     # → autonomous workflow (plan → execute → checkpoint)
❯ browse https://python.org                 # → browser agent scrape
❯ models                                    # → model orchestration matrix
❯ recall machine learning                   # → semantic memory search (vector similarity)
❯ persona research                          # → switch to research personality
❯ model ollama llama3                       # → hot-swap model at runtime
❯ knowledge                                 # → memory pipeline stats
❯ executive                                 # → orchestrator routing stats
❯ cognitive                                 # → brain health dashboard
❯ optimize                                  # → self-improvement cycle
❯ ui                                        # → launch desktop app with voice
❯ voice                                     # → enter voice mode (push-to-talk)
❯ open chrome                               # → launch Chrome browser
❯ screenshot                                # → take a full-screen screenshot
❯ sysinfo                                   # → CPU, RAM, disk, battery status
❯ telegram                                  # → start Telegram bot
❯ battery                                   # → check battery level
```

---

## Running Tests

```bash
# Run all 155 tests
python -m pytest tests/ -v

# Specific test suites
python -m pytest tests/test_registry.py -v           # Tool registry
python -m pytest tests/test_calculator.py -v          # Calculator tool
python -m pytest tests/test_preprocessor.py -v        # Query preprocessing
python -m pytest tests/test_memory.py -v              # Structured memory
python -m pytest tests/test_new_systems.py -v         # Core infrastructure
python -m pytest tests/test_phase3_memory.py -v       # Semantic memory pipeline
python -m pytest tests/test_phase4_agents.py -v       # Multi-agent system
python -m pytest tests/test_phase5_workflow.py -v     # Workflow engine
python -m pytest tests/test_model_orchestration.py -v # Model orchestration
python -m pytest tests/test_phase6_cognitive.py -v    # Cognitive optimization
python -m pytest tests/test_phase8_desktop.py -v     # Desktop automation
python -m pytest tests/test_phase8_telegram.py -v    # Telegram bot
```

---

## Technologies

| Technology | Purpose |
|---|---|
| **Python 3.14** | Core runtime |
| **Ollama + Qwen3.6** | Default local LLM (auto-discovered, hot-swappable) |
| **Pydantic v2** | Data validation, schemas, and settings |
| **Rich** | Terminal UI (panels, tables, spinners, markdown rendering) |
| **Playwright** | Browser automation (optional, fallback to `requests`) |
| **ChromaDB** | Production vector store (optional, fallback to JSON) |
| **Google Drive API** | Cloud memory sync (optional, fallback to local filesystem) |
| **pytest** | Test framework (280 cases, 12 test files) |
| **python-dateutil** | Timezone-aware datetime handling |
| **pyautogui** | Desktop mouse/keyboard automation |
| **pygetwindow** | Window management |
| **psutil** | System resource monitoring |
| **pyperclip** | Clipboard access |
| **python-telegram-bot** | Telegram bot integration |

---

## Project Structure

```
ai-agent-system/
├── app/
│   ├── main.py                   # Rich CLI entrypoint (936 lines)
│   ├── agent.py                  # Core reasoning orchestrator (468 lines)
│   ├── config.py                 # Centralized configuration
│   ├── provider.py               # Model switching singleton
│   │
│   ├── executive/                # Top-level intent routing
│   │   └── orchestrator.py       #   ExecutiveOrchestrator
│   │
│   ├── model_orchestration/      # Intelligent model routing
│   │   ├── orchestrator.py       #   ModelOrchestrator
│   │   ├── discovery.py          #   Auto-discover models (Ollama + cloud)
│   │   ├── capability_engine.py  #   Score model capabilities
│   │   ├── hardware_analyzer.py  #   Detect VRAM/RAM/CPU constraints
│   │   └── fallback_router.py    #   Fallback chains + circuit breakers
│   │
│   ├── agents/                   # Multi-agent system
│   │   ├── coordinator.py        #   AgentCoordinator (routing + modes)
│   │   ├── base.py               #   BaseSpecialist abstract class
│   │   ├── researcher.py         #   Researcher agent
│   │   ├── coder.py              #   Coder agent
│   │   ├── critic.py             #   Critic agent
│   │   ├── analyst.py            #   Analyst agent
│   │   └── protocols.py          #   AgentTask, AgentMessage, AgentCapability
│   │
│   ├── reasoning/                # Intelligence layer
│   │   ├── llm.py                #   LLM Decision Engine (JSON tool decisions)
│   │   ├── reflection.py         #   Self-evaluation & retry logic
│   │   ├── planner.py            #   Dynamic task decomposition
│   │   └── policy.py             #   Reasoning policy presets
│   │
│   ├── memory/                   # Persistent semantic memory
│   │   ├── store.py              #   StructuredMemory (Pydantic + sessions)
│   │   ├── advanced.py           #   MemorySystem (high-level façade)
│   │   ├── processor.py          #   Classify, tag, score → markdown docs
│   │   ├── embeddings.py         #   Multi-provider embedding engine
│   │   ├── vectorstore.py        #   JSON / ChromaDB vector store
│   │   ├── retrieval.py          #   Weighted semantic retrieval
│   │   ├── compression.py        #   Memory compression & summarization
│   │   ├── context.py            #   Conversational context builder
│   │   ├── schemas.py            #   Memory document schemas
│   │   └── gdrive.py             #   Google Drive sync manager
│   │
│   ├── workflow/                 # Autonomous execution
│   │   ├── engine.py             #   WorkflowEngine (submit goals, resume)
│   │   ├── executor.py           #   AutonomousExecutor
│   │   ├── planner.py            #   Recursive goal decomposition
│   │   ├── checkpoint.py         #   Checkpoint & resume system
│   │   ├── monitor.py            #   Execution progress monitor
│   │   └── models.py             #   WorkflowGoal, WorkflowResult
│   │
│   ├── cognitive/                # Phase 6: Cognitive optimization
│   │   ├── meta_agent.py         #   MetaLearningAgent (supervisor)
│   │   ├── memory_evolution.py   #   Importance decay & reinforcement
│   │   ├── failure_analysis.py   #   Failure pattern learning
│   │   ├── strategy_optimizer.py #   Tool/persona/policy optimization
│   │   ├── knowledge_graph.py    #   Semantic concept graph
│   │   ├── reflection_analytics.py # Quality trend tracking
│   │   └── autonomous_reflection.py # Self-initiated review cycles
│   │
│   ├── voice/                   # Phase 7: Voice agent
│   │   ├── listener.py          #   MicrophoneListener (VAD, push-to-talk)
│   │   ├── transcriber.py       #   WhisperTranscriber (local STT)
│   │   ├── speaker.py           #   VoiceSpeaker (pyttsx3 TTS)
│   │   ├── commander.py         #   VoiceCommander (intent parsing, routing)
│   │   └── agent.py             #   VoiceAgent (pipeline coordinator)
│   │
│   ├── ui/                      # Phase 7: Desktop UI
│   │   ├── theme.py             #   Dark theme constants
│   │   ├── widgets.py           #   7 custom widgets (ChatBubble, VoiceButton, etc.)
│   │   └── app.py               #   AgentDesktopApp (CustomTkinter)
│   │
│   ├── desktop/                 # Phase 8: Desktop automation
│   │   ├── automation.py        #   DesktopAutomation (mouse/keyboard)
│   │   ├── windows.py           #   WindowManager (focus, minimize, resize)
│   │   ├── launcher.py          #   AppLauncher (17+ built-in apps)
│   │   ├── email_agent.py       #   EmailAgent (IMAP/SMTP)
│   │   ├── file_ops.py          #   FileOperations (list, search, organize)
│   │   ├── screenshot.py        #   ScreenCapture (full/region/window)
│   │   ├── system_info.py       #   SystemMonitor (CPU, RAM, battery, disk)
│   │   └── clipboard.py         #   ClipboardManager (get/set/history)
│   │
│   ├── telegram/                # Phase 8: Telegram bot
│   │   ├── bot.py               #   AgentTelegramBot (15+ commands)
│   │   └── voice_handler.py     #   TelegramVoiceHandler (OGG→WAV→Whisper)
│   │
│   ├── models/                   # LLM provider integrations
│   │   ├── model_manager.py      #   ModelManager (provider registry)
│   │   ├── base.py               #   BaseModel, ModelConfig
│   │   ├── ollama_model.py       #   Ollama provider
│   │   ├── openai_model.py       #   OpenAI provider
│   │   ├── groq_model.py         #   Groq provider
│   │   ├── anthropic_model.py    #   Anthropic provider
│   │   └── huggingface_model.py  #   HuggingFace provider
│   │
│   ├── browser/                  # Web automation
│   │   ├── agent.py              #   BrowserAgent (Playwright/requests)
│   │   └── actions.py            #   Browser action definitions
│   │
│   ├── core/                     # 14 infrastructure modules
│   │   ├── registry.py           #   ToolRegistry, Tool
│   │   ├── events.py             #   EventBus (pub/sub)
│   │   ├── state_machine.py      #   AgentStateMachine (11 states)
│   │   ├── metrics.py            #   MetricsCollector
│   │   ├── personas.py           #   PersonaManager (5 presets)
│   │   ├── session.py            #   SessionManager
│   │   ├── graph.py              #   ExecutionGraph
│   │   ├── preprocessor.py       #   QueryPreprocessor
│   │   ├── validator.py          #   ResultValidator
│   │   ├── prompts.py            #   PromptManager (versioned templates)
│   │   ├── retry.py              #   RetryPolicy (exponential backoff)
│   │   ├── task_queue.py         #   TaskQueue (priority-based)
│   │   ├── knowledge.py          #   KnowledgeProvider
│   │   └── executor.py           #   AsyncExecutor (thread-pool)
│   │
│   ├── tools/                    # Built-in tools
│   │   ├── search.py             #   Wikipedia search
│   │   ├── answer.py             #   LLM direct answer
│   │   ├── summarize.py          #   Text summarization
│   │   └── calculator.py         #   Math evaluation (safe)
│   │
│   ├── plugins/                  # Dynamic tool loading
│   │   ├── loader.py             #   PluginManager
│   │   └── example_plugin.py     #   Example plugin template
│   │
│   ├── streaming/                # Token streaming
│   │   └── streamer.py           #   StreamingHandler
│   │
│   └── observability/            # Logging & tracing
│       └── logger.py             #   setup_logging, ExecutionTracer
│
├── tests/                        # 155 test cases (10 files)
│   ├── test_registry.py          #   Tool registry tests
│   ├── test_calculator.py        #   Calculator tests
│   ├── test_preprocessor.py      #   Query preprocessing tests
│   ├── test_memory.py            #   Structured memory tests
│   ├── test_new_systems.py       #   Core infrastructure tests
│   ├── test_phase3_memory.py     #   Semantic memory pipeline tests
│   ├── test_phase4_agents.py     #   Multi-agent system tests
│   ├── test_phase5_workflow.py   #   Workflow engine tests
│   ├── test_model_orchestration.py # Model orchestration tests
│   └── test_phase6_cognitive.py  #   Cognitive optimization tests
│
├── docs/                         # Phase documentation
│   ├── architecture.md           #   Architecture deep-dive
│   ├── phase_1.md                #   Phase 1 details
│   ├── phase_2.md                #   Phase 2 details
│   ├── phase_3.md                #   Phase 3 memory architecture
│   ├── phase_4.md                #   Phase 4 multi-agent system
│   └── phase_5.md                #   Phase 5 autonomous execution
│
├── prompts/                      # Versioned prompt templates
├── data/                         # Runtime data (memory, logs, vectors)
│   ├── memory/                   #   Markdown docs, vector indices
│   ├── logs/                     #   Agent logs & execution traces
│   ├── cognitive/                #   Failure logs, knowledge graph, strategies
│   └── benchmarks/               #   Performance benchmarks
│
├── benchmarks/                   # Benchmarking framework
├── PROJECT_CONTEXT.md            # Full project context & file map
├── GETTING_STARTED.md            # Setup & test guide
├── FEATURES.md                   # Complete feature checklist
├── requirements.txt              # Python dependencies
└── new_phases.md                 # Phase 6 & 7 roadmap
```

---

## Documentation

| Document | Contents |
|---|---|
| [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) | Full project context, file map, architecture decisions |
| [GETTING_STARTED.md](GETTING_STARTED.md) | Setup guide, test cases, sample outputs, configuration |
| [FEATURES.md](FEATURES.md) | Complete feature checklist (every feature across all phases) |
| [docs/architecture.md](docs/architecture.md) | Architecture deep-dive |
| [docs/phase_1.md](docs/phase_1.md) | Phase 1 — Architectural Foundation |
| [docs/phase_2.md](docs/phase_2.md) | Phase 2 — Intelligent Reasoning |
| [docs/phase_3.md](docs/phase_3.md) | Phase 3 — Memory Architecture |
| [docs/phase_4.md](docs/phase_4.md) | Phase 4 — Multi-Agent System |
| [docs/phase_5.md](docs/phase_5.md) | Phase 5 — Autonomous Execution |
| [docs/phase_6.md](docs/phase_6.md) | Phase 6 — Cognitive Optimization & Meta-Learning |
| [new_phases.md](new_phases.md) | Phase 6 & 7 Roadmap |

---

## Roadmap

- [x] **Phase 1** — Architectural Foundation (tool registry, memory, CLI)
- [x] **Phase 2** — Intelligent Reasoning (confidence decisions, reflection, planning)
- [x] **17 Expansions** — Multi-model, async, personas, events, metrics, plugins, etc.
- [x] **Phase 3** — Persistent Semantic Memory (embeddings, vector store, retrieval, Drive sync)
- [x] **Phase 4** — Multi-Agent System (4 specialists, coordinator, critique loops)
- [x] **Phase 5** — Autonomous Execution (workflow engine, browser agent, executive orchestrator)
- [x] **Model Orchestration** — Intelligent hybrid model routing (discovery, capability scoring, hardware, fallback)
- [x] **Phase 6** — Cognitive Optimization (failure learning, knowledge graphs, meta-agent, self-improvement)
- [x] **Phase 7** — Voice Agent & Desktop UI (Whisper STT, pyttsx3 TTS, CustomTkinter dashboard, voice commander)
- [x] **Phase 8** — Desktop Automation & Telegram Bot (app launching, window management, screenshots, email, clipboard, system monitoring, remote Telegram control)

---

## Design Philosophy

1. **Built from scratch** — Every component is handwritten. No LangChain, no AutoGen, no framework wrappers. This is a learning project that demonstrates how agentic AI systems work at the fundamental level.

2. **Layered architecture** — Clean separation between interface, orchestration, execution, reasoning, memory, and infrastructure. Each layer can be understood, tested, and replaced independently.

3. **Confidence-driven decisions** — The agent never guesses. Every tool selection comes with a confidence score and explicit reasoning. Low confidence triggers fallback behavior, not blind execution.

4. **Self-correcting loops** — Reflection and validation aren't afterthoughts — they're first-class stages in the processing pipeline. The agent evaluates its own output and retries when quality is insufficient.

5. **Memory as a first-class citizen** — Interactions aren't just logged — they're classified, tagged, embedded into vector space, ranked by importance, and made retrievable through semantic search.

6. **Learning from experience** — Phase 6 introduces cognitive optimization where the agent learns which strategies work for which query types, tracks failure patterns, and evolves memory importance over time.

7. **Zero hard dependencies** — Every optional component (ChromaDB, Playwright, cloud APIs) has a zero-dependency fallback. The system runs fully locally with just Ollama.

---

<div align="center">

Built with 🧠 by [Aditya](https://github.com/tecsmurf)

</div>