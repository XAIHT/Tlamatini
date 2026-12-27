"""``ws/tlamatini-controller/`` -- the chat page's side of Tlamatini-Controller.

The page logs in with its own session.  It can report its state and answer commands; it can
never send a command, name another account or choose what the agent does.
"""

from __future__ import annotations

import asyncio
import json
import logging

from channels.generic.websocket import AsyncWebsocketConsumer

from . import controller_hub as hub
from .chat_voice_consumer import same_origin

logger = logging.getLogger(__name__)

MAX_FRAME = 512 * 1024


class ControllerConsumer(AsyncWebsocketConsumer):
    page = None
    sender = None

    async def connect(self):
        user, session = self.scope.get("user"), self.scope.get("session")
        if not (user and user.is_authenticated and session and session.session_key):
            await self.close(code=4401)
            return
        if not same_origin(self.scope):
            await self.close(code=4403)
            return
        self.loop = asyncio.get_running_loop()
        self.outbox = asyncio.Queue(maxsize=32)
        try:
            self.page = hub.connect(user, session.session_key, self.emit)
        except hub.ControllerError:
            await self.close(code=4429)
            return
        await self.accept()
        self.sender = asyncio.create_task(self.send_loop())
        self.emit({"t": "hello", "page": self.page.page_id})

    def emit(self, frame):
        """Callable from any thread: the frame leaves on this socket's own loop."""
        def put():
            try:
                self.outbox.put_nowait(frame)
            except asyncio.QueueFull:
                asyncio.ensure_future(self.close(code=4429))
        self.loop.call_soon_threadsafe(put)

    async def send_loop(self):
        while True:
            frame = await self.outbox.get()
            await self.send(text_data=json.dumps(frame, ensure_ascii=False))

    async def receive(self, text_data=None, bytes_data=None):
        if not text_data or len(text_data) > MAX_FRAME:
            await self.close(code=4400)
            return
        try:
            frame = json.loads(text_data)
        except ValueError:
            frame = None
        if not isinstance(frame, dict) or frame.get("t") not in ("state", "receipt", "ping"):
            await self.close(code=4400)
            return
        if frame["t"] == "ping":
            self.emit({"t": "pong"})
            return
        hub.receive(self.page, frame)

    async def disconnect(self, code):
        if self.page is not None:
            hub.disconnect(self.page)
            self.page = None
        if self.sender is not None:
            self.sender.cancel()
            await asyncio.gather(self.sender, return_exceptions=True)
            self.sender = None
