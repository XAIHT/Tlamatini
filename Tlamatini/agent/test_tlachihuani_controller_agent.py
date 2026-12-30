# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
# ═══════════════════════════════════════════════════════════════════
"""Tlachihuani-Controller: steps, guides, ability list, gestures, pills, permission, ticket and its places.

Nothing here touches the Tlachihuani of this computer. Its real windows are covered by
``scripts/tlachihuani_controller_visible.py`` in a visible desktop.
"""

import importlib.util
import json
import logging
import os
import re
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import yaml
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from agent import exec_permission
from agent import tlachihuani_controller_tool as tool_mod
from agent.services.prompt_flow_panel import validate_flow

AGENT_DIR = Path(__file__).resolve().parent
ROOT = AGENT_DIR.parent.parent
POOL_DIR = AGENT_DIR / "agents" / "tlachihuani_controller"
TOOL = "chat_agent_tlachihuani_controller"
DISPLAY = "Tlachihuani-Controller"
TOKEN = "t" * 40


def _load_agent(folder=POOL_DIR):
    """Import the pool script with its own folder in front, then put the process back as it was."""
    cwd, path, root_logger = os.getcwd(), list(sys.path), logging.getLogger()
    handlers, level, filters = list(root_logger.handlers), root_logger.level, list(root_logger.filters)
    popen_init = __import__("subprocess").Popen.__init__
    sys.path.insert(0, str(folder))
    try:
        spec = importlib.util.spec_from_file_location(f"{folder.name}_under_test", folder / f"{folder.name}.py")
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
steps, gestures, client = agent.steps_lang, agent.gestures, agent.client
pills = sys.modules.get("tlachihuani_pills") or agent.pills
CATALOG = json.loads((POOL_DIR / "knowledge" / "catalog.json").read_text(encoding="utf-8"))
ABILITIES = {item["id"]: item for item in CATALOG["abilities"]}


def abilities_of(text):
    return [item["ability"] for item in steps.parse_steps(text)]


class StepLanguageTests(SimpleTestCase):
    def test_every_step_the_model_is_taught(self):
        wanted = {
            "guide phone": "guide.read", "find turn a page": "guide.find", "list abilities": "abilities.list",
            "status": "tlachihuani.status", "status handgi": "tlachihuani.status", "check phone": "phone.check",
            "connect phone": "phone.connect", "start handgi": "handgi.start", "stop remote-controller": "services.stop",
            "restart jobs": "services.restart", "start flow pills": "flows.start", "start services": "services.start_all",
            "hand control on": "handgi.control", "open handgi camera": "handgi.show", "open xt xaiht.org": "xt.open",
            "list signs": "handgi.signs.list", "list gestures": "handgi.gestures.list", "list flows": "flows.list",
            "list runs": "flows.runs.list", "list actions": "handgi.actions.list", "set sign Open hand = Page Down": "handgi.sign.set",
            "sign Open hand on": "handgi.sign.switch", "gesture Close it on": "handgi.gesture.switch",
            "practice Close it": "handgi.practice", "open flow C:/x.flw": "flows.open", "run flow Report": "flows.run",
            "stop run 1": "flows.run.stop", "read log 40": "xt.log", 'do handgi.dance {"a": 1}': "handgi.dance",
        }
        for line, ability in wanted.items():
            with self.subTest(line=line):
                self.assertEqual(abilities_of(line), [ability])
                self.assertTrue(ability in ABILITIES or ability == "handgi.dance")

    def test_a_gesture_is_one_step(self):
        item = steps.parse_steps("new gesture Close it = close window\nstage 1: right open hand\n"
                                 "stage 2: right closed fist, finish\ntime limit = 1.5\nsave gesture")
        self.assertEqual([step["ability"] for step in item], ["handgi.gesture.save"])
        gesture = gestures.normalize(item[0]["args"], CATALOG)
        self.assertEqual((gesture["action"], gesture["stages"][0]["right"], gesture["stages"][0]["left"], gesture["time_seconds"]),
                         ("CloseWindow", "Open hand", "Indifferent", 1.5))

    def test_conditions_and_else(self):
        first, second = steps.parse_steps("if phone.state == missing: connect phone\nelse: guide flows")
        self.assertTrue(steps.evaluate(first["if"], {"phone.state": "missing"})[0])
        self.assertFalse(steps.evaluate(second["if"], {"phone.state": "missing"})[0])
        self.assertTrue(steps.evaluate(second["if"], {"phone.state": "online"})[0])

    def test_a_computer_key_never_enters(self):
        for text in ("guide xrc_abcdefgh12345678", 'do phone.key {"key": "xrc_abcdefgh12345678"}'):
            with self.assertRaises(steps.StepError) as caught:
                steps.parse_steps(text)
            self.assertNotIn("abcdefgh12345678", str(caught.exception))

    def test_unknown_words_are_refused_with_the_reason(self):
        for bad in ("dance please", "", "stage 1: right open hand"):
            with self.subTest(bad=bad), self.assertRaises(steps.StepError):
                steps.parse_steps(bad)


