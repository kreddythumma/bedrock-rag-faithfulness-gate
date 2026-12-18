# ADR-003: Policy Supersession Metadata and Effective-Date Pre-Filtering

- **Status:** Accepted
- **Date:** 2026-06-01
- **Decision Makers:** Banking Knowledge Engineering & Compliance

## Context

Banking policies change on explicit calendar dates (for example, domestic wire dual-control dropped
from `$25,000` in `POL-WIRE-DOM-v1` to `$10,000` in `POL-WIRE-DOM-v2` on `2025-04-01`, and same-day
ACH limits increased from `$100,000` to `$1,000,000` on `2025-10-01`). When older policy chunks
remain in a vector store for audit history, unfiltered vector search retrieves them with high cosine
similarity whenever a user mentions a legacy threshold or phrasing.

Deleting historical chunks is unacceptable because regulatory audits require reconstructing which
policy applied on a past dispute date.

## Decision

Store lifecycle metadata (`status`, `effective_from`, `effective_to`, `superseded_by`) alongside
every chunk in both the Python domain model and the PostgreSQL `pgvector` schema
(`contracts/sql/01_policy_vector_chunks.sql`), and enforce **effective-date pre-filtering** before
vector ranking via an explicit `reference_date` parameter:

- Never read system wall-clock time (`date.today()`) inside retrieval or verification logic; pass
  `reference_date` explicitly from `config/policy.json` or the Java 17 client request
  (`contracts/java/KnowledgeRetrievalClient.java`).
- Reject any candidate answer citing a `SUPERSEDED` or future `DRAFT` chunk with
  `REJECT_SUPERSEDED` regardless of lexical similarity.

## Consequences

- **Positive:** Historical audit queries remain reproducible by supplying a past `reference_date`,
  while live queries block 100% of superseded and draft policy citations (0.00% superseded pass rate).
- **Negative:** Upstream document ingestion pipelines must populate `effective_from`,
  `effective_to`, and `superseded_by` accurately; unlabelled archive memos indexed as `ACTIVE` still
  behave as near-duplicate distractors (measured in Experiment 3).
