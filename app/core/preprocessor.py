"""
QueryPreprocessor — Normalizes and cleans user queries before processing.

Handles abbreviation expansion, whitespace normalization,
and input sanitization.
"""

from __future__ import annotations

import re
import logging

from app.config import ABBREVIATION_MAP

logger = logging.getLogger("agent.preprocessor")


class QueryPreprocessor:
    """
    Cleans and normalizes user queries before they enter the reasoning pipeline.

    Features:
      - Abbreviation expansion (rag → retrieval augmented generation)
      - Whitespace normalization
      - Prefix stripping (search, summarize prefixes)
      - Case normalization for matching
    """

    def __init__(self, abbreviations: dict[str, str] | None = None):
        self.abbreviations = abbreviations or ABBREVIATION_MAP

    def process(self, query: str) -> str:
        """Run the full preprocessing pipeline."""
        original = query
        query = self._normalize_whitespace(query)
        query = self._expand_abbreviations(query)
        if query != original:
            logger.debug(f"Preprocessed: '{original}' → '{query}'")
        return query

    def _normalize_whitespace(self, query: str) -> str:
        """Collapse multiple spaces and strip edges."""
        return re.sub(r"\s+", " ", query).strip()

    def _expand_abbreviations(self, query: str) -> str:
        """
        Expand known abbreviations when they appear as standalone words.

        Only expands when the abbreviation is the ENTIRE query or bounded
        by word boundaries (not part of a larger word).
        """
        words = query.split()
        expanded = []
        for word in words:
            lower = word.lower().strip("?.,!;:")
            if lower in self.abbreviations:
                replacement = self.abbreviations[lower]
                expanded.append(replacement)
                logger.debug(f"Expanded abbreviation: '{lower}' → '{replacement}'")
            else:
                expanded.append(word)
        return " ".join(expanded)

    def extract_topic(self, query: str, prefixes: list[str] | None = None) -> str:
        """
        Strip known command prefixes to extract the core topic.

        e.g. 'search machine learning' → 'machine learning'
        """
        prefixes = prefixes or ["search", "summarize", "tell me about", "what is", "who is"]
        lower = query.lower()
        for prefix in sorted(prefixes, key=len, reverse=True):
            if lower.startswith(prefix):
                return query[len(prefix):].strip()
        return query
