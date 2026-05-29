# Phase 4 — Multi-Agent System

## Overview
Phase 4 introduces a **multi-agent architecture** with 4 specialized agents (Researcher, Coder, Critic, Analyst) and a Coordinator that orchestrates them. Queries can be routed to the best specialist, run across multiple agents in parallel, or evaluated through a critique loop.

## Components Built

### Inter-Agent Protocols (`agents/protocols.py`)
- **AgentMessage** — Structured messages between agents with sender/receiver, priority, threading support
- **AgentTask** — Task assignments with query, type, context, status tracking, confidence, and duration
- **AgentCapability** — Descriptor for what a specialist can do: role, specialties, preferred tools, thresholds

### Base Specialist (`agents/base.py`)
- Abstract `BaseSpecialist` class all specialists inherit from
- `can_handle(query)` — keyword-based confidence scoring for query routing
- `_call_llm(prompt)` — helper to call the LLM via the provider layer
- `_use_tool(tool_name, query)` — helper to execute registered tools
- Message logging for audit trails

### Specialist Agents

| Agent | File | Role | Specialties |
|-------|------|------|-------------|
| **Researcher** | `agents/researcher.py` | Information gathering | search, explain, define, facts, wikipedia |
| **Coder** | `agents/coder.py` | Code generation/debugging | python, javascript, algorithm, debug, implement |
| **Critic** | `agents/critic.py` | Quality evaluation | review, evaluate, improve, verify, validate |
| **Analyst** | `agents/analyst.py` | Data analysis/comparisons | compare, analyze, pros/cons, trade-off, recommend |

### Researcher Agent
- Searches Wikipedia first, then synthesizes via LLM
- Falls back to pure LLM knowledge if search is insufficient
- Context-aware: incorporates prior conversation context
- Confidence: 0.85 (search hit) / 0.65 (LLM fallback)

### Coder Agent
- Expert system prompt with clean-code standards
- Handles code generation, explanation, debugging
- Requests comments, edge case handling, best practices
- Confidence: 0.80

### Critic Agent
- Evaluates responses on a 1-10 quality scale
- Identifies strengths, weaknesses, missing elements
- Provides improved versions of responses
- Has `evaluate_response()` convenience method for other agents
- Confidence: 0.75

### Analyst Agent
- Structured analysis with clear sections
- Auto-detects math queries and uses calculator tool
- Pros/cons evaluation for comparison queries
- Data-driven observations with recommendations
- Confidence: 0.78

### Agent Coordinator (`agents/coordinator.py`)
The brain that orchestrates multi-agent workflows:

#### Execution Modes

| Mode | Description | When Used |
|------|-------------|-----------|
| **single** | Routes to the single best specialist | Simple, domain-specific queries |
| **parallel** | Runs multiple specialists, merges results via LLM | Complex, cross-domain queries |
| **critique** | Runs specialist + Critic evaluation | When quality assurance matters |
| **auto** | Smart mode — analyzes query to pick the best mode | Default mode |

#### Smart Auto-Routing
```
Query → Keyword Analysis
  ├─ "review/evaluate/critique" → critique mode
  ├─ "compare/versus/pros and cons" → parallel mode
  └─ default → single mode (best specialist)
```

#### Event Integration
Emits events through the EventBus:
- `AgentDelegatedEvent` — when a task is assigned to a specialist
- `AgentCompletedEvent` — when a specialist finishes (with confidence, duration)

## Data Flow

```
User: "delegate What is machine learning?"
  │
  ├── Coordinator._select_agent() → Researcher (score=0.9)
  │
  ├── AgentDelegatedEvent emitted
  │
  ├── ResearcherAgent.execute()
  │     → WikipediaSearch("machine learning")
  │     → LLM synthesis with search results
  │     → AgentTask(status=completed, confidence=0.85)
  │
  ├── CriticAgent.evaluate_response()  (critique mode)
  │     → Quality score, strengths, weaknesses
  │
  ├── AgentCompletedEvent emitted
  │
  └── CoordinatorResult(response, primary_agent, confidence, critique)
```

## New CLI Commands

| Command | Description |
|---------|-------------|
| `agents` | List all specialist agents with capabilities |
| `delegate <query>` | Route query to best specialist + critic evaluation |
| `team <query>` | Run multiple agents in parallel and merge results |

## Tests Added

18 new tests in `tests/test_phase4_agents.py`:

| Test Class | Tests | Covers |
|------------|-------|--------|
| TestProtocols | 3 | AgentMessage, AgentTask, AgentCapability creation |
| TestSpecialists | 7 | All 4 specialists: capabilities, can_handle routing, execution |
| TestCoordinator | 8 | Init, agent selection (3 domains), single/auto execution, stats, events |

## Files Created

| File | Size | Purpose |
|------|------|---------|
| `app/agents/__init__.py` | 120B | Package init |
| `app/agents/protocols.py` | 1.8KB | AgentMessage, AgentTask, AgentCapability models |
| `app/agents/base.py` | 2.8KB | Abstract BaseSpecialist class |
| `app/agents/researcher.py` | 2.5KB | Research & fact-finding specialist |
| `app/agents/coder.py` | 2.2KB | Code generation/debugging specialist |
| `app/agents/critic.py` | 2.5KB | Quality evaluation specialist |
| `app/agents/analyst.py` | 2.3KB | Analysis & comparison specialist |
| `app/agents/coordinator.py` | 8KB | Multi-agent orchestrator |
| `tests/test_phase4_agents.py` | 4.5KB | 18 test cases |