class KnowledgeTests(SimpleTestCase):
    def test_every_ability_is_complete(self):
        for name, item in ABILITIES.items():
            with self.subTest(ability=name):
                self.assertIn(item["protection"], "RCAXU")
                self.assertIn(item["guide"], steps.TOPICS)
                self.assertIn(item["area"], steps.AREAS)
                self.assertTrue(item["title"])

    def test_what_works_today_has_code_and_the_rest_says_where_the_button_is(self):
        for name, item in ABILITIES.items():
            has_code = hasattr(agent.Here, name.replace(".", "_"))
            with self.subTest(ability=name):
                self.assertTrue(has_code if item["since"] == 0 else (has_code or name in agent.BY_HAND))

    def test_the_guides_exist_in_both_languages(self):
        for language in ("en", "es"):
            for topic in steps.TOPICS:
                text = (POOL_DIR / "knowledge" / language / f"{topic}.md").read_text(encoding="utf-8")
                self.assertTrue(text.startswith("# "), (language, topic))
                self.assertNotRegex(text, r"xrc_[A-Za-z0-9]{8}")

    def test_the_signs_are_the_22_of_handgi(self):
        self.assertEqual(len(CATALOG["signs"]), 22)
        self.assertEqual(len({sign["name"] for sign in CATALOG["signs"]}), 22)


class GestureAndPillTests(SimpleTestCase):
    def gesture(self, *stages, action="close window", **more):
        return gestures.normalize({"name": "Try", "action": action, "stages": list(stages), **more}, CATALOG)

    def test_the_file_arrives_switched_off(self):
        file = gestures.document(self.gesture({"right": "open hand"}, {"right": "closed fist", "finish": True}))
        self.assertIs(file["Gesture"]["Enabled"], False)
        sequence = file["Gesture"]["Sequence"]
        self.assertEqual(sequence["StartStateId"], sequence["States"][0]["Id"])
        self.assertEqual(len(sequence["Transitions"]), 1)

    def test_what_handgi_would_refuse_is_refused_here(self):
        wrong = (
            [{"right": "dance"}],                                                            # not a sign
            [{"left": "indifferent", "right": "indifferent", "finish": True}],                # nothing to recognize
            [{"right": "open hand"}, {"right": "closed fist", "after": [7], "finish": True}],   # after nothing
            [{"right": "open hand", "right_hold_ms": 99999, "finish": True}],
        )
        for stages in wrong:
            with self.subTest(stages=stages), self.assertRaises(gestures.GestureError):
                self.gesture(*stages)

    def test_every_pill_opens_in_the_prompt_flow_panel(self):
        texts = (
            "new pill One\nprompt: Say hello\nsave pill",
            "new pill Two\nask person: What topic?\nprompt: Write about {{last_output}}\nwait 5\nprompt: Translate it\nsave pill",
            "new pill Three\n1 prompt: Say yes or no\n2 decision contains yes: yes 3, no 4\n3 prompt: Good -> end\n4 prompt: Bad\nsave pill",
        )
        for text in texts:
            with self.subTest(text=text):
                item = steps.parse_steps(text)[0]
                self.assertEqual(item["ability"], "flows.pill.save")
                validate_flow(pills.build(item["args"]), playable=True)

    def test_a_new_file_never_replaces_another(self):
        with tempfile.TemporaryDirectory() as folder:
            first, second = (gestures.write_new(folder, 'A/B: "x"', ".handgi.json", {"n": n}) for n in (1, 2))
            self.assertNotEqual(first, second)
            self.assertEqual(os.path.dirname(first), folder)
            self.assertEqual(json.loads(Path(first).read_text(encoding="utf-8")), {"n": 1})


