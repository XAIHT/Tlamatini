# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode phase 2: the conversation lane, the Mouth and the streamed answer.

No model, no download and no sound: the lane runs with a fake streaming model, the
Mouth runtime with a tiny stand-in worker that speaks the real wire format, and the
socket with a fake Ear and a fake Mouth. Run in a verified visible foreground console.
"""
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from asgiref.testing import ApplicationCommunicator

from agent import voice_brain
from agent import voice_mode_consumer as consumer
from agent import voice_mode_runtime as runtime
from agent import voice_mode_settings as vms
from agent.test_voice_mode import FakeEar
from agent.voice_speakable import Sentence

AGENT = Path(__file__).resolve().parent


def load_mouth():
    """The Mouth worker as a module, without leaving its folder on this process's path."""
    path = AGENT / "agents/talker/voice_mouth_worker.py"
    spec = importlib.util.spec_from_file_location("voice_mouth_worker_test", path)
    module = importlib.util.module_from_spec(spec)
    saved = list(sys.path)
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = saved
    return module


class FakeStream:
    def __init__(self, owner, pieces):
        self.owner, self.pieces = owner, pieces

    def __iter__(self):
        for piece in self.pieces:
            yield SimpleNamespace(content=piece)

    def close(self):
        self.owner.closed = True


class FakeLLM:
    def __init__(self, pieces):
        self.pieces = pieces
        self.messages = None
        self.closed = False

    def stream(self, messages, config=None):
        self.messages = messages
        return FakeStream(self, self.pieces)


class FakeSpeaker:
    def __init__(self, language="en"):
        self.language = language
        self.calls = []

    def start(self):
        self.calls.append(("start",))

    def say(self, sentence):
        self.calls.append(("say", sentence.text))

    def done(self, stopped=False):
        self.calls.append(("done", stopped))


