# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
# agent/steering.py
"""Steering: what the user sends while Tlamatini is still working.

Angela (2026-11-29): in the middle of a request she wants to write into the
message box to correct what Tlamatini is doing, or just tell her "stop", and
have the running request read it - like Codex's steer prompt.

ONE :class:`SteerBox` per account is open while that account's request runs.
The chat consumer opens it where the account's execution lane is claimed
(``AgentConsumer.queue_llm_retrieval``). Every message the user sends while it
is open lands here instead of starting a second, competing request:

* Multi-Turn - the executor takes the queued messages at its next step
  (:meth:`SteerBox.take_for_step`) and hands them to the model, so she adjusts
  what she is doing right away. A message that arrives while she is writing
  her final answer gets one more step, so it is never lost.
* Without Multi-Turn there are no steps: the messages wait, and the consumer
  sends them as ONE next request when the current answer is out
  (:meth:`SteerBox.take_unread`).
* Cancel drops what is queued (:func:`cancel`); the page puts the words back
  in the message box, so nothing she typed is lost either.

Contracts (do NOT weaken):

- Standard library only; imports nothing from ``agent.*``. The executor's
  worker thread and the consumer's event loop both use it.
- Thread-safe: one lock per box, one for the registry.
- Never raises into a caller. A broken ``on_read`` callback can never cost
  the run.
- A message is consumed EXACTLY ONCE: read by the executor, or sent as the
  next request, or dropped by Cancel. Every drain is atomic.
"""

from __future__ import annotations

import logging
import re
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# A queue this deep is a runaway client, not a person typing.
MAX_QUEUED = 32
# One message: generous, but bounded (the model reads every character).
MAX_CHARS = 32_000

# The whole message, alone, means Cancel. Case, spaces and closing punctuation
# do not matter; anything longer is a steer ("stop the email part" is a steer).
_STOP_WORDS = frozenset({"stop", "cancel", "abort", "halt"})
_TRAILING_NOISE = re.compile(r"[\s.!¡¿?…]+$")
_LEADING_NOISE = re.compile(r"^[\s¡¿]+")

# The settings a queued message carries for the request it may become.
FLAG_KEYS = (
    "multi_turn_enabled",
    "exec_report_enabled",
    "acpx_enabled",
    "ask_execs_enabled",
    "step_by_step_enabled",
    "interactor_client_id",
    "voice_input",
    "voice_mode",
)


@dataclass
class Steer:
    """One message sent while a request was running."""

    text: str
    steer_id: str
    flags: Dict[str, Any] = field(default_factory=dict)
    received_at: float = 0.0

    @property
    def voice_input(self) -> bool:
        return self.flags.get("voice_input") is True


OnRead = Callable[[List[Steer], int], None]


class SteerBox:
    """The queue of one account's running request. See the module docstring."""

    def __init__(self, user_id: Any, owner: Any = None, on_read: Optional[OnRead] = None):
        self.user_id = user_id
        self.owner = owner
        self._on_read = on_read
        self._lock = threading.Lock()
        self._queue: List[Steer] = []
        self._closed = False
        self._cancelled = False
        # True while the CURRENT run reads messages at its steps (Multi-Turn).
        self._reads_at_steps = False

    # ── state ──────────────────────────────────────────────────────────
    @property
    def closed(self) -> bool:
        with self._lock:
            return self._closed

    @property
    def cancelled(self) -> bool:
        with self._lock:
            return self._cancelled

    @property
    def reads_at_steps(self) -> bool:
        with self._lock:
            return self._reads_at_steps

    def set_mode(self, reads_at_steps: bool) -> None:
        """Say how the run that starts now reads messages (Multi-Turn or not)."""
        with self._lock:
            self._reads_at_steps = bool(reads_at_steps)

    def pending(self) -> bool:
        with self._lock:
            return bool(self._queue)

    # ── writing (the consumer, on the event loop) ──────────────────────
    def submit(self, text: Any, steer_id: Any = "", flags: Optional[Dict[str, Any]] = None) -> Optional[Steer]:
        """Queue one message. Returns it, or None when the box is closed, the
        text is empty or the queue is full."""
        body = str(text or "")
        if not body.strip():
            return None
        clean_flags = {key: flags[key] for key in FLAG_KEYS if flags and key in flags}
        with self._lock:
            if self._closed or len(self._queue) >= MAX_QUEUED:
                return None
            steer = Steer(
                text=body[:MAX_CHARS],
                steer_id=str(steer_id or "")[:64] or uuid.uuid4().hex,
                flags=clean_flags,
                received_at=time.time(),
            )
            self._queue.append(steer)
            return steer

    # ── reading ────────────────────────────────────────────────────────
    def take_for_step(self, step: int) -> List[Steer]:
        """The executor's read at the start of a step (worker thread).

        Drains the queue atomically and reports what was read through
        ``on_read`` - outside the lock, and never raising."""
        with self._lock:
            if self._cancelled or not self._queue:
                return []
            steers, self._queue = self._queue, []
        if self._on_read is not None:
            try:
                self._on_read(steers, int(step))
            except Exception as exc:  # noqa: BLE001 - a notice must never cost the run
                logger.warning("[steering] read notice failed: %s", exc)
        return steers

    def take_unread(self) -> List[Steer]:
        """What no step read: it goes as the next request (event loop)."""
        with self._lock:
            if self._cancelled:
                return []
            steers, self._queue = self._queue, []
        return steers

    def close_if_empty(self) -> bool:
        """Close only if nothing is waiting. The check and the close are one
        atomic step, so a message can never slip in between them."""
        with self._lock:
            if self._queue:
                return False
            self._closed = True
            return True

    def cancel(self) -> List[Steer]:
        """Cancel: close the box and hand back what was queued (not sent)."""
        with self._lock:
            self._cancelled = True
            self._closed = True
            steers, self._queue = self._queue, []
        return steers

    def close(self) -> List[Steer]:
        """Close and hand back anything still queued. Idempotent."""
        with self._lock:
            self._closed = True
            steers, self._queue = self._queue, []
        return steers


