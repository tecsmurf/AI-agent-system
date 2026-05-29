# Phase 2 — Intelligent Reasoning

## Overview
Phase 2 added intelligence layers: confidence-based decisions, self-reflection, and dynamic planning.

## Components Built

### Confidence-Based Decisions (`reasoning/llm.py`)
- LLM returns JSON: `{tool, confidence, reasoning}`
- Confidence gates: high → execute, low → clarify
- Robust parsing with fallback layers

### Reflection Engine (`reasoning/reflection.py`)
- Post-execution self-evaluation via LLM
- Quality scoring and retry recommendations
- Query refinement suggestions
- Quick heuristic mode for high-confidence results

### Dynamic Planner (`reasoning/planner.py`)
- Complexity analysis (heuristic + indicator counting)
- LLM-based task decomposition into subtasks
- Sequential execution with dependency chaining
- Fallback to single-step for simple queries

### Configurable Reasoning Policies (`reasoning/policy.py`)
- Presets: balanced, thorough, fast, cautious
- Controls: max_steps, confidence thresholds, reflection depth
- Enable/disable planning, reflection, streaming independently

## Reasoning Flow

```
Query → Complexity Check
  ├─ Simple → LLM Decision → Confidence Gate → Execute → Validate → Reflect → Accept/Retry
  └─ Complex → Decompose → Execute Steps → Combine → Accept
```
