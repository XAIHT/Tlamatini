# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""Keep ``agent/Tlamatini.md`` (the injected ``{self_knowledge}`` system-prompt
payload) from drifting behind source.

``rag/config.py`` injects ``Tlamatini.md`` into her SYSTEM PROMPT -- it is what she
answers from when a user asks what she is. A stale count there is not a typo: it
makes her state a falsehood about herself, confidently, with nothing for the user to
check it against, inside every ``--self-modify`` build.

Counts come from the checkout so each added agent, wrapped launcher or skill
requires the corresponding self-knowledge update.
It also checks the Multi-Turn tool breakdown ADDS UP, which is how an inconsistent
edit is caught.
"""
import ast
import os
import re
import runpy
import unittest
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent          # <repo>/Tlamatini/agent
AGENTS_DIR = AGENT_DIR / "agents"
REGISTRY = AGENT_DIR / "chat_agent_registry.py"
SKILLS_PKG = AGENT_DIR / "skills_pkg"
SELF_KNOWLEDGE = AGENT_DIR / "Tlamatini.md"

# Multi-Turn tool surface = these fixed classes + the wrapped launchers.
CORE_TOOLS = 21  # Includes the Interactor module tool.
ACPX_SKILL_TOOLS = 12
EXTERNAL_MCP_SUPERVISORS = 10


def derive_agent_count() -> int:
    return sum(
        1 for d in os.listdir(AGENTS_DIR)
        if (AGENTS_DIR / d / f"{d}.py").is_file()
        and (AGENTS_DIR / d / "config.yaml").is_file()
    )


def derive_wrapped_count() -> int:
    return len(re.findall(r"ChatWrappedAgentSpec\(", REGISTRY.read_text(encoding="utf-8")))


def derive_skill_count() -> int:
    return sum(
        1 for d in os.listdir(SKILLS_PKG)
        if (SKILLS_PKG / d / "SKILL.md").is_file()
    )


class SelfKnowledgeCountsMatchSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = SELF_KNOWLEDGE.read_text(encoding="utf-8", errors="replace")
        cls.agents = derive_agent_count()
        cls.wrapped = derive_wrapped_count()
        cls.skills = derive_skill_count()

    def test_agent_count_is_correct_everywhere(self):
        self.assertIn(f"{self.agents} workflow agents", self.text,
                      f"Tlamatini.md must say '{self.agents} workflow agents'")
        self.assertIn(f"({self.agents} of them)", self.text,
                      f"the anatomy line must say '({self.agents} of them)'")
        # Catch the exact off-by-one drift this guard was written for.
        self.assertNotIn(f"({self.agents - 1} of them)", self.text)
        acp, = (row for row in self.text.splitlines() if row.startswith("| `/agent/agentic_control_panel/`"))
        self.assertEqual(re.findall(r"\b(\d+) (?:agents|agentes)\b", acp), [str(self.agents)])

    def test_pqc_agent_to_chat_tool_mapping_and_update_instructions(self):
        migration, = (AGENT_DIR / "migrations").glob("*_post_quantum_agents.py")
        rename, = (AGENT_DIR / "migrations").glob("*_legacy_buffer_keys.py")
        tree = ast.parse(migration.read_text(encoding="utf-8-sig"))
        names = next(ast.literal_eval(node.value) for node in tree.body
                     if isinstance(node, ast.Assign) and any(
                         isinstance(t, ast.Name) and t.id == "AGENTS" for t in node.targets))
        self.assertTrue(names)
        rows = re.findall(r"^\| \*\*(Kyber\w+)\*\* · `(chat_agent_\w+)` \|", self.text, re.M)
        self.assertCountEqual(rows, [(name, "chat_agent_" + name.lower()) for name in names])
        for term in ("ML-KEM-1024", "ML-DSA-87", "Kyber-KeyGen", "Kyber-Cipher", "Kyber-DeCipher",
                     "LegacyBufferKeys", "chat_agent_legacybufferkeys", "kyber_keygen", rename.stem,
                     "private_key_ref", "trusted_ca_path", "signature_valid", "trusted", "trust_status",
                     "DPAPI", "Parametrizer", "success", "docs/post-quantum-agents.md",
                     "scripts/sync_pqc_backend.py --check", "scripts/run_pqc_regressions.py",
                     "copy_source_assets.py", "build_runtime_assets.py", migration.stem):
            with self.subTest(term=term):
                self.assertIn(term, self.text)

    def test_documented_agent_names_match_templates(self):
        # Totals alone cannot detect a duplicate replacing a missing agent.
        root = AGENT_DIR.parents[1]
        display = runpy.run_path(str(AGENT_DIR / "services" / "agent_paths.py"))[
            "display_name_from_agent_type"
        ]
        inventory = [(display(d.name), d.name) for d in AGENTS_DIR.iterdir()
                     if (d / f"{d.name}.py").is_file() and (d / "config.yaml").is_file()]
        expected = [name for name, _ in inventory]
        coverage = (root / "docs" / "agent-coverage.md").read_text(encoding="utf-8")
        self.assertCountEqual(re.findall(r"^\| ([^|\n]+?) \(`(\w+)`\) \|", coverage, re.M), inventory)

        roster = self.text.split("## 8.3 ", 1)[1].split("\n## ", 1)[0]
        listed = []
        for count, names in re.findall(r"\((\d+)\):\** ([^\n·]+)", roster):
            family = names.strip().rstrip(".").split(", ")
            self.assertEqual(len(family), int(count), names)
            listed.extend(family)
        self.assertCountEqual(listed, expected)

        book = (root / "BookOfTlamatini.md").read_text(encoding="utf-8")
        bestiary = book.split("# Part IV —", 1)[1].split("# Part V —", 1)[0]
        descriptions = (root / "agents_descriptions.md").read_text(encoding="utf-8")
        for source, table in (("Book, Part IV", bestiary), ("agent descriptions", descriptions)):
            with self.subTest(source=source):
                rows = re.findall(r"^\| \*\*([^*\n]+)\*\* \| (.+) \|$", table, re.M)
                self.assertCountEqual([name for name, _ in rows], expected)
                for name, description in rows:
                    self.assertTrue(description.strip(), name)

    def test_book_lists_each_chat_launcher_once(self):
        registry = REGISTRY.read_text(encoding="utf-8")
        tools = re.findall(r'tool_name="(chat_agent_\w+)"', registry)
        self.assertEqual(len(tools), self.wrapped)
        book = (AGENT_DIR.parents[1] / "BookOfTlamatini.md").read_text(encoding="utf-8")
        launchers = book.split("## 28. Wrapped", 1)[1].split("## 29.", 1)[0]
        self.assertCountEqual(re.findall(r"`(chat_agent_\w+)`", launchers), tools)

    def test_wrapped_count_is_correct(self):
        self.assertIn(f"{self.wrapped} wrapped", self.text,
                      f"Tlamatini.md must say '{self.wrapped} wrapped'")

    def test_skill_count_is_correct(self):
        self.assertIn(f"{self.skills} markdown", self.text,
                      f"Tlamatini.md must say '{self.skills} markdown `SKILL.md`'")

    def test_multi_turn_tool_breakdown_adds_up(self):
        m = re.search(r"(\d+)\s+Multi-Turn tools\**\s*\(([^)]*)\)", self.text)
        self.assertIsNotNone(m, "could not find the 'N Multi-Turn tools (...)' breakdown")
        total = int(m.group(1))
        parts = [int(x) for x in re.findall(r"\d+", m.group(2))]
        self.assertEqual(sum(parts), total,
                         f"breakdown {parts} must sum to the stated total {total}")
        expected = CORE_TOOLS + self.wrapped + ACPX_SKILL_TOOLS + EXTERNAL_MCP_SUPERVISORS
        self.assertEqual(total, expected,
                         f"total tools must be {expected} ({CORE_TOOLS} core + {self.wrapped} wrapped + 12 + 10)")
        self.assertIn(self.wrapped, parts,
                      "the wrapped-launcher number in the breakdown must match source")


class BlueHatToolkitSelfKnowledgeTests(unittest.TestCase):
    """G7: she must know her Blue-hat toolkit exists AND that she cannot invoke it."""

    @classmethod
    def setUpClass(cls):
        cls.text = SELF_KNOWLEDGE.read_text(encoding="utf-8", errors="replace")

    def test_knows_the_toolkit_exists(self):
        self.assertIn("Blue-hat", self.text)
        self.assertIn("security/", self.text)

    def test_knows_she_cannot_invoke_it(self):
        # The two failure modes are opposite and both bad: deny having it, or
        # claim to have run a sweep she cannot run. She must know it is
        # operator-launched only.
        self.assertRegex(self.text, r"(?i)cannot invoke")


if __name__ == "__main__":
    unittest.main()
