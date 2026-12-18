"""Deterministic experiment suite writing JSON receipts to docs/experiments/.

Runs all four Hero-tier experiments:
1. Exp 1: Baseline cosine similarity gate vs citation-entailment + recency gate
   (plus legacy token-overlap polarity bug comparison).
2. Exp 2: Ambiguity-gap threshold sweep showing the abstention cost vs grounded
   recall trade-off.
3. Exp 3: Near-duplicate numeric distractor sensitivity (top-k active recall vs
   faithful precision).
4. Exp 4: Clean-corpus 1/N resolution floor audit with required sample sizes.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from bedrock_rag_faithfulness_gate.config_loader import load_policy_config
from bedrock_rag_faithfulness_gate.corpus import (
    build_banking_corpus,
    build_clean_grounded_cases,
    build_eval_cases,
    inject_near_duplicate_distractors,
)
from bedrock_rag_faithfulness_gate.gate import (
    compare_gates,
    evaluate_faithfulness_gate,
)
from bedrock_rag_faithfulness_gate.models import CaseCategory, GateVerdict
from bedrock_rag_faithfulness_gate.retriever import VectorRetriever
from bedrock_rag_faithfulness_gate.tradeoff import (
    compute_resolution_floor,
    sweep_entailment_thresholds,
)

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "experiments"


def run_exp1_gate_comparison() -> dict[str, object]:
    """Compare baseline cosine gate vs faithfulness gate and legacy polarity bug."""
    config = load_policy_config()
    retriever = VectorRetriever(build_banking_corpus())
    cases = build_eval_cases()
    report = compare_gates(cases, retriever, config)

    # War story counterfactual: disable polarity check on the 8 contradiction cases
    contradictions = [c for c in cases if c.category == CaseCategory.NUMERIC_CONTRADICTION]
    legacy_decisions = [
        evaluate_faithfulness_gate(c, retriever, config, check_polarity=False)
        for c in contradictions
    ]
    legacy_leaked = sum(1 for d in legacy_decisions if d.verdict == GateVerdict.ALLOW)

    fixed_decisions = [
        evaluate_faithfulness_gate(c, retriever, config, check_polarity=True)
        for c in contradictions
    ]
    fixed_leaked = sum(1 for d in fixed_decisions if d.verdict == GateVerdict.ALLOW)

    case_rows = []
    for case, b_dec, f_dec in zip(
        cases, report["baseline_decisions"], report["faithfulness_decisions"]
    ):
        case_rows.append(
            {
                "case_id": case.case_id,
                "category": case.category.value,
                "query": case.query,
                "cited_chunk_id": case.cited_chunk_id,
                "expected_verdict": case.expected_verdict.value,
                "baseline_verdict": b_dec.verdict.value,
                "faithfulness_verdict": f_dec.verdict.value,
                "cosine_similarity": f_dec.cosine_similarity,
                "entailment_score": f_dec.entailment_score,
                "reason_codes": list(f_dec.reason_codes),
            }
        )

    return {
        "experiment": "exp1_gate_comparison",
        "policy_version": config.policy_version,
        "reference_date": config.reference_date,
        "corpus_chunks": len(build_banking_corpus()),
        "eval_cases_total": len(cases),
        "baseline": asdict(report["baseline"]),
        "faithfulness": asdict(report["faithfulness"]),
        "polarity_war_story": {
            "contradiction_cases_total": len(contradictions),
            "legacy_token_overlap_leaked": legacy_leaked,
            "sentence_aligned_polarity_leaked": fixed_leaked,
        },
        "cases": case_rows,
    }


def run_exp2_abstention_sweep() -> dict[str, object]:
    """Measure ambiguous-query abstention vs grounded recall across gap thresholds."""
    config = load_policy_config()
    retriever = VectorRetriever(build_banking_corpus())
    cases = build_eval_cases()
    points = sweep_entailment_thresholds(cases, retriever, config)
    default_point = next(p for p in points if p.threshold == config.max_ambiguity_gap)
    strict_point = points[-1]
    return {
        "experiment": "exp2_abstention_sweep",
        "configured_max_ambiguity_gap": config.max_ambiguity_gap,
        "default_operating_point": asdict(default_point),
        "strict_operating_point": asdict(strict_point),
        "sweep": [asdict(p) for p in points],
    }


def run_exp3_distractor_sensitivity() -> dict[str, object]:
    """Measure top-1 active-policy retrieval recall vs gate precision under distractors."""
    config = load_policy_config()
    base_corpus = build_banking_corpus()
    grounded_cases = [
        c for c in build_eval_cases() if c.category == CaseCategory.GROUNDED_ACTIVE
    ]
    levels = (0, 2, 4, 8, 12)
    rows: list[dict[str, object]] = []
    for n_dist in levels:
        corpus = inject_near_duplicate_distractors(base_corpus, n_dist)
        retriever = VectorRetriever(corpus)
        top1_hits = 0
        topk_hits = 0
        gate_allowed = 0
        gate_abstained = 0
        for case in grounded_cases:
            hits = retriever.retrieve(
                case.query,
                top_k=config.top_k,
                active_only=True,
                reference_date=config.reference_date,
            )
            hit_ids = [h.chunk.chunk_id for h in hits]
            if hit_ids and hit_ids[0] == case.cited_chunk_id:
                top1_hits += 1
            if case.cited_chunk_id in hit_ids:
                topk_hits += 1
            dec = evaluate_faithfulness_gate(case, retriever, config)
            if dec.verdict == GateVerdict.ALLOW:
                gate_allowed += 1
            elif dec.verdict == GateVerdict.ABSTAIN:
                gate_abstained += 1

        total = len(grounded_cases)
        rows.append(
            {
                "distractors_injected": n_dist,
                "total_chunks": len(corpus),
                "top1_active_recall_pct": round(100.0 * top1_hits / total, 2),
                "topk_active_recall_pct": round(100.0 * topk_hits / total, 2),
                "gate_grounded_allow_pct": round(100.0 * gate_allowed / total, 2),
                "gate_abstain_pct": round(100.0 * gate_abstained / total, 2),
            }
        )
    return {
        "experiment": "exp3_distractor_sensitivity",
        "grounded_cases_evaluated": len(grounded_cases),
        "top_k": config.top_k,
        "levels": rows,
    }


def run_exp4_resolution_floor() -> dict[str, object]:
    """Audit the 30-case clean grounded suite and compute honest 1/N floor."""
    config = load_policy_config()
    retriever = VectorRetriever(build_banking_corpus())
    clean_cases = build_clean_grounded_cases()
    decisions = [evaluate_faithfulness_gate(c, retriever, config) for c in clean_cases]
    failures = sum(1 for d in decisions if d.verdict != GateVerdict.ALLOW)
    floor = compute_resolution_floor(len(clean_cases), failures)
    return {
        "experiment": "exp4_resolution_floor",
        "report": asdict(floor),
    }


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    outputs = {
        "exp1_gate_comparison.json": run_exp1_gate_comparison(),
        "exp2_abstention_sweep.json": run_exp2_abstention_sweep(),
        "exp3_distractor_sensitivity.json": run_exp3_distractor_sensitivity(),
        "exp4_resolution_floor.json": run_exp4_resolution_floor(),
    }
    for filename, payload in outputs.items():
        (OUT_DIR / filename).write_text(
            json.dumps(payload, indent=2) + "\n", encoding="utf-8"
        )

    e1 = outputs["exp1_gate_comparison.json"]
    e2 = outputs["exp2_abstention_sweep.json"]
    e3 = outputs["exp3_distractor_sensitivity.json"]
    e4 = outputs["exp4_resolution_floor.json"]

    print("Experiment Summary:")
    print(
        f"  Exp 1: Baseline unsafe pass={e1['baseline']['unsupported_pass_rate_pct']:.2f}% "
        f"(mean cos={e1['baseline']['mean_cosine_on_failures']:.4f}) -> "
        f"Faithfulness unsafe pass={e1['faithfulness']['unsupported_pass_rate_pct']:.2f}%"
    )
    print(
        f"  Exp 1 (Polarity war story): Legacy leaked "
        f"{e1['polarity_war_story']['legacy_token_overlap_leaked']}/"
        f"{e1['polarity_war_story']['contradiction_cases_total']} contradictions -> "
        f"Fixed leaked {e1['polarity_war_story']['sentence_aligned_polarity_leaked']}"
    )
    print(
        f"  Exp 2: Ambiguous abstention="
        f"{e2['default_operating_point']['ambiguous_abstention_rate_pct']:.2f}% "
        f"at gap=0.05; strict gap=0.25 reaches "
        f"{e2['strict_operating_point']['ambiguous_abstention_rate_pct']:.2f}% "
        f"but drops grounded recall to {e2['strict_operating_point']['grounded_recall_pct']:.2f}%"
    )
    last_d = e3["levels"][-1]
    print(
        f"  Exp 3: At {last_d['distractors_injected']} distractors, top-1 recall="
        f"{last_d['top1_active_recall_pct']:.2f}%, "
        f"gate allow={last_d['gate_grounded_allow_pct']:.2f}%, "
        f"abstain={last_d['gate_abstain_pct']:.2f}%"
    )
    rep4 = e4["report"]
    print(
        f"  Exp 4: Clean N={rep4['sample_size']}, observed failures={rep4['observed_failures']}, "
        f"1/N floor={rep4['resolution_floor_pct']:.2f}%, "
        f"95% upper={rep4['upper_bound_95_pct']:.2f}%"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
