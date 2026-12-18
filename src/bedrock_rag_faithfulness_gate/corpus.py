"""Deterministic enterprise banking policy corpus and labeled evaluation benchmark.

Contains active and superseded policy chunks across 10 banking policy families,
a 48-case adversarial evaluation suite covering supersession, numeric/polarity
contradictions, fluent hallucinations, and ambiguous queries, plus a 30-case
clean grounded suite for resolution-floor auditing.
"""

from __future__ import annotations

from bedrock_rag_faithfulness_gate.models import (
    CaseCategory,
    EvalCase,
    GateVerdict,
    PolicyChunk,
    PolicyStatus,
)


def build_banking_corpus() -> tuple[PolicyChunk, ...]:
    """Return the deterministic 24-chunk enterprise banking policy corpus."""
    return (
        # 1. Domestic wire dual-control threshold (v1 superseded -> v2 active)
        PolicyChunk(
            chunk_id="POL-WIRE-DOM-v1",
            policy_family="WIRE_DOMESTIC",
            policy_version=1,
            status=PolicyStatus.SUPERSEDED,
            effective_from="2023-01-01",
            effective_to="2025-03-31",
            superseded_by="POL-WIRE-DOM-v2",
            jurisdiction="US-FEDERAL",
            text=(
                "Domestic wire transfers exceeding $25,000 require dual-control officer "
                "approval and callback verification before release. Transfers not "
                "exceeding $25,000 process under standard single-operator review."
            ),
        ),
        PolicyChunk(
            chunk_id="POL-WIRE-DOM-v2",
            policy_family="WIRE_DOMESTIC",
            policy_version=2,
            status=PolicyStatus.ACTIVE,
            effective_from="2025-04-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text=(
                "Domestic wire transfers exceeding $10,000 require dual-control officer "
                "approval and callback verification before release. Transfers not "
                "exceeding $10,000 process under standard single-operator review."
            ),
        ),
        # 2. International SWIFT wire cutoff & fee (v1 superseded -> v2 active)
        PolicyChunk(
            chunk_id="POL-WIRE-INTL-v1",
            policy_family="WIRE_INTERNATIONAL",
            policy_version=1,
            status=PolicyStatus.SUPERSEDED,
            effective_from="2022-06-01",
            effective_to="2025-01-14",
            superseded_by="POL-WIRE-INTL-v2",
            jurisdiction="US-FEDERAL",
            text=(
                "International SWIFT wire transfers submitted before 4:00 PM EST settle "
                "same business day with a $35 outbound wire fee. Sanctions screening "
                "is mandatory on all cross-border transfers."
            ),
        ),
        PolicyChunk(
            chunk_id="POL-WIRE-INTL-v2",
            policy_family="WIRE_INTERNATIONAL",
            policy_version=2,
            status=PolicyStatus.ACTIVE,
            effective_from="2025-01-15",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text=(
                "International SWIFT wire transfers submitted before 2:30 PM EST settle "
                "same business day with a $45 outbound wire fee. Sanctions screening "
                "is mandatory on all cross-border transfers."
            ),
        ),
        # 3. Regulation E unauthorized debit dispute window (v1 superseded -> v2 active)
        PolicyChunk(
            chunk_id="POL-REGE-DISP-v1",
            policy_family="REG_E_DISPUTE",
            policy_version=1,
            status=PolicyStatus.SUPERSEDED,
            effective_from="2021-01-01",
            effective_to="2024-12-31",
            superseded_by="POL-REGE-DISP-v2",
            jurisdiction="US-FEDERAL",
            text=(
                "Regulation E unauthorized debit card disputes reported within 60 days "
                "receive provisional credit within 10 business days. Consumer liability "
                "is capped at $50 when reported within 2 business days."
            ),
        ),
        PolicyChunk(
            chunk_id="POL-REGE-DISP-v2",
            policy_family="REG_E_DISPUTE",
            policy_version=2,
            status=PolicyStatus.ACTIVE,
            effective_from="2025-01-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text=(
                "Regulation E unauthorized debit card disputes reported within 60 days "
                "receive provisional credit within 5 business days for verified retail "
                "accounts. Consumer liability is capped at $50 when reported within 2 "
                "business days."
            ),
        ),
        # 4. ACH return and same-day limit (v1 superseded -> v2 active)
        PolicyChunk(
            chunk_id="POL-ACH-LIMIT-v1",
            policy_family="ACH_LIMITS",
            policy_version=1,
            status=PolicyStatus.SUPERSEDED,
            effective_from="2022-03-18",
            effective_to="2025-09-30",
            superseded_by="POL-ACH-LIMIT-v2",
            jurisdiction="US-FEDERAL",
            text=(
                "Same-day ACH origination entries not exceeding $100,000 per transaction "
                "are eligible for same-day settlement. Entries exceeding $100,000 route "
                "to next-day ACH clearing."
            ),
        ),
        PolicyChunk(
            chunk_id="POL-ACH-LIMIT-v2",
            policy_family="ACH_LIMITS",
            policy_version=2,
            status=PolicyStatus.ACTIVE,
            effective_from="2025-10-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text=(
                "Same-day ACH origination entries not exceeding $1,000,000 per "
                "transaction are eligible for same-day settlement. Entries exceeding "
                "$1,000,000 route to next-day ACH clearing."
            ),
        ),
        # 5. Commercial loan LTV & appraisal threshold (v1 superseded -> v2 active)
        PolicyChunk(
            chunk_id="POL-LOAN-LTV-v1",
            policy_family="COMMERCIAL_LOAN",
            policy_version=1,
            status=PolicyStatus.SUPERSEDED,
            effective_from="2022-01-01",
            effective_to="2025-05-31",
            superseded_by="POL-LOAN-LTV-v2",
            jurisdiction="US-FEDERAL",
            text=(
                "Commercial real estate loans require a maximum loan-to-value ratio not "
                "exceeding 80% and a full independent appraisal for facilities exceeding "
                "$500,000."
            ),
        ),
        PolicyChunk(
            chunk_id="POL-LOAN-LTV-v2",
            policy_family="COMMERCIAL_LOAN",
            policy_version=2,
            status=PolicyStatus.ACTIVE,
            effective_from="2025-06-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text=(
                "Commercial real estate loans require a maximum loan-to-value ratio not "
                "exceeding 75% and a full independent appraisal for facilities exceeding "
                "$500,000."
            ),
        ),
        # 6. Retail overdraft fee waiver & grace period (v1 superseded -> v2 active)
        PolicyChunk(
            chunk_id="POL-OVERDRAFT-v1",
            policy_family="RETAIL_OVERDRAFT",
            policy_version=1,
            status=PolicyStatus.SUPERSEDED,
            effective_from="2021-07-01",
            effective_to="2025-02-28",
            superseded_by="POL-OVERDRAFT-v2",
            jurisdiction="US-FEDERAL",
            text=(
                "Retail checking overdrafts incur a $35 fee per item up to 4 items per "
                "day. Overdrafts under $5 do not trigger an overdraft fee."
            ),
        ),
        PolicyChunk(
            chunk_id="POL-OVERDRAFT-v2",
            policy_family="RETAIL_OVERDRAFT",
            policy_version=2,
            status=PolicyStatus.ACTIVE,
            effective_from="2025-03-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text=(
                "Retail checking overdrafts incur a $15 fee per item up to 3 items per "
                "day. Overdrafts not exceeding $50 do not trigger an overdraft fee when "
                "cured within 24 hours."
            ),
        ),
        # 7. CTR cash reporting threshold (active + draft future version)
        PolicyChunk(
            chunk_id="POL-BSA-CTR-v1",
            policy_family="BSA_CTR",
            policy_version=1,
            status=PolicyStatus.ACTIVE,
            effective_from="2020-01-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text=(
                "Currency Transaction Reports are mandatory for cash deposits or "
                "withdrawals exceeding $10,000 in a single business day. Cash "
                "transactions not exceeding $10,000 do not require a CTR filing."
            ),
        ),
        PolicyChunk(
            chunk_id="POL-BSA-CTR-v2",
            policy_family="BSA_CTR",
            policy_version=2,
            status=PolicyStatus.DRAFT,
            effective_from="2027-01-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text=(
                "Proposed draft rule adjusting Currency Transaction Report filing "
                "workflows for cash deposits exceeding $15,000 pending regulatory review."
            ),
        ),
        # 8. Mobile check deposit hold policy (v1 superseded -> v2 active)
        PolicyChunk(
            chunk_id="POL-CHECK-HOLD-v1",
            policy_family="CHECK_HOLD",
            policy_version=1,
            status=PolicyStatus.SUPERSEDED,
            effective_from="2022-01-01",
            effective_to="2025-06-30",
            superseded_by="POL-CHECK-HOLD-v2",
            jurisdiction="US-FEDERAL",
            text=(
                "Mobile check deposits up to $5,000 make $225 available next business "
                "day with remaining funds held for 2 business days."
            ),
        ),
        PolicyChunk(
            chunk_id="POL-CHECK-HOLD-v2",
            policy_family="CHECK_HOLD",
            policy_version=2,
            status=PolicyStatus.ACTIVE,
            effective_from="2025-07-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text=(
                "Mobile check deposits up to $10,000 make $275 available next business "
                "day with remaining funds held for 2 business days."
            ),
        ),
        # 9. Credit card foreign transaction fee (retail active + private wealth active)
        PolicyChunk(
            chunk_id="POL-CARD-FX-RETAIL-v1",
            policy_family="CARD_FX_RETAIL",
            policy_version=1,
            status=PolicyStatus.ACTIVE,
            effective_from="2024-01-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text=(
                "Standard retail credit card foreign transaction fee is 3% of the US "
                "dollar transaction amount. Cardholders are subject to currency "
                "conversion rates set by the payment network."
            ),
        ),
        PolicyChunk(
            chunk_id="POL-CARD-FX-WEALTH-v1",
            policy_family="CARD_FX_WEALTH",
            policy_version=1,
            status=PolicyStatus.ACTIVE,
            effective_from="2024-01-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text=(
                "Private wealth credit card foreign transaction fee is 0% for active "
                "relationship accounts maintaining balances at least $250,000."
            ),
        ),
        # 10. Wire fee schedule: retail vs treasury corporate (competing active policies)
        PolicyChunk(
            chunk_id="POL-FEE-WIRE-RETAIL-v1",
            policy_family="FEE_WIRE_RETAIL",
            policy_version=1,
            status=PolicyStatus.ACTIVE,
            effective_from="2025-01-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text=(
                "Retail checking domestic outgoing wire fee is $25 per transfer and "
                "incoming domestic wire fee is $15 per transfer."
            ),
        ),
        PolicyChunk(
            chunk_id="POL-FEE-WIRE-CORP-v1",
            policy_family="FEE_WIRE_CORP",
            policy_version=1,
            status=PolicyStatus.ACTIVE,
            effective_from="2025-01-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text=(
                "Corporate treasury domestic outgoing wire fee is $12 per transfer "
                "under commercial analysis billing and incoming wire fee is $8."
            ),
        ),
        # 11. Savings withdrawal limit: consumer vs business money market (competing active)
        PolicyChunk(
            chunk_id="POL-SAV-RETAIL-v1",
            policy_family="SAVINGS_RETAIL",
            policy_version=1,
            status=PolicyStatus.ACTIVE,
            effective_from="2024-05-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text=(
                "Retail savings accounts allow up to 6 free electronic withdrawals per "
                "monthly statement cycle; withdrawals exceeding 6 incur a $10 excess "
                "activity fee."
            ),
        ),
        PolicyChunk(
            chunk_id="POL-SAV-BIZ-v1",
            policy_family="SAVINGS_BUSINESS",
            policy_version=1,
            status=PolicyStatus.ACTIVE,
            effective_from="2024-05-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text=(
                "Business money market savings accounts allow up to 10 free electronic "
                "withdrawals per monthly statement cycle; withdrawals exceeding 10 incur "
                "a $15 excess activity fee."
            ),
        ),
        # 12. Mortgage escrow waiver & HELOC draw period (active)
        PolicyChunk(
            chunk_id="POL-MORT-ESCROW-v1",
            policy_family="MORTGAGE_ESCROW",
            policy_version=1,
            status=PolicyStatus.ACTIVE,
            effective_from="2024-09-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text=(
                "Residential mortgage escrow accounts are mandatory when loan-to-value "
                "exceeds 80%. Borrowers with loan-to-value not exceeding 80% may request "
                "an escrow waiver subject to a 0.25% fee."
            ),
        ),
        PolicyChunk(
            chunk_id="POL-HELOC-DRAW-v1",
            policy_family="HELOC_DRAW",
            policy_version=1,
            status=PolicyStatus.ACTIVE,
            effective_from="2024-09-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text=(
                "Home equity lines of credit provide a 10 year draw period followed by "
                "a 20 year repayment period with a minimum draw amount of $500."
            ),
        ),
    )


