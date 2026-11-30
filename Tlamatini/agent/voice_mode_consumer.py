# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode WebSocket: a hands-free spoken conversation with Tlamatini (Phase 1).

The browser streams 20 ms microphone frames only while it is the user's turn. The
Ear worker decides when the sentence has really ended and sends back the words; the
browser posts them through the ordinary chat form, so they are saved in the chat
history exactly like typed messages, and it speaks the whole answer with the
existing browser voice before the next turn (half-duplex).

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
from .voice_mode_runtime import ear

log = logging.getLogger(__name__)

_LIVE = {"consumer": None}
# A tab that stalled for a moment delivers its waiting frames at once; three
# seconds of frames is a stall, a sustained excess is a flood.
FRAME_BURST = 3 * vms.MAX_FRAMES_PER_SECOND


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
        self.tokens = float(FRAME_BURST)
        self.refilled = time.monotonic()
        self.pump = None
        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close(code=4401)
            return
        if not same_origin(self.scope):
            await self.close(code=4403)
            return
        await self.accept()
        self.connected = True
        self.name = display_name(user)
        self.loop = asyncio.get_running_loop()
        self.events = asyncio.Queue()
        self.pump = asyncio.create_task(self._pump())

    async def emit(self, event):
        if self.connected:
            await self.send(text_data=json.dumps(event))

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
        self.turn_id, self.listening = 0, False
        fixed = settings["language"]
        self.language = vms.EDITION_LANGUAGE if fixed == "auto" else fixed
        await self.emit({"event": "starting"})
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
        log.info("[VOICE-MODE] Session %s started (%s, %s).", session_id[:8], settings["preset"],
                 settings["language"])
        await self.emit({"event": "ready", "greeting": say(VOICE_MODE_GREETING, self.name),
                         "farewell": say(VOICE_MODE_FAREWELL, self.name),
                         "settings": settings, "ear": ear.info})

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
        if _LIVE["consumer"] is self:
            _LIVE["consumer"] = None
        if session_id and not self.starting:
            try:
                await asyncio.to_thread(ear.end, session_id)
            except Exception:
                log.exception("[VOICE-MODE] Could not end the listening session.")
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

    async def disconnect(self, close_code):
        self.connected = False
        await self._release()
        if self.pump:
            self.pump.cancel()
