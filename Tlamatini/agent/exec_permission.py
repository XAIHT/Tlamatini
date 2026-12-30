# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
# agent/exec_permission.py
"""Ask-Execs permission broker.

Bridges the **synchronous** Multi-Turn tool executor (which runs in a worker
thread via ``sync_to_async(ask_rag, thread_sensitive=False)``) with the
**asynchronous** WebSocket consumer, so the executor can BLOCK on a per-tool
permission prompt rendered in the browser before it runs a state-changing
Tool / MCP / Agent.

Flow:

1. The consumer creates one :class:`ExecPermissionBroker` per request and
   registers it under the user's id with :func:`register_broker`. Its
   ``emit`` callback schedules a WebSocket ``exec_permission_request`` frame
   onto the consumer's event loop (``asyncio.run_coroutine_threadsafe``).
2. The executor thread calls :meth:`ExecPermissionBroker.request_permission`
   with a detail dict. That emits the frame and BLOCKS on a
   :class:`threading.Event` until the browser answers, the request is
   cancelled, or the broker is closed.
3. The browser shows the modal dialog and sends back an
   ``exec-permission-response`` frame. The consumer routes it to
   :func:`resolve_permission`, which sets the event and unblocks the executor.

Safety contract (mirrors the orphan reaper's "never break the chat path"):

- Blocking is cancel-aware: it polls this run's cancellation latch on
  a short tick so a mid-flight Cancel never deadlocks the worker thread.
- If the emit itself fails (loop gone, socket closed), the request resolves to
  ``"deny"`` — when Ask Execs is on we must never run an unconfirmed
  state-changing tool just because the round-trip broke.
- :meth:`close` resolves every still-pending request to ``"deny"`` so a
  disconnect / request teardown can never leave the executor blocked forever.
"""

import logging
import threading
import uuid
from contextvars import ContextVar
from typing import Any, Callable, Dict, Optional

from .cancellation import is_generation_cancelled

logger = logging.getLogger(__name__)

# Registry of live brokers keyed by the consumer's user id. Exactly one broker
# is active per in-flight request (the chain runs under the consumer's
# rag_lock), so a flat dict keyed by user id is sufficient and lets the
# ``exec-permission-response`` handler find the right broker without threading
# a token through the whole chain.
_REGISTRY_LOCK = threading.Lock()
_BROKERS: Dict[Any, "ExecPermissionBroker"] = {}

# The chat request that is running: a function that says if Ask Execs is on and which broker asks,
# and where the request came from ("chat" or "phone"). None outside a chat, for example in a flow.
_REQUEST: ContextVar[Optional[tuple]] = ContextVar("exec_permission_request", default=None)


class _PendingPermission:
    __slots__ = ("event", "decision")

    def __init__(self) -> None:
        self.event = threading.Event()
        self.decision: Optional[str] = None


class ExecPermissionBroker:
    """One-request bridge for the Ask-Execs permission prompt."""

    # Poll granularity while blocked, so a Cancel (or broker close) can unblock
    # the worker thread promptly without busy-waiting.
    _WAIT_TICK_SECONDS = 0.25

    def __init__(self, emit: Callable[[Dict[str, Any]], None],
                 run_user_id: Any = None, run_epoch: Optional[int] = None,
                 on_resolved: Optional[Callable[[Dict[str, Any]], None]] = None):
        self._emit = emit
        self._on_resolved = on_resolved
        # This run's cancellation identity (Angela, 2026-07-14). Both default to None
        # → legacy boolean-only behaviour, so existing constructions/tests are
        # unaffected. Without them a Cancel raised WHILE a Proceed/Deny prompt is
        # blocking could never resolve it (the old boolean was cleared milliseconds
        # later by the cancel handler itself), so the executor thread parked forever
        # and the Send button stayed stuck on "Cancel" — the mirror image of the bug
        # this whole change set exists to kill.
        self._run_user_id = run_user_id
        self._run_epoch = run_epoch
        self._lock = threading.Lock()
        self._pending: Dict[str, _PendingPermission] = {}
        self._closed = False
        # When the user unchecks "Ask Execs" WHILE this run is in flight, the
        # consumer flips this flag via :meth:`set_auto_proceed`. From then on
        # every tool auto-proceeds for the REMAINDER of the request (no prompt
        # emitted). Re-checking the box flips it back so prompting resumes.
        self._auto_proceed = False

    def request_permission(self, detail: Dict[str, Any]) -> str:
        """Emit a permission request and BLOCK until answered.

        Returns ``"proceed"`` or ``"deny"``. Always returns ``"deny"`` on any
        failure / cancel / close so an unconfirmed execution never slips
        through while Ask Execs is enabled. If the user relaxed the gate
        mid-run (``_auto_proceed``), returns ``"proceed"`` immediately without
        emitting a prompt.
        """
        request_id = uuid.uuid4().hex
        pending = _PendingPermission()
        with self._lock:
            if self._closed:
                return "deny"
            if self._auto_proceed:
                # User turned Ask Execs off mid-run — stop prompting for the
                # rest of this request and let the tool run.
                return "proceed"
            self._pending[request_id] = pending

        payload = dict(detail or {})
        payload["request_id"] = request_id
        decision = "deny"
        try:
            try:
                self._emit(payload)
            except Exception as exc:  # noqa: BLE001
                logger.error("[ExecPermissionBroker] emit failed (%s); denying.", exc)
                return decision
            while True:
                if pending.event.wait(self._WAIT_TICK_SECONDS):
                    with self._lock:
                        decision = pending.decision or "deny"
                    return decision
                if is_generation_cancelled(self._run_user_id, self._run_epoch):
                    self.resolve(request_id, "deny")
        finally:
            with self._lock:
                self._pending.pop(request_id, None)
            # Retire this exact prompt in every observing window before execution
            # resumes, including denial, cancellation and request teardown.
            if self._on_resolved is not None:
                try:
                    self._on_resolved({"request_id": request_id, "decision": decision})
                except Exception as exc:  # noqa: BLE001
                    logger.warning("[ExecPermissionBroker] resolution notification failed: %s", exc)

    def resolve(self, request_id: str, decision: str) -> bool:
        """Resolve a pending request from the browser's response frame.

        Returns True if a matching pending request was found and resolved.
        """
        normalized = "proceed" if str(decision).strip().lower() == "proceed" else "deny"
        with self._lock:
            pending = self._pending.get(request_id)
            if self._closed or pending is None or pending.decision is not None:
                return False
            pending.decision = normalized
            pending.event.set()
        return True

    def set_auto_proceed(self, enabled: bool) -> None:
        """Relax (``enabled=True``) or re-arm (``enabled=False``) the gate for
        the REMAINDER of this request.

        Called when the user toggles the "Ask Execs" checkbox WHILE the run is
        already executing. When relaxed, every subsequent
        :meth:`request_permission` returns ``"proceed"`` without emitting a
        prompt, and any prompt currently blocking the executor is resolved to
        ``"proceed"`` right away (so an open dialog stops blocking the chain).
        When re-armed, future tools prompt again. No-op once :meth:`close` has
        run — a torn-down request must never spring back to life.
        """
        with self._lock:
            if self._closed:
                return
            self._auto_proceed = bool(enabled)
            if not self._auto_proceed:
                return
            for pending in self._pending.values():
                if pending.decision is None:
                    pending.decision = "proceed"
                    pending.event.set()

    def close(self) -> None:
        """Resolve every still-pending request to ``deny`` and stop accepting
        new ones. Idempotent."""
        with self._lock:
            self._closed = True
            for pending in self._pending.values():
                if pending.decision is None:
                    pending.decision = "deny"
                    pending.event.set()


