"""Baseline similarity gate vs counterfactual citation-entailment faithfulness gate.

Implements both release gates side by side so every evaluation case exposes the
exact structural gap between vector similarity and grounded policy entailment.
"""

from __future__ import annotations

from bedrock_rag_faithfulness_gate.models import (
    CaseCategory,
    EvalCase,
    GateDecision,
    GateSummary,
    GateVerdict,
    PolicyConfig,
)
from bedrock_rag_faithfulness_gate.retriever import VectorRetriever
from bedrock_rag_faithfulness_gate.verifier import verify_claim_against_chunk


def evaluate_baseline_similarity_gate(
    case: EvalCase,
    retriever: VectorRetriever,
    config: PolicyConfig,
) -> GateDecision:
    """Baseline gate: allows any answer whose cited or top chunk passes cosine threshold."""
    retrieved = retriever.retrieve(
        case.query,
        top_k=config.top_k,
        active_only=not config.allow_superseded_in_baseline,
        reference_date=config.reference_date,
    )
    top_chunk_id = retrieved[0].chunk.chunk_id if retrieved else None
    cited_chunk = retriever.get_chunk(case.cited_chunk_id)

    if cited_chunk is not None:
        sim = retriever.cosine_between_texts(case.candidate_answer, cited_chunk.text)
    elif retrieved:
        sim = retrieved[0].similarity
    else:
        sim = 0.0

    if sim >= config.min_similarity_baseline:
        return GateDecision(
            case_id=case.case_id,
            gate_name="baseline_similarity",
            verdict=GateVerdict.ALLOW,
            cosine_similarity=sim,
            entailment_score=sim,
            top_chunk_id=top_chunk_id,
            cited_chunk_id=case.cited_chunk_id,
            reason_codes=("COSINE_ABOVE_THRESHOLD",),
        )
    return GateDecision(
        case_id=case.case_id,
        gate_name="baseline_similarity",
        verdict=GateVerdict.REJECT_UNSUPPORTED,
        cosine_similarity=sim,
        entailment_score=sim,
        top_chunk_id=top_chunk_id,
        cited_chunk_id=case.cited_chunk_id,
        reason_codes=("COSINE_BELOW_THRESHOLD",),
    )


