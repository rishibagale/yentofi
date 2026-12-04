"""Knowledge retrieval interface stub for the planned Yentofi RAG pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class KnowledgeChunk:
    """Represents a retrieved knowledge snippet for grounding responses."""

    content: str
    source: str
    score: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


class KnowledgeRetriever:
    """Stub retriever defining the interface for future domain knowledge bases.

    Contributors implementing the Roadmap RAG pipeline (neuroscience, psychology,
    learning science, STEM) should subclass or replace this class while preserving
    the :meth:`retrieve` signature.
    """

    def __init__(self, index_path: str | None = None) -> None:
        self.index_path = index_path

    def is_ready(self) -> bool:
        """Return True when a backed knowledge index is loaded and ready."""
        return False

    def retrieve(self, query: str, top_k: int = 3) -> list[KnowledgeChunk]:
        """Return up to *top_k* relevant knowledge chunks for *query*.

        Currently returns an empty list until the RAG backend is implemented.
        """
        if top_k <= 0 or not isinstance(query, str) or not query.strip():
            return []
        return []
