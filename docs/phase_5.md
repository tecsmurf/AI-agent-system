# Phase 5 — Autonomous Execution & Real-World Interaction

> **Status: ✅ COMPLETE — Implemented 2026-05-27**

## Goal

Transform the runtime from a reactive AI system into an **autonomous execution engine** capable of interacting with real-world environments and executing complex multi-step workflows.

---

## Architecture

```
User Goal / Query
        ↓
┌─────────────────────────────────────────────┐
│        Executive Orchestrator               │
│  (Intent classification + smart routing)    │
├──────────┬──────────────┬───────────────────┤
│  Direct  │  Workflow    │  Browser          │
│  Route   │  Engine      │  Agent            │
│          │              │                   │
│  Agent   │  Recursive   │  Playwright /     │
│  Coord.  │  Planner     │  Requests         │
│          │     ↓        │                   │
│  Single/ │  Autonomous  │  Navigate /       │
│  Parallel│  Executor    │  Extract /        │
│  Critique│     ↓        │  Screenshot       │
│          │  Checkpoint  │                   │
│          │  Manager     │                   │
└──────────┴──────────────┴───────────────────┘
```

---

## What Was Built

### 1. Workflow Models (`app/workflow/models.py`)
- **WorkflowGoal** — High-level goal with priority, timeout, max steps
- **WorkflowStep** — Single executable step with dependencies, status tracking, retry count
- **WorkflowPlan** — Collection of steps with progress tracking (version for re-plans)
- **Checkpoint** — Serializable workflow state for crash recovery
- **WorkflowResult** — Final output with step summaries and confidence
- **WorkflowStatus** — 9-state lifecycle: pending → planning → running → reflecting → replanning → completed/failed/cancelled
- **StepStatus** — 5-state: pending → running → completed/failed/skipped

### 2. RecursivePlanner (`app/workflow/planner.py`)
- LLM-based goal decomposition into 2-6 executable steps
- 10 valid action types: search, answer, summarize, calculate, research, code, analyze, evaluate, browse, synthesize
- Dependency tracking between steps (`depends_on`)
- **Adaptive re-planning** — when steps fail, creates new plan accounting for completed work
- Robust JSON parsing with fallback plans

### 3. AutonomousExecutor (`app/workflow/executor.py`)
- Core execution loop: `goal → plan → [execute → reflect]* → synthesize → result`
- **Dependency resolution** — steps only execute when their dependencies are satisfied
- **Multi-backend dispatch** — routes step actions to agents (researcher, coder, analyst, critic) or tools (search, answer, summarize, calculate)
- **Re-planning on failure** — up to 3 retry attempts with new plans
- **Checkpoint saving** — after each step for crash recovery
- **Timeout enforcement** — stops execution if time limit exceeded
- **Result synthesis** — LLM-powered merge of all step results into final answer

### 4. CheckpointManager (`app/workflow/checkpoint.py`)
- Save workflow state to JSON files (`data/workflow/checkpoints/`)
- Restore plans and step results from checkpoints
- List available checkpoints for resume
- Cleanup of old checkpoints (configurable age)
- Delete on successful completion

### 5. ExecutionMonitor (`app/workflow/monitor.py`)
- Real-time workflow tracking with EventBus integration
- 3 new event types: `WorkflowStartedEvent`, `WorkflowStepEvent`, `WorkflowCompletedEvent`
- Active workflow tracking and completion history
- Duration tracking per step and total

### 6. BrowserAgent (`app/browser/agent.py`)
- **Dual backend**: Playwright (full browser automation) or requests (basic scraping)
- Actions: navigate, screenshot, extract text, extract links, scroll, fill forms
- **Natural language action parsing** — "go to https://..." automatically navigates
- Session memory with action history and replay support
- Browser action models: `BrowserAction`, `BrowserResult`, `BrowserSession`

