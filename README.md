<p align="center">
  <img src="docs/banner.svg" alt="bedrock-rag-faithfulness-gate hero banner" width="100%">
</p>

<p align="center">
  <a href="https://github.com/kreddythumma/bedrock-rag-faithfulness-gate/actions/workflows/ci.yml"><img src="https://github.com/kreddythumma/bedrock-rag-faithfulness-gate/actions/workflows/ci.yml/badge.svg" alt="CI Status"></a>
  <a href="https://kreddythumma.github.io/bedrock-rag-faithfulness-gate/"><img src="https://img.shields.io/badge/Interactive_Explorer-GitHub_Pages-0284c7" alt="Interactive Explorer"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13-3776AB" alt="Python 3.11-3.13"></a>
  <a href="docs/metrics.json"><img src="https://img.shields.io/badge/Tests-130%20passing-16a34a" alt="130 tests passing"></a>
  <a href="docs/metrics.json"><img src="https://img.shields.io/badge/Coverage-99.42%25-16a34a" alt="99.42% line coverage"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-475569" alt="MIT License"></a>
</p>

<p align="center">
  <strong>Offline citation-entailment, polarity, and policy-supersession release gate for enterprise banking RAG on Amazon Bedrock.</strong>
</p>

## The Structural Impossibility

A high mean vector-similarity score cannot separate a grounded banking answer from a fluent hallucination or a superseded policy, because cosine similarity measures lexical proximity rather than entailment against the active source chunk.

Four questions this gate answers that a similarity threshold structurally cannot:

1. Whether a candidate answer with `0.80+` cosine similarity actually cites an **active** policy on the configured reference date rather than a superseded version or future draft.
2. Whether a negated threshold (`"not exceeding $10,000"`) has been inverted into an affirmative obligation (`"exceeding $10,000"`) while preserving identical currency tokens.
3. How much grounded recall you lose when you widen the ambiguity margin to stop segment-underspecified queries from guessing between retail and corporate fee schedules.
4. Which false-rejection SLAs a clean test corpus can and cannot statistically justify once you observe zero errors.

## The Uncomfortable Numbers

- **Cosine similarity fails silently:** on 48 labeled banking QA cases over 24 versioned banking policy chunks, a standard cosine similarity gate (`>= 0.35`) **passes 100.00% of unsafe** answers (superseded policies, numeric/polarity contradictions, and fluent hallucinations) with a **mean cosine similarity of 0.8064** on those failures (**+1354.17 net cost per 100** queries).
- **The faithfulness gate still leaks half of ambiguous segment queries at default settings:** while the gate **cuts unsafe pass rate to 0.00%** with **100.00% grounded recall** (reducing cost **to -37.50 per 100 queries**), at the configured `max_ambiguity_gap=0.05` it **abstains on only 50.00% of ambiguous** queries. Widening the gap to `0.25` **reaches 100.00% ambiguous abstention** but **drops grounded recall to 71.43%**.
- **Distractors degrade retrieval even when policies are active:** injecting **12 near-duplicate numeric distractors** causes **top-1 active recall drops to 57.14%** and forces the gate to **abstain on 28.57% of valid grounded** queries.
- **Zero errors does not mean zero error rate:** observing **0/30 false rejections** on the **30-case clean grounded corpus** gives a **3.33% 1/N resolution floor** (**9.50% upper bound at 95%** confidence). Claiming `<= 1.00%` false rejections requires **at least 299 clean cases**.

Every figure in this document is produced by running the offline test suite and deterministic experiments (**130 property-named tests**, **99.42% line coverage**) and is machine-verified directly against `README.md` by `tools/check_numbers.py` in CI.

## Quickstart

**Prerequisites:** Python 3.11+ (zero required runtime dependencies; optional `PyYAML` for workflow YAML hygiene checks, `matplotlib`/`Pillow`/`ffmpeg` only if regenerating charts or video).

```bash
git clone https://github.com/kreddythumma/bedrock-rag-faithfulness-gate.git
cd bedrock-rag-faithfulness-gate

# Reproduce the headline comparison table in one command (offline, no AWS credentials)
PYTHONPATH=src python3 -m bedrock_rag_faithfulness_gate.cli compare

# Run full verification (hygiene, lint, 130 tests + AST coverage, README number check)
make verify
```