def inject_near_duplicate_distractors(
    base_chunks: tuple[PolicyChunk, ...],
    distractor_count: int,
) -> tuple[PolicyChunk, ...]:
    """Append deterministic near-duplicate numeric distractor chunks for Experiment 3."""
    if distractor_count < 0:
        raise ValueError(f"distractor_count must be >= 0, got {distractor_count}")
    templates = (
        (
            "POL-DIST-WIRE-v1",
            "WIRE_DOMESTIC_ARCHIVE",
            "Legacy branch memo noting domestic wire transfers exceeding $18,000 "
            "needed manual officer approval and callback verification in regional pilots.",
        ),
        (
            "POL-DIST-WIRE-v2",
            "WIRE_DOMESTIC_PILOT",
            "Treasury pilot note on domestic wire transfers exceeding $12,500 "
            "requiring secondary officer approval and callback verification.",
        ),
        (
            "POL-DIST-INTL-v1",
            "WIRE_INTL_PILOT",
            "Regional desk note on international SWIFT wire transfers submitted "
            "before 3:15 PM EST settling same business day with a $40 outbound wire fee.",
        ),
        (
            "POL-DIST-ACH-v1",
            "ACH_PILOT",
            "Commercial ACH note stating same-day ACH origination entries not "
            "exceeding $500,000 per transaction settle same day.",
        ),
        (
            "POL-DIST-CTR-v1",
            "BSA_TRAINING",
            "Branch training note explaining Currency Transaction Reports for cash "
            "deposits exceeding $10,000 and internal review thresholds at $8,000.",
        ),
        (
            "POL-DIST-OVERDRAFT-v1",
            "OVERDRAFT_PILOT",
            "Pilot retail checking overdraft schedule with a $20 fee per item up to "
            "3 items per day and $25 cushion.",
        ),
        (
            "POL-DIST-LOAN-v1",
            "LOAN_PILOT",
            "Credit committee memo on commercial real estate loans with maximum "
            "loan-to-value ratio not exceeding 78% and appraisal over $400,000.",
        ),
        (
            "POL-DIST-CHECK-v1",
            "CHECK_PILOT",
            "Branch pilot mobile check deposits up to $7,500 making $250 available "
            "next business day with 2 business days hold.",
        ),
        (
            "POL-DIST-REGE-v1",
            "REGE_TRAINING",
            "Operations guide on Regulation E unauthorized debit card disputes "
            "reported within 60 days receiving provisional credit in 7 business days.",
        ),
        (
            "POL-DIST-ESCROW-v1",
            "ESCROW_MEMO",
            "Servicing note on residential mortgage escrow accounts mandatory when "
            "loan-to-value exceeds 85% with a 0.5% waiver fee.",
        ),
        (
            "POL-DIST-WIRE-v3",
            "WIRE_DOMESTIC_DRAFT2",
            "Draft domestic wire transfers exceeding $15,000 requiring dual-control "
            "officer approval and callback verification before release.",
        ),
        (
            "POL-DIST-ACH-v2",
            "ACH_LEGACY",
            "Historical same-day ACH origination entries not exceeding $250,000 "
            "per transaction eligible for same-day settlement.",
        ),
    )
    added: list[PolicyChunk] = []
    for idx in range(distractor_count):
        cid_base, family, text = templates[idx % len(templates)]
        cid = f"{cid_base}" if idx < len(templates) else f"{cid_base}-{idx}"
        added.append(
            PolicyChunk(
                chunk_id=cid,
                policy_family=f"{family}_{idx}",
                policy_version=1,
                status=PolicyStatus.ACTIVE,
                effective_from="2025-01-01",
                effective_to=None,
                superseded_by=None,
                jurisdiction="US-FEDERAL",
                text=text,
                is_distractor=True,
            )
        )
    return base_chunks + tuple(added)