# ── registry: one open box per account ──────────────────────────────────
_REGISTRY_LOCK = threading.Lock()
_BOXES: Dict[Any, SteerBox] = {}


def open_box(user_id: Any, owner: Any = None, on_read: Optional[OnRead] = None) -> SteerBox:
    """Open the box of a request that starts now. The account lane admits one
    request at a time, so a box already open here is a leftover of a request
    that never closed it: it is closed (and what it held is logged)."""
    box = SteerBox(user_id, owner=owner, on_read=on_read)
    with _REGISTRY_LOCK:
        old = _BOXES.get(user_id)
        _BOXES[user_id] = box
    if old is not None:
        try:
            lost = old.close()
            if lost:
                logger.warning("[steering] replaced an unclosed box holding %d message(s)", len(lost))
        except Exception:  # noqa: BLE001
            pass
    return box


def get_box(user_id: Any) -> Optional[SteerBox]:
    """The open box of this account, or None (nothing is running)."""
    if user_id is None:
        return None
    with _REGISTRY_LOCK:
        box = _BOXES.get(user_id)
    if box is None or box.closed:
        return None
    return box


def close_box(user_id: Any, box: SteerBox) -> List[Steer]:
    """Unregister ``box`` (only if it is still the one registered) and close it."""
    with _REGISTRY_LOCK:
        if _BOXES.get(user_id) is box:
            _BOXES.pop(user_id, None)
    try:
        return box.close()
    except Exception:  # noqa: BLE001
        return []


def cancel(user_id: Any) -> List[Steer]:
    """Cancel the account's open box: what it held is returned, not sent.
    Messages typed after this take the ordinary path."""
    with _REGISTRY_LOCK:
        box = _BOXES.pop(user_id, None)
    if box is None:
        return []
    try:
        return box.cancel()
    except Exception:  # noqa: BLE001
        return []


def reset_for_tests() -> None:
    with _REGISTRY_LOCK:
        boxes = list(_BOXES.values())
        _BOXES.clear()
    for box in boxes:
        box.close()


# ── helpers ─────────────────────────────────────────────────────────────
def is_stop_request(text: Any) -> bool:
    """True when the WHOLE message is a stop word: "stop", "Stop!", " cancel. "."""
    word = _TRAILING_NOISE.sub("", _LEADING_NOISE.sub("", str(text or ""))).lower()
    return word in _STOP_WORDS


def text_for_model(steers: List[Steer], final: bool = False) -> str:
    """The message the executor hands the model at its next step."""
    lines = ["[Messages from the user during this request, oldest first]"]
    for number, steer in enumerate(steers, 1):
        origin = "voice (speech-to-text)" if steer.voice_input else "text"
        lines.append(f"{number}. [Input origin: {origin}] {steer.text}")
    lines.append(
        "Read these messages now and adjust what you are doing. They may correct, "
        "refine, add to or replace your task. Keep the work that is still valid "
        "and briefly tell the user that you read their messages and what you changed."
    )
    if final:
        lines.append(
            "Your reply above has NOT been shown to the user yet. Take this into account, "
            "then give your complete final answer."
        )
    return "\n".join(lines)


def merge_for_next_request(steers: List[Steer]) -> Tuple[str, Dict[str, Any]]:
    """Messages no step read become ONE next request, with the settings of the
    last one (the toolbar as she left it)."""
    text = "\n\n".join(steer.text for steer in steers)
    flags = dict(steers[-1].flags) if steers else {}
    # A mixed batch still uses the last toolbar settings. Keep its origins in
    # order, separate from the message saved to history and used for retrieval.
    origins = tuple(steer.voice_input for steer in steers)
    if any(origins) and not all(origins):
        flags["steer_origins"] = origins
    return text, flags
