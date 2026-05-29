"""
DynamicPlanner — Task decomposition for complex queries.

When a query requires multiple steps, the planner breaks it into
subtasks, executes them in order, and combines the results.
"""

from __future__ import annotations

import json
import re
import logging

from app.models import SubTask, ExecutionPlan
from app.provider import chat_messages

logger = logging.getLogger("agent.reasoning.planner")


class DynamicPlanner:
    """
    Decomposes complex queries into executable subtask plans.

    Flow:
      1. Analyze query complexity
      2. If complex → decompose into subtasks
      3. Execute subtasks sequentially
      4. Combine outputs into final response
    """

    def analyze_complexity(self, query: str) -> str:
        """
        Determine if a query is simple or complex.

        Uses heuristics first, then LLM if uncertain.
        Returns: 'simple' or 'complex'
        """
        # Heuristic checks
        complexity_indicators = [
            " and ",
            " then ",
            " also ",
            " after that ",
            " compare ",
            " versus ",
            " steps ",
            " first ",
            " finally ",
        ]

        lower = query.lower()
        indicator_count = sum(1 for ind in complexity_indicators if ind in lower)

        # Multiple clauses or long query suggest complexity
        if indicator_count >= 2 or len(query.split()) > 25:
            logger.info(f"Query classified as complex (indicators={indicator_count})")
            return "complex"

        return "simple"

    def decompose(self, query: str, available_tools: str) -> ExecutionPlan:
        """
        Decompose a complex query into ordered subtasks.

        Uses the LLM to understand the query structure and generate
        a step-by-step execution plan.
        """
        prompt = f"""You are a task planner for an AI agent. Break the following complex query into simple subtasks.

Available tools:
{available_tools}

Query: "{query}"

Respond in this EXACT JSON format:
{{"subtasks": [{{"step": 1, "action": "tool_name", "query": "specific query for this step"}}, {{"step": 2, "action": "tool_name", "query": "specific query for this step", "depends_on": 1}}]}}

Rules:
- Each subtask should use exactly one tool
- Order subtasks logically
- Use "depends_on" if a step needs the result of a previous step
- Keep it to 2-4 subtasks maximum
- Make each query specific and actionable"""

        try:
            response = chat_messages([{"role": "user", "content": prompt}])
            raw = response.content.strip()
            plan = self._parse_plan(query, raw)
            logger.info(
                f"Decomposed '{query[:50]}' into {len(plan.subtasks)} subtasks"
            )
            return plan

        except Exception as e:
            logger.error(f"Planning failed: {e}")
            # Fallback: single-step plan
            return ExecutionPlan(
                original_query=query,
                complexity="simple",
                subtasks=[
                    SubTask(step=1, action="answer", query=query)
                ],
            )

    def _parse_plan(self, original_query: str, raw: str) -> ExecutionPlan:
        """Parse the LLM's planning response into an ExecutionPlan."""
        json_match = re.search(r"\{.*\}", raw, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group())
                subtasks = []
                for item in data.get("subtasks", []):
                    subtasks.append(
                        SubTask(
                            step=item.get("step", len(subtasks) + 1),
                            action=item.get("action", "answer"),
                            query=item.get("query", original_query),
                            depends_on=item.get("depends_on"),
                        )
                    )

                if subtasks:
                    return ExecutionPlan(
                        original_query=original_query,
                        complexity="complex",
                        subtasks=subtasks,
                    )
            except (json.JSONDecodeError, ValueError):
                pass

        logger.warning("Could not parse plan, falling back to single step")
        return ExecutionPlan(
            original_query=original_query,
            complexity="simple",
            subtasks=[SubTask(step=1, action="answer", query=original_query)],
        )
