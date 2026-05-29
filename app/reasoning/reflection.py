"""
ReflectionEngine — Self-evaluation after tool execution.

After each tool execution, the agent evaluates whether the result
was useful, whether a different approach is needed, and whether
the query should be refined.
"""

from __future__ import annotations

import json
import re
import logging

from app.models import ReflectionResult
from app.provider import chat_messages

logger = logging.getLogger("agent.reasoning.reflection")


class ReflectionEngine:
    """
    Enables the agent to self-evaluate its outputs.

    After tool execution, the reflection engine asks:
      1. Was the result useful for the user's question?
      2. Should a different tool be used?
      3. Should the query be refined?

    This introduces self-correction and iterative reasoning.
    """

    def evaluate(
        self,
        query: str,
        result: str,
        tool_used: str,
    ) -> ReflectionResult:
        """
        Evaluate the quality and relevance of a tool's output.

        Uses a lightweight LLM call to assess the result.
        """
        prompt = f"""You are a quality evaluator for an AI agent's outputs.

The user asked: "{query}"
The agent used the "{tool_used}" tool and got this result:
"{result[:500]}"

Evaluate the result and respond in this EXACT JSON format:
{{"is_useful": true/false, "quality_score": 0.0-1.0, "should_retry": true/false, "suggested_action": "accept/retry/refine/switch_tool", "refined_query": "optional refined query or null", "reasoning": "brief explanation"}}

Rules:
- If the result directly answers the question → is_useful=true, quality_score high
- If the result is vague, empty, or off-topic → is_useful=false
- If retrying with a refined query might help → should_retry=true, provide refined_query
- If a different tool would be better → suggested_action="switch_tool"
- Be strict but fair"""

        try:
            response = chat_messages([{"role": "user", "content": prompt}])
            raw = response.content.strip()
            return self._parse_reflection(raw)

        except Exception as e:
            logger.error(f"Reflection failed: {e}")
            # If reflection itself fails, accept the result
            return ReflectionResult(
                is_useful=True,
                quality_score=0.5,
                should_retry=False,
                suggested_action="accept",
                reasoning=f"Reflection engine failed: {e}",
            )

    def quick_evaluate(self, result: str, query: str) -> bool:
        """
        Fast heuristic evaluation without LLM call.

        Used when we want to avoid the overhead of an LLM reflection call.
        """
        if not result or len(result.strip()) < 30:
            return False

        failure_indicators = [
            "no results found",
            "search failed",
            "error",
            "no information",
            "could not",
        ]
        lower = result.lower()
        return not any(ind in lower for ind in failure_indicators)

    def _parse_reflection(self, raw: str) -> ReflectionResult:
        """Parse the LLM's reflection response."""
        json_match = re.search(r"\{[^}]+\}", raw, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group())
                return ReflectionResult(
                    is_useful=data.get("is_useful", True),
                    quality_score=min(1.0, max(0.0, float(data.get("quality_score", 0.5)))),
                    should_retry=data.get("should_retry", False),
                    suggested_action=data.get("suggested_action", "accept"),
                    refined_query=data.get("refined_query"),
                    reasoning=data.get("reasoning", ""),
                )
            except (json.JSONDecodeError, ValueError):
                pass

        logger.warning("Could not parse reflection, accepting result")
        return ReflectionResult(
            is_useful=True,
            quality_score=0.5,
            suggested_action="accept",
            reasoning="Could not parse reflection response",
        )
