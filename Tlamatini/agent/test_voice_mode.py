# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode phase 1 regressions. Run in a verified visible foreground console.

No microphone, model download or playback: the Ear's turn taking is tested with
synthetic speech probabilities, the socket with a fake Ear, and the runtime with
a tiny stand-in worker that speaks the real wire format.
"""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from asgiref.testing import ApplicationCommunicator

from agent import voice_mode_consumer as consumer
from agent import voice_mode_runtime as runtime
from agent import voice_mode_settings as vms
from agent.constants import VOICE_MODE_FAREWELL, VOICE_MODE_GREETING, say

AGENT = Path(__file__).resolve().parent
REPO = AGENT.parents[1]


def load_ear():
    path = AGENT / "agents/whisperer/voice_ear_worker.py"
    spec = importlib.util.spec_from_file_location("voice_ear_worker_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read(path):
    return Path(path).read_text(encoding="utf-8")


# --------------------------------------------------------------------- settings
class SettingsAndFramesTests(unittest.TestCase):
    def test_settings_are_complete_bounded_and_strict(self):
        self.assertEqual(vms.validate_settings({}),
                         {"preset": "balanced", "language": vms.EDITION_LANGUAGE, "voice": "auto"})
        self.assertEqual(vms.validate_settings(None)["preset"], "balanced")
        self.assertEqual(vms.validate_settings({"preset": "patient", "language": "auto", "voice": "browser"}),
                         {"preset": "patient", "language": "auto", "voice": "browser"})
        for bad in ({"model": "large"}, {"preset": "instant"}, {"language": "fr"}, ["balanced"],
                    {"voice": "male"}, {"voice": "kokoro-cpu"}):
            with self.assertRaises(ValueError):
                vms.validate_settings(bad)

    def test_hint_is_short_plain_text(self):
        self.assertEqual(vms.clean_hint("Tlamatini,\n\x00 Angela"), "Tlamatini, Angela")
        self.assertEqual(len(vms.clean_hint("x" * 500)), 120)

    def test_browser_frame_round_trip_and_refusals(self):
        pcm = b"\x01\x00" * vms.FRAME_SAMPLES
        frame = vms.pack_audio_frame(7, 140, 3, pcm)
        self.assertEqual(len(frame), vms.HEADER_SIZE + 640)
        self.assertEqual(vms.parse_audio_frame(frame), (7, 140, 3, pcm))
        with self.assertRaises(ValueError):
            vms.parse_audio_frame(b"XX" + frame[2:])
        with self.assertRaises(ValueError):
            vms.parse_audio_frame(frame + b"\x00")          # 16-bit samples only
        with self.assertRaises(ValueError):
            vms.parse_audio_frame(frame[:vms.HEADER_SIZE])  # no audio at all
        with self.assertRaises(ValueError):
            vms.parse_audio_frame(vms.pack_audio_frame(1, 0, 1, b"\x00" * vms.MAX_AUDIO_FRAME))

    def test_wire_round_trip(self):
        import io
        stream = io.BytesIO(vms.pack_wire(vms.WIRE_JSON, {"event": "ready", "vad": "silero"})
                            + vms.pack_wire(vms.WIRE_PCM, b"\x00\x01"))
        self.assertEqual(vms.read_wire(stream), (vms.WIRE_JSON, {"event": "ready", "vad": "silero"}))
        self.assertEqual(vms.read_wire(stream), (vms.WIRE_PCM, b"\x00\x01"))
        self.assertIsNone(vms.read_wire(stream))
        with self.assertRaises(ValueError):
            vms.read_wire(io.BytesIO(b"\x02\x00\x00\x00\x09ab"))   # unknown kind

    def test_word_rules(self):
        for text in ("I want to go to the", "My name is", "Tell me about, ", "Quiero ir a la",
                     "Mi perro se llama", "the thing is, um"):
            self.assertTrue(vms.looks_unfinished(text), text)
        for text in ("Turn on the light.", "What time is it?", "¿Cómo estás?", "Gracias."):
            self.assertFalse(vms.looks_unfinished(text), text)

    def test_phantoms_are_dropped_and_real_thanks_are_kept(self):
        self.assertEqual(vms.phantom_reason("Thank you for watching!"), "phantom")
        self.assertEqual(vms.phantom_reason("  "), "empty")
        self.assertEqual(vms.phantom_reason("la la la", [{"compression_ratio": 3.1}]), "repetition")
        self.assertEqual(vms.phantom_reason("hmm", [{"no_speech_prob": .9, "avg_logprob": -1.4}]), "no_speech")
        self.assertIsNone(vms.phantom_reason("Gracias."))
        self.assertIsNone(vms.phantom_reason("Open the report", [{"compression_ratio": 1.2}]))

    def test_a_padded_short_turn_has_the_stricter_no_words_test(self):
        # Measured 2026-12-04: hum padded with silence -> "¿Qué pasa?" at no-speech 0.60.
        invented = {"no_speech_prob": 0.60, "avg_logprob": -1.57}
        self.assertIsNone(vms.phantom_reason("¿Qué pasa?", [invented]))          # unpadded: as before
        self.assertEqual(vms.phantom_reason("¿Qué pasa?", [dict(invented, padded=True)]), "no_speech")
        self.assertEqual(vms.phantom_reason("Thank you.", [{"no_speech_prob": 0.60, "avg_logprob": -1.35,
                                                            "padded": True}]), "no_speech")
        for heard, nsp, lp in (("Sí", 0.58, -0.54), ("Sí", 0.32, -0.69), ("¡Para!", 0.33, -0.76),
                               ("stop", 0.17, -0.57), ("Claro", 0.24, -1.04)):
            stats = [{"no_speech_prob": nsp, "avg_logprob": lp, "padded": True}]
            self.assertIsNone(vms.phantom_reason(heard, stats), heard)

    def test_goodbye_is_a_whole_utterance(self):
        self.assertTrue(vms.is_goodbye("Goodbye, Tlamatini."))
        self.assertTrue(vms.is_goodbye("Adiós, Tlamatini", "es"))
        self.assertFalse(vms.is_goodbye("Say goodbye to my sister for me"))

    def test_greeting_and_farewell_speak_to_the_user_by_name(self):
        self.assertEqual(say(VOICE_MODE_GREETING, "Angela"), "I'm listening, Angela. Talk to me whenever you like.")
        self.assertNotIn("{name}", say(VOICE_MODE_FAREWELL, ""))


# ----------------------------------------------------------------- end of turn
class EndpointerTests(unittest.TestCase):
    """window_s=0.1: check 0.3 s = 3 windows, cap 0.8 s = 8 windows, min speech 3."""

    def setUp(self):
        self.ear = load_ear()
        self.unfinished = vms.looks_unfinished
        self.ep = self.ear.Endpointer(0.3, 0.8, self.unfinished, window_s=0.1)

    def feed(self, probs):
        actions = []
        for p in probs:
            action = self.ep.feed([p], p)
            if action:
                actions.append(action)
        return actions

    def test_silence_never_starts_a_turn(self):
        self.assertEqual(self.feed([0.0, 0.2, 0.4, 0.1] * 10), [])

    def test_complete_sentence_ends_at_the_words_check(self):
        actions = self.feed([0.9, 0.9])
        self.assertEqual(actions, [("start",)])
        actions = self.feed([0.9] * 5 + [0.0] * 3)
        self.assertEqual(actions[0][0], "trial")
        token = actions[0][1]
        kind, result = self.ep.decoded("trial", token, {"text": "Turn on the light.", "language": "en"})
        self.assertEqual(kind, "final")
        self.assertEqual(result["text"], "Turn on the light.")
        self.assertEqual(result["speech_seconds"], 0.7)

    def test_unfinished_sentence_waits_until_the_cap_and_keeps_the_words(self):
        self.feed([0.9] * 6)
        trial = self.feed([0.0] * 3)[0]
        self.assertIsNone(self.ep.decoded("trial", trial[1], {"text": "I want to go to the"}))
        actions = self.feed([0.0] * 5)                    # silence reaches the cap (8)
        self.assertEqual(actions, [("final", {"text": "I want to go to the", "speech_seconds": 0.6})])

    def test_speaking_again_makes_a_words_check_stale(self):
        self.feed([0.9] * 6)
        old = self.feed([0.0] * 3)[0]
        self.feed([0.9] * 2)                              # the user goes on talking
        self.assertIsNone(self.ep.decoded("trial", old[1], {"text": "Done."}))
        fresh = self.feed([0.0] * 3)[0]
        self.assertEqual(fresh[0], "trial")
        self.assertNotEqual(fresh[1], old[1])

    def test_a_cough_is_dropped(self):
        self.assertEqual(self.feed([0.9, 0.9, 0.0, 0.0, 0.0]), [("start",), ("dropped", "too_short")])
        self.assertFalse(self.ep.active)

    def test_an_answer_to_her_question_may_be_one_short_word(self):
        # Phase 3: a quick "sí" (shorter than a cough's limit) answers her yes-or-no question.
        self.ep = self.ear.Endpointer(0.3, 0.8, self.unfinished, window_s=0.1,
                                      min_speech_s=self.ear.ANSWER_MIN_SPEECH_S)
        actions = self.feed([0.9, 0.9, 0.0, 0.0, 0.0])
        self.assertEqual(actions[0], ("start",))
        self.assertEqual(actions[1][0], "trial")

    def test_a_check_still_being_decoded_at_the_cap_becomes_the_final(self):
        # A slow computer: the words check outlasts check -> cap. The same words are
        # never decoded a second time (on V1 that cost a whole decode on every turn).
        self.feed([0.9] * 6)
        trial = self.feed([0.0] * 3)[0]                   # check issued, no answer yet
        self.assertEqual(self.feed([0.0] * 5), [])        # the cap: no second decode
        self.assertTrue(self.ep.closing)
        self.assertEqual(self.feed([0.9] * 3), [])        # the turn is closed: ignored
        kind, result = self.ep.decoded("trial", trial[1], {"text": "I want to go to the"})
        self.assertEqual((kind, result["text"]), ("final", "I want to go to the"))  # even unfinished
        self.assertEqual(result["speech_seconds"], 0.6)

    def test_at_the_cap_only_the_check_of_the_last_words_counts(self):
        self.feed([0.9] * 6)
        old = self.feed([0.0] * 3)[0]                     # a check of the first words...
        self.feed([0.9] * 2)                              # ...then the user goes on
        new = self.feed([0.0] * 3)[0]
        self.assertEqual(self.feed([0.0] * 5), [])        # the cap, both checks still decoding
        self.assertIsNone(self.ep.decoded("trial", old[1], {"text": "Turn on"}))
        kind, result = self.ep.decoded("trial", new[1], {"text": "Turn on the light"})
        self.assertEqual((kind, result["text"]), ("final", "Turn on the light"))
        self.assertEqual(result["speech_seconds"], 0.8)

    def test_three_minutes_is_the_longest_turn(self):
        # Angela, 2026-12-08: "maybe 3 minutes at most, but not 20-25 seconds" (it was one minute).
        self.assertEqual(vms.MAX_TURN_S, 180.0)
        self.assertEqual(self.ear.MAX_UTTERANCE_S, vms.MAX_TURN_S)
        ep = self.ear.Endpointer(0.3, 0.8, self.unfinished, window_s=1.0)
        actions = [a for a in (ep.feed([1], 0.9) for _ in range(181)) if a]
        self.assertEqual([a[0] for a in actions], ["start", "decode"])
        self.assertEqual(len(actions[-1][1]), 180)          # every second of it is written down

    # ------------------------------------------------ the sound gate (2026-12-08)
    def gated(self):
        """gate 1.5 s = 15 windows; a long request after 1.0 s = 10 windows of speech."""
        self.ep = self.ear.Endpointer(0.3, 0.8, self.unfinished, window_s=0.1, gate_s=1.5, gate_after_s=1.0)
        return self.ep

    def test_a_long_request_is_not_cut_by_a_pause_after_a_finished_sentence(self):
        # Angela's 34-second request was sent after a 0.9 s pause because its last words
        # ("...and a lot of that.") looked finished, and she was still talking.
        ep = self.gated()
        self.feed([0.9] * 12)
        self.assertTrue(ep.gated())
        self.assertEqual(self.feed([0.0] * (ep.gate - 1)), [])   # a pause to think: no check, no end
        self.feed([0.9] * 3)                                      # she goes on
        actions = self.feed([0.0] * ep.gate)                      # the gate's silence closes it
        self.assertEqual([a[0] for a in actions], ["decode"])     # written down once, every word
        kind, result = ep.decoded("final", None, {"text": "Check this. And a lot of that.", "language": "en"})
        self.assertEqual((kind, result["text"]), ("final", "Check this. And a lot of that."))

    def test_with_the_gate_a_short_question_still_ends_at_the_words_check(self):
        ep = self.gated()
        self.feed([0.9] * 6)                                      # 0.6 s: a quick question
        self.assertFalse(ep.gated())
        trial = self.feed([0.0] * 3)[0]
        self.assertEqual(trial[0], "trial")
        kind, result = ep.decoded("trial", trial[1], {"text": "What time is it?", "language": "en"})
        self.assertEqual((kind, result["text"]), ("final", "What time is it?"))

    def test_a_check_begun_before_the_request_grew_long_never_ends_it(self):
        ep = self.gated()
        self.feed([0.9] * 6)
        early = self.feed([0.0] * 3)[0]                           # a words check of the first words...
        self.feed([0.9] * 6)                                      # ...then she goes on: a long request
        self.assertIsNone(ep.decoded("trial", early[1], {"text": "Check this.", "language": "en"}))
        self.assertEqual(self.feed([0.0] * (ep.gate - 1)), [])
        self.assertEqual(self.feed([0.0])[0][0], "decode")

    def test_every_preset_has_a_sound_gate_longer_than_its_cap(self):
        for name, preset in vms.PRESETS.items():
            self.assertGreater(preset["gate"], preset["cap"], name)
        gates = [vms.PRESETS[name]["gate"] for name in ("snappy", "balanced", "patient")]
        self.assertEqual(gates, sorted(set(gates)))
        self.assertEqual(vms.PRESETS[vms.DEFAULTS["preset"]]["gate"], 3.5)   # Whisperer's sound gate
        self.assertLess(vms.GATE_AFTER_S, 10.0)                  # long after a few seconds, not tens

    def test_a_turn_longer_than_one_whisper_window_is_written_down_with_timestamps(self):
        import numpy as np
        asked = []

        class Model:
            def transcribe(self, audio, **options):
                asked.append(options["without_timestamps"])
                return iter(()), SimpleNamespace(language="en")

        recognizer = self.ear.Recognizer(None, {"threads": 1}, lambda code: None)
        recognizer._load = lambda: (Model(), "base", "cpu")
        for seconds in (10, 30, 40, 180):
            recognizer.transcribe(np.zeros(seconds * vms.SAMPLE_RATE, dtype=np.float32), "en")
        self.assertEqual(asked, [True, True, False, False])


# ------------------------------------------------------------- machine profile
class MachineProfileTests(unittest.TestCase):
    """The machine is asked once; a test injects the hardware it does not have."""

    def setUp(self):
        self.ear = load_ear()

    def inject(self, value):
        return patch.dict(os.environ, {self.ear.PROFILE_ENV: value})

    def test_a_small_machine_is_planned_small_and_keeps_a_core_free(self):
        self.assertEqual(self.ear.plan_profile(4, 8.0, False),
                         {"cores": 4, "ram_gb": 8.0, "gpu": False, "small": True, "threads": 3})
        big = self.ear.plan_profile(22, 15.5, True)
        self.assertEqual((big["small"], big["threads"]), (False, 4))
        self.assertTrue(self.ear.plan_profile(16, 8.0, True)["small"])      # 8 GB is small
        self.assertEqual(self.ear.plan_profile(1, None, False)["threads"], 1)

    def test_an_injected_machine_is_read_and_anything_else_is_ignored_out_loud(self):
        with self.inject('{"cores": 4, "ram_gb": 8, "gpu": false}'):
            self.assertEqual(self.ear.injected_profile(), {"cores": 4, "ram_gb": 8.0, "gpu": False})
        for bad in ("V1", "[4]", '{"cores": "many"}', '{"cores": null}', "not json"):
            printed = io.StringIO()
            with self.inject(bad), contextlib.redirect_stdout(printed):
                self.assertEqual(self.ear.injected_profile(), {}, bad)
            self.assertIn("ignored an unreadable", printed.getvalue(), bad)
        with patch.dict(os.environ):
            os.environ.pop(self.ear.PROFILE_ENV, None)
            self.assertEqual(self.ear.injected_profile(), {})

    def test_the_injected_machine_wins_and_its_workers_are_lowered(self):
        has_card = SimpleNamespace(detect_cuda=lambda: True)
        with self.inject('{"cores": 4, "ram_gb": 8, "gpu": false}'), patch("psutil.Process") as process:
            profile = self.ear.machine_profile(has_card)
        self.assertEqual((profile["cores"], profile["ram_gb"], profile["gpu"]), (4, 8.0, False))
        self.assertEqual((profile["small"], profile["threads"], profile["injected"]), (True, 3, True))
        self.assertEqual(profile["priority"], "below-normal")
        self.assertTrue(process.return_value.nice.called)
        with patch.dict(os.environ), patch("psutil.Process"):
            os.environ.pop(self.ear.PROFILE_ENV, None)
            real = self.ear.machine_profile(SimpleNamespace(detect_cuda=lambda: False))
        self.assertFalse(real["injected"])
        self.assertEqual(real["cores"], os.cpu_count() or 2)

    def test_a_test_machine_without_a_card_recognizes_on_the_processor(self):
        whisperer = SimpleNamespace(__file__=str(AGENT / "agents/whisperer/whisperer.py"),
                                    load_config=lambda path: {"model": "base"},
                                    resolve_local_device=lambda config: ("cuda", "float16"))

        def describe(profile):
            return self.ear.Recognizer(whisperer, profile, notify=lambda code: None).describe()

        self.assertEqual(describe({"injected": True, "gpu": False}), ("base", "cpu", "int8"))
        self.assertEqual(describe({"injected": True, "gpu": True}), ("base", "cuda", "float16"))
        self.assertEqual(describe({"injected": False, "gpu": False}), ("base", "cuda", "float16"))


# --------------------------------------------------------------------- socket
class FakeEar:
    def __init__(self):
        self.calls = []
        self.session = None
        self.fail = None
        self.info = {"vad": "silero", "stt": "faster-whisper:base", "device": "cpu"}

    def begin(self, session_id, settings, hint, emit):
        if self.fail:
            raise RuntimeError(self.fail)
        self.calls.append(("begin", session_id, settings, hint))
        self.session = (session_id, emit)

    def listen(self, session_id, turn_id, answer=False):
        self.calls.append(("listen", session_id, turn_id) + (("answer",) if answer else ()))

    def pause(self, session_id):
        self.calls.append(("pause", session_id))

    def audio(self, session_id, pcm):
        self.calls.append(("audio", session_id, len(pcm)))

    def end(self, session_id):
        self.calls.append(("end", session_id))

    def say(self, **event):
        session_id, emit = self.session
        emit(dict(event, session_id=session_id))

    def names(self):
        return [call[0] for call in self.calls]


class NoMouth:
    """No neural voice in these tests: the page would use the browser voice."""
    NAME = "Mouth"

    def begin(self, session_id, emit, emit_audio, engine="kokoro"):
        raise RuntimeError("no voice in this test")

    def end(self, session_id):
        pass


class VoiceModeSocketTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.ear = FakeEar()
        self.patch = patch.object(consumer, "ear", self.ear)
        self.patch.start()
        self.mouth_patch = patch.object(consumer, "mouth", NoMouth())
        self.mouth_patch.start()
        self.addCleanup(self.mouth_patch.stop)
        consumer._LIVE["consumer"] = None
        self.sockets = []

    async def asyncTearDown(self):
        for socket in self.sockets:
            try:
                await socket.send_input({"type": "websocket.disconnect", "code": 1000})
                await socket.wait(timeout=2)
            except Exception:
                pass
        self.patch.stop()
        consumer._LIVE["consumer"] = None

    async def connect(self, authenticated=True, origin="http://localhost:8000", name="Angela"):
        socket = ApplicationCommunicator(consumer.VoiceModeConsumer.as_asgi(), {
            "type": "websocket", "path": "/ws/voice-mode/",
            "user": SimpleNamespace(is_authenticated=authenticated, pk=1, first_name=name, username="angela"),
            "headers": [(b"origin", origin.encode()), (b"host", b"localhost:8000")]})
        self.sockets.append(socket)
        await socket.send_input({"type": "websocket.connect"})
        first = await socket.receive_output(timeout=2)
        return socket, first

    async def send(self, socket, **data):
        await socket.send_input({"type": "websocket.receive", "text": json.dumps(data)})

    async def frame(self, socket, turn, size=vms.FRAME_SAMPLES * 2):
        await socket.send_input({"type": "websocket.receive",
                                 "bytes": vms.pack_audio_frame(1, 0, turn, b"\x00" * size)})

    async def event(self, socket):
        output = await socket.receive_output(timeout=2)
        self.assertEqual(output["type"], "websocket.send", output)
        return json.loads(output["text"])

    async def settle(self, socket):
        """Every input sent before this has been handled once the pong arrives."""
        await self.send(socket, action="ping")
        while (await self.event(socket))["event"] != "pong":
            pass

    async def ready(self, socket, **hello):
        await self.send(socket, action="hello", hint="Tlamatini, angela", **hello)
        self.assertEqual((await self.event(socket))["event"], "starting")
        ready = await self.event(socket)
        if ready["event"] == "ready":
            # Phase 2: her greeting follows at once as her first spoken answer (turn 0).
            greeting = [await self.event(socket) for _ in range(3)]
            self.assertEqual([e["event"] for e in greeting], ["answer_start", "sentence", "answer_done"])
            self.assertEqual((greeting[1]["text"], greeting[1]["audio"]), (ready["greeting"], False))
        return ready

    async def test_anonymous_and_foreign_origin_are_rejected(self):
        _, anonymous = await self.connect(authenticated=False)
        _, foreign = await self.connect(origin="https://attacker.example")
        self.assertEqual(anonymous["code"], 4401)
        self.assertEqual(foreign["code"], 4403)
        self.assertEqual(self.ear.calls, [])

    async def test_hello_begins_a_session_and_greets_by_name(self):
        socket, first = await self.connect()
        self.assertEqual(first["type"], "websocket.accept")
        ready = await self.ready(socket)
        self.assertEqual(ready["event"], "ready")
        self.assertEqual(ready["greeting"], "I'm listening, Angela. Talk to me whenever you like.")
        self.assertIn("Angela", ready["farewell"])
        self.assertEqual(ready["ear"]["vad"], "silero")
        _, _session, settings, hint = self.ear.calls[0]
        self.assertEqual(settings, {"preset": "balanced", "language": vms.EDITION_LANGUAGE, "voice": "auto"})
        self.assertEqual(hint, "Tlamatini, angela")

    async def test_unknown_settings_never_reach_the_ear(self):
        socket, _ = await self.connect()
        await self.send(socket, action="hello", settings={"model_path": "C:/x"})
        self.assertEqual((await self.event(socket))["event"], "rejected")
        self.assertEqual(self.ear.calls, [])

    async def test_audio_reaches_the_ear_only_while_listening_and_for_this_turn(self):
        socket, _ = await self.connect()
        await self.ready(socket)
        await self.frame(socket, 1)                       # before listen: dropped
        await self.send(socket, action="listen", turn_id=1)
        await self.frame(socket, 1)
        await self.frame(socket, 2)                       # another turn: dropped
        await self.settle(socket)
        self.assertEqual(self.ear.names(), ["begin", "listen", "audio"])
        self.ear.say(event="speech_start", turn_id=1)
        self.assertEqual((await self.event(socket))["event"], "speech_start")
        self.ear.say(event="final", turn_id=1, text=" Open my report. ", language="en",
                     speech_seconds=1.2, decode_ms=310)
        final = await self.event(socket)
        self.assertEqual((final["event"], final["text"], final["goodbye"]), ("final", "Open my report.", False))
        await self.frame(socket, 1)                       # her turn now: dropped
        await self.settle(socket)
        self.assertEqual(self.ear.names().count("audio"), 1)

    async def test_goodbye_and_stale_events(self):
        socket, _ = await self.connect()
        await self.ready(socket)
        await self.send(socket, action="listen", turn_id=1)
        await self.settle(socket)                         # turn 1 is open before the Ear speaks
        self.ear.say(event="final", turn_id=7, text="old turn")        # stale: never shown
        self.ear.say(event="final", turn_id=1, text="Goodbye, Tlamatini.", language="en")
        final = await self.event(socket)
        self.assertEqual((final["text"], final["goodbye"]), ("Goodbye, Tlamatini.", True))

    async def test_turns_only_move_forward(self):
        socket, _ = await self.connect()
        await self.ready(socket)
        await self.send(socket, action="listen", turn_id=1)
        await self.send(socket, action="listen", turn_id=1)
        self.assertEqual((await self.event(socket))["event"], "rejected")
        await self.send(socket, action="listen", turn_id=True)
        self.assertEqual((await self.event(socket))["event"], "rejected")

    async def test_listen_before_hello_is_refused(self):
        socket, _ = await self.connect()
        await self.send(socket, action="listen", turn_id=1)
        self.assertEqual((await self.event(socket))["event"], "rejected")

    async def test_oversized_frame_closes_4413_and_ends_the_session(self):
        socket, _ = await self.connect()
        await self.ready(socket)
        await self.frame(socket, 1, size=vms.MAX_AUDIO_FRAME)
        closed = await socket.receive_output(timeout=2)
        self.assertEqual((closed["type"], closed["code"]), ("websocket.close", 4413))
        self.assertIn("end", self.ear.names())

    async def test_a_flood_closes_4429(self):
        # A three-second allowance keeps this quick and the same on any computer; the real,
        # larger one is in test_voice_mode_barge (held frames are not a flood).
        with patch.object(consumer, "FRAME_AHEAD_S", 3.0):
            socket, _ = await self.connect()
            await self.ready(socket)
            for _ in range(400):
                await self.frame(socket, 1)
            closed = await socket.receive_output(timeout=5)
        self.assertEqual((closed["type"], closed["code"]), ("websocket.close", 4429))

    async def test_a_second_tab_takes_over(self):
        first, _ = await self.connect()
        await self.ready(first)
        second, _ = await self.connect()
        ready = await self.ready(second)
        self.assertEqual(ready["event"], "ready")
        self.assertEqual((await self.event(first))["event"], "taken_over")
        closed = await first.receive_output(timeout=2)
        self.assertEqual((closed["type"], closed["code"]), ("websocket.close", 4409))
        self.assertEqual(self.ear.names(), ["begin", "end", "begin"])
        self.assertIsNotNone(consumer._LIVE["consumer"])

    async def test_an_unavailable_ear_is_reported_and_frees_voice_mode(self):
        self.ear.fail = "faster-whisper is missing"
        socket, _ = await self.connect()
        await self.send(socket, action="hello")
        self.assertEqual((await self.event(socket))["event"], "starting")
        error = await self.event(socket)
        self.assertEqual((error["event"], error["code"]), ("error", "ear_unavailable"))
        self.assertIsNone(consumer._LIVE["consumer"])

    async def test_end_and_disconnect_end_the_session(self):
        socket, _ = await self.connect()
        await self.ready(socket)
        await self.send(socket, action="end")
        self.assertEqual((await self.event(socket))["event"], "ended")
        self.assertEqual(self.ear.names(), ["begin", "end"])
        other, _ = await self.connect()
        await self.ready(other)
        await other.send_input({"type": "websocket.disconnect", "code": 1001})
        await other.wait(timeout=2)
        self.assertEqual(self.ear.names(), ["begin", "end", "begin", "end"])

    async def test_a_lost_ear_ends_listening(self):
        socket, _ = await self.connect()
        await self.ready(socket)
        self.ear.say(event="error", code="ear_lost")
        self.assertEqual((await self.event(socket))["code"], "ear_lost")
        await self.send(socket, action="listen", turn_id=1)
        self.assertEqual((await self.event(socket))["event"], "rejected")


# -------------------------------------------------------------------- runtime
FAKE_EAR = r'''
import json, os, socket, struct, sys
W = struct.Struct("<IB")
def send(sock, obj):
    data = json.dumps(obj).encode("utf-8")
    sock.sendall(W.pack(len(data), 1) + data)
def read(stream):
    head = stream.read(W.size)
    if len(head) < W.size:
        return None
    length, kind = W.unpack(head)
    payload = stream.read(length) if length else b""
    return kind, (json.loads(payload) if kind == 1 else payload)
sock = socket.create_connection(("127.0.0.1", int(sys.argv[1])))
send(sock, {"token": os.environ["TLAMATINI_VOICE_TOKEN"]})
send(sock, {"event": "ready", "vad": "gate", "stt": "faster-whisper:fake", "device": "cpu"})
stream = sock.makefile("rb")
session = None
while True:
    frame = read(stream)
    if frame is None:
        break
    kind, message = frame
    if kind != 1:
        continue
    if message.get("action") == "shutdown":
        break
    if message.get("action") == "begin":
        session = message["session_id"]
        send(sock, {"event": "begun", "session_id": session})
    elif message.get("action") == "listen":
        send(sock, {"event": "final", "session_id": "someone-else", "turn_id": 1, "text": "not yours"})
        send(sock, {"event": "final", "session_id": session, "turn_id": message["turn_id"], "text": "hello"})
print("fake ear stopped", flush=True)
'''


class EarRuntimeTests(unittest.TestCase):
    def test_a_missing_worker_is_named(self):
        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(runtime, "get_agents_root", return_value=Path(tmp)):
            with self.assertRaisesRegex(RuntimeError, "listening worker is missing"):
                runtime.worker_launch()

    def test_token_handshake_and_events_go_only_to_their_session(self):
        events, final = [], threading.Event()

        def emit(event):
            events.append(event)
            if event.get("event") == "final":
                final.set()

        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "fake_ear.py"
            script.write_text(FAKE_EAR, encoding="utf-8")
            ear = runtime.EarRuntime()
            with patch.object(runtime, "worker_launch", return_value=(sys.executable, script)):
                try:
                    ear.begin("s1", {}, "Tlamatini", emit)
                    self.assertEqual(ear.info["vad"], "gate")
                    ear.listen("someone-else", 9)            # not the owner: never sent
                    ear.listen("s1", 1)
                    self.assertTrue(final.wait(15), events)
                    ear.end("s1")
                finally:
                    ear.close()
        self.assertEqual([e["event"] for e in events], ["begun", "final"])
        self.assertTrue(all(e["session_id"] == "s1" for e in events))
        self.assertEqual(events[-1]["turn_id"], 1)


# ------------------------------------------------------------------ carriage
class CarriageTests(unittest.TestCase):
    def test_chat_page_places_talk_between_mic_and_send(self):
        page = read(AGENT / "templates/agent/agent_page.html")
        mic, talk, send = (page.index('id="chat-microphone"'), page.index('id="voice-mode-button"'),
                           page.index('id="chat-message-submit"'))
        self.assertLess(mic, talk)
        self.assertLess(talk, send)
        self.assertIn('id="voice-stage"', page)
        self.assertIn("voice_mode_capture_worklet.js", page)
        self.assertLess(page.index("agent/css/voice_mode.css"), page.index("agent/css/dialog_theme.css"))
        self.assertLess(page.index("agent/js/chat_dictation.js"), page.index("agent/js/voice_mode.js"))

    def test_socket_route_and_logs(self):
        self.assertIn("ws/voice-mode/", read(AGENT / "routing.py"))
        settings = read(AGENT.parent / "tlamatini/settings.py")
        self.assertIn('"agent.voice_mode_runtime"', settings)
        self.assertRegex(settings, r"STATIC_VERSION = .*-voice-mode-\d+'")

    def test_release_carries_every_piece(self):
        build = read(REPO / "build.py")
        for module in ("agent.voice_mode_consumer", "agent.voice_mode_runtime", "agent.voice_mode_settings"):
            self.assertIn(f'"{module}"', build)
        assets = read(REPO / "build_runtime_assets.py")
        for static in ("agent/js/voice_mode.js", "agent/js/voice_mode_capture_worklet.js", "agent/css/voice_mode.css"):
            self.assertIn(f'"{static}"', assets)
        self.assertIn('"Tlamatini/agent/voice_mode_settings.py": "voice_mode_settings.py"', assets)
        self.assertIn('"agents/whisperer/voice_ear_worker.py"', assets)

    def test_the_other_voices_yield_while_voice_mode_is_live(self):
        script = read(AGENT / "static/agent/js/voice_mode.js")
        self.assertIn("window.TlmVoiceMode = {", script)
        self.assertIn("tlm-voice-mode-changed", script)
        self.assertGreaterEqual(read(AGENT / "static/agent/js/avatar.js").count("TlmVoiceMode.isLive()"), 3)
        self.assertIn("TlmVoiceMode?.isLive()", read(AGENT / "static/agent/js/chat_dictation.js"))
        layout = read(AGENT / "static/agent/js/agent_page_layout.js")
        self.assertEqual(len(re.findall(r"'voice-stage'", layout)), 2)


if __name__ == "__main__":
    unittest.main()
