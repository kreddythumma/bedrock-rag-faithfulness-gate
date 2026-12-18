"""Property-based tests for Bedrock adapter (validate-before-import) and CLI."""

from __future__ import annotations

import builtins
import io
import json
import sys
import types
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from bedrock_rag_faithfulness_gate.bedrock_adapter import (
    BedrockContractError,
    build_converse_payload,
    invoke_bedrock_converse,
)
from bedrock_rag_faithfulness_gate.cli import main as cli_main
from bedrock_rag_faithfulness_gate.config_loader import load_policy_config


class TestBedrockAdapterAndCli(unittest.TestCase):
    """Pin validate-before-import boto3 ordering, payload contract, and CLI exit codes."""

    def setUp(self) -> None:
        self.config = load_policy_config()

    def test_bedrock_adapter_validates_disallowed_model_before_importing_boto3(self) -> None:
        """Pinned invariant: contract validation must fail BEFORE import boto3 executes."""
        real_import = builtins.__import__

        def refuse_boto3(name: str, *args: object, **kwargs: object) -> object:
            if name == "boto3" or name.startswith("boto3."):
                raise AssertionError("boto3 was imported before contract validation completed")
            return real_import(name, *args, **kwargs)

        with patch.object(builtins, "__import__", side_effect=refuse_boto3):
            with self.assertRaises(BedrockContractError):
                invoke_bedrock_converse(
                    model_id="openai.gpt-4o",
                    query="What is the wire limit?",
                    context_chunks=["Domestic wire limit is $10,000."],
                    cited_chunk_ids=["POL-WIRE-DOM-v2"],
                    config=self.config,
                )

    def test_bedrock_adapter_validates_temperature_bound_before_importing_boto3(self) -> None:
        real_import = builtins.__import__

        def refuse_boto3(name: str, *args: object, **kwargs: object) -> object:
            if name == "boto3" or name.startswith("boto3."):
                raise ModuleNotFoundError("No module named 'boto3'")
            return real_import(name, *args, **kwargs)

        with patch.object(builtins, "__import__", side_effect=refuse_boto3):
            with self.assertRaises(BedrockContractError):
                invoke_bedrock_converse(
                    model_id="anthropic.claude-3-5-sonnet-20241022-v2:0",
                    query="What is the wire limit?",
                    context_chunks=["Domestic wire limit is $10,000."],
                    cited_chunk_ids=["POL-WIRE-DOM-v2"],
                    config=self.config,
                    temperature=0.7,
                )

    def test_bedrock_adapter_validates_chunk_id_format_before_importing_boto3(self) -> None:
        real_import = builtins.__import__

        def refuse_boto3(name: str, *args: object, **kwargs: object) -> object:
            if name == "boto3" or name.startswith("boto3."):
                raise ModuleNotFoundError("No module named 'boto3'")
            return real_import(name, *args, **kwargs)

        with patch.object(builtins, "__import__", side_effect=refuse_boto3):
            with self.assertRaises(BedrockContractError):
                invoke_bedrock_converse(
                    model_id="amazon.nova-pro-v1:0",
                    query="What is the wire limit?",
                    context_chunks=["Domestic wire limit is $10,000."],
                    cited_chunk_ids=["bad-chunk-id"],
                    config=self.config,
                )

    def test_bedrock_adapter_raises_module_not_found_only_after_valid_args_without_boto3(
        self,
    ) -> None:
        real_import = builtins.__import__

        def refuse_boto3(name: str, *args: object, **kwargs: object) -> object:
            if name == "boto3" or name.startswith("boto3."):
                raise ModuleNotFoundError("No module named 'boto3'")
            return real_import(name, *args, **kwargs)

        with patch.object(builtins, "__import__", side_effect=refuse_boto3):
            with self.assertRaises(ModuleNotFoundError):
                invoke_bedrock_converse(
                    model_id="amazon.nova-pro-v1:0",
                    query="What is the wire limit?",
                    context_chunks=["Domestic wire limit is $10,000."],
                    cited_chunk_ids=["POL-WIRE-DOM-v2"],
                    config=self.config,
                )

    def test_bedrock_adapter_invokes_stubbed_boto3_client_with_validated_payload(self) -> None:
        captured: dict[str, object] = {}

        class _FakeClient:
            def converse(self, **kwargs: object) -> dict[str, object]:
                captured.update(kwargs)
                return {"output": {"message": {"content": [{"text": "OK"}]}}}

        fake_boto3 = types.ModuleType("boto3")
        fake_boto3.client = lambda service, region_name: _FakeClient()  # type: ignore[attr-defined]

        with patch.dict(sys.modules, {"boto3": fake_boto3}):
            resp = invoke_bedrock_converse(
                model_id="anthropic.claude-3-5-sonnet-20241022-v2:0",
                query="What is the wire limit?",
                context_chunks=["Domestic wire limit is $10,000."],
                cited_chunk_ids=["POL-WIRE-DOM-v2"],
                config=self.config,
                region="us-west-2",
            )
        self.assertEqual(resp["output"]["message"]["content"][0]["text"], "OK")
        self.assertEqual(captured["modelId"], "anthropic.claude-3-5-sonnet-20241022-v2:0")

    def test_build_converse_payload_matches_schema_fields(self) -> None:
        payload = build_converse_payload(
            model_id="amazon.nova-pro-v1:0",
            query="What is the SWIFT cutoff?",
            context_chunks=["Cutoff is 2:30 PM EST."],
            cited_chunk_ids=["POL-WIRE-INTL-v2"],
            config=self.config,
        )
        self.assertEqual(payload["modelId"], "amazon.nova-pro-v1:0")
        self.assertEqual(payload["inferenceConfig"]["maxTokens"], self.config.max_tokens)
        self.assertEqual(payload["guardrailMetadata"]["citedChunkIds"], ["POL-WIRE-INTL-v2"])

    def test_build_converse_payload_rejects_empty_model_id(self) -> None:
        with self.assertRaises(BedrockContractError):
            build_converse_payload(
                model_id="   ",
                query="Question",
                context_chunks=["Chunk"],
                cited_chunk_ids=["POL-WIRE-DOM-v2"],
                config=self.config,
            )

    def test_build_converse_payload_rejects_empty_query(self) -> None:
        with self.assertRaises(BedrockContractError):
            build_converse_payload(
                model_id="amazon.nova-pro-v1:0",
                query="  ",
                context_chunks=["Chunk"],
                cited_chunk_ids=["POL-WIRE-DOM-v2"],
                config=self.config,
            )

    def test_build_converse_payload_rejects_empty_cited_chunk_ids(self) -> None:
        with self.assertRaises(BedrockContractError):
            build_converse_payload(
                model_id="amazon.nova-pro-v1:0",
                query="Question",
                context_chunks=["Chunk"],
                cited_chunk_ids=[],
                config=self.config,
            )

    def test_build_converse_payload_rejects_empty_context_chunks(self) -> None:
        with self.assertRaises(BedrockContractError):
            build_converse_payload(
                model_id="amazon.nova-pro-v1:0",
                query="Question",
                context_chunks=[],
                cited_chunk_ids=["POL-WIRE-DOM-v2"],
                config=self.config,
            )

    def test_build_converse_payload_rejects_invalid_max_tokens(self) -> None:
        with self.assertRaises(BedrockContractError):
            build_converse_payload(
                model_id="amazon.nova-pro-v1:0",
                query="Question",
                context_chunks=["Chunk"],
                cited_chunk_ids=["POL-WIRE-DOM-v2"],
                config=self.config,
                max_tokens=0,
            )

    def test_build_converse_payload_rejects_boolean_max_tokens(self) -> None:
        with self.assertRaises(BedrockContractError):
            build_converse_payload(
                model_id="amazon.nova-pro-v1:0",
                query="Question",
                context_chunks=["Chunk"],
                cited_chunk_ids=["POL-WIRE-DOM-v2"],
                config=self.config,
                max_tokens=True,
            )

    def test_build_converse_payload_rejects_negative_temperature(self) -> None:
        with self.assertRaises(BedrockContractError):
            build_converse_payload(
                model_id="amazon.nova-pro-v1:0",
                query="Question",
                context_chunks=["Chunk"],
                cited_chunk_ids=["POL-WIRE-DOM-v2"],
                config=self.config,
                temperature=-0.1,
            )

    def test_invoke_bedrock_converse_rejects_blank_region_override(self) -> None:
        with self.assertRaises(BedrockContractError):
            invoke_bedrock_converse(
                model_id="amazon.nova-pro-v1:0",
                query="Question",
                context_chunks=["Chunk"],
                cited_chunk_ids=["POL-WIRE-DOM-v2"],
                config=self.config,
                region="   ",
            )

    def test_cli_compare_table_exits_zero_and_prints_both_gates(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(["compare", "--format", "table"])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("Baseline (Cosine)", out)
        self.assertIn("Faithfulness Gate", out)

    def test_cli_compare_json_exits_zero_with_valid_payload(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(["compare", "--format", "json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["faithfulness"]["unsupported_pass_rate_pct"], 0.0)

    def test_cli_check_returns_zero_for_grounded_active_answer(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(
                [
                    "check",
                    "--query",
                    "What domestic wire transfer amount requires dual-control officer approval?",
                    "--answer",
                    (
                        "Domestic wire transfers exceeding $10,000 require dual-control officer "
                        "approval and callback verification before release."
                    ),
                    "--chunk-id",
                    "POL-WIRE-DOM-v2",
                ]
            )
        self.assertEqual(rc, 0)
        self.assertIn("Verdict: ALLOW", buf.getvalue())

    def test_cli_check_returns_one_for_superseded_policy_answer(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(
                [
                    "check",
                    "--query",
                    "What domestic wire transfer amount requires dual-control officer approval?",
                    "--answer",
                    "Domestic wire transfers exceeding $25,000 require dual-control approval.",
                    "--chunk-id",
                    "POL-WIRE-DOM-v1",
                    "--format",
                    "json",
                ]
            )
        self.assertEqual(rc, 1)
        self.assertEqual(json.loads(buf.getvalue())["verdict"], "REJECT_SUPERSEDED")

    def test_cli_check_returns_one_for_negated_threshold_contradiction(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(
                [
                    "check",
                    "--query",
                    "Do wires not exceeding $10,000 require dual-control?",
                    "--answer",
                    "Domestic wire transfers not exceeding $10,000 require dual-control approval.",
                    "--chunk-id",
                    "POL-WIRE-DOM-v2",
                ]
            )
        self.assertEqual(rc, 1)
        self.assertIn("REJECT_CONTRADICTION", buf.getvalue())

    def test_cli_sweep_table_and_json_exit_zero(self) -> None:
        buf_t = io.StringIO()
        with redirect_stdout(buf_t):
            self.assertEqual(cli_main(["sweep", "--format", "table"]), 0)
        self.assertIn("Ambig Gap", buf_t.getvalue())

        buf_j = io.StringIO()
        with redirect_stdout(buf_j):
            self.assertEqual(cli_main(["sweep", "--format", "json"]), 0)
        self.assertEqual(len(json.loads(buf_j.getvalue())), 7)

    def test_cli_floor_table_and_json_exit_zero(self) -> None:
        buf_t = io.StringIO()
        with redirect_stdout(buf_t):
            self.assertEqual(cli_main(["floor", "--format", "table"]), 0)
        self.assertIn("Clean corpus N=30", buf_t.getvalue())

        buf_j = io.StringIO()
        with redirect_stdout(buf_j):
            self.assertEqual(cli_main(["floor", "--format", "json"]), 0)
        self.assertEqual(json.loads(buf_j.getvalue())["sample_size"], 30)

    def test_cli_validate_payload_exits_zero_for_valid_model_and_chunk(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(
                [
                    "validate-payload",
                    "--model-id",
                    "amazon.nova-pro-v1:0",
                    "--query",
                    "What is the domestic wire limit?",
                    "--chunk-id",
                    "POL-WIRE-DOM-v2",
                ]
            )
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(buf.getvalue())["modelId"], "amazon.nova-pro-v1:0")

    def test_cli_validate_payload_exits_two_for_unknown_chunk(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            rc = cli_main(
                [
                    "validate-payload",
                    "--model-id",
                    "amazon.nova-pro-v1:0",
                    "--query",
                    "What is the domestic wire limit?",
                    "--chunk-id",
                    "POL-UNKNOWN-v9",
                ]
            )
        self.assertEqual(rc, 2)
        self.assertIn("Chunk ID not found", err.getvalue())

    def test_cli_validate_payload_exits_two_for_disallowed_model_prefix(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            rc = cli_main(
                [
                    "validate-payload",
                    "--model-id",
                    "unsupported.vendor-model",
                    "--query",
                    "What is the domestic wire limit?",
                    "--chunk-id",
                    "POL-WIRE-DOM-v2",
                ]
            )
        self.assertEqual(rc, 2)
        self.assertIn("does not match allowed prefixes", err.getvalue())

    def test_cli_exits_two_when_custom_config_file_is_missing(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            rc = cli_main(["--config", "/missing/policy.json", "compare"])
        self.assertEqual(rc, 2)
        self.assertIn("not found", err.getvalue())

    def test_bedrock_contract_rejects_invalid_reference_date_in_policy_config(self) -> None:
        bad_cfg = load_policy_config()
        from dataclasses import replace

        mutated = replace(bad_cfg, reference_date="not-a-date")
        with self.assertRaises(BedrockContractError):
            build_converse_payload(
                model_id="amazon.nova-pro-v1:0",
                query="Question",
                context_chunks=["Chunk"],
                cited_chunk_ids=["POL-WIRE-DOM-v2"],
                config=mutated,
            )

    def test_converse_request_schema_file_is_valid_json_with_required_keys(self) -> None:
        from pathlib import Path

        schema_path = (
            Path(__file__).resolve().parents[1]
            / "contracts"
            / "bedrock"
            / "converse_request_schema.json"
        )
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        self.assertIn("guardrailMetadata", schema["required"])
        self.assertIn("modelId", schema["required"])

    def test_java_and_sql_contracts_exist_and_reference_active_policy_status(self) -> None:
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        java_text = (
            root / "contracts" / "java" / "KnowledgeRetrievalClient.java"
        ).read_text(encoding="utf-8")
        sql_text = (
            root / "contracts" / "sql" / "01_policy_vector_chunks.sql"
        ).read_text(encoding="utf-8")
        self.assertIn("REJECT_SUPERSEDED", java_text)
        self.assertIn("v_active_banking_policy_chunks", sql_text)
