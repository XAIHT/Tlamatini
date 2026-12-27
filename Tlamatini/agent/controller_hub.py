"""Tlamatini-Controller's hub: the one place that knows which chat pages are open.

A chat page connects over ``ws/tlamatini-controller/`` with its own login.  The pool agent
asks over a loopback, token-protected request.  The hub joins the two: one command goes to one
page, and one receipt comes back.  Nothing here clicks anything; the page does that itself.

Contracts:
* The token lives ONLY in this process's environment.  An agent that Tlamatini starts inherits
  it; Flow Pills, an MCP client or a copied folder never has it, so the agent refuses there.
* A chat call carries a ticket that names the account that asked.  It can never reach the page
  of another account.
* One command at a time per page, so two flows cannot click over each other.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import hmac
import logging
import os
import re
import secrets
import threading
import time
import webbrowser
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any, Callable, Dict

logger = logging.getLogger(__name__)

ENV_TOKEN = "TLAMATINI_CONTROLLER_TOKEN"
ENV_URL = "TLAMATINI_CONTROLLER_URL"
CHAT_PATH = "/agent/agent/"
TICKET_SECONDS = 6 * 3600
MAX_TICKETS = 512
MAX_PAGES_PER_USER = 24
MAX_TIMEOUT = 600.0
OPEN_AGAIN_SECONDS = 20.0

_LOCK = threading.RLock()
_TOKEN = ""
_TICKETS: "OrderedDict[str, Ticket]" = OrderedDict()
_PAGES: Dict[str, "Page"] = {}
_LAST_OPEN = 0.0


class ControllerError(Exception):
    """A refusal with a code the agent can report and a sentence a person can read."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code, self.message = code, message


@dataclass
class Ticket:
    user_id: str
    client_id: str
    expires: float


@dataclass
class Page:
    page_id: str
    user_id: str
    username: str
    session_key: str
    emit: Callable[[Dict[str, Any]], None]
    client_id: str = ""
    focused_at: float = field(default_factory=time.monotonic)
    visible: bool = True
    ready: bool = False
    lane: threading.Lock = field(default_factory=threading.Lock)
    pending: Dict[str, concurrent.futures.Future] = field(default_factory=dict)


# ── who may ask ───────────────────────────────────────────────────────────

def ensure_ready() -> Dict[str, str]:
    """Create the token and put it in this process's environment.  Cheap and idempotent."""
    global _TOKEN
    from . import terminal_hub

    with _LOCK:
        if not _TOKEN:
            _TOKEN = secrets.token_urlsafe(32)
        url = f"http://127.0.0.1:{terminal_hub._discover_port()}"
        os.environ[ENV_TOKEN], os.environ[ENV_URL] = _TOKEN, url
        return {"url": url, "token": _TOKEN}


def token_ok(candidate: str) -> bool:
    if not _TOKEN or not candidate:
        return False
    return hmac.compare_digest(str(candidate).encode("utf-8"), _TOKEN.encode("utf-8"))


def issue_ticket(user_id: Any, client_id: str = "") -> str:
    """One chat request's right to act on the pages of the account that asked, and no other."""
    user_id = str(user_id or "").strip()
    # A Prompt Flow Panel run has its own run key; the account that owns it is inside the key.
    flow_run = re.fullmatch(r"prompt_flow_panel_(\d+)_.+", user_id)
    if flow_run:
        user_id = flow_run.group(1)
    if not user_id:
        return ""
    ticket = secrets.token_urlsafe(18)
    now = time.monotonic()
    with _LOCK:
        for key in [k for k, t in _TICKETS.items() if t.expires <= now]:
            _TICKETS.pop(key, None)
        while len(_TICKETS) >= MAX_TICKETS:
            _TICKETS.popitem(last=False)
        _TICKETS[ticket] = Ticket(user_id, str(client_id or ""), now + TICKET_SECONDS)
    return ticket


# ── pages ─────────────────────────────────────────────────────────────────

def connect(user: Any, session_key: str, emit: Callable[[Dict[str, Any]], None]) -> Page:
    user_id = str(user.pk)
    page = Page(secrets.token_urlsafe(9), user_id, user.get_username(), str(session_key or ""), emit)
    with _LOCK:
        if sum(p.user_id == user_id for p in _PAGES.values()) >= MAX_PAGES_PER_USER:
            raise ControllerError("too_many_pages", "This account has too many chat pages open.")
        _PAGES[page.page_id] = page
    return page


def disconnect(page: Page) -> None:
    with _LOCK:
        _PAGES.pop(page.page_id, None)
        waiting, page.pending = list(page.pending.values()), {}
    for future in waiting:
        _settle(future, {"ok": False, "code": "page_closed",
                         "message": "The chat page was closed or reloaded before it answered."})


def receive(page: Page, frame: Dict[str, Any]) -> None:
    """A frame from the page: its state, or the receipt of one command."""
    kind = frame.get("t")
    if kind == "state":
        page.client_id = str(frame.get("client_id") or page.client_id)[:200]
        page.visible = bool(frame.get("visible", True))
        page.ready = True
        if frame.get("focused"):
            page.focused_at = time.monotonic()
    elif kind == "receipt":
        with _LOCK:
            future = page.pending.pop(str(frame.get("id") or ""), None)
        result = frame.get("result")
        if future is not None:
            _settle(future, result if isinstance(result, dict) else
                    {"ok": False, "code": "bad_answer", "message": "The page sent no readable receipt."})


