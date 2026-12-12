# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""PQC integration gates. Run with Django's isolated test runner in a visible console.

These tests do not perform cryptography or launch subprocesses. The companion
test_pqc_crypto module exercises the native backend. Here the real agent main,
Parametrizer parser/mapping, HTTP views, tool gates and migration run with only
their external process/DB/UI boundaries isolated. Scratch lives under app Temp.
"""
from __future__ import annotations

import importlib
import importlib.util
import json
import logging
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import yaml
from django.apps import apps
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import resolve, reverse

from agent.chat_agent_registry import WRAPPED_CHAT_AGENT_BY_TOOL_NAME, agent_row_name
from agent.services.agent_contracts import (
    get_agent_contract,
    get_parametrizer_source_fields,
    redact_config_for_export,
    redact_flow_snapshot,
)
from agent.services.agent_paths import display_name_from_agent_type, parse_canvas_agent_name

AGENT_DIR = Path(__file__).resolve().parent
NAMES = (
    "KyberKeyGen", "KyberEncryptor", "KyberDecryptor",
    "KyberSigner", "KyberVerifSign", "KyberCertIssuer",
)
OPERATIONS = ("keygen", "encrypt", "decrypt", "sign", "verify", "certify")
FIELDS = (
    "status", "success", "operation", "algorithm", "output_path",
    "public_key_path", "private_key_ref", "certificate_path", "key_id",
    "signature_valid", "trusted", "trust_status", "bytes_processed",
    "sha256", "message", "recipient_key_id", "certificate_serial",
)


def _pqc_migration():
    candidates = sorted((AGENT_DIR / "migrations").glob("*_post_quantum_agents.py"))
    if len(candidates) != 1:
        raise AssertionError("Expected exactly one PQC migration in this edition")
    return importlib.import_module("agent.migrations." + candidates[0].stem)


def _scratch(test):
    parent = AGENT_DIR / "Temp" / "pqc-integration-tests"
    parent.mkdir(parents=True, exist_ok=True)
    scratch = tempfile.TemporaryDirectory(prefix="case-", dir=parent)
    test.addCleanup(scratch.cleanup)
    return Path(scratch.name)


def _spec(name):
    return WRAPPED_CHAT_AGENT_BY_TOOL_NAME["chat_agent_" + name.lower()]


def _config(name):
    path = AGENT_DIR / "agents" / name.lower() / "config.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8-sig"))


def _load_standalone(agent_type):
    """Load shipped code without truncating logs, changing cwd or Popen globally."""
    from agent.agents.flowcreator import flow_knowledge

    filename = AGENT_DIR / "agents" / agent_type / (agent_type + ".py")
    spec = importlib.util.spec_from_file_location("pqc_test_" + agent_type, filename)
    module = importlib.util.module_from_spec(spec)
    before = list(logging.getLogger().handlers)
    try:
        with patch.dict(os.environ, {"AGENT_REANIMATED": "1"}), \
                patch.object(os, "chdir"), patch.object(logging, "basicConfig"), \
                patch.object(subprocess, "_conhost_guard_applied", True, create=True), \
                patch.dict(sys.modules, {"flow_knowledge": flow_knowledge}):
            spec.loader.exec_module(module)
    finally:
        for handler in list(logging.getLogger().handlers):
            if handler not in before:
                logging.getLogger().removeHandler(handler)
                handler.close()
    return module


def _outcome(operation, success=True):
    result = {field: "" for field in FIELDS}
    result.update(
        status="created" if success else "refused", success=success,
        operation=operation, algorithm="ML-DSA-87" if operation in ("sign", "verify", "certify") else "ML-KEM-1024",
        output_path="C:/PQC/result.cms", public_key_path="C:/PQC/key.public.pem",
        private_key_ref="C:/PQC/key.private.p8.dpapi", certificate_path="C:/PQC/cert.pem",
        key_id="a" * 64, signature_valid=False, trusted=False, trust_status="not_checked",
        bytes_processed=12, sha256="b" * 64, message="Operation completed.",
        recipient_key_id="c" * 64, certificate_serial="123",
    )
    return result


def _run_shipped_main(test, name, operation, success=True):
    module = _load_standalone(name.lower())
    backend = SimpleNamespace(OUTPUT_FIELDS=FIELDS, execute=lambda *_args: _outcome(operation, success))
    config = {**_config(name), "target_agents": ["parametrizer_2"]}
    with patch.dict(sys.modules, {"pqc_backend": backend}), \
            patch.object(module, "load_config", return_value=config), \
            patch.object(module, "write_pid_file"), patch.object(module, "remove_pid_file") as remove, \
            patch.object(module, "wait_for_agents_to_stop") as wait, \
            patch.object(module, "start_agent", return_value=True) as start, \
            patch.object(module.time, "sleep"), test.assertLogs(level="INFO") as capture, \
            test.assertRaises(SystemExit) as exit_context:
        module.main()
    test.assertEqual(exit_context.exception.code, 0 if success else 1)
    wait.assert_called_once_with(["parametrizer_2"])
    start.assert_called_once_with("parametrizer_2")
    remove.assert_called_once()
    sections = [record.getMessage() for record in capture.records
                if "INI_SECTION_" + name.upper() + "<<<" in record.getMessage()]
    test.assertEqual(len(sections), 1, "Structured result must be one atomic record")
    return sections[0]


class PqcRegistryTests(SimpleTestCase):
    def test_seed_dependency_matches_this_editions_actual_previous_leaf(self):
        from django.db.migrations.loader import MigrationLoader

        module = _pqc_migration()
        name = module.__name__.rsplit(".", 1)[1]
        sequence = int(name.split("_", 1)[0])
        loader = MigrationLoader(None, load=False)
        loader.load_disk()
        previous = {
            migration_name: migration
            for (label, migration_name), migration in loader.disk_migrations.items()
            if label == "agent" and int(migration_name.split("_", 1)[0]) < sequence
        }
        referenced = {
            dependency for migration in previous.values()
            for label, dependency in migration.dependencies if label == "agent"
        }
        leaves = sorted(set(previous) - referenced)
        self.assertTrue(leaves, "The existing edition must have a migration predecessor")
        self.assertEqual(module.Migration.dependencies, [("agent", leaf) for leaf in leaves])
        self.assertEqual(sequence, max(int(item.split("_", 1)[0]) for item in previous) + 1)

    def test_exact_names_resolve_without_legacy_collisions(self):
        for name in NAMES:
            with self.subTest(name=name):
                self.assertEqual(display_name_from_agent_type(name.lower()), name)
                self.assertEqual(parse_canvas_agent_name(name + "-27"), (name.lower(), name.lower() + "_27"))
                self.assertEqual(get_agent_contract(name).agent_type, name.lower())
        for old_name in ("Kyber-KeyGen", "kyber_keygen", "LegacyBufferKeys", "legacybufferkeys"):
            self.assertEqual(parse_canvas_agent_name(old_name + "-27"), ("legacybufferkeys", "legacybufferkeys_27"))
            self.assertEqual(display_name_from_agent_type(old_name), "LegacyBufferKeys")
            self.assertEqual(get_agent_contract(old_name).agent_type, "legacybufferkeys")

    def test_exact_tooltip_rows_remain_distinct_in_either_table_order(self):
        from agent.views import _parse_agent_purpose_map

        rows = ["| **LegacyBufferKeys** | Legacy implementation. |",
                "| **KyberKeyGen** | Standardized ML-KEM / ML-DSA keys. |"]
        for order in (rows, list(reversed(rows))):
            purposes = _parse_agent_purpose_map(["## Workflow Agents", *order])
            self.assertEqual(purposes["exact:legacybufferkeys"], "Legacy implementation.")
            self.assertEqual(purposes["exact:kyberkeygen"], "Standardized ML-KEM / ML-DSA keys.")

    def test_catalog_and_guide_keep_exact_legacy_and_new_purposes(self):
        from agent.agents.flowcreator.flow_knowledge import guide_sections
        from agent.services.flow_knowledge import build_catalog
        from agent.views import _load_agent_purpose_map

        catalog = build_catalog()["agents"]
        purposes = _load_agent_purpose_map()
        for name in ("KyberKeyGen", "LegacyBufferKeys"):
            key = get_agent_contract(name).agent_type
            self.assertEqual(catalog[key]["purpose"], purposes["exact:" + name.lower()])
        self.assertNotEqual(catalog["kyberkeygen"]["purpose"], catalog["legacybufferkeys"]["purpose"])
        subset = {key: catalog[key] for key in ("kyberkeygen", "legacybufferkeys")}
        for titles in (("KyberKeyGen", "LegacyBufferKeys"), ("LegacyBufferKeys", "KyberKeyGen")):
            guide = "## Available Agents\n" + "\n".join("### " + name + "\nUse " + name for name in titles)
            sections = guide_sections(guide + "\n## Output Format\n", subset)
            self.assertEqual(sections["kyberkeygen"], "### KyberKeyGen\nUse KyberKeyGen")
            self.assertEqual(sections["legacybufferkeys"], "### LegacyBufferKeys\nUse LegacyBufferKeys")

    def test_real_template_discovery_routes_each_new_wrapper_to_its_own_directory(self):
        from agent import tools

        for name in (*NAMES, "LegacyBufferKeys"):
            expected = get_agent_contract(name).agent_type
            discovered = tools._find_template_agent_by_dir_name(expected)
            self.assertIsNotNone(discovered)
            self.assertEqual(discovered["dir_name"], expected)
            self.assertEqual(Path(discovered["agent_dir"]), AGENT_DIR / "agents" / expected)

    def test_overlay_install_cannot_rediscover_the_retired_template(self):
        from agent import tools

        root = _scratch(self)
        for folder in ("kyber_keygen", "legacybufferkeys", "kyberkeygen"):
            (root / folder).mkdir()
            (root / folder / "config.yaml").write_text("{}", encoding="utf-8")
        with patch.object(tools, "_get_template_agents_roots", return_value=[str(root)]):
            names = {entry["dir_name"] for entry in tools._discover_template_agents()}
            self.assertEqual(names, {"kyberkeygen", "legacybufferkeys"})

    def test_chat_template_resolution_rejects_retired_and_ambiguous_spellings(self):
        from agent import tools

        candidates = [
            {"dir_name": "legacybufferkeys", "normalized_name": "legacybufferkeys", "agent_dir": "legacy"},
            {"dir_name": "kyberkeygen", "normalized_name": "kyberkeygen", "agent_dir": "standard"},
        ]
        for order in (candidates, list(reversed(candidates))):
            with patch.object(tools, "_discover_template_agents", return_value=order):
                for name, expected in (("KyberKeyGen", "standard"), ("kyberkeygen", "standard"),
                                       ("LegacyBufferKeys", "legacy"), ("legacybufferkeys", "legacy")):
                    self.assertEqual(tools._find_template_agent_by_dir_name(name)["agent_dir"], expected)
                    result, error = tools._resolve_template_agent("configure " + name + " agent")
                    self.assertIsNone(error)
                    self.assertEqual(result["agent_dir"], expected)
                for name in ("Kyber-KeyGen", "kyber_keygen", "kyberkey gen"):
                    self.assertIsNone(tools._find_template_agent_by_dir_name(name))
                    result, error = tools._resolve_template_agent("configure " + name + " agent")
                    self.assertIsNone(result)
                    self.assertIn("Ambiguous", error)

    def test_isolated_servers_skip_host_tuning_without_changing_normal_startup(self):
        from agent import gpu_perf

        with patch.object(gpu_perf.threading, "Thread") as thread:
            with patch.dict(os.environ, TLAMATINI_SKIP_GPU_PERF="1"):
                gpu_perf.start_in_background({})
                thread.assert_not_called()
            with patch.dict(os.environ, TLAMATINI_SKIP_GPU_PERF="0"):
                gpu_perf.start_in_background({})
                thread.return_value.start.assert_called_once_with()
        for script in ("pqc_agents_visible.py", "pqc_chat_visible.py"):
            source = (AGENT_DIR.parents[1] / "scripts" / script).read_text(encoding="utf-8")
            self.assertIn("TLAMATINI_SKIP_GPU_PERF", source)

    def test_pqc_chat_binds_paths_across_prose_and_preserves_verbatim_values(self):
        from agent import tools

        cases = (
            ("KyberEncryptor", "for the recipient public key at", "recipient_public_key_path", "kem.public.pem"),
            ("KyberDecryptor", "using the protected key at", "private_key_ref", "kem.private.p8.dpapi"),
            ("KyberSigner", "con la clave privada en", "private_key_ref", "dsa.private.p8.dpapi"),
            ("KyberVerifSign", "con la firma en", "signature_path", "firma.p7s"),
        )
        for name, prose, key, filename in cases:
            with self.subTest(name=name):
                last = "public_key_path" if name == "KyberVerifSign" else "output_path"
                values = {
                    "input_path": r"C:\Test PQC\niño, output_path=literal.txt",
                    key: "C:/Test PQC/" + filename,
                    last: "C:/Test PQC/result.bin",
                }
                request = (
                    f"Process the file at input_path='{values['input_path']}' {prose} "
                    f"{key}=\"{values[key]}\" and write the result to {last}='{values[last]}'"
                )
                spec = _spec(name)
                for suffix in ("", ". Never overwrite."):
                    text = tools._pqc_assignment_request(spec.template_dir, request + suffix)
                    config, error, notes = tools._apply_requested_assignments_to_config(_config(name), text)
                    self.assertIsNone(error)
                    self.assertEqual(notes, list(values))
                    for param, value in values.items():
                        self.assertEqual(config[param], value)
                        self.assertEqual(tools._extract_verbatim_assignment(text, param), value)

    def test_pqc_chat_keeps_unknown_parameters_and_leaves_other_wrappers_alone(self):
        from agent import tools

        request = "input_path='in' and write to typo_path='out'"
        normalized = tools._pqc_assignment_request("kybersigner", request)
        _config_value, error, _notes = tools._apply_requested_assignments_to_config(
            _config("KyberSigner"), normalized,
        )
        self.assertIn("typo_path", error)
        for template in ("legacybufferkeys", "kyber_cipher", "kyber_decipher", "filecreator"):
            self.assertEqual(tools._pqc_assignment_request(template, request), request)
        for mixed in ("dns_names=['one.test', 'two.test'], validity_days=30",
                      "input_path='unfinished", "input_path='a', output_path=unquoted"):
            self.assertEqual(tools._pqc_assignment_request("kybercertissuer", mixed), mixed)

    def test_root_ca_demo_and_wrapper_example_parse_to_private_reference_only(self):
        from agent import tools

        prompt = next(content for _, content in _pqc_migration().PROMPTS
                      if "chat_agent_kybercertissuer" in content)
        request = prompt.splitlines()[-1]
        placeholders = re.findall(r"\[\[.*?\]\]", request)
        self.assertEqual(len(placeholders), 2, "Root creation requires private reference and new output path")
        request = request.replace(placeholders[0], "C:/PQC/ca.private.p8.dpapi")
        request = request.replace(placeholders[1], "C:/PQC/root.pem")
        for source in (request, _spec("KyberCertIssuer").example_request):
            with self.subTest(request=source):
                config, error, _notes = tools._apply_requested_assignments_to_config(
                    _config("KyberCertIssuer"), source,
                )
                self.assertIsNone(error)
                self.assertEqual(config["action"], "self_signed_ca")
                self.assertTrue(config["issuer_private_key_ref"].endswith(".private.p8.dpapi"))
                self.assertTrue(config["output_path"].endswith(".pem"))
                self.assertEqual(config["subject_public_key_path"], "")
                self.assertEqual(config["issuer_certificate_path"], "")
                self.assertIsInstance(config["validity_days"], int)

    def test_all_six_wrappers_bind_the_correct_spec(self):
        from agent import tools

        for name in NAMES:
            spec = _spec(name)
            with self.subTest(name=name), patch.object(tools, "_launch_wrapped_chat_agent", return_value='{"ok": true}') as launch:
                self.assertEqual((spec.key, spec.template_dir, spec.display_name), (name.lower(), name.lower(), name))
                self.assertEqual(agent_row_name(spec), name)
                tool = tools._build_wrapped_chat_agent_tool(spec)
                self.assertEqual(tool.name, spec.tool_name)
                self.assertEqual(tool.invoke("input_path='C:/PQC/source.bin'"), '{"ok": true}')
                launch.assert_called_once_with(spec, "input_path='C:/PQC/source.bin'")
                paths = {key for key in _config(name) if key.endswith(("_path", "_ref")) or key == "output_dir"}
                self.assertTrue(paths.issubset(spec.verbatim_fields))

    def test_agent_and_tool_gates_and_compact_missing_row_behavior(self):
        from agent import tools

        selected = {spec.tool_description.lower() for spec in map(_spec, NAMES)}
        table = [row for row in tools.tool_gate_table() if row[0] in selected]
        self.assertEqual(len(table), 6)
        for name in NAMES:
            spec = _spec(name)
            keys = (tools._tool_status_key(spec.tool_description), tools._agent_status_key(name))
            for compact, states, expected in (
                (False, {}, True), (True, {}, False),
                (False, {keys[0]: "disabled"}, False),
                (False, {keys[1]: "disabled"}, False),
                (True, {keys[0]: "enabled", keys[1]: "enabled"}, True),
            ):
                with self.subTest(name=name, compact=compact, states=states), \
                        patch.object(tools, "tool_gate_table", return_value=table), \
                        patch.object(tools, "_compact_mode_active", return_value=compact), \
                        patch.object(tools.global_state, "get_state", side_effect=lambda key, default=None: states.get(key, default)), \
                        patch("agent.external_mcp_manager.get_external_mcp_tools", return_value=[]):
                    bound = {tool.name for tool in tools.get_mcp_tools()}
                    self.assertEqual(spec.tool_name in bound, expected)

    def test_exec_report_and_no_overwrite_ask_execs_policy(self):
        from agent.mcp_agent import _ASK_EXECS_REQUIRED_TOOLS, _MANAGEMENT_TOOLS, _resolve_exec_report_spec

        for name in NAMES:
            tool = _spec(name).tool_name
            self.assertEqual(_resolve_exec_report_spec(tool), (name.lower(), name))
            self.assertNotIn(tool, _MANAGEMENT_TOOLS)
            self.assertNotIn(tool, _ASK_EXECS_REQUIRED_TOOLS)
        self.assertEqual(_resolve_exec_report_spec("chat_agent_legacybufferkeys"),
                         ("legacybufferkeys", "LegacyBufferKeys"))
        self.assertNotIn("chat_agent_kyber_keygen", WRAPPED_CHAT_AGENT_BY_TOOL_NAME)

    def test_legacy_buffers_require_explicit_names_and_omit_values_from_preview(self):
        from agent import tools

        config = dict.fromkeys(("private_key", "public_key", "buffer", "cipher_text",
                                "encapsulation", "initialization_vector"), "BUFFER_SENTINEL")
        config["kyber_variant"] = "kyber-768"
        for key in ("legacybufferkeys", "kyber_cipher", "kyber_deciph"):
            spec = _spec(key)
            self.assertIn("LegacyBufferKeys", spec.purpose if key != "legacybufferkeys" else spec.display_name)
            for words in (spec.aliases, spec.security_hints):
                self.assertFalse(set(words) & {"encrypt", "decrypt", "kyber", "kyberkeygen"})
            preview = tools._render_pre_launch_script_preview(spec, config, "runtime", "run.log")
            self.assertIn("kyber-768", preview)
            self.assertNotIn("BUFFER_SENTINEL", preview)
            self.assertNotIn("private_key", preview)

    def test_each_wrapper_has_exactly_one_preview_classification(self):
        from agent import tools

        for name in NAMES:
            spec = _spec(name)
            writer = spec.template_dir in tools._PRE_LAUNCH_PREVIEW_BY_TEMPLATE
            reader = spec.template_dir in tools._PRE_LAUNCH_PREVIEW_OBSERVATIONAL_TEMPLATES
            self.assertNotEqual(writer, reader)
            config = {**_config(name), "private_key_ref": "PRIVATE_REFERENCE_SENTINEL",
                      "issuer_private_key_ref": "ISSUER_REFERENCE_SENTINEL"}
            preview = tools._render_pre_launch_script_preview(spec, config, "runtime", "run.log")
            if name == "KyberVerifSign":
                self.assertIsNone(preview)
            else:
                self.assertIn(name, preview)
                self.assertIn("NEW FILES", preview)
                self.assertNotIn("PRIVATE_REFERENCE_SENTINEL", preview)
                self.assertNotIn("ISSUER_REFERENCE_SENTINEL", preview)

    def test_active_single_slot_contract_and_catalog_output_fields(self):
        from agent.agents.flowcreator.flow_knowledge import load_catalog
        from agent.tools import _PROMOTE_SECTION_FIELDS_BY_TEMPLATE_DIR

        catalog = load_catalog()
        source_fields = get_parametrizer_source_fields()
        for name in NAMES:
            key = name.lower()
            contract = get_agent_contract(key)
            self.assertEqual(contract.output_field_by_slot, {0: "target_agents"})
            self.assertEqual(contract.input_field_by_slot, {0: "source_agents"})
            self.assertFalse(contract.no_input or contract.no_output or contract.never_starts_targets)
            self.assertEqual(tuple(source_fields[key]), FIELDS)
            self.assertEqual(tuple(catalog[key]["output_fields"]), FIELDS)
            self.assertEqual(tuple(_PROMOTE_SECTION_FIELDS_BY_TEMPLATE_DIR[key]), FIELDS)
            self.assertEqual(_config(name)["source_agents"], [])
            self.assertEqual(_config(name)["target_agents"], [])

    def test_existing_runtime_receives_the_current_native_backend(self):
        from agent.services.flow_knowledge import write_runtime_knowledge

        destination = _scratch(self) / "runtime"
        destination.mkdir()
        helper = destination / "pqc_backend.py"
        for name in NAMES:
            helper.write_text("stale runtime helper", encoding="utf-8")
            write_runtime_knowledge(destination, name.lower())
            self.assertEqual(helper.read_bytes(),
                             (AGENT_DIR / "agents" / name.lower() / "pqc_backend.py").read_bytes())

    def test_flow_export_preserves_protected_key_references_and_coordinates(self):
        for name, field in (("KyberDecryptor", "private_key_ref"), ("KyberSigner", "private_key_ref"),
                            ("KyberCertIssuer", "issuer_private_key_ref")):
            reference = r"C:\PQC\Private keys\my-key.private.p8.dpapi"
            config = {**_config(name), field: reference}
            snapshot = {"schemaVersion": 2, "nodes": [{"id": name.lower() + "-3", "text": name,
                        "left": 90, "top": 40, "configData": config}], "connections": [], "artifacts": []}
            self.assertEqual(redact_config_for_export(name, config)[field], reference)
            self.assertEqual(redact_flow_snapshot(snapshot), snapshot)


class PqcParametrizerTests(SimpleTestCase):
    def test_buffer_keys_read_paired_old_and_new_markers_only(self):
        parser = _load_standalone("parametrizer")
        fields = get_parametrizer_source_fields()
        self.assertEqual(fields["legacybufferkeys"], ["public_key", "private_key"])
        self.assertNotIn("kyber_keygen", fields)
        for name in ("Kyber-KeyGen-7", "kyber_keygen_7", "LegacyBufferKeys-7", "legacybufferkeys_7"):
            self.assertEqual(parser.get_source_base_name(name), "legacybufferkeys")
        self.assertEqual(parser.get_source_base_name("KyberKeyGen-7"), "kyberkeygen")
        for tag in ("LEGACYBUFFERKEYS", "KYBER_KEYGEN"):
            section = f"INI_SECTION_{tag}<<<\npublic_key: example\nprivate_key: dummy\n>>>END_SECTION_{tag}"
            parsed = parser.parse_unified_output(section, "legacybufferkeys")
            self.assertEqual(parsed[0]["public_key"], "example")
            self.assertEqual(parsed[0]["private_key"], "dummy")
            self.assertFalse(parser.parse_unified_output(section, "kyberkeygen"))
        mixed = section.replace("INI_SECTION_KYBER_KEYGEN", "INI_SECTION_LEGACYBUFFERKEYS")
        self.assertFalse(parser.parse_unified_output(mixed, "legacybufferkeys"))
        standard = section.replace("KYBER_KEYGEN", "KYBERKEYGEN")
        self.assertFalse(parser.parse_unified_output(standard, "legacybufferkeys"))

    def test_real_emission_parser_and_promoted_payload_cover_all_fields(self):
        from agent import tools

        parser = _load_standalone("parametrizer")
        for name, operation in zip(NAMES, OPERATIONS):
            with self.subTest(name=name):
                section = _run_shipped_main(self, name, operation)
                self.assertIn(name.lower(), parser.SECTION_AGENT_TYPES)
                parsed = parser.parse_unified_output(section, name.lower())
                self.assertEqual(len(parsed), 1)
                self.assertTrue(set(FIELDS).issubset(parsed[0]))
                self.assertEqual(parsed[0]["private_key_ref"], "C:/PQC/key.private.p8.dpapi")
                self.assertEqual(parsed[0]["success"], "true")
                first, offset = parser.parse_next_unified_output(section + "\ntrailing", name.lower())
                self.assertEqual(first, parsed[0])
                self.assertEqual(offset, len(section))
                payload = {"log_excerpt": section}
                tools._maybe_promote_section_fields_to_payload(payload, _spec(name))
                for field in FIELDS:
                    self.assertEqual(payload[field], parsed[0][field])

    def test_empty_optional_headers_are_preserved_by_real_parser(self):
        parser = _load_standalone("parametrizer")
        result = _outcome("encrypt")
        for field in ("public_key_path", "private_key_ref", "certificate_path", "certificate_serial"):
            result[field] = ""
        with patch(__name__ + "._outcome", return_value=result):
            section = _run_shipped_main(self, "KyberEncryptor", "encrypt")
        parsed = parser.parse_unified_output(section, "kyberencryptor")[0]
        for field in FIELDS:
            self.assertIn(field, parsed)
        self.assertEqual(parsed["private_key_ref"], "")
        self.assertEqual(parsed["certificate_serial"], "")

    def test_refused_operations_still_release_downstream_and_emit_result(self):
        for name, operation in zip(NAMES, OPERATIONS):
            with self.subTest(name=name):
                section = _run_shipped_main(self, name, operation, success=False)
                self.assertIn("status: refused", section)
                self.assertIn("success: false", section)

    def test_real_parser_maps_key_paths_and_typed_limit_to_encryptor(self):
        parser = _load_standalone("parametrizer")
        fields = parser.parse_unified_output(_run_shipped_main(self, "KyberKeyGen", "keygen"), "kyberkeygen")[0]
        config_path = _scratch(self) / "config.yaml"
        config_path.write_text(yaml.safe_dump(_config("KyberEncryptor")), encoding="utf-8")
        mappings = [
            {"source_field": "public_key_path", "target_param": "recipient_public_key_path", "target_marker": ""},
            {"source_field": "bytes_processed", "target_param": "max_input_bytes", "target_marker": ""},
        ]
        with patch.object(parser, "get_target_config_path", return_value=str(config_path)):
            self.assertTrue(parser.apply_mappings_to_config("kyberencryptor_4", mappings, fields))
        mapped = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        self.assertEqual(mapped["recipient_public_key_path"], "C:/PQC/key.public.pem")
        self.assertEqual(mapped["max_input_bytes"], 12)
        self.assertIsInstance(mapped["max_input_bytes"], int)

    def test_bad_mapping_leaves_target_config_unchanged(self):
        parser = _load_standalone("parametrizer")
        config_path = _scratch(self) / "config.yaml"
        original = yaml.safe_dump(_config("KyberEncryptor"))
        config_path.write_text(original, encoding="utf-8")
        mapping = [{"source_field": "limit", "target_param": "max_input_bytes", "target_marker": ""}]
        with patch.object(parser, "get_target_config_path", return_value=str(config_path)):
            self.assertFalse(parser.apply_mappings_to_config("kyberencryptor_4", mapping, {"limit": "not-a-number"}))
        self.assertEqual(config_path.read_text(encoding="utf-8"), original)


@override_settings(ALLOWED_HOSTS=["testserver"])
class PqcConnectionTests(SimpleTestCase):
    def setUp(self):
        self.scratch = _scratch(self)
        self.pool = self.scratch / "session-one"
        self.pool.mkdir()
        self.factory = RequestFactory()

    def _write(self, name, cardinal=7, config=None):
        path = self.pool / (name.lower() + "_" + str(cardinal)) / "config.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump(config if config is not None else _config(name)), encoding="utf-8")
        return path

    def _request(self, name, data=None, method="post", csrf=True, session="session-one", agent_id=None):
        url = reverse("update_" + name.lower() + "_connection", args=[agent_id or name.lower() + "-7"])
        if method == "get":
            request = self.factory.get(url, HTTP_X_AGENT_SESSION_ID=session)
        else:
            request = self.factory.post(url, data=json.dumps({} if data is None else data),
                                        content_type="application/json", HTTP_X_AGENT_SESSION_ID=session)
        request.user = SimpleNamespace(is_authenticated=True)
        request._dont_enforce_csrf_checks = csrf
        return request, resolve(url)

    def _invoke(self, name, data, **kwargs):
        from agent import views

        request, match = self._request(name, data, **kwargs)
        with patch.object(views, "_find_path", return_value=str(self.scratch)), \
                patch.object(views, "protect_pool") as protect:
            response = match.func(request, **match.kwargs)
        return response, protect

    def test_six_standard_and_legacy_endpoints_add_remove_both_directions_idempotently(self):
        for name in (*NAMES, "LegacyBufferKeys"):
            config = {**_config(name), "private_key_ref": "C:/PQC/a.private.p8.dpapi"}
            path = self._write(name, config=config)
            for direction, field in (("source", "source_agents"), ("target", "target_agents")):
                for action, expected in (("add", ["parametrizer_27"]), ("add", ["parametrizer_27"]),
                                         ("remove", []), ("remove", [])):
                    response, protect = self._invoke(name, {"target_agent": "parametrizer-27", "action": action, "type": direction})
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(json.loads(response.content)["connections"], expected)
                    result = yaml.safe_load(path.read_text(encoding="utf-8"))
                    self.assertEqual(result[field], expected)
                    self.assertEqual(result["private_key_ref"], config["private_key_ref"])
                    self.assertEqual(Path(protect.call_args.args[1]), self.pool)

    def test_native_routes_require_authentication_post_and_csrf(self):
        from agent import views

        for name in (*NAMES, "LegacyBufferKeys"):
            self._write(name)
            request, match = self._request(name, {"target_agent": "ender-1"})
            request.user = AnonymousUser()
            with patch.object(views, "get_pool_path") as pool:
                self.assertEqual(match.func(request, **match.kwargs).status_code, 302)
                pool.assert_not_called()
            request, match = self._request(name, method="get")
            self.assertEqual(match.func(request, **match.kwargs).status_code, 405)
            request, match = self._request(name, {"target_agent": "ender-1"}, csrf=False)
            with patch.object(views, "get_pool_path") as pool:
                self.assertEqual(match.func(request, **match.kwargs).status_code, 403)
                pool.assert_not_called()

    def test_validation_refuses_bad_names_directions_and_shapes_without_writing(self):
        path = self._write("KyberSigner")
        original = path.read_bytes()
        for body in ([], {"target_agent": 4}, {"target_agent": "../ender-1"}, {"target_agent": "ender"},
                     {"target_agent": "ender-1", "action": "replace"},
                     {"target_agent": "ender-1", "type": "private_key_ref"}):
            response, _ = self._invoke("KyberSigner", body)
            self.assertEqual(response.status_code, 400)
            self.assertEqual(path.read_bytes(), original)
        response, _ = self._invoke("KyberSigner", {"target_agent": "ender-1"}, agent_id="kyberdecryptor-7")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(path.read_bytes(), original)

    def test_missing_or_malformed_config_is_not_replaced(self):
        response, _ = self._invoke("KyberSigner", {"target_agent": "ender-1"})
        self.assertEqual(response.status_code, 404)
        path = self._write("KyberSigner")
        for text in ("[unterminated", "- not a mapping\n", "target_agents: not-a-list\n"):
            path.write_text(text, encoding="utf-8")
            response, _ = self._invoke("KyberSigner", {"target_agent": "ender-1"})
            self.assertEqual(response.status_code, 400)
            self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_session_header_cannot_escape_or_mutate_another_pool(self):
        path = self._write("KyberSigner")
        original = path.read_bytes()
        response, _ = self._invoke("KyberSigner", {"target_agent": "ender-1"}, session="session-two")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(path.read_bytes(), original)
        for session in ("../session-one", r"..\session-one", "_chat_runs_", "C:"):
            with self.assertRaises(PermissionDenied):
                self._invoke("KyberSigner", {"target_agent": "ender-1"}, session=session)
        self.assertEqual(path.read_bytes(), original)

    def test_realpath_containment_rejects_redirected_config(self):
        from agent import views

        path = self._write("KyberSigner")
        original = path.read_bytes()
        request, _ = self._request("KyberSigner", {"target_agent": "ender-1"})
        with patch.object(views, "get_pool_path", return_value=str(self.pool)), \
                patch.object(views.os.path, "realpath", side_effect=[str(self.pool), str(self.scratch / "outside.yaml")]):
            response = views._update_pqc_connection(request, "kybersigner-7", "kybersigner")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(path.read_bytes(), original)


class PqcMigrationTests(TestCase):
    def setUp(self):
        self.migration = _pqc_migration()

    def test_seed_is_idempotent_and_preserves_existing_rows(self):
        from agent.models import Agent, CompactState, Prompt, Tool

        self.migration.unseed(apps, None)
        CompactState.objects.update_or_create(pk=1, defaults={"active": False})
        before = {row.pk: (row.promptName, row.promptContent) for row in Prompt.objects.all()}
        previous_max = max(before, default=0)
        self.migration.seed(apps, None)
        first = list(Prompt.objects.order_by("idPrompt").values_list("idPrompt", "promptContent"))
        self.migration.seed(apps, None)
        self.assertEqual(first, list(Prompt.objects.order_by("idPrompt").values_list("idPrompt", "promptContent")))
        for name in NAMES:
            self.assertEqual(Agent.objects.get(agentDescription=name).agentContent, "true")
            self.assertEqual(Tool.objects.get(toolDescription="Chat-Agent-" + name).toolContent, "true")
        for rank, content in self.migration.PROMPTS:
            prompt = Prompt.objects.get(promptContent=content)
            self.assertGreater(prompt.pk, previous_max)
            self.assertEqual((prompt.category, prompt.sort_rank), ("security_recon", rank))
        for pk, value in before.items():
            row = Prompt.objects.get(pk=pk)
            self.assertEqual((row.promptName, row.promptContent), value)
        self.migration.unseed(apps, None)
        self.assertFalse(Agent.objects.filter(agentDescription__in=NAMES).exists())
        self.assertEqual({row.pk: (row.promptName, row.promptContent) for row in Prompt.objects.all()}, before)

    def test_compact_seed_stays_off_and_does_not_reset_existing_preferences(self):
        from agent.models import Agent, CompactState, Tool

        self.migration.unseed(apps, None)
        CompactState.objects.update_or_create(pk=1, defaults={"active": True})
        self.migration.seed(apps, None)
        for name in NAMES:
            self.assertEqual(Agent.objects.get(agentDescription=name).agentContent, "false")
            self.assertEqual(Tool.objects.get(toolDescription="Chat-Agent-" + name).toolContent, "false")
        Agent.objects.filter(agentDescription=NAMES[0]).update(agentContent="true")
        Tool.objects.filter(toolDescription="Chat-Agent-" + NAMES[0]).update(toolContent="true")
        self.migration.seed(apps, None)
        self.assertEqual(Agent.objects.get(agentDescription=NAMES[0]).agentContent, "true")
        self.assertEqual(Tool.objects.get(toolDescription="Chat-Agent-" + NAMES[0]).toolContent, "true")
