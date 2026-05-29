# Autonomous Modular AI Agent Framework — Implementation Plan

## Current State Assessment

After reviewing the existing codebase, here is what we have:

| File | Lines | Purpose | Maturity |
|---|---|---|---|
| [main.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/main.py) | 30 | CLI entrypoint, manual tool dict | Prototype |
| [agent.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/agent.py) | 84 | Core reasoning loop (2-step), query cleaning | Prototype |
| [tools.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/tools.py) | 103 | Tool class + 3 functions (search, summarize, answer) | Functional |
| [memory.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/memory.py) | 21 | Flat key-value JSON persistence | Minimal |
| [llm.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/llm.py) | 34 | Ollama/Mistral tool decision (returns single word) | Basic |
| [intent_router.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/intent_router.py) | 23 | Keyword-based fallback routing (unused currently) | Deprecated |

### Key Issues to Address

1. **No tool registry** — tools are hardcoded in a dict in `main.py`
2. **Flat memory** — no timestamps, sessions, or metadata
3. **No session context** — each query is independent
4. **No logging** — only `print()` statements
5. **No streaming** — blocking LLM responses
6. **No confidence scoring** — LLM returns a bare word
7. **No self-evaluation** — agent never reflects on results
8. **No planning** — no task decomposition for complex queries
9. **Duplicate imports** in `main.py` (lines 1-5)
10. **`intent_router.py` is dead code** — replaced by `llm.py` but still exists

---

## Proposed Architecture (Post-Upgrade)

```mermaid
graph TD
    A["User Query"] --> B["Session Manager"]
    B --> C["Query Preprocessor"]
    C --> D["LLM Decision Engine"]
    D -->|confidence + tool| E{"Confidence Check"}
    E -->|high| F["Tool Registry"]
    E -->|low| G["Clarification Request"]
    F --> H["Tool Execution"]
    H --> I["Result Validator"]
    I --> J{"Reflection Engine"}
    J -->|retry| C
    J -->|accept| K["Structured Memory"]
    K --> L["Response Formatter"]
    L --> M["Stream to User"]

    style A fill:#1a1a2e,stroke:#e94560,color:#fff
    style D fill:#0f3460,stroke:#e94560,color:#fff
    style F fill:#16213e,stroke:#0f3460,color:#fff
    style J fill:#533483,stroke:#e94560,color:#fff
    style K fill:#0f3460,stroke:#533483,color:#fff
```

### New Directory Structure

```text
ai-agent-system/
├── app/
│   ├── __init__.py
│   ├── main.py                  # [MODIFY] — CLI with Rich UI
│   ├── agent.py                 # [MODIFY] — Core orchestrator with reflection
│   ├── config.py                # [NEW] — Centralized configuration
│   ├── models.py                # [NEW] — Pydantic data models
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── registry.py          # [NEW] — ToolRegistry class
│   │   ├── session.py           # [NEW] — Session context window
│   │   ├── preprocessor.py      # [NEW] — Query cleaning (from agent.py)
│   │   └── validator.py         # [NEW] — Result validation engine
│   │
│   ├── reasoning/
│   │   ├── __init__.py
│   │   ├── llm.py               # [MODIFY] — Confidence-based decisions
│   │   ├── planner.py           # [NEW] — Dynamic planning layer
│   │   └── reflection.py        # [NEW] — Self-evaluation engine
│   │
│   ├── memory/
│   │   ├── __init__.py
│   │   ├── store.py             # [NEW] — Structured memory (replaces memory.py)
│   │   └── context.py           # [NEW] — Context window builder
│   │
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── base.py              # [NEW] — Tool base class + decorator
│   │   ├── search.py            # [NEW] — Wikipedia search (from tools.py)
│   │   ├── summarize.py         # [NEW] — Summarization (from tools.py)
│   │   ├── answer.py            # [NEW] — LLM answer (from tools.py)
│   │   └── calculator.py        # [NEW] — Demo extensibility
│   │
│   ├── logging/
│   │   ├── __init__.py
│   │   └── logger.py            # [NEW] — Structured logging system
│   │
│   └── streaming/
│       ├── __init__.py
│       └── streamer.py          # [NEW] — Token streaming handler
│
├── data/
│   ├── memory/                  # [NEW] — Structured memory storage
│   │   └── interactions.json
│   └── logs/                    # [NEW] — Execution logs
│       └── agent.log
│
├── tests/
│   ├── __init__.py
│   ├── test_registry.py         # [NEW]
│   ├── test_memory.py           # [NEW]
│   ├── test_preprocessor.py     # [NEW]
│   └── test_agent.py            # [NEW]
│
├── requirements.txt             # [MODIFY]
└── readme.md                    # [MODIFY]
```

