# Changelog

All notable milestones and measured engineering changes for `bedrock-rag-faithfulness-gate`.

## [1.0.0] - 2026-12-18

### Added
- Full-length technical case study `README.md` with pure-HTML hero banner, Shields.io badges,
  uncomfortable headline metrics, Quickstart for Linux/macOS and Windows (`verify.bat`), claim
  tables, war stories, architecture diagram, evidence charts, terminal replay, and measurement
  boundary section.
- Five Architecture Decision Records (`docs/adr/ADR-001` through `ADR-005`) covering entailment
  gating, offline determinism, policy supersession metadata, abstention cost accounting, and
  statistical resolution-floor boundaries.
- Completed four-persona Portfolio Forensics audit and fresh-clone offline verification.

## [0.3.0] - 2026-12-18

### Added
- Receipts verification pipeline (`tools/collect_metrics.py`, `tools/check_numbers.py`) guarding
  all 23 published metrics directly in `README.md` via line-wrap-safe anchor phrases.
- GitHub Actions CI matrix across Python 3.11, 3.12, and 3.13 (`.github/workflows/ci.yml`)
  verifying hygiene, lint, tests, and committed `docs/metrics.json`.
- Visual evidence suite: `docs/banner.svg`, light-background `docs/architecture.svg`, 1280x640
  `assets/social-preview.png`, three matplotlib charts under `docs/charts/`, real-stdout terminal
  replay (`docs/video/demo.gif`, `demo.mp4`, `manifest.json`), and zero-CDN interactive GitHub
  Pages explorer (`docs/index.html` + `docs/.nojekyll`).

## [0.2.0] - 2026-12-18

### Added
- 130 property-named unit tests achieving 99.42% AST line coverage via zero-dependency stdlib
  `unittest` + `trace` (`tools/run_tests.py`), plus `tools/check_lint.py` (<= 100 chars) and
  `tools/check_repo_hygiene.py`.
- Four deterministic experiments (`experiments/run_all.py` -> `docs/experiments/`): gate
  comparison, ambiguity-gap abstention sweep, near-duplicate distractor sensitivity, and
  clean-corpus 1/N resolution floor audit.
- Pinned regression tests for negated numeric threshold inversions ("not exceeding $10,000" vs
  "exceeding $10,000"), multi-number clause window clamping, and validate-before-import `boto3`
  contract enforcement.

## [0.1.0] - 2026-12-18

### Added
- Initial repository scaffold, `Dockerfile`, `Makefile`, `scripts/verify.sh`, `verify.bat`,
  `.gitattributes`, `config/policy.json`, and multi-language wire contracts
  (`contracts/bedrock/converse_request_schema.json`, `contracts/java/KnowledgeRetrievalClient.java`,
  `contracts/sql/01_policy_vector_chunks.sql`).
- Core engine (`src/bedrock_rag_faithfulness_gate/`): deterministic 24-chunk banking corpus,
  TF-IDF cosine retriever, baseline vs faithfulness gate, sentence-aligned numeric/polarity
  verifier, abstention sweep, resolution-floor auditor, offline-validated Bedrock adapter, and CLI.
