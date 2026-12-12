# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""One-Shot components for the shipped catalog, with no model or network calls.

Read the migrated catalog in Django's test database. Exercise real local tools
and handlers. The search plans are supplied explicitly, so these tests do not
certify how a model selects tools, plans a search or writes the final answer.
"""
import asyncio
from contextlib import redirect_stdout
from datetime import datetime
from io import StringIO
import json
import os
from pathlib import Path
import re
import runpy
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import TestCase

from agent import path_guard
from agent.models import Prompt


AGENT = Path(path_guard.__file__).resolve().parent
ROOT = AGENT.parent.parent


class CatalogLocalComponentTests(TestCase):
    def card(self, number):
        return Prompt.objects.get(idPrompt=number, hidden=False).promptContent

    def test_06_local_clock(self):
        from agent.tools import get_current_time

        self.assertRegex(self.card(6), r"(?i)\b(?:current time|qué hora es)\b")
        start = datetime.now()
        actual = datetime.fromisoformat(get_current_time.invoke({}))
        self.assertLessEqual(start, actual)
        self.assertLessEqual(actual, datetime.now())

    def test_07_system_metrics(self):
        from agent.chain_system_lcel import SystemRAGChain
        from agent.mcp_system_server import MCPSystemHandler

        question = self.card(7)
        self.assertIn("cpu", question.lower())
        # The explicit CPU query must match before a sidecar or model is needed.
        chain = SystemRAGChain.__new__(SystemRAGChain)
        self.assertTrue(asyncio.run(chain.should_fetch_system_context(question)))
        handler = MCPSystemHandler()
        # Never let the handler's static example values count as a live sample.
        handler.resources = dict.fromkeys(("cpu_usage", "memory_usage", "disk_space"), -1.0)
        sample = asyncio.run(handler.grab_resources())
        for key in ("cpu_usage", "memory_usage"):
            self.assertGreaterEqual(sample[key], 0)
            self.assertLessEqual(sample[key], 100)
            self.assertTrue(handler._format_value_with_units(key, sample[key]).endswith("%"))
        self.assertGreaterEqual(sample["disk_space"], 0)
        self.assertTrue(handler._format_value_with_units("disk_space", sample["disk_space"]).endswith(" GB"))

    def test_09_file_by_name(self):
        question, count = re.subn(r"\[\[.*?\]\]", "prueba ñ.txt", self.card(9))
        self.assertEqual(count, 1)
        self._search(question, "prueba ñ.txt", ["prueba ñ.txt"])

    def test_10_default_extension(self):
        question, count = re.subn(r"\[\[.*?\]\]", "", self.card(10))
        self.assertEqual(count, 1)
        self.assertIn("*.py", question)
        self._search(question, "*.py", ["a.py", "sub/b.PY"])

    def _search(self, question, pattern, matches):
        from agent.chain_files_search_lcel import FileSearchRAGChain

        self.assertRegex(question, r"(?i)\b(?:allowed locations|ubicaciones permitidas)\b")
        temp_root = ROOT / "Temp"
        self.assertEqual(temp_root.resolve(), temp_root)
        temp_root.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=temp_root, prefix="catalog-search-") as folder:
            root = Path(folder)
            allowed = root / "allowed"
            (allowed / "sub").mkdir(parents=True)
            for name in ("prueba ñ.txt", "a.py", "sub/b.PY", ".hidden.py", "ignored.log"):
                (allowed / name).touch()
            for name in ("prueba ñ.txt", "outside.py"):
                (root / name).touch()
            config = {"allowed_paths": [str(allowed)]}
            cfg = root / "config.json"
            cfg.write_text(json.dumps(config), encoding="utf-8-sig")
            # This server resolves its settings on import. Load a private copy
            # against the fixture config without starting a listener or leaving
            # test-specific allowed roots in the imported server module.
            with patch.dict(os.environ, {"CONFIG_PATH": str(cfg)}), \
                    patch.object(sys, "path", [str(AGENT), *sys.path]):
                server = runpy.run_path(str(AGENT / "mcp_files_search_server.py"))
            self.assertEqual(server["ALLOWED_PATHS"], {str(allowed): str(allowed)})
            service = server["FileSearcherServicer"]()
            calls = []

            async def local_search(file_pattern, base_key, hidden):
                calls.append((file_pattern, base_key, hidden))
                request = server["filesearch_pb2"].SearchRequest(
                    file_pattern=file_pattern, include_hidden=hidden)
                reply = service.SearchFiles(request, None)
                self.assertFalse(reply.error_message)
                return list(reply.found_files)

            plan = {"action": "search", "search": {"file_pattern": pattern},
                    "__question": question, "__multi_turn_enabled": False}
            chain = FileSearchRAGChain.__new__(FileSearchRAGChain)
            chain.async_call_grpc_server = local_search
            with patch.object(path_guard, "_ALLOWED_DIRS", path_guard._build_allowed_dirs(config)):
                self.assertFalse(path_guard.is_path_allowed(str(root / "outside.py")))
                answer = asyncio.run(chain.fetch_files_context(plan))
            self.assertEqual(calls, [(pattern, None, False)])
            listed = [Path(line[2:]) for line in answer.splitlines() if line.startswith("- ")]
            self.assertCountEqual(listed, [allowed / name for name in matches])

    def test_14_one_cat_art_cycle(self):
        import cat_art

        self.assertIn("cat_art.py", self.card(14))
        self.assertEqual(Path(cat_art.__file__).resolve(), AGENT.parent / "cat_art.py")
        self.assertGreater(len(cat_art.FRAMES), 1)
        output = StringIO()
        # Exercise one complete cycle. Never clear the visible test transcript
        # and never enter the script's continuous standalone playback mode.
        with patch.object(cat_art, "clear_screen") as clear, redirect_stdout(output):
            cat_art.animate(cat_art.FRAMES, delay=0, repeat=False)
        self.assertEqual(clear.call_count, len(cat_art.FRAMES))
        self.assertEqual(output.getvalue(), "".join(frame + "\n" for frame in cat_art.FRAMES))

    def test_in_process_skill_examples_return_plans_with_registered_tools(self):
        from functools import partial

        from agent.acpx import tools as acpx
        from agent.skills import harness, registry
        from agent.tools import get_mcp_tools

        names = {tool.name for tool in get_mcp_tools(ignore_gates=True)}
        skills = registry.SkillRegistry(roots=[AGENT / "skills_pkg"])
        skills.reload()
        temp = ROOT / "Temp"
        temp.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=temp) as folder, (
            patch.object(registry, "skill_registry", skills)
        ), patch.object(acpx, "_disabled_skill_names", return_value=set()), patch.object(
            harness, "SkillAuditLog", partial(harness.SkillAuditLog, base_dir=Path(folder))
        ):
            listing = json.loads(acpx.list_skills.invoke({}))
            self.assertTrue(listing["ok"])
            for number in (33, 34, 35, 103):
                text = self.card(number)
                examples = re.findall(r"skill_name='([\w-]+)',\s*args_json='([^']+)'", text)
                if number == 33:
                    self.assertIn("skill_name='flow-making'", text)
                    payload, _ = json.JSONDecoder().raw_decode(text[text.index('{"objective"'):])
                    payload["out_path"] = str(Path(folder) / payload["flow_name"])
                    examples = [("flow-making", json.dumps(payload))]
                self.assertTrue(examples, number)
                if number == 103:
                    self.assertEqual([name for name, _ in examples], ["summarize", "acp-router"])
                for name, args in examples:
                    with self.subTest(card=number, skill=name):
                        self.assertEqual(skills.get(name).runtime, "in-process")
                        result = json.loads(acpx.invoke_skill.invoke({"skill_name": name, "args_json": args}))
                        self.assertEqual(result.get("status"), "planned", result.get("reason"))
                        self.assertFalse(result["completed"])
                        self.assertEqual(result["output"], {})
                        required = set(result["plan"]["requires_tools"])
                        self.assertFalse(required - names)
                        if name == "summarize":
                            self.assertIn("chat_agent_summarize_text", required)
                        self.assertTrue(result["audit_id"])
            self.assertFalse(list(Path(folder).rglob("*.flw")))