# ------------------------------------------------------------------ the lane
class LaneTests(unittest.TestCase):
    def test_the_prompt_carries_the_spoken_contract_the_name_and_the_language(self):
        english = voice_brain.system_prompt("Angela", "en", heard="es", now=0)
        self.assertIn("VOICE MODE IS ON", english)
        self.assertIn("You are speaking with Angela.", english)
        self.assertIn("The user is speaking Spanish.", english)
        self.assertIn("Never read code, tables, file paths", english)
        self.assertIn("Multi-Turn box must be on", english)
        spanish = voice_brain.system_prompt("", "es", now=0)
        self.assertIn("EL MODO DE VOZ ESTÁ ACTIVO", spanish)
        self.assertIn("Estás hablando con la persona.", spanish)

    def test_messages_never_repeat_the_question_and_keep_eight_earlier_ones(self):
        from langchain_core.messages import AIMessage, HumanMessage
        history = [HumanMessage(content="old %d" % n) if n % 2 else AIMessage(content="answer %d" % n)
                   for n in range(12)] + [HumanMessage(content="Is Ollama running?")]
        messages = voice_brain.build_messages("Is Ollama running?", name="Angela", history=history, now=0)
        self.assertEqual(messages[0].type, "system")
        self.assertEqual(len(messages), 1 + 8 + 1)
        self.assertEqual(messages[-1].content, "Is Ollama running?")
        self.assertNotEqual(messages[-2].content, "Is Ollama running?")
        self.assertEqual([m.type for m in messages[1:3]], ["ai", "human"])

    def test_loaded_context_passages_are_short_and_named(self):
        store = SimpleNamespace(similarity_search=lambda question, k: [
            SimpleNamespace(page_content="alpha " * 400, metadata={"source": "C:\\docs\\plan.md"}),
            SimpleNamespace(page_content="beta", metadata={})])
        passages = voice_brain.passages_from(SimpleNamespace(vector_store=store), "plan?")
        self.assertEqual([source for source, _ in passages], ["plan.md", ""])
        self.assertLessEqual(len(passages[0][1]), voice_brain.PASSAGE_CHARS)
        self.assertEqual(voice_brain.passages_from(None, "plan?"), [])
        broken = SimpleNamespace(vector_store=SimpleNamespace(similarity_search=lambda q, k: 1 / 0))
        self.assertEqual(voice_brain.passages_from(broken, "plan?"), [])
        self.assertIn("plan.md: alpha", voice_brain.system_prompt("", "en", passages, now=0))

    def test_thinking_is_lowered_to_what_the_model_publishes(self):
        def plan(thinks=True, values=()):
            return SimpleNamespace(facts=SimpleNamespace(thinks=thinks, thinking_values=list(values)))
        self.assertIsNone(voice_brain.voice_think(plan(thinks=False)))
        self.assertIs(voice_brain.voice_think(plan(values=())), False)
        self.assertIs(voice_brain.voice_think(plan(values=(True, False))), False)
        self.assertEqual(voice_brain.voice_think(plan(values=("low", "medium", "high"))), "low")
        self.assertIsNone(voice_brain.voice_think(plan(values=("medium", "high"))))

    def test_each_sentence_is_spoken_as_soon_as_it_is_written(self):
        llm = FakeLLM(["Yes, Angela, Ollama is ", "running with two models loaded. ", "It answered", " quickly."])
        speaker = FakeSpeaker()
        text = voice_brain.answer("Is Ollama running?", name="Angela", speaker=speaker, config={}, llm=llm)
        self.assertEqual(text, "Yes, Angela, Ollama is running with two models loaded. It answered quickly.")
        self.assertEqual(speaker.calls, [
            ("start",), ("say", "Yes, Angela, Ollama is running with two models loaded."),
            ("say", "It answered quickly."), ("done", False)])
        self.assertTrue(llm.closed)
        self.assertEqual(llm.messages[-1].content, "Is Ollama running?")

    def test_a_cancelled_answer_stops_and_still_says_done(self):
        llm = FakeLLM(["First sentence of a long answer here. ", "Second one never arrives. "])
        speaker = FakeSpeaker()
        with patch("agent.cancellation.is_run_cancelled", side_effect=[False, True]):
            text = voice_brain.answer("Tell me", user_id=1, run_epoch=5, speaker=speaker, config={}, llm=llm)
        self.assertEqual(text, "First sentence of a long answer here.")
        self.assertEqual(speaker.calls[-1], ("done", True))
        self.assertTrue(llm.closed)

    def test_an_empty_answer_is_said_honestly(self):
        speaker = FakeSpeaker("es")
        text = voice_brain.answer("¿Hola?", name="Ángela", speaker=speaker, config={}, llm=FakeLLM(["", ""]))
        self.assertIn("no encontré las palabras", text)
        self.assertEqual([call[0] for call in speaker.calls], ["start", "say", "done"])

    def test_a_broken_speaker_never_costs_the_written_answer(self):
        class Broken(FakeSpeaker):
            def say(self, sentence):
                raise RuntimeError("socket gone")
        text = voice_brain.answer("Hi", speaker=Broken(), config={},
                                  llm=FakeLLM(["The written answer survives every time. "]))
        self.assertEqual(text, "The written answer survives every time.")

    def test_warming_makes_no_model_call_in_tests(self):
        with patch.dict(os.environ, {"TLAMATINI_NO_AUDIO": "1"}):
            self.assertFalse(voice_brain.prewarm({"chained-model": "qwen2.5:latest"}))


# ----------------------------------------------------------------- the frames
class SpeechFrameTests(unittest.TestCase):
    def test_speech_frames_round_trip_and_are_not_microphone_frames(self):
        frame = vms.pack_speech_frame(3, 1, 7, b"\x01\x00\x02\x00")
        self.assertEqual(vms.parse_speech_frame(frame), (3, 1, 7, b"\x01\x00\x02\x00"))
        with self.assertRaises(ValueError):
            vms.parse_audio_frame(frame)
        with self.assertRaises(ValueError):
            vms.parse_speech_frame(vms.pack_audio_frame(1, 0, 1, b"\x00\x00"))


