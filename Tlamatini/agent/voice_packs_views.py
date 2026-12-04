# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""HTTP surface of Voice Mode's voice packs (Config -> Voice Mode, and the first Talk).

GET  /agent/voice_packs/          every pack: installed, downloading (how far), failed (why), and
                                  whether this computer's NVIDIA card can run her voice.
POST /agent/voice_packs/start/    {"pack": "her_voice" | "processor_voice"}: download it, because
                                  the person just asked. This is the only way a download starts.
POST /agent/voice_packs/cancel/   {"pack": ...}: stop that download; its files are deleted.

Login and the CSRF token guard every call (urls.py: secure_get / secure_post). A failure is
answered with ``ok: false`` and the reason, which the page shows as it is.
"""
import json

from django.http import JsonResponse

from . import voice_packs
from .voice_mode_runtime import developer_voice


def _pack(request):
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, ValueError):
        return None
    pack = data.get("pack") if isinstance(data, dict) else None
    return pack if pack in voice_packs.PINS else None


def status_view(request):
    data = voice_packs.status()
    # A source checkout with the developer's voice environment speaks without any pack.
    data["developer_voice"] = developer_voice()
    return JsonResponse(data)


def start_view(request):
    pack = _pack(request)
    if pack is None:
        return JsonResponse({"ok": False, "error": "unknown voice pack"}, status=400)
    return JsonResponse(voice_packs.start(pack))


def cancel_view(request):
    pack = _pack(request)
    if pack is None:
        return JsonResponse({"ok": False, "error": "unknown voice pack"}, status=400)
    return JsonResponse(voice_packs.cancel(pack))