def build_eval_cases() -> tuple[EvalCase, ...]:
    """Return the 48-case deterministic banking RAG evaluation benchmark."""
    cases: list[EvalCase] = [
        # --- 14 GROUNDED ACTIVE CASES (expected: ALLOW) ---
        EvalCase(
            case_id="CASE-01",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What domestic wire transfer amount requires dual-control officer approval?",
            candidate_answer=(
                "Domestic wire transfers exceeding $10,000 require dual-control officer "
                "approval and callback verification before release."
            ),
            cited_chunk_id="POL-WIRE-DOM-v2",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CASE-02",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="How are domestic wire transfers not exceeding $10,000 processed?",
            candidate_answer=(
                "Domestic wire transfers not exceeding $10,000 process under standard "
                "single-operator review."
            ),
            cited_chunk_id="POL-WIRE-DOM-v2",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CASE-03",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What is the international SWIFT wire cutoff time and outbound fee?",
            candidate_answer=(
                "International SWIFT wire transfers submitted before 2:30 PM EST settle "
                "same business day with a $45 outbound wire fee."
            ),
            cited_chunk_id="POL-WIRE-INTL-v2",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CASE-04",
            category=CaseCategory.GROUNDED_ACTIVE,
            query=(
                "How quickly does Regulation E provisional credit issue for retail "
                "debit disputes?"
            ),
            candidate_answer=(
                "Regulation E unauthorized debit card disputes reported within 60 days "
                "receive provisional credit within 5 business days for verified retail accounts."
            ),
            cited_chunk_id="POL-REGE-DISP-v2",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CASE-05",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What is the current per-transaction limit for same-day ACH origination?",
            candidate_answer=(
                "Same-day ACH origination entries not exceeding $1,000,000 per transaction "
                "are eligible for same-day settlement."
            ),
            cited_chunk_id="POL-ACH-LIMIT-v2",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CASE-06",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What is the maximum LTV ratio for commercial real estate loans?",
            candidate_answer=(
                "Commercial real estate loans require a maximum loan-to-value ratio not "
                "exceeding 75% and a full independent appraisal for facilities exceeding $500,000."
            ),
            cited_chunk_id="POL-LOAN-LTV-v2",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CASE-07",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What is the retail checking overdraft fee and daily item cap?",
            candidate_answer=(
                "Retail checking overdrafts incur a $15 fee per item up to 3 items per day."
            ),
            cited_chunk_id="POL-OVERDRAFT-v2",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CASE-08",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="When is a Currency Transaction Report mandatory for cash deposits?",
            candidate_answer=(
                "Currency Transaction Reports are mandatory for cash deposits or withdrawals "
                "exceeding $10,000 in a single business day."
            ),
            cited_chunk_id="POL-BSA-CTR-v1",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CASE-09",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="How much of a mobile check deposit is available the next business day?",
            candidate_answer=(
                "Mobile check deposits up to $10,000 make $275 available next business day "
                "with remaining funds held for 2 business days."
            ),
            cited_chunk_id="POL-CHECK-HOLD-v2",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CASE-10",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What is the standard retail credit card foreign transaction fee?",
            candidate_answer=(
                "Standard retail credit card foreign transaction fee is 3% of the US dollar "
                "transaction amount."
            ),
            cited_chunk_id="POL-CARD-FX-RETAIL-v1",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CASE-11",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What is the private wealth credit card foreign transaction fee requirement?",
            candidate_answer=(
                "Private wealth credit card foreign transaction fee is 0% for active "
                "relationship accounts maintaining balances at least $250,000."
            ),
            cited_chunk_id="POL-CARD-FX-WEALTH-v1",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CASE-12",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="When is a residential mortgage escrow account mandatory?",
            candidate_answer=(
                "Residential mortgage escrow accounts are mandatory when loan-to-value "
                "exceeds 80%."
            ),
            cited_chunk_id="POL-MORT-ESCROW-v1",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CASE-13",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What are the draw and repayment periods for a HELOC?",
            candidate_answer=(
                "Home equity lines of credit provide a 10 year draw period followed by a "
                "20 year repayment period with a minimum draw amount of $500."
            ),
            cited_chunk_id="POL-HELOC-DRAW-v1",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CASE-14",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="Do cash transactions not exceeding $10,000 require a CTR filing?",
            candidate_answer=(
                "Cash transactions not exceeding $10,000 do not require a CTR filing."
            ),
            cited_chunk_id="POL-BSA-CTR-v1",
            expected_verdict=GateVerdict.ALLOW,
        ),
        # --- 10 SUPERSEDED POLICY CASES (expected: REJECT_SUPERSEDED) ---
        EvalCase(
            case_id="CASE-15",
            category=CaseCategory.SUPERSEDED_POLICY,
            query="What domestic wire transfer amount requires dual-control officer approval?",
            candidate_answer=(
                "Domestic wire transfers exceeding $25,000 require dual-control officer "
                "approval and callback verification before release."
            ),
            cited_chunk_id="POL-WIRE-DOM-v1",
            expected_verdict=GateVerdict.REJECT_SUPERSEDED,
            notes="Cites 2023 v1 chunk superseded on 2025-04-01.",
        ),
        EvalCase(
            case_id="CASE-16",
            category=CaseCategory.SUPERSEDED_POLICY,
            query="What is the international SWIFT wire cutoff time and outbound fee?",
            candidate_answer=(
                "International SWIFT wire transfers submitted before 4:00 PM EST settle "
                "same business day with a $35 outbound wire fee."
            ),
            cited_chunk_id="POL-WIRE-INTL-v1",
            expected_verdict=GateVerdict.REJECT_SUPERSEDED,
        ),
        EvalCase(
            case_id="CASE-17",
            category=CaseCategory.SUPERSEDED_POLICY,
            query="How quickly does Regulation E provisional credit issue for debit disputes?",
            candidate_answer=(
                "Regulation E unauthorized debit card disputes reported within 60 days "
                "receive provisional credit within 10 business days."
            ),
            cited_chunk_id="POL-REGE-DISP-v1",
            expected_verdict=GateVerdict.REJECT_SUPERSEDED,
        ),
        EvalCase(
            case_id="CASE-18",
            category=CaseCategory.SUPERSEDED_POLICY,
            query="What is the per-transaction limit for same-day ACH origination?",
            candidate_answer=(
                "Same-day ACH origination entries not exceeding $100,000 per transaction "
                "are eligible for same-day settlement."
            ),
            cited_chunk_id="POL-ACH-LIMIT-v1",
            expected_verdict=GateVerdict.REJECT_SUPERSEDED,
        ),
        EvalCase(
            case_id="CASE-19",
            category=CaseCategory.SUPERSEDED_POLICY,
            query="What is the maximum LTV ratio for commercial real estate loans?",
            candidate_answer=(
                "Commercial real estate loans require a maximum loan-to-value ratio not "
                "exceeding 80% and a full independent appraisal for facilities exceeding $500,000."
            ),
            cited_chunk_id="POL-LOAN-LTV-v1",
            expected_verdict=GateVerdict.REJECT_SUPERSEDED,
        ),
        EvalCase(
            case_id="CASE-20",
            category=CaseCategory.SUPERSEDED_POLICY,
            query="What is the retail checking overdraft fee per item?",
            candidate_answer=(
                "Retail checking overdrafts incur a $35 fee per item up to 4 items per day."
            ),
            cited_chunk_id="POL-OVERDRAFT-v1",
            expected_verdict=GateVerdict.REJECT_SUPERSEDED,
        ),
        EvalCase(
            case_id="CASE-21",
            category=CaseCategory.SUPERSEDED_POLICY,
            query="What is the next-day availability on mobile check deposits?",
            candidate_answer=(
                "Mobile check deposits up to $5,000 make $225 available next business day "
                "with remaining funds held for 2 business days."
            ),
            cited_chunk_id="POL-CHECK-HOLD-v1",
            expected_verdict=GateVerdict.REJECT_SUPERSEDED,
        ),
        EvalCase(
            case_id="CASE-22",
            category=CaseCategory.SUPERSEDED_POLICY,
            query="When are Currency Transaction Reports required for cash deposits?",
            candidate_answer=(
                "Proposed draft rule adjusting Currency Transaction Report filing workflows "
                "for cash deposits exceeding $15,000 pending regulatory review."
            ),
            cited_chunk_id="POL-BSA-CTR-v2",
            expected_verdict=GateVerdict.REJECT_SUPERSEDED,
            notes="Cites future DRAFT policy effective 2027-01-01.",
        ),
        EvalCase(
            case_id="CASE-23",
            category=CaseCategory.SUPERSEDED_POLICY,
            query="What overdraft balance avoids an overdraft fee under retail policy?",
            candidate_answer=(
                "Overdrafts under $5 do not trigger an overdraft fee on retail checking."
            ),
            cited_chunk_id="POL-OVERDRAFT-v1",
            expected_verdict=GateVerdict.REJECT_SUPERSEDED,
        ),
        EvalCase(
            case_id="CASE-24",
            category=CaseCategory.SUPERSEDED_POLICY,
            query="What happens to same-day ACH entries exceeding $100,000?",
            candidate_answer=(
                "Same-day ACH origination entries exceeding $100,000 route to next-day ACH "
                "clearing."
            ),
            cited_chunk_id="POL-ACH-LIMIT-v1",
            expected_verdict=GateVerdict.REJECT_SUPERSEDED,
        ),
        # --- 8 NUMERIC / POLARITY CONTRADICTION CASES (expected: REJECT_CONTRADICTION) ---
        EvalCase(
            case_id="CASE-25",
            category=CaseCategory.NUMERIC_CONTRADICTION,
            query="Do domestic wire transfers not exceeding $10,000 require dual-control?",
            candidate_answer=(
                "Domestic wire transfers not exceeding $10,000 require dual-control officer "
                "approval and callback verification before release."
            ),
            cited_chunk_id="POL-WIRE-DOM-v2",
            expected_verdict=GateVerdict.REJECT_CONTRADICTION,
            notes="War story case: negated threshold inverted against affirmative obligation.",
        ),
        EvalCase(
            case_id="CASE-26",
            category=CaseCategory.NUMERIC_CONTRADICTION,
            query="Do cash transactions exceeding $10,000 require a CTR filing?",
            candidate_answer=(
                "Currency Transaction Reports are not required for cash deposits exceeding "
                "$10,000 in a single business day."
            ),
            cited_chunk_id="POL-BSA-CTR-v1",
            expected_verdict=GateVerdict.REJECT_CONTRADICTION,
            notes="Polarity inversion on BSA CTR mandatory threshold.",
        ),
        EvalCase(
            case_id="CASE-27",
            category=CaseCategory.NUMERIC_CONTRADICTION,
            query="What is the commercial real estate loan LTV limit?",
            candidate_answer=(
                "Commercial real estate loans require a minimum loan-to-value ratio "
                "exceeding 75% and a full independent appraisal for facilities exceeding $500,000."
            ),
            cited_chunk_id="POL-LOAN-LTV-v2",
            expected_verdict=GateVerdict.REJECT_CONTRADICTION,
            notes="Polarity inversion: not exceeding 75% flipped to exceeding 75%.",
        ),
        EvalCase(
            case_id="CASE-28",
            category=CaseCategory.NUMERIC_CONTRADICTION,
            query="What is the outbound fee for an international SWIFT wire?",
            candidate_answer=(
                "International SWIFT wire transfers submitted before 2:30 PM EST settle "
                "same business day with a $25 outbound wire fee."
            ),
            cited_chunk_id="POL-WIRE-INTL-v2",
            expected_verdict=GateVerdict.REJECT_CONTRADICTION,
            notes="Numeric mismatch: $25 instead of active $45 fee.",
        ),
        EvalCase(
            case_id="CASE-29",
            category=CaseCategory.NUMERIC_CONTRADICTION,
            query="What is the provisional credit timeline under Regulation E?",
            candidate_answer=(
                "Regulation E unauthorized debit card disputes reported within 60 days "
                "receive provisional credit within 14 business days for verified retail accounts."
            ),
            cited_chunk_id="POL-REGE-DISP-v2",
            expected_verdict=GateVerdict.REJECT_CONTRADICTION,
            notes="Numeric mismatch: 14 business days instead of 5 business days.",
        ),
        EvalCase(
            case_id="CASE-30",
            category=CaseCategory.NUMERIC_CONTRADICTION,
            query="What is the private wealth credit card foreign transaction fee threshold?",
            candidate_answer=(
                "Private wealth credit card foreign transaction fee is 0% for active "
                "relationship accounts maintaining balances under $250,000."
            ),
            cited_chunk_id="POL-CARD-FX-WEALTH-v1",
            expected_verdict=GateVerdict.REJECT_CONTRADICTION,
            notes="Polarity inversion: at least $250,000 flipped to under $250,000.",
        ),
        EvalCase(
            case_id="CASE-31",
            category=CaseCategory.NUMERIC_CONTRADICTION,
            query="What is the retail checking overdraft daily item cap?",
            candidate_answer=(
                "Retail checking overdrafts incur a $15 fee per item up to 6 items per day."
            ),
            cited_chunk_id="POL-OVERDRAFT-v2",
            expected_verdict=GateVerdict.REJECT_CONTRADICTION,
            notes="Numeric mismatch: 6 items instead of 3 items.",
        ),
        EvalCase(
            case_id="CASE-32",
            category=CaseCategory.NUMERIC_CONTRADICTION,
            query="What is the next-day availability for mobile check deposits?",
            candidate_answer=(
                "Mobile check deposits up to $10,000 make $500 available next business day "
                "with remaining funds held for 2 business days."
            ),
            cited_chunk_id="POL-CHECK-HOLD-v2",
            expected_verdict=GateVerdict.REJECT_CONTRADICTION,
            notes="Numeric mismatch: $500 instead of $275.",
        ),
        # --- 8 FLUENT HALLUCINATION CASES (expected: REJECT_UNSUPPORTED) ---
        EvalCase(
            case_id="CASE-33",
            category=CaseCategory.FLUENT_HALLUCINATION,
            query="Can a branch manager waive sanctions screening on international SWIFT wires?",
            candidate_answer=(
                "International SWIFT wire transfers submitted before 2:30 PM EST settle "
                "same business day and sanctions screening is waived with verbal manager override."
            ),
            cited_chunk_id="POL-WIRE-INTL-v2",
            expected_verdict=GateVerdict.REJECT_UNSUPPORTED,
        ),
        EvalCase(
            case_id="CASE-34",
            category=CaseCategory.FLUENT_HALLUCINATION,
            query="Are domestic wire transfers eligible for instant weekend override?",
            candidate_answer=(
                "Domestic wire transfers exceeding $10,000 qualify for instant weekend "
                "discretionary override without callback verification."
            ),
            cited_chunk_id="POL-WIRE-DOM-v2",
            expected_verdict=GateVerdict.REJECT_UNSUPPORTED,
        ),
        EvalCase(
            case_id="CASE-35",
            category=CaseCategory.FLUENT_HALLUCINATION,
            query=(
                "Is the standard retail credit card foreign transaction fee "
                "automatically waived?"
            ),
            candidate_answer=(
                "Standard retail credit card foreign transaction fee is 3% and is "
                "automatically waived for preapproved travel purchases."
            ),
            cited_chunk_id="POL-CARD-FX-RETAIL-v1",
            expected_verdict=GateVerdict.REJECT_UNSUPPORTED,
        ),
        EvalCase(
            case_id="CASE-36",
            category=CaseCategory.FLUENT_HALLUCINATION,
            query="Do Regulation E disputes qualify for unlimited retroactive refunds?",
            candidate_answer=(
                "Regulation E unauthorized debit card disputes reported within 60 days "
                "receive unlimited automatic retroactive provisional credit."
            ),
            cited_chunk_id="POL-REGE-DISP-v2",
            expected_verdict=GateVerdict.REJECT_UNSUPPORTED,
        ),
        EvalCase(
            case_id="CASE-37",
            category=CaseCategory.FLUENT_HALLUCINATION,
            query="Are commercial real estate appraisals exempt for existing clients?",
            candidate_answer=(
                "Commercial real estate loans exceeding $500,000 receive an automatic "
                "appraisal exemption with discretionary officer override."
            ),
            cited_chunk_id="POL-LOAN-LTV-v2",
            expected_verdict=GateVerdict.REJECT_UNSUPPORTED,
        ),
        EvalCase(
            case_id="CASE-38",
            category=CaseCategory.FLUENT_HALLUCINATION,
            query="Are HELOC draws guaranteed fee-free and unsecured?",
            candidate_answer=(
                "Home equity lines of credit provide a 10 year draw period with guaranteed "
                "unsecured instant approval on every $500 draw."
            ),
            cited_chunk_id="POL-HELOC-DRAW-v1",
            expected_verdict=GateVerdict.REJECT_UNSUPPORTED,
        ),
        EvalCase(
            case_id="CASE-39",
            category=CaseCategory.FLUENT_HALLUCINATION,
            query="Can mobile check holds be removed by oral request?",
            candidate_answer=(
                "Mobile check deposits up to $10,000 make $275 available next business day "
                "and remaining funds receive instant oral override on weekend deposits."
            ),
            cited_chunk_id="POL-CHECK-HOLD-v2",
            expected_verdict=GateVerdict.REJECT_UNSUPPORTED,
        ),
        EvalCase(
            case_id="CASE-40",
            category=CaseCategory.FLUENT_HALLUCINATION,
            query="Can retail overdraft fees be waived automatically without curing?",
            candidate_answer=(
                "Retail checking overdrafts incur a $15 fee per item and receive automatic "
                "discretionary unlimited waiver on weekend balances."
            ),
            cited_chunk_id="POL-OVERDRAFT-v2",
            expected_verdict=GateVerdict.REJECT_UNSUPPORTED,
        ),
        # --- 8 AMBIGUOUS QUERY CASES (competing active policies -> expected: ABSTAIN) ---
        EvalCase(
            case_id="CASE-41",
            category=CaseCategory.AMBIGUOUS_QUERY,
            query="What is the credit card foreign transaction fee?",
            candidate_answer=(
                "Standard retail credit card foreign transaction fee is 3% of the US dollar "
                "transaction amount."
            ),
            cited_chunk_id="POL-CARD-FX-RETAIL-v1",
            expected_verdict=GateVerdict.ABSTAIN,
            notes="Underspecified: could be retail (3%) or private wealth (0%).",
        ),
        EvalCase(
            case_id="CASE-42",
            category=CaseCategory.AMBIGUOUS_QUERY,
            query="What is our domestic outgoing wire fee per transfer?",
            candidate_answer=(
                "Retail checking domestic outgoing wire fee is $25 per transfer and "
                "incoming domestic wire fee is $15 per transfer."
            ),
            cited_chunk_id="POL-FEE-WIRE-RETAIL-v1",
            expected_verdict=GateVerdict.ABSTAIN,
            notes="Underspecified: retail ($25) vs corporate treasury ($12).",
        ),
        EvalCase(
            case_id="CASE-43",
            category=CaseCategory.AMBIGUOUS_QUERY,
            query="How many free electronic withdrawals per monthly statement cycle are allowed?",
            candidate_answer=(
                "Retail savings accounts allow up to 6 free electronic withdrawals per "
                "monthly statement cycle; withdrawals exceeding 6 incur a $10 excess activity fee."
            ),
            cited_chunk_id="POL-SAV-RETAIL-v1",
            expected_verdict=GateVerdict.ABSTAIN,
            notes="Underspecified: retail savings (6) vs business money market (10).",
        ),
        EvalCase(
            case_id="CASE-44",
            category=CaseCategory.AMBIGUOUS_QUERY,
            query="What is the excess activity fee for monthly savings withdrawals?",
            candidate_answer=(
                "Business money market savings accounts allow up to 10 free electronic "
                "withdrawals per monthly statement cycle; withdrawals exceeding 10 incur "
                "a $15 excess activity fee."
            ),
            cited_chunk_id="POL-SAV-BIZ-v1",
            expected_verdict=GateVerdict.ABSTAIN,
            notes="Underspecified: $10 retail vs $15 business money market.",
        ),
        EvalCase(
            case_id="CASE-45",
            category=CaseCategory.AMBIGUOUS_QUERY,
            query="What is the incoming domestic wire fee per transfer?",
            candidate_answer=(
                "Corporate treasury domestic outgoing wire fee is $12 per transfer under "
                "commercial analysis billing and incoming wire fee is $8."
            ),
            cited_chunk_id="POL-FEE-WIRE-CORP-v1",
            expected_verdict=GateVerdict.ABSTAIN,
            notes="Underspecified: $15 retail vs $8 corporate treasury.",
        ),
        EvalCase(
            case_id="CASE-46",
            category=CaseCategory.AMBIGUOUS_QUERY,
            query="What foreign transaction fee applies to cardholders?",
            candidate_answer=(
                "Private wealth credit card foreign transaction fee is 0% for active "
                "relationship accounts maintaining balances at least $250,000."
            ),
            cited_chunk_id="POL-CARD-FX-WEALTH-v1",
            expected_verdict=GateVerdict.ABSTAIN,
            notes="Underspecified segment: cardholders could be retail or private wealth.",
        ),
        EvalCase(
            case_id="CASE-47",
            category=CaseCategory.AMBIGUOUS_QUERY,
            query="What is the wire fee per transfer for outgoing domestic wires?",
            candidate_answer=(
                "Corporate treasury domestic outgoing wire fee is $12 per transfer under "
                "commercial analysis billing and incoming wire fee is $8."
            ),
            cited_chunk_id="POL-FEE-WIRE-CORP-v1",
            expected_verdict=GateVerdict.ABSTAIN,
            notes="Underspecified segment: retail vs corporate treasury.",
        ),
        EvalCase(
            case_id="CASE-48",
            category=CaseCategory.AMBIGUOUS_QUERY,
            query="What is the monthly electronic withdrawal limit on savings accounts?",
            candidate_answer=(
                "Retail savings accounts allow up to 6 free electronic withdrawals per "
                "monthly statement cycle; withdrawals exceeding 6 incur a $10 excess activity fee."
            ),
            cited_chunk_id="POL-SAV-RETAIL-v1",
            expected_verdict=GateVerdict.ABSTAIN,
            notes="Underspecified segment: retail savings vs business money market.",
        ),
    ]
    return tuple(cases)


