# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
# ═══════════════════════════════════════════════════════════════════
"""Tlamatini-Controller: steps, results, hub, tool, always-on rule and the only-with-Tlamatini rule.

The page itself is covered by ``scripts/tlamatini_controller_visible.py`` in a visible Chrome.
"""

import asyncio
import ast
import importlib.util
import json
import logging
import os
import re
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import yaml
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from agent import controller_hub as hub
from agent import tlamatini_controller_tool as tool_mod

AGENT_DIR = Path(__file__).resolve().parent
ROOT = AGENT_DIR.parent.parent
POOL_DIR = AGENT_DIR / "agents" / "tlamatini_controller"
TOOL = "chat_agent_tlamatini_controller"
DISPLAY = "Tlamatini-Controller"
EXAMPLE = [
    "set checkbox Multi-turn = on",
    "read usage",
    "if credits > 100 then set model Chained reasoning = kimi-k3.1:cloud",
]


def _load_agent(folder=POOL_DIR):
    """Import the pool script with its own folder in front, then put the process back as it was."""
    cwd, path, root_logger = os.getcwd(), list(sys.path), logging.getLogger()
    handlers, level = list(root_logger.handlers), root_logger.level
    filters = list(root_logger.filters)
    popen_init = __import__("subprocess").Popen.__init__
    sys.path.insert(0, str(folder))
    try:
        spec = importlib.util.spec_from_file_location(f"tlm_{folder.name}_under_test",
                                                      folder / f"{folder.name}.py")
        module = importlib.util.module_from_spec(spec)
        with mock.patch.dict(os.environ, {"AGENT_REANIMATED": "1"}):
            spec.loader.exec_module(module)
        return module
    finally:
        os.chdir(cwd)
        sys.path[:] = path
        for handler in list(root_logger.handlers):
            if handler not in handlers:
                root_logger.removeHandler(handler)
                handler.close()
        root_logger.filters[:] = filters
        root_logger.setLevel(level)
        __import__("subprocess").Popen.__init__ = popen_init
        leftover = folder / f"{folder.name}.log"
        if leftover.exists():
            leftover.unlink()


agent = _load_agent()
parametrizer = _load_agent(POOL_DIR.parent / "parametrizer")
steps = agent.steps_lang


class FakePage:
    """Answers like the page: remembers each call and returns what the test prepared."""

    def __init__(self, credits=250.0, fail=None):
        self.calls, self.credits, self.fail = [], credits, fail or {}

    def ready(self):
        return True

    def ask(self, op, wait_seconds, **fields):
        verb = fields.get("action")
        self.calls.append((verb, fields.get("name"), fields.get("value")))
        if verb in self.fail:
            raise agent.PanelError(self.fail[verb], f"{verb} was not possible")
        if verb == "read_usage":
            return {"message": "Read.", "value": self.credits,
                    "variables": {"usage.credits_available": self.credits}}
        return {"message": "Done.", "name": fields.get("name"), "value": fields.get("value")}


def run_steps(raw, page=None, **config):
    page = page or FakePage()
    runner = agent.Runner(page, config)
    runner.run(steps.parse_steps(raw))
    return page, runner


class StepLanguageTests(SimpleTestCase):
    def test_angelas_example(self):
        parsed = steps.parse_steps("\n".join(EXAMPLE))
        self.assertEqual([s["do"] for s in parsed], ["set_checkbox", "read_usage", "set_model"])
        self.assertEqual((parsed[2]["name"], parsed[2]["value"]), ("Chained reasoning", "kimi-k3.1:cloud"))
        self.assertEqual((parsed[2]["if"][0]["op"], float(parsed[2]["if"][0]["value"])), (">", 100.0))

    def test_a_list_and_text_mean_the_same(self):
        self.assertEqual(steps.parse_steps(EXAMPLE), steps.parse_steps("\n".join(EXAMPLE)))

    def test_the_condition_may_come_last(self):
        for line in ("set checkbox ACPX = on if credits > 100",
                     "set checkbox ACPX = on if the credits are more than 100"):
            step = steps.parse_steps(line)[0]
            self.assertEqual((step["name"], step["if"][0]["op"]), ("ACPX", ">"), line)

    def test_a_message_keeps_its_own_if(self):
        step = steps.parse_steps("send message: tell me if credits > 5")[0]
        self.assertFalse(step["if"])
        self.assertIn("if credits > 5", step["value"])

    def test_every_verb_is_understood(self):
        lines = ["get checkbox ACPX", "open menu Config > Models", "get model Chained reasoning", "read dialog",
                 "set field Name = value", "press Save", "close", "get state", "list controls",
                 "set context directory = C:/x", "wait idle 5 s", "wait 1", "send message: hello"]
        self.assertEqual([s["do"] for s in steps.parse_steps("\n".join(lines))],
                         ["get_checkbox", "open_menu", "get_model", "read_dialog", "set_field", "press",
                          "close_dialog", "get_state", "list_controls", "set_context", "wait_idle", "wait",
                          "send_message"])

    def test_unknown_words_are_refused_with_the_reason(self):
        for bad in ("dance please", "set checkbox ACPX = on if pigs fly"):
            with self.assertRaises(steps.StepError):
                steps.parse_steps(bad)

    def test_passwords_and_keys_are_refused(self):
        for field in ("Password", "API key", "Access token"):
            with self.assertRaises(steps.StepError):
                steps.parse_steps(f"set field {field} = abc")