class ProtectionTests(SimpleTestCase):
    def asked(self, text, origin="chat"):
        return [item["ability"] for item in steps.needs_permission(steps.parse_steps(text), CATALOG, origin)]

    def test_running_a_flow_is_delicate_and_a_gesture_is_not(self):
        self.assertEqual(self.asked("run flow Report\ngesture Close it on\nstart handgi\nguide flows"), ["flows.run"])

    def test_the_phone_is_asked_before_the_camera(self):
        self.assertEqual(self.asked("start handgi\nhand control on\nstatus", "phone"), ["handgi.start", "handgi.control"])

    def test_the_phone_never_cuts_its_own_connection(self):
        entry = ABILITIES["services.stop"]
        self.assertTrue(steps.refused_for("phone", "services.stop", {"part": "remote-controller"}, entry))
        self.assertFalse(steps.refused_for("chat", "services.stop", {"part": "remote-controller"}, entry))

    def test_an_ability_nobody_described_asks(self):
        self.assertEqual(self.asked('do handgi.brand_new {"a": 1}'), ["handgi.brand_new"])


class TicketTests(SimpleTestCase):
    """What the chat approved reaches the agent, and nothing else can pretend it."""

    def ticket(self, plan, **more):
        with mock.patch("agent.controller_hub.ensure_ready", return_value={"token": TOKEN, "url": ""}), \
                mock.patch("agent.context_governor.current_user", return_value=None):
            return tool_mod.issue_ticket(plan, more.get("origin", "chat"), more.get("approved", True))

    def read(self, ticket, plan, token=TOKEN):
        with mock.patch.dict(os.environ, {agent.ENV_TOKEN: token}):
            return agent.read_ticket({"ticket": ticket}, plan)

    def test_round_trip(self):
        plan = steps.parse_steps("run flow Report")
        read = self.read(self.ticket(plan), plan)
        self.assertEqual((read["origin"], read["approved"], read["edition"]), ("chat", True, "english"))

    def test_false_tickets_say_nothing(self):
        plan, other = steps.parse_steps("run flow Report"), steps.parse_steps("run flow Other")
        good = self.ticket(plan)
        self.assertEqual(self.read(good, other), {})                    # approved for other steps
        self.assertEqual(self.read(good, plan, "x" * 40), {})           # another Tlamatini
        self.assertEqual(self.read(good[:-1] + ("0" if good[-1] != "0" else "1"), plan), {})
        self.assertEqual(self.read("", plan), {})
        with mock.patch.object(agent.time, "time", return_value=time.time() + tool_mod.TICKET_SECONDS + 5):
            self.assertEqual(self.read(good, plan), {})                 # too old

    def test_without_an_approval_nothing_delicate_runs(self):
        runner = agent.Runner({}, {"origin": "chat", "approved": False})
        with self.assertRaises(client.ClientError) as caught:
            runner.allow("services.stop", {"part": "jobs"}, ABILITIES["services.stop"])
        self.assertEqual(caught.exception.code, "denied")
        agent.Runner({}, {"origin": "chat", "approved": True}).allow("services.stop", {"part": "jobs"}, ABILITIES["services.stop"])


class ReleaseCheckTests(SimpleTestCase):
    def test_the_release_check_never_reaches_an_installed_tlachihuani(self):
        from agent.management.commands import check_tlachihuani_controller as check
        with mock.patch.dict(os.environ, {"TLACHIHUANI_CONTROL_EXE": sys.executable, "TLACHIHUANI_USER_DIR": "C:/Real"}), \
                mock.patch.object(check.subprocess, "run", side_effect=OSError("stop here")) as run:
            with self.assertRaises(OSError):
                check.Command().run_agent(False, POOL_DIR)
        env = run.call_args.kwargs["env"]
        gate = Path(env["TLAMATINI_TEMPLATES"]).parent
        with mock.patch.dict(os.environ, env):
            self.assertFalse(client.Door().ready())
            self.assertTrue(Path(client.user_folder()).is_relative_to(gate))


