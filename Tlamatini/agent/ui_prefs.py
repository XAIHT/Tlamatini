# Tlamatini Author Banner — Angela López Mendoza · @angelahack1
"""Every account keeps its own interface, across closing and reopening Tlamatini.

The interface remembers its customisations in the browser: panel and divider
sizes, the Terminals area, the avatar, voice and microphone choices, the
toolbar boxes, the canvas zoom and dot grid, the Run output split, the usage
range... That storage belongs to the browser, not to the account: a second
account on the same browser saw the first account's layout, the toolbar boxes
were forgotten when the browser closed, and a reinstall kept whatever the
browser still had.

This module makes the SERVER the owner of all of it:

* ``UiPreferences`` keeps, per account, every managed storage key.
* ``ui_prefs.js`` (first script in the <head> of the chat, the Agentic Control
  Panel and the Prompt Flow Panel) writes the account's saved values into the
  page's storage before any other script reads them, removes the managed keys
  the account has not saved, and sends every later change to ``save_view``.
* ``reset_view`` ("Reset all interface settings" in each panel's menu) empties
  the account's copy and deletes its Terminater / Live Editor settings.
* ``installation.json`` beside the executable (the repository root from source)
  names this installation. The installer writes a NEW one on every install, so
  the first start after a reinstall resets the interface of EVERY account
  (``reconcile``). The self-update keeps the file, so an update keeps it all.

Terminater and Live Editor behaviour (speed, shell, waits) already lives per
account in ``InteractionSettings``; reset and reinstall delete those rows too.
Everything here fails open: a problem never blocks a page.
"""
import json
import os
import threading
import time
import uuid
from datetime import datetime, timezone

from django.conf import settings
from django.core.exceptions import RequestDataTooBig
from django.db import IntegrityError, OperationalError, transaction
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.urls import reverse

from .models import InteractionSettings, UiInstallation, UiPreferences
from .path_guard import _get_application_root

INSTALLATION_FILE = "installation.json"
MAX_BODY_BYTES = 1024 * 1024
MAX_VALUE_CHARS = 64 * 1024
MAX_TOTAL_CHARS = 512 * 1024
MAX_KEY_CHARS = 200
MAX_CHANGES = 500
MAX_STAMP = 32503680000000  # 3000-01-01, in milliseconds

# localStorage keys that already carry the account id ({user} is user.pk).
LOCAL_USER_KEYS = (
    "tlamatini.chat.views.v1.{user}",               # chat canvas shown or hidden
    "tlamatini.chat.layout.v1.{user}",              # chat/canvas and composer dividers
    "tlamatini.terminals.v1.{user}",                # Terminals area: shown, layout, height
    "tlamatini.interaction.appearance.v1.{user}",   # Live Editor and Terminater look
    "tlamatini.acp.layout.v1.{user}",               # Agentic Control Panel divider and zoom
    "tlamatini.prompting-flow.layout.v1.{user}",    # Prompt Flow Panel sizes, output and zoom
    "tlamatini.usage.range.v1.{user}",              # About > Usage range
)
# localStorage keys the pages share between the accounts of one browser.
LOCAL_SHARED_KEYS = (
    "tlm_avatar_size",           # avatar size, docked or floating
    "tlm_voice_settings",        # Config > Voice
    "tlm_voice_mode_v1",         # Config > Voice Mode
    "tlm_voice_pack_asked_v1",   # the voice-files question was answered
    "tlm_mic_settings_v1",       # Config > Mic
    "acp-canvas-grid",           # Agentic Control Panel dot grid
)
LOCAL_SHARED_PREFIXES = (
    "tlm_compact_dialog_hidden:",  # "do not show again" of the Compact mode dialog
)
# sessionStorage keys: the toolbar boxes.
SESSION_KEYS = (
    "multiTurnEnabled",
    "execReportEnabled",
    "acpxEnabled",
    "askExecsEnabled",
    "stepByStepEnabled",
    "internetEnabled",
)

