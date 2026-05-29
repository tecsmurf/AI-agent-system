"""
SummarizeTool — Summarizes text using the LLM.

Upgraded from the simple truncation approach to use the LLM
for intelligent summarization when available, with truncation fallback.
"""

from __future__ import annotations

import logging

from app.provider import chat

logger = logging.getLogger("agent.tools.summarize")


def summarize_text(query: str) -> str:
    """
    Summarize the given text.

    Tries to use the active LLM provider for intelligent summarization.
    Falls back to extraction-based summarization if LLM is unavailable.
    """
    # Strip prefix
    text = query
    if text.lower().startswith("summarize"):
        text = text[len("summarize"):].strip()

    if not text:
        return "Nothing to summarize."

    try:
        prompt = f"""Summarize the following text concisely in 2-3 sentences. 
Focus on the key facts and main points.

Text: {text}

Summary:"""

        summary = chat(prompt)
        logger.info(f"LLM summarization: {len(text)} chars → {len(summary)} chars")
        return summary

    except Exception as e:
        logger.warning(f"LLM summarization failed, using fallback: {e}")
        # Fallback: extract first meaningful sentences
        sentences = text.replace("\n", " ").split(". ")
        summary = ". ".join(sentences[:3])
        if len(summary) > 300:
            summary = summary[:300] + "..."
        return summary