# ------------------------------------------------------------------ the Mouth
class MouthWorkerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mouth = load_mouth()

    def test_only_female_voices_and_a_male_voice_is_refused_never_replaced(self):
        self.assertEqual(self.mouth.female_voice("kokoro", "af_bella"), "af_bella")
        self.assertEqual(self.mouth.female_voice("kokoro", "ef_dora"), "ef_dora")
        self.assertEqual(self.mouth.female_voice("supertonic", "F3"), "F3")
        for engine, voice in (("kokoro", "am_adam"), ("kokoro", "em_alex"), ("supertonic", "M1"), ("kokoro", "")):
            with self.assertRaises(self.mouth.MaleVoiceForbiddenError):
                self.mouth.female_voice(engine, voice)
        for voices in (self.mouth.KOKORO_VOICES, self.mouth.SUPERTONIC_VOICES):
            for voice in voices.values():
                self.mouth.female_voice("kokoro" if "_" in voice else "supertonic", voice)

    def test_a_modest_computer_keeps_cores_for_the_interface(self):
        self.assertEqual(self.mouth.threads_for(4), 2)
        self.assertEqual(self.mouth.threads_for(1), 1)
        self.assertEqual(self.mouth.threads_for(22), 4)
        with patch.dict(os.environ, {"TLAMATINI_VOICE_PROFILE": '{"cores": 4, "gpu": false}'}):
            self.assertEqual(self.mouth.machine(), {"cores": 4, "gpu": False, "injected": True})

    def test_every_engine_speaks_at_the_same_loudness(self):
        import numpy as np
        quiet = np.sin(np.linspace(0, 200, 4800)).astype(np.float32) * 0.01
        pcm, envelope = self.mouth.prepare(np, quiet, 24000)
        samples = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768
        self.assertEqual(len(samples), 4800)
        self.assertAlmostEqual(20 * np.log10(np.sqrt(np.mean(samples ** 2))), self.mouth.TARGET_DB, delta=0.5)
        self.assertEqual(len(envelope), 10)                     # 0.2 s in 20 ms steps
        self.assertEqual(max(envelope), 1.0)
        self.assertEqual(self.mouth.prepare(np, np.zeros(0), 24000), (b"", []))

    def test_without_model_files_or_when_asked_it_reports_no_neural_voice(self):
        plan = {"cores": 4, "gpu": None, "injected": False}
        with patch.dict(os.environ, {"TLAMATINI_VOICE_ENGINE": ""}):
            engine, problems, threads = self.mouth.choose_engine(None, plan)
            self.assertEqual((engine, threads), (None, 2))
            self.assertIn("not on this computer", problems[0])
            with tempfile.TemporaryDirectory() as tmp:
                engine, problems, _ = self.mouth.choose_engine(Path(tmp) / "missing", plan)
            self.assertIsNone(engine)
        with patch.dict(os.environ, {"TLAMATINI_VOICE_ENGINE": "none"}):
            engine, problems, _ = self.mouth.choose_engine(None, plan)
        self.assertIsNone(engine)
        self.assertIn("TLAMATINI_VOICE_ENGINE=none", problems[0])

    def test_her_greeting_is_turn_zero_and_is_spoken_unless_it_was_skipped(self):
        import numpy as np
        sound = np.sin(np.linspace(0, 100, 2400)).astype(np.float32) * 0.1
        engine = SimpleNamespace(name="kokoro", voices=dict(self.mouth.KOKORO_VOICES), np=np,
                                 synthesize=lambda text, language, voice, speed: (sound, 24000))
        sent, pcm, finished = [], [], threading.Event()

        def send(event):
            sent.append(event)
            if event.get("event") == "speech_end":
                finished.set()

        mouth = self.mouth.Mouth(send, pcm.append, engine)
        try:
            mouth.control({"action": "speak", "session_id": "s1", "turn_id": 0, "sentence_id": 1,
                           "text": "I'm listening.", "language": "en"})
            self.assertTrue(finished.wait(10), sent)
            self.assertEqual([(e["event"], e["turn_id"]) for e in sent], [("speech", 0), ("speech_end", 0)])
            self.assertTrue(pcm)
            sent.clear()
            finished.clear()
            mouth.control({"action": "cancel", "session_id": "s2", "turn_id": 0})      # Space on the greeting
            for turn, text in ((0, "Hello."), (1, "Paris is the capital.")):
                mouth.control({"action": "speak", "session_id": "s2", "turn_id": turn, "sentence_id": 1,
                               "text": text, "language": "en"})
            self.assertTrue(finished.wait(10), sent)
            self.assertEqual([(e["event"], e["turn_id"]) for e in sent], [("speech", 1), ("speech_end", 1)])
        finally:
            mouth.stop()


