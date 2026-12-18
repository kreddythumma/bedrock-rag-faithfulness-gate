# ADR-004: Explicit Abstention Cost Accounting on Ambiguous Queries

- **Status:** Accepted
- **Date:** 2026-06-01
- **Decision Makers:** Product Risk & Contact Center Operations

## Context

Not every banking RAG failure is a hallucination or a stale policy. Internal advisors frequently ask
segment-ambiguous questions such as "What is the credit card foreign transaction fee?" when two
equally active policies apply (`POL-CARD-FX-RETAIL-v1` at `3%` vs `POL-CARD-FX-WEALTH-v1` at `0%`).
Returning one segment's fee without clarifying the customer tier gives an accurate citation for the
wrong customer.

Conversely, abstaining on every query where two active chunks share vocabulary slows down branch
advisors and degrades grounded recall.

## Decision

Introduce a configurable `max_ambiguity_gap` parameter in `config/policy.json` (set to `0.05`) that
returns `ABSTAIN` when the top-2 active chunks belong to different policy families, both exceed
`0.20` similarity, and their cosine margin is `<= max_ambiguity_gap`. Price every verdict in a
transparent cost model (`costs` section of `config/policy.json`) so abstention (`+3.0`) is weighed
directly against unsupported claims (`+25.0`), superseded policies (`+20.0`), and polarity
contradictions (`+30.0`).

## Consequences

- **Positive:** At `max_ambiguity_gap = 0.05`, the gate maintains 100.00% grounded recall on active
  queries and lowers net cost from `+1354.17` (baseline) to `-37.50` per 100 queries.
- **Negative (Uncomfortable Truth):** At `0.05`, the gate abstains on only 50.00% of ambiguous
  segment queries (4 of 8). Widening `max_ambiguity_gap` to `0.25` reaches 100.00% ambiguous
  abstention but drops grounded recall to 71.43%. Closing the remaining gap requires structured
  account-segment metadata in the request rather than wider cosine margins.
