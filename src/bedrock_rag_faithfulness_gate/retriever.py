"""Deterministic TF-IDF and cosine similarity retriever for banking policy chunks.

Provides an offline, reproducible vector search index so baseline similarity
gating and active-policy pre-filtering can be benchmarked without external APIs.
"""

from __future__ import annotations

import datetime as dt
import math
import re
from collections import Counter

from bedrock_rag_faithfulness_gate.models import PolicyChunk, PolicyStatus, RetrievedChunk

_TOKEN_RE = re.compile(r"\$[0-9][0-9,]*(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?%|[a-z0-9]+")

_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "with",
    }
)


def tokenize(text: str) -> list[str]:
    """Tokenize text while preserving currency figures and percentage literals."""
    raw = _TOKEN_RE.findall(text.lower())
    return [tok for tok in raw if tok not in _STOPWORDS]


def is_chunk_active(chunk: PolicyChunk, reference_date: str) -> bool:
    """Return True when chunk is ACTIVE and effective on reference_date."""
    if chunk.status != PolicyStatus.ACTIVE:
        return False
    ref = dt.date.fromisoformat(reference_date)
    start = dt.date.fromisoformat(chunk.effective_from)
    if ref < start:
        return False
    if chunk.effective_to is not None:
        end = dt.date.fromisoformat(chunk.effective_to)
        if ref > end:
            return False
    return True


class VectorRetriever:
    """Deterministic TF-IDF cosine retriever with optional active-policy filtering."""

    def __init__(self, chunks: list[PolicyChunk] | tuple[PolicyChunk, ...]) -> None:
        if not chunks:
            raise ValueError("VectorRetriever requires at least one PolicyChunk")
        self._chunks: tuple[PolicyChunk, ...] = tuple(chunks)
        self._chunk_map: dict[str, PolicyChunk] = {c.chunk_id: c for c in self._chunks}
        self._idf: dict[str, float] = self._build_idf()
        self._vectors: dict[str, dict[str, float]] = {
            c.chunk_id: self._vectorize(c.text) for c in self._chunks
        }

    def _build_idf(self) -> dict[str, float]:
        doc_freq: Counter[str] = Counter()
        total_docs = len(self._chunks)
        for chunk in self._chunks:
            unique_tokens = set(tokenize(chunk.text))
            for tok in unique_tokens:
                doc_freq[tok] += 1
        return {
            tok: math.log((1.0 + total_docs) / (1.0 + df)) + 1.0
            for tok, df in doc_freq.items()
        }

    def _vectorize(self, text: str) -> dict[str, float]:
        counts = Counter(tokenize(text))
        if not counts:
            return {}
        vec: dict[str, float] = {}
        norm_sq = 0.0
        for tok, freq in counts.items():
            weight = (1.0 + math.log(freq)) * self._idf.get(tok, 1.0)
            vec[tok] = weight
            norm_sq += weight * weight
        norm = math.sqrt(norm_sq)
        if norm == 0.0:
            return {}
        return {tok: val / norm for tok, val in vec.items()}

    def cosine_between_texts(self, left: str, right: str) -> float:
        """Compute cosine similarity between two arbitrary text strings."""
        v_left = self._vectorize(left)
        v_right = self._vectorize(right)
        return self._dot(v_left, v_right)

    @staticmethod
    def _dot(v_left: dict[str, float], v_right: dict[str, float]) -> float:
        if not v_left or not v_right:
            return 0.0
        if len(v_left) > len(v_right):
            v_left, v_right = v_right, v_left
        score = sum(val * v_right.get(tok, 0.0) for tok, val in v_left.items())
        return max(0.0, min(1.0, round(score, 6)))

    def get_chunk(self, chunk_id: str) -> PolicyChunk | None:
        """Return a chunk by ID, or None if not present in the index."""
        return self._chunk_map.get(chunk_id)

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        active_only: bool = False,
        reference_date: str = "2026-06-01",
    ) -> list[RetrievedChunk]:
        """Rank chunks by cosine similarity with deterministic tie-breaking by chunk_id."""
        if top_k < 1:
            raise ValueError(f"top_k must be >= 1, got {top_k}")
        q_vec = self._vectorize(query)
        scored: list[RetrievedChunk] = []
        for chunk in self._chunks:
            if active_only and not is_chunk_active(chunk, reference_date):
                continue
            sim = self._dot(q_vec, self._vectors[chunk.chunk_id])
            scored.append(RetrievedChunk(chunk=chunk, similarity=sim))
        scored.sort(key=lambda item: (-item.similarity, item.chunk.chunk_id))
        return scored[:top_k]
