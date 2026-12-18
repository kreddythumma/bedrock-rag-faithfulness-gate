"""Enterprise banking RAG faithfulness gate for Amazon Bedrock knowledge retrieval.

Exposes the core verification engine, deterministic banking policy corpus,
trade-off analysis utilities, and offline-validated Bedrock Converse adapter.
"""

from bedrock_rag_faithfulness_gate.bedrock_adapter import (
    BedrockContractError,
    build_converse_payload,
    invoke_bedrock_converse,
)
from bedrock_rag_faithfulness_gate.config_loader import ConfigError, load_policy_config
from bedrock_rag_faithfulness_gate.corpus import (
    build_banking_corpus,
    build_clean_grounded_cases,
    build_eval_cases,
    inject_near_duplicate_distractors,
)
from bedrock_rag_faithfulness_gate.gate import (
    compare_gates,
    evaluate_baseline_similarity_gate,
    evaluate_faithfulness_gate,
)
from bedrock_rag_faithfulness_gate.models import (
    CaseCategory,
    ClaimAudit,
    EvalCase,
    GateDecision,
    GateSummary,
    GateVerdict,
    PolicyChunk,
    PolicyConfig,
    PolicyStatus,
    RetrievedChunk,
)
from bedrock_rag_faithfulness_gate.retriever import VectorRetriever, is_chunk_active
from bedrock_rag_faithfulness_gate.tradeoff import (
    compute_resolution_floor,
    sweep_entailment_thresholds,
)
from bedrock_rag_faithfulness_gate.verifier import (
    extract_numeric_clauses,
    verify_claim_against_chunk,
)

__version__ = "1.0.0"

__all__ = [
    "BedrockContractError",
    "CaseCategory",
    "ClaimAudit",
    "ConfigError",
    "EvalCase",
    "GateDecision",
    "GateSummary",
    "GateVerdict",
    "PolicyChunk",
    "PolicyConfig",
    "PolicyStatus",
    "RetrievedChunk",
    "VectorRetriever",
    "__version__",
    "build_banking_corpus",
    "build_clean_grounded_cases",
    "build_converse_payload",
    "build_eval_cases",
    "compare_gates",
    "compute_resolution_floor",
    "evaluate_baseline_similarity_gate",
    "evaluate_faithfulness_gate",
    "extract_numeric_clauses",
    "inject_near_duplicate_distractors",
    "invoke_bedrock_converse",
    "is_chunk_active",
    "load_policy_config",
    "sweep_entailment_thresholds",
    "verify_claim_against_chunk",
]
