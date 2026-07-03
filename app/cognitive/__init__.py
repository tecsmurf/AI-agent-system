"""
Cognitive Optimization — Phase 6 package.

Adaptive AI systems for learning from failures, improving strategies,
evolving memory importance, and building semantic knowledge graphs.
"""

from app.cognitive.memory_evolution import MemoryEvolution
from app.cognitive.failure_analysis import FailureAnalyzer, FailureRecord
from app.cognitive.strategy_optimizer import StrategyOptimizer, StrategyRecord
from app.cognitive.knowledge_graph import KnowledgeGraph, ConceptNode, ConceptEdge
from app.cognitive.reflection_analytics import ReflectionAnalytics
from app.cognitive.autonomous_reflection import AutonomousReflector
from app.cognitive.meta_agent import MetaLearningAgent

__all__ = [
    "MemoryEvolution",
    "FailureAnalyzer",
    "FailureRecord",
    "StrategyOptimizer",
    "StrategyRecord",
    "KnowledgeGraph",
    "ConceptNode",
    "ConceptEdge",
    "ReflectionAnalytics",
    "AutonomousReflector",
    "MetaLearningAgent",
]