---

## User Review Required

> [!IMPORTANT]
> **Ollama + Mistral dependency**: The plan assumes Ollama is installed locally and `mistral` model is available. All LLM features require this. Confirm this is still your setup.

> [!IMPORTANT]
> **Breaking change to memory format**: The upgrade converts the flat `memory.json` (`{query: result}`) to a structured list format with timestamps. Existing memory data will be migrated automatically, but the old format will no longer be compatible.

> [!WARNING]
> **`intent_router.py` will be removed**: It's currently dead code (not imported anywhere). The LLM-based routing in `llm.py` supersedes it. Confirm you're okay with deletion.

---

## Open Questions

> [!IMPORTANT]
> 1. **Should we implement all 5 phases at once, or start with Phase 1 + 2?** I recommend Phase 1 (Architecture) + Phase 2 (Intelligent Reasoning) first, as they form the foundation for everything else. Phase 3-5 build on top.

> [!IMPORTANT]
> 2. **Rich CLI vs plain CLI?** I plan to use the `rich` library for a beautiful terminal experience (colored output, tables, progress spinners, panels). This adds a dependency but dramatically improves UX. Confirm if this is okay.

> [!IMPORTANT]
> 3. **Pydantic for data models?** Using Pydantic v2 for structured data validation (memory entries, LLM responses, tool metadata). This is standard practice in production Python. Confirm.

> [!IMPORTANT]
> 4. **Test framework?** I'll use `pytest` for unit tests. Confirm.

---

## Proposed Changes

### Phase 1 — Architectural Improvements

---

### 1.1 Configuration & Models

#### [NEW] [config.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/config.py)

Centralized configuration for the entire system:

```python
# Constants like:
LLM_MODEL = "mistral"
MEMORY_DIR = "data/memory"
LOG_DIR = "data/logs"
MAX_REASONING_STEPS = 5
CONFIDENCE_THRESHOLD = 0.7
SESSION_CONTEXT_WINDOW = 10  # last N interactions
```

#### [NEW] [models.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/models.py)

Pydantic models for type safety and validation:

- `ToolDecision` — LLM response with tool name + confidence score
- `MemoryEntry` — query, response, tool, timestamp, session_id, metadata
- `ToolMetadata` — name, description, parameters, category
- `AgentStep` — step number, action, observation, reasoning
- `SessionContext` — session_id, history, created_at

---

### 1.2 Tool Registry System

#### [NEW] [core/registry.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/core/registry.py)

A proper tool registry replacing the hardcoded dict:

```python
class ToolRegistry:
    """Dynamic tool registration, discovery, and execution."""
    
    def register(self, tool: Tool) -> None: ...
    def get(self, name: str) -> Tool: ...
    def list_tools(self) -> list[ToolMetadata]: ...
    def get_tools_prompt(self) -> str: ...  # Auto-generates LLM prompt
    def execute(self, name: str, query: str) -> ToolResult: ...
```

Key features:
- **`@tool` decorator** — register tools declaratively
- **Auto-prompt generation** — registry builds tool descriptions for LLM automatically
- **Category system** — tools grouped by type (search, reasoning, utility)
- **Execution wrapping** — timing, error handling, logging built-in

#### [NEW] [tools/base.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/tools/base.py)

Enhanced Tool base class:

```python
class Tool(ABC):
    name: str
    description: str
    category: str  # "search", "reasoning", "utility"
    
    @abstractmethod
    def execute(self, query: str, **kwargs) -> ToolResult: ...
    
    @property
    def metadata(self) -> ToolMetadata: ...
```

#### [NEW] Individual tool files

Each tool extracted to its own module:
- `tools/search.py` — WikipediaSearchTool (from `search_function`)
- `tools/summarize.py` — SummarizeTool (from `summarize_function`)  
- `tools/answer.py` — LLMAnswerTool (from `answer_function`)
- `tools/calculator.py` — CalculatorTool (new, demonstrates extensibility)

#### [DELETE] [intent_router.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/intent_router.py)

Dead code — replaced by LLM-based routing.

---

### 1.3 Structured Memory System

#### [NEW] [memory/store.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/memory/store.py)

Replace flat `{query: result}` with rich structured entries:

