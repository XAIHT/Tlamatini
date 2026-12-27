# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode day 2: talking over her (barge-in), "mm-hm", the answer kept as heard,
Smart Turn and her lips.

No model, no microphone and no sound: the Ear's logic runs on fake probabilities, the
session with a fake Ear and a fake Mouth, the lane with a fake streaming model. The
same file runs in both editions. Run in a verified visible foreground console.
"""
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from asgiref.testing import ApplicationCommunicator
from django.contrib.auth.models import User
from django.test import TestCase

from agent import voice_brain
from agent import voice_mode_consumer as consumer
from agent import voice_mode_runtime as runtime
from agent import voice_mode_settings as vms
from agent.models import AgentMessage
from agent.test_voice_brain import FakeLLM, FakeMouth, FakeSpeaker
from agent.test_voice_mode import FakeEar, load_ear
from agent.voice_speakable import Sentence

AGENT = Path(__file__).resolve().parent
LANG = vms.EDITION_LANGUAGE
MARK = vms.INTERRUPTED_MARK[LANG]
STORY = "Once upon a time there was a fox."


def read(path):
    return Path(path).read_text(encoding="utf-8")


# ------------------------------------------------------------------ settings
class TalkingOverHerSettingsTests(unittest.TestCase):
    def test_every_preset_has_a_smart_turn_pause_and_a_barge_time(self):
        for name, preset in vms.PRESETS.items():
            self.assertLess(preset["turn"], preset["check"], name)
            self.assertLessEqual(preset["barge"], 0.32, name)
        barges = [vms.PRESETS[name]["barge"] for name in ("snappy", "balanced", "patient")]
        self.assertEqual(barges, sorted(set(barges)))        # snappy pauses her soonest, patient last
        # The default pauses her within 300 ms. Measured 2026-12-02: her voice fades out about
        # 70 ms after the barge time (the 32 ms windows, the trip to the page, the 30 ms fade).
        self.assertLessEqual(vms.PRESETS[vms.DEFAULTS["preset"]]["barge"] + 0.1, 0.3)

    def test_mm_hm_lets_her_go_on_and_a_real_word_interrupts(self):
        for text in ("Mm-hmm.", "Yeah.", "Uh-huh", "Okay, sure.", "All right.", "Ajá.", "Sí, claro.", "Mhm"):
            self.assertTrue(vms.is_backchannel(text), text)
        for text in ("Wait.", "No, stop.", "Espera.", "Para, por favor.", "", "yeah yeah yeah yeah yeah"):
            self.assertFalse(vms.is_backchannel(text), text)

    def test_a_quick_aja_written_down_as_as_lets_her_go_on(self):
        # Measured 2026-12-04 (the Spanish endurance run): a quick "ajá" over her answer came
        # out of Whisper as "Ás." and stopped her.
        for text in ("Ás.", "ás", "As."):
            self.assertTrue(vms.is_backchannel(text), text)
        self.assertFalse(vms.is_backchannel("Ás, espera."))

    def test_the_words_written_in_front_of_a_short_sound_are_all_okay_words(self):
        for language, hint in vms.BACKCHANNEL_HINT.items():
            for word in hint.split():
                self.assertTrue(vms.is_backchannel(word), (language, word))

    def test_her_own_words_heard_back_are_an_echo_and_the_users_are_not(self):
        said = [STORY, "It lived in a forest."]
        self.assertTrue(vms.is_self_echo("once upon a time there", said))
        self.assertTrue(vms.is_self_echo("It lived in a forest", said))
        self.assertFalse(vms.is_self_echo("the fox is red", said))      # her words, not her pairs
        self.assertFalse(vms.is_self_echo("a fox", said))               # too short to judge
        self.assertFalse(vms.is_self_echo("once upon a time", []))

    def test_the_saved_answer_keeps_only_what_was_heard(self):
        texts = {1: "Hello, Angela.", 2: STORY, 3: "It lived in a forest."}
        self.assertEqual(vms.heard_text(texts, {1}, (2, 0.5), LANG), "Hello, Angela. Once upon a time " + MARK)
        self.assertEqual(vms.heard_text(texts, {1}, None, LANG), "Hello, Angela. " + MARK)       # cut between two
        self.assertEqual(vms.heard_text(texts, {1}, (2, 0.0), LANG), "Hello, Angela. " + MARK)   # no word yet
        self.assertEqual(vms.heard_text(texts, {1, 2}, (3, 1.0), LANG),
                         f"Hello, Angela. {STORY} It lived in a forest. {MARK}")
        self.assertEqual(vms.heard_text({1: STORY}, set(), None, LANG), MARK)


# ------------------------------------------------------- the Ear: barge-in
class BargeWatchTests(unittest.TestCase):
    """window_s=0.1: barge 0.2 s = 2 windows, a real interruption 0.8 s = 8, its end 0.3 s = 3."""

    def setUp(self):
        self.ear = load_ear()
        self.bw = self.ear.BargeWatch(0.2, window_s=0.1, backchannel_s=0.8, end_s=0.3)

    def feed(self, probs, loud=True):
        return [a for a in (self.bw.feed([p], p, loud) for p in probs) if a]

    def test_her_echo_and_quiet_sounds_never_pause_her(self):
        self.assertEqual(self.feed([0.9] * 10, loud=False), [])
        self.assertEqual(self.feed([0.5, 0.2, 0.0] * 5), [])        # below the barge probability
        self.assertEqual(self.bw.state, "watch")

    def test_a_short_break_inside_the_words_does_not_start_the_count_again(self):
        # Measured 2026-12-02: the closed lips of the "p" in "Espera" are one quiet 32 ms
        # window; counting from zero after it cost Spanish 200 ms.
        self.bw = self.ear.BargeWatch(0.3, window_s=0.1, backchannel_s=0.8, end_s=0.3, gap_s=0.1)
        self.assertEqual(self.feed([0.9]), [])
        self.assertIsNone(self.bw.feed([0.9], 0.9, False))            # the quiet "p": forgiven, not counted
        self.assertEqual(self.feed([0.9, 0.9]), [("pause",)])
        self.assertEqual(self.bw.speech, 3)

    def test_a_longer_break_starts_the_count_again(self):
        self.bw = self.ear.BargeWatch(0.3, window_s=0.1, backchannel_s=0.8, end_s=0.3, gap_s=0.1)
        self.assertEqual(self.feed([0.9, 0.9, 0.0, 0.0, 0.9, 0.9]), [])
        self.assertEqual(self.feed([0.9]), [("pause",)])

    def test_at_her_real_32_ms_windows_balanced_counts_five_and_forgives_two(self):
        bw = self.ear.BargeWatch(vms.PRESETS["balanced"]["barge"])
        self.assertEqual((bw.confirm, bw.gap), (5, 2))

    def test_talking_over_her_pauses_her_then_going_on_interrupts(self):
        self.assertEqual(self.feed([0.0, 0.0, 0.9, 0.9]), [("pause",)])
        actions = self.feed([0.9] * 6)
        self.assertEqual(len(actions), 1)
        kind, windows, speech, silence = actions[0]
        self.assertEqual((kind, speech, silence), ("long", 8, 0))
        self.assertEqual(windows[:2], [[0.0], [0.0]])                 # the first syllable is kept
        self.assertEqual(self.feed([0.9] * 5), [])                    # the Ear has moved on

    def test_a_short_sound_is_written_down_and_going_on_still_interrupts(self):
        self.feed([0.9, 0.9])                                         # her voice pauses
        actions = self.feed([0.9, 0.0, 0.0, 0.0])
        self.assertEqual([(a[0], a[2], a[3]) for a in actions], [("short", 3, 3)])
        self.assertEqual(self.bw.short_speech, 3)
        self.assertEqual(self.feed([0.9]), [])                        # the user goes on after "mm"
        self.assertEqual(self.bw.state, "talking")
        self.assertEqual(self.feed([0.9] * 4)[0][0], "long")

    def test_a_second_short_sound_is_written_down_again(self):
        self.assertEqual([a[0] for a in self.feed([0.9, 0.9, 0.0, 0.0, 0.0])], ["pause", "short"])
        self.assertEqual(self.bw.short_speech, 2)
        self.assertEqual(self.feed([0.9, 0.0, 0.0, 0.0])[0][0], "short")
        self.assertEqual(self.bw.short_speech, 3)

    # ---------------------------------------- while she works: the sound gate (2026-12-08)
    def working(self):
        """The watch while she works: gate 1.5 s = 15 windows, a long message after 1.0 s."""
        self.bw = self.ear.BargeWatch(0.2, window_s=0.1, backchannel_s=180.0, end_s=0.3,
                                      gate_s=1.5, gate_after_s=1.0)
        return self.bw

    def test_while_she_works_long_talk_is_one_message_after_the_sound_gate(self):
        # Angela, 2026-12-08: her words while she worked were thrown away after 30 s, and
        # what was kept came in pieces. Now they are kept up to three minutes, in one piece.
        bw = self.working()
        self.assertEqual(self.feed([0.9, 0.9]), [("pause",)])
        self.feed([0.9] * 10)                                      # past 1.0 s: a long message
        self.assertEqual(self.feed([0.0] * (bw.gate - 1)), [])    # a pause to think: not the end
        self.feed([0.9] * 3)
        actions = self.feed([0.0] * bw.gate)
        self.assertEqual([(a[0], a[2]) for a in actions], [("short", 15)])

    def test_while_she_works_a_quick_stop_is_still_heard_at_once(self):
        bw = self.working()
        self.assertEqual([a[0] for a in self.feed([0.9] * 4 + [0.0] * 3)], ["pause", "short"])
        self.assertEqual(bw.short_speech, 4)

    def test_while_she_works_three_minutes_of_talk_is_kept(self):
        self.assertEqual(self.ear.HOLD_MAX_S, vms.MAX_TURN_S)
        self.assertEqual(vms.MAX_TURN_S, 180.0)


# -------------------------------------------------------- the Ear: Smart Turn
class SmartTurnEndpointerTests(unittest.TestCase):
    """window_s=0.1: Smart Turn after 0.2 s = 2 windows, check 0.5 s = 5, cap 1.0 s = 10."""

    def setUp(self):
        self.ear = load_ear()
        self.sure = True
        self.asked = 0

    def judge(self, windows):
        self.asked += 1
        return self.sure

    def endpointer(self):
        return self.ear.Endpointer(0.5, 1.0, vms.looks_unfinished, window_s=0.1, turn_s=0.2, sure=self.judge)

    @staticmethod
    def feed(ep, probs):
        return [a for a in (ep.feed([p], p) for p in probs) if a]

    def test_sure_it_is_finished_the_words_are_written_down_at_once(self):
        ep = self.endpointer()
        self.feed(ep, [0.9] * 6)
        actions = self.feed(ep, [0.0, 0.0])
        self.assertEqual((actions[0][0], self.asked), ("trial", 1))
        kind, result = ep.decoded("trial", actions[0][1], {"text": "Turn on the light.", "language": "en"})
        self.assertEqual((kind, result["text"], result["speech_seconds"]), ("final", "Turn on the light.", 0.6))

    def test_not_sure_it_waits_for_the_words_check(self):
        self.sure = False
        ep = self.endpointer()
        self.feed(ep, [0.9] * 6)
        self.assertEqual(self.feed(ep, [0.0, 0.0]), [])
        self.assertEqual(self.feed(ep, [0.0] * 3)[0][0], "trial")
        self.assertEqual(self.asked, 1)                               # asked once, never again

    def test_sure_but_unfinished_words_wait_for_the_cap(self):
        ep = self.endpointer()
        self.feed(ep, [0.9] * 6)
        trial = self.feed(ep, [0.0, 0.0])[0]
        self.assertIsNone(ep.decoded("trial", trial[1], {"text": "I want to go to the"}))
        self.assertEqual(self.feed(ep, [0.0] * 3), [])                # no second decode of the same words
        self.assertEqual(self.feed(ep, [0.0] * 5),
                         [("final", {"text": "I want to go to the", "speech_seconds": 0.6})])

    def test_without_smart_turn_nothing_changes(self):
        ep = self.ear.Endpointer(0.5, 1.0, vms.looks_unfinished, window_s=0.1)
        self.assertIsNone(ep.turn)
        self.feed(ep, [0.9] * 6)
        self.assertEqual(self.feed(ep, [0.0] * 4), [])
        self.assertEqual(self.feed(ep, [0.0])[0][0], "trial")

    def test_a_long_request_does_not_ask_smart_turn(self):
        # The sound gate (2026-12-08): only its silence ends a long request.
        ep = self.ear.Endpointer(0.5, 1.0, vms.looks_unfinished, window_s=0.1, turn_s=0.2, sure=self.judge,
                                 gate_s=2.0, gate_after_s=1.0)
        self.feed(ep, [0.9] * 12)
        self.assertEqual(self.feed(ep, [0.0] * (ep.gate - 1)), [])
        self.assertEqual(self.asked, 0)
        self.assertEqual(self.feed(ep, [0.0])[0][0], "decode")

    def test_a_turn_begun_over_her_answer_goes_on_from_its_first_words(self):
        ep = self.endpointer()
        self.assertIsNone(ep.adopt([[0.9]] * 8, 8, 0))
        self.assertTrue(ep.active)
        trial = self.feed(ep, [0.0, 0.0])[0]
        self.assertEqual(trial[:2], ("trial", 8))
        kind, result = ep.decoded("trial", 8, {"text": "Wait, stop.", "language": "en"})
        self.assertEqual((kind, result["text"], result["speech_seconds"]), ("final", "Wait, stop.", 0.8))

    def test_words_already_written_down_over_her_end_the_turn(self):
        ep = self.endpointer()
        self.assertIsNone(ep.adopt([[0.9]] * 5, 5, 3, {"text": "Wait, stop.", "language": "en"}))
        self.assertEqual(self.feed(ep, [0.0]), [])
        kind, result = self.feed(ep, [0.0])[0]
        self.assertEqual((kind, result["text"], result["speech_seconds"]), ("final", "Wait, stop.", 0.5))
        kind, result = self.endpointer().adopt([[0.9]] * 5, 5, 6, {"text": "Stop.", "language": "en"})
        self.assertEqual((kind, result["text"]), ("final", "Stop."))

    def test_without_its_model_smart_turn_steps_aside(self):
        with patch.dict(os.environ, {"TLAMATINI_SMART_TURN": ""}), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertIsNone(self.ear.SmartTurn.load({"threads": 1}))
        self.assertIn("Smart Turn model not found", out.getvalue())

    def test_the_runtime_finds_smart_turn_and_never_downloads_it(self):
        with tempfile.TemporaryDirectory() as folder:
            model = Path(folder) / "smart-turn.onnx"
            model.write_bytes(b"onnx")
            with patch.dict(os.environ, {"TLAMATINI_SMART_TURN": str(model)}):
                self.assertEqual(runtime.smart_turn_model(), model)
            with patch.dict(os.environ, {"TLAMATINI_SMART_TURN": str(model) + ".missing"}):
                self.assertIsNone(runtime.smart_turn_model())
            models = Path(folder) / "models"
            (models / "smart-turn").mkdir(parents=True)
            (models / runtime.SMART_TURN_FILE).write_bytes(b"onnx")
            with patch.dict(os.environ, {"TLAMATINI_SMART_TURN": "", "TLAMATINI_VOICE_MODELS": str(models)}):
                self.assertEqual(runtime.smart_turn_model(), models / runtime.SMART_TURN_FILE)


# ------------------------------------------------------- the session
class WatchingEar(FakeEar):
    def watch(self, session_id, turn_id, hold=False):
        # "hold": the watch while she works (Phase 3) - it never takes the turn.
        self.calls.append(("hold" if hold else "watch", session_id, turn_id))

    def barge_resume(self, session_id, token):
        self.calls.append(("barge_resume", session_id, token))

    def barge_take(self, session_id, token):
        self.calls.append(("barge_take", session_id, token))


class BargeInSocketTests(unittest.IsolatedAsyncioTestCase):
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

    async def her_answer(self):
        """Her answer to turn 1 plays in her own voice and the Ear watches."""
        await self.send(action="hello")
        for _ in range(8):     # starting, ready, then her greeting (turn 0): 3 captions + 3 of her voice
            await self.output()
        await self.send(action="listen", turn_id=1)
        self.assertEqual(await self.settle(), [])
        self.ear.say(event="final", turn_id=1, text="Tell me a story.", language=LANG)
        self.assertEqual((await self.output())["event"], "final")
        speaker = consumer.speaker_for(1)
        speaker.start()
        speaker.say(Sentence(STORY, STORY))
        await self.until("speech_end")
        await self.send(action="watch", turn_id=1)
        await self.send(action="mark", turn_id=1, sentence_id=1, event="start")
        self.assertEqual(await self.settle(), [])
        self.session = self.ear.session[0]
        self.assertIn(("watch", self.session, 1), self.ear.calls)
        return speaker

    async def test_mm_hm_pauses_her_voice_and_she_goes_on(self):
        speaker = await self.her_answer()
        self.ear.say(event="barge_start", turn_id=1)
        self.assertEqual(await self.output(), {"event": "barge", "phase": "pause", "turn_id": 1})
        self.ear.say(event="barge_short", turn_id=1, token=1, text="Mm-hmm.", language=LANG, stats=[])
        self.assertEqual(await self.output(), {"event": "barge", "phase": "resume", "turn_id": 1,
                                               "reason": "backchannel"})
        self.assertEqual(self.ear.calls[-1], ("barge_resume", self.session, 1))
        self.assertFalse(speaker.interrupted())
        self.assertNotIn(("cancel", 1), self.mouth.calls)

    async def test_her_own_echo_never_interrupts_her(self):
        await self.her_answer()
        self.ear.say(event="barge_short", turn_id=1, token=1, text="once upon a time there", language=LANG,
                     stats=[])
        self.assertEqual((await self.output())["reason"], "self_echo")
        self.assertEqual(self.ear.calls[-1], ("barge_resume", self.session, 1))

    async def test_a_real_word_interrupts_her_and_the_chat_keeps_what_was_heard(self):
        speaker = await self.her_answer()
        self.ear.say(event="barge_start", turn_id=1)
        await self.output()
        self.ear.say(event="barge_short", turn_id=1, token=2, text="Wait, stop.", language=LANG, stats=[])
        self.assertEqual(await self.output(), {"event": "interrupt", "turn_id": 1, "new_turn_id": 2,
                                               "reason": "short"})
        self.assertEqual(self.ear.calls[-1], ("barge_take", self.session, 2))
        self.assertIn(("cancel", 1), self.mouth.calls)
        self.assertTrue(speaker.interrupted())
        # Frames still tagged with her answer's turn are the user's first words.
        before = self.ear.names().count("audio")
        await self.socket.send_input({"type": "websocket.receive",
                                      "bytes": vms.pack_audio_frame(1, 0, 1, b"\x00" * (vms.FRAME_SAMPLES * 2))})
        await self.send(action="mark", turn_id=1, sentence_id=1, event="cut", media_ms=500, duration_ms=1000)
        self.assertEqual(await self.settle(), [])
        self.assertEqual(self.ear.names().count("audio"), before + 1)
        heard = "Once upon a time " + MARK
        self.assertEqual(speaker.heard_text(0), heard)
        shortened = []

        def shorten(user_id, message_id, text):
            shortened.append((user_id, message_id, text))
            return True

        with patch.object(consumer, "_shorten_saved", shorten):
            speaker.saved(42)
            self.assertEqual(await self.output(), {"event": "truncated", "turn_id": 1, "message_id": 42,
                                                   "text": heard})
        self.assertEqual(shortened, [(1, 42, heard)])
        speaker.say(Sentence("It lived in a forest.", "It lived in a forest."))
        speaker.done(stopped=True)
        self.assertEqual(await self.settle(), [])                    # nothing more of that answer

    async def test_talking_on_over_her_becomes_the_next_turn(self):
        await self.her_answer()
        self.ear.say(event="barge_start", turn_id=1)
        await self.output()
        self.ear.say(event="barge_in", turn_id=1, reason="long")
        self.assertEqual(await self.output(), {"event": "interrupt", "turn_id": 1, "new_turn_id": 2,
                                               "reason": "long"})
        self.ear.say(event="final", turn_id=2, text="Actually, tell me about wolves.", language=LANG)
        final = await self.output()
        self.assertEqual((final["event"], final["turn_id"]), ("final", 2))

    async def test_only_her_own_voice_heard_after_a_cut_is_dropped(self):
        await self.her_answer()
        self.ear.say(event="barge_in", turn_id=1, reason="long")
        self.assertEqual((await self.output())["event"], "interrupt")
        self.ear.say(event="final", turn_id=2, text=STORY, language=LANG)
        self.assertEqual(await self.output(), {"event": "dropped", "turn_id": 2, "reason": "self_echo"})
        self.assertEqual(self.ear.calls[-1], ("listen", self.session, 2))

    async def test_frames_held_by_a_busy_server_are_not_a_flood(self):
        # Measured 2026-12-02: right after an answer the server can stall for seconds while
        # she speaks and the page sends the microphone; the frames then arrive at once.
        await self.her_answer()
        frame = vms.pack_audio_frame(1, 0, 1, b"\x00" * (vms.FRAME_SAMPLES * 2))
        before = self.ear.names().count("audio")
        held = 6 * vms.MAX_FRAMES_PER_SECOND                          # six seconds of frames at once
        for _ in range(held):
            await self.socket.send_input({"type": "websocket.receive", "bytes": frame})
        self.assertEqual(await self.settle(), [])
        self.assertEqual(self.ear.names().count("audio"), before + held)

    async def test_watching_needs_her_current_answer(self):
        await self.her_answer()
        calls = len(self.ear.calls)
        await self.send(action="watch", turn_id=7)
        await self.send(action="watch", turn_id="1")
        self.assertEqual(await self.settle(), [])
        self.assertEqual(len(self.ear.calls), calls)


class FramePaceTests(unittest.TestCase):
    """A tab may not send audio faster than real time; a server that stops reading is not a flood."""

    @staticmethod
    def stream(pace, start, seconds, rate=50):
        """Frames at `rate` per second from `start`: (all allowed, the time after them)."""
        count = int(seconds * rate)
        return all(pace.allow(start + i / rate) for i in range(count)), start + count / rate

    def test_a_server_that_stops_reading_is_not_a_flood(self):
        # Measured 2026-12-02 on a 4-core computer: the server read nothing for over 12 s
        # while she spoke, then got every held frame at once.
        for stall in (12.0, 30.0, 60.0, 80.0):
            pace = consumer.FramePace(0.0)
            ok, now = self.stream(pace, 0.0, 5.0)
            self.assertTrue(ok)
            now += stall
            self.assertTrue(all(pace.allow(now) for _ in range(int(stall * 50))), stall)
            self.assertTrue(self.stream(pace, now, 5.0)[0], stall)

    def test_a_tab_that_sends_too_fast_is_stopped(self):
        pace = consumer.FramePace(0.0)
        stopped = next((i / 120.0 for i in range(120 * 60) if not pace.allow(i / 120.0)), None)
        self.assertIsNotNone(stopped)                   # twice the real rate
        self.assertLessEqual(stopped, consumer.FRAME_AHEAD_S + 1.0)

    def test_unused_time_is_kept_for_a_minute_at_most(self):
        pace = consumer.FramePace(0.0)
        ok, now = self.stream(pace, 0.0, 600.0)          # ten minutes at the real rate
        self.assertTrue(ok)
        stopped = next((i / 120.0 for i in range(120 * 300) if not pace.allow(now + i / 120.0)), None)
        self.assertIsNotNone(stopped)                   # then twice the real rate
        self.assertLessEqual(stopped, consumer.FRAME_CREDIT_S + consumer.FRAME_AHEAD_S + 1.0)


class ShortenSavedTests(TestCase):
    def test_only_the_owners_saved_answer_is_shortened(self):
        angela = User.objects.create_user("voice_cut_angela")
        other = User.objects.create_user("voice_cut_other")
        mine = AgentMessage.objects.create(user=angela, conversation_user=angela, message=STORY)
        theirs = AgentMessage.objects.create(user=other, conversation_user=other, message=STORY)
        heard = "Once upon a time " + MARK
        self.assertTrue(consumer._shorten_saved(angela.pk, mine.pk, heard))
        self.assertFalse(consumer._shorten_saved(angela.pk, theirs.pk, heard))
        self.assertFalse(consumer._shorten_saved(angela.pk, "not a number", heard))
        mine.refresh_from_db()
        theirs.refresh_from_db()
        self.assertEqual((mine.message, theirs.message), (heard, STORY))


# ------------------------------------------------------------- the lane
class CutSpeaker(FakeSpeaker):
    """The user talks over her first sentence; the page says what was heard (or never does)."""

    def __init__(self, heard):
        super().__init__(LANG)
        self.heard, self.cut = heard, False

    def say(self, sentence):
        super().say(sentence)
        self.cut = True

    def interrupted(self):
        return self.cut

    def heard_text(self, timeout=1.5):
        return self.heard


class InterruptedLaneTests(unittest.TestCase):
    PIECES = [STORY + " ", "It lived in a forest. ", "It was red. ", "The end."]

    def test_an_answer_she_was_interrupted_in_is_saved_as_heard(self):
        speaker = CutSpeaker("Once upon a time " + MARK)
        text = voice_brain.answer("Tell me a story", name="Angela", speaker=speaker, config={},
                                  llm=FakeLLM(self.PIECES))
        self.assertEqual(text, "Once upon a time " + MARK)
        self.assertEqual([c for c in speaker.calls if c[0] == "say"], [("say", STORY)])
        self.assertEqual(speaker.calls[-1], ("done", True))

    def test_when_the_page_never_says_where_the_written_words_are_kept(self):
        speaker = CutSpeaker(None)
        text = voice_brain.answer("Tell me a story", name="Angela", speaker=speaker, config={},
                                  llm=FakeLLM(self.PIECES))
        self.assertTrue(text.startswith(STORY), text)
        self.assertTrue(text.endswith(MARK), text)
        self.assertNotIn("The end.", text)

    def test_the_model_never_reads_the_mark_and_is_told_where_she_was_cut(self):
        from langchain_core.messages import AIMessage, HumanMessage
        cut = "A long time ago a"
        history = [HumanMessage(content="Tell me a story"), AIMessage(content="Once upon a time " + MARK),
                   HumanMessage(content="About the sea"), AIMessage(content="The sea was calm."),
                   HumanMessage(content="Another one"), AIMessage(content=cut + " " + MARK)]
        messages = voice_brain.build_messages("Go on", name="Angela", language=LANG, history=history, now=0)
        self.assertEqual([m.content for m in messages if m.type == "ai"],
                         ["Once upon a time", "The sea was calm.", cut])
        for message in messages:
            for mark in vms.INTERRUPTED_MARK.values():
                self.assertNotIn(mark, message.content)
        self.assertTrue(messages[0].content.endswith(voice_brain.CUT_NOTE[LANG].format(tail=cut)))

    def test_no_note_when_her_last_answer_was_heard_to_the_end(self):
        from langchain_core.messages import AIMessage, HumanMessage
        history = [HumanMessage(content="Tell me a story"), AIMessage(content="Once upon a time " + MARK),
                   HumanMessage(content="About the sea"), AIMessage(content="The sea was calm.")]
        prompt = voice_brain.build_messages("Thanks", language=LANG, history=history, now=0)[0].content
        self.assertNotIn(voice_brain.CUT_NOTE[LANG].split("{tail}")[0], prompt)
        self.assertNotIn(voice_brain.CUT_BEFORE_WORDS[LANG], prompt)

    def test_a_cut_before_any_word_and_a_long_cut_keep_only_its_end(self):
        from langchain_core.messages import AIMessage, HumanMessage
        messages = voice_brain.build_messages("Go on", language=LANG, now=0,
                                              history=[HumanMessage(content="Hi"), AIMessage(content=MARK)])
        self.assertEqual([m.type for m in messages], ["system", "human", "human"])
        self.assertTrue(messages[0].content.endswith(voice_brain.CUT_BEFORE_WORDS[LANG]))
        words = ["w%d" % n for n in range(30)]
        prompt = voice_brain.build_messages("Go on", language=LANG, now=0,
                                            history=[AIMessage(content=" ".join(words) + " " + MARK)])[0].content
        tail = "…" + " ".join(words[-voice_brain.CUT_TAIL_WORDS:])
        self.assertTrue(prompt.endswith(voice_brain.CUT_NOTE[LANG].format(tail=tail)), prompt[-120:])


# ------------------------------------------------------- the Ear: okay words
class ShortSoundHintTests(unittest.TestCase):
    def test_a_short_sound_over_her_answer_is_written_down_expecting_okay_words(self):
        import queue

        import numpy as np
        ear = load_ear()
        hints = []

        def transcribe(audio, language, hint):
            hints.append(hint)
            return {"text": ""}

        fake = SimpleNamespace(np=np, decodes=queue.Queue(), work=queue.Queue(), turn_seq=3, language=None,
                               hint="Angela", recognizer=SimpleNamespace(transcribe=transcribe))
        window = np.zeros(512, dtype=np.float32)
        for job in (("barge", 3, 1, [window]), ("final", 3, None, [window]), None):
            fake.decodes.put(job)
        with contextlib.redirect_stdout(io.StringIO()):
            ear.Ear._decode_loop(fake)
        self.assertEqual(hints, [vms.BACKCHANNEL_HINT[LANG], vms.turn_hint(None, "Angela")])
        self.assertEqual(fake.work.qsize(), 2)

    def test_a_short_turn_is_written_down_with_silence_around_it(self):
        # Measured 2026-12-04: a lone 0.38 s "Sí" came back empty without the silence.
        import queue

        import numpy as np
        ear = load_ear()
        sizes = []

        def transcribe(audio, language, hint):
            sizes.append(audio.size)
            return {"text": "Sí", "stats": [{"no_speech_prob": 0.3, "avg_logprob": -0.7}]}

        fake = SimpleNamespace(np=np, decodes=queue.Queue(), work=queue.Queue(), turn_seq=3, language=None,
                               hint="Angela", recognizer=SimpleNamespace(transcribe=transcribe))
        short = [np.zeros(512, dtype=np.float32)] * 20           # 0.64 s: one quick "sí"
        sentence = [np.zeros(512, dtype=np.float32)] * 100       # 3.2 s: a sentence
        for job in (("trial", 3, 1, short), ("final", 3, None, sentence), ("hold", 3, 1, short),
                    ("barge", 3, 1, short), None):
            fake.decodes.put(job)
        with contextlib.redirect_stdout(io.StringIO()):
            ear.Ear._decode_loop(fake)
        pad = 2 * int(ear.PAD_SILENCE_S * vms.SAMPLE_RATE)
        self.assertEqual(sizes, [20 * 512 + pad, 100 * 512, 20 * 512 + pad, 20 * 512])
        results = [fake.work.get()[1][3] for _ in range(4)]
        self.assertEqual([bool(r["stats"][0].get("padded")) for r in results], [True, False, True, False])


# ------------------------------------------------------------- wiring
class TalkingOverHerWiringTests(unittest.TestCase):
    def test_the_page_watches_pauses_and_says_what_was_heard(self):
        js = read(AGENT / "static/agent/js/voice_mode.js")
        for needle in ("action: 'watch'", "action: 'mark'", "case 'barge':", "case 'interrupt':",
                       "case 'truncated':", "getOutputTimestamp", "setMouthLevel", "context.suspend()", "'cut'"):
            self.assertIn(needle, js)

    def test_her_lips_follow_her_real_voice(self):
        js = read(AGENT / "static/agent/js/avatar_presence.js")
        self.assertIn("setMouthLevel: function", js)
        self.assertIn("driver = 'voice'", js)

    def test_a_saved_answer_tells_the_voice_session_its_message(self):
        self.assertIn("on_saved(answer_message_id)", read(AGENT / "services/response_parser.py"))
        self.assertIn('on_saved=getattr(voice_speaker, "saved", None)', read(AGENT / "consumers.py"))

    def test_a_spoken_answer_without_tools_skips_the_process_sweep(self):
        source = read(AGENT / "consumers.py")
        # Tlamatini-Controller is the one tool of a spoken turn; it leaves nothing to sweep.
        self.assertIn("spoken_without_tools = (voice_speaker is not None and not tier1_orphans and all(", source)
        self.assertIn('== "chat_agent_tlamatini_controller"', source)
        self.assertIn("if canvas_explanation is None and not spoken_without_tools:", source)


class PageNamesTests(unittest.TestCase):
    """The recognizer knows the names on her page (2026-12-27: "canvas" was heard as "cambez")."""

    def test_every_turn_carries_the_names_and_the_users_name(self):
        for language in ("en", "es", None):
            hint = vms.turn_hint(language, "Tlamatini, angela")
            self.assertEqual(hint.count("Tlamatini"), 1)
            for name in ("canvas", "Multi-Turn", "ACPX", "angela"):
                self.assertIn(name, hint)
        self.assertIn("Modelos", vms.turn_hint("es"))
        source = open(os.path.join(os.path.dirname(os.path.abspath(vms.__file__)), "agents", "whisperer",
                                   "voice_ear_worker.py"), encoding="utf-8").read()
        self.assertIn("hint = vms.turn_hint(self.language, self.hint)", source)

    def test_the_names_read_back_on_a_hum_are_dropped_and_real_words_are_kept(self):
        hum = [{"no_speech_prob": 0.68, "avg_logprob": -0.95, "compression_ratio": 1.0, "padded": True}]
        voice = [dict(hum[0], no_speech_prob=0.05, avg_logprob=-0.4)]
        self.assertEqual(vms.phantom_reason("Vistas, Config, Modelos,", hum), "hint")
        self.assertIsNone(vms.phantom_reason("Vistas, Config, Modelos,", voice))
        self.assertIsNone(vms.phantom_reason("Compact mode.", hum))
        self.assertIsNone(vms.phantom_reason("Oculta tu canvas.", hum))