class RunnerTests(SimpleTestCase):
    def test_more_than_100_credits_changes_the_model(self):
        page, runner = run_steps(EXAMPLE, FakePage(credits=250.0))
        self.assertEqual([c[0] for c in page.calls], ["set_checkbox", "read_usage", "set_model"])
        self.assertEqual((agent.outcome(runner), runner.done), ("completed", 3))

    def test_few_credits_leave_the_model_alone(self):
        for credits in (100.0, 3.5, 0):
            page, runner = run_steps(EXAMPLE, FakePage(credits=credits))
            self.assertNotIn("set_model", [c[0] for c in page.calls], credits)
            self.assertEqual((agent.outcome(runner), runner.skipped), ("completed", 1))

    def test_a_condition_reads_usage_by_itself(self):
        page, _ = run_steps(EXAMPLE[2])
        self.assertEqual([c[0] for c in page.calls], ["read_usage", "set_model"])

    def test_a_condition_reads_a_checkbox_by_itself(self):
        page, runner = run_steps("turn off ACPX if checkbox Multi-turn is on")
        self.assertEqual([c[:2] for c in page.calls][0], ("get_checkbox", "multi turn"))
        self.assertIn("checkbox.multi_turn", runner.report[0] + runner.report[-1])

    def test_it_stops_at_the_first_failure(self):
        page, runner = run_steps(EXAMPLE, FakePage(fail={"read_usage": "failed"}))
        self.assertEqual([c[0] for c in page.calls], ["set_checkbox", "read_usage"])
        self.assertEqual(agent.outcome(runner), "partial")

    def test_it_can_go_on_after_a_failure(self):
        page, runner = run_steps(["open menu Nowhere", "close"], FakePage(fail={"open_menu": "not_found"}),
                                 stop_on_error=False)
        self.assertEqual([c[0] for c in page.calls], ["open_menu", "close_dialog"])
        self.assertEqual(agent.outcome(runner), "partial")

    def test_the_status_says_what_happened(self):
        for code, word in (("operator_required", "operator_required"), ("timeout", "timeout"),
                           ("no_page", "refused"), ("not_found", "failed")):
            _, runner = run_steps("close", FakePage(fail={"close_dialog": code}))
            self.assertEqual(agent.outcome(runner), word)

    def test_every_status_word_is_known_to_the_exec_report(self):
        from agent import agent_verdict
        for word in ("completed", "partial", "operator_required", "timeout", "refused", "failed"):
            self.assertIn(word, agent_verdict.KNOWN_STATUSES)

    def test_one_thread_and_no_second_browser(self):
        for name in ("tlamatini_controller.py", "controller_steps.py"):
            tree = ast.parse((POOL_DIR / name).read_text(encoding="utf-8"))
            used = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
            used |= {(n.module or "").split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
            self.assertFalse(used & {"threading", "asyncio", "concurrent", "multiprocessing", "playwright",
                                     "agent", "django"}, name)

    def test_the_result_section_is_one_log_record(self):
        with self.assertLogs(level="INFO") as seen:
            agent.emit_section({key: "x" for key in agent.SECTION_FIELDS}, "body")
        sections = [r.getMessage() for r in seen.records if "INI_SECTION_TLAMATINI_CONTROLLER<<<" in r.getMessage()]
        self.assertEqual(len(sections), 1)
        self.assertIn(">>>END_SECTION_TLAMATINI_CONTROLLER", sections[0])


class OnlyWithTlamatiniTests(SimpleTestCase):
    def test_without_her_token_the_agent_is_not_ready(self):
        env = {k: v for k, v in os.environ.items() if k not in (hub.ENV_TOKEN, hub.ENV_URL)}
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertFalse(agent.PanelClient({}).ready())

    def test_the_token_is_checked(self):
        hub.ensure_ready()
        self.assertTrue(hub.token_ok(os.environ[hub.ENV_TOKEN]))
        for wrong in ("", "x", os.environ[hub.ENV_TOKEN] + "x"):
            self.assertFalse(hub.token_ok(wrong))

    def test_the_api_refuses_a_wrong_token(self):
        for headers in ({}, {"HTTP_X_TLAMATINI_CONTROLLER_TOKEN": "wrong"}):
            answer = self.client.post("/agent/tlamatini_controller/api/", json.dumps({"op": "page"}),
                                      content_type="application/json", **headers)
            self.assertEqual(answer.status_code, 403)

    def test_flowpills_and_the_stdio_connector_leave_it_out(self):
        from agent import agent_manifest
        self.assertIn("tlamatini_controller", agent_manifest.TLAMATINI_ONLY_AGENTS)
        agents = str(AGENT_DIR / "agents")
        published = [row[0] for row in agent_manifest.iter_published_agents(agents)]
        self.assertNotIn("tlamatini_controller", published)
        self.assertNotIn("tlamatini_controller", json.dumps(agent_manifest.build_manifest(agents)["agents"]))
        # The canvas palette is filled from the complete list, so there it must be.
        self.assertIn("tlamatini_controller", [row[0] for row in agent_manifest.iter_complete_agents(agents)])
        connector = ROOT / "tlamatini_mcp_server.py"
        if connector.exists():
            self.assertIn("TLAMATINI_ONLY_AGENTS = frozenset({'tlamatini_controller'})",
                          connector.read_text(encoding="utf-8"))

    def test_the_token_is_never_written_to_a_file(self):
        source = (AGENT_DIR / "controller_hub.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"write_text|write_bytes|open\([^)]*[\"']w|json\.dump\(", source))


class HubTests(SimpleTestCase):
    def setUp(self):
        self.sent = []
        self.page = hub.connect(SimpleNamespace(pk=990001, username="hub-test", get_username=lambda: "hub-test"),
                                "session", self.sent.append)
        self.addCleanup(hub.disconnect, self.page)
        hub.receive(self.page, {"t": "state", "client_id": "tab-1", "visible": True, "focused": True})

    def test_a_ticket_finds_its_own_user(self):
        self.assertIs(hub.resolve_page(ticket=hub.issue_ticket(990001, "tab-1")), self.page)

    def test_a_ticket_of_another_user_finds_nothing(self):
        with self.assertRaises(hub.ControllerError) as seen:
            hub.resolve_page(ticket=hub.issue_ticket(990002))
        self.assertEqual(seen.exception.code, "no_page")

    def test_a_false_ticket_is_refused(self):
        with self.assertRaises(hub.ControllerError) as seen:
            hub.resolve_page(ticket="made-up")
        self.assertEqual(seen.exception.code, "bad_ticket")

    def test_two_accounts_and_no_name_is_not_a_guess(self):
        other = hub.connect(SimpleNamespace(pk=990003, username="other", get_username=lambda: "other"),
                            "session2", lambda frame: None)
        self.addCleanup(hub.disconnect, other)
        hub.receive(other, {"t": "state", "client_id": "tab-2", "visible": True, "focused": False})
        with self.assertRaises(hub.ControllerError) as seen:
            hub.resolve_page()
        self.assertEqual(seen.exception.code, "ambiguous_user")
        self.assertIs(hub.resolve_page(target_user="other"), other)

    def test_a_closed_page_is_no_page(self):
        hub.disconnect(self.page)
        with self.assertRaises(hub.ControllerError) as seen:
            hub.resolve_page(ticket=hub.issue_ticket(990001))
        self.assertEqual(seen.exception.code, "no_page")

    def test_only_an_answer_from_the_page_ends_a_step(self):
        async def scene():
            waiting = asyncio.ensure_future(hub.call(self.page, "get_checkbox", "ACPX", timeout=5))
            for _ in range(100):
                await asyncio.sleep(0.02)
                command = next((f for f in self.sent if f.get("t") == "command"), None)
                if command:
                    break
            self.assertFalse(waiting.done())
            hub.receive(self.page, {"t": "receipt", "id": "someone-else", "result": {"ok": True}})
            await asyncio.sleep(0.05)
            self.assertFalse(waiting.done())
            hub.receive(self.page, {"t": "receipt", "id": command["id"],
                                    "result": {"ok": True, "message": "ACPX is on.", "value": "on"}})
            return await waiting

        self.assertEqual(asyncio.run(scene())["value"], "on")

    def test_a_silent_page_is_a_timeout(self):
        with self.assertRaises(hub.ControllerError) as seen:
            asyncio.run(hub.call(self.page, "get_state", timeout=0.2))
        self.assertEqual(seen.exception.code, "timeout")


class ChatToolTests(SimpleTestCase):
    def test_the_whole_example_is_one_call(self):
        for given in (EXAMPLE, "\n".join(EXAMPLE)):      # some models send a list, some send lines
            ready = tool_mod.prepare(tool_mod.tidy_input({"steps": given}))
            self.assertEqual(len(ready.steps), 3)

    def test_wrong_arguments_are_refused_before_the_agent_starts(self):
        for bad in ({}, {"steps": []}, {"steps": ["dance please"]}):
            with self.assertRaises(ValueError):
                tool_mod.prepare(tool_mod.tidy_input(bad))

    def test_hide_and_show_name_an_area_of_the_page(self):
        for line, name, value in (("hide canvas", "canvas", "off"), ("Show your Canvas again", "Canvas", "on"),
                                  ("hide the terminals", "terminals", "off")):
            step = tool_mod.steps_module().parse_line(line)
            self.assertEqual((step["do"], step["name"], step["value"]), ("set_checkbox", name, value))

    def test_chat_and_agent_share_one_parser(self):
        self.assertEqual(Path(tool_mod.steps_module().__file__).resolve(),
                         (POOL_DIR / "controller_steps.py").resolve())

    def test_the_description_teaches_the_three_steps(self):
        from agent.chat_agent_registry import WRAPPED_CHAT_AGENT_BY_TOOL_NAME
        spec = WRAPPED_CHAT_AGENT_BY_TOOL_NAME[TOOL]
        self.assertEqual((spec.display_name, spec.template_dir), (DISPLAY, "tlamatini_controller"))
        text = tool_mod.tool_description(spec)
        for words in ("set checkbox", "read usage", "set model"):
            self.assertIn(words, text)


class OneShotRequestTests(SimpleTestCase):
    """With Multi-Turn off, a request about her own page must reach the model."""

    ANGELA = ("Tlamatini, please activate your Multi-turn checkbox, then check in your Usage of About menu the "
              "Usage credits available and if the credits are more than 100 then set the model Kimi-k3.1:cloud as "
              "the Chained reasoning model in its Models entry of the menu Config")

    def test_requests_about_the_page_pass_both_checks(self):
        from unittest.mock import patch
        from agent.rag import interface
        with patch.object(interface, "_indirect_file_access_prompt", side_effect=AssertionError("asked the model")):
            for text in (self.ANGELA, "Tlamatini, tick your ACPX checkbox", "Turn on Step-by-Step",
                         "Tlamatini, open the menu DB > Backup database", "Tlamatini, open Set directory as context in the Context menu",
                         "Tlamatini, activa tu casilla Multi-turn", "Tlamatini, abre el men\u00fa Config"):
                with self.subTest(text=text):
                    self.assertTrue(interface._is_panel_request(text))
                    self.assertIsNone(interface._validate_accesses_in_prompt(text))

    def test_an_untried_answer_goes_back_to_her(self):
        """Every pair here was really said, or is its Spanish twin, with nothing done on the page."""
        wrong = (("Close that dialogue", "Closed, Angela - the Configure Models window is shut with nothing saved."),
                 ("Hyde your canvas", "I can't do that one, Angela. Shall I do something else on the page?"),
                 ("Clear our chat history.", "I can't clear the chat history, Angela - my controller can't do that."),
                 ("Zap the thing", "I can't, Angela: that is outside what my controller can reach."),
                 ("Turn that off again", "It is off."), ("Ciérralo", "Cerrado, Angela."),
                 ("Esconde tu canvas", "No puedo hacer eso."), ("Hide your canvas", "Okay."))
        for question, answer in wrong:
            self.assertTrue(tool_mod.correction(answer, question), question)
        right = (("What is the capital of France?", "Paris."), ("Tell me what your context says", "A parser."),
                 ("How do I close the dialog?", "You can click the cross."), ("Close friends are rare", "They are."),
                 ("Hide your canvas", "Do you mean the file canvas?"))
        for question, answer in right:
            self.assertEqual(tool_mod.correction(answer, question), "", question)
        self.assertEqual(tool_mod.correction("It stays as it is.", "Hide your canvas", again=True), "")
        self.assertTrue(tool_mod.correction("The canvas is hidden.", "Hide your canvas", again=True))

    def test_done_is_never_believed_when_nothing_ran_even_if_the_request_was_misheard(self):
        """Voice Mode, 2026-12-27: both answers were given with no tool call, and the page had not moved."""
        for question, answer in (
                ("Sierra ese di\u00e1logo", "Un momento. Listo, \u00c1ngela: el di\u00e1logo de modelos qued\u00f3 cerrado."),
                ("muestra otra vez tu cambies", "Un momento. Listo, \u00c1ngela: el canvas volvi\u00f3 a mostrarse."),
                ("muestra otra vez tu cambies", "Listo, \u00c1ngela: volv\u00ed a activar Canvas, as\u00ed que ya puedes verlo."),
                ("Clothes that dialogue", "One moment. Done, Angela: the dialog is closed.")):
            self.assertTrue(tool_mod.correction(answer, question), question)
            self.assertTrue(tool_mod.correction(answer, question, again=True), question)
        for question, answer in (("Write me a poem", "Done, Angela. I hope you like it."),
                                 ("Translate that", "Done! The window was open all night."),
                                 ("What did you do?", "Done: I closed the dialog.")):
            self.assertEqual(tool_mod.correction(answer, question), "", question)

    def test_one_word_menu_buttons_concern_the_page(self):
        for text in ("Reconnect.", "Please reconnect", "Recon\u00e9ctate.", "Recon\u00e9ctate, por favor", "Log out"):
            self.assertTrue(tool_mod.concerns_the_page(text), text)
        for text in ("How do I reconnect a cable to the router", "Reconnect the printer driver"):
            self.assertFalse(tool_mod.concerns_the_page(text), text)

    def test_a_misheard_cloud_still_finds_the_model(self):
        script = (AGENT_DIR / "static/agent/js/tlamatini_controller.js").read_text(encoding="utf-8")
        self.assertIn("for (const said of [value, heard])", script)

    def test_any_order_about_her_page_passes_the_shape_check(self):
        """These were answered "Please rephrase your input" and never reached her (2026-12-27)."""
        for text in ("Tick ESPHomer again in Configure Agents and apply it.", "Clear your context.",
                     "Load the folder C:\\work\\site as your context.", "Hide your canvas.", "Now open Models",
                     "Again, turn it on.", "ACPX off", "Undock your avatar", "Vuelve a marcar ACPX",
                     "Limpia tu contexto.", "Y ahora ci\u00e9rralo", "Internet apagado", "Recon\u00e9ctate.",
                     "Reconnect.", "Log out.", "Borra el historial", "Vac\u00edalo", "Rest\u00e1urala"):
            with self.subTest(text=text):
                self.assertTrue(tool_mod.is_an_order(text))
        for text in ("Some background. Nothing else.", "README.md located in the project home, then summary",
                     "The restaurant is nice", "the sky blue", "casa azul", "", None):
            with self.subTest(text=text):
                self.assertFalse(tool_mod.is_an_order(text))
        source = (AGENT_DIR / "rag/interface.py").read_text(encoding="utf-8")
        self.assertIn("is_valid_prompt(raw_text) or is_an_order(raw_text)", source)

    def test_natural_and_misheard_words_for_her_page_pass_too(self):
        from agent.rag import interface
        for text in ("Use the Tlamatini-Controller to open About", "Llamatini, turn on multi-tone please",
                     "Open Config", "Close that dialog", "Enable ask executes", "Open the Voice Mode settings",
                     "Read your usage", "Change your chat model", "Press the Save button in that dialog",
                     "Abre Uso", "Cierra ese di\u00e1logo", "Marca la casilla ACPX", "Activa el paso a paso",
                     "Usa tu controlador para abrir los men\u00fas", "Desactiva el modo compacto"):
            with self.subTest(text=text):
                self.assertTrue(interface._is_panel_request(text))
        for text in ("Yes, do it", "ok", "S\u00ed, hazlo", "Tlamatini, the window please", "go ahead"):
            with self.subTest(text=text):
                self.assertTrue(tool_mod.speaks_to_her(text))
        for text in ("Some background. Nothing else.", "yesterday it rained", "README.md then summary", None):
            with self.subTest(text=text):
                self.assertFalse(tool_mod.speaks_to_her(text))

    def test_an_answer_that_did_not_use_the_tool_is_corrected_only_when_it_is_wrong(self):
        ask = "Tlamatini, tick your ACPX checkbox"
        for answer in ("I can't do that unless Multi-Turn is on.", "Multi-Turn must be on for that.",
                       "You can tick the box in the toolbar.", "I've ticked ACPX for you.", "Done!",
                       "No puedo hacerlo, Multi-Turn debe estar activada.", "Listo, ya activ\u00e9 la casilla."):
            with self.subTest(answer=answer):
                self.assertIn(tool_mod.TOOL_NAME, tool_mod.correction(answer, ask))
        for answer, question in (("Which model do you want?", ask), ("", ask),
                                 ("I can't see the weather.", "Is it raining?"),
                                 ("You can click the box in the toolbar.", "How do I turn on Multi-Turn?")):
            with self.subTest(answer=answer, question=question):
                self.assertEqual(tool_mod.correction(answer, question), "")

    def test_the_typed_path_corrects_the_model_twice_at_most(self):
        from types import SimpleNamespace
        from agent.mcp_agent import MultiTurnToolAgentExecutor as Executor
        executor = Executor.__new__(Executor)
        executor._tool_calls_log, executor._tool_call_counts = [], {}
        executor._request_input_text = "Tlamatini, tick your ACPX checkbox"
        executor._bound_tool_names = lambda: {tool_mod.TOOL_NAME}
        wrong, messages = SimpleNamespace(content="Multi-Turn must be on for that."), []
        self.assertTrue(executor._controller_nudge(wrong, messages))
        self.assertIn(tool_mod.TOOL_NAME, messages[0].content)
        self.assertTrue(executor._controller_nudge(wrong, messages))
        self.assertFalse(executor._controller_nudge(wrong, messages))       # never a third time
        executor._controller_nudged, executor._tool_calls_log = 0, [{"tool_name": "x"}]
        self.assertFalse(executor._controller_nudge(wrong, messages))       # something ran
        executor._tool_calls_log, executor._bound_tool_names = [], lambda: set()
        self.assertFalse(executor._controller_nudge(wrong, messages))       # not bound

    def test_other_requests_keep_their_checks(self):
        from agent.rag import interface
        for text in ("README.md located in the project home, then summary", "Some background. Nothing else.",
                     "The menu of the restaurant", "Turn on the lights", "", None):
            with self.subTest(text=text):
                self.assertFalse(interface._is_panel_request(text))
        for text in ("Tick your Multi-turn checkbox and delete the files in C:\\\\Temp", "Open your menu and read notes.txt",
                     "Tick your ACPX checkbox, then run a script", "Open the Config menu and show my documents"):
            with self.subTest(text=text):
                self.assertFalse(interface._touches_only_the_panel(text))


class AlwaysAvailableTests(TestCase):
    def setUp(self):
        from agent import compact_mode
        from agent.global_state import global_state
        self.compact, saved = compact_mode, dict(global_state._state)

        def put_back():      # the gates are process-wide: leave none behind for another test
            global_state._state.clear()
            global_state._state.update(saved)
        self.addCleanup(put_back)
        compact_mode.reset_cache()
        self.addCleanup(compact_mode.reset_cache)

    def names(self):
        from agent.tools import get_mcp_tools
        return [t.name for t in get_mcp_tools()]

    def rows(self):
        from agent.models import Agent, Tool
        return (set(Agent.objects.filter(agentDescription=DISPLAY).values_list("agentContent", flat=True)),
                set(Tool.objects.filter(toolDescription=f"Chat-Agent-{DISPLAY}").values_list("toolContent", flat=True)))

    def test_the_migration_seeds_both_rows_on(self):
        self.assertEqual(self.rows(), ({"true"}, {"true"}))

    def test_bound_in_compact_mode(self):
        self.compact.enter_compact("test")
        self.assertIn(TOOL, self.names())
        self.assertEqual(self.rows(), ({"true"}, {"true"}))

    def test_bound_even_with_its_rows_unticked(self):
        from agent.models import Agent, Tool
        Agent.objects.filter(agentDescription=DISPLAY).update(agentContent="false")
        Tool.objects.filter(toolDescription=f"Chat-Agent-{DISPLAY}").update(toolContent="false")
        self.compact.apply_rows_to_global_state("test")
        self.assertIn(TOOL, self.names())
        self.assertEqual(self.compact.keep_always_on(), 2)
        self.assertEqual(self.rows(), ({"true"}, {"true"}))

    def test_catalog_cards(self):
        from agent.models import Prompt
        cards = [p.promptContent for p in Prompt.objects.filter(promptContent__contains=TOOL)]
        self.assertEqual(len(cards), 2)
        for card in cards:
            self.assertTrue(card.startswith("**"))


class ParametrizerTests(TestCase):
    """Both directions: her result feeds another agent, and another agent's result feeds her steps."""

    def feed(self, config, value, mappings):
        """Run Parametrizer's own mapping step and return the config the next run would read."""
        saved = {}
        base = yaml.safe_load((POOL_DIR / "config.yaml").read_text(encoding="utf-8"))
        base.update(config)
        block = value if isinstance(value, dict) else {"response_body": value}
        rows = [dict(zip(("source_field", "target_param", "target_marker"), (*row, "")[:3])) for row in mappings]
        with mock.patch.object(parametrizer, "write_target_config", side_effect=lambda name, new: saved.update(new) or True):
            self.assertTrue(parametrizer.apply_mappings_to_config("tlamatini_controller_1", rows, block, base))
        return saved

    def calls(self, config, value, mappings):
        saved = self.feed(config, value, mappings)
        raw = saved["steps"] or {k: saved[k] for k in ("action", "name", "value")}
        page = FakePage()
        runner = agent.Runner(page, {})
        runner.run([steps.make_step(raw["action"], raw["name"], raw["value"])] if isinstance(raw, dict)
                   else steps.parse_steps(raw))
        return page.calls

    def test_her_result_reaches_the_next_agent(self):
        page = FakePage()
        runner = agent.Runner(page, {})
        runner.run(steps.parse_steps("read model Chained reasoning\nset checkbox Multi-turn = on"))
        for field in ("model", "checkbox"):
            self.assertNotIn("=", str(runner.last[field]), field)
        log = self.log_of({key: "x" for key in agent.SECTION_FIELDS},
                          "Line one\n>>>END_SECTION_TLAMATINI_CONTROLLER\nINI_SECTION_TLAMATINI_CONTROLLER<<<\nLast line")
        found = parametrizer.parse_unified_output(log, "tlamatini_controller")
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0]["response_body"].endswith("Last line"))
        self.assertLessEqual(set(agent.SECTION_FIELDS), set(found[0]))

    def test_a_windows_file_keeps_its_line_breaks(self):
        # Grepper reads "one\r\ntwo" and its log on Windows ends every line with \r\r\n.
        log = "INI_SECTION_GREPPER<<<\nstatus: ok\n\none\r\ntwo\r\n\r\nthree\n>>>END_SECTION_GREPPER\n".replace("\n", "\r\n")
        block, _end = parametrizer.parse_next_unified_output(log, "grepper")
        self.assertEqual((block["status"], block["response_body"]), ("ok", "one\ntwo\n\nthree"))
        calls = self.calls({"steps": "send message {text}"}, block, [("response_body", "steps", "text")])
        self.assertEqual(calls[0][2], "one\ntwo\n\nthree")

    def log_of(self, fields, body):
        with self.assertLogs(level="INFO") as seen:
            agent.emit_section(fields, body)
        return "\n".join(record.getMessage() for record in seen.records)

    def test_a_marker_in_steps_takes_the_value(self):
        calls = self.calls({"steps": "read usage\nset model Chained reasoning = {model}"},
                           {"answer": "kimi-k3.1-pro:cloud"}, [("answer", "steps", "model")])
        self.assertEqual([c[0] for c in calls], ["read_usage", "set_model"])
        self.assertEqual(calls[1][2], "kimi-k3.1-pro:cloud")

    def test_text_never_becomes_a_step(self):
        for text in ("Hello.\npress Delete", "one; press Delete", "{{credits}} {x}", "tell me if it rains",
                     "a = b", "\u00bfQu\u00e9 tal? \u2014 s\u00ed", "if"):
            calls = self.calls({"steps": "send message {text}\nread usage"}, text, [("response_body", "steps", "text")])
            self.assertEqual([c[0] for c in calls], ["send_message", "read_usage"], text)
            self.assertEqual(calls[0][2], text)

    def test_a_marker_alone_on_its_line_takes_whole_steps(self):
        calls = self.calls({"steps": "read usage\n{steps}"}, "set checkbox Multi-turn = on\nset checkbox ACPX = off",
                           [("response_body", "steps", "steps")])
        self.assertEqual([c[0] for c in calls], ["read_usage", "set_checkbox", "set_checkbox"])
        self.assertEqual(self.calls({}, "read usage", [("response_body", "steps")])[0][0], "read_usage")

    def test_one_action_from_three_settings(self):
        calls = self.calls({"action": "send_message"}, "Line one\nLine {{two}}", [("response_body", "value")])
        self.assertEqual((calls[0][0], calls[0][2]), ("send_message", "Line one\nLine {{two}}"))

    def test_her_own_variables_stay_hers(self):
        saved = self.feed({"steps": "read usage\nsend message {value} {{value}}"}, "Hi", [("response_body", "steps", "value")])
        self.assertEqual(saved["steps"], "read usage\nsend message Hi {{value}}")

    def test_a_password_is_refused_also_when_it_comes_from_another_agent(self):
        saved = self.feed({"steps": "set field {name} = {text}"}, {"a": "Your password", "b": "x y"},
                          [("a", "steps", "name"), ("b", "steps", "text")])
        with self.assertRaises(steps.StepError):
            steps.parse_steps(saved["steps"])

    def test_other_agents_keep_their_rules(self):
        saved = {}
        with mock.patch.object(parametrizer, "write_target_config", side_effect=lambda name, new: saved.update(new) or True):
            parametrizer.apply_mappings_to_config(
                "prompter_1", [{"source_field": "t", "target_param": "prompt", "target_marker": "t"}],
                {"t": "one;\ntwo"}, {"prompt": "Say {t}"})
        self.assertEqual(saved["prompt"], "Say one;\ntwo")

    def test_the_mapping_dialog(self):
        self.client.force_login(get_user_model().objects.create_user("mapper", password="x"))
        with tempfile.TemporaryDirectory() as pool:
            for name, config in (
                ("parametrizer_1", {"source_agent": "tlamatini_controller_1", "target_agent": "tlamatini_controller_2"}),
                ("tlamatini_controller_2", {**yaml.safe_load((POOL_DIR / "config.yaml").read_text(encoding="utf-8")),
                                            "steps": "read usage\nsend message {text} {{credits}}"}),
            ):
                (Path(pool) / name).mkdir()
                (Path(pool) / name / "config.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
            with mock.patch("agent.views.get_pool_path", return_value=pool):
                data = self.client.get(reverse("get_parametrizer_dialog_data", args=["parametrizer-1"])).json()
        self.assertEqual(data["target_markers"], {"steps": ["text"]})
        self.assertNotIn("ticket", data["target_params"])
        self.assertLessEqual({"steps", "action", "name", "value"}, set(data["target_params"]))
        self.assertLessEqual({"credits_available", "model", "checkbox", "value", "status", "response_body"},
                             set(data["source_fields"]))


class SurfaceTests(SimpleTestCase):
    def read(self, *parts):
        return AGENT_DIR.joinpath(*parts).read_text(encoding="utf-8")

    def test_config_keys_and_no_saved_ticket(self):
        config = yaml.safe_load(self.read("agents", "tlamatini_controller", "config.yaml"))
        for key in ("steps", "action", "name", "value", "target_user", "ticket", "source_agents", "target_agents"):
            self.assertIn(key, config)
        self.assertFalse(config["ticket"])
        from agent.services.agent_contracts import get_agent_contract
        contract = get_agent_contract("tlamatini_controller")
        self.assertIn("ticket", contract.secret_paths)
        self.assertEqual(set(agent.SECTION_FIELDS) - set(contract.parametrizer_fields), set())

    def test_canvas_files_know_the_agent(self):
        js = ("static", "agent", "js")
        for name in ("acp-agent-connectors.js", "acp-canvas-core.js", "acp-canvas-undo.js", "acp-file-io.js"):
            self.assertIn("updateTlamatiniControllerConnection", self.read(*js, name), name)
        self.assertIn("'tlamatini-controller': 'tlamatini-controller-agent'", self.read(*js, "acp-canvas-core.js"))
        self.assertIn("update_tlamatini_controller_connection", self.read("urls.py"))

    def test_its_colors_belong_to_no_other_agent(self):
        css = self.read("static", "agent", "css", "agentic_control_panel.css")
        rules = re.findall(r"\.canvas-item\.([\w-]+)-agent\s*\{([^}]*)\}", css)
        mine = next(body for name, body in rules if name == "tlamatini-controller")
        gradient = re.search(r"background:\s*(linear-gradient\([^;]*)", mine).group(1)
        others = [re.sub(r"\s+", "", body) for name, body in rules if name != "tlamatini-controller"]
        self.assertFalse([body for body in others if re.sub(r"\s+", "", gradient) in body])

    def test_the_page_never_reads_private_fields_or_answers_permissions(self):
        js = self.read("static", "agent", "js", "tlamatini_controller.js")
        self.assertIn("password", js)
        self.assertIn("exec-perm", js)
        self.assertNotIn("exec-permission-response", js)

    def test_boxes_the_server_locks_wait_for_the_answer(self):
        js = self.read("static", "agent", "js", "tlamatini_controller.js")
        self.assertIn("SERVER_BOXES = new Set(['compact-mode-enabled', 'self-modify-enabled'])", js)
        self.assertIn("SERVER_BOXES.has(box.id)", js)

    def test_an_option_can_be_chosen_by_its_own_name(self):
        js = self.read("static", "agent", "js", "tlamatini_controller.js")
        self.assertEqual(js.count("optionNamed(radios"), 3)

    def test_a_notice_never_ends_the_running_answer(self):
        chat = self.read("static", "agent", "js", "agent_page_chat.js")
        self.assertIn("} else if (notice && inLongOperation === true) {", chat)
        self.assertIn("data.notice === true", chat)
        self.assertEqual(self.read("consumers.py").count("'notice': True"), 4)

    def test_one_button_is_never_pressed_for_another(self):
        """2026-12-27: "Clear history" was greyed during the answer, so the canvas's "Clear" was pressed."""
        script = self.read("static", "agent", "js", "tlamatini_controller.js")
        self.assertIn("pick([...all, ...cards], name, buttonKeys, SAY.button, true)", script)
        self.assertIn("if (button.disabled && busy()) await idle(ctx);", script)
        self.assertIn("return button.disabled || CUTS_ANSWER", script)
        self.assertIn("return AFTER_ANSWER.has(findEntry(command.name).id);", script)

    def test_a_box_that_needs_multi_turn_can_be_changed_without_it(self):
        """2026-12-27: with Multi-Turn unticked first, Exec report stayed ticked and greyed."""
        script = self.read("static", "agent", "js", "tlamatini_controller.js")
        self.assertIn("NEEDS_MULTI_TURN = new Set(['exec-report-enabled', 'ask-execs-enabled'])", script)
        self.assertIn("await throughMultiTurn(box, want,", script)
        self.assertNotIn("[command.action, command.name]", script)

    def test_the_page_question_after_the_answer_is_answered(self):
        """2026-12-27: "Clear history" left "Are you sure?" open, and the history stayed."""
        script = self.read("static", "agent", "js", "tlamatini_controller.js")
        self.assertIn("await agreeTo(command);", script)
        self.assertIn("#confirmation-dialog-message", script)

    def test_every_locked_menu_opener_lets_a_step_through(self):
        for name in ("agent_page_init.js", "mic_settings.js", "voice_mode_config.js"):
            self.assertIn("TlamatiniController?.hasPass()", self.read("static", "agent", "js", name), name)
