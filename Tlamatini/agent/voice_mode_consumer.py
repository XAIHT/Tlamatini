# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode WebSocket: a hands-free spoken conversation with Tlamatini.

The browser streams 20 ms microphone frames only while it is the user's turn. The
Ear worker decides when the sentence has really ended and sends back the words; the
browser posts them through the ordinary chat form, so they are saved in the chat
history exactly like typed messages.

Phase 2 (the conversation lane): with the Multi-Turn box off, the chat answers a
spoken turn with ``voice_brain`` and hands each finished sentence to this session
through ``speaker_for(user_id)``. The sentence is shown as a caption and spoken by the
Mouth worker (Kokoro on the graphics card, or Supertonic on the processor); its audio
goes to the page in binary speech frames (``voice_mode_settings.pack_speech_frame``).
Without a neural voice the page speaks each sentence with the browser voice. With the
Multi-Turn box on, the page speaks the whole answer when it arrives, as in Phase 1.

Talking over her (Phase 2, barge-in): while she speaks in her own voice the page keeps
the microphone open (the browser's echo canceller removes her voice) and the Ear
watches. Speech louder than her echo pauses her voice; speech that goes on, or a
short word that is not "mm-hm", interrupts her: her voice stops, nothing more of that
answer is spoken or written, the user's words become the next turn, and the saved
answer is shortened to what was really heard (the page reports where she was cut).
A short "mm-hm", her own echo or a cough lets her go on where she paused.

Phase 3: a whole spoken "stop", "be quiet" or "repeat" is tagged as a command on the
``final`` event (the page never sends it to the chat). The page's ``say`` action has her
own voice say any text as a turn of its own - a Multi-Turn answer, a repeat, her
question before a tool runs (Ask Execs by voice, answered with a spoken yes or no) or a
short notice. While a spoken Multi-Turn request runs, ``watch`` with ``thinking`` keeps
the Ear listening without taking the turn: "stop" cancels the request and other words
are handed back to the page, which steers her with them.

One live session per web process. A second tab, or a second account, that starts
Voice Mode takes it over and the first tab is closed with 4409.
Close codes: 4401 not signed in · 4403 another site · 4409 taken over by another
tab · 4413 frame too large · 4429 too many frames.
"""
import asyncio
from collections import deque
import json
import logging
import threading
import time
import uuid

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

from . import voice_mode_settings as vms
from . import voice_packs
from .chat_voice_consumer import same_origin
from .constants import VOICE_MODE_FAREWELL, VOICE_MODE_GREETING, display_name, say
from .voice_mode_runtime import ear, mouth

log = logging.getLogger(__name__)

_LIVE = {"consumer": None}
# A tab may not send audio faster than real time. It may get FRAME_AHEAD_S ahead of the
# clock (frames a tab or the network held a moment), and a server that stops reading
# keeps the time it lost, up to FRAME_CREDIT_S, to pay for the frames it then reads at
# once. Measured 2026-12-02: right after the chat finished an answer the server stopped
# reading for 3.6 s on this computer and for more than 12 s on a 4-core one, while she
# spoke and the page sent the microphone; a fixed allowance (3 s, then 10 s) closed
# those sessions as floods. A tab that really sends too fast gets ahead and is closed.
FRAME_AHEAD_S = 10.0
FRAME_CREDIT_S = 60.0
VOICE_WAIT_SECONDS = 25     # after the Ear is ready: how long the page waits for her neural voice
SAY_MAX_CHARS = 8000        # Phase 3 "say": the most of one answer she reads aloud (as the page does)
SAY_KINDS = ("answer", "repeat", "question", "notice")   # a "question" is answered by yes or no


class FramePace:
    """Is a tab sending audio faster than real time? Each frame costs 1/MAX_FRAMES_PER_SECOND s."""

    def __init__(self, now):
        self.due = now

    def allow(self, now):
        self.due = max(self.due, now - FRAME_CREDIT_S) + 1.0 / vms.MAX_FRAMES_PER_SECOND
        return self.due - now <= FRAME_AHEAD_S


class VoiceAnswer:
    """The handle the chat's worker thread uses to have one answer spoken. Thread-safe:
    every call only posts to the session's ordered outbox."""

    def __init__(self, consumer):
        self._consumer = consumer
        self.turn_id = consumer.turn_id
        self.language = consumer.heard_language
        self.heard = None
        self._interrupted = threading.Event()
        self._heard = threading.Event()

    def start(self):
        self._consumer.post(("answer_start", self.turn_id, self))

    def say(self, sentence):
        self._consumer.post(("sentence", self.turn_id, sentence.text, sentence.spoken))

    def done(self, stopped=False):
        self._consumer.post(("answer_done", self.turn_id, bool(stopped)))

    def interrupted(self):
        """True once the user talked over this answer: stop writing it."""
        return self._interrupted.is_set()

    def heard_text(self, timeout=1.5):
        """What the user really heard of this cut answer, once the page said where it was cut."""
        self._heard.wait(timeout)
        return self.heard

    def saved(self, message_id):
        """The chat saved this answer: if the user cuts it, that message is shortened."""
        self._consumer.post(("saved", self.turn_id, message_id))


def speaker_for(user_id):
    """This account's live Voice Mode session, ready to speak an answer, or None."""
    consumer = _LIVE["consumer"]
    if (consumer is None or consumer.closing or consumer.starting or not consumer.session_id
            or getattr(consumer, "user_id", None) != user_id):
        return None
    return VoiceAnswer(consumer)


def barge_reason(text, stats, said):
    """Why a short sound made over her answer must NOT interrupt her, or None (it must)."""
    reason = vms.phantom_reason(text, stats)
    if reason:
        return reason              # nothing was said: a cough, a click, one of Whisper's phantoms
    if vms.is_backchannel(text):
        return "backchannel"       # "mm-hm", "yeah", "ajá": she goes on
    if vms.is_self_echo(text, said):
        return "self_echo"         # her own voice, let through by the echo canceller
    return None


def _shorten_saved(user_id, message_id, text):
    """This account's saved answer becomes what was really heard. True when a row changed."""
    from .models import AgentMessage
    try:
        message_id = int(message_id)
    except (TypeError, ValueError):
        return False
    return AgentMessage.objects.filter(pk=message_id, conversation_user_id=user_id).update(message=text) > 0


class VoiceModeConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.connected = False
        self.closing = False
        self.session_id = None
        self.starting = False
        self.cancelled = False
        self.turn_id = 0
        self.listening = False
        self.language = vms.EDITION_LANGUAGE
        self.heard_language = vms.EDITION_LANGUAGE
        self.neural = False
        self.answer = None
        self.watching = False        # her answer is playing: the Ear listens for talking over her
        self.thinking = False        # Phase 3: a spoken request runs; the Ear listens for "stop" and steering
        self.barge_from = None       # the answer just cut: its last frames still count
        self.said = deque(maxlen=12)  # (time, sentence) as she said them: for the self-echo guard
        self.records = {}            # turn -> her answer (sentences, what played, saved message)
        self.pace = FramePace(time.monotonic())
        self.pump = None
        self.out_pump = None
        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close(code=4401)
            return
        if not same_origin(self.scope):
            await self.close(code=4403)
            return
        await self.accept()
        self.connected = True
        self.user_id = user.pk
        self.name = display_name(user)
        self.loop = asyncio.get_running_loop()
        self.events = asyncio.Queue()
        self.out = asyncio.Queue()
        self.pump = asyncio.create_task(self._pump())
        self.out_pump = asyncio.create_task(self._out_pump())

    async def emit(self, event):
        if self.connected:
            await self.send(text_data=json.dumps(event))

    def post(self, item):
        """From any thread: queue an answer or Mouth item for this socket, in order."""
        try:
            self.loop.call_soon_threadsafe(self.out.put_nowait, item)
        except RuntimeError:
            pass   # the event loop is closed: the page is gone

    # ------------------------------------------------------------ browser
    async def receive(self, text_data=None, bytes_data=None):
        if self.closing:
            return
        if bytes_data is not None:
            await self._audio(bytes_data)
            return
        if text_data is None or len(text_data) > vms.MAX_TEXT_FRAME:
            await self._shut(4413)
            return
        try:
            message = json.loads(text_data)
            if not isinstance(message, dict):
                raise ValueError("Expected a Voice Mode command.")
            action = message.get("action")
            if action == "hello":
                await self._hello(message)
            elif action == "listen":
                await self._listen(message.get("turn_id"), message.get("answer") is True)
            elif action == "pause":
                await self._pause()
            elif action == "skip":
                await self._skip(message.get("turn_id"))
            elif action == "watch":
                await self._watch(message.get("turn_id"), message.get("thinking") is True)
            elif action == "say":
                await self._say(message)
            elif action == "mark":
                await self._mark(message)
            elif action == "end":
                await self._release()
                await self.emit({"event": "ended", "reason": "user"})
            elif action == "ping":
                await self.emit({"event": "pong"})
            else:
                raise ValueError("Unknown Voice Mode command.")
        except (ValueError, TypeError) as exc:
            await self.emit({"event": "rejected", "message": str(exc)[:200]})

    async def _audio(self, data):
        if len(data) > vms.MAX_AUDIO_FRAME:
            await self._shut(4413)
            return
        if not self.pace.allow(time.monotonic()):
            log.warning("[VOICE-MODE] Too many audio frames from one tab; closing its session.")
            await self._shut(4429)
            return
        if not (self.session_id and (self.listening or self.watching) and not self.starting):
            return
        try:
            _seq, _media_ms, turn_id, pcm = vms.parse_audio_frame(data)
        except ValueError:
            return
        # Right after the user cut her answer the page still tags a few frames with that
        # answer's turn: they are the first words of the new one.
        if turn_id == self.turn_id or (self.listening and turn_id == self.barge_from):
            ear.audio(self.session_id, pcm)   # a queue put: never blocks the event loop

    async def _hello(self, message):
        if self.session_id or self.starting:
            raise ValueError("Voice Mode is already on in this tab.")
        settings = vms.validate_settings(message.get("settings") or {})
        hint = vms.clean_hint(message.get("hint", ""))
        previous = _LIVE["consumer"]
        _LIVE["consumer"] = self
        if previous is not None and previous is not self:
            await previous.taken_over()
        session_id = uuid.uuid4().hex
        self.session_id, self.starting, self.cancelled = session_id, True, False
        self.turn_id, self.listening, self.answer, self.neural = 0, False, None, False
        self.watching, self.thinking, self.barge_from, self.records = False, False, None, {}
        self.said.clear()
        fixed = settings["language"]
        self.language = vms.EDITION_LANGUAGE if fixed == "auto" else fixed
        self.heard_language = self.language
        await self.emit({"event": "starting"})
        voice_task = asyncio.create_task(self._start_voice(session_id, settings["voice"]))
        try:
            await asyncio.to_thread(ear.begin, session_id, settings, hint, self._relay)
        except Exception as exc:
            log.warning("[VOICE-MODE] The listening service could not start: %s", exc)
            if self.session_id == session_id:
                self.session_id = None
            if _LIVE["consumer"] is self:
                _LIVE["consumer"] = None
            await self.emit({"event": "error", "code": "ear_unavailable", "message": str(exc)[:300]})
            return
        finally:
            self.starting = False
        if self.cancelled or not self.connected or self.session_id != session_id:
            await asyncio.to_thread(ear.end, session_id)
            return
        try:
            voice = await asyncio.wait_for(asyncio.shield(voice_task), VOICE_WAIT_SECONDS)
        except asyncio.TimeoutError:
            voice = {"engine": "browser", "pending": True}
            voice_task.add_done_callback(lambda task: self._voice_late(session_id, task))
        log.info("[VOICE-MODE] Session %s started (%s, %s; voice %s).", session_id[:8], settings["preset"],
                 settings["language"], voice.get("engine"))
        greeting = say(VOICE_MODE_GREETING, self.name)
        await self.emit({"event": "ready", "greeting": greeting,
                         "farewell": say(VOICE_MODE_FAREWELL, self.name),
                         "settings": settings, "ear": ear.info, "voice": voice})
        await self._greet(greeting)
        from . import voice_brain
        asyncio.create_task(asyncio.to_thread(voice_brain.prewarm))

    async def _greet(self, text):
        """Her greeting, spoken like an answer of turn 0: in her own voice when she has one.
        Sent right after ``ready``, in order, before anything else of the session."""
        from .voice_speakable import pronounce
        turn = self.turn_id
        await self._on_out(("answer_start", turn))
        await self._sentence(turn, text, pronounce(text, self.heard_language))
        await self._on_out(("answer_done", turn, False))

    async def _start_voice(self, session_id, choice="auto"):
        """Her neural voice, as chosen in Config -> Voice Mode; on any problem the page
        speaks with the browser voice. "browser" starts no speaking worker at all."""
        if choice == "browser":
            return {"engine": "browser", "choice": choice, "chosen": True}
        try:
            info = await asyncio.to_thread(mouth.begin, session_id, self._mouth_event, self._mouth_audio,
                                           vms.VOICE_ENGINES.get(choice, "kokoro"))
        except Exception as exc:  # noqa: BLE001 - the session goes on with the browser voice
            log.warning("[VOICE-MODE] Her neural voice could not start: %s", exc)
            return {"engine": "browser", "choice": choice, "reason": str(exc)[:200]}
        if self.session_id != session_id:
            await asyncio.to_thread(mouth.end, session_id)
            return {"engine": "browser", "choice": choice, "reason": "the session ended"}
        neural = info.get("engine") not in (None, "", "none")
        if self.session_id == session_id:
            self.neural = neural
        # Without her voice files the page offers to download them (asked once, voice_mode.js).
        return {"engine": info.get("engine") if neural else "browser", "choice": choice,
                "device": info.get("device", ""), "voices": info.get("voices", {}),
                "problems": list(info.get("problems") or [])[:2],
                "offer": await asyncio.to_thread(voice_packs.offer, choice, neural)}

    def _voice_late(self, session_id, task):
        """Her neural voice became ready after the session started: tell the page."""
        if task.cancelled() or task.exception() is not None or self.session_id != session_id:
            return
        voice = task.result()
        self.post(("voice", voice))

    async def _listen(self, turn_id, answer=False):
        """The user's turn. ``answer`` (Phase 3): it answers her yes-or-no question, so the Ear
        takes even one short word ("sí") as a turn instead of dropping it as a click."""
        if not self.session_id or self.starting:
            raise ValueError("Voice Mode is not ready.")
        if type(turn_id) is not int or not self.turn_id < turn_id <= self.turn_id + 1000:
            raise ValueError("Invalid turn.")
        self.turn_id = turn_id
        self.listening = True
        self.watching, self.thinking, self.barge_from = False, False, None
        try:
            ear.listen(self.session_id, turn_id, answer=answer)
        except RuntimeError:
            await self._lost()

    async def _watch(self, turn_id, thinking=False):
        """Her answer began playing in her own voice: listen for the user talking over her.

        ``thinking`` (Phase 3): a spoken request is running and she is not speaking yet. The
        Ear keeps listening in the same way, but nothing it hears takes the turn: "stop"
        cancels the request, and other words are handed to the page to steer her with."""
        answer = self.answer
        if (not self.session_id or self.starting or type(turn_id) is not int or turn_id != self.turn_id
                or self.listening):
            return
        if thinking:
            if answer and answer["turn"] == turn_id and not answer.get("done"):
                return       # she is already answering this turn
        elif not answer or answer["turn"] != turn_id or not answer["neural"] or answer["skipped"]:
            return
        self.watching, self.thinking = True, thinking
        try:
            ear.watch(self.session_id, turn_id, hold=thinking)
        except RuntimeError:
            await self._lost()

    async def _say(self, message):
        """Phase 3: her voice says this text as a turn of its own - a Multi-Turn answer, her
        last answer again ("repeat"), her question before a tool runs (Ask Execs by voice) or
        a short notice. The page gives every one a NEW turn number, so its audio can never mix
        with another answer's. The page sends what it shows; the lane's chunker makes it
        speakable."""
        turn = message.get("turn_id")
        if not self.session_id or self.starting:
            raise ValueError("Voice Mode is not ready.")
        if type(turn) is not int or not self.turn_id < turn <= self.turn_id + 1000:
            raise ValueError("Invalid turn.")
        text = str(message.get("text") or "").strip()[:SAY_MAX_CHARS]
        if not text:
            raise ValueError("Nothing to say.")
        kind = message.get("kind") if message.get("kind") in SAY_KINDS else "answer"
        if self.listening or self.watching:
            await self._pause()       # the Ear rests (also the watch while she worked): she speaks now
        self.turn_id = turn
        self.barge_from = None
        from .voice_speakable import SpeechChunker
        chunker = SpeechChunker(self.heard_language)
        sentences = chunker.feed(text) + chunker.finish()
        log.info("[VOICE-MODE] Turn %s: she says a %s (%s sentences, %s characters).", turn, kind,
                 len(sentences), len(text))
        await self._on_out(("answer_start", turn, None, kind))
        for sentence in sentences:
            await self._sentence(turn, sentence.text, sentence.spoken)
        await self._on_out(("answer_done", turn, False))

    async def _pause(self):
        self.listening = False
        self.watching = False
        self.thinking = False
        if self.session_id and not self.starting:
            try:
                ear.pause(self.session_id)
            except RuntimeError:
                await self._lost()

    async def _skip(self, turn_id):
        """Space or the button: the rest of this answer is not spoken."""
        answer = self.answer
        if not self.session_id or not answer or answer["turn"] != turn_id:
            return
        answer["skipped"] = True
        try:
            mouth.cancel(self.session_id, turn_id)
        except RuntimeError:
            pass

    async def taken_over(self):
        """Another tab started Voice Mode: this one stops and says why."""
        await self._release()
        await self.emit({"event": "taken_over"})
        await self._shut(4409)

    async def _shut(self, code):
        """Close once; inputs that were already on their way are ignored."""
        if self.closing:
            return
        self.closing = True
        await self._release()
        await self.close(code=code)

    async def _release(self):
        session_id, self.session_id = self.session_id, None
        self.cancelled = True
        self.listening = False
        self.watching = False
        self.thinking = False
        self.answer = None
        if _LIVE["consumer"] is self:
            _LIVE["consumer"] = None
        if session_id and not self.starting:
            for worker in (ear, mouth):
                try:
                    await asyncio.to_thread(worker.end, session_id)
                except Exception:
                    log.exception("[VOICE-MODE] Could not end the %s session.", worker.NAME)
            log.info("[VOICE-MODE] Session %s ended.", session_id[:8])

    async def _lost(self):
        self.session_id = None
        self.listening = False
        self.watching = False
        self.thinking = False
        if _LIVE["consumer"] is self:
            _LIVE["consumer"] = None
        await self.emit({"event": "error", "code": "ear_lost"})

    # ------------------------------------------------------------- the Ear
    def _relay(self, event):
        """Called on the Ear reader thread: hand the event to this socket's loop, in order."""
        try:
            self.loop.call_soon_threadsafe(self.events.put_nowait, event)
        except RuntimeError:
            pass   # the event loop is closed: the page is gone

    async def _pump(self):
        while True:
            event = await self.events.get()
            try:
                await self._on_ear(event)
            except Exception:
                log.exception("[VOICE-MODE] Could not deliver a listening event.")

    async def _on_ear(self, event):
        if not self.session_id or event.get("session_id") != self.session_id:
            return
        kind, turn = event.get("event"), event.get("turn_id")
        if kind == "level":
            if self.listening and turn == self.turn_id:
                await self.emit({"event": "level", "turn_id": turn, "level": event.get("level", 0),
                                 "speaking": bool(event.get("speaking"))})
        elif kind == "speech_start":
            if turn == self.turn_id:
                await self.emit({"event": "speech_start", "turn_id": turn})
        elif kind == "dropped":
            if turn == self.turn_id:
                await self.emit({"event": "dropped", "turn_id": turn, "reason": str(event.get("reason", ""))})
        elif kind == "barge_start":
            if self.watching and turn == self.turn_id:
                if self.thinking:
                    await self.emit({"event": "thinking_hear", "turn_id": turn})
                    return
                log.info("[VOICE-MODE] Turn %s: the user is talking over her; her voice pauses.", turn)
                await self.emit({"event": "barge", "phase": "pause", "turn_id": turn})
        elif kind == "hold_long":
            if self.watching and self.thinking and turn == self.turn_id:
                await self.emit({"event": "thinking_heard", "turn_id": turn, "text": "", "command": None,
                                 "long": True})
        elif kind == "barge_short":
            if not self.watching or turn != self.turn_id:
                return
            if self.thinking:
                await self._thinking_heard(turn, event)
                return
            text = str(event.get("text") or "")
            reason = barge_reason(text, event.get("stats"), self._recent_said())
            answer = self.answer
            if (reason == "backchannel" and answer and answer.get("kind") == "question"
                    and vms.yes_no(text)):
                reason = None      # her question was answered: "yes" is the answer, not "mm-hm"
            try:
                if reason:
                    ear.barge_resume(self.session_id, event.get("token") or 0)
                else:
                    ear.barge_take(self.session_id, event.get("token") or 0)
            except RuntimeError:
                await self._lost()
                return
            if reason:
                log.info("[VOICE-MODE] Turn %s: a short sound over her answer was ignored (%s); she goes on.",
                         turn, reason)
                await self.emit({"event": "barge", "phase": "resume", "turn_id": turn, "reason": reason})
            else:
                await self._interrupt(turn, "short")
        elif kind == "barge_in":
            if self.watching and not self.thinking and turn == self.turn_id:
                await self._interrupt(turn, str(event.get("reason") or "long"))
        elif kind == "final":
            if turn != self.turn_id:
                return
            self.listening = False
            text = str(event.get("text") or "").strip()
            if (self.barge_from is not None and turn == self.barge_from + 1
                    and vms.is_self_echo(text, self._recent_said())):
                # A turn begun over her answer that is only her own words: an echo leak.
                log.info("[VOICE-MODE] Turn %s: only her own voice was heard (self-echo); dropped.", turn)
                self.listening = True
                try:
                    ear.listen(self.session_id, turn)
                except RuntimeError:
                    await self._lost()
                    return
                await self.emit({"event": "dropped", "turn_id": turn, "reason": "self_echo"})
                return
            language = event.get("language") or self.language
            if language in ("en", "es"):
                self.heard_language = language
            # Lengths only: the words themselves are saved by the chat, never in this log.
            log.info("[VOICE-MODE] Turn %s heard: %s characters, %ss of speech, decoded in %s ms.",
                     turn, len(text), event.get("speech_seconds"), event.get("decode_ms"))
            command = vms.spoken_command(text, language)
            if command:
                log.info("[VOICE-MODE] Turn %s: a spoken command (%s); it is not sent to the chat.", turn, command)
            await self.emit({"event": "final", "turn_id": turn, "text": text, "language": language,
                             "speech_seconds": event.get("speech_seconds"),
                             "decode_ms": event.get("decode_ms"),
                             "goodbye": command == "goodbye", "command": command,
                             "answer": vms.yes_no(text)})
        elif kind == "notice":
            await self.emit({"event": "notice", "code": str(event.get("code", ""))})
        elif kind == "error":
            code = str(event.get("code") or "ear_failed")
            if code == "ear_lost":
                await self._lost()
            else:
                await self.emit({"event": "error", "code": code})

    # ------------------------------------------------- while she works (Phase 3)
    async def _thinking_heard(self, turn, event):
        """Words said while a spoken request runs. Nothing here takes the turn: the Ear goes
        on watching. A cough, an "mm-hm" or her own echo changes nothing; "stop" cancels the
        request (the page presses Cancel); other words go to the page, which steers her."""
        text = str(event.get("text") or "").strip()
        try:
            ear.barge_resume(self.session_id, event.get("token") or 0)
        except RuntimeError:
            await self._lost()
            return
        if (vms.phantom_reason(text, event.get("stats")) or vms.is_backchannel(text)
                or vms.is_self_echo(text, self._recent_said())):
            await self.emit({"event": "thinking_quiet", "turn_id": turn})
            return
        language = event.get("language") or self.heard_language
        command = vms.spoken_command(text, language)
        # Lengths only: the words are the user's, and the chat saves them if they are sent.
        log.info("[VOICE-MODE] Turn %s: heard while she works (%s, %s characters).", turn,
                 command or "words to steer her", len(text))
        await self.emit({"event": "thinking_heard", "turn_id": turn, "text": text[:vms.MAX_TURN_TEXT],
                         "command": command})

    # ------------------------------------------------------ talking over her
    async def _interrupt(self, turn, reason):
        """The user talked over her: her voice stops, nothing more of this answer is spoken
        or written, and their words become the next turn (the Ear already moved on)."""
        answer = self.answer
        self.watching = False
        self.barge_from = turn
        self.turn_id = turn + 1
        self.listening = True
        if answer and answer["turn"] == turn:
            answer["skipped"] = True
            answer["interrupted"] = True
            speaker = answer.get("speaker")
            if speaker is not None:
                speaker._interrupted.set()       # the conversation lane stops writing it
        try:
            mouth.cancel(self.session_id, turn)
        except RuntimeError:
            pass
        log.info("[VOICE-MODE] Turn %s: interrupted by the user (%s); listening to turn %s.", turn, reason, turn + 1)
        await self.emit({"event": "interrupt", "turn_id": turn, "new_turn_id": turn + 1, "reason": reason})

    async def _mark(self, message):
        """Where the page really is in her answer: a sentence started, ended, or was cut by
        the user. Used to save what was really heard, and by the self-echo guard."""
        turn, sentence_id, event = message.get("turn_id"), message.get("sentence_id"), message.get("event")
        record = self.records.get(turn) if type(turn) is int else None
        if record is None or type(sentence_id) is not int or event not in ("start", "end", "cut"):
            return
        text = record["texts"].get(sentence_id, "")
        if event == "start":
            if text:
                self.said.append((time.monotonic(), text))
        elif event == "end":
            record["played"].add(sentence_id)
        elif record.get("interrupted") and record.get("heard") is None:
            try:
                share = float(message.get("media_ms") or 0) / max(1.0, float(message.get("duration_ms") or 0))
            except (TypeError, ValueError):
                share = 0.0
            cut = (sentence_id, share) if sentence_id in record["texts"] else None
            record["heard"] = vms.heard_text(record["texts"], record["played"], cut, self.heard_language)
            speaker = record.get("speaker")
            if speaker is not None:
                speaker.heard = record["heard"]
                speaker._heard.set()
            await self._apply_cut(record)

    async def _apply_cut(self, record):
        """The cut answer is saved as what was heard once both are known, in either order:
        where the page cut it, and the chat's saved message."""
        heard, message_id = record.get("heard"), record.get("message_id")
        if not heard or not message_id or record.get("applied"):
            return
        record["applied"] = True
        try:
            changed = await database_sync_to_async(_shorten_saved)(self.user_id, message_id, heard)
        except Exception:
            log.exception("[VOICE-MODE] Could not save the cut answer.")
            return
        if changed:
            log.info("[VOICE-MODE] Turn %s: her cut answer is saved as heard (%s characters).",
                     record["turn"], len(heard))
            await self.emit({"event": "truncated", "turn_id": record["turn"], "message_id": message_id,
                             "text": heard})

    def _recent_said(self):
        """Her sentences of the last seconds (and the one she is saying)."""
        now = time.monotonic()
        recent = [text for at, text in self.said if now - at <= vms.SELF_ECHO_SECONDS]
        if self.said and self.said[-1][1] not in recent:
            recent.append(self.said[-1][1])
        return recent

    # ----------------------------------------------- the answer and the Mouth
    def _mouth_event(self, event):
        """Called on the Mouth reader thread."""
        self.post(("mouth", event))

    def _mouth_audio(self, header, payload):
        """Called on the Mouth reader thread for each piece of a sentence's audio."""
        self.post(("pcm", header, payload))

    async def _out_pump(self):
        while True:
            item = await self.out.get()
            try:
                await self._on_out(item)
            except Exception:
                log.exception("[VOICE-MODE] Could not deliver part of an answer.")

    async def _on_out(self, item):
        kind = item[0]
        if not self.session_id:
            return
        if kind == "voice":
            voice = item[1]
            self.neural = voice.get("engine") not in (None, "", "browser")
            await self.emit({"event": "voice", "voice": voice})
        elif kind == "answer_start":
            turn = item[1]
            if turn != self.turn_id:
                return
            if self.watching and self.thinking:
                await self._pause()   # she answers now: the watch while she worked ends
            kind = item[3] if len(item) > 3 else "answer"
            self.answer = {"turn": turn, "count": 0, "neural": self.neural, "pieces": {}, "skipped": False,
                           "speaker": item[2] if len(item) > 2 else None, "texts": {}, "played": set(),
                           "heard": None, "message_id": None, "interrupted": False, "applied": False,
                           "kind": kind, "done": False}
            self.records[turn] = self.answer
            for old in [t for t in self.records if t < turn - 3]:
                del self.records[old]
            await self.emit({"event": "answer_start", "turn_id": turn, "kind": kind,
                             "voice": "neural" if self.neural else "browser"})
        elif kind == "saved":
            _kind, turn, message_id = item
            record = self.records.get(turn)
            if record is not None and not record.get("message_id"):
                record["message_id"] = message_id
                await self._apply_cut(record)
        elif kind == "sentence":
            await self._sentence(*item[1:])
        elif kind == "answer_done":
            _kind, turn, stopped = item
            answer = self.answer
            if not answer or answer["turn"] != turn or turn != self.turn_id:
                return
            answer["done"] = True
            await self.emit({"event": "answer_done", "turn_id": turn, "sentences": answer["count"],
                             "stopped": bool(stopped)})
        elif kind == "mouth":
            await self._on_mouth(item[1])
        elif kind == "pcm":
            _kind, header, payload = item
            turn, sentence_id = header.get("turn_id"), header.get("sentence_id")
            answer = self.answer
            if not answer or turn != self.turn_id or answer["turn"] != turn or answer["skipped"]:
                return
            piece = answer["pieces"].get(sentence_id, 0)
            answer["pieces"][sentence_id] = piece + 1
            if self.connected:
                await self.send(bytes_data=vms.pack_speech_frame(sentence_id, piece, turn, payload))

    async def _sentence(self, turn, text, spoken):
        answer = self.answer
        if not answer or answer["turn"] != turn or turn != self.turn_id:
            return
        answer["count"] += 1
        sentence_id = answer["count"]
        answer["texts"][sentence_id] = text
        audio = bool(answer["neural"]) and not answer["skipped"]
        await self.emit({"event": "sentence", "turn_id": turn, "sentence_id": sentence_id, "text": text,
                         "audio": audio})
        if not audio:
            return
        try:
            queued = mouth.speak(self.session_id, turn, sentence_id, spoken, self.heard_language)
        except RuntimeError:
            queued = False
        if not queued:
            answer["neural"] = self.neural = False
            await self.emit({"event": "speech_error", "turn_id": turn, "sentence_id": sentence_id,
                             "code": "mouth_unavailable"})

    async def _on_mouth(self, event):
        name, turn = event.get("event"), event.get("turn_id")
        if name == "error":
            self.neural = False
            if self.answer:
                self.answer["neural"] = False
            log.warning("[VOICE-MODE] Her neural voice stopped (%s); the page uses the browser voice.",
                        event.get("code"))
            await self.emit({"event": "notice", "code": str(event.get("code") or "mouth_lost")})
            return
        if turn != self.turn_id or not self.answer or self.answer["turn"] != turn:
            return
        sentence_id = event.get("sentence_id")
        if name == "speech":
            await self.emit({"event": "speech", "turn_id": turn, "sentence_id": sentence_id,
                             "rate": event.get("rate"), "samples": event.get("samples"),
                             "audio_ms": event.get("audio_ms"), "synth_ms": event.get("synth_ms"),
                             "engine": event.get("engine"), "voice": event.get("voice"),
                             "envelope_ms": event.get("envelope_ms"), "envelope": event.get("envelope") or []})
        elif name == "speech_end":
            await self.emit({"event": "speech_end", "turn_id": turn, "sentence_id": sentence_id,
                             "complete": bool(event.get("complete", True))})
        elif name == "speech_error":
            await self.emit({"event": "speech_error", "turn_id": turn, "sentence_id": sentence_id,
                             "code": str(event.get("code") or "synthesis_failed")})

    async def disconnect(self, close_code):
        self.connected = False
        await self._release()
        for task in (self.pump, self.out_pump):
            if task:
                task.cancel()