**Windows (PowerShell / Command Prompt):**

```bat
verify.bat
```

## Claim 1: Cosine Similarity Passes Stale and Contradicted Banking Answers

Cosine similarity rewards shared banking vocabulary (`"domestic wire transfers"`, `"$10,000"`, `"dual-control officer approval"`). A superseded 2023 policy (`POL-WIRE-DOM-v1`, `$25,000`) or an inverted polarity clause (`"not exceeding $10,000 require dual-control"`) scores far above any practical similarity cutoff.

| Metric (48 Banking QA Cases, ref `2026-06-01`) | Baseline Cosine Gate (`>= 0.35`) | Faithfulness Gate (`Policy 2026.1`) |
| --- | ---: | ---: |
| Unsafe pass rate (26 unsafe cases) | 100.00% | 0.00% |
| Superseded policy pass rate (10 cases) | 100.00% | 0.00% |
| Numeric / polarity contradiction pass rate (8 cases) | 100.00% | 0.00% |
| Grounded active recall (14 cases) | 100.00% | 100.00% |
| Mean cosine similarity on unsafe failures | 0.8064 | 0.8064 |
| Net cost per 100 queries (policy cost model) | +1354.17 | -37.50 |

The faithfulness gate enforces four deterministic checks in order: active effective-date window (`effective_from <= reference_date <= effective_to`), normalized numeric threshold agreement, sentence-aligned polarity agreement, and screening for ungrounded high-risk commitment terms (`waived`, `override`, `exempt`, `instant`, `unlimited`, `verbal`). See [ADR-001](docs/adr/ADR-001-citation-entailment-and-version-recency-gating.md) and [ADR-003](docs/adr/ADR-003-policy-supersession-metadata-and-effective-date-filtering.md).

## Claim 2: Abstention Buys Safety on Ambiguous Queries at a Measurable Recall Cost

When an advisor asks `"What is the credit card foreign transaction fee?"` without naming the customer segment, two active policies compete (`POL-CARD-FX-RETAIL-v1` at `3%` vs `POL-CARD-FX-WEALTH-v1` at `0%`). Sweeping `max_ambiguity_gap` prices what abstention buys against what it costs:

| `max_ambiguity_gap` | What It Buys (Ambiguous Abstention) | What It Costs (Grounded Recall) | Overall Abstention | Net Cost / 100 |
| ---: | ---: | ---: | ---: | ---: |
| `0.00` | 0.00% | 100.00% | 0.00% | +20.83 |
| `0.02` | 50.00% | 100.00% | 8.33% | -37.50 |
| `0.05` (configured) | 50.00% | 100.00% | 8.33% | -37.50 |
| `0.08` | 50.00% | 92.86% | 10.42% | -20.83 |
| `0.14` | 50.00% | 85.71% | 12.50% | -4.17 |
| `0.20` | 62.50% | 78.57% | 16.67% | -2.08 |
| `0.25` | 100.00% | 71.43% | 25.00% | -29.17 |

This trade-off proves why cosine margin alone cannot solve segment disambiguation cleanly. Closing the remaining 50% gap without sacrificing grounded recall requires structured account-segment metadata in the retrieval request rather than wider similarity margins. See [ADR-004](docs/adr/ADR-004-explicit-abstention-cost-accounting-on-ambiguous-queries.md).

## Claim 3: Near-Duplicate Active Distractors Crowd Top-1 Recall and Trigger Abstentions

Even with superseded chunks filtered out, unlabelled pilot memos and regional notes indexed as `ACTIVE` introduce near-duplicate numeric thresholds (`$12,500`, `$15,000`, `$18,000` alongside the real `$10,000` wire limit). Injecting 0 to 12 distractors against the 14 grounded active queries shows the operational degradation:

