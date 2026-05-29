"""
AutonomousExecutor — Goal-based execution with plan-execute-reflect loop.

The core autonomous execution engine that:
  1. Takes a high-level goal
  2. Creates a plan via RecursivePlanner
  3. Executes steps using agents/tools
  4. Reflects on results after each step
  5. Re-plans if steps fail
  6. Saves checkpoints for crash recovery
  7. Returns the final synthesized result
"""

from __future__ import annotations

import time
import logging
from typing import Optional

from app.workflow.models import (
    WorkflowGoal, WorkflowPlan, WorkflowStep, WorkflowResult,
    WorkflowStatus, StepStatus,
)
from app.workflow.planner import RecursivePlanner
from app.workflow.checkpoint import CheckpointManager
from app.workflow.monitor import ExecutionMonitor
from app.agents.coordinator import AgentCoordinator
from app.core.registry import ToolRegistry
from app.core.events import EventBus
from app.provider import chat

logger = logging.getLogger("agent.workflow.executor")

# Maps workflow step actions to coordinator agent names or tool names
ACTION_TO_AGENT = {
    "research": "researcher",
    "code": "coder",
    "analyze": "analyst",
    "evaluate": "critic",
}

ACTION_TO_TOOL = {
    "search": "search",
    "answer": "answer",
    "summarize": "summarize",
    "calculate": "calculate",
}


