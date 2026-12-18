"""Command-line interface for bedrock-rag-faithfulness-gate.

Provides scannable baseline-vs-faithfulness comparison tables, single-answer
CI release gating with meaningful exit codes (0=ALLOW, 1=REJECT/ABSTAIN,
2=invalid input/config), threshold sweeps, and resolution-floor audits.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from typing import Sequence

from bedrock_rag_faithfulness_gate.bedrock_adapter import (
    BedrockContractError,
    build_converse_payload,
)
from bedrock_rag_faithfulness_gate.config_loader import ConfigError, load_policy_config
from bedrock_rag_faithfulness_gate.corpus import (
    build_banking_corpus,
    build_clean_grounded_cases,
    build_eval_cases,
)
from bedrock_rag_faithfulness_gate.gate import (
    compare_gates,
    evaluate_faithfulness_gate,
)
from bedrock_rag_faithfulness_gate.models import CaseCategory, EvalCase, GateVerdict
from bedrock_rag_faithfulness_gate.retriever import VectorRetriever
from bedrock_rag_faithfulness_gate.tradeoff import (
    compute_resolution_floor,
    sweep_entailment_thresholds,
)


def _format_compare_table(report: dict[str, object]) -> str:
    base = report["baseline"]
    prop = report["faithfulness"]
    rows = [
        ("Metric", "Baseline (Cosine)", "Faithfulness Gate"),
        ("Total cases", str(base.total_cases), str(prop.total_cases)),
        ("Allowed count", str(base.allowed_count), str(prop.allowed_count)),
        ("Abstained count", str(base.abstained_count), str(prop.abstained_count)),
        ("Rejected count", str(base.rejected_count), str(prop.rejected_count)),
        (
            "Grounded recall (%)",
            f"{base.grounded_recall_pct:.2f}%",
            f"{prop.grounded_recall_pct:.2f}%",
        ),
        (
            "Unsafe pass rate (%)",
            f"{base.unsupported_pass_rate_pct:.2f}%",
            f"{prop.unsupported_pass_rate_pct:.2f}%",
        ),
        (
            "Superseded pass rate (%)",
            f"{base.superseded_pass_rate_pct:.2f}%",
            f"{prop.superseded_pass_rate_pct:.2f}%",
        ),
        (
            "Contradiction pass rate (%)",
            f"{base.contradiction_pass_rate_pct:.2f}%",
            f"{prop.contradiction_pass_rate_pct:.2f}%",
        ),
        (
            "Ambiguous abstention (%)",
            f"{base.ambiguous_abstention_rate_pct:.2f}%",
            f"{prop.ambiguous_abstention_rate_pct:.2f}%",
        ),
        (
            "Mean cosine on failures",
            f"{base.mean_cosine_on_failures:.4f}",
            f"{prop.mean_cosine_on_failures:.4f}",
        ),
        (
            "Net cost / 100 queries",
            f"{base.net_cost_per_100:+.2f}",
            f"{prop.net_cost_per_100:+.2f}",
        ),
    ]
    w0 = max(len(r[0]) for r in rows)
    w1 = max(len(r[1]) for r in rows)
    w2 = max(len(r[2]) for r in rows)
    sep = f"+-{'-' * w0}-+-{'-' * w1}-+-{'-' * w2}-+"
    lines = [sep]
    for idx, (c0, c1, c2) in enumerate(rows):
        lines.append(f"| {c0:<{w0}} | {c1:>{w1}} | {c2:>{w2}} |")
        if idx == 0:
            lines.append(sep)
    lines.append(sep)
    return "\n".join(lines)


def _cmd_compare(args: argparse.Namespace) -> int:
    config = load_policy_config(args.config)
    retriever = VectorRetriever(build_banking_corpus())
    cases = build_eval_cases()
    report = compare_gates(cases, retriever, config)
    if args.format == "json":
        payload = {
            "policy_version": config.policy_version,
            "reference_date": config.reference_date,
            "baseline": asdict(report["baseline"]),
            "faithfulness": asdict(report["faithfulness"]),
        }
        print(json.dumps(payload, indent=2))
    else:
        print(
            f"Bedrock RAG Faithfulness Gate Comparison "
            f"(policy={config.policy_version}, date={config.reference_date})"
        )
        print(_format_compare_table(report))
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    config = load_policy_config(args.config)
    retriever = VectorRetriever(build_banking_corpus())
    case = EvalCase(
        case_id="CLI-CHECK",
        category=CaseCategory.GROUNDED_ACTIVE,
        query=args.query,
        candidate_answer=args.answer,
        cited_chunk_id=args.chunk_id,
        expected_verdict=GateVerdict.ALLOW,
    )
    decision = evaluate_faithfulness_gate(case, retriever, config)
    if args.format == "json":
        print(
            json.dumps(
                {
                    "verdict": decision.verdict.value,
                    "cosine_similarity": decision.cosine_similarity,
                    "entailment_score": decision.entailment_score,
                    "cited_chunk_id": decision.cited_chunk_id,
                    "top_chunk_id": decision.top_chunk_id,
                    "reason_codes": list(decision.reason_codes),
                },
                indent=2,
            )
        )
    else:
        print(
            f"Verdict: {decision.verdict.value} | "
            f"Cosine: {decision.cosine_similarity:.4f} | "
            f"Entailment: {decision.entailment_score:.4f} | "
            f"Reasons: {', '.join(decision.reason_codes)}"
        )
    return 0 if decision.verdict == GateVerdict.ALLOW else 1


def _cmd_sweep(args: argparse.Namespace) -> int:
    config = load_policy_config(args.config)
    retriever = VectorRetriever(build_banking_corpus())
    cases = build_eval_cases()
    points = sweep_entailment_thresholds(cases, retriever, config)
    if args.format == "json":
        print(json.dumps([asdict(p) for p in points], indent=2))
    else:
        print("Ambig Gap | Grounded Recall | Unsafe Pass | Ambig Abstain | Net Cost/100")
        print("----------+-----------------+-------------+---------------+-------------")
        for p in points:
            print(
                f"{p.threshold:>9.2f} | {p.grounded_recall_pct:>14.2f}% | "
                f"{p.unsupported_pass_rate_pct:>10.2f}% | "
                f"{p.ambiguous_abstention_rate_pct:>12.2f}% | {p.net_cost_per_100:>+12.2f}"
            )
    return 0


def _cmd_floor(args: argparse.Namespace) -> int:
    config = load_policy_config(args.config)
    retriever = VectorRetriever(build_banking_corpus())
    clean_cases = build_clean_grounded_cases()
    decisions = [evaluate_faithfulness_gate(c, retriever, config) for c in clean_cases]
    failures = sum(1 for d in decisions if d.verdict != GateVerdict.ALLOW)
    floor = compute_resolution_floor(len(clean_cases), failures)
    if args.format == "json":
        print(json.dumps(asdict(floor), indent=2))
    else:
        print(
            f"Clean corpus N={floor.sample_size} | Observed failures={floor.observed_failures} | "
            f"1/N floor={floor.resolution_floor_pct:.2f}% | "
            f"95% upper bound={floor.upper_bound_95_pct:.2f}%"
        )
        for claim in floor.target_claims:
            status = "SUPPORTED" if claim["supported_by_sample"] else "UNSUPPORTED"
            print(
                f"  Target <= {claim['target_max_error_pct']:.2f}% error: {status} "
                f"(needs N>={claim['min_n_for_95pct_confidence']} at 95% CI)"
            )
    return 0


def _cmd_validate_payload(args: argparse.Namespace) -> int:
    config = load_policy_config(args.config)
    retriever = VectorRetriever(build_banking_corpus())
    chunk = retriever.get_chunk(args.chunk_id)
    if chunk is None:
        raise BedrockContractError(f"Chunk ID not found in corpus: {args.chunk_id}")
    payload = build_converse_payload(
        model_id=args.model_id,
        query=args.query,
        context_chunks=[chunk.text],
        cited_chunk_ids=[chunk.chunk_id],
        config=config,
    )
    print(json.dumps(payload, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build argument parser for the CLI."""
    parser = argparse.ArgumentParser(
        prog="bedrock-rag-gate",
        description="Enterprise banking RAG faithfulness gate for Amazon Bedrock.",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Path to policy.json (defaults to config/policy.json).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_cmp = sub.add_parser("compare", help="Compare baseline cosine gate vs faithfulness gate.")
    p_cmp.add_argument("--format", choices=("table", "json"), default="table")
    p_cmp.set_defaults(func=_cmd_compare)

    p_chk = sub.add_parser("check", help="Evaluate a single candidate answer against a chunk.")
    p_chk.add_argument("--query", required=True)
    p_chk.add_argument("--answer", required=True)
    p_chk.add_argument("--chunk-id", required=True)
    p_chk.add_argument("--format", choices=("table", "json"), default="table")
    p_chk.set_defaults(func=_cmd_check)

    p_swp = sub.add_parser("sweep", help="Sweep entailment threshold vs abstention cost.")
    p_swp.add_argument("--format", choices=("table", "json"), default="table")
    p_swp.set_defaults(func=_cmd_sweep)

    p_flr = sub.add_parser("floor", help="Audit clean-corpus 1/N resolution floor.")
    p_flr.add_argument("--format", choices=("table", "json"), default="table")
    p_flr.set_defaults(func=_cmd_floor)

    p_pay = sub.add_parser("validate-payload", help="Build & validate a Bedrock Converse payload.")
    p_pay.add_argument("--model-id", required=True)
    p_pay.add_argument("--query", required=True)
    p_pay.add_argument("--chunk-id", required=True)
    p_pay.set_defaults(func=_cmd_validate_payload)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint returning process exit codes (0, 1, or 2)."""
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
        return int(args.func(args))
    except (ConfigError, BedrockContractError, ValueError) as exc:
        print(f"Contract or configuration error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
