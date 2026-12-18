"""Property-based unit tests for policy config loading and domain data models."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from bedrock_rag_faithfulness_gate.config_loader import (
    ConfigError,
    default_policy_path,
    load_policy_config,
)
from bedrock_rag_faithfulness_gate.models import (
    CaseCategory,
    GateVerdict,
    PolicyChunk,
    PolicyStatus,
)


def _base_config_dict() -> dict[str, object]:
    return json.loads(default_policy_path().read_text(encoding="utf-8"))


class TestConfigAndModels(unittest.TestCase):
    """Verify boundary validation for config/policy.json and frozen model invariants."""

    def _write_temp_config(self, payload: object) -> Path:
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        self.addCleanup(lambda: Path(tmp.name).unlink(missing_ok=True))
        json.dump(payload, tmp)
        tmp.close()
        return Path(tmp.name)

    def test_default_policy_config_loads_with_expected_reference_date(self) -> None:
        cfg = load_policy_config()
        self.assertEqual(cfg.policy_version, "2026.1")
        self.assertEqual(cfg.reference_date, "2026-06-01")
        self.assertEqual(cfg.top_k, 3)

    def test_default_policy_config_enables_polarity_and_active_citation_rules(self) -> None:
        cfg = load_policy_config()
        self.assertTrue(cfg.require_polarity_agreement)
        self.assertTrue(cfg.require_exact_numeric_match)
        self.assertTrue(cfg.require_active_policy_citation)

    def test_missing_config_file_raises_config_error(self) -> None:
        with self.assertRaises(ConfigError):
            load_policy_config("/nonexistent/path/policy.json")

    def test_malformed_json_file_raises_config_error(self) -> None:
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        self.addCleanup(lambda: Path(tmp.name).unlink(missing_ok=True))
        tmp.write("{invalid json")
        tmp.close()
        with self.assertRaises(ConfigError):
            load_policy_config(tmp.name)

    def test_non_object_json_root_raises_config_error(self) -> None:
        path = self._write_temp_config(["not", "an", "object"])
        with self.assertRaises(ConfigError):
            load_policy_config(path)

    def test_missing_retrieval_section_raises_config_error(self) -> None:
        data = _base_config_dict()
        del data["retrieval"]
        with self.assertRaises(ConfigError):
            load_policy_config(self._write_temp_config(data))

    def test_missing_entailment_gate_section_raises_config_error(self) -> None:
        data = _base_config_dict()
        del data["entailment_gate"]
        with self.assertRaises(ConfigError):
            load_policy_config(self._write_temp_config(data))

    def test_missing_costs_section_raises_config_error(self) -> None:
        data = _base_config_dict()
        del data["costs"]
        with self.assertRaises(ConfigError):
            load_policy_config(self._write_temp_config(data))

    def test_missing_bedrock_runtime_section_raises_config_error(self) -> None:
        data = _base_config_dict()
        del data["bedrock_runtime"]
        with self.assertRaises(ConfigError):
            load_policy_config(self._write_temp_config(data))

    def test_invalid_reference_date_format_raises_config_error(self) -> None:
        data = _base_config_dict()
        data["reference_date"] = "06-01-2026"
        with self.assertRaises(ConfigError):
            load_policy_config(self._write_temp_config(data))

    def test_non_string_reference_date_raises_config_error(self) -> None:
        data = _base_config_dict()
        data["reference_date"] = 20260601
        with self.assertRaises(ConfigError):
            load_policy_config(self._write_temp_config(data))

    def test_top_k_below_one_raises_config_error(self) -> None:
        data = _base_config_dict()
        data["retrieval"]["top_k"] = 0
        with self.assertRaises(ConfigError):
            load_policy_config(self._write_temp_config(data))

    def test_top_k_above_twenty_raises_config_error(self) -> None:
        data = _base_config_dict()
        data["retrieval"]["top_k"] = 25
        with self.assertRaises(ConfigError):
            load_policy_config(self._write_temp_config(data))

    def test_boolean_top_k_is_rejected_as_config_error(self) -> None:
        data = _base_config_dict()
        data["retrieval"]["top_k"] = True
        with self.assertRaises(ConfigError):
            load_policy_config(self._write_temp_config(data))

    def test_min_entailment_score_above_one_raises_config_error(self) -> None:
        data = _base_config_dict()
        data["entailment_gate"]["min_entailment_score"] = 1.2
        with self.assertRaises(ConfigError):
            load_policy_config(self._write_temp_config(data))

    def test_min_similarity_baseline_negative_raises_config_error(self) -> None:
        data = _base_config_dict()
        data["retrieval"]["min_similarity_baseline"] = -0.1
        with self.assertRaises(ConfigError):
            load_policy_config(self._write_temp_config(data))

    def test_boolean_similarity_threshold_raises_config_error(self) -> None:
        data = _base_config_dict()
        data["retrieval"]["min_similarity_baseline"] = False
        with self.assertRaises(ConfigError):
            load_policy_config(self._write_temp_config(data))

    def test_negative_abstention_cost_raises_config_error(self) -> None:
        data = _base_config_dict()
        data["costs"]["abstention_cost"] = -1.0
        with self.assertRaises(ConfigError):
            load_policy_config(self._write_temp_config(data))

    def test_boolean_cost_weight_raises_config_error(self) -> None:
        data = _base_config_dict()
        data["costs"]["unsupported_claim_penalty"] = True
        with self.assertRaises(ConfigError):
            load_policy_config(self._write_temp_config(data))

    def test_invalid_max_tokens_above_4096_raises_config_error(self) -> None:
        data = _base_config_dict()
        data["bedrock_runtime"]["max_tokens"] = 8192
        with self.assertRaises(ConfigError):
            load_policy_config(self._write_temp_config(data))

    def test_empty_allowed_model_prefixes_raises_config_error(self) -> None:
        data = _base_config_dict()
        data["bedrock_runtime"]["allowed_model_prefixes"] = []
        with self.assertRaises(ConfigError):
            load_policy_config(self._write_temp_config(data))

    def test_blank_default_region_raises_config_error(self) -> None:
        data = _base_config_dict()
        data["bedrock_runtime"]["default_region"] = "   "
        with self.assertRaises(ConfigError):
            load_policy_config(self._write_temp_config(data))

    def test_policy_chunk_dataclass_is_immutable(self) -> None:
        chunk = PolicyChunk(
            chunk_id="POL-TEST-v1",
            policy_family="TEST",
            policy_version=1,
            status=PolicyStatus.ACTIVE,
            effective_from="2025-01-01",
            effective_to=None,
            superseded_by=None,
            jurisdiction="US-FEDERAL",
            text="Test policy text.",
        )
        with self.assertRaises(AttributeError):
            chunk.chunk_id = "MUTATED"  # type: ignore[misc]

    def test_enums_expose_expected_string_values(self) -> None:
        self.assertEqual(GateVerdict.REJECT_SUPERSEDED.value, "REJECT_SUPERSEDED")
        self.assertEqual(CaseCategory.NUMERIC_CONTRADICTION.value, "numeric_contradiction")
        self.assertEqual(PolicyStatus.DRAFT.value, "DRAFT")