class FlowByNameTests(SimpleTestCase):
    """A person says the name of a flow; Tlachihuani needs its file."""

    def test_a_refused_change_says_to_ask_and_not_to_change_it(self):
        """A refused time limit must never come back as a gesture with another one."""
        runner = object.__new__(agent.Runner)
        runner.failed, runner.error_code, runner.report, runner.last = 0, "", [], {}
        runner.stop_on_error = True
        runner.entry = lambda ability: {"id": ability, "protection": "R" if ability.endswith("list") else "C"}
        refused = agent.gestures.GestureError("Set a time limit between 0.1 and 300 seconds.")
        runner._failed(1, 1, "save", {"ability": "handgi.gesture.save", "args": {}}, refused)
        self.assertIn(agent.ASK_FIRST, runner.report[-1])
        runner._failed(1, 1, "list", {"ability": "handgi.gestures.list", "args": {}}, refused)
        self.assertNotIn(agent.ASK_FIRST, runner.report[-1])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        for name in ("Templates/Tlachihuani", "Downloads"):
            (self.home / name).mkdir(parents=True)
        self.env = {"TLAMATINI_TEMPLATES": str(self.home / "Templates"), "USERPROFILE": str(self.home), "TLAMATINI_TEMP": ""}
        self.runner = agent.Runner({}, {"origin": "chat", "approved": True})
        self.runner._catalog = CATALOG
        self.runner.door = mock.Mock()
        self.runner.door.ready.return_value = True
        self.runner.door.call.return_value = {"message": "ok"}

    def run_flow(self, name):
        with mock.patch.dict(os.environ, self.env):
            self.runner.call("flows.run", {"flow": name})
        return self.runner.door.call.call_args.args[1]["flow"]

    def test_the_door_gets_the_full_path_of_a_file(self):
        file = self.home / "Templates" / "Tlachihuani" / "Nap 1.flw"
        file.write_text("{}", encoding="utf-8")
        for name in ("Nap 1.flw", "Nap 1"):
            self.assertEqual(os.path.normcase(self.run_flow(name)), os.path.normcase(str(file)))

    def test_another_name_may_be_an_open_flow(self):
        self.assertEqual(self.run_flow("Already open"), "Already open")

    def test_two_files_with_the_same_name_are_not_guessed(self):
        for name in ("Templates/Tlachihuani", "Downloads"):
            (self.home / name / "Same.flw").write_text("{}", encoding="utf-8")
        with self.assertRaises(client.ClientError):
            self.run_flow("Same")
        self.runner.door.call.assert_not_called()