def _settle(future: concurrent.futures.Future, result: Dict[str, Any]) -> None:
    try:
        if not future.done():
            future.set_result(result)
    except concurrent.futures.InvalidStateError:
        pass


def _pages_of(user_id: str) -> list:
    with _LOCK:
        pages = [p for p in _PAGES.values() if p.user_id == user_id and p.ready]
    return sorted(pages, key=lambda p: (p.visible, p.focused_at), reverse=True)


def _no_page(who: str = "") -> ControllerError:
    owner = f" of the account {who}" if who else ""
    return ControllerError("no_page", f"No Tlamatini chat page{owner} is open. Open the chat page and try again.")


def _best_page(user_id: str, who: str = "") -> Page:
    """The page the user looks at. It may have closed a moment ago, so 'none' is a normal answer here."""
    pages = _pages_of(user_id)
    if not pages:
        raise _no_page(who)
    return pages[0]


def resolve_page(ticket: str = "", target_user: str = "") -> Page:
    """The page this caller may act on, or the plain reason there is none."""
    if ticket:
        with _LOCK:
            grant = _TICKETS.get(ticket)
        if grant is None or grant.expires <= time.monotonic():
            raise ControllerError("bad_ticket", "This chat request is no longer valid. Ask again in the chat.")
        for page in _pages_of(grant.user_id):
            if grant.client_id and page.client_id == grant.client_id:
                return page
        return _best_page(grant.user_id)
    with _LOCK:
        accounts = {p.user_id: p.username for p in _PAGES.values() if p.ready}
    wanted = str(target_user or "").strip()
    if wanted:
        found = [uid for uid, name in accounts.items() if name.lower() == wanted.lower()]
        if not found:
            raise _no_page(wanted)
        return _best_page(found[0], wanted)
    if not accounts:
        raise _no_page()
    if len(accounts) > 1:
        names = ", ".join(sorted(accounts.values()))
        raise ControllerError("ambiguous_user", f"Several accounts have a chat page open ({names}). "
                                                "Write the one you want in target_user.")
    return _best_page(next(iter(accounts)))


# ── commands ──────────────────────────────────────────────────────────────

async def call(page: Page, action: str, name: str = "", value: Any = "", timeout: float = 60.0,
               from_chat: bool = False) -> Dict[str, Any]:
    """Send ONE command and wait for its receipt."""
    timeout = min(max(float(timeout or 60.0), 1.0), MAX_TIMEOUT)
    deadline = time.monotonic() + timeout
    while not page.lane.acquire(blocking=False):
        if time.monotonic() >= deadline:
            raise ControllerError("timeout", "Another Tlamatini-Controller step is still using this page.")
        await asyncio.sleep(0.05)
    command_id = secrets.token_urlsafe(9)
    future: concurrent.futures.Future = concurrent.futures.Future()
    try:
        with _LOCK:
            if page.page_id not in _PAGES:
                raise ControllerError("page_closed", "The chat page was closed.")
            page.pending[command_id] = future
        remaining = max(1.0, deadline - time.monotonic())
        page.emit({"t": "command", "id": command_id, "action": action, "name": name, "value": value,
                   "timeout_ms": int(remaining * 1000), "from_chat": from_chat})
        try:
            # The page has its own limit; the extra seconds let its own explanation arrive first.
            result = await asyncio.wait_for(asyncio.wrap_future(future), remaining + 5.0)
        except asyncio.TimeoutError:
            raise ControllerError("timeout", f"The page did not finish this step in {int(timeout)} s.") from None
    finally:
        with _LOCK:
            page.pending.pop(command_id, None)
        page.lane.release()
    link = result.pop("open_url", None) if isinstance(result, dict) else None
    if link:
        _open_for_page(str(link), result)
    return result


def _open_for_page(link: str, result: Dict[str, Any]) -> None:
    """The browser blocked a new tab because no person clicked; open that same page from here."""
    if not link.startswith("/") or link.startswith("//"):
        result.update(ok=False, code="refused", message="That address is outside Tlamatini.")
        return
    if not _open_browser(link):
        result.update(ok=False, code="operator_required",
                      message="The browser blocked the new tab. Allow pop-ups for Tlamatini or click it yourself.")


def _open_browser(path: str) -> bool:
    try:
        return bool(webbrowser.open(ensure_ready()["url"] + path))
    except Exception:  # noqa: BLE001 -- a missing browser is an answer, not a crash
        logger.warning("--- [CONTROLLER] the browser could not be opened", exc_info=True)
        return False


def open_chat_page() -> bool:
    """Open the chat page once; repeated requests while it loads open nothing more."""
    global _LAST_OPEN
    with _LOCK:
        if time.monotonic() - _LAST_OPEN < OPEN_AGAIN_SECONDS and _LAST_OPEN:
            return True
        _LAST_OPEN = time.monotonic()
    return _open_browser(CHAT_PATH)


def hub_status() -> Dict[str, Any]:
    with _LOCK:
        return {"pages": len(_PAGES), "accounts": len({p.user_id for p in _PAGES.values()})}
