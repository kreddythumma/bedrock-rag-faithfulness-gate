# ADR-005: Measurement Boundary (Offline Corpus Verification vs Live Bedrock Stochasticity)

- **Status:** Accepted
- **Date:** 2026-06-01
- **Decision Makers:** Platform Architecture & Model Risk Management

## Context

Offline evaluation suites often overstate what they prove. A deterministic corpus with 48 adversarial
cases and 30 clean grounded cases can prove exact structural properties of the retrieval and
verification code, but it cannot prove production error rates below its statistical resolution floor
or guarantee robustness against arbitrary LLM paraphrasing.

## Decision

Document an explicit measurement boundary between what this repository proves offline and what
requires live Amazon Bedrock shadow evaluation:

1. **Identical offline vs production:** active-policy effective-date filtering, `REJECT_SUPERSEDED`
   enforcement, numeric literal normalization, sentence-aligned polarity inversion detection, and
   Bedrock Converse request contract validation behave identically offline and in production.
2. **Requires live Bedrock + production traffic:** dense embedding semantic paraphrases (for example,
   synonyms without shared lexical stems), multi-hop reasoning across three or more policy documents,
   and real-world prevalence of ambiguous advisor queries.
3. **Statistical resolution floor (Rule 4):** observing 0/30 false rejections on the 30-case clean
   grounded corpus establishes only a 3.33% `1/N` resolution floor (9.50% upper bound at 95%
   confidence). Claiming `<= 1.00%` false rejection rate at 95% confidence requires at least 299
   clean cases; claiming `<= 0.10%` requires at least 2,995 clean cases.

## Consequences

- **Positive:** Reviewers and model risk auditors receive honest bounds rather than inflated "100%
  accuracy" claims derived from a small clean suite.
- **Negative:** Production deployment still requires a shadow-mode Bedrock run collecting at least
  300 annotated advisor queries before tightening SLAs below 1.00%.
