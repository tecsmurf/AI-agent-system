"""
Tests for the QueryPreprocessor and ResultValidator.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.preprocessor import QueryPreprocessor
from app.core.validator import ResultValidator


class TestQueryPreprocessor:
    """Test suite for the QueryPreprocessor."""

    def test_abbreviation_expansion(self):
        pp = QueryPreprocessor()
        result = pp.process("rag")
        assert "retrieval augmented generation" in result.lower()

    def test_multi_word_expansion(self):
        pp = QueryPreprocessor()
        result = pp.process("what is ml")
        assert "machine learning" in result.lower()

    def test_no_expansion_for_normal_words(self):
        pp = QueryPreprocessor()
        result = pp.process("what is quantum computing")
        assert result == "what is quantum computing"

    def test_whitespace_normalization(self):
        pp = QueryPreprocessor()
        result = pp.process("  hello   world  ")
        assert result == "hello world"

    def test_extract_topic(self):
        pp = QueryPreprocessor()
        assert pp.extract_topic("search machine learning") == "machine learning"
        assert pp.extract_topic("tell me about AI") == "AI"
        assert pp.extract_topic("quantum physics") == "quantum physics"


class TestResultValidator:
    """Test suite for the ResultValidator."""

    def test_valid_result(self):
        validator = ResultValidator()
        result = validator.validate(
            "Machine learning is a branch of artificial intelligence that focuses on "
            "building systems that learn from data.",
            "what is machine learning",
        )
        assert result.is_valid is True
        assert result.quality_score > 0.5

    def test_empty_result(self):
        validator = ResultValidator()
        result = validator.validate("", "test query")
        assert result.is_valid is False
        assert result.quality_score == 0.0

    def test_short_result(self):
        validator = ResultValidator()
        result = validator.validate("Too short", "test query")
        assert result.is_valid is False

    def test_failure_pattern_detection(self):
        validator = ResultValidator()
        result = validator.validate(
            "No results found for the given query. Please try again with different terms.",
            "test",
        )
        assert result.is_valid is False
        assert len(result.issues) > 0

    def test_whitespace_only(self):
        validator = ResultValidator()
        result = validator.validate("   \n\t  ", "test")
        assert result.is_valid is False