TEXT = {
    "title": "Reset interface",
    "confirm": "Reset every interface setting for your account?",
    "detail": (
        "Panel sizes, terminals, avatar, voice and microphone choices, toolbar boxes, "
        "Live Editor and Terminater settings go back to their defaults. "
        "Chats, files, flows and models are not touched."
    ),
    "ok": "Reset",
    "cancel": "Cancel",
    "failed": "The interface could not be reset.",
    "other_account": "This page belongs to another account. Reload it.",
    "reinstalled": "Tlamatini was installed again. Reload the page.",
    "too_much": "The interface settings are too large to save.",
    "busy": "The interface settings could not be saved right now.",
    "bad_request": "The interface settings could not be read.",
}

_lock = threading.Lock()
_save_lock = threading.Lock()
_reconciled = None


class _TooLarge(Exception):
    """The account's saved interface would pass MAX_TOTAL_CHARS."""


def installation_path():
    """installation.json beside the executable (the repository root from source)."""
    return os.path.join(_get_application_root(), INSTALLATION_FILE)


def _read_identity(path):
    """Return (identity or None, the file exists)."""
    try:
        with open(path, "r", encoding="utf-8-sig") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        return None, False
    except (OSError, ValueError):
        return None, True
    if not isinstance(data, dict):
        return None, True
    install_id = str(data.get("install_id") or "").strip()
    if not install_id or len(install_id) > 64:
        return None, True
    return {"install_id": install_id, "origin": str(data.get("origin") or "")}, True