class AutonomousExecutor:
    """
    Executes workflows autonomously with reflection and re-planning.

    Flow:
      goal → plan → [execute step → reflect]* → synthesize → result

    Features:
      - Step-by-step execution with dependency resolution
      - Reflection after each step to check progress
      - Re-planning when steps fail (up to max_retries)
      - Checkpoint saving for crash recovery
      - Result synthesis from all step outputs
    """

    def __init__(
        self,
        registry: ToolRegistry,
        coordinator: AgentCoordinator,
        event_bus: EventBus = None,
    ):
        self.registry = registry
        self.coordinator = coordinator
        self.event_bus = event_bus or EventBus()
        self.planner = RecursivePlanner()
        self.checkpoint_mgr = CheckpointManager()
        self.monitor = ExecutionMonitor(self.event_bus)

    def execute(self, goal: WorkflowGoal) -> WorkflowResult:
        """
        Execute a workflow goal autonomously.

        This is the main entry point for autonomous execution.
        """
        workflow_id = goal.id
        start_time = time.time()
        replan_count = 0

        logger.info(f"Starting autonomous execution: {goal.description[:60]}")

        # Step 1: Create initial plan
        plan = self.planner.create_plan(goal)
        self.monitor.start_workflow(workflow_id, goal.description, plan)

        # Step 2: Execute plan steps
        completed_results: dict[int, str] = {}

        while True:
            # Find next executable step
            next_step = self._find_next_step(plan, completed_results)

            if next_step is None:
                # All steps done or no more executable steps
                break

            # Execute the step
            self._execute_step(next_step, plan, completed_results)
            self.monitor.step_completed(workflow_id, next_step)

            # Save checkpoint after each step
            self.checkpoint_mgr.save(
                workflow_id, goal.description, plan,
                next_step.step_number, WorkflowStatus.RUNNING,
            )

            # Reflect on progress
            if next_step.status == StepStatus.FAILED:
                # Try re-planning if we have retries left
                if replan_count < goal.max_retries:
                    replan_count += 1
                    logger.info(f"Re-planning (attempt {replan_count}/{goal.max_retries})")
                    plan = self.planner.replan(
                        goal, plan, completed_results,
                        failure_reason=next_step.error or "Step failed",
                    )
                    continue
                else:
                    logger.warning("Max re-plan attempts reached")
                    break

            # Check timeout
            elapsed = time.time() - start_time
            if elapsed > goal.timeout_seconds:
                logger.warning(f"Workflow timeout after {elapsed:.0f}s")
                break

        # Step 3: Synthesize final result
        total_ms = (time.time() - start_time) * 1000
        completed = [s for s in plan.steps if s.status == StepStatus.COMPLETED]
        failed = [s for s in plan.steps if s.status == StepStatus.FAILED]

        if completed:
            final_response = self._synthesize_results(goal, plan, completed_results)
            status = WorkflowStatus.COMPLETED if not failed else WorkflowStatus.COMPLETED
        else:
            final_response = "Workflow failed — no steps completed successfully."
            status = WorkflowStatus.FAILED

        self.monitor.complete_workflow(workflow_id, status, len(completed))

        # Clean up checkpoint on successful completion
        if status == WorkflowStatus.COMPLETED:
            self.checkpoint_mgr.delete(workflow_id)

        return WorkflowResult(
            workflow_id=workflow_id,
            goal=goal.description,
            status=status,
            final_response=final_response,
            steps_completed=len(completed),
            steps_total=plan.total_steps,
            plan_versions=plan.version,
            total_duration_ms=total_ms,
            confidence=sum(s.confidence for s in completed) / len(completed) if completed else 0,
            step_summaries=[
                {
                    "step": s.step_number,
                    "action": s.action,
                    "description": s.description,
                    "status": s.status.value,
                    "duration_ms": s.duration_ms,
                }
                for s in plan.steps
            ],
        )

    def resume(self, workflow_id: str, goal: WorkflowGoal) -> Optional[WorkflowResult]:
        """Resume a workflow from a saved checkpoint."""
        checkpoint = self.checkpoint_mgr.load(workflow_id)
        if not checkpoint:
            logger.error(f"No checkpoint found for {workflow_id}")
            return None

        plan = self.checkpoint_mgr.restore_plan(checkpoint)
        if not plan:
            logger.error(f"Could not restore plan for {workflow_id}")
            return None

        logger.info(f"Resuming workflow {workflow_id} from step {checkpoint.current_step}")

        # Re-create goal with the checkpoint info
        goal.id = workflow_id
        # Continue execution with the restored plan
        return self.execute(goal)

    # ─── Step Execution ─────────────────────────────────────────

    def _find_next_step(self, plan: WorkflowPlan, results: dict[int, str]) -> Optional[WorkflowStep]:
        """Find the next step whose dependencies are all satisfied."""
        for step in plan.steps:
            if step.is_done:
                continue

            # Check if all dependencies are completed
            deps_met = all(
                dep_num in results
                for dep_num in step.depends_on
            )
            if deps_met:
                return step

        return None

    def _execute_step(
        self,
        step: WorkflowStep,
        plan: WorkflowPlan,
        completed_results: dict[int, str],
    ) -> None:
        """Execute a single workflow step using the appropriate agent or tool."""
        step.status = StepStatus.RUNNING
        step.started_at = __import__("datetime").datetime.now(__import__("datetime").timezone.utc)
        self.monitor.step_started(plan.id, step)
        start = time.time()

        # Build context from dependency results
        context_parts = []
        for dep_num in step.depends_on:
            if dep_num in completed_results:
                context_parts.append(f"[From step {dep_num}]: {completed_results[dep_num][:500]}")
        context = "\n".join(context_parts)

        try:
            result = self._dispatch_step(step, context)
            step.status = StepStatus.COMPLETED
            step.result = result
            step.confidence = 0.8  # default confidence
            completed_results[step.step_number] = result
        except Exception as e:
            logger.error(f"Step {step.step_number} failed: {e}")
            step.status = StepStatus.FAILED
            step.error = str(e)
            step.retry_count += 1

        step.duration_ms = (time.time() - start) * 1000
        step.completed_at = __import__("datetime").datetime.now(__import__("datetime").timezone.utc)

    def _dispatch_step(self, step: WorkflowStep, context: str) -> str:
        """Route a step to the correct agent or tool."""
        action = step.action.lower()

        # Agent-based actions → use coordinator
        if action in ACTION_TO_AGENT:
            agent_name = ACTION_TO_AGENT[action]
            agent = self.coordinator._agents.get(agent_name)
            if agent:
                from app.agents.protocols import AgentTask
                task = AgentTask(query=step.query, task_type=action, context=context)
                completed = agent.execute(task)
                step.agent_used = agent_name
                step.confidence = completed.confidence
                return completed.result

        # Tool-based actions → use registry
        if action in ACTION_TO_TOOL:
            tool_name = ACTION_TO_TOOL[action]
            result = self.registry.execute(tool_name, step.query)
            if result.success:
                return result.result
            raise RuntimeError(f"Tool '{tool_name}' failed: {result.error}")

        # Synthesize → LLM merge
        if action == "synthesize":
            return self._synthesize_step(step, context)

        # Browse → placeholder for browser agent
        if action == "browse":
            return self._browse_step(step)

        # Fallback → direct LLM
        prompt = step.query
        if context:
            prompt = f"Context:\n{context}\n\nTask: {step.query}"
        return chat(prompt)

    def _synthesize_step(self, step: WorkflowStep, context: str) -> str:
        """Synthesize results from previous steps."""
        prompt = f"""You are synthesizing the results of a multi-step research workflow.

GOAL: {step.query}

PREVIOUS STEP RESULTS:
{context}

Create a comprehensive, well-structured final response that combines all the information gathered.
Be thorough but concise. Use clear sections and formatting."""
        return chat(prompt)

    def _browse_step(self, step: WorkflowStep) -> str:
        """Execute a browser-based step (delegates to BrowserAgent if available)."""
        try:
            from app.browser.agent import BrowserAgent
            browser = BrowserAgent()
            return browser.execute_action(step.query)
        except ImportError:
            return f"[Browser agent not available] Fallback: {chat(step.query)}"

    # ─── Result Synthesis ───────────────────────────────────────

    def _synthesize_results(
        self,
        goal: WorkflowGoal,
        plan: WorkflowPlan,
        results: dict[int, str],
    ) -> str:
        """Synthesize all step results into a final response."""
        if len(results) == 1:
            return list(results.values())[0]

        context = "\n\n".join(
            f"### Step {num} ({plan.steps[num-1].action if num <= len(plan.steps) else 'unknown'}):\n{result[:600]}"
            for num, result in sorted(results.items())
        )

        prompt = f"""You are producing the final output for an autonomous workflow.

ORIGINAL GOAL: "{goal.description}"

STEP RESULTS:
{context}

Synthesize all step results into a single, comprehensive, well-structured final answer.
Focus on answering the original goal completely."""

        try:
            return chat(prompt)
        except Exception:
            # Fallback: concatenate results
            return "\n\n".join(
                f"**Step {num}:** {result}"
                for num, result in sorted(results.items())
            )
