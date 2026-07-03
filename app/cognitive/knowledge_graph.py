"""
KnowledgeGraph — Semantic concept relationship graph.

Builds a graph of concepts the agent has learned, connecting them
through relationships like "related_to", "part_of", "causes", "used_by".
Enables graph-enhanced retrieval by traversing related concepts
to provide richer context for queries.
"""

from __future__ import annotations

import json
import logging
import os
import re
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field

from app.config import COGNITIVE_DIR

logger = logging.getLogger("agent.cognitive.knowledge_graph")

GRAPH_FILE = os.path.join(COGNITIVE_DIR, "knowledge_graph.json")

# ─── Stop words for concept extraction ──────────────────────────
STOP_WORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "shall", "can", "need", "must", "ought",
    "i", "me", "my", "we", "our", "you", "your", "he", "she", "it",
    "they", "them", "their", "this", "that", "these", "those", "what",
    "which", "who", "whom", "when", "where", "why", "how", "not", "no",
    "but", "and", "or", "if", "then", "else", "so", "than", "too",
    "very", "just", "about", "above", "after", "again", "all", "also",
    "am", "any", "as", "at", "because", "before", "between", "both",
    "by", "each", "for", "from", "get", "got", "in", "into", "its",
    "like", "make", "many", "more", "most", "much", "of", "on", "one",
    "only", "other", "out", "over", "own", "same", "some", "such",
    "tell", "to", "up", "us", "use", "used", "using", "with",
}


# ─── Models ─────────────────────────────────────────────────────

class ConceptNode(BaseModel):
    """A concept node in the knowledge graph."""
    concept: str
    description: str = ""
    frequency: int = 1
    importance: float = 0.5
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_accessed: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ConceptEdge(BaseModel):
    """A relationship edge between two concepts."""
    source: str
    target: str
    relationship: str = "related_to"  # related_to, part_of, causes, used_by
    weight: float = 1.0
    co_occurrences: int = 1


# ─── Knowledge Graph ───────────────────────────────────────────

