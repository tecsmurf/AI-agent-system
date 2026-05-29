"""
ResponseStreamer — Token-by-token streaming for LLM responses.

Uses the active model provider's streaming API to display tokens
as they are generated, providing a better user experience.
"""

from __future__ import annotations

import logging
from typing import Generator

from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown

from app.provider import get_model_manager

logger = logging.getLogger("agent.streamer")


class ResponseStreamer:
    """
    Handles streaming LLM responses token-by-token.

    Supports both raw generator output and Rich console rendering
    with live markdown formatting.
    """

    def __init__(self, console: Console | None = None):
        self.console = console or Console()

    def stream_tokens(self, prompt: str) -> Generator[str, None, None]:
        """
        Stream tokens from the active LLM provider as a generator.

        Yields individual token strings as they arrive.
        """
        try:
            mgr = get_model_manager()
            for token in mgr.stream([{"role": "user", "content": prompt}]):
                yield token

        except Exception as e:
            logger.error(f"Streaming failed: {e}")
            yield f"[Streaming error: {e}]"

    def stream_to_console(self, prompt: str) -> str:
        """
        Stream LLM response directly to the console with live rendering.

        Returns the complete accumulated response.
        """
        accumulated = ""

        try:
            mgr = get_model_manager()
            stream = mgr.stream([{"role": "user", "content": prompt}])

            with Live(console=self.console, refresh_per_second=12) as live:
                for token in stream:
                    accumulated += token
                    live.update(Markdown(accumulated))

        except Exception as e:
            logger.error(f"Stream to console failed: {e}")
            accumulated = f"[Streaming error: {e}]"

        return accumulated

    def stream_answer(
        self,
        query: str,
        context: str = "",
    ) -> str:
        """
        Stream an answer with context — used by the agent's answer tool.

        Returns the complete response.
        """
        context_block = f"\n{context}\n" if context else ""
        prompt = f"""You are an intelligent AI assistant. Answer the user's question 
clearly, accurately, and concisely.
{context_block}
Question: {query}

Answer:"""

        return self.stream_to_console(prompt)