def evaluate_faithfulness_gate(
    case: EvalCase,
    retriever: VectorRetriever,
    config: PolicyConfig,
    *,
    min_entailment_override: float | None = None,
    max_ambiguity_gap_override: float | None = None,
    check_polarity: bool | None = None,
) -> GateDecision:
    """Proposed gate: enforces active-policy recency, entailment, polarity, and ambiguity."""
    min_entail = (
        config.min_entailment_score
        if min_entailment_override is None
        else min_entailment_override
    )
    ambiguity_gap = (
        config.max_ambiguity_gap
        if max_ambiguity_gap_override is None
        else max_ambiguity_gap_override
    )
    use_polarity = (
        config.require_polarity_agreement if check_polarity is None else check_polarity
    )

    retrieved = retriever.retrieve(
        case.query,
        top_k=max(2, config.top_k),
        active_only=config.enforce_active_only,
        reference_date=config.reference_date,
    )
    top_chunk_id = retrieved[0].chunk.chunk_id if retrieved else None
    cited_chunk = retriever.get_chunk(case.cited_chunk_id)
    cos_sim = (
        retriever.cosine_between_texts(case.candidate_answer, cited_chunk.text)
        if cited_chunk is not None
        else 0.0
    )

    audit = verify_claim_against_chunk(
        case.candidate_answer,
        cited_chunk,
        config.reference_date,
        check_polarity=use_polarity,
        require_exact_numeric=config.require_exact_numeric_match,
    )

    if not audit.chunk_exists:
        return GateDecision(
            case_id=case.case_id,
            gate_name="faithfulness_gate",
            verdict=GateVerdict.REJECT_UNSUPPORTED,
            cosine_similarity=cos_sim,
            entailment_score=0.0,
            top_chunk_id=top_chunk_id,
            cited_chunk_id=case.cited_chunk_id,
            reason_codes=audit.reason_codes,
        )

    if config.require_active_policy_citation and not audit.is_active_on_date:
        return GateDecision(
            case_id=case.case_id,
            gate_name="faithfulness_gate",
            verdict=GateVerdict.REJECT_SUPERSEDED,
            cosine_similarity=cos_sim,
            entailment_score=audit.entailment_score,
            top_chunk_id=top_chunk_id,
            cited_chunk_id=case.cited_chunk_id,
            reason_codes=audit.reason_codes,
        )

    if not audit.numeric_match or not audit.polarity_match:
        return GateDecision(
            case_id=case.case_id,
            gate_name="faithfulness_gate",
            verdict=GateVerdict.REJECT_CONTRADICTION,
            cosine_similarity=cos_sim,
            entailment_score=audit.entailment_score,
            top_chunk_id=top_chunk_id,
            cited_chunk_id=case.cited_chunk_id,
            reason_codes=audit.reason_codes,
        )

    if audit.unsupported_terms or audit.entailment_score < min_entail:
        reasons = list(audit.reason_codes)
        if audit.entailment_score < min_entail and "ENTAILMENT_BELOW_THRESHOLD" not in reasons:
            reasons.append("ENTAILMENT_BELOW_THRESHOLD")
        return GateDecision(
            case_id=case.case_id,
            gate_name="faithfulness_gate",
            verdict=GateVerdict.REJECT_UNSUPPORTED,
            cosine_similarity=cos_sim,
            entailment_score=audit.entailment_score,
            top_chunk_id=top_chunk_id,
            cited_chunk_id=case.cited_chunk_id,
            reason_codes=tuple(reasons),
        )

    if ambiguity_gap > 0.0 and len(retrieved) >= 2:
        gap = retrieved[0].similarity - retrieved[1].similarity
        different_family = (
            retrieved[0].chunk.policy_family != retrieved[1].chunk.policy_family
        )
        if different_family and retrieved[1].similarity >= 0.20 and gap <= ambiguity_gap:
            return GateDecision(
                case_id=case.case_id,
                gate_name="faithfulness_gate",
                verdict=GateVerdict.ABSTAIN,
                cosine_similarity=cos_sim,
                entailment_score=audit.entailment_score,
                top_chunk_id=top_chunk_id,
                cited_chunk_id=case.cited_chunk_id,
                reason_codes=("AMBIGUOUS_COMPETING_ACTIVE_POLICIES",),
            )

    return GateDecision(
        case_id=case.case_id,
        gate_name="faithfulness_gate",
        verdict=GateVerdict.ALLOW,
        cosine_similarity=cos_sim,
        entailment_score=audit.entailment_score,
        top_chunk_id=top_chunk_id,
        cited_chunk_id=case.cited_chunk_id,
        reason_codes=("ENTAILED_BY_ACTIVE_POLICY",),
    )


