"""
WikipediaSearchTool — Searches Wikipedia for information on a topic.

Uses the Wikipedia Search API to find the best matching article,
then fetches its summary via the REST API.
"""

from __future__ import annotations

import urllib.parse
import logging

import requests

logger = logging.getLogger("agent.tools.search")

HEADERS = {"User-Agent": "AI-Agent-System/2.0"}


def wikipedia_search(query: str) -> str:
    """
    Search Wikipedia for a topic and return the summary.

    Pipeline:
      1. Search for best matching article title
      2. Fetch the summary of that article
      3. Return the extract text
    """
    # Strip common prefixes
    topic = query
    for prefix in ["search", "tell me about", "what is", "who is"]:
        if topic.lower().startswith(prefix):
            topic = topic[len(prefix):].strip()

    if not topic:
        return "Please provide a topic to search."

    try:
        # Step 1: Search for best matching title
        search_url = (
            f"https://en.wikipedia.org/w/api.php"
            f"?action=query&list=search"
            f"&srsearch={urllib.parse.quote(topic)}&format=json"
        )
        search_resp = requests.get(search_url, headers=HEADERS, timeout=10)
        search_resp.raise_for_status()

        search_data = search_resp.json()
        results = search_data.get("query", {}).get("search", [])

        if not results:
            return f"No results found for '{topic}'."

        # Step 2: Take top result
        best_title = results[0]["title"]
        encoded_title = urllib.parse.quote(best_title)

        # Step 3: Fetch summary
        summary_url = (
            f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded_title}"
        )
        summary_resp = requests.get(summary_url, headers=HEADERS, timeout=10)
        summary_resp.raise_for_status()

        summary_data = summary_resp.json()
        extract = summary_data.get("extract", "No summary available.")

        logger.info(f"Wikipedia search: '{topic}' → '{best_title}' ({len(extract)} chars)")
        return extract

    except requests.RequestException as e:
        logger.error(f"Wikipedia search failed: {e}")
        return f"Search failed: {e}"
