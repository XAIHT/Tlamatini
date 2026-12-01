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

One live session per web process. A second tab, or a second account, that starts
Voice Mode takes it over and the first tab is closed with 4409.
Close codes: 4401 not signed in · 4403 another site · 4409 taken over by another
tab · 4413 frame too large · 4429 too many frames.
"""
import asyncio
import json
import logging
import time
import uuid

from channels.generic.websocket import AsyncWebsocketConsumer

from . import voice_mode_settings as vms
from .chat_voice_consumer import same_origin
from .constants import VOICE_MODE_FAREWELL, VOICE_MODE_GREETING, display_name, say
from .voice_mode_runtime import ear, mouth

log = logging.getLogger(__name__)

_LIVE = {"consumer": None}
# A tab that stalled for a moment delivers its waiting frames at once; three
# seconds of frames is a stall, a sustained excess is a flood.
FRAME_BURST = 3 * vms.MAX_FRAMES_PER_SECOND
VOICE_WAIT_SECONDS = 25     # after the Ear is ready: how long the page waits for her neural voice


class VoiceAnswer:
    """The handle the chat's worker thread uses to have one answer spoken. Thread-safe:
    every call only posts to the session's ordered outbox."""

    def __init__(self, consumer):
        self._consumer = consumer
        self.turn_id = consumer.turn_id
        self.language = consumer.heard_language

    def start(self):
        self._consumer.post(("answer_start", self.turn_id))

    def say(self, sentence):
        self._consumer.post(("sentence", self.turn_id, sentence.text, sentence.spoken))

    def done(self, stopped=False):
        self._consumer.post(("answer_done", self.turn_id, bool(stopped)))


def speaker_for(user_id):
    """This account's live Voice Mode session, ready to speak an answer, or None."""
    consumer = _LIVE["consumer"]
    if (consumer is None or consumer.closing or consumer.starting or not consumer.session_id
            or getattr(consumer, "user_id", None) != user_id):
        return None
    return VoiceAnswer(consumer)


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
        self.tokens = float(FRAME_BURST)
        self.refilled = time.monotonic()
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
                await self._listen(message.get("turn_id"))
            elif action == "pause":
                await self._pause()
            elif action == "skip":
                await self._skip(message.get("turn_id"))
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
        now = time.monotonic()
        self.tokens = min(float(FRAME_BURST),
                          self.tokens + (now - self.refilled) * vms.MAX_FRAMES_PER_SECOND)
        self.refilled = now
        if self.tokens < 1:
            log.warning("[VOICE-MODE] Too many audio frames from one tab; closing its session.")
            await self._shut(4429)
            return
        self.tokens -= 1
        if not (self.session_id and self.listening and not self.starting):
            return
        try:
            _seq, _media_ms, turn_id, pcm = vms.parse_audio_frame(data)
        except ValueError:
            return
        if turn_id == self.turn_id:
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
        fixed = settings["language"]
        self.language = vms.EDITION_LANGUAGE if fixed == "auto" else fixed
        self.heard_language = self.language
        await self.emit({"event": "starting"})
        voice_task = asyncio.create_task(self._start_voice(session_id))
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

    async def _start_voice(self, session_id):
        """Her neural voice; on any problem the page speaks with the browser voice."""
        try:
            info = await asyncio.to_thread(mouth.begin, session_id, self._mouth_event, self._mouth_audio)
        except Exception as exc:  # noqa: BLE001 - the session goes on with the browser voice
            log.warning("[VOICE-MODE] Her neural voice could not start: %s", exc)
            return {"engine": "browser", "reason": str(exc)[:200]}
        if self.session_id != session_id:
            await asyncio.to_thread(mouth.end, session_id)
            return {"engine": "browser", "reason": "the session ended"}
        neural = info.get("engine") not in (None, "", "none")
        if self.session_id == session_id:
            self.neural = neural
        return {"engine": info.get("engine") if neural else "browser", "device": info.get("device", ""),
                "voices": info.get("voices", {}), "problems": list(info.get("problems") or [])[:2]}

    def _voice_late(self, session_id, task):
        """Her neural voice became ready after the session started: tell the page."""
        if task.cancelled() or task.exception() is not None or self.session_id != session_id:
            return
        voice = task.result()
        self.post(("voice", voice))

    async def _listen(self, turn_id):
        if not self.session_id or self.starting:
            raise ValueError("Voice Mode is not ready.")
        if type(turn_id) is not int or not self.turn_id < turn_id <= self.turn_id + 1000:
            raise ValueError("Invalid turn.")
        self.turn_id = turn_id
        self.listening = True
        try:
            ear.listen(self.session_id, turn_id)
        except RuntimeError:
            await self._lost()

    async def _pause(self):
        self.listening = False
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
        elif kind == "final":
            if turn != self.turn_id:
                return
            self.listening = False
            text = str(event.get("text") or "").strip()
            language = event.get("language") or self.language
            if language in ("en", "es"):
                self.heard_language = language
            # Lengths only: the words themselves are saved by the chat, never in this log.
            log.info("[VOICE-MODE] Turn %s heard: %s characters, %ss of speech, decoded in %s ms.",
                     turn, len(text), event.get("speech_seconds"), event.get("decode_ms"))
            await self.emit({"event": "final", "turn_id": turn, "text": text, "language": language,
                             "speech_seconds": event.get("speech_seconds"),
                             "decode_ms": event.get("decode_ms"),
                             "goodbye": vms.is_goodbye(text, language)})
        elif kind == "notice":
            await self.emit({"event": "notice", "code": str(event.get("code", ""))})
        elif kind == "error":
            code = str(event.get("code") or "ear_failed")
            if code == "ear_lost":
                await self._lost()
            else:
                await self.emit({"event": "error", "code": code})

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
            self.answer = {"turn": turn, "count": 0, "neural": self.neural, "pieces": {}, "skipped": False}
            await self.emit({"event": "answer_start", "turn_id": turn,
                             "voice": "neural" if self.neural else "browser"})
        elif kind == "sentence":
            await self._sentence(*item[1:])
        elif kind == "answer_done":
            _kind, turn, stopped = item
            answer = self.answer
            if not answer or answer["turn"] != turn or turn != self.turn_id:
                return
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