def bind_request(state: Callable[[], tuple], origin: str = "chat"):
    """``state`` returns (Ask Execs is on, broker) at that moment. Returns the token for ``release_request``."""
    return _REQUEST.set((state, origin))


def release_request(token) -> None:
    _REQUEST.reset(token)


def request_origin() -> str:
    """"chat" or "phone" inside a chat request; "" anywhere else."""
    bound = _REQUEST.get()
    return bound[1] if bound else ""


def ask_if_enabled(detail: Dict[str, Any]) -> str:
    """Proceed / Deny for a tool that knows which of its own steps matter.

    The Ask Execs box decides: with it off nothing is asked and the answer is "proceed". With it on
    and nobody to ask, the answer is "deny"."""
    bound = _REQUEST.get()
    if bound is None:
        return "deny"
    enabled, broker = bound[0]()
    if not enabled:
        return "proceed"
    return broker.request_permission(detail) if broker is not None else "deny"


def register_broker(key: Any, broker: ExecPermissionBroker) -> None:
    """Register ``broker`` under ``key`` (the user id). Any broker already
    registered under the same key is closed first so a stale request can never
    leave the executor blocked."""
    with _REGISTRY_LOCK:
        old = _BROKERS.get(key)
        _BROKERS[key] = broker
    if old is not None:
        try:
            old.close()
        except Exception:  # noqa: BLE001
            pass


def get_broker(key: Any) -> Optional[ExecPermissionBroker]:
    with _REGISTRY_LOCK:
        return _BROKERS.get(key)


def unregister_broker(key: Any, broker: Optional[ExecPermissionBroker] = None) -> None:
    """Remove and close the broker registered under ``key``.

    Pass the SPECIFIC ``broker`` this request registered: two concurrent same-user
    requests (two browser tabs) share the same ``key`` (the user id), so a finished
    request's teardown must only close ITS OWN broker — never a sibling's still-live
    broker (which would resolve the sibling's pending prompt to "deny" and halt its
    chain). Omitting ``broker`` keeps the legacy unconditional behavior. (re-audit [1])
    """
    with _REGISTRY_LOCK:
        current = _BROKERS.get(key)
        if broker is not None and current is not broker:
            # A newer request replaced us under this key — leave its live broker alone.
            return
        _BROKERS.pop(key, None)
        target = current
    if target is not None:
        try:
            target.close()
        except Exception:  # noqa: BLE001
            pass


def resolve_permission(key: Any, request_id: str, decision: str) -> bool:
    """Route a browser ``exec-permission-response`` to the right broker."""
    broker = get_broker(key)
    if broker is None:
        return False
    return broker.resolve(request_id, decision)


def set_broker_auto_proceed(key: Any, auto_proceed: bool) -> bool:
    """Relax / re-arm the live broker registered under ``key`` mid-run.

    Called when the user toggles "Ask Execs" while a run is in flight. Returns
    True if a broker was found (a run gated by Ask Execs is executing), False
    otherwise (nothing to relax — e.g. the run started with Ask Execs off, so
    no broker was ever registered)."""
    broker = get_broker(key)
    if broker is None:
        return False
    broker.set_auto_proceed(auto_proceed)
    return True