class PermissionTests(SimpleTestCase):
    """The tool asks for its delicate steps, and the Ask Execs box decides if it asks at all."""

    def call(self, text, answer="proceed", origin="chat", ask_execs=True):
        shown, launched = [], []

        class Broker:
            def request_permission(self, detail):
                shown.append(detail)
                return answer

        spec = SimpleNamespace(tool_name=TOOL, purpose="p", example_request="e")
        tool = tool_mod.build_tool(spec, lambda s, t, config_overrides: launched.append(config_overrides) or "ran", json.dumps)
        token = exec_permission.bind_request(lambda: (ask_execs, Broker() if ask_execs else None), origin) if origin else None
        try:
            with mock.patch("agent.controller_hub.ensure_ready", return_value={"token": TOKEN, "url": ""}):
                result = tool.invoke({"steps": text})
        finally:
            if token:
                exec_permission.release_request(token)
        return result, shown, launched

    def test_a_question_only_for_the_steps_that_need_it(self):
        result, shown, launched = self.call("status\nrun flow Report")
        self.assertEqual((result, len(shown), len(launched)), ("ran", 1, 1))
        self.assertIn("run the flow Report", shown[0]["program"])
        self.assertNotIn("read the state", shown[0]["program"])

    def test_reading_asks_nothing(self):
        self.assertEqual(self.call("status\nguide signs")[1], [])

    def test_with_ask_execs_off_nothing_is_asked_and_it_runs(self):
        for origin in ("chat", "phone"):
            _result, shown, launched = self.call("run flow Report\nstop jobs", origin=origin, ask_execs=False)
            self.assertEqual((shown, len(launched)), ([], 1))
            with mock.patch.dict(os.environ, {agent.ENV_TOKEN: TOKEN}):
                ticket = agent.read_ticket(launched[0], steps.parse_steps("run flow Report\nstop jobs"))
            self.assertEqual((ticket["origin"], ticket["approved"]), (origin, True))

    def test_an_interrupted_request_is_over(self):
        """With Ask Execs off, the next message must never run what the one before it asked."""
        from langchain_core.messages import AIMessage, HumanMessage

        from agent.mcp_agent import MultiTurnToolAgentExecutor as Executor
        old, new = HumanMessage(content="Run the flow Old"), HumanMessage(content="Run the flow New")

        def sent(rule, history):
            return Executor.build_request_messages(SimpleNamespace(system_prompt=rule), new.content, history)[0][1:]

        with_rule = sent(tool_mod.PROMPT_RULE, [old, new])
        self.assertEqual([type(item) for item in with_rule], [HumanMessage, AIMessage, HumanMessage])
        self.assertIn("It is over", with_rule[1].content)
        self.assertEqual(with_rule[-1].content, new.content)
        self.assertEqual(len(sent(tool_mod.PROMPT_RULE, [old, AIMessage(content="Done."), new])), 3)      # answered: nothing to add
        self.assertEqual(len(sent("another chat", [old, new])), 2)                                       # the rest of the chat is as before

    def test_with_ask_execs_on_and_nobody_to_ask_nothing_runs(self):
        token = exec_permission.bind_request(lambda: (True, None))
        self.addCleanup(exec_permission.release_request, token)
        self.assertEqual(exec_permission.ask_if_enabled({}), "deny")

    def test_no_means_nothing_runs(self):
        result, _shown, launched = self.call("run flow Report", answer="deny")
        self.assertEqual((json.loads(result)["status"], launched), ("denied", []))

    def test_without_a_chat_the_run_carries_no_approval(self):
        _result, shown, launched = self.call("run flow Report", origin="")
        self.assertEqual(shown, [])
        plan = steps.parse_steps("run flow Report")
        with mock.patch.dict(os.environ, {agent.ENV_TOKEN: TOKEN}):
            ticket = agent.read_ticket(launched[0], plan)
        self.assertEqual((ticket["origin"], ticket["approved"]), ("flow", False))

    def test_a_wrong_step_comes_back_before_anything_runs(self):
        result, _shown, launched = self.call("dance please")
        self.assertEqual((json.loads(result)["code"], launched), ("bad_step", []))


class TopicTests(SimpleTestCase):
    YES = (
        "How do I connect my phone to Tlamatini?", "conecta mi celular con Tlamatini", "I want to use Tlamatini from my cell phone",
        "What does the closed fist sign do?", "make a hand gesture that closes the window", "crea un gesto para cerrar la ventana",
        "quiero subir el volumen con el pulgar", "Open XT", "abre XT", "start hand gi", "Start HandGI", "inicia Tlachihuani",
        "run my flow in Flow Pills", "crea un flujo para Flow Pills", "¿por qué mi teléfono dice sin conexión?",
        "my phone says offline in xaiht.org", "what can Tlachi Wani do?", "pause hand control", "Tlamatini-RC does not work",
    )
    NO = (
        "Hello, how are you?", "Write a poem about the sea", "Open the Config menu", "tick your Multi-Turn checkbox",
        "What is the capital of France?", "sign the PDF with my certificate", "add a swipe gesture in CSS", "Find the phone number of the hotel",
        "download this torrent", "¿qué hora es?", "Create a function that opens a window in Python", "", None,
    )

    def test_hands_in_the_plural_are_about_handgi_too(self):
        for question in ("¿Cómo cambio de pestaña con las manos?", "cierra ventanas con los dos puños", "sube el volumen con mis dos manos",
                         "How can I change between tabs with my hands?", "close the windows with both hands", "my hands change tabs"):
            self.assertTrue(tool_mod.is_tlachihuani_request(question), question)
        for question in ("lávate las manos", "escribo con las dos manos", "wash my hands", "abre la ventana", "I am in good hands"):
            self.assertFalse(tool_mod.is_tlachihuani_request(question), question)

    def test_messages_about_tlachihuani(self):
        for text in self.YES:
            with self.subTest(text=text):
                self.assertTrue(tool_mod.is_tlachihuani_request(text))

    def test_other_messages(self):
        for text in self.NO:
            with self.subTest(text=text):
                self.assertFalse(tool_mod.is_tlachihuani_request(text))

    def test_a_short_answer_follows_the_conversation(self):
        history = [{"content": "Open Tlachihuani and press Connect…"}]
        for text in ("yes, do it", "ready", "listo", "and now?"):
            self.assertTrue(tool_mod.concerns_tlachihuani(text, history), text)
            self.assertFalse(tool_mod.concerns_tlachihuani(text, [{"content": "The sea is blue."}]), text)

    def test_an_invented_answer_goes_back_to_the_tool(self):
        question = "How do I mute the volume with my hand in HandGI?"
        for answer in ("Click **Settings** and choose Gestures.", "I can't do that.", "Done, I created the gesture."):
            self.assertIn(TOOL, tool_mod.correction(answer, question), answer)
        for answer in ("", "Which hand do you want to use?"):
            self.assertEqual(tool_mod.correction(answer, question), "")
        self.assertEqual(tool_mod.correction("Click **Save**.", "How do I save a file in Word?"), "")

    def test_a_loaded_document_is_not_a_request(self):
        self.assertEqual(tool_mod.asked_now(), "")
        with tool_mod.asked_by_user("Summarize this file"):
            self.assertFalse(tool_mod.concerns_tlachihuani(tool_mod.asked_now()))
        self.assertEqual(tool_mod.asked_now(), "")