FAKE_MOUTH = r'''
import os, socket, sys
sys.path.append(os.environ["VMS_ROOT"])
import voice_mode_settings as vms
connection = socket.create_connection(("127.0.0.1", int(sys.argv[1])))
def send(kind, payload):
    connection.sendall(vms.pack_wire(kind, payload))
send(vms.WIRE_JSON, {"token": os.environ["TLAMATINI_VOICE_TOKEN"]})
send(vms.WIRE_JSON, {"event": "ready", "engine": "kokoro", "device": "cuda",
                     "voices": {"en": "af_bella", "es": "ef_dora"}, "load_ms": 5})
reader = connection.makefile("rb")
while True:
    frame = vms.read_wire(reader)
    if frame is None:
        break
    kind, message = frame
    if message.get("action") == "shutdown":
        break
    if message.get("action") == "speak":
        base = {key: message[key] for key in ("session_id", "turn_id", "sentence_id")}
        send(vms.WIRE_JSON, dict(base, event="speech", rate=24000, samples=4))
        send(vms.WIRE_PCM, b"\x01\x00\x02\x00")
        send(vms.WIRE_PCM, b"\x03\x00\x04\x00")
        send(vms.WIRE_JSON, dict(base, event="speech_end", complete=True))
print("fake mouth stopped", flush=True)
'''


