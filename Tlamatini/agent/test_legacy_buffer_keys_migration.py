# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""Exercise the buffer generator rename against the isolated Django test DB."""
from importlib import import_module
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from django.apps import apps
from django.db import connection
from django.test import SimpleTestCase, TestCase

from agent.agent_manifest import iter_complete_agents
from agent.apps import _canonical_agent_display_name, _preserve_buffer_key_choice
from agent.models import Agent, Prompt, Tool


AGENT_DIR = Path(__file__).resolve().parent


class LegacyBufferKeysMigrationTests(TestCase):
    def setUp(self):
        migrations = AGENT_DIR / "migrations"
        path, = migrations.glob("*_legacy_buffer_keys.py")
        previous, = migrations.glob("*_post_quantum_agents.py")
        self.migration = import_module("agent.migrations." + path.stem)
        self.assertEqual(self.migration.Migration.dependencies, [("agent", previous.stem)])
        self.editor = SimpleNamespace(connection=connection)

    def test_reversible_rename_keeps_ids_flags_and_user_text(self):
        original = Agent.objects.get(agentDescription="LegacyBufferKeys")
        wrapper = Tool.objects.get(toolDescription="Chat-Agent-LegacyBufferKeys")
        original.agentContent = wrapper.toolContent = "false"
        original.save()
        wrapper.save()
        names = original.agentName, wrapper.toolName
        prompt = Prompt.objects.create(
            idPrompt=1 + Prompt.objects.order_by("-idPrompt").first().pk,
            promptName="Kyber-KeyGen", promptContent="kyber_keygen / chat_agent_kyber_keygen",
        )
        modern = Agent.objects.get(agentDescription="KyberKeyGen")
        tool = Tool.objects.get(toolDescription="Chat-Agent-KyberKeyGen")
        for operation, agent_label, tool_label in (
            (self.migration.backwards, "Kyber-KeyGen", "Chat-Agent-Kyber-Keygen"),
            (self.migration.forwards, "LegacyBufferKeys", "Chat-Agent-LegacyBufferKeys"),
        ):
            for _ in range(2):
                operation(apps, self.editor)
                agent = Agent.objects.get(agentDescription=agent_label)
                wrapper_row = Tool.objects.get(toolDescription=tool_label)
                self.assertEqual((agent.pk, wrapper_row.pk), (original.pk, wrapper.pk))
                self.assertEqual((agent.agentName, wrapper_row.toolName), names)
                self.assertEqual((agent.agentContent, wrapper_row.toolContent), ("false", "false"))
                self.assertEqual(Agent.objects.get(agentDescription="KyberKeyGen").pk, modern.pk)
                self.assertEqual(Tool.objects.get(toolDescription="Chat-Agent-KyberKeyGen").pk, tool.pk)
                prompt.refresh_from_db()
                self.assertEqual(prompt.promptName, "Kyber-KeyGen")
                self.assertEqual(prompt.promptContent, "kyber_keygen / chat_agent_kyber_keygen")

    def test_previously_humanized_label(self):
        row = Agent.objects.get(agentDescription="LegacyBufferKeys")
        row.agentDescription = "Kyber Keygen"
        row.save()
        self.migration.forwards(apps, self.editor)
        row.refresh_from_db()
        self.assertEqual(row.agentDescription, "LegacyBufferKeys")


class LegacyBufferKeysStartupTests(SimpleTestCase):
    def test_startup_preserves_old_choice_without_merging_the_new_generator(self):
        self.assertEqual(_canonical_agent_display_name("legacybufferkeys", ""), "LegacyBufferKeys")
        for alias in ("kyber-keygen", "kyber keygen", "kyber_keygen"):
            flags = {alias: "false", "kyberkeygen": "true"}
            _preserve_buffer_key_choice(flags)
            self.assertEqual(flags["legacybufferkeys"], "false")
            self.assertEqual(flags["kyberkeygen"], "true")
            flags["legacybufferkeys"] = "true"
            _preserve_buffer_key_choice(flags)
            self.assertEqual(flags["legacybufferkeys"], "true")
        flags = {"kyberkeygen": "false"}
        _preserve_buffer_key_choice(flags)
        self.assertNotIn("legacybufferkeys", flags)

    def test_overlay_upgrade_publishes_only_complete_replacement(self):
        scratch = AGENT_DIR.parents[1] / "Temp"
        scratch.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=scratch) as folder:
            root = Path(folder)
            for name in ("kyber_keygen", "kyberkeygen", "legacybufferkeys"):
                template = root / name
                template.mkdir()
                (template / (name + ".py")).touch()
                if name != "legacybufferkeys":
                    (template / "config.yaml").touch()
            self.assertEqual([row[0] for row in iter_complete_agents(folder)],
                             ["kyber_keygen", "kyberkeygen"])
            (root / "legacybufferkeys" / "config.yaml").touch()
            self.assertEqual([row[0] for row in iter_complete_agents(folder)],
                             ["kyberkeygen", "legacybufferkeys"])
            self.assertTrue((root / "kyber_keygen" / "config.yaml").is_file())

    def test_flowcreator_describes_the_legacy_stream(self):
        guide = AGENT_DIR / 'agents' / 'flowcreator' / 'agentic_skill.md'
        sections = guide.read_text(encoding='utf-8').split('\n### ')
        for name in ('Kyber-Cipher', 'Kyber-DeCipher'):
            section, = [s for s in sections if s.splitlines()[0].endswith('. ' + name)]
            self.assertNotIn('AES', section)
            if name == 'Kyber-Cipher':
                self.assertIn('SHAKE-256', section)
                self.assertIn('XOR', section)

    def test_existing_buffer_vector_and_partial_last_block(self):
        # The legacy scripts configure process-wide logging on import. Keep their
        # logs and subprocess defaults out of Django, and use only fixed test data.
        scratch = AGENT_DIR.parents[1] / 'Temp'
        scratch.mkdir(exist_ok=True)
        probe = """
import runpy
import sys
from unittest.mock import patch

encrypt = runpy.run_path(sys.argv[1])['_legacy_buffer_encrypt']
decrypt = runpy.run_path(sys.argv[2])['_legacy_buffer_decrypt']
key, iv, message = bytes(range(32)), bytes(range(16)), bytes(range(35))
with patch('secrets.token_bytes', return_value=iv):
    returned_iv, encoded = encrypt(key, message)
print(returned_iv.hex(), encoded.hex(), decrypt(key, iv, encoded).hex())
"""
        scripts = [AGENT_DIR / 'agents' / name / (name + '.py')
                   for name in ('kyber_cipher', 'kyber_decipher')]
        with TemporaryDirectory(dir=scratch) as folder:
            result = subprocess.run([sys.executable, '-I', '-c', probe, *scripts],
                                    cwd=folder, check=True, stdout=subprocess.PIPE,
                                    text=True, timeout=30)
        self.assertEqual(result.stdout.strip().split(), [
            bytes(range(16)).hex(),
            'd60a0b5e10c0b6115dbb1e299b6dbc2e7ffc93cdb6c0d5f956aeac20a2a57a8b550984',
            bytes(range(35)).hex(),
        ])