```python
class StructuredMemory:
    def store(self, entry: MemoryEntry) -> None: ...
    def retrieve(self, query: str, limit: int = 5) -> list[MemoryEntry]: ...
    def get_session_history(self, session_id: str) -> list[MemoryEntry]: ...
    def search(self, keyword: str) -> list[MemoryEntry]: ...
    def export(self) -> list[dict]: ...
    
    # Migration
    def migrate_legacy(self, old_filepath: str) -> int: ...
```

Memory entry structure:
```json
{
  "id": "uuid",
  "query": "what is machine learning",
  "response": "Machine learning is...",
  "tool_used": "search",
  "timestamp": "2026-05-22T13:30:00+05:30",
  "session_id": "abc-123",
  "reasoning_steps": [...],
  "confidence": 0.91,
  "metadata": {"source": "wikipedia", "latency_ms": 234}
}
```

#### [NEW] [memory/context.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/memory/context.py)

Builds context windows for LLM prompts from session history.

---

### 1.4 Session Context Window

#### [NEW] [core/session.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/core/session.py)

```python
class SessionManager:
    def create_session(self) -> str: ...
    def get_context(self, session_id: str, window: int = 10) -> list[MemoryEntry]: ...
    def build_prompt_context(self, session_id: str) -> str: ...
```

This enables conversational continuity:
```text
User: Tell me about AI
Agent: (searches, responds about AI)
User: What about deep learning?
Agent: (understands "deep learning" relates to previous AI context)
```

---

### 1.5 Query Preprocessor

#### [NEW] [core/preprocessor.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/core/preprocessor.py)

Extract and expand the query cleaning logic from `agent.py`:

```python
class QueryPreprocessor:
    def __init__(self):
        self.expansions = {...}  # abbreviation → full form
        self.normalizers = [...]  # chain of transforms
    
    def process(self, query: str) -> str: ...
    def expand_abbreviations(self, query: str) -> str: ...
    def normalize(self, query: str) -> str: ...
```

---

### 1.6 Logging & Observability

#### [NEW] [logging/logger.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/logging/logger.py)

Structured logging using Python's `logging` module:

```python
class AgentLogger:
    def log_query(self, query, session_id): ...
    def log_tool_execution(self, tool, query, result, latency): ...
    def log_reasoning_step(self, step_num, action, observation): ...
    def log_error(self, error, context): ...
    def get_execution_trace(self, session_id) -> list: ...
```

Features:
- File-based logs in `data/logs/`
- JSON-structured log entries
- Execution tracing (full reasoning chain per query)
- Latency tracking per tool
- Error context capture

---

### 1.7 Streaming Responses

#### [NEW] [streaming/streamer.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/streaming/streamer.py)

Token-by-token streaming for LLM responses:

```python
class ResponseStreamer:
    def stream_llm_response(self, prompt: str, model: str) -> Generator[str, None, None]: ...
    def stream_to_console(self, prompt: str) -> str: ...
```

Uses Ollama's `stream=True` parameter for real-time token output.

---

### 1.8 Result Validation Engine

#### [NEW] [core/validator.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/core/validator.py)

Extract and formalize validation from `agent.py`:

```python
class ResultValidator:
    def validate(self, result: str, query: str) -> ValidationResult: ...
    def check_empty(self, result: str) -> bool: ...
    def check_relevance(self, result: str, query: str) -> float: ...
    def check_length(self, result: str, min_len: int = 50) -> bool: ...
```

---

### Phase 2 — Intelligent Reasoning

---

### 2.1 Confidence-Based Decision Making

#### [MODIFY] [reasoning/llm.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/reasoning/llm.py)

Upgrade from returning a bare word to structured JSON:

**Before** (current `llm.py`):
```python
# Returns: "search"
return response['message']['content'].strip().lower()
```

**After**:
```python
# Returns: ToolDecision(tool="search", confidence=0.91, reasoning="User asks about a topic")
```

The LLM prompt will be restructured to return JSON:
```json
{
  "tool": "search",
  "confidence": 0.91,
  "reasoning": "User is asking about a factual topic that requires external knowledge"
}
```

Behavior:
- `confidence >= 0.7` → execute tool
- `confidence < 0.7` → ask for clarification
- `confidence < 0.3` → fallback to general answer

---

### 2.2 Reflection & Self-Evaluation

#### [NEW] [reasoning/reflection.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/reasoning/reflection.py)

```python
class ReflectionEngine:
    def evaluate(self, query: str, result: str, tool_used: str) -> ReflectionResult: ...
    def should_retry(self, reflection: ReflectionResult) -> bool: ...
    def suggest_refinement(self, query: str, result: str) -> str: ...
```

