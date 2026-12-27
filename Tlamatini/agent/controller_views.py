"""``POST /agent/tlamatini_controller/api/`` -- the pool agent's side of Tlamatini-Controller.

Loopback only, with the token that only agents started by this Tlamatini inherit.  The view is
asynchronous: it waits for the page's receipt without holding a worker thread.
"""

from __future__ import annotations

import ipaddress
import json
import logging

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from . import controller_hub as hub

logger = logging.getLogger(__name__)

MAX_BODY = 256 * 1024


def _refuse(code, message, status=200):
    return JsonResponse({"ok": False, "code": code, "message": message}, status=status)


def _is_loopback(request):
    try:
        return ipaddress.ip_address(request.META.get("REMOTE_ADDR") or "").is_loopback
    except ValueError:
        return False


@csrf_exempt
async def controller_api_view(request):
    if request.method != "POST":
        return _refuse("method", "Use POST.", 405)
    if not _is_loopback(request):
        return _refuse("refused", "Tlamatini-Controller only answers on this computer.", 403)
    if not hub.token_ok(request.headers.get("X-Tlamatini-Controller-Token", "")):
        return _refuse("refused", "Tlamatini-Controller only works when Tlamatini starts it.", 403)
    if len(request.body) > MAX_BODY:
        return _refuse("too_large", "The request is too long.", 413)
    try:
        body = json.loads(request.body.decode("utf-8"))
        if not isinstance(body, dict):
            raise ValueError("not an object")
    except (ValueError, UnicodeDecodeError):
        return _refuse("bad_request", "The request is not valid JSON.", 400)
    ticket = str(body.get("ticket") or "")
    operation = str(body.get("op") or "")
    try:
        if operation == "open_page":
            if ticket or not hub.open_chat_page():
                return _refuse("operator_required", "Open the Tlamatini chat page in your browser.")
            return JsonResponse({"ok": True, "message": "I opened the chat page."})
        page = hub.resolve_page(ticket, str(body.get("target_user") or ""))
        if operation == "page":
            return JsonResponse({"ok": True, "user": page.username, "page": page.page_id})
        if operation != "call":
            return _refuse("bad_request", f"I don't know the operation '{operation}'.", 400)
        result = await hub.call(page, str(body.get("action") or ""), str(body.get("name") or ""),
                                body.get("value", ""), body.get("timeout") or 60.0, bool(ticket))
        logger.info("--- [CONTROLLER] %s %s -> %s", body.get("action"), str(body.get("name") or "")[:80],
                    "ok" if result.get("ok") else result.get("code"))
        return JsonResponse(result)
    except hub.ControllerError as exc:
        return _refuse(exc.code, exc.message)
    except (TypeError, ValueError):
        return _refuse("bad_request", "One of the values has the wrong form.", 400)