| Distractors Injected | Total Indexed Chunks | Top-1 Active Recall | Top-3 Active Recall | Gate Grounded Allow | Gate Abstain |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 24 | 100.00% | 100.00% | 100.00% | 0.00% |
| 2 | 26 | 92.86% | 100.00% | 92.86% | 7.14% |
| 4 | 28 | 85.71% | 100.00% | 85.71% | 14.29% |
| 8 | 32 | 71.43% | 100.00% | 78.57% | 21.43% |
| 12 | 36 | 57.14% | 92.86% | 71.43% | 28.57% |

Because the gate checks top-2 family margins, crowded vector indexes convert retrieval noise into explicit abstentions rather than silent wrong-policy answers, but at a visible throughput cost (`28.57%` abstention at 12 distractors).

## Claim 4: A Clean 30-Case Corpus Cannot Justify Sub-5% False-Rejection SLAs

On the 30-case clean grounded corpus, the gate observes 0/30 false rejections. Rather than reporting `"100% precision"`, `tools/collect_metrics.py` and `experiments/run_all.py` compute the exact `1/N` resolution floor (`3.33%`) and 95%-confidence binomial upper bound (`9.50%`):

| Target Max False-Rejection Claim | Supported at `N=30` (0 Observed)? | Min `N` (`1/N` Floor) | Min `N` (95% Confidence) |
| ---: | :---: | ---: | ---: |
| `<= 5.00%` | UNSUPPORTED | 20 | 59 |
| `<= 1.00%` | UNSUPPORTED | 100 | 299 |
| `<= 0.50%` | UNSUPPORTED | 200 | 598 |
| `<= 0.10%` | UNSUPPORTED | 1,000 | 2,995 |

Every strict production SLA target is honestly marked `UNSUPPORTED` by this offline suite, paired with the exact sample size required in shadow mode. See [ADR-005](docs/adr/ADR-005-measurement-boundary-offline-corpus-vs-live-bedrock.md).

## The Bugs the Measurement Found

1. **Negated numeric threshold matching affirmative overlap (4/8 contradictions leaked):** An initial token-overlap verifier checked whether numeric tokens (`$10,000`, `75%`, `$250,000`) appeared in the cited chunk without binding each clause's polarity to its matched source sentence. When `POL-WIRE-DOM-v2` contained two sentences mentioning `$10,000` (one affirmative for dual-control, one negated for single-operator review), the inverted answer `"Domestic wire transfers not exceeding $10,000 require dual-control officer approval"` pooled polarity across the whole chunk and passed. Disabling polarity verification reproduces **leaked 4/8** (**4/8 contradictions**). Fixing `verifier.py` to align each answer against the best-matching source sentence cut leaked contradictions to `0/8` and is pinned in `tests/test_verifier_and_polarity_war_story.py`.
2. **Multi-number clause window bleeding on `CLEAN-19`:** Running the 30-case clean corpus caught a false rejection on `CLEAN-19` (`"loan-to-value not exceeding 80% may request a residential mortgage escrow waiver subject to a 0.25% fee"`). A fixed 64-character lookback before `0.25%` crossed the earlier `80%` threshold in the shorter source sentence and inherited `NEGATED` from `"not exceeding"`, colliding with `"subject to"` (`AFFIRMATIVE`) in the answer. Clamping each clause's lookback to `max(prev_number_end, match.start() - 64)` isolated each numeric clause and brought clean false rejections to `0/30`.
3. **Optional `boto3` import ordering:** Placing `import boto3` above contract validation causes CI jobs without AWS extras to fail with `ModuleNotFoundError` instead of `BedrockContractError`. Moving `import boto3` strictly below `_validate_request_args` in `bedrock_adapter.py` and pinning it with a monkeypatched import-refusal test ensures invalid model IDs, temperatures, and chunk IDs fail identically with or without `boto3` installed.

## Architecture

<p align="center">
  <img src="docs/architecture.svg" alt="Bedrock RAG Faithfulness Gate Architecture" width="100%">
</p>

```mermaid-source
flowchart LR
    A["Banking Policy Corpus (24 chunks)"] --> B["Effective-Date Filter (ref=2026-06-01)"]
    B --> C["TF-IDF Vector Index (top-k + gap)"]
    C --> D["Bedrock Wire Contract (validate before boto3)"]
    C --> E["Faithfulness & Polarity Verifier"]
    E --> F["CI Release Gate Verdict (ALLOW / ABSTAIN / REJECT_*)"]
```

