# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode day 4 (Phase 3): spoken commands, her own voice for any text ("say"),
listening while she works, Ask Execs by voice and the voice chosen in Config -> Voice Mode.

No model, no microphone and no sound: the session runs with a fake Ear and a fake Mouth,
the Mouth worker's choice with injected machines. The same file runs in both editions.
Run in a verified visible foreground console.
"""
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from asgiref.testing import ApplicationCommunicator

from agent import voice_brain
from agent import voice_mode_consumer as consumer
from agent import voice_mode_runtime as runtime
from agent import voice_mode_settings as vms
from agent.test_voice_brain import FakeMouth, load_mouth
from agent.test_voice_mode_barge import WatchingEar

AGENT = Path(__file__).resolve().parent
REPO = AGENT.parents[1]
LANG = vms.EDITION_LANGUAGE


def read(path):
    return Path(path).read_text(encoding="utf-8")


# ------------------------------------------------------------- the words
class SpokenCommandTests(unittest.TestCase):
    def test_a_whole_stop_is_a_command_in_both_languages(self):
        for text in ("Stop.", "Stop, please.", "Tlamatini, stop!", "Cancel it.", "Never mind.",
                     "Para.", "¡Detente!", "Cancela, por favor.", "Olvídalo."):
            with self.subTest(text=text):
                self.assertEqual(vms.spoken_command(text), "stop")

    def test_be_quiet_and_repeat(self):
        for text in ("Be quiet.", "Stop talking.", "Wait a second.", "Cállate.", "Un momento."):
            with self.subTest(text=text):
                self.assertEqual(vms.spoken_command(text), "hush")
        for text in ("Repeat that.", "Can you say that again?", "What did you say?", "¿Qué dijiste?",
                     "Repítelo, por favor.", "Otra vez."):
            with self.subTest(text=text):
                self.assertEqual(vms.spoken_command(text), "repeat")

    def test_a_verb_and_its_pronoun_written_apart(self):
        # The visible test of 2026-12-04: "Repítelo." was written down as "repite lo".
        for text, command in (("repite lo", "repeat"), ("Repite lo, por favor.", "repeat"),
                              ("Cancela lo.", "stop"), ("Olvida lo.", "stop"), ("Deten lo.", "stop")):
            with self.subTest(text=text):
                self.assertEqual(vms.spoken_command(text), command)
        for text in ("Haz lo.", "Ejecuta lo.", "Permite lo."):
            with self.subTest(text=text):
                self.assertEqual(vms.yes_no(text), "yes")
        self.assertEqual(vms.yes_no("Cancela lo."), "no")
        self.assertIsNone(vms.spoken_command("Para mañana necesito un informe."))

    def test_a_sentence_that_only_contains_the_word_is_a_message(self):
        for text in ("Stop the music in the kitchen.", "Can you repeat the experiment with water?",
                     "Wait until the build finishes and then tell me.", "Para mañana necesito un informe.",
                     "Okay.", "Please.", ""):
            with self.subTest(text=text):
                self.assertIsNone(vms.spoken_command(text))
        self.assertEqual(vms.spoken_command("Goodbye, Tlamatini."), "goodbye")


class YesNoTests(unittest.TestCase):
    def test_clear_answers_to_her_question(self):
        for text in ("Yes.", "Yes, go ahead.", "Sure, run it.", "Okay.", "Sí.", "Sí, hazlo.",
                     "Claro que sí.", "Adelante."):
            with self.subTest(text=text):
                self.assertEqual(vms.yes_no(text), "yes")
        for text in ("No.", "No, don't.", "Don't run it.", "Stop.", "No, gracias.", "Cancélalo.", "Nunca."):
            with self.subTest(text=text):
                self.assertEqual(vms.yes_no(text), "no")

    def test_anything_unclear_is_asked_again(self):
        for text in ("Maybe later.", "Yes, no, I don't know.", "Yes, but don't run it.", "What tool?",
                     "Hmm.", "", "Yes, please run every test in the whole repository again."):
            with self.subTest(text=text):
                self.assertIsNone(vms.yes_no(text))


class VoiceChoiceTests(unittest.TestCase):
    def test_every_choice_names_a_speaking_worker_engine(self):
        self.assertEqual(vms.VOICES, ("auto", "processor", "orpheus", "browser"))
        self.assertEqual(vms.VOICE_ENGINES, {"auto": "kokoro", "processor": "supertonic",
                                             "orpheus": "orpheus", "browser": "none"})
        self.assertEqual(vms.validate_settings({"voice": "processor"})["voice"], "processor")
        for bad in ("leo", "kokoro", "", None):
            with self.subTest(voice=bad), self.assertRaises(ValueError):
                vms.validate_settings({"voice": bad})


# ------------------------------------------------------- the speaking worker
class MouthVoiceChoiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mouth = load_mouth()

    def test_without_a_graphics_card_the_default_is_the_browser_voice(self):
        # Angela, 2026-12-04: her processor voice is slower than speech on a modest computer,
        # so it is only used when chosen.
        plan = {"cores": 4, "gpu": False, "injected": True}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"TLAMATINI_VOICE_ENGINE": ""}):
            engine, problems, threads = self.mouth.choose_engine(Path(tmp), plan)
        self.assertIsNone(engine)
        self.assertEqual(threads, 2)
        self.assertIn("NVIDIA", problems[0])

    def test_a_choice_that_fails_is_named_and_an_unknown_one_is_refused(self):
        plan = {"cores": 4, "gpu": True, "injected": True}
        with patch.dict(os.environ, {"TLAMATINI_VOICE_ENGINE": "orpheus"}), \
                patch.object(self.mouth, "OrpheusEngine", side_effect=RuntimeError("Ollama is not running\nmore")):
            engine, problems, _ = self.mouth.choose_engine(None, plan)
        self.assertIsNone(engine)
        self.assertEqual(problems, ["Orpheus: Ollama is not running"])
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"TLAMATINI_VOICE_ENGINE": "male"}):
            engine, problems, _ = self.mouth.choose_engine(Path(tmp), plan)
        self.assertIsNone(engine)
        self.assertIn("male", problems[0])

    def test_orpheus_tokens_become_snac_codes_in_whole_frames(self):
        raw = "".join("<custom_token_%d>" % (10 + (i % 7) * 4096 + i) for i in range(15))
        codes = self.mouth.orpheus_codes(raw)
        self.assertEqual(len(codes), 14)                  # two whole frames of seven
        self.assertEqual(codes[:3], [0, 1, 2])
        self.assertEqual(self.mouth.orpheus_codes("<custom_token_5> no audio here"), [])

    def test_orpheus_says_english_only(self):
        stub = SimpleNamespace(languages=("en",))
        with self.assertRaises(self.mouth.LanguageNotSpokenError):
            self.mouth.OrpheusEngine.synthesize(stub, "Hola.", "es", "tara", 1.0)


class MouthRuntimeVoiceTests(unittest.TestCase):
    def test_orpheus_gets_ollama_and_the_talker_model(self):
        env = runtime.orpheus_env({"ollama_base_url": "http://ollama:11434", "talker_model": "orpheus-x",
                                   "talker_voice": "leah", "ollama_token": "t0ken"})
        self.assertEqual(env, {"TLAMATINI_ORPHEUS_URL": "http://ollama:11434", "TLAMATINI_ORPHEUS_MODEL": "orpheus-x",
                               "TLAMATINI_ORPHEUS_VOICE": "leah", "TLAMATINI_ORPHEUS_TOKEN": "t0ken"})
        self.assertNotIn("TLAMATINI_ORPHEUS_TOKEN", runtime.orpheus_env({}))

    def test_the_chosen_voice_reaches_the_worker_and_a_developer_override_wins(self):
        with patch.dict(os.environ, {"TLAMATINI_VOICE_ENGINE": ""}), \
                patch.object(runtime, "orpheus_env", return_value={"TLAMATINI_ORPHEUS_URL": "http://o"}):
            _executable, script, env = runtime.mouth_launch("orpheus")
            self.assertEqual(script.name, "voice_mouth_worker.py")
            self.assertEqual(env["TLAMATINI_VOICE_ENGINE"], "orpheus")
            self.assertEqual(env["TLAMATINI_ORPHEUS_URL"], "http://o")
            self.assertEqual(runtime.mouth_launch("supertonic")[2]["TLAMATINI_VOICE_ENGINE"], "supertonic")
            self.assertNotIn("TLAMATINI_ORPHEUS_URL", runtime.mouth_launch("none")[2])
        with patch.dict(os.environ, {"TLAMATINI_VOICE_ENGINE": "kokoro-cpu"}):
            self.assertEqual(runtime.mouth_launch("orpheus")[2]["TLAMATINI_VOICE_ENGINE"], "kokoro-cpu")

    def test_a_different_voice_restarts_the_speaking_worker(self):
        mouth = runtime.MouthRuntime()
        restarts = []
        with patch.dict(os.environ, {"TLAMATINI_NO_AUDIO": "0"}), \
                patch.object(runtime.voice_packs, "package_dirs", return_value=[]), \
                patch.object(mouth, "ensure_ready", lambda: None), \
                patch.object(mouth, "_keep_warm", lambda: None), \
                patch.object(mouth, "_restart", lambda: restarts.append(mouth.engine)):
            mouth.connection = object()               # a worker is running, with Kokoro
            try:
                mouth.begin("s1", print, print, "kokoro")
                self.assertEqual(restarts, [])
                mouth.begin("s2", print, print, "supertonic")
                self.assertEqual((restarts, mouth.engine), (["kokoro"], "supertonic"))
                mouth.begin("s3", print, print, "supertonic")
                self.assertEqual(restarts, ["kokoro"])
            finally:
                mouth.connection = None


# ------------------------------------------------------------- the session
class Phase3SocketTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.ear, self.mouth = WatchingEar(), FakeMouth()
        for name, fake in (("ear", self.ear), ("mouth", self.mouth)):
            patcher = patch.object(consumer, name, fake)
            patcher.start()
            self.addCleanup(patcher.stop)
        warm = patch.object(voice_brain, "prewarm", return_value=False)     # never a model call
        warm.start()
        self.addCleanup(warm.stop)
        consumer._LIVE["consumer"] = None
        self.socket = ApplicationCommunicator(consumer.VoiceModeConsumer.as_asgi(), {
            "type": "websocket", "path": "/ws/voice-mode/",
            "user": SimpleNamespace(is_authenticated=True, pk=1, first_name="Angela", username="angela"),
            "headers": [(b"origin", b"http://localhost:8000"), (b"host", b"localhost:8000")]})
        await self.socket.send_input({"type": "websocket.connect"})
        self.assertEqual((await self.socket.receive_output(timeout=2))["type"], "websocket.accept")

    async def asyncTearDown(self):
        try:
            await self.socket.send_input({"type": "websocket.disconnect", "code": 1000})
            await self.socket.wait(timeout=2)
        except Exception:
            pass
        consumer._LIVE["consumer"] = None

    async def send(self, **data):
        await self.socket.send_input({"type": "websocket.receive", "text": json.dumps(data)})

    async def output(self):
        output = await self.socket.receive_output(timeout=2)
        self.assertEqual(output["type"], "websocket.send", output)
        return json.loads(output["text"]) if output.get("text") is not None else output["bytes"]

    async def settle(self):
        """Every input sent before this has been handled once the pong arrives."""
        await self.send(action="ping")
        seen = []
        while True:
            item = await self.output()
            if isinstance(item, dict) and item.get("event") == "pong":
                return seen
            seen.append(item)

    async def until(self, event):
        seen = []
        while True:
            item = await self.output()
            seen.append(item)
            if isinstance(item, dict) and item.get("event") == event:
                return seen

    @staticmethod
    def events(items, name=None):
        found = [item for item in items if isinstance(item, dict)]
        return [item for item in found if item.get("event") == name] if name else found

    async def start(self):
        """Hello, then her greeting (turn 0) in her own voice: 3 captions + 3 of her voice."""
        await self.send(action="hello")
        for _ in range(8):
            await self.output()
        self.assertEqual(await self.settle(), [])
        self.session = self.ear.session[0]

    async def heard(self, turn, text):
        await self.send(action="listen", turn_id=turn)
        self.assertEqual(await self.settle(), [])
        self.ear.say(event="final", turn_id=turn, text=text, language=LANG)
        final = await self.output()
        self.assertEqual((final["event"], final["turn_id"]), ("final", turn))
        return final

    async def test_a_whole_command_is_marked_and_yes_or_no_is_read(self):
        await self.start()
        final = await self.heard(1, "Stop, please.")
        self.assertEqual((final["command"], final["goodbye"], final["answer"]), ("stop", False, "no"))
        final = await self.heard(2, "Tell me a story about a fox.")
        self.assertEqual((final["command"], final["answer"]), (None, None))
        final = await self.heard(3, "Yes, go ahead.")
        self.assertEqual((final["command"], final["answer"]), (None, "yes"))
        final = await self.heard(4, "Goodbye, Tlamatini.")
        self.assertEqual((final["command"], final["goodbye"]), ("goodbye", True))

    async def test_an_answer_turn_tells_the_ear_one_short_word_counts(self):
        # The visible test of 2026-12-04: a quick Spanish "Sí." was dropped as too short.
        await self.start()
        await self.send(action="listen", turn_id=1, answer=True)
        await self.send(action="listen", turn_id=2)
        self.assertEqual(await self.settle(), [])
        listens = [call for call in self.ear.calls if call[0] == "listen"]
        self.assertEqual(listens, [("listen", self.session, 1, "answer"), ("listen", self.session, 2)])

    async def test_she_says_a_text_as_a_turn_of_its_own(self):
        await self.start()
        await self.send(action="say", turn_id=1, text="First sentence. Second sentence.", kind="answer")
        seen = await self.until("answer_done")
        seen += await self.settle()
        start = self.events(seen, "answer_start")[0]
        self.assertEqual((start["turn_id"], start["kind"], start["voice"]), (1, "answer", "neural"))
        said = " ".join(item["text"] for item in self.events(seen, "sentence"))
        self.assertEqual(said, "First sentence. Second sentence.")
        self.assertTrue([call for call in self.mouth.calls if call[0] == "speak" and call[1] == 1])
        self.assertTrue(self.events(seen, "speech_end"))
        # Her next turn and your next words follow it, never reuse it.
        await self.send(action="say", turn_id=1, text="Again.")
        self.assertEqual((await self.output())["event"], "rejected")
        await self.send(action="listen", turn_id=2)
        self.assertEqual(await self.settle(), [])
        self.assertIn(("listen", self.session, 2), self.ear.calls)

    async def test_a_say_that_is_not_ahead_or_says_nothing_is_refused(self):
        await self.start()
        for bad in ({"turn_id": 0, "text": "Hi."}, {"turn_id": "1", "text": "Hi."}, {"turn_id": 1, "text": "   "},
                    {"turn_id": 5000, "text": "Hi."}):
            with self.subTest(bad=bad):
                await self.send(action="say", **bad)
                self.assertEqual((await self.output())["event"], "rejected")
        await self.send(action="say", turn_id=1, text="Hi.", kind="poem")      # an unknown kind is an answer
        self.assertEqual(self.events(await self.until("answer_start"), "answer_start")[0]["kind"], "answer")

    async def test_saying_rests_the_listening_ear(self):
        await self.start()
        await self.send(action="listen", turn_id=1)
        self.assertEqual(await self.settle(), [])
        before = len(self.ear.calls)
        await self.send(action="say", turn_id=2, text="Here it is again.", kind="repeat")
        seen = await self.until("answer_done")
        self.assertEqual(self.events(seen, "answer_start")[0]["kind"], "repeat")
        self.assertIn(("pause", self.session), self.ear.calls[before:])

    async def test_yes_over_her_question_answers_it_and_over_an_answer_it_is_mm_hm(self):
        await self.start()
        await self.send(action="say", turn_id=1, text="May I run Executer? Please say yes or no.", kind="question")
        await self.until("answer_done")
        await self.settle()
        await self.send(action="watch", turn_id=1)
        self.assertEqual(await self.settle(), [])
        self.assertIn(("watch", self.session, 1), self.ear.calls)
        self.ear.say(event="barge_start", turn_id=1)
        self.assertEqual(await self.output(), {"event": "barge", "phase": "pause", "turn_id": 1})
        self.ear.say(event="barge_short", turn_id=1, token=1, text="Yes.", language=LANG, stats=[])
        self.assertEqual(await self.output(), {"event": "interrupt", "turn_id": 1, "new_turn_id": 2,
                                               "reason": "short"})
        self.assertEqual(self.ear.calls[-1], ("barge_take", self.session, 1))
        # The same "yes" over an ordinary answer only says "go on".
        await self.send(action="say", turn_id=3, text="Once upon a time there was a fox.", kind="answer")
        await self.until("answer_done")
        await self.settle()
        await self.send(action="watch", turn_id=3)
        self.assertEqual(await self.settle(), [])
        self.ear.say(event="barge_short", turn_id=3, token=2, text="Yes.", language=LANG, stats=[])
        self.assertEqual(await self.output(), {"event": "barge", "phase": "resume", "turn_id": 3,
                                               "reason": "backchannel"})

    async def test_while_she_works_stop_and_steering_never_take_the_turn(self):
        await self.start()
        await self.heard(1, "Find the largest log file.")
        await self.send(action="watch", turn_id=1, thinking=True)
        self.assertEqual(await self.settle(), [])
        self.assertIn(("hold", self.session, 1), self.ear.calls)
        self.ear.say(event="barge_start", turn_id=1)
        self.assertEqual(await self.output(), {"event": "thinking_hear", "turn_id": 1})
        self.ear.say(event="barge_short", turn_id=1, token=3, text="Stop.", language=LANG, stats=[])
        self.assertEqual(await self.output(), {"event": "thinking_heard", "turn_id": 1, "text": "Stop.",
                                               "command": "stop"})
        self.assertEqual(self.ear.calls[-1], ("barge_resume", self.session, 3))
        self.ear.say(event="barge_short", turn_id=1, token=4, text="Mm-hmm.", language=LANG, stats=[])
        self.assertEqual(await self.output(), {"event": "thinking_quiet", "turn_id": 1})
        steer = "Only look in the Temp folder."
        self.ear.say(event="barge_short", turn_id=1, token=5, text=steer, language=LANG, stats=[])
        self.assertEqual(await self.output(), {"event": "thinking_heard", "turn_id": 1, "text": steer,
                                               "command": None})
        self.ear.say(event="hold_long", turn_id=1)
        self.assertEqual(await self.output(), {"event": "thinking_heard", "turn_id": 1, "text": "",
                                               "command": None, "long": True})
        self.ear.say(event="barge_in", turn_id=1, reason="long")
        self.assertEqual(await self.settle(), [])          # never an interruption while she works
        self.assertNotIn("barge_take", self.ear.names())

    async def test_her_answer_ends_the_watch_while_she_worked(self):
        await self.start()
        await self.heard(1, "Find the largest log file.")
        await self.send(action="watch", turn_id=1, thinking=True)
        self.assertEqual(await self.settle(), [])
        before = len(self.ear.calls)
        await self.send(action="say", turn_id=2, text="The largest file is app.log.", kind="answer")
        await self.until("answer_done")
        await self.settle()                               # her voice for it arrives after the captions
        self.assertIn(("pause", self.session), self.ear.calls[before:])
        # ...and so does the conversation lane's own answer.
        await self.heard(3, "And the smallest?")
        await self.send(action="watch", turn_id=3, thinking=True)
        self.assertEqual(await self.settle(), [])
        before = len(self.ear.calls)
        consumer.speaker_for(1).start()
        await self.until("answer_start")
        self.assertIn(("pause", self.session), self.ear.calls[before:])

    async def test_the_browser_voice_starts_no_speaking_worker(self):
        await self.send(action="hello", settings={"voice": "browser"})
        seen = await self.until("answer_done")
        ready = self.events(seen, "ready")[0]
        self.assertEqual(ready["voice"], {"engine": "browser", "choice": "browser", "chosen": True})
        self.assertIsNone(self.mouth.session)
        self.assertEqual(self.events(seen + await self.settle(), "speech"), [])

    async def test_her_processor_voice_reaches_the_speaking_worker(self):
        await self.send(action="hello", settings={"voice": "processor"})
        for _ in range(8):
            await self.output()
        self.assertEqual(self.mouth.engine, "supertonic")


# ------------------------------------------------------------- the page
class Phase3PageWiringTests(unittest.TestCase):
    def test_the_page_speaks_any_text_and_listens_while_she_works(self):
        js = read(AGENT / "static/agent/js/voice_mode.js")
        for needle in ("action: 'say'", "thinking: true", "'thinking_heard'", "TlamatiniSteering",
                       "cancelRun", "'tlm:exec-permission'", "TlmExecPermission", "data.command",
                       "sayQueue", "'question'", "answer: !!asking"):
            with self.subTest(needle=needle):
                self.assertIn(needle, js)

    def test_the_permission_dialog_tells_voice_mode_and_takes_a_spoken_answer(self):
        js = read(AGENT / "static/agent/js/agent_page_dialogs.js")
        self.assertIn("'tlm:exec-permission'", js)
        self.assertIn("'tlm:exec-permission-closed'", js)
        self.assertIn("window.TlmExecPermission", js)
        # The spoken answer goes through the buttons' own decision path.
        self.assertIn("_execPermAnswer = function (decision)", js)

    def test_config_has_a_voice_mode_dialog_that_ships(self):
        page = read(AGENT / "templates/agent/agent_page.html")
        self.assertIn('id="config-voice-mode"', page)
        self.assertIn('id="tlm-voice-mode-overlay"', page)
        self.assertLess(page.index("agent/js/voice_mode.js"), page.index("agent/js/voice_mode_config.js"))
        for value in vms.VOICES:
            self.assertIn('name="tlm-voice-mode-voice" value="%s"' % value, page)
        script = read(AGENT / "static/agent/js/voice_mode_config.js")
        self.assertIn("'tlm_voice_mode_v1'", script)
        self.assertIn("language: '%s'" % LANG, script)    # the server's own default language
        self.assertIn("agent/js/voice_mode_config.js", read(REPO / "build_runtime_assets.py"))

    def test_she_does_not_read_the_screen_links_of_an_answer_aloud(self):
        # 2026-12-04 the Spanish D6 read "---Cargar en el canvas: ...---" and "Guardar todos
        # los archivos recibidos" aloud: the chat draws a file she made as a load-in-canvas
        # link and adds a save-all link, and neither was taken out of what she reads.
        js = read(AGENT / "static/agent/js/voice_mode.js")
        spoken = js[js.index("function spokenText("):js.index("function markSpoken(")]
        self.assertIn(".chat-load-canvas-link", spoken)
        self.assertIn(".save-files-anchor", spoken)
        chat = read(AGENT / "static/agent/js/agent_page_chat.js")    # the links still carry those classes
        self.assertIn("classList.add('chat-load-canvas-link')", chat)
        self.assertIn("className = 'save-files-anchor'", chat)

    def test_every_toolbar_box_she_says_aloud_when_it_is_ticked(self):
        # Angela, 2026-12-05: ticking a toolbar box while Voice Mode is on changes how she works, so
        # she says what it does, in her own voice. Multi-Turn makes every answer much slower, so she
        # also says it right after her greeting when it was already ticked.
        js = read(AGENT / "static/agent/js/voice_mode.js")
        words = js[js.index("const T = {"):js.index("const TAIL_MS")]
        page = read(AGENT / "templates/agent/agent_page.html")
        boxes = {"step-by-step-enabled": "stepByStepOn", "multi-turn-enabled": "multiTurnSlow",
                 "exec-report-enabled": "execReportOn", "ask-execs-enabled": "askExecsOn",
                 "acpx-enabled": "acpxOn", "compact-mode-enabled": "compactModeOn",
                 "self-modify-enabled": "selfModifyOn", "internetEnabled": "internetOn"}
        for box, key in boxes.items():
            with self.subTest(box=box):
                self.assertIn("    %s: '" % key, words)             # her words for it
                self.assertIn("['%s', '%s']" % (box, key), js)      # ... said when it is ticked
                self.assertIn('id="%s"' % box, page)                # ... and the box is on the page
        notice = js[js.index("function onBoxesChanged("):js.index("Ask Execs by voice (Phase 3)")]
        for needle in ("sayText(text, 'notice')",
                       "boxesSeen[id] && !before[id]",    # only a box that becomes ticked
                       "item.text !== boxText(id)",       # unticked before she said it: not said
                       "state === 'hearing'",             # your words go first
                       "state === 'starting'",            # before her greeting: right after it
                       "!awaiting.multiTurn"):            # an answer on a turn of its own goes first
            with self.subTest(needle=needle):
                self.assertIn(needle, notice)
        self.assertIn("multiTurn: multiTurnOn()", js)     # each spoken request keeps its lane
        self.assertIn("BOXES.some(item => item[0] === id)", js)    # any box's change is heard
        ready = js[js.index("case 'ready': {"):js.index("case 'voice':")]
        self.assertIn("boxOn('multi-turn-enabled')", ready)       # Multi-Turn: also after the greeting
        self.assertIn("notice", consumer.SAY_KINDS)       # the server speaks a notice in her voice

    def test_her_own_voice_never_plays_under_the_browser_voice(self):
        # Angela, 2026-12-05: ending Voice Mode while she spoke a long answer in her own voice made
        # the browser voice say the goodbye OVER it - two voices at once. The browser voice (the
        # avatar's) has the floor: her own voice yields before it starts, and no sentence of hers
        # starts while it speaks.
        js = read(AGENT / "static/agent/js/voice_mode.js")
        speak = js[js.index("function speak(text, after) {"):js.index("function playerContext(")]
        self.assertLess(speak.index("yieldVoice();"), speak.index("voice.speak(words"))   # hers stops first
        self.assertIn("if (quieted) setTimeout(speakNow, FADE_MS + 20)", speak)   # ... once her fade is over
        self.assertIn("if (reply) pumpReply();", speak)      # an answer that waited goes on after it
        pump = js[js.index("function pumpReply() {"):js.index("function playPcm(")]
        self.assertLess(pump.index("if (speech) return;"), pump.index("playPcm(item, after)"))
        yields = js[js.index("function yieldVoice() {"):js.index("function showTruncated(")]
        for needle in ("reply = null;", "silenceVoice();", "if (!ending) transmit({ action: 'skip'",
                       "stats.yields += 1;", "return sounding;"):
            with self.subTest(needle=needle):
                self.assertIn(needle, yields)
        end = js[js.index("function end(reason, sayGoodbye, message) {"):js.index("function stop(message) {")]
        self.assertIn("speak(bye, () => stop(message))", end)    # the goodbye goes through speak()

    def test_a_click_on_her_portrait_never_adds_a_second_voice(self):
        # Angela, 2026-12-05: in Voice Mode a click on her portrait asked only the browser voice
        # whether she was talking, so the avatar could greet you OVER her own voice. Voice Mode owns
        # the speakers: the click stops her own voice as Space does, or only shows the balloon.
        js = read(AGENT / "static/agent/js/voice_mode.js")
        skip = js[js.index("function skip(byKey = true) {"):js.index("function portraitClick() {")]
        self.assertEqual(skip.count("skippedAt = Date.now();"),             # only Space guards the
                         skip.count("if (byKey) skippedAt = Date.now();"))  # Talk button's click
        portrait = js[js.index("function portraitClick() {"):js.index("function toggleMute() {")]
        for needle in ("if (!isLive()) return '';", "if (!skip(false)) return 'quiet';",
                       "stats.portraitStops += 1;", "return 'stopped';"):
            with self.subTest(needle=needle):
                self.assertIn(needle, portrait)
        self.assertIn("portraitClick,", js[js.index("window.TlmVoiceMode = {"):])
        avatar = read(AGENT / "static/agent/js/avatar.js")
        click = avatar[avatar.index("function onClick(){"):avatar.index("dock.addEventListener('click',onClick);")]
        self.assertLess(click.index("window.TlmVoiceMode.portraitClick()"),   # Voice Mode answers first
                        click.index("window.TLM_VOICE.isSpeaking()"))
        self.assertIn("if(vm==='stopped'){ showBubble(", click)              # her voice stopped: no words
        self.assertLess(click.index("if(vm){ showBubble(phrase); return; }"),  # quiet: the balloon only
                        click.index("announce(null,phrase,0);"))

    def test_voice_mode_owns_the_speakers_while_it_is_on(self):
        # Angela, 2026-12-07: she ticked Self-modify, the avatar began to explain it, and she pressed Talk;
        # Voice Mode, warm, greeted her at once OVER the avatar. Voice Mode's voice is the one that matters:
        # from Talk until it ends the shared voice engine plays nothing else, here or in her other pages.
        engine = read(AGENT / "static/agent/js/voice_runtime.js")
        claim = engine[engine.index("function claim(name"):engine.index("function release(name")]
        self.assertIn("halt('muted', true);", claim)                  # stops at once: page, host, other pages
        self.assertIn("tell({ type: 'claim', owner, ttl: CLAIM_TTL_MS });", claim)
        self.assertIn("setInterval(() => tell({ type: 'claim'", claim)  # ... and says so while it lasts
        plays = engine[engine.index("function mayPlay(item) {"):engine.index("function tell(message)")]
        self.assertIn("if (owner) return item.owner === owner;", plays)
        self.assertIn("return Date.now() >= elsewhereUntil;", plays)
        self.assertIn("if (!mayPlay(item) || listening", engine)      # anyone else's speech is muted
        self.assertIn("&& mayPlay(options)) halt();", engine)         # ... and never cuts hers
        for needle in ("data.type === 'claim'", "} else if (data.type === 'release') elsewhereUntil = 0;",
                       "data.type === 'who' && owner", "tell({ type: 'who' });",
                       "isSpeaking, claim, release,", "get owner()",
                       "window.addEventListener('pagehide', () => { if (owner) release(owner); });"):
            with self.subTest(needle=needle):
                self.assertIn(needle, engine)
        # Narration cut by Voice Mode goes on without voice (a muted sentence is skipped, not cancelled).
        self.assertIn("if (status === 'muted') return 'skip';", read(AGENT / "static/agent/js/interaction_speech.js"))
        js = read(AGENT / "static/agent/js/voice_mode.js")
        paint = js[js.index("function paint(next, text) {"):js.index("function note(text) {")]
        self.assertIn("if (live) window.TLM_VOICE?.claim?.(OWNER); else window.TLM_VOICE?.release?.(OWNER);", paint)
        self.assertLess(paint.index("if (wasLive !== live) {"), paint.index("claim?.(OWNER)"))
        self.assertEqual(js.count("voice.speak("), js.count("{ force: true, owner: OWNER, signal: controller.signal }"))
        start = js[js.index("async function start() {"):js.index("function end(reason, sayGoodbye, message) {")]
        self.assertIn("paint('starting', T.starting);", start)        # the claim: the moment Talk is pressed

    def test_the_avatar_explains_every_box_in_voice_modes_words(self):
        # Angela, 2026-12-07: "uniformize the avatar voice with the rendered voice mode, ... the explanation
        # of when every checkbox is set, not just Self-modify". With Voice Mode off the avatar says a ticked
        # box in the words Voice Mode uses; the server's own "is ON" line is not said a second time.
        js = read(AGENT / "static/agent/js/voice_mode.js")
        settle = js[js.index("function onBoxesChanged("):js.index("Ask Execs by voice (Phase 3)")]
        for needle in ("if (!isLive()) { avatarSays(fresh); return; }", "freshBoxes(before, boxBatch)",
                       "(boxAskedUntil[id] || 0) > now", "else if (settleTimer) return;",
                       "avatar.say(text, 'box:' + id)", "stats.avatarBoxNotices += 1;"):
            with self.subTest(needle=needle):
                self.assertIn(needle, settle)
        self.assertIn("SERVER_BOXES = ['compact-mode-enabled', 'self-modify-enabled']", js)
        self.assertIn("document.addEventListener('tlm:compact-mode-state', () => onBoxesChanged(false));", js)
        self.assertIn("onBoxesChanged(true);", js)
        self.assertIn("boxAsked: id => (boxAskedUntil[id] || 0) > Date.now(),", js)
        start = js[js.index("async function start() {"):js.index("function end(reason, sayGoodbye, message) {")]
        self.assertLess(start.index("freshBoxes(boxesBefore, boxBatch)"), start.index("paint('starting', T.starting);"))
        self.assertLess(start.index("paint('starting', T.starting);"), start.index("sayBoxes();"))
        avatar = read(AGENT / "static/agent/js/avatar.js")
        self.assertIn("window.TlmAvatar={ say:function(text,key){ return announce(key||null,text,1500); } };", avatar)
        message = avatar[avatar.index("function onTlamatiniMessage(message){"):avatar.index("let _hooked=false;")]
        self.assertLess(message.index("if(isBoxConfirmation(text))return;"),
                        message.index("announce('t:'+text.slice(0,80),text,2500);"))
        from agent import constants                                   # the confirmations the server really sends
        for key, phrase in (("MSG_SELF_MODIFY_ON", "self-modify is on:"), ("MSG_COMPACT_ON", "compact mode is on:")):
            with self.subTest(constant=key):
                self.assertIn(phrase, getattr(constants, key).lower())
                self.assertIn("'%s'" % phrase, avatar)

    def test_both_voices_say_every_box_in_the_same_words_and_unticking_is_silent(self):
        # Angela, 2026-12-07: "both must say exactly the same but in its corresponding voice generation's
        # nature" - Voice Mode (her own, rendered voice) and the avatar alone (the browser voice). Both take
        # a box's words from ONE place, boxText(id) -> T[...], so they cannot drift apart, and all eight
        # boxes have words. Unticking says nothing in either voice: the server's own "is OFF" answer to a
        # click on Compact mode or Self-modify stays in the chat, unread, as it does while Voice Mode is on.
        js = read(AGENT / "static/agent/js/voice_mode.js")
        voice_mode = js[js.index("function sayBoxes() {"):js.index("Ask Execs by voice (Phase 3)")]
        avatar_alone = js[js.index("function avatarSays(ids) {"):js.index("function sayBoxes() {")]
        for part, voice in ((voice_mode, "Voice Mode"), (avatar_alone, "the avatar alone")):
            with self.subTest(voice=voice):
                self.assertIn("const text = boxText(id);", part)
        self.assertIn("return entry ? T[entry[1]] : '';", js)
        table = js[js.index("const T = {"):js.index("const BOXES = [")]
        boxes = js[js.index("const BOXES = ["):js.index("const WITH_MULTI_TURN")]
        for box_id, key in (("multi-turn-enabled", "multiTurnSlow"), ("exec-report-enabled", "execReportOn"),
                            ("ask-execs-enabled", "askExecsOn"), ("acpx-enabled", "acpxOn"),
                            ("step-by-step-enabled", "stepByStepOn"), ("compact-mode-enabled", "compactModeOn"),
                            ("self-modify-enabled", "selfModifyOn"), ("internetEnabled", "internetOn")):
            with self.subTest(box=box_id):
                self.assertIn("['%s', '%s']" % (box_id, key), boxes)
                self.assertEqual(table.count("\n    %s: '" % key), 1)
        avatar = read(AGENT / "static/agent/js/avatar.js")
        from agent import constants                                   # the answers the server really sends
        answers = (("MSG_SELF_MODIFY_ON", "self-modify is on:"), ("MSG_COMPACT_ON", "compact mode is on:"),
                   ("MSG_SELF_MODIFY_OFF", "self-modify is off:"), ("MSG_COMPACT_OFF", "compact mode is off:"))
        for key, phrase in answers:
            with self.subTest(constant=key):
                self.assertIn("'%s'" % phrase, avatar)
                # The phrase is in its own answer and in none of the other three.
                self.assertEqual([k for k, _ in answers if phrase in getattr(constants, k).lower()], [key])


class VoiceModeReleaseGateTests(unittest.TestCase):
    def test_the_frozen_build_runs_the_voice_mode_gate_before_packaging(self):
        # Both workers are LOOSE scripts run by the carried Python: only RUNNING them proves they work.
        build = read(REPO / "build.py")
        self.assertIn('"agent.management.commands.check_voice_mode"', build)
        self.assertIn("--hidden-import=agent.management.commands.check_voice_mode", build)
        gate = build.index('run_cmd(["check_voice_mode"]')
        self.assertGreater(gate, build.index('run_cmd(["check_terminater"]'))          # after the terminals gate
        self.assertLess(gate, build.index("# 8d) Rename executable manage -> Tlamatini"))  # before packaging
        self.assertIn("refusing to package the Talk button", build)
        self.assertIn("Tlamatini/agent/management/commands/check_voice_mode.py", read(REPO / "copy_source_assets.py"))

    def test_the_gate_starts_both_workers_and_always_stops_them(self):
        gate = read(AGENT / "management/commands/check_voice_mode.py")
        for needle in ("runtime.ear.ensure_ready()", "runtime.mouth.ensure_ready()", "runtime.ear.close()",
                       "runtime.mouth.close()", "'silero'", "faster_whisper", "4401", "'pong'", "'rejected'"):
            with self.subTest(needle=needle):
                self.assertIn(needle, gate)
        self.assertLess(gate.index("finally:"), gate.index("runtime.ear.close()"))


if __name__ == "__main__":
    unittest.main()
