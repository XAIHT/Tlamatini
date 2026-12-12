# Tlamatini Author Banner — Angela López Mendoza · @angelahack1
"""Permanent contracts for PQC discovery, flow instructions and runtime carriage.

Run this suite in the same verified visible console as the real crypto and
headed ACP checks. Reading metadata never executes the build script.
"""
from __future__ import annotations

import ast
import asyncio
from fnmatch import fnmatchcase
import importlib.util
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[2]
NAMES = ("KyberKeyGen", "KyberEncryptor", "KyberDecryptor", "KyberSigner",
         "KyberVerifSign", "KyberCertIssuer")


class PqcDocumentationContracts(unittest.TestCase):
    def test_root_stdio_discovers_each_template_with_its_real_parameter_types(self):
        # Ask the real server for tool schemas without starting a transport,
        # executing an agent, or serializing other agents' defaults.
        spec = importlib.util.spec_from_file_location("pqc_stdio", ROOT / "tlamatini_mcp_server.py")
        server = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server)
        listed = asyncio.run(server.list_tools())
        tools = {item.name: item for item in listed}
        self.assertEqual(len(tools), len(listed))
        self.assertIn("legacybufferkeys", tools)
        self.assertNotIn("kyber_keygen", tools)
        self.assertIn("kyber_variant", tools["legacybufferkeys"].inputSchema["properties"])
        self.assertNotIn("kyber_variant", tools["kyberkeygen"].inputSchema["properties"])
        types = {str: "string", int: "integer", list: "array"}
        for name in NAMES:
            key = name.lower()
            with self.subTest(agent=name):
                folder = ROOT / "Tlamatini/agent/agents" / key
                config = yaml.safe_load((folder / "config.yaml").read_text(encoding="utf-8"))
                self.assertEqual(Path(server._AGENTS[key]["dir"]), folder)
                self.assertNotIn(key, server.MANAGEMENT_TOOLS)
                self.assertNotIn("chat_agent_" + key, tools)
                exposed = tools[key].inputSchema["properties"]
                expected = set(config) - {"source_agents", "target_agents"}
                self.assertEqual(set(exposed), expected | {"config", "wait", "timeout_seconds"})
                for field in expected:
                    self.assertEqual(exposed[field]["type"], types[type(config[field])], field)

    def test_creation_skills_resolve_the_canonical_guides_and_current_migration(self):
        with patch.object(sys, "path", [str(ROOT / "Tlamatini"), *sys.path]):
            from agent.skills.frontmatter import parse_skill_md
            from agent.skills.validation import validate_skill_file

        agent = ROOT / "Tlamatini/agent"
        migration, = (agent / "migrations").glob("*_post_quantum_agents.py")
        relative = migration.relative_to(ROOT).as_posix()
        for folder, guide in (
            ("create_new_agent", "Tlamatini/.agents/workflows/create_new_agent.md"),
            ("create_new_mcp", "Tlamatini/.mcps/create_new_mcp.md"),
        ):
            with self.subTest(skill=folder):
                package = agent / "skills_pkg" / folder / "SKILL.md"
                check = validate_skill_file(package)
                self.assertTrue(check.ok, [str(error) for error in check.errors])
                metadata, body = parse_skill_md(package.read_text(encoding="utf-8"))
                self.assertEqual(metadata.name, folder.replace("_", "-"))
                self.assertIn(guide, body)
                self.assertTrue(any(fnmatchcase(relative, rule) for rule in metadata.triggers_file_globs))
                canonical = (ROOT / guide).read_text(encoding="utf-8")
                for name in NAMES:
                    self.assertIn(name, body)
                    if folder == "create_new_mcp":
                        wrapper = "chat_agent_" + name.lower()
                        self.assertIn(wrapper, body)
                        self.assertIn(wrapper, canonical)
                if folder == "create_new_agent":
                    self.assertIn(migration.name, canonical)
                    for sweep in ("sweep_self_modify.py", "sweep_self_update.py"):
                        self.assertIn(sweep, body)
                        self.assertIn(sweep, canonical)

    def test_each_wrapper_has_its_own_ranked_multiturn_catalog_prompt(self):
        migration, = (ROOT / "Tlamatini/agent/migrations").glob("*_post_quantum_agents.py")
        tree = ast.parse(migration.read_text(encoding="utf-8-sig"))
        prompts = next(ast.literal_eval(node.value) for node in tree.body
                       if isinstance(node, ast.Assign) and any(
                           isinstance(target, ast.Name) and target.id == "PROMPTS"
                           for target in node.targets))
        self.assertEqual(len({rank for rank, _ in prompts}), len(prompts))
        wrappers = set()
        for rank, prompt in prompts:
            self.assertGreater(rank, 10)
            self.assertIn("Multi-Turn", prompt)
            self.assertIn("Exec report", prompt)
            references = set(re.findall(r"\bchat_agent_kyber[a-z_]+\b", prompt))
            self.assertEqual(len(references), 1)
            wrappers.update(references)
        self.assertEqual(wrappers, {"chat_agent_" + name.lower() for name in NAMES})

    def test_every_template_setting_is_documented_for_flowcreator(self):
        skill = (ROOT / "Tlamatini/agent/agents/flowcreator/agentic_skill.md").read_text(encoding="utf-8")
        for name in NAMES:
            with self.subTest(agent=name):
                template = ROOT / "Tlamatini/agent/agents" / name.lower() / "config.yaml"
                config = yaml.safe_load(template.read_text(encoding="utf-8"))
                matches = re.findall(r"^### \d+\. " + re.escape(name) + r"\s*\n(.*?)(?=\n### |\n## )",
                                     skill, re.S | re.M)
                self.assertEqual(len(matches), 1, "One unambiguous FlowCreator entry is required")
                for field in config:
                    self.assertIn("`" + field + "`", matches[0])
                self.assertIn("`" + name.lower() + "_<n>`", matches[0])
                self.assertIn("**Starts other agents**: YES", matches[0])

    def test_exact_tooltip_rows_exist_without_merging_legacy_names(self):
        text = (ROOT / "agents_descriptions.md").read_text(encoding="utf-8")
        for name in (*NAMES, "LegacyBufferKeys"):
            rows = re.findall(r"^\| \*\*" + re.escape(name) + r"\*\* \| (.*?) \|$", text, re.M)
            self.assertEqual(len(rows), 1, name)
            self.assertGreater(len(rows[0]), 30)
        self.assertIn("ML-KEM-1024", text)
        self.assertIn("ML-DSA-87", text)

    def test_carried_python_checks_import_actual_pqc_capabilities(self):
        tree = ast.parse((ROOT / "build.py").read_text(encoding="utf-8-sig"))
        imports = next(ast.literal_eval(node.value) for node in tree.body
                       if isinstance(node, ast.Assign) and any(
                           isinstance(target, ast.Name) and target.id == "_AGENT_RUNTIME_IMPORTS"
                           for target in node.targets))
        for module in ("cryptography.hazmat.primitives.asymmetric.mlkem",
                       "cryptography.hazmat.primitives.asymmetric.mldsa",
                       "cryptography.x509", "asn1crypto.cms", "win32crypt"):
            self.assertIn(module, imports)

    def test_source_snapshot_guarantees_pqc_implementation_and_checks(self):
        tree = ast.parse((ROOT / "copy_source_assets.py").read_text(encoding="utf-8-sig"))
        required = next(ast.literal_eval(node.value) for node in tree.body
                        if isinstance(node, ast.Assign) and any(
                            isinstance(target, ast.Name) and target.id == "REQUIRED_SNAPSHOT_FILES"
                            for target in node.targets))
        paths = ["docs/post-quantum-agents.md", "scripts/pqc_agents_visible.py",
                 "scripts/pqc_chat_visible.py",
                 "scripts/run_pqc_regressions.py", "scripts/sync_pqc_backend.py"]
        for name in NAMES:
            base = "Tlamatini/agent/agents/" + name.lower() + "/"
            paths.extend((base + name.lower() + ".py", base + "config.yaml",
                          base + "pqc_backend.py"))
        for path in paths:
            with self.subTest(path=path):
                self.assertIn(path, required)
                self.assertTrue((ROOT / path).is_file(), path)

    def test_both_persistent_chat_banks_select_every_new_agent(self):
        for mirror in (".claude", ".gemini"):
            harness = ROOT / mirror / "skills/tlamatini-daily-chat-test/harness"
            tree = ast.parse((harness / "wrapped_questions.py").read_text(encoding="utf-8-sig"))
            bank = next(node.value for node in tree.body if isinstance(node, ast.Assign)
                        and any(isinstance(target, ast.Name) and target.id == "WRAPPED"
                                for target in node.targets))
            entries = {ast.literal_eval(item.elts[0]): item for item in bank.elts
                       if isinstance(item, ast.Tuple)}
            for name in NAMES:
                self.assertIn(name.lower(), entries)
                entry = entries[name.lower()]
                self.assertEqual(ast.literal_eval(entry.elts[1]), name)
                prompt = ast.literal_eval(entry.elts[2])
                self.assertIn("chat_agent_" + name.lower(), prompt)
                self.assertIn("unique", prompt.lower())

    def test_visible_harness_cannot_enable_headless_or_mock_transport(self):
        for filename in ("pqc_agents_visible.py", "pqc_chat_visible.py"):
            with self.subTest(harness=filename):
                tree = ast.parse((ROOT / "scripts" / filename).read_text(encoding="utf-8"))
                launches = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                            and isinstance(node.func, ast.Attribute)
                            and node.func.attr == "launch_persistent_context"]
                self.assertEqual(len(launches), 1)
                headless = next(kw.value for kw in launches[0].keywords if kw.arg == "headless")
                self.assertIs(ast.literal_eval(headless), False)
                self.assertFalse(any(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                                     and node.func.attr in {"route", "route_web_socket", "fulfill"}
                                     for node in ast.walk(tree)))


if __name__ == "__main__":
    unittest.main()
