"""
AsyncExecutor — Async execution layer for parallel tool operations.

Provides asyncio-based execution for concurrent tool runs,
parallel subtask execution, and streaming compatibility.
"""

from __future__ import annotations

import asyncio
import time
import logging
from typing import Callable, Any
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger("agent.executor")


class AsyncExecutor:
    """
    Async execution engine for the agent.

    Wraps synchronous tool functions in async wrappers and
    enables parallel execution of independent subtasks.
    """

    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers
        self._executor = ThreadPoolExecutor(max_workers=max_workers)

    async def run_async(self, func: Callable, *args, **kwargs) -> Any:
        """Run a synchronous function asynchronously."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self._executor, lambda: func(*args, **kwargs))

    async def run_parallel(self, tasks: list[tuple[Callable, tuple, dict]]) -> list[Any]:
        """
        Run multiple functions in parallel.

        Args:
            tasks: List of (function, args, kwargs) tuples

        Returns:
            List of results in the same order as input tasks
        """
        start = time.perf_counter()
        coroutines = [
            self.run_async(func, *args, **kwargs)
            for func, args, kwargs in tasks
        ]
        results = await asyncio.gather(*coroutines, return_exceptions=True)
        elapsed = (time.perf_counter() - start) * 1000
        logger.info(f"Parallel execution of {len(tasks)} tasks completed in {elapsed:.0f}ms")
        return results

    def run_sync(self, func: Callable, *args, **kwargs) -> Any:
        """Run an async-wrapped function synchronously (for CLI compatibility)."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # If we're already in an event loop, use a new thread
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    future = pool.submit(asyncio.run, self.run_async(func, *args, **kwargs))
                    return future.result()
            else:
                return loop.run_until_complete(self.run_async(func, *args, **kwargs))
        except RuntimeError:
            return asyncio.run(self.run_async(func, *args, **kwargs))

    def shutdown(self) -> None:
        """Shutdown the executor."""
        self._executor.shutdown(wait=False)
        logger.info("AsyncExecutor shutdown")

    def __del__(self):
        self.shutdown()
