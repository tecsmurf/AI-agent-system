"""
RecursivePlanner — Adaptive planning with re-planning capability.

Takes a goal and produces a step-by-step plan. When steps fail
or conditions change, it can re-plan remaining steps adaptively.
"""

from __future__ import annotations

import json
import re
import logging
from typing import Optional

from app.workflow.models import WorkflowGoal, WorkflowPlan, WorkflowStep, StepStatus
from app.provider import chat

logger = logging.getLogger("agent.workflow.planner")

# Step actions that map to system capabilities
VALID_ACTIONS = [
    "search",       # Wikipedia/web search
    "answer",       # Direct LLM reasoning
    "summarize",    # Summarize text
    "calculate",    # Math evaluation
    "research",     # Researcher agent
    "code",         # Coder agent
    "analyze",      # Analyst agent
    "evaluate",     # Critic agent
    "browse",       # Browser agent (if available)
    "synthesize",   # Combine previous results
]


class RecursivePlanner:
    """
    Creates and adapts execution plans for autonomous goals.

    Features:
      - LLM-based goal decomposition into steps
      - Dependency tracking between steps
      - Re-planning on failure or changed conditions
      - Step-level action mapping to agents/tools
    """

    def __init__(self, available_tools: str = "", available_agents: str = ""):
        self.available_tools = available_tools
        self.available_agents = available_agents

    def create_plan(self, goal: WorkflowGoal) -> WorkflowPlan:
        """
        Create an execution plan for a goal using LLM decomposition.

        Falls back to a single-step plan if LLM planning fails.
        """
        prompt = f"""You are an autonomous AI task planner. Decompose this goal into clear, executable steps.

GOAL: "{goal.description}"
{f'CONTEXT: {goal.context}' if goal.context else ''}

AVAILABLE ACTIONS (use these as the "action" field):
- search: Search for factual information
- answer: Use LLM reasoning to answer a question
- summarize: Condense information
- calculate: Perform mathematical calculations
- research: Deep research using specialist agent
- code: Write or analyze code
- analyze: Structured analysis or comparison
- evaluate: Quality evaluation and review
- synthesize: Combine results from previous steps

RULES:
1. Break the goal into 2-6 concrete steps
2. Each step must have exactly one action
3. Use "depends_on" to reference step numbers whose results are needed
4. Make queries specific and actionable
5. The last step should synthesize or produce the final deliverable
6. Maximum {goal.max_steps} steps

Respond in this EXACT JSON format:
{{"steps": [
  {{"step": 1, "action": "search", "description": "Find X", "query": "specific search query"}},
  {{"step": 2, "action": "analyze", "description": "Analyze results", "query": "analyze the findings from step 1", "depends_on": [1]}},
  {{"step": 3, "action": "synthesize", "description": "Final report", "query": "create a comprehensive report", "depends_on": [1, 2]}}
]}}"""

        try:
            response = chat(prompt)
            plan = self._parse_plan(goal, response)
            logger.info(f"Created plan for '{goal.description[:50]}' with {plan.total_steps} steps")
            return plan
        except Exception as e:
            logger.error(f"Planning failed: {e}")
            return self._fallback_plan(goal)

    def replan(
        self,
        goal: WorkflowGoal,
        current_plan: WorkflowPlan,
        completed_results: dict[int, str],
        failure_reason: str = "",
    ) -> WorkflowPlan:
        """
        Re-plan remaining steps based on what's been completed and what failed.

        Uses the completed results as context for the LLM to create
        a better plan for the remaining work.
        """
        completed_context = "\n".join(
            f"Step {num} (DONE): {result[:200]}"
            for num, result in sorted(completed_results.items())
        )

        remaining = [s for s in current_plan.steps if s.status == StepStatus.PENDING]
        remaining_desc = ", ".join(s.description for s in remaining)

        prompt = f"""You are re-planning an autonomous workflow that partially completed.

ORIGINAL GOAL: "{goal.description}"

COMPLETED WORK:
{completed_context or "No steps completed yet."}

{f'FAILURE REASON: {failure_reason}' if failure_reason else ''}

REMAINING WORK NEEDED: {remaining_desc or "All steps remaining."}

Create a NEW plan for the remaining steps only. Account for what's already been done.
Use the same action types as before: search, answer, summarize, calculate, research, code, analyze, evaluate, synthesize.

Respond in this EXACT JSON format:
{{"steps": [
  {{"step": 1, "action": "action_type", "description": "what to do", "query": "specific input"}}
]}}"""

        try:
            response = chat(prompt)
            new_plan = self._parse_plan(goal, response, version=current_plan.version + 1)

            # Renumber steps to continue from where we left off
            offset = max((s.step_number for s in current_plan.steps if s.is_done), default=0)
            for step in new_plan.steps:
                step.step_number += offset

            logger.info(f"Re-planned: {new_plan.total_steps} new steps (v{new_plan.version})")
            return new_plan
        except Exception as e:
            logger.error(f"Re-planning failed: {e}")
            return self._fallback_plan(goal, version=current_plan.version + 1)

    def _parse_plan(self, goal: WorkflowGoal, raw: str, version: int = 1) -> WorkflowPlan:
        """Parse LLM JSON response into a WorkflowPlan."""
        json_match = re.search(r"\{.*\}", raw, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group())
                steps = []
                for item in data.get("steps", []):
                    action = item.get("action", "answer")
                    if action not in VALID_ACTIONS:
                        action = "answer"

                    deps = item.get("depends_on", [])
                    if isinstance(deps, int):
                        deps = [deps]

                    steps.append(WorkflowStep(
                        step_number=item.get("step", len(steps) + 1),
                        action=action,
                        description=item.get("description", ""),
                        query=item.get("query", goal.description),
                        depends_on=deps,
                    ))

                if steps:
                    return WorkflowPlan(goal=goal.description, steps=steps, version=version)
            except (json.JSONDecodeError, ValueError) as e:
                logger.warning(f"JSON parse error in plan: {e}")

        logger.warning("Could not parse plan, using fallback")
        return self._fallback_plan(goal, version)

    def _fallback_plan(self, goal: WorkflowGoal, version: int = 1) -> WorkflowPlan:
        """Create a simple 2-step fallback plan."""
        return WorkflowPlan(
            goal=goal.description,
            version=version,
            steps=[
                WorkflowStep(
                    step_number=1,
                    action="research",
                    description="Research the topic",
                    query=goal.description,
                ),
                WorkflowStep(
                    step_number=2,
                    action="synthesize",
                    description="Compile final response",
                    query=f"Synthesize findings for: {goal.description}",
                    depends_on=[1],
                ),
            ],
        )
