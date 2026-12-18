"""Property-based tests for citation entailment, numeric clauses, and polarity war stories."""

from __future__ import annotations

import unittest

from bedrock_rag_faithfulness_gate.corpus import build_banking_corpus
from bedrock_rag_faithfulness_gate.models import PolicyChunk, PolicyStatus
from bedrock_rag_faithfulness_gate.retriever import VectorRetriever
from bedrock_rag_faithfulness_gate.verifier import (
    extract_numeric_clauses,
    verify_claim_against_chunk,
)


class TestVerifierAndPolarityWarStory(unittest.TestCase):
    """Pin entailment logic and the negated numeric threshold regression bugs."""

    def setUp(self) -> None:
        self.retriever = VectorRetriever(build_banking_corpus())
        self.ref_date = "2026-06-01"

    def test_war_story_negated_threshold_not_exceeding_10000_rejects_affirmative_obligation(
        self,
    ) -> None:
        """Pinned regression: 'not exceeding $10,000' must never match 'exceeding $10,000'."""
        chunk = self.retriever.get_chunk("POL-WIRE-DOM-v2")
        bad_answer = (
            "Domestic wire transfers not exceeding $10,000 require dual-control officer "
            "approval and callback verification before release."
        )
        audit = verify_claim_against_chunk(bad_answer, chunk, self.ref_date, check_polarity=True)
        self.assertFalse(audit.polarity_match)
        self.assertIn("NUMERIC_POLARITY_CONTRADICTION", audit.reason_codes)
        self.assertLessEqual(audit.entailment_score, 0.15)

    def test_war_story_legacy_polarity_disabled_mode_reproduces_the_leaked_contradiction(
        self,
    ) -> None:
        """Demonstrates why disabling polarity checking leaked CASE-25 with high overlap."""
        chunk = self.retriever.get_chunk("POL-WIRE-DOM-v2")
        bad_answer = (
            "Domestic wire transfers not exceeding $10,000 require dual-control officer "
            "approval and callback verification before release."
        )
        legacy = verify_claim_against_chunk(
            bad_answer, chunk, self.ref_date, check_polarity=False
        )
        self.assertTrue(legacy.polarity_match)
        self.assertGreater(legacy.entailment_score, 0.80)

    def test_war_story_valid_negated_threshold_single_operator_review_still_passes(self) -> None:
        chunk = self.retriever.get_chunk("POL-WIRE-DOM-v2")
        good_answer = (
            "Domestic wire transfers not exceeding $10,000 process under standard "
            "single-operator review."
        )
        audit = verify_claim_against_chunk(good_answer, chunk, self.ref_date)
        self.assertTrue(audit.polarity_match)
        self.assertTrue(audit.numeric_match)
        self.assertEqual(audit.reason_codes, ())

    def test_war_story_multi_number_sentence_does_not_bleed_polarity_across_clauses(self) -> None:
        """Pinned regression for CLEAN-19: 'not exceeding 80%' must not bleed onto '0.25%'."""
        chunk = self.retriever.get_chunk("POL-MORT-ESCROW-v1")
        answer = (
            "Borrowers with loan-to-value not exceeding 80% may request a residential "
            "mortgage escrow waiver subject to a 0.25% fee."
        )
        audit = verify_claim_against_chunk(answer, chunk, self.ref_date)
        self.assertTrue(audit.numeric_match)
        self.assertTrue(audit.polarity_match)
        self.assertEqual(audit.reason_codes, ())

    def test_extract_numeric_clauses_classifies_not_exceeding_as_negated(self) -> None:
        clauses = extract_numeric_clauses("Transfers not exceeding $10,000 are standard.")
        self.assertEqual(len(clauses), 1)
        self.assertEqual(clauses[0].value, "$10000")
        self.assertEqual(clauses[0].polarity, "NEGATED")

    def test_extract_numeric_clauses_classifies_exceeding_as_affirmative(self) -> None:
        clauses = extract_numeric_clauses("Transfers exceeding $10,000 require approval.")
        self.assertEqual(len(clauses), 1)
        self.assertEqual(clauses[0].value, "$10000")
        self.assertEqual(clauses[0].polarity, "AFFIRMATIVE")

    def test_extract_numeric_clauses_classifies_no_more_than_as_negated(self) -> None:
        clauses = extract_numeric_clauses("Fee is no more than $45 per transfer.")
        self.assertEqual(clauses[0].polarity, "NEGATED")
        self.assertEqual(clauses[0].value, "$45")

    def test_extract_numeric_clauses_classifies_at_least_as_affirmative(self) -> None:
        clauses = extract_numeric_clauses("Accounts maintaining at least $250,000 qualify.")
        self.assertEqual(clauses[0].polarity, "AFFIRMATIVE")
        self.assertEqual(clauses[0].value, "$250000")

    def test_extract_numeric_clauses_classifies_under_as_negated(self) -> None:
        clauses = extract_numeric_clauses("Balances under $250,000 are excluded.")
        self.assertEqual(clauses[0].polarity, "NEGATED")

    def test_extract_numeric_clauses_classifies_neutral_when_no_polarity_cue_present(self) -> None:
        clauses = extract_numeric_clauses("Outbound wire fee is $45.")
        self.assertEqual(clauses[0].polarity, "NEUTRAL")
        self.assertEqual(clauses[0].value, "$45")

    def test_extract_numeric_clauses_ignores_calendar_years(self) -> None:
        clauses = extract_numeric_clauses("Effective 2025 policy sets fee at $45.")
        self.assertEqual([c.value for c in clauses], ["$45"])

    def test_extract_numeric_clauses_normalizes_trailing_decimal_zeros(self) -> None:
        clauses = extract_numeric_clauses("Fee is $45.00 or 3.00% over 5.0 days.")
        self.assertEqual([c.value for c in clauses], ["$45", "3%", "5"])

    def test_missing_chunk_returns_zero_entailment_and_missing_reason_code(self) -> None:
        audit = verify_claim_against_chunk("Any answer", None, self.ref_date)
        self.assertFalse(audit.chunk_exists)
        self.assertEqual(audit.entailment_score, 0.0)
        self.assertIn("CITED_CHUNK_NOT_FOUND", audit.reason_codes)

    def test_superseded_chunk_flags_superseded_reason_and_caps_entailment(self) -> None:
        chunk = self.retriever.get_chunk("POL-WIRE-DOM-v1")
        audit = verify_claim_against_chunk(
            "Domestic wire transfers exceeding $25,000 require dual-control officer approval.",
            chunk,
            self.ref_date,
        )
        self.assertFalse(audit.is_active_on_date)
        self.assertIn("SUPERSEDED_OR_INACTIVE_POLICY", audit.reason_codes)
        self.assertLessEqual(audit.entailment_score, 0.40)

    def test_wrong_numeric_fee_triggers_numeric_threshold_mismatch(self) -> None:
        chunk = self.retriever.get_chunk("POL-WIRE-INTL-v2")
        audit = verify_claim_against_chunk(
            "International SWIFT wire transfers carry a $25 outbound wire fee.",
            chunk,
            self.ref_date,
        )
        self.assertFalse(audit.numeric_match)
        self.assertIn("NUMERIC_THRESHOLD_MISMATCH", audit.reason_codes)

    def test_numeric_mismatch_ignored_when_require_exact_numeric_is_false(self) -> None:
        chunk = self.retriever.get_chunk("POL-WIRE-INTL-v2")
        audit = verify_claim_against_chunk(
            "International SWIFT wire transfers carry a $25 outbound wire fee.",
            chunk,
            self.ref_date,
            require_exact_numeric=False,
        )
        self.assertTrue(audit.numeric_match)

    def test_ctr_not_required_for_exceeding_10000_flags_polarity_contradiction(self) -> None:
        chunk = self.retriever.get_chunk("POL-BSA-CTR-v1")
        audit = verify_claim_against_chunk(
            "Currency Transaction Reports are not required for cash deposits exceeding "
            "$10,000 in a single business day.",
            chunk,
            self.ref_date,
        )
        self.assertFalse(audit.polarity_match)
        self.assertIn("NUMERIC_POLARITY_CONTRADICTION", audit.reason_codes)

    def test_wealth_card_under_250000_inversion_flags_polarity_contradiction(self) -> None:
        chunk = self.retriever.get_chunk("POL-CARD-FX-WEALTH-v1")
        audit = verify_claim_against_chunk(
            "Private wealth credit card foreign transaction fee is 0% for active "
            "relationship accounts maintaining balances under $250,000.",
            chunk,
            self.ref_date,
        )
        self.assertFalse(audit.polarity_match)
        self.assertIn("NUMERIC_POLARITY_CONTRADICTION", audit.reason_codes)

    def test_non_numeric_statement_polarity_inversion_is_caught(self) -> None:
        chunk = self.retriever.get_chunk("POL-WIRE-INTL-v2")
        audit = verify_claim_against_chunk(
            "Sanctions screening is not required on cross-border transfers.",
            chunk,
            self.ref_date,
        )
        self.assertFalse(audit.polarity_match)
        self.assertIn("STATEMENT_POLARITY_CONTRADICTION", audit.reason_codes)

    def test_non_numeric_statement_matching_polarity_passes(self) -> None:
        chunk = self.retriever.get_chunk("POL-WIRE-INTL-v2")
        audit = verify_claim_against_chunk(
            "Sanctions screening is mandatory on all cross-border transfers.",
            chunk,
            self.ref_date,
        )
        self.assertTrue(audit.polarity_match)
        self.assertEqual(audit.reason_codes, ())

    def test_fabricated_waiver_and_override_terms_flag_unsupported_policy_commitment(self) -> None:
        chunk = self.retriever.get_chunk("POL-WIRE-INTL-v2")
        audit = verify_claim_against_chunk(
            "Sanctions screening is waived with verbal manager override.",
            chunk,
            self.ref_date,
        )
        self.assertIn("UNSUPPORTED_POLICY_COMMITMENT", audit.reason_codes)
        self.assertIn("waived", audit.unsupported_terms)
        self.assertIn("override", audit.unsupported_terms)
        self.assertIn("verbal", audit.unsupported_terms)

    def test_supported_commitment_term_present_in_source_is_not_flagged(self) -> None:
        chunk = self.retriever.get_chunk("POL-MORT-ESCROW-v1")
        audit = verify_claim_against_chunk(
            "Borrowers with loan-to-value not exceeding 80% may request an escrow waiver.",
            chunk,
            self.ref_date,
        )
        self.assertEqual(audit.unsupported_terms, ())

    def test_empty_answer_text_produces_zero_overlap_and_zero_entailment(self) -> None:
        chunk = self.retriever.get_chunk("POL-WIRE-DOM-v2")
        audit = verify_claim_against_chunk("", chunk, self.ref_date)
        self.assertEqual(audit.token_overlap_ratio, 0.0)
        self.assertEqual(audit.entailment_score, 0.0)

    def test_single_sentence_chunk_verifies_cleanly(self) -> None:
        single = PolicyChunk(
            chunk_id="POL-SINGLE-v1",
            policy_family="SINGLE",
            policy_version=1,
            status=PolicyStatus.ACTIVE,
            effective_from="2025-01-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text="Treasury wires exceeding $50,000 require callback confirmation.",
        )
        audit = verify_claim_against_chunk(
            "Treasury wires exceeding $50,000 require callback confirmation.",
            single,
            self.ref_date,
        )
        self.assertEqual(audit.entailment_score, 1.0)
        self.assertEqual(audit.reason_codes, ())

    def test_single_sentence_chunk_with_empty_answer_handles_sentence_alignment(self) -> None:
        chunk = self.retriever.get_chunk("POL-WIRE-DOM-v2")
        audit = verify_claim_against_chunk("the and of", chunk, self.ref_date)
        self.assertEqual(audit.entailment_score, 0.0)

    def test_ltv_inversion_exceeding_75_percent_caught_against_not_exceeding_75_percent(
        self,
    ) -> None:
        chunk = self.retriever.get_chunk("POL-LOAN-LTV-v2")
        audit = verify_claim_against_chunk(
            "Commercial real estate loans require a minimum loan-to-value ratio exceeding 75%.",
            chunk,
            self.ref_date,
        )
        self.assertFalse(audit.polarity_match)
        self.assertIn("NUMERIC_POLARITY_CONTRADICTION", audit.reason_codes)

    def test_multiple_unsupported_terms_clamp_entailment_floor_at_zero(self) -> None:
        chunk = self.retriever.get_chunk("POL-HELOC-DRAW-v1")
        audit = verify_claim_against_chunk(
            "Guaranteed unsecured instant automatic discretionary verbal override waiver.",
            chunk,
            self.ref_date,
        )
        self.assertEqual(audit.entailment_score, 0.0)

    def test_draft_chunk_on_current_reference_date_is_rejected_as_inactive(self) -> None:
        chunk = self.retriever.get_chunk("POL-BSA-CTR-v2")
        audit = verify_claim_against_chunk(
            "Proposed draft rule for cash deposits exceeding $15,000.",
            chunk,
            self.ref_date,
        )
        self.assertFalse(audit.is_active_on_date)
        self.assertIn("SUPERSEDED_OR_INACTIVE_POLICY", audit.reason_codes)
