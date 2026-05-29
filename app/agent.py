"""
Agent — The core orchestrator of the AI Agent System.

This is the brain that ties everything together:
  Query → Preprocess → Plan → Decide → Execute → Validate → Reflect → Respond

Supports:
  - Confidence-based tool selection
  - Multi-step reasoning with reflection
  - Session-aware conversational context
  - Dynamic task planning for complex queries
  - Structured memory with full execution traces
"""

from __future__ import annotations

import logging
from typing import Optional

from app.config import (
    CONFIDENCE_THRESHOLD,
    LOW_CONFIDENCE_THRESHOLD,
    MAX_REASONING_STEPS,
    MAX_RETRY_ATTEMPTS,
)
from app.core.registry import ToolRegistry
from app.core.preprocessor import QueryPreprocessor
from app.core.validator import ResultValidator
from app.core.session import SessionManager
from app.memory.store import StructuredMemory
from app.memory.context import ContextBuilder
from app.reasoning.llm import get_tool_decision
from app.reasoning.reflection import ReflectionEngine
from app.reasoning.planner import DynamicPlanner
from app.observability.logger import ExecutionTracer
from app.models import MemoryEntry, AgentStep

logger = logging.getLogger("agent.core")


class Agent:
    """
    The autonomous agent orchestrator.

    Coordinates all subsystems to process user queries through
    a sophisticated reasoning pipeline with self-correction.
    """

    def __init__(
        self,
        registry: ToolRegistry,
        memory: StructuredMemory,
        session: SessionManager,
        preprocessor: QueryPreprocessor | None = None,
        validator: ResultValidator | None = None,
        reflection: ReflectionEngine | None = None,
        planner: DynamicPlanner | None = None,
        context_builder: ContextBuilder | None = None,
    ):
        self.registry = registry
        self.memory = memory
        self.session = session
        self.preprocessor = preprocessor or QueryPreprocessor()
        self.validator = validator or ResultValidator()
        self.reflection = reflection or ReflectionEngine()
        self.planner = planner or DynamicPlanner()
        self.context_builder = context_builder or ContextBuilder()

    def run(self, query: str, callbacks: dict | None = None) -> dict:
        """
        Process a user query through the full reasoning pipeline.

        Args:
            query: The user's natural language query
            callbacks: Optional dict of callback functions for UI updates:
                - on_thinking(message: str)
                - on_tool_selected(tool: str, confidence: float)
                - on_tool_result(tool: str, result: str)
                - on_reflection(reflection: dict)
                - on_plan(subtasks: list)

        Returns:
            dict with keys: response, tool_used, confidence, steps, plan
        """
        cb = callbacks or {}
        session_id = self.session.current_session_id
        tracer = ExecutionTracer(session_id, query)
        steps: list[AgentStep] = []

        # ── Step 1: Preprocess ───────────────────────────────────
        cleaned_query = self.preprocessor.process(query)
        if cleaned_query != query:
            tracer.add_step("preprocess", f"'{query}' → '{cleaned_query}'")

        # ── Step 2: Build context ────────────────────────────────
        session_history = self.memory.get_session_history(session_id)
        context = self.context_builder.build_full_context(session_history)
        tracer.add_step("context", f"Built context from {len(session_history)} past interactions")

        # ── Step 3: Check memory ─────────────────────────────────
        if cleaned_query.lower().startswith(("recall", "remember", "memory")):
            keyword = cleaned_query.split(maxsplit=1)[-1] if " " in cleaned_query else cleaned_query
            results = self.memory.search(keyword)
            if results:
                entry = results[-1]
                response = f"From memory: {entry.response}"
                self._store_interaction(query, response, "memory", 1.0, steps, session_id)
                tracer.add_step("memory_recall", f"Found {len(results)} entries")
                tracer.save_trace()
                return {"response": response, "tool_used": "memory", "confidence": 1.0, "steps": steps, "plan": None}

        # ── Step 4: Analyze complexity & plan ────────────────────
        complexity = self.planner.analyze_complexity(cleaned_query)
        plan = None

        if complexity == "complex":
            if cb.get("on_thinking"):
                cb["on_thinking"]("Complex query detected — creating execution plan...")

            plan = self.planner.decompose(cleaned_query, self.registry.get_tools_prompt())
            tracer.add_step("plan", f"Decomposed into {len(plan.subtasks)} subtasks")

            if cb.get("on_plan"):
                cb["on_plan"]([{"step": s.step, "action": s.action, "query": s.query} for s in plan.subtasks])

            # Execute plan
            result = self._execute_plan(plan, context, tracer, steps, cb)
            self._store_interaction(query, result, "planner", 0.8, steps, session_id)
            tracer.save_trace()
            return {"response": result, "tool_used": "planner", "confidence": 0.8, "steps": steps, "plan": plan}

        # ── Step 5: Simple query — LLM decision ─────────────────
        return self._execute_simple(
            original_query=query,
            cleaned_query=cleaned_query,
            context=context,
            session_id=session_id,
            tracer=tracer,
            steps=steps,
            callbacks=cb,
        )

    def _execute_simple(
        self,
        original_query: str,
        cleaned_query: str,
        context: str,
        session_id: str,
        tracer: ExecutionTracer,
        steps: list[AgentStep],
        callbacks: dict,
    ) -> dict:
        """Execute a simple (non-decomposed) query through the reasoning loop."""
        current_query = cleaned_query
        retry_count = 0

        for step_num in range(1, MAX_REASONING_STEPS + 1):
            # ── Get LLM decision ────────────────────────────────
            if callbacks.get("on_thinking"):
                callbacks["on_thinking"](f"Step {step_num}: Analyzing query...")

            decision = get_tool_decision(
                current_query,
                self.registry.get_tools_prompt(),
                context,
            )
            tracer.add_step(
                "decide",
                f"tool={decision.tool} confidence={decision.confidence:.2f}",
            )

            if callbacks.get("on_tool_selected"):
                callbacks["on_tool_selected"](decision.tool, decision.confidence)

            steps.append(AgentStep(
                step_number=step_num,
                action=f"select_{decision.tool}",
                observation=f"confidence={decision.confidence:.2f}",
                reasoning=decision.reasoning,
            ))

            # ── Confidence gate ─────────────────────────────────
            if decision.confidence < LOW_CONFIDENCE_THRESHOLD:
                response = (
                    "I'm not confident I understand your query well enough. "
                    "Could you please rephrase or provide more details?"
                )
                self._store_interaction(original_query, response, "clarification", decision.confidence, steps, session_id)
                tracer.add_step("clarification", "Confidence too low, asking for clarification")
                tracer.save_trace()
                return {"response": response, "tool_used": "clarification", "confidence": decision.confidence, "steps": steps, "plan": None}

            # ── Execute tool ────────────────────────────────────
            if decision.tool not in self.registry:
                tracer.add_step("fallback", f"Tool '{decision.tool}' not found, using answer")
                decision.tool = "answer"

            tool_result = self.registry.execute(decision.tool, current_query)
            tracer.add_step(
                "execute",
                f"Tool '{decision.tool}': {tool_result.result[:100]}...",
                latency_ms=tool_result.latency_ms,
            )

            if callbacks.get("on_tool_result"):
                callbacks["on_tool_result"](decision.tool, tool_result.result)

            if not tool_result.success:
                tracer.add_step("error", f"Tool failed: {tool_result.error}")
                if decision.tool != "answer":
                    current_query = original_query
                    decision.tool = "answer"
                    tool_result = self.registry.execute("answer", current_query)
                else:
                    response = "I encountered an error processing your query. Please try again."
                    self._store_interaction(original_query, response, "error", 0.0, steps, session_id)
                    tracer.save_trace()
                    return {"response": response, "tool_used": "error", "confidence": 0.0, "steps": steps, "plan": None}

            # ── Validate result ─────────────────────────────────
            validation = self.validator.validate(tool_result.result, current_query)
            tracer.add_step("validate", f"valid={validation.is_valid} score={validation.quality_score:.2f}")

            if not validation.is_valid and retry_count < MAX_RETRY_ATTEMPTS:
                retry_count += 1
                tracer.add_step("retry", f"Validation failed, retry {retry_count}")
                # Try answer tool as fallback
                if decision.tool != "answer":
                    current_query = original_query
                    continue

            # ── Reflect ─────────────────────────────────────────
            if decision.confidence >= CONFIDENCE_THRESHOLD:
                # High confidence — use quick evaluation
                is_useful = self.reflection.quick_evaluate(tool_result.result, current_query)
            else:
                # Lower confidence — do full LLM reflection
                reflection_result = self.reflection.evaluate(
                    current_query, tool_result.result, decision.tool
                )
                is_useful = reflection_result.is_useful
                tracer.add_step(
                    "reflect",
                    f"useful={reflection_result.is_useful} action={reflection_result.suggested_action}",
                )

                if callbacks.get("on_reflection"):
                    callbacks["on_reflection"]({
                        "is_useful": reflection_result.is_useful,
                        "quality_score": reflection_result.quality_score,
                        "suggested_action": reflection_result.suggested_action,
                    })

                if reflection_result.should_retry and retry_count < MAX_RETRY_ATTEMPTS:
                    retry_count += 1
                    if reflection_result.refined_query:
                        current_query = reflection_result.refined_query
                    tracer.add_step("refine", f"Retrying with: '{current_query[:60]}'")
                    continue

            # ── Accept result ───────────────────────────────────
            response = tool_result.result
            self._store_interaction(
                original_query, response, decision.tool,
                decision.confidence, steps, session_id,
            )
            tracer.save_trace()
            return {
                "response": response,
                "tool_used": decision.tool,
                "confidence": decision.confidence,
                "steps": steps,
                "plan": None,
            }

        # Exhausted reasoning steps
        response = "I've exhausted my reasoning steps. Please try a simpler query."
        tracer.save_trace()
        return {"response": response, "tool_used": "exhausted", "confidence": 0.0, "steps": steps, "plan": None}

    def _execute_plan(
        self,
        plan,
        context: str,
        tracer: ExecutionTracer,
        steps: list[AgentStep],
        callbacks: dict,
    ) -> str:
        """Execute a multi-step plan, chaining results between steps."""
        results = {}

        for subtask in plan.subtasks:
            # Inject previous results into query if dependent
            query = subtask.query
            if subtask.depends_on and subtask.depends_on in results:
                prev_result = results[subtask.depends_on]
                query = f"{subtask.query}\n\nContext from previous step: {prev_result[:300]}"

            if callbacks.get("on_thinking"):
                callbacks["on_thinking"](f"Plan step {subtask.step}: {subtask.action}({subtask.query[:50]}...)")

            # Execute
            if subtask.action in self.registry:
                tool_result = self.registry.execute(subtask.action, query)
                result = tool_result.result
            else:
                result = f"Unknown tool: {subtask.action}"

            results[subtask.step] = result
            subtask.completed = True
            subtask.result = result[:300]

            tracer.add_step(
                f"plan_step_{subtask.step}",
                f"{subtask.action}: {result[:100]}...",
            )

            steps.append(AgentStep(
                step_number=subtask.step,
                action=subtask.action,
                observation=result[:200],
                reasoning=f"Plan step {subtask.step}",
            ))

        # Combine results
        if len(results) == 1:
            return list(results.values())[0]

        # Use the last result as the primary response
        final_result = results[max(results.keys())]
        return final_result

    def _store_interaction(
        self,
        query: str,
        response: str,
        tool_used: str,
        confidence: float,
        steps: list[AgentStep],
        session_id: str,
    ) -> None:
        """Store the interaction in structured memory."""
        entry = MemoryEntry(
            query=query,
            response=response[:2000],  # Cap response length in memory
            tool_used=tool_used,
            session_id=session_id,
            reasoning_steps=steps,
            confidence=confidence,
        )
        self.memory.store(entry)