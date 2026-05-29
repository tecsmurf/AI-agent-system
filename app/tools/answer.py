"""
LLMAnswerTool — Answers questions directly using the LLM.

Used for conceptual, opinion, and reasoning questions that don't
require external data retrieval.
"""

from __future__ import annotations

import logging

from app.provider import chat

logger = logging.getLogger("agent.tools.answer")


def llm_answer(query: str, context: str = "") -> str:
    """
    Answer the user's question using the active LLM provider.

    Optionally includes conversation context for continuity.
    """
    try:
        context_block = ""
        if context:
            context_block = f"\n{context}\n"

        prompt = f"""You are an intelligent AI assistant. Answer the user's question 
clearly, accurately, and concisely using your knowledge.
{context_block}
Question: {query}

Answer:"""

        answer = chat(prompt)
        logger.info(f"LLM answer generated: {len(answer)} chars")
        return answer

    except Exception as e:
        logger.error(f"LLM answer failed: {e}")
        return f"I encountered an error generating an answer: {e}"
