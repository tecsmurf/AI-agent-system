"""
Browser commands — browse, search.

Voice commands for browser automation and web search.
Delegates to existing BrowserAgent.
"""

from __future__ import annotations

import logging

from app.voice.router import CommandCategory, CommandDefinition

logger = logging.getLogger("agent.voice.commands.browser")


def _cmd_browse(match, context: dict) -> str:
    """Navigate to a URL."""
    url = match.group(1).strip()
    # Normalize URL
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return f"__BROWSE__:{url}"


def _cmd_search(match, context: dict) -> str:
    """Search the web."""
    query = match.group(1).strip()
    return f"__SEARCH__:{query}"


def _cmd_read_page(match, context: dict) -> str:
    """Read the current page content."""
    return "__READ_PAGE__"


def _cmd_close_browser(match, context: dict) -> str:
    """Close the browser."""
    return "__CLOSE_BROWSER__"


# ── Command definitions ──────────────────────────────────────────

BROWSER_COMMANDS = [
    CommandDefinition(
        name="browse",
        category=CommandCategory.BROWSER,
        patterns=[
            r"^(?:browse|navigate|go to|visit|open url)\s+(.+)",
        ],
        handler=_cmd_browse,
        description="Navigate to a URL",
        examples=["browse google.com", "go to github.com"],
        priority=5,
    ),
    CommandDefinition(
        name="search",
        category=CommandCategory.BROWSER,
        patterns=[
            r"^search\s+(?:for\s+|the web for\s+)?(.+)",
            r"^google\s+(.+)",
            r"^look up\s+(.+)",
            r"^find (?:information (?:about|on) )?(.+)",
        ],
        handler=_cmd_search,
        description="Search the web",
        examples=["search for Python tutorials", "google machine learning"],
        priority=5,
    ),
    CommandDefinition(
        name="read_page",
        category=CommandCategory.BROWSER,
        patterns=[
            r"^read (?:the )?page$",
            r"^read (?:the )?(?:current )?(?:web)?page$",
            r"^what(?:'s| is) on (?:the |this )?page",
        ],
        handler=_cmd_read_page,
        description="Read current page content",
        examples=["read the page", "what's on this page"],
        priority=5,
    ),
    CommandDefinition(
        name="close_browser",
        category=CommandCategory.BROWSER,
        patterns=[
            r"^close (?:the )?browser$",
        ],
        handler=_cmd_close_browser,
        description="Close the browser",
        examples=["close browser"],
        priority=5,
    ),
]
