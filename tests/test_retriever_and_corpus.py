"""Property-based unit tests for deterministic TF-IDF retrieval and banking corpus."""

from __future__ import annotations

import unittest

from bedrock_rag_faithfulness_gate.corpus import (
    build_banking_corpus,
    build_clean_grounded_cases,
    build_eval_cases,
    inject_near_duplicate_distractors,
)
from bedrock_rag_faithfulness_gate.models import CaseCategory, PolicyChunk, PolicyStatus
from bedrock_rag_faithfulness_gate.retriever import VectorRetriever, is_chunk_active, tokenize


class TestRetrieverAndCorpus(unittest.TestCase):
    """Verify corpus integrity, effective-date filtering, and deterministic ranking."""

    def setUp(self) -> None:
        self.corpus = build_banking_corpus()
        self.retriever = VectorRetriever(self.corpus)

    def test_banking_corpus_contains_twenty_four_unique_chunk_ids(self) -> None:
        ids = [c.chunk_id for c in self.corpus]
        self.assertEqual(len(ids), 24)
        self.assertEqual(len(set(ids)), 24)

    def test_banking_corpus_includes_active_superseded_and_draft_statuses(self) -> None:
        statuses = {c.status for c in self.corpus}
        self.assertEqual(
            statuses,
            {PolicyStatus.ACTIVE, PolicyStatus.SUPERSEDED, PolicyStatus.DRAFT},
        )

    def test_every_superseded_chunk_points_to_an_existing_successor_chunk(self) -> None:
        ids = {c.chunk_id for c in self.corpus}
        superseded = [c for c in self.corpus if c.status == PolicyStatus.SUPERSEDED]
        self.assertGreaterEqual(len(superseded), 7)
        for chunk in superseded:
            self.assertIn(chunk.superseded_by, ids)

    def test_eval_suite_contains_forty_eight_unique_case_ids(self) -> None:
        cases = build_eval_cases()
        self.assertEqual(len(cases), 48)
        self.assertEqual(len({c.case_id for c in cases}), 48)

    def test_eval_suite_covers_all_five_case_categories(self) -> None:
        cats = {c.category for c in build_eval_cases()}
        self.assertEqual(cats, set(CaseCategory))

    def test_clean_grounded_suite_contains_thirty_active_cases(self) -> None:
        clean = build_clean_grounded_cases()
        self.assertEqual(len(clean), 30)
        self.assertTrue(all(c.category == CaseCategory.GROUNDED_ACTIVE for c in clean))

    def test_every_eval_case_cites_a_chunk_present_in_the_corpus(self) -> None:
        ids = {c.chunk_id for c in self.corpus}
        for case in build_eval_cases():
            self.assertIn(case.cited_chunk_id, ids)

    def test_tokenizer_preserves_currency_and_percentage_literals(self) -> None:
        tokens = tokenize("Transfers exceeding $10,000 incur a 2.5% fee.")
        self.assertIn("$10,000", tokens)
        self.assertIn("2.5%", tokens)
        self.assertNotIn("a", tokens)

    def test_tokenizer_returns_empty_list_for_stopwords_and_punctuation_only(self) -> None:
        self.assertEqual(tokenize("the and of in to!"), [])

    def test_is_chunk_active_returns_true_within_effective_window(self) -> None:
        chunk = self.retriever.get_chunk("POL-WIRE-DOM-v2")
        assert chunk is not None
        self.assertTrue(is_chunk_active(chunk, "2026-06-01"))

    def test_is_chunk_active_returns_false_for_superseded_chunk(self) -> None:
        chunk = self.retriever.get_chunk("POL-WIRE-DOM-v1")
        assert chunk is not None
        self.assertFalse(is_chunk_active(chunk, "2026-06-01"))

    def test_is_chunk_active_returns_false_for_future_draft_chunk(self) -> None:
        chunk = self.retriever.get_chunk("POL-BSA-CTR-v2")
        assert chunk is not None
        self.assertFalse(is_chunk_active(chunk, "2026-06-01"))

    def test_is_chunk_active_returns_false_before_effective_from_date(self) -> None:
        chunk = self.retriever.get_chunk("POL-WIRE-DOM-v2")
        assert chunk is not None
        self.assertFalse(is_chunk_active(chunk, "2025-03-31"))

    def test_is_chunk_active_returns_false_after_effective_to_date(self) -> None:
        bounded = PolicyChunk(
            chunk_id="POL-TMP-v1",
            policy_family="TMP",
            policy_version=1,
            status=PolicyStatus.ACTIVE,
            effective_from="2025-01-01",
            effective_to="2025-12-31",
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text="Temporary active rule.",
        )
        self.assertTrue(is_chunk_active(bounded, "2025-06-01"))
        self.assertFalse(is_chunk_active(bounded, "2026-01-01"))

    def test_retriever_rejects_empty_chunk_sequence(self) -> None:
        with self.assertRaises(ValueError):
            VectorRetriever([])

    def test_retriever_rejects_top_k_below_one(self) -> None:
        with self.assertRaises(ValueError):
            self.retriever.retrieve("wire transfer", top_k=0)

    def test_active_only_retrieval_never_returns_superseded_or_draft_chunks(self) -> None:
        results = self.retriever.retrieve(
            "domestic wire transfers exceeding $25,000 dual-control",
            top_k=10,
            active_only=True,
            reference_date="2026-06-01",
        )
        self.assertTrue(all(r.chunk.status == PolicyStatus.ACTIVE for r in results))

    def test_unfiltered_retrieval_surfaces_superseded_chunk_for_stale_threshold_query(self) -> None:
        results = self.retriever.retrieve(
            "domestic wire transfers exceeding $25,000 dual-control",
            top_k=3,
            active_only=False,
            reference_date="2026-06-01",
        )
        self.assertEqual(results[0].chunk.chunk_id, "POL-WIRE-DOM-v1")

    def test_retrieval_ranking_is_deterministic_across_repeated_calls(self) -> None:
        q = "international SWIFT wire transfers outbound fee"
        first = self.retriever.retrieve(q, top_k=5, active_only=True)
        second = self.retriever.retrieve(q, top_k=5, active_only=True)
        self.assertEqual(first, second)

    def test_cosine_between_identical_non_empty_texts_is_one(self) -> None:
        sim = self.retriever.cosine_between_texts(
            "Domestic wire transfers exceeding $10,000 require approval.",
            "Domestic wire transfers exceeding $10,000 require approval.",
        )
        self.assertAlmostEqual(sim, 1.0, places=5)

    def test_cosine_between_empty_or_stopword_texts_is_zero(self) -> None:
        self.assertEqual(self.retriever.cosine_between_texts("", "wire transfer"), 0.0)
        self.assertEqual(self.retriever.cosine_between_texts("the and of", "wire"), 0.0)

    def test_get_chunk_returns_none_for_unknown_chunk_id(self) -> None:
        self.assertIsNone(self.retriever.get_chunk("POL-UNKNOWN-v99"))

    def test_inject_near_duplicate_distractors_appends_exact_count_marked_as_distractors(
        self,
    ) -> None:
        extended = inject_near_duplicate_distractors(self.corpus, 12)
        self.assertEqual(len(extended), len(self.corpus) + 12)
        distractors = [c for c in extended if c.is_distractor]
        self.assertEqual(len(distractors), 12)

    def test_inject_near_duplicate_distractors_rejects_negative_count(self) -> None:
        with self.assertRaises(ValueError):
            inject_near_duplicate_distractors(self.corpus, -1)
