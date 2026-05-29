"""
ResultValidator — Validates tool outputs for quality and relevance.

Checks for empty results, insufficient length, known error patterns,
and provides a quality score.
"""

from __future__ import annotations

import logging

from app.config import MIN_RESULT_LENGTH
from app.models import ValidationResult

logger = logging.getLogger("agent.validator")

# Patterns that indicate a failed or useless result
FAILURE_PATTERNS = [
    "no results found",
    "no information found",
    "search failed",
    "summary not available",
    "no summary available",
    "no memory found",
    "nothing to summarize",
    "please provide",
    "i couldn't find",
    "error",
]


class ResultValidator:
    """
    Validates tool execution results before they reach the user.

    Checks:
      - Empty or whitespace-only results
      - Results below minimum length
      - Known failure/error patterns
      - Generates a composite quality score
    """

    def __init__(self, min_length: int = MIN_RESULT_LENGTH):
        self.min_length = min_length

    def validate(self, result: str, query: str = "") -> ValidationResult:
        """Run all validation checks and return a composite result."""
        issues = []
        score = 1.0

        # Check empty
        if not result or not result.strip():
            return ValidationResult(
                is_valid=False,
                issues=["Result is empty"],
                quality_score=0.0,
            )

        # Check length
        if len(result.strip()) < self.min_length:
            issues.append(f"Result too short ({len(result.strip())} chars, min {self.min_length})")
            score -= 0.3

        # Check failure patterns
        lower_result = result.lower()
        for pattern in FAILURE_PATTERNS:
            if pattern in lower_result:
                issues.append(f"Contains failure pattern: '{pattern}'")
                score -= 0.4
                break

        # Check repetition (crude heuristic)
        words = result.split()
        if len(words) > 10:
            unique_ratio = len(set(words)) / len(words)
            if unique_ratio < 0.3:
                issues.append("High word repetition detected")
                score -= 0.2

        score = max(0.0, min(1.0, score))
        is_valid = score >= 0.4 and len(issues) == 0

        if not is_valid:
            logger.warning(f"Validation failed (score={score:.2f}): {issues}")

        return ValidationResult(
            is_valid=is_valid,
            issues=issues,
            quality_score=round(score, 2),
        )
