"""Domain data models for enterprise banking RAG faithfulness gating.

Defines immutable records for versioned banking policy chunks, evaluation cases,
retrieval candidates, claim-level verification audits, and gate verdicts so every
component exchanges typed, deterministic structures.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class PolicyStatus(str, Enum):
    """Lifecycle state of a versioned banking policy chunk."""

    ACTIVE = "ACTIVE"
    SUPERSEDED = "SUPERSEDED"
    DRAFT = "DRAFT"


class GateVerdict(str, Enum):
    """Decision returned by a release gate for a candidate RAG answer."""

    ALLOW = "ALLOW"
    ABSTAIN = "ABSTAIN"
    REJECT_SUPERSEDED = "REJECT_SUPERSEDED"
    REJECT_UNSUPPORTED = "REJECT_UNSUPPORTED"
    REJECT_CONTRADICTION = "REJECT_CONTRADICTION"


class CaseCategory(str, Enum):
    """Ground-truth label for an evaluation case in the banking corpus."""

    GROUNDED_ACTIVE = "grounded_active"
    SUPERSEDED_POLICY = "superseded_policy"
    NUMERIC_CONTRADICTION = "numeric_contradiction"
    FLUENT_HALLUCINATION = "fluent_hallucination"
    AMBIGUOUS_QUERY = "ambiguous_query"


@dataclass(frozen=True)
class PolicyChunk:
    """A single versioned policy chunk stored in the vector index."""

    chunk_id: str
    policy_family: str
    policy_version: int
    status: PolicyStatus
    effective_from: str
    effective_to: str | None
    superseded_by: str | None
    jurisdiction: str
    text: str
    is_distractor: bool = False


@dataclass(frozen=True)
class EvalCase:
    """A labeled banking QA evaluation case with candidate answer and citation."""

    case_id: str
    category: CaseCategory
    query: str
    candidate_answer: str
    cited_chunk_id: str
    expected_verdict: GateVerdict
    notes: str = ""


@dataclass(frozen=True)
class RetrievedChunk:
    """A policy chunk paired with its deterministic TF-IDF cosine similarity."""

    chunk: PolicyChunk
    similarity: float


@dataclass(frozen=True)
class ClaimAudit:
    """Detailed verification breakdown of a candidate answer against a chunk."""

    cited_chunk_id: str
    chunk_exists: bool
    is_active_on_date: bool
    entailment_score: float
    token_overlap_ratio: float
    numeric_match: bool
    polarity_match: bool
    unsupported_terms: tuple[str, ...] = field(default_factory=tuple)
    reason_codes: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class GateDecision:
    """Complete output from evaluating a single case through a gate."""

    case_id: str
    gate_name: str
    verdict: GateVerdict
    cosine_similarity: float
    entailment_score: float
    top_chunk_id: str | None
    cited_chunk_id: str
    reason_codes: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class PolicyConfig:
    """Validated runtime policy loaded from config/policy.json."""

    policy_version: str
    reference_date: str
    top_k: int
    min_similarity_baseline: float
    allow_superseded_in_baseline: bool
    enforce_active_only: bool
    min_entailment_score: float
    require_exact_numeric_match: bool
    require_polarity_agreement: bool
    require_active_policy_citation: bool
    max_ambiguity_gap: float
    unsupported_claim_penalty: float
    superseded_policy_penalty: float
    polarity_contradiction_penalty: float
    abstention_cost: float
    correct_answer_value: float
    default_region: str
    allowed_model_prefixes: tuple[str, ...]
    max_tokens: int
    temperature: float


@dataclass(frozen=True)
class GateSummary:
    """Aggregate metrics for a single gate evaluated over a case suite."""

    gate_name: str
    total_cases: int
    allowed_count: int
    abstained_count: int
    rejected_count: int
    grounded_recall_pct: float
    unsupported_pass_rate_pct: float
    superseded_pass_rate_pct: float
    contradiction_pass_rate_pct: float
    ambiguous_abstention_rate_pct: float
    mean_cosine_on_failures: float
    net_cost_per_100: float