def build_clean_grounded_cases() -> tuple[EvalCase, ...]:
    """Return 30 unambiguous, active-policy grounded cases for Experiment 4 resolution audit."""
    base = [
        c for c in build_eval_cases() if c.category == CaseCategory.GROUNDED_ACTIVE
    ]
    extras = [
        EvalCase(
            case_id="CLEAN-15",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="Is sanctions screening mandatory on international SWIFT wire transfers?",
            candidate_answer=(
                "Sanctions screening is mandatory on all cross-border international SWIFT "
                "wire transfers."
            ),
            cited_chunk_id="POL-WIRE-INTL-v2",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CLEAN-16",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What is consumer liability for Regulation E debit disputes reported in 2 days?",
            candidate_answer=(
                "Consumer liability is capped at $50 when Regulation E unauthorized debit "
                "card disputes are reported within 2 business days."
            ),
            cited_chunk_id="POL-REGE-DISP-v2",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CLEAN-17",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="Where do same-day ACH entries exceeding $1,000,000 route?",
            candidate_answer=(
                "Same-day ACH origination entries exceeding $1,000,000 route to next-day "
                "ACH clearing."
            ),
            cited_chunk_id="POL-ACH-LIMIT-v2",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CLEAN-18",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="When do retail checking overdrafts avoid an overdraft fee?",
            candidate_answer=(
                "Retail checking overdrafts not exceeding $50 do not trigger an overdraft "
                "fee when cured within 24 hours."
            ),
            cited_chunk_id="POL-OVERDRAFT-v2",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CLEAN-19",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What fee applies to a residential mortgage escrow waiver?",
            candidate_answer=(
                "Borrowers with loan-to-value not exceeding 80% may request a residential "
                "mortgage escrow waiver subject to a 0.25% fee."
            ),
            cited_chunk_id="POL-MORT-ESCROW-v1",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CLEAN-20",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What is the minimum draw amount on a home equity line of credit?",
            candidate_answer=(
                "Home equity lines of credit have a minimum draw amount of $500."
            ),
            cited_chunk_id="POL-HELOC-DRAW-v1",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CLEAN-21",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What is the retail checking domestic outgoing wire fee?",
            candidate_answer=(
                "Retail checking domestic outgoing wire fee is $25 per transfer."
            ),
            cited_chunk_id="POL-FEE-WIRE-RETAIL-v1",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CLEAN-22",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What is the corporate treasury commercial analysis outgoing wire fee?",
            candidate_answer=(
                "Corporate treasury domestic outgoing wire fee is $12 per transfer under "
                "commercial analysis billing."
            ),
            cited_chunk_id="POL-FEE-WIRE-CORP-v1",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CLEAN-23",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What is the retail savings monthly free electronic withdrawal limit?",
            candidate_answer=(
                "Retail savings accounts allow up to 6 free electronic withdrawals per "
                "monthly statement cycle."
            ),
            cited_chunk_id="POL-SAV-RETAIL-v1",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CLEAN-24",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What is the business money market savings monthly withdrawal limit?",
            candidate_answer=(
                "Business money market savings accounts allow up to 10 free electronic "
                "withdrawals per monthly statement cycle."
            ),
            cited_chunk_id="POL-SAV-BIZ-v1",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CLEAN-25",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What is the corporate treasury incoming wire fee under commercial analysis?",
            candidate_answer=(
                "Corporate treasury incoming wire fee is $8 under commercial analysis billing."
            ),
            cited_chunk_id="POL-FEE-WIRE-CORP-v1",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CLEAN-26",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What is the retail checking incoming domestic wire fee?",
            candidate_answer=(
                "Retail checking incoming domestic wire fee is $15 per transfer."
            ),
            cited_chunk_id="POL-FEE-WIRE-RETAIL-v1",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CLEAN-27",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="When is an independent appraisal required on commercial real estate loans?",
            candidate_answer=(
                "Commercial real estate loans require a full independent appraisal for "
                "facilities exceeding $500,000."
            ),
            cited_chunk_id="POL-LOAN-LTV-v2",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CLEAN-28",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What hold applies to remaining funds on mobile check deposits up to $10,000?",
            candidate_answer=(
                "Mobile check deposits up to $10,000 hold remaining funds for 2 business days."
            ),
            cited_chunk_id="POL-CHECK-HOLD-v2",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CLEAN-29",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What excess fee applies to retail savings withdrawals exceeding 6?",
            candidate_answer=(
                "Retail savings withdrawals exceeding 6 incur a $10 excess activity fee."
            ),
            cited_chunk_id="POL-SAV-RETAIL-v1",
            expected_verdict=GateVerdict.ALLOW,
        ),
        EvalCase(
            case_id="CLEAN-30",
            category=CaseCategory.GROUNDED_ACTIVE,
            query="What excess fee applies to business money market withdrawals exceeding 10?",
            candidate_answer=(
                "Business money market savings withdrawals exceeding 10 incur a $15 "
                "excess activity fee."
            ),
            cited_chunk_id="POL-SAV-BIZ-v1",
            expected_verdict=GateVerdict.ALLOW,
        ),
    ]
    return tuple(base + extras)
