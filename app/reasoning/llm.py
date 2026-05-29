"""
LLM Decision Engine — Confidence-based tool selection.

Replaces the single-word response approach with structured JSON
decisions that include confidence scores and reasoning.
"""

from __future__ import annotations

import json
import re
import logging

from app.models import ToolDecision
from app.provider import chat_messages

logger = logging.getLogger("agent.reasoning.llm")


def get_tool_decision(
    query: str,
    available_tools: str,
    context: str = "",
) -> ToolDecision:
    """
    Ask the LLM to decide which tool to use, with confidence scoring.

    Args:
        query: The user's query
        available_tools: Auto-generated tool descriptions from the registry
        context: Optional conversation context

    Returns:
        ToolDecision with tool name, confidence score, and reasoning
    """
    context_block = f"\n{context}\n" if context else ""

    prompt = f"""You are an AI agent's decision engine. Given the user's query, decide which tool to use.

AVAILABLE TOOLS:
{available_tools}

RULES:
- If the question is about facts, topics, people, or concepts → use "search"
- If the user explicitly asks to shorten or summarize text → use "summarize"
- If the question is WHY, HOW, OPINION, FUTURE, COMPARISON → use "answer"
- If the user asks to recall past information → use "memory"
- If the user asks to calculate or do math → use "calculate"
- If you're unsure, prefer "answer" over guessing
- Do NOT guess — pick the most appropriate tool
{context_block}
RESPOND IN THIS EXACT JSON FORMAT (no extra text):
{{"tool": "<tool_name>", "confidence": <0.0 to 1.0>, "reasoning": "<why this tool>"}}

User Query: {query}"""

    try:
        response = chat_messages([{"role": "user", "content": prompt}])
        raw = response.content.strip()
        decision = _parse_decision(raw)
        logger.info(
            f"LLM decision: tool={decision.tool} "
            f"confidence={decision.confidence:.2f} "
            f"reasoning={decision.reasoning[:80]}"
        )
        return decision

    except Exception as e:
        logger.error(f"LLM decision engine failed: {e}")
        # Fallback to answer tool with low confidence
        return ToolDecision(
            tool="answer",
            confidence=0.3,
            reasoning=f"LLM decision engine failed: {e}. Falling back to answer.",
        )


def _parse_decision(raw: str) -> ToolDecision:
    """
    Parse the LLM's response into a structured ToolDecision.

    Handles various edge cases:
      - Clean JSON
      - JSON wrapped in markdown code blocks
      - Partially malformed responses
      - Complete failures (falls back to 'answer')
    """
    # Try to extract JSON from potential markdown code blocks
    json_match = re.search(r"\{[^}]+\}", raw, re.DOTALL)
    if json_match:
        try:
            data = json.loads(json_match.group())
            return ToolDecision(
                tool=data.get("tool", "answer").strip().lower(),
                confidence=min(1.0, max(0.0, float(data.get("confidence", 0.5)))),
                reasoning=data.get("reasoning", ""),
            )
        except (json.JSONDecodeError, ValueError, KeyError):
            pass

    # Fallback: try to extract just the tool name
    raw_lower = raw.lower().strip()
    for tool_name in ["search", "summarize", "answer", "memory", "calculate"]:
        if tool_name in raw_lower:
            logger.warning(f"Parsed tool from raw text: '{tool_name}'")
            return ToolDecision(
                tool=tool_name,
                confidence=0.5,
                reasoning="Parsed from non-JSON response",
            )

    # Complete fallback
    logger.warning(f"Could not parse LLM decision, defaulting to 'answer'")
    return ToolDecision(
        tool="answer",
        confidence=0.3,
        reasoning="Could not parse LLM response, defaulting to answer",
    )