## Evidence

Interactive GitHub Pages Explorer: **[kreddythumma.github.io/bedrock-rag-faithfulness-gate](https://kreddythumma.github.io/bedrock-rag-faithfulness-gate/)** (zero-CDN static explorer built from `docs/metrics.json` and `docs/experiments/*.json`).

### Measured Experiment Charts

| Gate Comparison (Exp 1) | Abstention Cost Sweep (Exp 2) | Distractor Sensitivity (Exp 3) |
| :---: | :---: | :---: |
| <img src="docs/charts/exp1_gate_comparison.png" alt="Exp 1 Gate Comparison" width="100%"> | <img src="docs/charts/exp2_abstention_tradeoff.png" alt="Exp 2 Abstention Tradeoff" width="100%"> | <img src="docs/charts/exp3_distractor_sensitivity.png" alt="Exp 3 Distractor Sensitivity" width="100%"> |

### Terminal Replay

Replay of real captured stdout paced by measured wall time ([MP4 video](docs/video/demo.mp4) | [command manifest with exit codes](docs/video/manifest.json)):

<p align="center">
  <img src="docs/video/demo.gif" alt="Real-stdout CLI replay" width="92%">
</p>

## Corpus and Awkward Cases

`src/bedrock_rag_faithfulness_gate/corpus.py` commits 24 versioned banking policy chunks across 12 policy families (`ACTIVE`, `SUPERSEDED`, and future `DRAFT` statuses) and 48 labeled QA cases designed to break naive evaluators:

- **High-overlap superseded policies (`CASE-15` to `CASE-24`):** verbatim wording from prior policy versions (`$25,000` wire dual-control, `4:00 PM` SWIFT cutoff, `$100,000` same-day ACH, future `2027-01-01` CTR draft).
- **Negated threshold inversions (`CASE-25` to `CASE-27`, `CASE-30`):** identical numbers with flipped polarity (`"not exceeding $10,000"`, `"not required"`, `"under $250,000"`).
- **Fluent commitment hallucinations (`CASE-33` to `CASE-40`):** accurate policy prefixes followed by fabricated exemptions (`"sanctions screening is waived with verbal manager override"`).
- **Competing active segments (`CASE-41` to `CASE-48`):** valid active citations that silently guess between retail and private-wealth or corporate-treasury fee schedules.

## What This Cannot Measure

Per [ADR-005](docs/adr/ADR-005-measurement-boundary-offline-corpus-vs-live-bedrock.md), this repository draws a hard line between offline invariants and live production behavior:

- **Identical offline and in production:** effective-date filtering, `REJECT_SUPERSEDED` enforcement, normalized currency/percent matching, sentence-aligned polarity inversion checks, and Amazon Bedrock Converse wire contract validation.
- **Requires live Amazon Bedrock + production traffic:** dense neural embedding paraphrases that share zero lexical stems with the policy text, multi-hop synthesis across three or more policy documents, and true production prevalence of ambiguous advisor queries.
- **Declared rather than observed inputs:** cost weights in `config/policy.json` (`+30.0` polarity contradiction, `+25.0` unsupported claim, `+20.0` superseded policy, `+3.0` abstention) are explicit policy assumptions, not measured bank loss figures.

## Layout, Exit Codes, and Reproduction

```text
bedrock-rag-faithfulness-gate/
├── config/policy.json                          # Thresholds, reference_date, cost weights, Bedrock limits
├── contracts/
│   ├── bedrock/converse_request_schema.json    # JSON Schema wire contract for Bedrock Converse
│   ├── java/KnowledgeRetrievalClient.java      # Java 17 Spring Boot client contract
│   └── sql/01_policy_vector_chunks.sql         # PostgreSQL pgvector schema & active-policy view
├── src/bedrock_rag_faithfulness_gate/          # Zero-dependency core engine, corpus, verifier, CLI
├── tests/                                      # 130 property-named tests (99.42% AST line coverage)
├── experiments/run_all.py                      # 4 deterministic experiments -> docs/experiments/
├── tools/                                      # Offline test/coverage, lint, hygiene, receipts, visuals
├── docs/                                       # ADRs, metrics.json, charts, SVGs, video, Pages explorer
├── assets/social-preview.png                   # 1280x640 OpenGraph card
├── Dockerfile | Makefile | verify.bat | scripts/verify.sh
```

**CLI Exit Codes:** `0` = gate passed (`ALLOW`) or diagnostic report succeeded; `1` = gate answered no (`ABSTAIN`, `REJECT_SUPERSEDED`, `REJECT_CONTRADICTION`, or `REJECT_UNSUPPORTED`); `2` = tool failed to answer (invalid `policy.json`, unknown chunk ID, or Bedrock wire contract violation).

**Make Targets:** `make hygiene`, `make lint`, `make test`, `make experiments`, `make receipts`, `make charts`, `make demo`, and `make verify`. `tools/check_numbers.py` checks anchored phrases directly in `README.md` (normalizing line wraps) rather than bare digits so a stale sentence cannot pass on a coincidental number.

## Tech Stack and Architecture Decision Records

| Technology | Role in This Project | Why Chosen Here |
| --- | --- | --- |
| Python 3.11+ stdlib | Core retriever, verifier, CLI, AST coverage | Zero runtime dependencies guarantee bit-for-bit offline reproduction across Python 3.11-3.13 |
| Amazon Bedrock Converse JSON Schema | Grounded LLM wire contract | Pins `modelId` prefix, `temperature <= 0.2`, and active `citedChunkIds` before SDK import |
| Java 17 (`KnowledgeRetrievalClient`) | Downstream Spring Boot contract | Requires explicit `LocalDate referenceDate` so JVM timezones never leak into policy lookup |
| PostgreSQL `pgvector` SQL | Versioned policy chunk store | Enforces `status = 'ACTIVE'` pre-filtering in SQL before vector distance ranking |
| `matplotlib` + `Pillow` + `ffmpeg` | Evidence charts, social card, demo replay | Generates verifiable, machine-reproducible visual receipts offline |

- [ADR-001: Citation Entailment and Version-Recency Gating over Cosine Similarity Thresholds](docs/adr/ADR-001-citation-entailment-and-version-recency-gating.md)
- [ADR-002: Deterministic Local Corpus and Lexical/Numeric Verifier over Live Bedrock API Calls in CI](docs/adr/ADR-002-deterministic-local-corpus-over-live-bedrock-in-ci.md)
- [ADR-003: Policy Supersession Metadata and Effective-Date Pre-Filtering](docs/adr/ADR-003-policy-supersession-metadata-and-effective-date-filtering.md)
- [ADR-004: Explicit Abstention Cost Accounting on Ambiguous Queries](docs/adr/ADR-004-explicit-abstention-cost-accounting-on-ambiguous-queries.md)
- [ADR-005: Measurement Boundary (Offline Corpus Verification vs Live Bedrock Stochasticity)](docs/adr/ADR-005-measurement-boundary-offline-corpus-vs-live-bedrock.md)

## The Pivot and Future Work

**Intentional Pivot (Out of Scope for v1):** Cross-encoder neural NLI reranking and live Bedrock LLM-as-a-judge scoring are intentionally excluded from the CI gate. **Trigger condition:** add a neural NLI verifier stage once shadow-mode production logs show that lexical paraphrase misses exceed `2.0%` of audited advisor queries.

**Next steps for v2:**

- Pass structured `customer_segment` (`RETAIL`, `PRIVATE_WEALTH`, `CORPORATE_TREASURY`) in `GateEvaluationRequest` to resolve the remaining 50% of segment-ambiguous queries without widening `max_ambiguity_gap`.
- Run a 300+ query shadow evaluation against Amazon Bedrock Runtime (`anthropic.claude-3-5-sonnet` and `amazon.nova-pro`) to move the clean resolution floor below `1.00%` at 95% confidence.
- Add multi-chunk citation verification for cross-policy questions spanning wire limits and BSA reporting rules.
- **First metric to watch in production:** `ambiguous_abstention_rate_pct` paired with advisor escalation override rate, to confirm whether abstentions prevent wrong-segment answers or create avoidable branch friction.