### 7. ExecutiveOrchestrator (`app/executive/orchestrator.py`)
- **Top-level intelligence layer** sitting above everything
- **Intent classification** — analyzes queries to determine optimal route:
  - Browser signals → Browser Agent
  - Multi-step goals → Workflow Engine
  - Standard queries → Agent Coordinator
- **3 execution paths**: direct (coordinator), workflow (autonomous), browse (web)
- Statistics and execution history tracking
- Lazy-init browser agent for resource efficiency

---

## New CLI Commands

| Command | Description |
|---------|-------------|
| `goal <description>` | Start autonomous workflow with step-by-step plan execution |
| `browse <url>` | Navigate browser agent to scrape/extract from a webpage |
| `workflows` | List completed workflows and resumable checkpoints |
| `resume <id>` | Resume an interrupted/crashed workflow from checkpoint |
| `executive` | Show executive orchestrator stats and routing distribution |

---

## Files Created

```
app/workflow/
├── __init__.py
├── models.py          # WorkflowGoal, Step, Plan, Checkpoint, Result
├── planner.py         # RecursivePlanner with re-planning
├── executor.py        # AutonomousExecutor (core loop)
├── checkpoint.py      # CheckpointManager (crash recovery)
└── engine.py          # WorkflowEngine (high-level API)

app/browser/
├── __init__.py
├── actions.py         # BrowserAction, BrowserResult, BrowserSession
└── agent.py           # BrowserAgent (Playwright / requests)

app/executive/
├── __init__.py
└── orchestrator.py    # ExecutiveOrchestrator

tests/
└── test_phase5_workflow.py  # 29 tests
```

---

## Event Types Added

| Event | When |
|-------|------|
| `WorkflowStartedEvent` | Workflow execution begins |
| `WorkflowStepEvent` | Step starts or completes |
| `WorkflowCompletedEvent` | Workflow finishes (success or failure) |
| `ExecutiveDecisionEvent` | Executive makes a routing decision |

---

## Test Coverage

```
tests/test_phase5_workflow.py — 29 tests

• TestWorkflowModels: 5 tests (goal, step, plan, result, checkpoint)
• TestRecursivePlanner: 4 tests (create, fallback, invalid JSON, valid actions)
• TestCheckpointManager: 5 tests (save/load, missing, restore, list, delete)
• TestExecutionMonitor: 3 tests (lifecycle, step tracking, history)
• TestBrowserActions: 3 tests (action, result, session models)
• TestBrowserAgent: 4 tests (init, URL extraction, session, navigate)
• TestExecutiveClassification: 5 tests (browser, workflow, direct, complex, URL)
```

---

## Example Usage

```
❯ goal Research AI agent frameworks and summarize their architectures
  🎯 Starting autonomous workflow...
  Route: workflow
  Steps: 4/4
  Confidence: 82%

❯ browse https://python.org
  🌐 Browsing: https://python.org
  Title: Welcome to Python.org
  Backend: requests

❯ workflows
  Completed Workflows:
  ID       Goal                        Steps   Status     Confidence
  a1b2c3   Research AI agent frame...  4/4     completed  82%

❯ executive
  Executive Orchestrator
  Metric              Value
  Total Executions    5
  Route: workflow     2
  Route: agent        3
  Workflows Completed 2
```

---

## Design Decisions

1. **Executive layer separates concerns** — The orchestrator doesn't need to know about workflow internals; it just classifies intent and delegates.

2. **Dual browser backend** — Playwright for full automation, requests for zero-dependency scraping. System works without Playwright installed.

3. **Checkpoint-driven recovery** — Every step saves state to disk. Workflows can crash and resume exactly where they left off.

4. **Re-planning over retrying** — When a step fails, the system creates an entirely new plan that accounts for what's been done, rather than blindly retrying the same step.

5. **Action → Agent mapping** — Workflow steps map directly to specialist agents (research → researcher, code → coder, etc.), maintaining Phase 4's multi-agent ecosystem.
