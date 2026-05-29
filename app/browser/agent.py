"""
BrowserAgent — Web interaction via Playwright.

Provides autonomous web browsing capabilities:
  - Navigate to URLs
  - Extract text content
  - Take screenshots
  - Click elements
  - Fill forms
  - Extract links
  - Execute JavaScript

Playwright is an optional dependency — if not installed,
the agent falls back to requests-based scraping.
"""

from __future__ import annotations

import os
import time
import logging
from typing import Optional

from app.browser.actions import (
    BrowserAction, BrowserActionType, BrowserResult, BrowserSession,
)

logger = logging.getLogger("agent.browser")

SCREENSHOT_DIR = os.path.join("data", "browser", "screenshots")


def _check_playwright() -> bool:
    """Check if Playwright is available."""
    try:
        import playwright  # noqa: F401
        return True
    except ImportError:
        return False


def _check_requests() -> bool:
    """Check if requests is available (always should be)."""
    try:
        import requests  # noqa: F401
        return True
    except ImportError:
        return False


class BrowserAgent:
    """
    Browser interaction agent with Playwright or requests fallback.

    Uses Playwright when available for full browser automation.
    Falls back to requests + basic HTML parsing for simple scraping.
    """

    def __init__(self):
        self._has_playwright = _check_playwright()
        self._session = BrowserSession()
        self._browser = None
        self._page = None
        os.makedirs(SCREENSHOT_DIR, exist_ok=True)

        backend = "playwright" if self._has_playwright else "requests"
        logger.info(f"BrowserAgent initialized (backend: {backend})")

    @property
    def session(self) -> BrowserSession:
        return self._session

    @property
    def backend(self) -> str:
        return "playwright" if self._has_playwright else "requests"

    # ─── High-Level API ─────────────────────────────────────────

    def execute_action(self, query: str) -> str:
        """
        Execute a browser action from a natural language query.

        Parses the query to determine what to do and dispatches
        to the appropriate method.
        """
        q = query.lower().strip()

        # URL detection
        if q.startswith(("http://", "https://", "www.")):
            result = self.navigate(q if q.startswith("http") else f"https://{q}")
            return f"Navigated to: {result.title}\n\n{result.content[:1000]}"

        # Action keywords
        if any(kw in q for kw in ["navigate to", "go to", "open", "visit"]):
            url = self._extract_url(q)
            if url:
                result = self.navigate(url)
                return f"Navigated to: {result.title}\n\n{result.content[:1000]}"

        if any(kw in q for kw in ["screenshot", "capture", "snap"]):
            result = self.screenshot()
            return f"Screenshot saved: {result.screenshot_path}"

        if any(kw in q for kw in ["extract", "scrape", "get text", "read"]):
            url = self._extract_url(q)
            if url:
                result = self.navigate(url)
                return result.content[:2000]

        if any(kw in q for kw in ["links", "urls"]):
            result = self.extract_links()
            return "\n".join(result.links[:20]) if result.links else "No links found."

        # Default: try to navigate if it looks like a URL, otherwise extract
        url = self._extract_url(q)
        if url:
            result = self.navigate(url)
            return f"Page: {result.title}\n\n{result.content[:1000]}"

        return f"Could not parse browser action from: {query}"

    # ─── Core Actions ───────────────────────────────────────────

    def navigate(self, url: str) -> BrowserResult:
        """Navigate to a URL and extract page content."""
        action = BrowserAction(
            action_type=BrowserActionType.NAVIGATE,
            target=url,
            description=f"Navigate to {url}",
        )
        self._session.actions.append(action)
        start = time.time()

        if self._has_playwright:
            result = self._pw_navigate(url, action.id)
        else:
            result = self._requests_navigate(url, action.id)

        result.duration_ms = (time.time() - start) * 1000
        self._session.results.append(result)
        self._session.current_url = result.url or url
        self._session.current_title = result.title

        logger.info(f"Navigate: {url} → {result.title} ({result.duration_ms:.0f}ms)")
        return result

    def screenshot(self, filename: str = "") -> BrowserResult:
        """Take a screenshot of the current page."""
        action = BrowserAction(
            action_type=BrowserActionType.SCREENSHOT,
            description="Take screenshot",
        )
        self._session.actions.append(action)

        if not filename:
            filename = f"screenshot_{action.id}.png"
        filepath = os.path.join(SCREENSHOT_DIR, filename)

        if self._has_playwright and self._page:
            result = self._pw_screenshot(filepath, action.id)
        else:
            result = BrowserResult(
                action_id=action.id,
                success=False,
                error="No active browser page for screenshot",
            )

        self._session.results.append(result)
        return result

    def extract_text(self, selector: str = "body") -> BrowserResult:
        """Extract text content from the current page."""
        action = BrowserAction(
            action_type=BrowserActionType.EXTRACT_TEXT,
            target=selector,
            description=f"Extract text from {selector}",
        )
        self._session.actions.append(action)

        if self._has_playwright and self._page:
            result = self._pw_extract_text(selector, action.id)
        else:
            result = BrowserResult(
                action_id=action.id,
                success=False,
                error="No active browser page",
            )

        self._session.results.append(result)
        return result

    def extract_links(self) -> BrowserResult:
        """Extract all links from the current page."""
        action = BrowserAction(
            action_type=BrowserActionType.EXTRACT_LINKS,
            description="Extract links",
        )
        self._session.actions.append(action)

        if self._has_playwright and self._page:
            result = self._pw_extract_links(action.id)
        else:
            # Use last navigate result's content
            last_nav = None
            for r in reversed(self._session.results):
                if r.links:
                    last_nav = r
                    break

            if last_nav:
                result = BrowserResult(
                    action_id=action.id,
                    success=True,
                    links=last_nav.links,
                    content=f"Found {len(last_nav.links)} links",
                )
            else:
                result = BrowserResult(
                    action_id=action.id, success=False,
                    error="No page loaded to extract links from",
                )

        self._session.results.append(result)
        return result

    def close(self) -> None:
        """Close the browser."""
        if self._browser:
            try:
                self._browser.close()
            except Exception:
                pass
            self._browser = None
            self._page = None
            logger.info("Browser closed")

    # ─── Playwright Backend ─────────────────────────────────────

    def _pw_navigate(self, url: str, action_id: str) -> BrowserResult:
        """Navigate using Playwright."""
        try:
            from playwright.sync_api import sync_playwright

            if not self._browser:
                pw = sync_playwright().start()
                self._browser = pw.chromium.launch(headless=True)
                self._page = self._browser.new_page()

            self._page.goto(url, timeout=15000)
            title = self._page.title()
            content = self._page.inner_text("body")[:3000]

            # Extract links
            links = self._page.eval_on_selector_all(
                "a[href]", "els => els.map(e => e.href).filter(h => h.startsWith('http'))"
            )

            return BrowserResult(
                action_id=action_id,
                success=True,
                content=content,
                url=self._page.url,
                title=title,
                links=links[:50],
            )
        except Exception as e:
            logger.error(f"Playwright navigate error: {e}")
            return self._requests_navigate(url, action_id)

    def _pw_screenshot(self, filepath: str, action_id: str) -> BrowserResult:
        """Take screenshot using Playwright."""
        try:
            self._page.screenshot(path=filepath, full_page=False)
            return BrowserResult(
                action_id=action_id,
                success=True,
                screenshot_path=filepath,
                content=f"Screenshot saved to {filepath}",
            )
        except Exception as e:
            return BrowserResult(action_id=action_id, success=False, error=str(e))

    def _pw_extract_text(self, selector: str, action_id: str) -> BrowserResult:
        """Extract text using Playwright."""
        try:
            text = self._page.inner_text(selector)
            return BrowserResult(
                action_id=action_id, success=True, content=text[:3000],
            )
        except Exception as e:
            return BrowserResult(action_id=action_id, success=False, error=str(e))

    def _pw_extract_links(self, action_id: str) -> BrowserResult:
        """Extract links using Playwright."""
        try:
            links = self._page.eval_on_selector_all(
                "a[href]", "els => els.map(e => e.href).filter(h => h.startsWith('http'))"
            )
            return BrowserResult(
                action_id=action_id, success=True,
                links=links[:50], content=f"Found {len(links)} links",
            )
        except Exception as e:
            return BrowserResult(action_id=action_id, success=False, error=str(e))

    # ─── Requests Fallback ──────────────────────────────────────

    def _requests_navigate(self, url: str, action_id: str) -> BrowserResult:
        """Navigate using requests (basic HTML scraping)."""
        try:
            import requests
            import re

            resp = requests.get(url, timeout=10, headers={
                "User-Agent": "Mozilla/5.0 (AI Agent Browser)"
            })
            resp.raise_for_status()
            html = resp.text

            # Basic HTML → text
            title_match = re.search(r"<title>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
            title = title_match.group(1).strip() if title_match else ""

            # Strip tags for text content
            text = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL | re.IGNORECASE)
            text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL | re.IGNORECASE)
            text = re.sub(r"<[^>]+>", " ", text)
            text = re.sub(r"\s+", " ", text).strip()[:3000]

            # Extract links
            links = re.findall(r'href=["\'](https?://[^"\']+)["\']', html)

            return BrowserResult(
                action_id=action_id,
                success=True,
                content=text,
                url=url,
                title=title,
                links=list(set(links))[:50],
            )
        except Exception as e:
            logger.error(f"Requests navigate error: {e}")
            return BrowserResult(action_id=action_id, success=False, error=str(e))

    # ─── Helpers ────────────────────────────────────────────────

    def _extract_url(self, text: str) -> Optional[str]:
        """Extract a URL from text."""
        import re
        # Full URL
        match = re.search(r"(https?://\S+)", text)
        if match:
            return match.group(1)
        # Domain-like pattern
        match = re.search(r"(www\.\S+)", text)
        if match:
            return f"https://{match.group(1)}"
        # After keywords
        for kw in ["navigate to", "go to", "open", "visit"]:
            if kw in text:
                rest = text.split(kw, 1)[1].strip()
                if rest:
                    word = rest.split()[0].strip("\"' ")
                    if "." in word:
                        return f"https://{word}" if not word.startswith("http") else word
        return None

    def get_session_summary(self) -> dict:
        """Get a summary of the current browser session."""
        return {
            "session_id": self._session.id,
            "backend": self.backend,
            "current_url": self._session.current_url,
            "current_title": self._session.current_title,
            "actions_performed": self._session.action_count,
            "pages_visited": sum(
                1 for a in self._session.actions
                if a.action_type == BrowserActionType.NAVIGATE
            ),
        }
