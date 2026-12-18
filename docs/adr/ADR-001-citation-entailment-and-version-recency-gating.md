# ADR-001: Citation Entailment and Version-Recency Gating over Cosine Similarity Thresholds

- **Status:** Accepted
- **Date:** 2026-06-01
- **Decision Makers:** Platform Architecture & Enterprise Banking AI Risk

## Context

Enterprise banking RAG services built on Amazon Bedrock and vector search commonly use a minimum
cosine similarity threshold (for example, `>= 0.35` or `>= 0.70`) as their CI release gate. In
practice, two answers that cite opposite banking obligations ("transfers exceeding $10,000 require
dual-control" vs "transfers not exceeding $10,000 require dual-control") or cite a superseded 2023
wire policy (`POL-WIRE-DOM-v1`, `$25,000`) share almost identical vocabulary with the query and the
policy text.

Across our 48-case deterministic banking benchmark, the baseline cosine similarity gate passes
100.00% of unsafe answers (26 of 26 superseded, numeric/polarity contradiction, and fluent
hallucination cases) with a mean cosine similarity of 0.8064 on those failures.

## Decision

Replace cosine-only release gating with a multi-stage faithfulness gate that verifies:

1. **Active policy recency:** the cited chunk must have `status == ACTIVE` and cover the configured
   `reference_date` (`effective_from <= reference_date <= effective_to`).
2. **Exact numeric consistency:** currencies, percentages, and time windows in the candidate answer
   must match the cited source chunk after normalization.
3. **Sentence-aligned polarity agreement:** local polarity cues around numeric thresholds
   (`not exceeding`, `no more than`, `under` vs `exceeding`, `at least`, `mandatory`) are checked
   against the best-aligned sentence of the cited chunk rather than pooled across the whole chunk.
4. **High-risk commitment screening:** ungrounded banking commitment terms (`waived`, `override`,
   `exempt`, `instant`, `unlimited`, `verbal`) absent from the cited chunk trigger rejection.

## Consequences

- **Positive:** Unsafe pass rate drops from 100.00% to 0.00% on the 48-case banking benchmark while
  retaining 100.00% grounded recall on active-policy queries.
- **Negative:** Lexical and polarity rules require explicit maintenance when new regulatory phrasing
  or non-English policy documents enter the corpus, and cannot catch subtle semantic paraphrases
  that avoid numeric or commitment tokens (see ADR-005).
