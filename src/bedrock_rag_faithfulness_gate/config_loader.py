"""Configuration loader and boundary validator for config/policy.json.

Ensures every threshold, effective date, cost weight, and Bedrock runtime
constraint is read from configuration rather than hardcoded in gate logic.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

from bedrock_rag_faithfulness_gate.models import PolicyConfig


class ConfigError(ValueError):
    """Raised when policy configuration is missing, malformed, or out of range."""


def default_policy_path() -> Path:
    """Locate config/policy.json relative to the repository root."""
    return Path(__file__).resolve().parents[2] / "config" / "policy.json"


def _require_date(value: Any, field_name: str) -> str:
    if not isinstance(value, str):
        raise ConfigError(f"{field_name} must be an ISO YYYY-MM-DD date string")
    try:
        dt.date.fromisoformat(value)
    except ValueError as exc:
        raise ConfigError(f"{field_name} is not a valid ISO date: {value!r}") from exc
    return value


def _require_unit_float(value: Any, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{field_name} must be a numeric value between 0.0 and 1.0")
    val = float(value)
    if val < 0.0 or val > 1.0:
        raise ConfigError(f"{field_name} must be within [0.0, 1.0], got {val}")
    return val


def _require_non_negative(value: Any, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{field_name} must be a non-negative number")
    val = float(value)
    if val < 0.0:
        raise ConfigError(f"{field_name} must be >= 0.0, got {val}")
    return val


def load_policy_config(path: str | Path | None = None) -> PolicyConfig:
    """Load and validate a PolicyConfig from JSON."""
    target = Path(path) if path is not None else default_policy_path()
    if not target.exists():
        raise ConfigError(f"Policy config file not found: {target}")
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Invalid JSON in policy config {target}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ConfigError("Policy config root must be a JSON object")

    for section in ("retrieval", "entailment_gate", "costs", "bedrock_runtime"):
        if section not in raw or not isinstance(raw[section], dict):
            raise ConfigError(f"Missing or invalid config section: {section}")

    ret = raw["retrieval"]
    gate = raw["entailment_gate"]
    costs = raw["costs"]
    br = raw["bedrock_runtime"]

    top_k = ret.get("top_k")
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1 or top_k > 20:
        raise ConfigError(f"retrieval.top_k must be an integer in [1, 20], got {top_k!r}")

    max_tokens = br.get("max_tokens")
    if (
        isinstance(max_tokens, bool)
        or not isinstance(max_tokens, int)
        or max_tokens < 1
        or max_tokens > 4096
    ):
        raise ConfigError(
            f"bedrock_runtime.max_tokens must be an integer in [1, 4096], got {max_tokens!r}"
        )

    prefixes = br.get("allowed_model_prefixes")
    if not isinstance(prefixes, list) or not prefixes or not all(
        isinstance(p, str) and p.strip() for p in prefixes
    ):
        raise ConfigError("bedrock_runtime.allowed_model_prefixes must be a non-empty string list")

    region = br.get("default_region")
    if not isinstance(region, str) or not region.strip():
        raise ConfigError("bedrock_runtime.default_region must be a non-empty string")

    return PolicyConfig(
        policy_version=str(raw.get("policy_version", "")).strip() or "unknown",
        reference_date=_require_date(raw.get("reference_date"), "reference_date"),
        top_k=top_k,
        min_similarity_baseline=_require_unit_float(
            ret.get("min_similarity_baseline"), "retrieval.min_similarity_baseline"
        ),
        allow_superseded_in_baseline=bool(ret.get("allow_superseded_in_baseline", True)),
        enforce_active_only=bool(ret.get("enforce_active_only", True)),
        min_entailment_score=_require_unit_float(
            gate.get("min_entailment_score"), "entailment_gate.min_entailment_score"
        ),
        require_exact_numeric_match=bool(gate.get("require_exact_numeric_match", True)),
        require_polarity_agreement=bool(gate.get("require_polarity_agreement", True)),
        require_active_policy_citation=bool(gate.get("require_active_policy_citation", True)),
        max_ambiguity_gap=_require_unit_float(
            gate.get("max_ambiguity_gap"), "entailment_gate.max_ambiguity_gap"
        ),
        unsupported_claim_penalty=_require_non_negative(
            costs.get("unsupported_claim_penalty"), "costs.unsupported_claim_penalty"
        ),
        superseded_policy_penalty=_require_non_negative(
            costs.get("superseded_policy_penalty"), "costs.superseded_policy_penalty"
        ),
        polarity_contradiction_penalty=_require_non_negative(
            costs.get("polarity_contradiction_penalty"), "costs.polarity_contradiction_penalty"
        ),
        abstention_cost=_require_non_negative(
            costs.get("abstention_cost"), "costs.abstention_cost"
        ),
        correct_answer_value=_require_non_negative(
            costs.get("correct_answer_value"), "costs.correct_answer_value"
        ),
        default_region=region.strip(),
        allowed_model_prefixes=tuple(p.strip() for p in prefixes),
        max_tokens=max_tokens,
        temperature=_require_unit_float(br.get("temperature"), "bedrock_runtime.temperature"),
    )