class MouthRuntimeTests(unittest.TestCase):
    def test_the_interpreter_comes_from_the_env_then_phase0_then_the_carried_python(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(runtime, "_phase0_root", return_value=root), \
                    patch.dict(os.environ, {"TLAMATINI_VOICE_PYTHON": ""}):
                self.assertEqual(runtime.voice_python(), (sys.executable, "Tlamatini's Python"))
                gpu = root / "venv_gpu" / "Scripts" / "python.exe"
                gpu.parent.mkdir(parents=True)
                gpu.write_text("", encoding="utf-8")
                self.assertEqual(runtime.voice_python()[0], str(gpu))
            with patch.dict(os.environ, {"TLAMATINI_VOICE_PYTHON": sys.executable}):
                self.assertEqual(runtime.voice_python(), (sys.executable, "TLAMATINI_VOICE_PYTHON"))

    def test_the_models_folder_is_found_never_downloaded(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "kokoro").mkdir()
            with patch.dict(os.environ, {"TLAMATINI_VOICE_MODELS": tmp}):
                self.assertEqual(runtime.voice_models_dir(), Path(tmp))

    def test_a_missing_speaking_worker_is_named(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(runtime, "get_agents_root", return_value=Path(tmp)):
            with self.assertRaisesRegex(RuntimeError, "speaking worker is missing"):
                runtime.mouth_launch()

    def test_tests_stay_silent(self):
        with patch.dict(os.environ, {"TLAMATINI_NO_AUDIO": "1"}):
            with self.assertRaisesRegex(RuntimeError, "Audio is off"):
                runtime.MouthRuntime().begin("s1", lambda e: None, lambda h, p: None)

    def test_sentences_go_out_and_her_audio_comes_back_to_the_right_session(self):
        events, audio, finished = [], [], threading.Event()

        def emit(event):
            events.append(event)
            if event.get("event") == "speech_end":
                finished.set()

        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "fake_mouth.py"
            script.write_text(FAKE_MOUTH, encoding="utf-8")
            mouth = runtime.MouthRuntime()
            launch = (sys.executable, script, {"VMS_ROOT": str(AGENT)})
            with patch.object(runtime, "mouth_launch", return_value=launch), \
                    patch.dict(os.environ, {"TLAMATINI_NO_AUDIO": "0"}):
                try:
                    info = mouth.begin("s1", emit, lambda header, payload: audio.append((header["sentence_id"], payload)))
                    self.assertEqual((info["engine"], info["device"]), ("kokoro", "cuda"))
                    self.assertTrue(mouth.neural)
                    self.assertFalse(mouth.speak("someone-else", 1, 1, "Hi.", "en"))   # not the owner
                    self.assertTrue(mouth.speak("s1", 1, 1, "Hello there.", "en"))
                    self.assertTrue(finished.wait(15), events)
                    self.assertTrue(mouth.live_pids())
                    mouth.end("s1")
                finally:
                    with mouth._state:
                        mouth._keep_warm()          # no idle timer left behind by this test
                    mouth.close()
        self.assertEqual([e["event"] for e in events], ["speech", "speech_end"])
        self.assertEqual(audio, [(1, b"\x01\x00\x02\x00"), (1, b"\x03\x00\x04\x00")])


# ---------------------------------------------------------------- the socket
class FakeMouth:
    NAME = "Mouth"

    def __init__(self):
        self.calls = []
        self.session = None

    def begin(self, session_id, emit, emit_audio, engine="kokoro"):
        self.session = (session_id, emit, emit_audio)
        self.engine = engine
        return {"engine": "kokoro", "device": "cuda", "voices": {"en": "af_bella", "es": "ef_dora"}}

    def speak(self, session_id, turn_id, sentence_id, text, language, speed=1.0):
        self.calls.append(("speak", turn_id, sentence_id, text, language))
        _session, emit, emit_audio = self.session
        header = {"session_id": session_id, "turn_id": turn_id, "sentence_id": sentence_id}
        emit(dict(header, event="speech", rate=24000, samples=2, envelope=[0.5, 1.0]))
        emit_audio(header, b"\x01\x00\x02\x00")
        emit(dict(header, event="speech_end", complete=True))
        return True

    def cancel(self, session_id, turn_id):
        self.calls.append(("cancel", turn_id))

    def end(self, session_id):
        self.calls.append(("end", session_id))


class StreamedAnswerSocketTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.ear, self.mouth = FakeEar(), FakeMouth()
        for target, fake in ((consumer, "ear"), (consumer, "mouth")):
            patcher = patch.object(target, fake, self.ear if fake == "ear" else self.mouth)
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

    async def outputs(self, count):
        return [await self.output() for _ in range(count)]

    async def settle(self):
        """Every input sent before this has been handled once the pong arrives."""
        await self.send(action="ping")
        seen = []
        while True:
            item = await self.output()
            if isinstance(item, dict) and item.get("event") == "pong":
                return seen
            seen.append(item)

    @staticmethod
    def names(items):
        return [item["event"] if isinstance(item, dict) else "audio" for item in items]

    def assert_spoken(self, items, turn, text):
        """Captions in order, her voice in order, each caption before its audio."""
        names = self.names(items)
        self.assertEqual([n for n in names if n in ("answer_start", "sentence", "answer_done")],
                         ["answer_start", "sentence", "answer_done"])
        self.assertEqual([n for n in names if n in ("speech", "audio", "speech_end")],
                         ["speech", "audio", "speech_end"])
        self.assertLess(names.index("sentence"), names.index("speech"))
        found = dict(zip(names, items))
        self.assertEqual((found["answer_start"]["voice"], found["sentence"]["audio"]), ("neural", True))
        self.assertEqual((found["sentence"]["text"], found["answer_done"]["sentences"]), (text, 1))
        self.assertEqual(vms.parse_speech_frame(found["audio"]), (1, 0, turn, b"\x01\x00\x02\x00"))

    async def start_session(self):
        await self.send(action="hello")
        start, ready = await self.outputs(2)
        self.assertEqual((start["event"], ready["event"], ready["voice"]["engine"]), ("starting", "ready", "kokoro"))
        self.assert_spoken(await self.outputs(6), 0, ready["greeting"])
        self.assertEqual(self.mouth.calls[0][:3], ("speak", 0, 1))
        await self.send(action="listen", turn_id=1)
        self.assertEqual(await self.settle(), [])

    async def test_her_greeting_and_answers_stream_with_her_own_voice(self):
        await self.start_session()
        self.ear.say(event="final", turn_id=1, text="Is Ollama running?", language="es")
        self.assertEqual((await self.output())["event"], "final")
        self.assertIsNone(consumer.speaker_for(2))                  # another account: never
        speaker = consumer.speaker_for(1)
        self.assertEqual((speaker.turn_id, speaker.language), (1, "es"))
        speaker.start()
        speaker.say(Sentence("Sí, Ángela, Ollama está funcionando.", "Sí, Ángela, Olama está funcionando."))
        speaker.done()
        self.assert_spoken(await self.outputs(6), 1, "Sí, Ángela, Ollama está funcionando.")
        self.assertEqual(self.mouth.calls[-1], ("speak", 1, 1, "Sí, Ángela, Olama está funcionando.", "es"))

    async def test_skip_stops_her_voice_for_that_answer(self):
        await self.start_session()
        self.ear.say(event="final", turn_id=1, text="Tell me a story", language="en")
        self.assertEqual((await self.output())["event"], "final")
        speaker = consumer.speaker_for(1)
        speaker.start()
        self.assertEqual((await self.output())["event"], "answer_start")
        await self.send(action="skip", turn_id=1)
        self.assertEqual(await self.settle(), [])
        self.assertIn(("cancel", 1), self.mouth.calls)
        speaker.say(Sentence("This sentence is never spoken.", "This sentence is never spoken."))
        speaker.done()
        sentence, done = await self.outputs(2)
        self.assertEqual((sentence["event"], sentence["audio"], done["event"]), ("sentence", False, "answer_done"))
        self.assertEqual([call[0] for call in self.mouth.calls].count("speak"), 1)   # only the greeting


# --------------------------------------------------------------------- wiring
class WiringTests(unittest.TestCase):
    def test_the_page_says_a_turn_was_spoken_and_plays_her_sentences(self):
        init = (AGENT / "static/agent/js/agent_page_init.js").read_text(encoding="utf-8")
        self.assertIn("'voice_mode': this.dataset.voiceMode === 'true'", init)
        page = (AGENT / "static/agent/js/voice_mode.js").read_text(encoding="utf-8")
        for marker in ("case 'answer_start'", "case 'sentence'", "case 'speech_end'", "case 'answer_done'",
                       "onSpeechFrame", "createBufferSource", "action: 'skip'", "awaiting.streamed",
                       "AUDIO_WAIT_MS", "useBrowserVoice()"):
            self.assertIn(marker, page)

    def test_the_chat_routes_spoken_turns_to_the_lane_only_without_multi_turn(self):
        source = (AGENT / "consumers.py").read_text(encoding="utf-8")
        self.assertIn("elif voice_mode and not multi_turn_enabled and self._voice_speaker(broker_key)", source)
        self.assertIn("voice_mode=bool(text_data_json.get('voice_mode', False)) and canvas_explanation is None",
                      source)

    def test_the_reapers_never_touch_the_voice_workers(self):
        for name in ("orphan_reaper.py", "command_watchdog.py"):
            self.assertIn("ear.live_pids() | mouth.live_pids()", (AGENT / name).read_text(encoding="utf-8"))

    def test_the_build_carries_the_lane_and_the_mouth(self):
        repo = AGENT.parents[1]
        build = (repo / "build.py").read_text(encoding="utf-8")
        for module in ("agent.voice_brain", "agent.voice_speakable"):
            self.assertIn('"%s"' % module, build)
            self.assertIn("--hidden-import=%s" % module, build)
        assets = (repo / "build_runtime_assets.py").read_text(encoding="utf-8")
        self.assertIn('"Tlamatini/agent/agents/talker/voice_mouth_worker.py": "agents/talker/voice_mouth_worker.py"',
                      assets)
