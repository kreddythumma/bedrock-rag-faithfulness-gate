"""Offline-validated Amazon Bedrock Converse wire contract and optional boto3 adapter.

Validates all request preconditions (model prefix, token bounds, temperature,
citations, and ISO reference date) BEFORE importing boto3 so callers receive
deterministic contract errors without requiring AWS SDK installation in CI.
"""

from __future__ import annotations

import datetime as dt
import re
from typing import Any

from bedrock_rag_faithfulness_gate.models import PolicyConfig

_CHUNK_ID_RE = re.compile(r"^POL-[A-Z0-9-]+-v\d+$")


class BedrockContractError(ValueError):
    """Raised when a Bedrock Converse request violates the grounded wire contract."""


def _validate_request_args(
    model_id: str,
    query: str,
    cited_chunk_ids: list[str] | tuple[str, ...],
    config: PolicyConfig,
    *,
    region: str | None = None,
    max_tokens: int | None = None,
    temperature: float | None = None,
) -> tuple[str, int, float]:
    if not isinstance(model_id, str) or not model_id.strip():
        raise BedrockContractError("model_id must be a non-empty string")
    if not any(model_id.startswith(prefix) for prefix in config.allowed_model_prefixes):
        raise BedrockContractError(
            f"model_id {model_id!r} does not match allowed prefixes "
            f"{config.allowed_model_prefixes}"
        )
    if not isinstance(query, str) or not query.strip():
        raise BedrockContractError("query must be a non-empty string")
    if not cited_chunk_ids:
        raise BedrockContractError("cited_chunk_ids must contain at least one active chunk ID")
    for cid in cited_chunk_ids:
        if not isinstance(cid, str) or not _CHUNK_ID_RE.match(cid):
            raise BedrockContractError(
                f"Invalid cited chunk ID {cid!r}; expected pattern POL-<FAMILY>-v<N>"
            )

    try:
        dt.date.fromisoformat(config.reference_date)
    except ValueError as exc:
        raise BedrockContractError(
            f"Invalid reference_date in policy config: {config.reference_date!r}"
        ) from exc

    resolved_region = config.default_region if region is None else region
    if not isinstance(resolved_region, str) or not resolved_region.strip():
        raise BedrockContractError("region must be a non-empty AWS region string")

    resolved_tokens = config.max_tokens if max_tokens is None else max_tokens
    if (
        isinstance(resolved_tokens, bool)
        or not isinstance(resolved_tokens, int)
        or resolved_tokens < 1
        or resolved_tokens > 4096
    ):
        raise BedrockContractError(
            f"max_tokens must be an integer in [1, 4096], got {resolved_tokens!r}"
        )

    resolved_temp = config.temperature if temperature is None else temperature
    if (
        isinstance(resolved_temp, bool)
        or not isinstance(resolved_temp, (int, float))
        or float(resolved_temp) < 0.0
        or float(resolved_temp) > 0.2
    ):
        raise BedrockContractError(
            f"temperature must be in [0.0, 0.2] for grounded banking QA, got {resolved_temp!r}"
        )

    return resolved_region.strip(), resolved_tokens, float(resolved_temp)


def build_converse_payload(
    model_id: str,
    query: str,
    context_chunks: list[str] | tuple[str, ...],
    cited_chunk_ids: list[str] | tuple[str, ...],
    config: PolicyConfig,
    *,
    max_tokens: int | None = None,
    temperature: float | None = None,
) -> dict[str, Any]:
    """Construct a schema-valid Amazon Bedrock Converse API payload offline."""
    _, resolved_tokens, resolved_temp = _validate_request_args(
        model_id,
        query,
        cited_chunk_ids,
        config,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    if not context_chunks or not all(isinstance(c, str) and c.strip() for c in context_chunks):
        raise BedrockContractError("context_chunks must be a non-empty sequence of strings")

    joined_context = "\n\n".join(context_chunks)
    return {
        "modelId": model_id,
        "system": [
            {
                "text": (
                    "Answer strictly from the active banking policy chunks provided. "
                    "Preserve exact numeric thresholds and polarity."
                )
            }
        ],
        "messages": [
            {
                "role": "user",
                "content": [
                    {"text": f"Active policy context:\n{joined_context}\n\nQuestion: {query}"}
                ],
            }
        ],
        "inferenceConfig": {
            "maxTokens": resolved_tokens,
            "temperature": resolved_temp,
        },
        "guardrailMetadata": {
            "policyVersion": config.policy_version,
            "referenceDate": config.reference_date,
            "citedChunkIds": list(cited_chunk_ids),
        },
    }


def invoke_bedrock_converse(
    model_id: str,
    query: str,
    context_chunks: list[str] | tuple[str, ...],
    cited_chunk_ids: list[str] | tuple[str, ...],
    config: PolicyConfig,
    *,
    region: str | None = None,
    max_tokens: int | None = None,
    temperature: float | None = None,
) -> dict[str, Any]:
    """Validate preconditions first, then import boto3 and invoke Bedrock Runtime."""
    resolved_region, _, _ = _validate_request_args(
        model_id,
        query,
        cited_chunk_ids,
        config,
        region=region,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    payload = build_converse_payload(
        model_id=model_id,
        query=query,
        context_chunks=context_chunks,
        cited_chunk_ids=cited_chunk_ids,
        config=config,
        max_tokens=max_tokens,
        temperature=temperature,
    )

    # Optional dependency import sits strictly AFTER all contract validation.
    import boto3  # type: ignore[import-not-found]

    client = boto3.client("bedrock-runtime", region_name=resolved_region)
    return client.converse(
        modelId=payload["modelId"],
        system=payload["system"],
        messages=payload["messages"],
        inferenceConfig=payload["inferenceConfig"],
    )
