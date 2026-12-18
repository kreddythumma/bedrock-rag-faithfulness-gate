# ADR-002: Deterministic Local Corpus and Lexical/Numeric Verifier over Live Bedrock API Calls in CI

- **Status:** Accepted
- **Date:** 2026-06-01
- **Decision Makers:** Platform Architecture & Release Engineering

## Context

Running live Amazon Bedrock Runtime (`converse`) calls or an LLM-as-a-judge model inside every CI
pull request introduces three operational failures:

1. **Non-determinism:** even at `temperature=0.0`, foundation model backend updates and floating-point
   batching shift edge-case verdicts across runs, making exact-anchor receipt verification flaky.
2. **Credential and network coupling:** CI runners require AWS IAM credentials, VPC egress, and
   per-token spend, blocking offline verification by external reviewers or air-gapped build agents.
3. **Slow failure attribution:** when a CI job fails, engineers cannot tell whether a prompt edit,
   a retriever change, or an upstream Bedrock model revision caused the regression.

## Decision

Adopt the boring, deterministic choice for CI:

- Commit a seeded, 24-chunk enterprise banking policy corpus and 48 labeled QA cases directly in
  `src/bedrock_rag_faithfulness_gate/corpus.py`.
- Implement a zero-dependency stdlib TF-IDF retriever and sentence-aligned numeric/polarity verifier
  so `make verify` runs completely offline in under 5 seconds.
- Isolate live Amazon Bedrock Runtime execution behind `bedrock_adapter.py`, which validates every
  wire contract rule (`modelId` prefix, token bounds, temperature `<= 0.2`, chunk ID pattern, ISO
  date) **before** executing `import boto3`, pinned by an import-refusal unit test.

## Consequences

- **Positive:** Every number in `README.md` and `docs/metrics.json` reproduces bit-for-bit on any
  laptop or Python 3.11-3.13 CI runner with zero AWS credentials.
- **Negative:** Offline CI validates retrieval ranking, supersession filtering, numeric/polarity
  entailment, and Bedrock payload contracts, but does not measure live LLM generation drift on
  unseen user phrasing (documented explicitly in ADR-005).
