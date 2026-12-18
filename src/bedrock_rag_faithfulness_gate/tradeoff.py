"""Abstention-cost sweep and clean-corpus resolution-floor audit utilities.

Prices the operational trade-off between unsupported-claim leakage and
abstention cost, and computes honest 1/N resolution floors when a clean suite
observes zero false rejections.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from bedrock_rag_faithfulness_gate.gate import _summarize_decisions, evaluate_faithfulness_gate
from bedrock_rag_faithfulness_gate.models import EvalCase, PolicyConfig
from bedrock_rag_faithfulness_gate.retriever import VectorRetriever


@dataclass(frozen=True)
class SweepPoint:
    """Single threshold operating point on the abstention vs recall curve."""

    threshold: float
    grounded_recall_pct: float
    unsupported_pass_rate_pct: float
    ambiguous_abstention_rate_pct: float
    overall_abstention_rate_pct: float
    net_cost_per_100: float


@dataclass(frozen=True)
class ResolutionFloorReport:
    """Honest statistical resolution floor for a zero-error clean corpus audit."""

    sample_size: int
    observed_failures: int
    observed_rate_pct: float
    resolution_floor_pct: float
    upper_bound_95_pct: float
    target_claims: tuple[dict[str, object], ...]


def sweep_entailment_thresholds(
    cases: list[EvalCase] | tuple[EvalCase, ...],
    retriever: VectorRetriever,
    config: PolicyConfig,
    thresholds: tuple[float, ...] = (0.00, 0.02, 0.05, 0.08, 0.14, 0.20, 0.25),
) -> list[SweepPoint]:
    """Sweep max_ambiguity_gap to measure ambiguous abstention vs grounded recall cost."""
    if not thresholds:
        raise ValueError("thresholds must not be empty")
    results: list[SweepPoint] = []
    for gap in thresholds:
        if gap < 0.0 or gap > 1.0:
            raise ValueError(f"Threshold must be within [0.0, 1.0], got {gap}")
        decisions = [
            evaluate_faithfulness_gate(
                case, retriever, config, max_ambiguity_gap_override=gap
            )
            for case in cases
        ]
        summary = _summarize_decisions("faithfulness_gate", cases, decisions, config)
        overall_abstain = (
            round(100.0 * summary.abstained_count / summary.total_cases, 2)
            if summary.total_cases > 0
            else 0.0
        )
        results.append(
            SweepPoint(
                threshold=round(gap, 2),
                grounded_recall_pct=summary.grounded_recall_pct,
                unsupported_pass_rate_pct=summary.unsupported_pass_rate_pct,
                ambiguous_abstention_rate_pct=summary.ambiguous_abstention_rate_pct,
                overall_abstention_rate_pct=overall_abstain,
                net_cost_per_100=summary.net_cost_per_100,
            )
        )
    return results


def compute_resolution_floor(
    sample_size: int,
    observed_failures: int,
    target_rates: tuple[float, ...] = (0.05, 0.01, 0.005, 0.001),
    confidence: float = 0.95,
) -> ResolutionFloorReport:
    """Compute the 1/N resolution floor and required sample sizes for zero-error claims."""
    if sample_size < 1:
        raise ValueError(f"sample_size must be >= 1, got {sample_size}")
    if observed_failures < 0 or observed_failures > sample_size:
        raise ValueError(
            f"observed_failures must be in [0, {sample_size}], got {observed_failures}"
        )
    if confidence <= 0.0 or confidence >= 1.0:
        raise ValueError(f"confidence must be in (0, 1), got {confidence}")

    observed_rate_pct = round(100.0 * observed_failures / sample_size, 4)
    floor_pct = round(100.0 / sample_size, 2)
    if observed_failures == 0:
        upper_95 = 1.0 - (1.0 - confidence) ** (1.0 / sample_size)
    else:
        p = observed_failures / sample_size
        se = math.sqrt(p * (1.0 - p) / sample_size)
        upper_95 = min(1.0, p + 1.96 * se)
    upper_95_pct = round(100.0 * upper_95, 2)

    claims: list[dict[str, object]] = []
    for rate in target_rates:
        if rate <= 0.0 or rate >= 1.0:
            raise ValueError(f"target_rate must be in (0, 1), got {rate}")
        min_n_floor = math.ceil(1.0 / rate)
        min_n_95 = math.ceil(math.log(1.0 - confidence) / math.log(1.0 - rate))
        supported = (observed_failures == 0) and (upper_95 <= rate)
        claims.append(
            {
                "target_max_error_pct": round(100.0 * rate, 2),
                "supported_by_sample": supported,
                "min_n_for_1_over_n_floor": min_n_floor,
                "min_n_for_95pct_confidence": min_n_95,
            }
        )

    return ResolutionFloorReport(
        sample_size=sample_size,
        observed_failures=observed_failures,
        observed_rate_pct=observed_rate_pct,
        resolution_floor_pct=floor_pct,
        upper_bound_95_pct=upper_95_pct,
        target_claims=tuple(claims),
    )