class KnowledgeGraph:
    """
    Semantic knowledge graph built from agent interactions.

    Nodes represent concepts the agent has encountered.
    Edges represent relationships between concepts (primarily
    co-occurrence within the same query-response pair).
    """

    def __init__(self, graph_file: str = GRAPH_FILE):
        self._graph_file = graph_file
        self._nodes: dict[str, ConceptNode] = {}
        self._edges: list[ConceptEdge] = []
        self._adjacency: dict[str, list[str]] = defaultdict(list)
        self._load_graph()

    # ─── Node Operations ────────────────────────────────────

    def add_concept(self, concept: str, description: str = "") -> ConceptNode:
        """
        Add or update a concept node.

        If the concept already exists, increments its frequency
        and updates the last_accessed timestamp.
        """
        key = concept.lower().strip()
        if not key:
            return None

        if key in self._nodes:
            self._nodes[key].frequency += 1
            self._nodes[key].last_accessed = datetime.now(timezone.utc)
            if description and not self._nodes[key].description:
                self._nodes[key].description = description[:300]
        else:
            self._nodes[key] = ConceptNode(
                concept=key,
                description=description[:300],
            )

        self._save_graph()
        return self._nodes[key]

    def get_concept(self, concept: str) -> Optional[ConceptNode]:
        """Get a concept node by name."""
        return self._nodes.get(concept.lower().strip())

    # ─── Edge Operations ────────────────────────────────────

    def add_relationship(
        self,
        source: str,
        target: str,
        relation: str = "related_to",
        weight: float = 1.0,
    ) -> ConceptEdge:
        """
        Add a relationship edge between two concepts.

        If the edge already exists, increments co-occurrence count
        and updates the weight.
        """
        src = source.lower().strip()
        tgt = target.lower().strip()
        if not src or not tgt or src == tgt:
            return None

        # Ensure both nodes exist
        if src not in self._nodes:
            self.add_concept(src)
        if tgt not in self._nodes:
            self.add_concept(tgt)

        # Check for existing edge
        for edge in self._edges:
            if edge.source == src and edge.target == tgt:
                edge.co_occurrences += 1
                edge.weight = min(10.0, edge.weight + 0.1)
                self._save_graph()
                return edge

        # Create new edge
        edge = ConceptEdge(
            source=src, target=tgt,
            relationship=relation, weight=weight,
        )
        self._edges.append(edge)

        # Update adjacency
        if tgt not in self._adjacency[src]:
            self._adjacency[src].append(tgt)
        if src not in self._adjacency[tgt]:
            self._adjacency[tgt].append(src)

        self._save_graph()
        return edge

    # ─── Concept Extraction ─────────────────────────────────

    def extract_concepts(self, query: str, response: str = "") -> list[str]:
        """
        Extract concepts from a query-response pair using keyword extraction.

        Uses a heuristic approach (no LLM call) for zero-cost extraction:
        1. Tokenize and clean
        2. Remove stop words
        3. Keep multi-word phrases and significant single words
        """
        text = f"{query} {response[:500]}"
        # Clean: remove punctuation except hyphens
        text = re.sub(r"[^\w\s-]", " ", text.lower())
        words = text.split()

        # Filter stop words and short words
        significant = [w for w in words if w not in STOP_WORDS and len(w) > 2]

        # Extract bigrams (two-word phrases)
        concepts = set()
        for i in range(len(significant) - 1):
            bigram = f"{significant[i]} {significant[i+1]}"
            concepts.add(bigram)

        # Also keep significant single words
        for w in significant:
            if len(w) > 3:
                concepts.add(w)

        return list(concepts)[:20]  # Cap at 20 concepts

    def extract_and_add(self, query: str, response: str = "") -> list[str]:
        """
        Extract concepts from an interaction and add them to the graph.

        Also creates co-occurrence relationships between concepts
        found in the same interaction.
        """
        concepts = self.extract_concepts(query, response)

        for concept in concepts:
            self.add_concept(concept, description=query[:100])

        # Create co-occurrence edges between concepts from the same interaction
        for i, src in enumerate(concepts):
            for tgt in concepts[i + 1:]:
                self.add_relationship(src, tgt, "related_to")

        return concepts

    # ─── Graph Traversal ────────────────────────────────────

    def get_related(self, concept: str, depth: int = 2) -> list[ConceptNode]:
        """
        Get concepts related to a given concept using BFS traversal.

        Args:
            concept: The starting concept.
            depth: How many hops to traverse (default 2).

        Returns:
            List of related ConceptNodes, ordered by proximity.
        """
        start = concept.lower().strip()
        if start not in self._nodes:
            return []

        visited = set()
        queue = deque([(start, 0)])
        result = []

        while queue:
            current, d = queue.popleft()
            if current in visited:
                continue
            visited.add(current)

            if current != start and current in self._nodes:
                result.append(self._nodes[current])

            if d < depth:
                for neighbor in self._adjacency.get(current, []):
                    if neighbor not in visited:
                        queue.append((neighbor, d + 1))

        return result

    def get_context_for_query(self, query: str) -> str:
        """
        Build additional context from the knowledge graph for a query.

        Extracts concepts from the query, traverses the graph for
        related concepts, and returns a context string.
        """
        query_concepts = self.extract_concepts(query)
        related_all = []

        for concept in query_concepts[:5]:  # Limit traversal to top 5 concepts
            related = self.get_related(concept, depth=1)
            related_all.extend(related)

        if not related_all:
            return ""

        # Deduplicate and sort by importance
        seen = set()
        unique = []
        for node in related_all:
            if node.concept not in seen:
                seen.add(node.concept)
                unique.append(node)

        unique.sort(key=lambda n: n.importance * n.frequency, reverse=True)
        top = unique[:10]

        context_parts = [f"Related knowledge: {', '.join(n.concept for n in top)}"]
        for node in top[:5]:
            if node.description:
                context_parts.append(f"- {node.concept}: {node.description[:80]}")

        return "\n".join(context_parts)

    # ─── Visualization ──────────────────────────────────────

    def export_mermaid(self, max_nodes: int = 30) -> str:
        """
        Export the graph as a Mermaid diagram.

        Returns a Mermaid flowchart string for rendering.
        """
        if not self._nodes:
            return "graph LR\n    empty[\"No concepts yet\"]"

        # Get top nodes by frequency
        sorted_nodes = sorted(
            self._nodes.values(),
            key=lambda n: n.frequency * n.importance,
            reverse=True,
        )[:max_nodes]
        node_set = {n.concept for n in sorted_nodes}

        lines = ["graph LR"]

        # Add nodes
        for node in sorted_nodes:
            safe_label = node.concept.replace('"', "'")
            lines.append(f'    {self._mermaid_id(node.concept)}["{safe_label}"]')

        # Add edges
        for edge in self._edges:
            if edge.source in node_set and edge.target in node_set:
                src_id = self._mermaid_id(edge.source)
                tgt_id = self._mermaid_id(edge.target)
                label = edge.relationship
                lines.append(f"    {src_id} -->|{label}| {tgt_id}")

        return "\n".join(lines)

    def _mermaid_id(self, concept: str) -> str:
        """Convert a concept name to a valid Mermaid node ID."""
        return re.sub(r"[^a-zA-Z0-9]", "_", concept)

    # ─── Statistics ─────────────────────────────────────────

    def get_stats(self) -> dict:
        """Graph statistics."""
        return {
            "total_concepts": len(self._nodes),
            "total_relationships": len(self._edges),
            "avg_frequency": round(
                sum(n.frequency for n in self._nodes.values()) / len(self._nodes), 1
            ) if self._nodes else 0,
            "top_concepts": [
                {"concept": n.concept, "frequency": n.frequency}
                for n in sorted(
                    self._nodes.values(),
                    key=lambda x: x.frequency,
                    reverse=True,
                )[:10]
            ],
            "relationship_types": dict(
                defaultdict(
                    int,
                    {e.relationship: 1 for e in self._edges},
                )
            ),
        }

    # ─── Persistence ────────────────────────────────────────

    def _save_graph(self) -> None:
        """Persist graph to disk."""
        try:
            os.makedirs(os.path.dirname(self._graph_file), exist_ok=True)
            data = {
                "nodes": {k: v.model_dump(mode="json") for k, v in self._nodes.items()},
                "edges": [e.model_dump(mode="json") for e in self._edges],
            }
            with open(self._graph_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save knowledge graph: {e}")

    def _load_graph(self) -> None:
        """Load graph from disk."""
        if not os.path.exists(self._graph_file):
            return
        try:
            with open(self._graph_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            self._nodes = {
                k: ConceptNode(**v) for k, v in data.get("nodes", {}).items()
            }
            self._edges = [
                ConceptEdge(**e) for e in data.get("edges", [])
            ]

            # Rebuild adjacency
            self._adjacency = defaultdict(list)
            for edge in self._edges:
                if edge.target not in self._adjacency[edge.source]:
                    self._adjacency[edge.source].append(edge.target)
                if edge.source not in self._adjacency[edge.target]:
                    self._adjacency[edge.target].append(edge.source)

            logger.debug(
                f"Loaded knowledge graph: {len(self._nodes)} concepts, "
                f"{len(self._edges)} relationships"
            )
        except Exception as e:
            logger.error(f"Failed to load knowledge graph: {e}")