After each tool execution, the agent asks itself:
1. Was the result useful for the original query?
2. Should I try a different tool?
3. Should I refine the query?

Uses a lightweight LLM call for self-evaluation.

---

### 2.3 Dynamic Planning Layer

#### [NEW] [reasoning/planner.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/reasoning/planner.py)

```python
class DynamicPlanner:
    def analyze_complexity(self, query: str) -> str: ...  # "simple" | "complex"
    def decompose(self, query: str) -> list[SubTask]: ...
    def execute_plan(self, subtasks: list[SubTask]) -> str: ...
```

Example:
```text
Input: "Research AI trends and summarize the risks"

Plan:
  1. search("AI trends 2026")
  2. summarize(result_1)
  3. answer("What are the risks of these AI trends?")
  4. Combine outputs → final response
```

---

### Phase 1+2 — Core Agent Rewrite

#### [MODIFY] [agent.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/agent.py)

Complete rewrite of the orchestrator to integrate all new components:

```python
class Agent:
    def __init__(self, registry, memory, session, logger, streamer, ...): ...
    
    def run(self, query: str) -> str:
        # 1. Preprocess query
        # 2. Build session context
        # 3. Check if complex → plan
        # 4. Get LLM decision with confidence
        # 5. Confidence gate
        # 6. Execute tool via registry
        # 7. Validate result
        # 8. Reflect → retry if needed
        # 9. Store in structured memory
        # 10. Stream response
```

#### [MODIFY] [main.py](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/app/main.py)

Rewritten with Rich UI:
- Colored panels for agent thoughts
- Spinners during LLM inference  
- Table display for memory/tools
- Clean error display
- Session info header

---

### Dependencies Update

#### [MODIFY] [requirements.txt](file:///c:/Users/adity/OneDrive/Desktop/PROJECTS/ai-agent-system/requirements.txt)

```text
# Core
requests>=2.31.0
ollama>=0.4.0
pydantic>=2.0.0

# UI
rich>=13.0.0

# Testing
pytest>=8.0.0

# Utilities
python-dateutil>=2.8.0
```

---

## Implementation Order

```mermaid
gantt
    title Implementation Phases
    dateFormat X
    axisFormat %s

    section Foundation
    config.py + models.py           :f1, 0, 1
    Tool base + registry            :f2, 1, 2
    Individual tool modules         :f3, 2, 3

    section Memory & Session
    Structured memory               :m1, 3, 4
    Session manager + context       :m2, 4, 5
    Legacy migration                :m3, 5, 6

    section Infrastructure
    Logger system                   :i1, 3, 4
    Preprocessor                    :i2, 4, 5
    Validator                       :i3, 5, 6
    Streamer                        :i4, 6, 7

    section Reasoning
    Confidence-based LLM            :r1, 7, 8
    Reflection engine               :r2, 8, 9
    Dynamic planner                 :r3, 9, 10

    section Integration
    Agent rewrite                   :a1, 10, 12
    Main.py + Rich CLI              :a2, 12, 13
    Tests                           :t1, 13, 15
    Documentation                   :d1, 15, 16
```

Approximate step count: **~16 logical steps**, building bottom-up so each layer is testable independently.

---

## Verification Plan

### Automated Tests

```bash
# Run all tests
pytest tests/ -v

# Test individual components
pytest tests/test_registry.py -v      # Tool registration, discovery, execution
pytest tests/test_memory.py -v        # Structured storage, retrieval, migration
pytest tests/test_preprocessor.py -v  # Query cleaning, abbreviation expansion
pytest tests/test_agent.py -v         # End-to-end reasoning flow
```

### Manual Verification

1. **Tool Registry** — Register a new tool at runtime, verify it appears in LLM prompts
2. **Structured Memory** — Run 3 queries, inspect `data/memory/interactions.json` for correct structure
3. **Session Context** — Ask a follow-up question, verify agent uses previous context
4. **Confidence Gate** — Send ambiguous query, verify clarification request
5. **Reflection** — Send query that returns weak result, verify retry behavior
6. **Streaming** — Observe token-by-token output in CLI
7. **Logging** — Check `data/logs/agent.log` for execution traces
8. **Legacy Migration** — Verify old `memory.json` data is preserved in new format
9. **Rich CLI** — Visual inspection of colored output, spinners, panels

### Smoke Test Script

A `tests/smoke_test.py` that runs a predefined set of queries and validates:
- No crashes
- Correct tool selection
- Memory persistence
- Session continuity
- Log file generation