def _create_identity(path):
    identity = {
        "install_id": uuid.uuid4().hex,
        "origin": "runtime",
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        return _read_identity(path)[0]
    except OSError as exc:
        print(f"--- [UI-PREFS] could not write {INSTALLATION_FILE}: {exc}")
        return None
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        json.dump(identity, handle, indent=2)
    return identity


def read_installation(create=True):
    """The identity of this installation; created on the first start when missing.

    A file that exists but cannot be read is NOT replaced: replacing it would
    reset every account's interface because of a damaged file.
    """
    path = installation_path()
    identity, exists = _read_identity(path)
    if identity is None and not exists and create:
        identity = _create_identity(path)
    return identity


def _forget_every_account():
    saved = UiPreferences.objects.count()
    UiPreferences.objects.all().delete()
    InteractionSettings.objects.all().delete()
    return saved


def reconcile():
    """Reset the saved interface of every account once, after an install.

    Returns the installation id, or None when it cannot be checked. Fail-open:
    the pages keep working with the browser's own storage.
    """
    global _reconciled
    if _reconciled:
        return _reconciled
    with _lock:
        if _reconciled:
            return _reconciled
        try:
            identity = read_installation(create=True)
            if not identity:
                return None
            install_id = identity["install_id"]
            from_installer = identity.get("origin") == "installer"
            with transaction.atomic():
                row = UiInstallation.objects.select_for_update().filter(pk=1).first()
                if row is None:
                    if from_installer:
                        saved = _forget_every_account()
                        print(f"--- [UI-PREFS] new installation: every account starts with the default interface ({saved} saved)")
                    # An update to this version (no installer identity) adopts what the
                    # browser already remembers, so nobody loses the current layout.
                    UiInstallation.objects.create(pk=1, install_id=install_id, adopt_legacy=not from_installer)
                elif row.install_id != install_id:
                    saved = _forget_every_account()
                    row.install_id = install_id
                    row.adopt_legacy = False
                    row.save(update_fields=["install_id", "adopt_legacy", "updated_at"])
                    print(f"--- [UI-PREFS] reinstall detected: the saved interface of every account was reset ({saved} saved)")
            _reconciled = install_id
            return install_id
        except Exception as exc:
            print(f"--- [UI-PREFS] could not check the installation: {exc}")
            return None


def managed_spec(user_id):
    """The storage keys ui_prefs.js keeps on the server for this account."""
    user = str(user_id)
    return {
        "local": [key.format(user=user) for key in LOCAL_USER_KEYS] + list(LOCAL_SHARED_KEYS),
        "local_shared": list(LOCAL_SHARED_KEYS),
        "local_prefixes": list(LOCAL_SHARED_PREFIXES),
        "session": list(SESSION_KEYS),
    }


def _managed_checker(spec):
    local = set(spec["local"])
    session = set(spec["session"])
    prefixes = tuple(spec["local_prefixes"])

    def check(full_key):
        if not isinstance(full_key, str) or len(full_key) > MAX_KEY_CHARS:
            return False
        area, separator, key = full_key.partition(":")
        if not separator or not key:
            return False
        if area == "local":
            return key in local or any(key.startswith(p) and len(key) > len(p) for p in prefixes)
        if area == "session":
            return key in session
        return False

    return check


def is_managed(user_id, full_key):
    """True when "local:<key>" or "session:<key>" is kept for this account."""
    return _managed_checker(managed_spec(user_id))(full_key)


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    value = int(value)
    return value if 0 <= value <= MAX_STAMP else None


def _keep_every_key(_key):
    return True


def _clean_saved(data, check=None):
    keep = check or _keep_every_key
    data = data if isinstance(data, dict) else {}
    values = data.get("values") if isinstance(data.get("values"), dict) else {}
    stamps = data.get("stamps") if isinstance(data.get("stamps"), dict) else {}
    clean_values = {k: v for k, v in values.items() if isinstance(k, str) and isinstance(v, str) and keep(k)}
    clean_stamps = {}
    for key, stamp in stamps.items():
        number = _number(stamp)
        if isinstance(key, str) and number is not None and keep(key):
            clean_stamps[key] = number
    return {"values": clean_values, "stamps": clean_stamps, "reset_at": _number(data.get("reset_at")) or 0}


def _csrf_header():
    name = getattr(settings, "CSRF_HEADER_NAME", "") or "HTTP_X_CSRFTOKEN"
    if name.startswith("HTTP_"):
        name = name[5:]
    return name.replace("_", "-")


def boot_context(request):
    """The JSON a page hands to ui_prefs.js; None for an anonymous request."""
    user = getattr(request, "user", None)
    if not getattr(user, "is_authenticated", False):
        return None
    install_id = reconcile() or ""
    try:
        spec = managed_spec(user.pk)
        row = UiPreferences.objects.filter(user_id=user.pk).first()
        meta = UiInstallation.objects.filter(pk=1).first()
        data = _clean_saved(row.data if row else None, _managed_checker(spec))
        return {
            "user": str(user.pk),
            "install": install_id,
            "exists": row is not None,
            "adopt": bool(meta and meta.adopt_legacy),
            "revision": row.revision if row else 0,
            "values": data["values"],
            "stamps": data["stamps"],
            "reset_at": data["reset_at"],
            "save_url": reverse("ui_prefs_save"),
            "reset_url": reverse("ui_prefs_reset"),
            "csrf": get_token(request),
            "csrf_cookie": settings.CSRF_COOKIE_NAME,
            "csrf_header": _csrf_header(),
            "managed": spec,
            "text": TEXT,
        }
    except Exception as exc:
        print(f"--- [UI-PREFS] could not read the saved interface of account {user.pk}: {exc}")
        return None


def _json_error(status, code):
    return JsonResponse({"ok": False, "error": code, "message": TEXT.get(code, TEXT["failed"])}, status=status)


def _read_body(request):
    try:
        length = int(request.META.get("CONTENT_LENGTH") or 0)
    except ValueError:
        length = 0
    if length > MAX_BODY_BYTES:
        return None, _json_error(413, "too_much")
    try:
        raw = request.body
    except RequestDataTooBig:
        return None, _json_error(413, "too_much")
    if len(raw) > MAX_BODY_BYTES:
        return None, _json_error(413, "too_much")
    try:
        body = json.loads(raw.decode("utf-8") or "{}")
    except (UnicodeDecodeError, ValueError):
        return None, _json_error(400, "bad_request")
    if not isinstance(body, dict):
        return None, _json_error(400, "bad_request")
    return body, None


def _check_owner(request, body):
    """The page must belong to the signed-in account and to this installation."""
    user = getattr(request, "user", None)
    if not getattr(user, "is_authenticated", False):
        return _json_error(403, "other_account")
    if str(body.get("user") or "") != str(user.pk):
        return _json_error(409, "other_account")
    if str(body.get("install") or "") != (reconcile() or ""):
        return _json_error(409, "reinstalled")
    return None


def save_view(request):
    """POST {user, install, changes: {"area:key": [value or null, stamp]}}."""
    body, error = _read_body(request)
    if error:
        return error
    error = _check_owner(request, body)
    if error:
        return error
    changes = body.get("changes")
    if not isinstance(changes, dict) or len(changes) > MAX_CHANGES:
        return _json_error(400, "bad_request")
    user_id = request.user.pk
    check = _managed_checker(managed_spec(user_id))
    accepted = {}
    for key, entry in changes.items():
        if not check(key):
            continue
        if not isinstance(entry, list) or len(entry) != 2:
            return _json_error(400, "bad_request")
        value, stamp = entry[0], _number(entry[1])
        if stamp is None or (value is not None and not isinstance(value, str)):
            return _json_error(400, "bad_request")
        if value is not None and len(value) > MAX_VALUE_CHARS:
            return _json_error(413, "too_much")
        accepted[key] = (value, stamp)
    if not accepted:
        return JsonResponse({"ok": True, "applied": 0})
    last = None
    for attempt in range(3):
        try:
            with _save_lock, transaction.atomic():
                row, _created = UiPreferences.objects.select_for_update().get_or_create(user_id=user_id)
                data = _clean_saved(row.data, check)
                values, stamps, reset_at = data["values"], data["stamps"], data["reset_at"]
                applied = 0
                for key, (value, stamp) in accepted.items():
                    # An older change never overwrites a newer one, nor survives a reset.
                    if stamp < reset_at or stamp < stamps.get(key, 0):
                        continue
                    if value is None:
                        values.pop(key, None)
                    else:
                        values[key] = value
                    stamps[key] = stamp
                    applied += 1
                if sum(len(k) + len(v) for k, v in values.items()) > MAX_TOTAL_CHARS:
                    raise _TooLarge()
                if applied:
                    row.data = {"values": values, "stamps": stamps, "reset_at": reset_at}
                    row.revision += 1
                    row.save()
                return JsonResponse({"ok": True, "applied": applied, "revision": row.revision})
        except _TooLarge:
            return _json_error(413, "too_much")
        except (IntegrityError, OperationalError) as exc:
            last = exc
            time.sleep(0.2 * (attempt + 1))
    print(f"--- [UI-PREFS] could not save the interface of account {user_id}: {last}")
    return _json_error(503, "busy")


def _hide_terminals(user_id):
    """Reset the account's Terminals area in the running terminal hub too.

    The hub keeps each account's Terminals layout in memory and sends it to every
    page that connects, so clearing only the saved settings brought the terminals
    back on the next page load. Fail-open: with no hub, or no terminals for this
    account, there is nothing to clear, and a hub is never started just for this.
    """
    try:
        from . import terminal_hub

        if not terminal_hub.hub_exists():
            return False
        hub = terminal_hub.get_hub()
        key = str(user_id)
        try:
            hub.space(key, create=False)
        except Exception:
            return False  # this account has no terminals yet
        result = hub.call("layout", {"user": key, "layout": "tabs", "area": "dock", "show": False})
        return bool(result.get("ok"))
    except Exception as exc:
        print(f"--- [UI-PREFS] could not reset the Terminals area of account {user_id}: {exc}")
        return False


def reset_view(request):
    """POST {user, install, t}: the account's interface goes back to the defaults."""
    body, error = _read_body(request)
    if error:
        return error
    error = _check_owner(request, body)
    if error:
        return error
    reset_at = _number(body.get("t")) or int(time.time() * 1000)
    user_id = request.user.pk
    last = None
    for attempt in range(3):
        try:
            with _save_lock, transaction.atomic():
                row, _created = UiPreferences.objects.select_for_update().get_or_create(user_id=user_id)
                row.data = {"values": {}, "stamps": {}, "reset_at": reset_at}
                row.revision += 1
                row.save()
                InteractionSettings.objects.filter(user_id=user_id).delete()
            _hide_terminals(user_id)
            print(f"--- [UI-PREFS] account {user_id} reset its interface to the defaults")
            return JsonResponse({"ok": True, "revision": row.revision, "reset_at": reset_at})
        except (IntegrityError, OperationalError) as exc:
            last = exc
            time.sleep(0.2 * (attempt + 1))
    print(f"--- [UI-PREFS] could not reset the interface of account {user_id}: {last}")
    return _json_error(503, "failed")