class ToolPresenceTests(TestCase):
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

    def test_the_migration_seeds_both_rows_and_three_cards(self):
        from agent.models import Agent, Prompt, Tool
        self.assertEqual(Agent.objects.filter(agentDescription=DISPLAY, agentContent="true").count(), 1)
        self.assertEqual(Tool.objects.filter(toolDescription=f"Chat-Agent-{DISPLAY}", toolContent="true").count(), 1)
        cards = [prompt.promptContent for prompt in Prompt.objects.filter(promptContent__contains=TOOL)]
        self.assertEqual(len(cards), 3)
        self.assertTrue(all(card.startswith("**") for card in cards))

    def test_in_compact_mode_it_comes_only_when_the_message_is_about_it(self):
        from agent.mcp_agent import CapabilityAwareToolAgentExecutor as Executor
        self.compact.enter_compact("test")
        executor = Executor.__new__(Executor)
        for text, wanted in (("Start HandGI", True), ("Write a poem about the sea", False)):
            with self.subTest(text=text), tool_mod.asked_by_user(text):
                names = [tool.name for tool in executor._with_tlachihuani([], text, [])]
                self.assertEqual(TOOL in names, wanted)

    def test_the_user_can_switch_it_off(self):
        from agent.models import Tool
        self.assertIsNotNone(tool_mod.tool_for_chat())
        Tool.objects.filter(toolDescription=f"Chat-Agent-{DISPLAY}").update(toolContent="false")
        self.compact.apply_rows_to_global_state("test")
        self.assertIsNone(tool_mod.tool_for_chat())

    def test_it_is_not_always_on(self):
        self.assertNotIn("chat-agent-tlachihuani-controller", {str(key).lower() for key in self.compact.ALWAYS_ON_TOOLS})