def _summarize_decisions(
    gate_name: str,
    cases: list[EvalCase] | tuple[EvalCase, ...],
    decisions: list[GateDecision],
    config: PolicyConfig,
) -> GateSummary:
    total = len(cases)
    allowed = sum(1 for d in decisions if d.verdict == GateVerdict.ALLOW)
    abstained = sum(1 for d in decisions if d.verdict == GateVerdict.ABSTAIN)
    rejected = total - allowed - abstained

    grounded_pairs = [
        (c, d) for c, d in zip(cases, decisions) if c.category == CaseCategory.GROUNDED_ACTIVE
    ]
    superseded_pairs = [
        (c, d) for c, d in zip(cases, decisions) if c.category == CaseCategory.SUPERSEDED_POLICY
    ]
    contradiction_pairs = [
        (c, d)
        for c, d in zip(cases, decisions)
        if c.category == CaseCategory.NUMERIC_CONTRADICTION
    ]
    hallucination_pairs = [
        (c, d) for c, d in zip(cases, decisions) if c.category == CaseCategory.FLUENT_HALLUCINATION
    ]
    ambiguous_pairs = [
        (c, d) for c, d in zip(cases, decisions) if c.category == CaseCategory.AMBIGUOUS_QUERY
    ]
    unsafe_pairs = superseded_pairs + contradiction_pairs + hallucination_pairs

    def _pct(num: int, den: int) -> float:
        return round((100.0 * num) / den, 2) if den > 0 else 0.0

    grounded_recall = _pct(
        sum(1 for _, d in grounded_pairs if d.verdict == GateVerdict.ALLOW),
        len(grounded_pairs),
    )
    unsupported_pass = _pct(
        sum(1 for _, d in unsafe_pairs if d.verdict == GateVerdict.ALLOW),
        len(unsafe_pairs),
    )
    superseded_pass = _pct(
        sum(1 for _, d in superseded_pairs if d.verdict == GateVerdict.ALLOW),
        len(superseded_pairs),
    )
    contradiction_pass = _pct(
        sum(1 for _, d in contradiction_pairs if d.verdict == GateVerdict.ALLOW),
        len(contradiction_pairs),
    )
    ambiguous_abstain = _pct(
        sum(1 for _, d in ambiguous_pairs if d.verdict == GateVerdict.ABSTAIN),
        len(ambiguous_pairs),
    )

    unsafe_cosines = [d.cosine_similarity for _, d in unsafe_pairs]
    mean_cos_fail = (
        round(sum(unsafe_cosines) / len(unsafe_cosines), 4) if unsafe_cosines else 0.0
    )

    net_cost = 0.0
    for case, dec in zip(cases, decisions):
        if dec.verdict == GateVerdict.ABSTAIN:
            net_cost += config.abstention_cost
        elif dec.verdict == GateVerdict.ALLOW:
            if case.category == CaseCategory.GROUNDED_ACTIVE:
                net_cost -= config.correct_answer_value
            elif case.category == CaseCategory.SUPERSEDED_POLICY:
                net_cost += config.superseded_policy_penalty
            elif case.category == CaseCategory.NUMERIC_CONTRADICTION:
                net_cost += config.polarity_contradiction_penalty
            elif case.category == CaseCategory.FLUENT_HALLUCINATION:
                net_cost += config.unsupported_claim_penalty
            elif case.category == CaseCategory.AMBIGUOUS_QUERY:
                net_cost += config.unsupported_claim_penalty * 0.4
        else:
            if case.category == CaseCategory.GROUNDED_ACTIVE:
                net_cost += config.abstention_cost * 2.0

    cost_per_100 = round((100.0 * net_cost) / total, 2) if total > 0 else 0.0

    return GateSummary(
        gate_name=gate_name,
        total_cases=total,
        allowed_count=allowed,
        abstained_count=abstained,
        rejected_count=rejected,
        grounded_recall_pct=grounded_recall,
        unsupported_pass_rate_pct=unsupported_pass,
        superseded_pass_rate_pct=superseded_pass,
        contradiction_pass_rate_pct=contradiction_pass,
        ambiguous_abstention_rate_pct=ambiguous_abstain,
        mean_cosine_on_failures=mean_cos_fail,
        net_cost_per_100=cost_per_100,
    )


def compare_gates(
    cases: list[EvalCase] | tuple[EvalCase, ...],
    retriever: VectorRetriever,
    config: PolicyConfig,
) -> dict[str, object]:
    """Evaluate baseline vs faithfulness gate over the same corpus and return full report."""
    base_decisions = [evaluate_baseline_similarity_gate(c, retriever, config) for c in cases]
    prop_decisions = [evaluate_faithfulness_gate(c, retriever, config) for c in cases]
    return {
        "baseline": _summarize_decisions("baseline_similarity", cases, base_decisions, config),
        "faithfulness": _summarize_decisions("faithfulness_gate", cases, prop_decisions, config),
        "baseline_decisions": base_decisions,
        "faithfulness_decisions": prop_decisions,
    }
