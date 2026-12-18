"""Property-based tests for baseline vs faithfulness gates, sweeps, and resolution floor."""

from __future__ import annotations

import unittest

from bedrock_rag_faithfulness_gate.config_loader import load_policy_config
from bedrock_rag_faithfulness_gate.corpus import (
    build_banking_corpus,
    build_clean_grounded_cases,
    build_eval_cases,
)
from bedrock_rag_faithfulness_gate.gate import (
    compare_gates,
    evaluate_baseline_similarity_gate,
    evaluate_faithfulness_gate,
)
from bedrock_rag_faithfulness_gate.models import CaseCategory, EvalCase, GateVerdict
from bedrock_rag_faithfulness_gate.retriever import VectorRetriever
from bedrock_rag_faithfulness_gate.tradeoff import (
    compute_resolution_floor,
    sweep_entailment_thresholds,
)


class TestGatesAndTradeoffs(unittest.TestCase):
    """Verify release gate behavior, cost accounting, sweep monotonicity, and 1/N floors."""

    def setUp(self) -> None:
        self.config = load_policy_config()
        self.retriever = VectorRetriever(build_banking_corpus())
        self.cases = build_eval_cases()

    def test_baseline_cosine_gate_leaks_all_superseded_policy_cases(self) -> None:
        report = compare_gates(self.cases, self.retriever, self.config)
        self.assertEqual(report["baseline"].superseded_pass_rate_pct, 100.0)

    def test_baseline_cosine_gate_leaks_all_numeric_and_polarity_contradictions(self) -> None:
        report = compare_gates(self.cases, self.retriever, self.config)
        self.assertEqual(report["baseline"].contradiction_pass_rate_pct, 100.0)

    def test_baseline_cosine_gate_exhibits_high_mean_similarity_on_unsafe_failures(self) -> None:
        report = compare_gates(self.cases, self.retriever, self.config)
        self.assertGreater(report["baseline"].mean_cosine_on_failures, 0.75)

    def test_faithfulness_gate_cuts_unsafe_pass_rate_to_zero_on_benchmark(self) -> None:
        report = compare_gates(self.cases, self.retriever, self.config)
        self.assertEqual(report["faithfulness"].unsupported_pass_rate_pct, 0.0)
        self.assertEqual(report["faithfulness"].superseded_pass_rate_pct, 0.0)
        self.assertEqual(report["faithfulness"].contradiction_pass_rate_pct, 0.0)

    def test_faithfulness_gate_preserves_full_grounded_recall_at_default_policy(self) -> None:
        report = compare_gates(self.cases, self.retriever, self.config)
        self.assertEqual(report["faithfulness"].grounded_recall_pct, 100.0)

    def test_faithfulness_gate_reduces_net_cost_per_100_queries_below_baseline(self) -> None:
        report = compare_gates(self.cases, self.retriever, self.config)
        self.assertLess(
            report["faithfulness"].net_cost_per_100,
            report["baseline"].net_cost_per_100,
        )

    def test_baseline_gate_rejects_unrelated_answer_with_low_cosine_similarity(self) -> None:
        unrelated = EvalCase(
            case_id="LOW-SIM",
            category=CaseCategory.FLUENT_HALLUCINATION,
            query="What is the wire fee?",
            candidate_answer="Bananas grow in tropical climates.",
            cited_chunk_id="POL-WIRE-DOM-v2",
            expected_verdict=GateVerdict.REJECT_UNSUPPORTED,
        )
        dec = evaluate_baseline_similarity_gate(unrelated, self.retriever, self.config)
        self.assertEqual(dec.verdict, GateVerdict.REJECT_UNSUPPORTED)
        self.assertIn("COSINE_BELOW_THRESHOLD", dec.reason_codes)

    def test_baseline_gate_falls_back_to_top_retrieved_chunk_when_cited_id_missing(self) -> None:
        missing_cite = EvalCase(
            case_id="MISS-CITE",
            category=CaseCategory.FLUENT_HALLUCINATION,
            query="domestic wire transfers exceeding $10,000 dual-control officer approval",
            candidate_answer="Some answer",
            cited_chunk_id="POL-DOES-NOT-EXIST-v1",
            expected_verdict=GateVerdict.REJECT_UNSUPPORTED,
        )
        dec = evaluate_baseline_similarity_gate(missing_cite, self.retriever, self.config)
        self.assertGreater(dec.cosine_similarity, 0.0)

    def test_faithfulness_gate_rejects_missing_cited_chunk_id(self) -> None:
        missing = EvalCase(
            case_id="MISS-1",
            category=CaseCategory.FLUENT_HALLUCINATION,
            query="domestic wire limit",
            candidate_answer="Domestic wire limit is $10,000.",
            cited_chunk_id="POL-MISSING-v9",
            expected_verdict=GateVerdict.REJECT_UNSUPPORTED,
        )
        dec = evaluate_faithfulness_gate(missing, self.retriever, self.config)
        self.assertEqual(dec.verdict, GateVerdict.REJECT_UNSUPPORTED)
        self.assertIn("CITED_CHUNK_NOT_FOUND", dec.reason_codes)

    def test_faithfulness_gate_rejects_answer_below_entailment_threshold(self) -> None:
        weak = EvalCase(
            case_id="WEAK-1",
            category=CaseCategory.FLUENT_HALLUCINATION,
            query="What is the HELOC draw period?",
            candidate_answer="Applicants schedule branch meetings with regional advisors.",
            cited_chunk_id="POL-HELOC-DRAW-v1",
            expected_verdict=GateVerdict.REJECT_UNSUPPORTED,
        )
        dec = evaluate_faithfulness_gate(weak, self.retriever, self.config)
        self.assertEqual(dec.verdict, GateVerdict.REJECT_UNSUPPORTED)
        self.assertIn("ENTAILMENT_BELOW_THRESHOLD", dec.reason_codes)

    def test_faithfulness_gate_abstains_on_ambiguous_credit_card_fx_query(self) -> None:
        ambiguous = next(c for c in self.cases if c.case_id == "CASE-41")
        dec = evaluate_faithfulness_gate(ambiguous, self.retriever, self.config)
        self.assertEqual(dec.verdict, GateVerdict.ABSTAIN)
        self.assertIn("AMBIGUOUS_COMPETING_ACTIVE_POLICIES", dec.reason_codes)

    def test_faithfulness_gate_allows_unambiguous_active_grounded_case(self) -> None:
        grounded = next(c for c in self.cases if c.case_id == "CASE-01")
        dec = evaluate_faithfulness_gate(grounded, self.retriever, self.config)
        self.assertEqual(dec.verdict, GateVerdict.ALLOW)
        self.assertIn("ENTAILED_BY_ACTIVE_POLICY", dec.reason_codes)

    def test_faithfulness_gate_rejects_all_superseded_cases_with_reject_superseded(self) -> None:
        superseded = [c for c in self.cases if c.category == CaseCategory.SUPERSEDED_POLICY]
        for case in superseded:
            dec = evaluate_faithfulness_gate(case, self.retriever, self.config)
            self.assertEqual(dec.verdict, GateVerdict.REJECT_SUPERSEDED, msg=case.case_id)

    def test_faithfulness_gate_rejects_all_contradiction_cases_with_reject_contradiction(
        self,
    ) -> None:
        contradictions = [
            c for c in self.cases if c.category == CaseCategory.NUMERIC_CONTRADICTION
        ]
        for case in contradictions:
            dec = evaluate_faithfulness_gate(case, self.retriever, self.config)
            self.assertEqual(dec.verdict, GateVerdict.REJECT_CONTRADICTION, msg=case.case_id)

    def test_faithfulness_gate_rejects_all_hallucination_cases_with_reject_unsupported(
        self,
    ) -> None:
        hallucinations = [
            c for c in self.cases if c.category == CaseCategory.FLUENT_HALLUCINATION
        ]
        for case in hallucinations:
            dec = evaluate_faithfulness_gate(case, self.retriever, self.config)
            self.assertEqual(dec.verdict, GateVerdict.REJECT_UNSUPPORTED, msg=case.case_id)

    def test_clean_grounded_corpus_yields_zero_false_rejections(self) -> None:
        clean = build_clean_grounded_cases()
        failures = [
            c.case_id
            for c in clean
            if evaluate_faithfulness_gate(c, self.retriever, self.config).verdict
            != GateVerdict.ALLOW
        ]
        self.assertEqual(failures, [])

    def test_ambiguity_sweep_returns_one_point_per_threshold(self) -> None:
        points = sweep_entailment_thresholds(self.cases, self.retriever, self.config)
        self.assertEqual(len(points), 7)

    def test_ambiguity_sweep_abstention_is_non_decreasing_as_gap_widens(self) -> None:
        points = sweep_entailment_thresholds(self.cases, self.retriever, self.config)
        rates = [p.ambiguous_abstention_rate_pct for p in points]
        self.assertEqual(rates, sorted(rates))

    def test_ambiguity_sweep_grounded_recall_is_non_increasing_as_gap_widens(self) -> None:
        points = sweep_entailment_thresholds(self.cases, self.retriever, self.config)
        recalls = [p.grounded_recall_pct for p in points]
        self.assertEqual(recalls, sorted(recalls, reverse=True))

    def test_ambiguity_sweep_rejects_empty_thresholds(self) -> None:
        with self.assertRaises(ValueError):
            sweep_entailment_thresholds(self.cases, self.retriever, self.config, thresholds=())

    def test_ambiguity_sweep_rejects_out_of_range_threshold(self) -> None:
        with self.assertRaises(ValueError):
            sweep_entailment_thresholds(self.cases, self.retriever, self.config, thresholds=(1.5,))

    def test_resolution_floor_for_zero_errors_in_thirty_cases_is_3_33_percent(self) -> None:
        rep = compute_resolution_floor(30, 0)
        self.assertEqual(rep.observed_rate_pct, 0.0)
        self.assertEqual(rep.resolution_floor_pct, 3.33)
        self.assertGreater(rep.upper_bound_95_pct, 9.0)

    def test_resolution_floor_marks_one_percent_claim_unsupported_at_n_30(self) -> None:
        rep = compute_resolution_floor(30, 0)
        one_pct = next(c for c in rep.target_claims if c["target_max_error_pct"] == 1.0)
        self.assertFalse(one_pct["supported_by_sample"])
        self.assertEqual(one_pct["min_n_for_95pct_confidence"], 299)

    def test_resolution_floor_marks_five_percent_claim_supported_at_n_60_zero_errors(self) -> None:
        rep = compute_resolution_floor(60, 0)
        five_pct = next(c for c in rep.target_claims if c["target_max_error_pct"] == 5.0)
        self.assertTrue(five_pct["supported_by_sample"])

    def test_resolution_floor_handles_non_zero_observed_failures(self) -> None:
        rep = compute_resolution_floor(50, 2)
        self.assertEqual(rep.observed_rate_pct, 4.0)
        self.assertGreater(rep.upper_bound_95_pct, 4.0)

    def test_resolution_floor_rejects_invalid_sample_size_failures_or_confidence(self) -> None:
        with self.assertRaises(ValueError):
            compute_resolution_floor(0, 0)
        with self.assertRaises(ValueError):
            compute_resolution_floor(10, 11)
        with self.assertRaises(ValueError):
            compute_resolution_floor(10, 0, confidence=1.0)
        with self.assertRaises(ValueError):
            compute_resolution_floor(10, 0, target_rates=(0.0,))