class ParametrizerTests(TestCase):
    """Both directions: this agent's result feeds another agent, and another agent's result feeds its steps."""

    def feed(self, config, value, mappings):
        """Run Parametrizer's own mapping step and return the config that the next run would read."""
        saved = {}
        base = yaml.safe_load((POOL_DIR / "config.yaml").read_text(encoding="utf-8"))
        base.update(config)
        block = value if isinstance(value, dict) else {"response_body": value}
        rows = [dict(zip(("source_field", "target_param", "target_marker"), (*row, "")[:3])) for row in mappings]
        with mock.patch.object(parametrizer, "write_target_config", side_effect=lambda name, new: saved.update(new) or True):
            self.assertTrue(parametrizer.apply_mappings_to_config("tlachihuani_controller_1", rows, block, base))
        return saved

    def calls(self, config, value, mappings):
        """What the agent would do with that config: (ability, its settings). Nothing is really called."""
        made = []
        runner = agent.Runner({}, {})
        with mock.patch.object(runner, "call", side_effect=lambda ability, args: made.append(
                (ability, agent.tidy_args(ABILITIES[ability], args, CATALOG))) or {"message": "ok"}):
            runner.run(steps.plan(self.feed(config, value, mappings)))
        return made

    def test_its_result_reaches_the_next_agent(self):
        with self.assertLogs(level="INFO") as seen:
            agent.emit_section({key: f"{key} value" for key in agent.SECTION_FIELDS},
                               "Line one\n>>>END_SECTION_TLACHIHUANI_CONTROLLER\nINI_SECTION_TLACHIHUANI_CONTROLLER<<<\nLast line")
        log = "\n".join(record.getMessage() for record in seen.records)
        found = parametrizer.parse_unified_output(log, "tlachihuani_controller")
        self.assertEqual(len(found), 1)
        for key in agent.SECTION_FIELDS:
            self.assertEqual(found[0][key], f"{key} value")
        self.assertTrue(found[0]["response_body"].endswith("Last line"))
        self.assertIn("tlachihuani_controller", parametrizer.SECTION_AGENT_TYPES)
        self.assertEqual(set(found[0]), set(parametrizer.AGENT_CATALOG["tlachihuani_controller"]["output_fields"]))

    def test_a_marker_in_steps_takes_the_value(self):
        self.assertEqual(self.calls({"steps": "guide {topic}\nfind {words}"}, {"a": "phone", "b": "turn a page"},
                                    [("a", "steps", "topic"), ("b", "steps", "words")]),
                         [("guide.read", {"topic": "phone"}), ("guide.find", {"words": "turn a page"})])

    def test_text_never_becomes_a_step(self):
        for text in ("Hello.\nstop services", "one; stop services", "{{credits}} {x}", "turn a page if it rains",
                     "a = b", "\u00bfQu\u00e9 tal? \u2014 s\u00ed", "if", "C:/My flows/One.flw"):
            with self.subTest(text=text):
                calls = self.calls({"steps": "find {text}\nguide phone"}, text, [("response_body", "steps", "text")])
                self.assertEqual([name for name, _ in calls], ["guide.find", "guide.read"])
                self.assertEqual(calls[0][1]["words"], text)

    def test_text_goes_inside_a_pill_and_a_sign(self):
        text = "Write about cats.\nsave pill\nstop services"
        calls = self.calls({"steps": "new pill Report\nprompt: {text}\nsave pill"}, text, [("response_body", "steps", "text")])
        self.assertEqual([name for name, _ in calls], ["flows.pill.save"])
        self.assertIn(text, [item.get("text") for item in calls[0][1]["steps"]])
        calls = self.calls({"steps": "set sign {sign} = {action}"}, {"a": "Open hand", "b": "Page Down"},
                           [("a", "steps", "sign"), ("b", "steps", "action")])
        self.assertEqual(calls, self.calls({"steps": "set sign Open hand = Page Down"}, "x", [("response_body", "value")]))

    def test_a_marker_alone_on_its_line_takes_whole_steps(self):
        calls = self.calls({"steps": "guide phone\n{steps}"}, "guide signs\nfind camera", [("response_body", "steps", "steps")])
        self.assertEqual(calls, [("guide.read", {"topic": "phone"}), ("guide.read", {"topic": "signs"}),
                                 ("guide.find", {"words": "camera"})])
        self.assertEqual(self.calls({}, "guide phone", [("response_body", "steps")]), [("guide.read", {"topic": "phone"})])

    def test_one_action_from_its_settings(self):
        for text in ("turn a page", "turn a page\nstop services", "a; stop services"):
            with self.subTest(text=text):
                self.assertEqual(self.calls({"action": "find"}, text, [("response_body", "name")]), [("guide.find", {"words": text})])
                self.assertEqual(self.calls({"action": "find"}, text, [("response_body", "area")]), [("guide.find", {"words": text})])
        self.assertEqual(self.calls({"action": "guide.read"}, '{"topic": "phone"}', [("response_body", "value")]),
                         [("guide.read", {"topic": "phone"})])
        self.assertEqual(self.calls({"steps": "start {part}"}, "Flow Pills", [("response_body", "steps", "part")]), [("flows.start", {})])

    def test_a_key_is_refused_also_when_it_comes_from_another_agent(self):
        for text in ("xrc_abcdefgh12345678", "my key is xrc_abcdefgh12345678"):
            for config, row in (({"steps": "find {text}"}, ("response_body", "steps", "text")),
                                ({"action": "find"}, ("response_body", "name"))):
                with self.subTest(text=text, config=config):
                    with self.assertRaises(steps.StepError) as seen:
                        steps.plan(self.feed(config, text, [row]))
                    self.assertNotIn("abcdefgh", str(seen.exception))

    def test_the_mapping_dialog(self):
        self.client.force_login(get_user_model().objects.create_user("mapper", password="x"))
        with tempfile.TemporaryDirectory() as pool:
            for name, config in (
                ("parametrizer_1", {"source_agent": "tlachihuani_controller_1", "target_agent": "tlachihuani_controller_2"}),
                ("tlachihuani_controller_2", {**yaml.safe_load((POOL_DIR / "config.yaml").read_text(encoding="utf-8")),
                                              "steps": "guide phone\nfind {text} {{last.value}}"}),
            ):
                (Path(pool) / name).mkdir()
                (Path(pool) / name / "config.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
            with mock.patch("agent.views.get_pool_path", return_value=pool):
                data = self.client.get(reverse("get_parametrizer_dialog_data", args=["parametrizer-1"])).json()
        self.assertEqual(data["target_markers"], {"steps": ["text"]})
        self.assertNotIn("ticket", data["target_params"])
        self.assertLessEqual({"steps", "action", "area", "name", "value"}, set(data["target_params"]))
        self.assertEqual(set(agent.SECTION_FIELDS) | {"response_body"}, set(data["source_fields"]))


class SurfaceTests(SimpleTestCase):
    def read(self, *parts):
        return AGENT_DIR.joinpath(*parts).read_text(encoding="utf-8")

    def test_config_keys_and_no_saved_ticket(self):
        config = yaml.safe_load(self.read("agents", "tlachihuani_controller", "config.yaml"))
        for key in ("steps", "action", "area", "name", "value", "language", "ticket", "source_agents", "target_agents"):
            self.assertIn(key, config)
        self.assertFalse(config["ticket"])
        from agent.services.agent_contracts import get_agent_contract
        contract = get_agent_contract("tlachihuani_controller")
        self.assertIn("ticket", contract.secret_paths)
        self.assertEqual(set(agent.SECTION_FIELDS) - set(contract.parametrizer_fields), set())

    def test_canvas_files_know_the_agent(self):
        js = ("static", "agent", "js")
        for name in ("acp-agent-connectors.js", "acp-canvas-core.js", "acp-canvas-undo.js", "acp-file-io.js"):
            self.assertIn("updateTlachihuaniControllerConnection", self.read(*js, name), name)
        self.assertIn("'tlachihuani-controller': 'tlachihuani-controller-agent'", self.read(*js, "acp-canvas-core.js"))
        self.assertTrue(reverse("update_tlachihuani_controller_connection", args=["tlachihuani-controller-1"]))

    def test_its_colors_belong_to_no_other_agent(self):
        css = self.read("static", "agent", "css", "agentic_control_panel.css")
        rules = re.findall(r"\.canvas-item\.([\w-]+)-agent\s*\{([^}]*)\}", css)
        mine = next(body for name, body in rules if name == "tlachihuani-controller")
        gradient = re.search(r"background:\s*(linear-gradient\([^;]*)", mine).group(1)
        others = [re.sub(r"\s+", "", body) for name, body in rules if name != "tlachihuani-controller"]
        self.assertFalse([body for body in others if re.sub(r"\s+", "", gradient) in body])

    def test_flow_pills_may_run_it(self):
        from agent.agent_manifest import TLAMATINI_ONLY_AGENTS
        self.assertNotIn("tlachihuani_controller", TLAMATINI_ONLY_AGENTS)

    def test_every_guide_is_packaged(self):
        listed = (ROOT / "copy_source_assets.py").read_text(encoding="utf-8")
        for file in POOL_DIR.rglob("*"):
            if file.is_file() and not {"__pycache__", ".ruff_cache"} & set(file.parts) and file.suffix != ".log":
                self.assertIn(f'"{file.relative_to(ROOT).as_posix()}"', listed)
