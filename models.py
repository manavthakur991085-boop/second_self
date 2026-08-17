from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class CaptureMeta:
    id: str
    timestamp: str
    type: str
    source: str
    content_hash: str
    original_filename: Optional[str] = None


@dataclass
class ClassificationResult:
    para_category: str
    tags: list[str] = field(default_factory=list)
    summary: str = ""
    title: str = ""


@dataclass
class GraphNode:
    id: str
    label: str
    category: str
    tags: list[str] = field(default_factory=list)
    summary: str = ""
    path: str = ""
    content_preview: str = ""


@dataclass
class GraphEdge:
    source: str
    target: str
    weight: float = 0.0
    type: str = "semantic"


@dataclass
class SourceNote:
    id: str
    path: str
    title: str
    snippet: str
    score: float


@dataclass
class AskResult:
    question: str
    answer: str
    sources: list[SourceNote] = field(default_factory=list)
    retrieval_scores: dict[str, float] = field(default_factory=dict)
