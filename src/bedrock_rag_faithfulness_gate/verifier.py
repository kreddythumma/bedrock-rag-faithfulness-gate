"""Citation entailment, numeric threshold, and polarity verifier for banking RAG.

Separates lexical overlap from actual support by checking:
1. Policy recency and ACTIVE status on the configured reference date.
2. Exact numeric threshold agreement across currencies, percentages, and periods.
3. Sentence-aligned polarity agreement around thresholds (e.g., "not exceeding
   $10,000" vs "exceeding $10,000") so negated bounds cannot match affirmative
   obligations in multi-sentence policy chunks.
4. High-risk banking commitment terms present in the answer but absent from
   the cited source chunk.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from bedrock_rag_faithfulness_gate.models import ClaimAudit, PolicyChunk
from bedrock_rag_faithfulness_gate.retriever import is_chunk_active, tokenize

_NUM_RE = re.compile(
    r"(\$[0-9][0-9,]*(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?%|\b[0-9][0-9,]*(?:\.[0-9]+)?\b)"
)
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")

_NEGATED_MULTI = (
    "not exceeding",
    "no more than",
    "at most",
    "up to",
    "less than",
    "not required",
    "no longer",
    "not permitted",
    "not allowed",
    "do not",
    "does not",
    "without requiring",
)

_NEGATED_SINGLE = (
    "under",
    "below",
    "waived",
    "exempt",
    "prohibited",
    "cannot",
    "never",
    "without",
    "declined",
)

_AFFIRMATIVE_MULTI = (
    "at least",
    "more than",
    "greater than",
    "subject to",
    "in excess of",
)

_AFFIRMATIVE_SINGLE = (
    "exceeding",
    "over",
    "above",
    "minimum",
    "required",
    "mandatory",
    "must",
    "applies",
    "enforceable",
)

_HIGH_RISK_COMMITMENT_TERMS = frozenset(
    {
        "waived",
        "waiver",
        "exempt",
        "exemption",
        "override",
        "instant",
        "unlimited",
        "automatic",
        "automatically",
        "discretionary",
        "verbal",
        "weekend",
        "preapproved",
        "retroactive",
        "unsecured",
        "guaranteed",
        "zero",
        "free",
        "unverified",
        "oral",
    }
)


@dataclass(frozen=True)
class NumericClause:
    """A normalized numeric literal paired with its local polarity."""

    value: str
    polarity: str


def _normalize_number(token: str) -> str:
    cleaned = token.strip().replace(",", "")
    if cleaned.startswith("$"):
        return "$" + cleaned[1:].rstrip("0").rstrip(".") if "." in cleaned else cleaned
    if cleaned.endswith("%"):
        body = cleaned[:-1]
        if "." in body:
            body = body.rstrip("0").rstrip(".")
        return body + "%"
    if "." in cleaned:
        return cleaned.rstrip("0").rstrip(".")
    return cleaned


def _classify_window_polarity(window: str) -> str:
    """Classify polarity of a text window, checking multi-word negations first."""
    lower = " " + re.sub(r"\s+", " ", window.lower()).strip() + " "
    for phrase in _NEGATED_MULTI:
        if f" {phrase} " in lower:
            return "NEGATED"
    for phrase in _AFFIRMATIVE_MULTI:
        if f" {phrase} " in lower:
            return "AFFIRMATIVE"
    words = set(re.findall(r"[a-z]+", lower))
    if words & set(_NEGATED_SINGLE):
        return "NEGATED"
    if words & set(_AFFIRMATIVE_SINGLE):
        return "AFFIRMATIVE"
    return "NEUTRAL"


def extract_numeric_clauses(text: str) -> tuple[NumericClause, ...]:
    """Extract normalized numeric tokens with local polarity from text."""
    clauses: list[NumericClause] = []
    prev_end = 0
    for match in _NUM_RE.finditer(text):
        raw = match.group(1)
        if re.fullmatch(r"20[12][0-9]", raw):
            prev_end = match.end()
            continue
        start = max(prev_end, match.start() - 64)
        window = text[start : match.start()]
        polarity = _classify_window_polarity(window)
        clauses.append(NumericClause(value=_normalize_number(raw), polarity=polarity))
        prev_end = match.end()
    return tuple(clauses)


def _best_aligned_sentence(answer_text: str, chunk_text: str) -> str:
    """Select the source sentence with highest content-token overlap with answer_text."""
    sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(chunk_text.strip()) if s.strip()]
    if len(sentences) <= 1:
        return chunk_text
    ans_tokens = set(tokenize(answer_text))
    if not ans_tokens:
        return sentences[0]
    best = sentences[0]
    best_score = -1.0
    for sent in sentences:
        s_tokens = set(tokenize(sent))
        overlap = len(ans_tokens & s_tokens) / max(1, len(ans_tokens | s_tokens))
        if overlap > best_score:
            best_score = overlap
            best = sent
    return best


def verify_claim_against_chunk(
    answer_text: str,
    chunk: PolicyChunk | None,
    reference_date: str,
    *,
    check_polarity: bool = True,
    require_exact_numeric: bool = True,
) -> ClaimAudit:
    """Verify whether a candidate answer is entailed by a cited policy chunk.

    Setting ``check_polarity=False`` reproduces the legacy token-overlap defect
    where negated thresholds such as "not exceeding $10,000" falsely match
    affirmative claims containing "$10,000".
    """
    if chunk is None:
        return ClaimAudit(
            cited_chunk_id="MISSING",
            chunk_exists=False,
            is_active_on_date=False,
            entailment_score=0.0,
            token_overlap_ratio=0.0,
            numeric_match=False,
            polarity_match=False,
            unsupported_terms=(),
            reason_codes=("CITED_CHUNK_NOT_FOUND",),
        )

    reasons: list[str] = []
    active = is_chunk_active(chunk, reference_date)
    if not active:
        reasons.append("SUPERSEDED_OR_INACTIVE_POLICY")

    ans_tokens = set(tokenize(answer_text))
    src_tokens = set(tokenize(chunk.text))
    overlap_ratio = (
        round(len(ans_tokens & src_tokens) / len(ans_tokens), 4) if ans_tokens else 0.0
    )

    ans_nums = extract_numeric_clauses(answer_text)
    src_nums = extract_numeric_clauses(chunk.text)
    src_num_values = {c.value for c in src_nums}

    numeric_match = True
    polarity_match = True

    if ans_nums:
        missing_vals = [c.value for c in ans_nums if c.value not in src_num_values]
        if missing_vals and require_exact_numeric:
            numeric_match = False
            reasons.append("NUMERIC_THRESHOLD_MISMATCH")

        if check_polarity:
            aligned_sentence = _best_aligned_sentence(answer_text, chunk.text)
            aligned_nums = extract_numeric_clauses(aligned_sentence)
            aligned_pol_by_val: dict[str, set[str]] = {}
            for clause in aligned_nums:
                aligned_pol_by_val.setdefault(clause.value, set()).add(clause.polarity)
            for clause in ans_nums:
                if clause.value in aligned_pol_by_val and clause.polarity != "NEUTRAL":
                    allowed_pols = aligned_pol_by_val[clause.value]
                    if (
                        clause.polarity not in allowed_pols
                        and "NEUTRAL" not in allowed_pols
                    ):
                        polarity_match = False
                        reasons.append("NUMERIC_POLARITY_CONTRADICTION")
                        break

    if check_polarity and polarity_match and not ans_nums:
        aligned_sentence = _best_aligned_sentence(answer_text, chunk.text)
        ans_pol = _classify_window_polarity(answer_text)
        src_pol = _classify_window_polarity(aligned_sentence)
        if ans_pol != "NEUTRAL" and src_pol != "NEUTRAL" and ans_pol != src_pol:
            polarity_match = False
            reasons.append("STATEMENT_POLARITY_CONTRADICTION")

    unsupported = tuple(
        sorted(
            tok
            for tok in ans_tokens
            if tok in _HIGH_RISK_COMMITMENT_TERMS and tok not in src_tokens
        )
    )
    if unsupported:
        reasons.append("UNSUPPORTED_POLICY_COMMITMENT")

    score = overlap_ratio
    if not numeric_match:
        score = min(score, 0.25)
    if not polarity_match:
        score = min(score, 0.15)
    if unsupported:
        score = max(0.0, score - 0.28 * len(unsupported))
    if not active:
        score = min(score, 0.40)

    return ClaimAudit(
        cited_chunk_id=chunk.chunk_id,
        chunk_exists=True,
        is_active_on_date=active,
        entailment_score=round(max(0.0, min(1.0, score)), 4),
        token_overlap_ratio=overlap_ratio,
        numeric_match=numeric_match,
        polarity_match=polarity_match,
        unsupported_terms=unsupported,
        reason_codes=tuple(reasons),
    )
