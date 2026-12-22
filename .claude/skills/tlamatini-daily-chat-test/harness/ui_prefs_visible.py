"""Visible end-to-end check: each account's interface comes back after a restart.

Phase 1: in a fresh browser, account A changes its interface on the chat page,
the Agentic Control Panel and the Prompt Flow Panel.
Phase 2: the server restarts. A's interface must come back in a fresh browser.
Account B must see the defaults in the same browser right after A, A must get
its interface back again, and View > Reset must bring every panel back to the
defaults.
Phase 3: fresh browsers for B, and for A after the reset, show the defaults.

The browser is HEADED (real Chrome) on the desktop and Shoter takes every photo.
Exit codes: 0 every check passed, 1 a check failed, 3 the environment refused
(the reason is printed).
"""
import ctypes
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SPANISH = os.path.basename(REPO).lower().endswith("spanish")
EDITION = "es" if SPANISH else "en"
PORT = 8032 if SPANISH else 8031
APP_PORT = 8052 if SPANISH else 8000
HELPER_PORTS = (8752, 50052) if SPANISH else (8765, 50051)

os.environ["TLAMATINI_BASE_URL"] = "http://127.0.0.1:%d" % PORT
os.environ.pop("CONFIG_PATH", None)
sys.path.insert(0, HERE)

import config as C  # noqa: E402
from preflight import ensure_ready  # noqa: E402
from shoter_shot import take_shot  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

try:
    import psutil  # noqa: E402
except Exception:
    psutil = None

NL = chr(10)
RUN_DIR = os.path.join(REPO, "Temp", "ui-prefs-visible")
PHOTOS_DIR = os.path.join(RUN_DIR, "photos")
RUN_LOG = os.path.join(RUN_DIR, "run.log")
DONE_FILE = os.path.join(RUN_DIR, "done.txt")
MANAGE_DIR = os.path.join(REPO, "Tlamatini")
SERVER_LOG = os.path.join(MANAGE_DIR, "tlamatini.log")
LOG_BACKUP = os.path.join(RUN_DIR, "tlamatini.log.before-test")
HUB_FILE = os.path.join(REPO, "Temp", ".terminater_hub.json")
HUB_BACKUP = os.path.join(RUN_DIR, "terminater_hub.json.before-test")
IDENTITY_FILE = os.path.join(REPO, "installation.json")

USER_A = "uiprefs_a"
USER_B = "uiprefs_b"
PASSWORD = "UiPrefs-Visible-2026!"
EXPECT_DIALOG = {"editor_wpm": "140", "editor_font": "16", "terminal_wpm": "70"}

CHAT_URL = C.BASE_URL + C.CHAT_PATH
ACP_URL = C.BASE_URL + "/agent/agentic_control_panel/"
PFP_URL = C.BASE_URL + "/agent/prompt_flow_panel/"

RESULTS = []
HTTP = []
CONSOLE = []
DEFAULTS = {}
CHANGED = {}


# --------------------------------------------------------------------- output
def say(msg):
    line = "%s  %s" % (time.strftime("%H:%M:%S"), msg)
    print(line, flush=True)
    try:
        with open(RUN_LOG, "a", encoding="utf-8") as fh:
            fh.write(line + NL)
    except OSError:
        pass


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    say("[%s] %s%s" % ("PASS" if ok else "FAIL", name, " -- " + detail if detail else ""))
    return bool(ok)


def near(a, b, tolerance):
    try:
        return abs(float(a) - float(b)) <= tolerance
    except (TypeError, ValueError):
        return False


def moved(before, after, tolerance=0.4):
    try:
        return abs(float(after) - float(before)) > tolerance
    except (TypeError, ValueError):
        return False


def section(name, fn, *args):
    try:
        return fn(*args)
    except Exception as exc:
        check(name + " ran to the end", False, "%s: %s" % (type(exc).__name__, str(exc)[:300]))
        say(traceback.format_exc()[-1500:])
        return None


# ------------------------------------------------------------------ processes
def pid_on_port(port):
    if psutil is not None:
        try:
            for conn in psutil.net_connections(kind="tcp"):
                if conn.status == psutil.CONN_LISTEN and conn.laddr and conn.laddr.port == port and conn.pid:
                    return conn.pid
            return None
        except Exception:
            pass
    try:
        out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True,
                             timeout=30).stdout
    except Exception:
        return None
    for line in out.splitlines():
        parts = line.split()
        if (len(parts) >= 5 and parts[1].endswith(":%d" % port)
                and parts[3].upper() in ("LISTENING", "ESCUCHANDO")):
            try:
                return int(parts[4])
            except ValueError:
                return None
    return None


def describe_pid(pid):
    if psutil is None or not pid:
        return ""
    try:
        proc = psutil.Process(pid)
    except Exception:
        return ""
    bits = []
    try:
        bits.append(" ".join(proc.cmdline()))
    except Exception:
        pass
    try:
        bits.append(proc.cwd())
    except Exception:
        pass
    return " | ".join(bits)


def stop_test_server():
    """Stop the server this test started on PORT, its children and its console window."""
    pid = pid_on_port(PORT)
    victims = []
    if pid and psutil is not None:
        try:
            proc = psutil.Process(pid)
            victims = proc.children(recursive=True) + [proc]
        except Exception:
            victims = []
    for proc in victims:
        try:
            proc.kill()
        except Exception:
            pass
    if psutil is not None:
        marker = "runserver --noreload 127.0.0.1:%d" % PORT
        for proc in psutil.process_iter(["pid", "name", "cmdline"]):
            try:
                name = (proc.info.get("name") or "").lower()
                cmd = " ".join(proc.info.get("cmdline") or [])
            except Exception:
                continue
            if name == "cmd.exe" and marker in cmd:
                try:
                    proc.kill()
                except Exception:
                    pass
    for _ in range(60):
        if not pid_on_port(PORT):
            return True
        time.sleep(0.5)
    return False


# ------------------------------------------------------------------ manage.py
def manage(args, timeout=900):
    return subprocess.run([sys.executable, "manage.py"] + list(args), cwd=MANAGE_DIR,
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout)


def shell_lines(code, prefix, timeout=300):
    res = manage(["shell", "-c", code], timeout=timeout)
    lines = [ln.strip() for ln in (res.stdout or "").splitlines() if ln.strip().startswith(prefix)]
    if res.returncode != 0 or not lines:
        tail = (res.stderr or res.stdout or "").strip().splitlines()[-8:]
        say("manage.py shell exited %s; last lines: %s" % (res.returncode, " / ".join(tail)))
    return lines


def keep_server_log(tag):
    try:
        if os.path.exists(SERVER_LOG):
            shutil.copyfile(SERVER_LOG, os.path.join(RUN_DIR, "server-%s.log" % tag))
    except OSError as exc:
        say("NOTE could not copy the server log (%s): %s" % (tag, exc))


IDENTITY_CODE = NL.join([
    "from agent.models import UiInstallation",
    "row = UiInstallation.objects.filter(pk=1).first()",
    "print('INSTALL_ROW', row.install_id if row else 'none')",
]) + NL

ACCOUNTS_CODE = NL.join([
    "from django.contrib.auth.models import User",
    "User.objects.filter(username__in=[%r, %r]).delete()" % (USER_A, USER_B),
    "for name in (%r, %r):" % (USER_A, USER_B),
    "    user = User.objects.create_user(username=name, password=%r)" % PASSWORD,
    "    print('ACCOUNT', name, user.pk)",
]) + NL

DUMP_CODE = NL.join([
    "import json",
    "from django.contrib.auth.models import User",
    "from agent.models import UiPreferences, InteractionSettings",
    "for name in (%r, %r):" % (USER_A, USER_B),
    "    user = User.objects.filter(username=name).first()",
    "    if user is None:",
    "        print('DUMP', name, 'no-account')",
    "        continue",
    "    row = UiPreferences.objects.filter(user=user).first()",
    "    values = ((row.data or {}).get('values') or {}) if row else {}",
    "    inter = InteractionSettings.objects.filter(user=user).first()",
    "    prefs = (inter.preferences or {}) if inter else None",
    "    info = {'revision': row.revision if row else None, 'keys': sorted(values), 'interaction': prefs}",
    "    print('DUMP', name, json.dumps(info, default=str)[:900])",
]) + NL

DELETE_CODE = NL.join([
    "from django.contrib.auth.models import User",
    "print('DELETED', User.objects.filter(username__in=[%r, %r]).delete())" % (USER_A, USER_B),
]) + NL


# -------------------------------------------------------------------- browser
def launch(pw):
    BEFORE.clear()
    BEFORE.update(chrome_windows())
    try:
        return pw.chromium.launch(headless=False, channel="chrome", args=["--start-maximized"])
    except Exception as exc:
        say("NOTE installed Chrome did not start (%s); using the bundled Chromium, still visible"
            % str(exc)[:160])
        return pw.chromium.launch(headless=False, args=["--start-maximized"])


def new_page(browser, tag):
    context = browser.new_context(no_viewport=True)
    page = context.new_page()
    page.set_default_timeout(C.NAV_TIMEOUT_MS)
    page.on("dialog", lambda dialog: dialog.accept())

    def on_response(resp):
        url = resp.url
        if "/ui-prefs/" in url or "/interaction-settings/" in url:
            HTTP.append((tag, resp.request.method, url.split("/agent/")[-1], resp.status))

    def on_console(msg):
        text = msg.text or ""
        if msg.type == "error" or "UI-PREFS" in text.upper():
            CONSOLE.append("%s %s: %s" % (tag, msg.type, text[:240]))

    page.on("response", on_response)
    page.on("console", on_console)
    page.on("pageerror", lambda err: CONSOLE.append("%s pageerror: %s" % (tag, str(err)[:240])))
    return page


U32 = ctypes.WinDLL("user32", use_last_error=True)
ENUM_PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
U32.EnumWindows.argtypes = [ENUM_PROC, wintypes.LPARAM]
U32.IsWindowVisible.argtypes = [wintypes.HWND]
U32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
U32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
U32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
U32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
U32.GetForegroundWindow.restype = wintypes.HWND
U32.SetForegroundWindow.argtypes = [wintypes.HWND]
U32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
U32.keybd_event.argtypes = [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_size_t]
BEFORE = set()


def window_title(hwnd):
    try:
        length = U32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(length + 1)
        U32.GetWindowTextW(hwnd, buf, length + 1)
        return buf.value
    except Exception:
        return ""


def chrome_windows():
    """Visible top-level Chrome windows (by window class and process name)."""
    found = set()

    def visit(hwnd, _param):
        try:
            if not hwnd or not U32.IsWindowVisible(hwnd):
                return True
            cls = ctypes.create_unicode_buffer(64)
            U32.GetClassNameW(hwnd, cls, 64)
            if cls.value != "Chrome_WidgetWin_1" or not window_title(hwnd):
                return True
            pid = wintypes.DWORD()
            U32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if psutil is not None and psutil.Process(pid.value).name().lower() != "chrome.exe":
                return True
            found.add(hwnd)
        except Exception:
            pass
        return True

    U32.EnumWindows(ENUM_PROC(visit), 0)
    return found


def raise_window(hwnd):
    try:
        U32.keybd_event(0x12, 0, 0, 0)
        U32.keybd_event(0x12, 0, 2, 0)
        U32.ShowWindow(hwnd, 3)
        U32.SetForegroundWindow(hwnd)
    except Exception:
        pass


def browser_in_front(page):
    """Bring the test browser (a window that did not exist before launch) to the front."""
    try:
        page.bring_to_front()
    except Exception:
        pass
    page.wait_for_timeout(500)
    ours = chrome_windows() - BEFORE
    for _ in range(3):
        if U32.GetForegroundWindow() in ours:
            return True
        for hwnd in ours:
            raise_window(hwnd)
            page.wait_for_timeout(600)
            if U32.GetForegroundWindow() in ours:
                return True
        page.wait_for_timeout(500)
        ours = chrome_windows() - BEFORE
    return False


def shot(page, name):
    if not browser_in_front(page):
        title = window_title(U32.GetForegroundWindow())
        say("PHOTO REFUSED %s: the window in front is %r, not the test browser" % (name, title))
        return None
    page.wait_for_timeout(400)
    path = take_shot(PHOTOS_DIR, "%s_%s.png" % (EDITION, name), runtime_base=RUN_DIR)
    say(("photo " + str(path)) if path else ("SHOTER FAILED for %s (reported; no fallback)" % name))
    return path


POPUP_JS = """() => {
  const shown = el => !!el && el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
  const pop = document.querySelector('.tlmpop-overlay');
  if (shown(pop)) return 'popup: ' + (pop.innerText || '').trim().slice(0, 300);
  if (shown(document.querySelector('#tlm-compact-overlay'))) return 'compact';
  return '';
}"""


def dismiss_popups(page):
    for _ in range(3):
        try:
            what = page.evaluate(POPUP_JS)
        except Exception:
            return
        if not what:
            return
        say("NOTE a dialog was open (%s); closing it with Escape" % what)
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)


def settle(page, ms=3000):
    page.wait_for_timeout(ms)
    dismiss_popups(page)


def login(page, username):
    page.goto(C.BASE_URL + C.LOGIN_PATH)
    page.fill(C.SEL["login_user"], username)
    page.fill(C.SEL["login_pass"], PASSWORD)
    with page.expect_navigation(timeout=30000):
        page.click(C.SEL["login_submit"])
    try:
        page.wait_for_load_state("networkidle", timeout=15000)
    except Exception:
        pass
    browser_in_front(page)


def open_chat(page):
    page.goto(CHAT_URL)
    page.wait_for_selector(C.SEL["chat_input"], timeout=60000)
    page.wait_for_selector("#drag-divider", state="attached", timeout=30000)
    settle(page)


def open_acp(page):
    page.goto(ACP_URL)
    page.wait_for_selector("#acp-zoom-label", state="attached", timeout=60000)
    page.wait_for_selector("#drag-divider", state="attached", timeout=30000)
    settle(page)


def open_pfp(page):
    page.goto(PFP_URL)
    page.wait_for_selector("#pmt-zoom", state="attached", timeout=60000)
    page.wait_for_selector("#pmt-output-divider", state="attached", timeout=30000)
    settle(page)


def click_or_js(page, selector, timeout=5000):
    try:
        page.click(selector, timeout=timeout)
    except Exception:
        page.evaluate("sel => { const el = document.querySelector(sel); if (el) el.click(); }", selector)


# ------------------------------------------------------------- page readings
CHAT_JS = """() => {
  const num = sel => { const el = document.querySelector(sel); if (!el) return null; const v = parseFloat(el.getAttribute('aria-valuenow')); return isNaN(v) ? null : v; };
  const box = document.getElementById('internetEnabled');
  const dock = document.getElementById('tlm-avatar-dock');
  const handle = document.getElementById('tlm-avatar-resize');
  return {
    internet: box ? !!box.checked : null,
    seam: num('#drag-divider'),
    composer: num('#vertical-drag-divider'),
    floating: dock ? dock.classList.contains('tlm-floating') : null,
    avatar: handle ? (parseFloat(handle.getAttribute('aria-valuenow') || '0') || 0) : null,
    terminals: document.body.classList.contains('tlm-terminals-on'),
    account: (window.TlmUiPrefs && window.TlmUiPrefs.user) || null,
  };
}"""

ACP_JS = """() => {
  const label = document.getElementById('acp-zoom-label');
  const div = document.querySelector('#drag-divider');
  const v = div ? parseFloat(div.getAttribute('aria-valuenow')) : NaN;
  return { zoom: label ? String(label.value || label.textContent || '').trim() : null, seam: isNaN(v) ? null : v };
}"""

PFP_JS = """() => {
  const num = sel => { const el = document.querySelector(sel); if (!el) return null; const v = parseFloat(el.getAttribute('aria-valuenow')); return isNaN(v) ? null : v; };
  const label = document.getElementById('pmt-zoom');
  const panel = document.getElementById('pmt-run-panel');
  return { zoom: label ? String(label.value || label.textContent || '').trim() : null,
           sidebar: num('#drag-divider'), output: num('#pmt-output-divider'),
           open: panel ? !!panel.open : null };
}"""

SAVED_JS = """() => {
  const user = window.TlmUiPrefs && window.TlmUiPrefs.user;
  if (!user) return 'no-ui-prefs';
  return localStorage.getItem('tlamatini.ui.unsaved.v1.' + user) === null ? 'saved' : 'pending';
}"""

WIDEN_JS = """() => {
  const log = document.querySelector('#chat-log');
  const div = document.querySelector('#drag-divider');
  if (!log || !div) return 'ArrowRight';
  return log.getBoundingClientRect().left < div.getBoundingClientRect().left ? 'ArrowRight' : 'ArrowLeft';
}"""

DIALOG_JS = """() => {
  const get = id => { const el = document.getElementById(id); return el ? String(el.value) : null; };
  return { editor_wpm: get('interaction-editor_wpm'), editor_font: get('interaction-editor_font'),
           terminal_wpm: get('interaction-terminal_wpm') };
}"""

DIALOG_READY_JS = """() => {
  const overlay = document.getElementById('interaction-settings-overlay');
  const save = document.getElementById('interaction-settings-save');
  return !!overlay && !overlay.hidden && !!save && !save.disabled && !!document.getElementById('interaction-editor_wpm');
}"""

DIALOG_OPEN_JS = """() => { const o = document.getElementById('interaction-settings-overlay'); return !!o && !o.hidden; }"""


def aria(page, sel):
    return page.evaluate(
        "sel => { const el = document.querySelector(sel); if (!el) return null; "
        "const v = parseFloat(el.getAttribute('aria-valuenow')); return isNaN(v) ? null : v; }", sel)


def press_on(page, sel, key, times):
    page.focus(sel)
    for _ in range(times):
        page.keyboard.press(key)
        page.wait_for_timeout(150)
    page.wait_for_timeout(600)


def move_divider(page, sel, key, other, times):
    before = aria(page, sel)
    press_on(page, sel, key, times)
    after = aria(page, sel)
    if moved(before, after):
        return after
    say("NOTE %s did not move with %s; trying %s" % (sel, key, other))
    press_on(page, sel, other, times)
    return aria(page, sel)


def grow_avatar(page):
    page.evaluate("() => { const h = document.getElementById('tlm-avatar-resize'); if (h) h.focus(); }")
    for _ in range(3):
        page.keyboard.press("ArrowUp")
        page.wait_for_timeout(250)
    page.wait_for_timeout(600)


def terminals_reach(page, want, seconds):
    end = time.time() + seconds
    while time.time() < end:
        if page.evaluate("() => document.body.classList.contains('tlm-terminals-on')") == want:
            return True
        page.wait_for_timeout(500)
    return False


def terminals_stay_off(page, seconds):
    end = time.time() + seconds
    while time.time() < end:
        if page.evaluate("() => document.body.classList.contains('tlm-terminals-on')"):
            return False
        page.wait_for_timeout(500)
    return True


def click_summary(page):
    try:
        page.click("#pmt-run-panel > summary", timeout=4000)
    except Exception:
        page.evaluate("() => { const s = document.querySelector('#pmt-run-panel > summary'); if (s) s.click(); }")
    page.wait_for_timeout(900)


def wait_saved(page, where, timeout=25):
    page.wait_for_timeout(1500)
    try:
        page.evaluate("() => { try { window.TlmUiPrefs && window.TlmUiPrefs.flush(); } catch (e) {} }")
    except Exception:
        pass
    end = time.time() + timeout
    state = ""
    while time.time() < end:
        state = page.evaluate(SAVED_JS)
        if state == "saved":
            page.wait_for_timeout(1200)
            state = page.evaluate(SAVED_JS)
            if state == "saved":
                break
        page.wait_for_timeout(700)
    return check("%s: the server confirmed every change" % where, state == "saved",
                 "browser journal is %s" % state)


# ----------------------------------------------------- Live Editor dialog
def open_dialog(page):
    page.evaluate("() => window.TlamatiniInteractionSettings.open('editor')")
    page.wait_for_timeout(800)
    page.wait_for_function(DIALOG_READY_JS, timeout=30000)
    page.wait_for_timeout(400)


def close_dialog(page):
    try:
        if page.evaluate(DIALOG_OPEN_JS):
            page.click("#interaction-settings-cancel")
            page.wait_for_function("() => { const o = document.getElementById('interaction-settings-overlay'); "
                                   "return !o || o.hidden; }", timeout=10000)
    except Exception as exc:
        say("NOTE the settings dialog did not close with Cancel (%s); pressing Escape" % str(exc)[:160])
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)


def read_dialog(page):
    open_dialog(page)
    values = page.evaluate(DIALOG_JS)
    close_dialog(page)
    return values


def same_dialog(got, want):
    if not got or not want:
        return False
    return all(near(got.get(key), value, 0.01) for key, value in want.items())


def type_into(page, sel, value):
    try:
        page.fill(sel, str(value), timeout=5000)
    except Exception:
        page.evaluate("([sel, value]) => { const el = document.querySelector(sel); if (!el) return; "
                      "el.value = value; el.dispatchEvent(new Event('input', { bubbles: true })); "
                      "el.dispatchEvent(new Event('change', { bubbles: true })); }", [sel, str(value)])


def change_dialog(page, editor_wpm, editor_font, terminal_wpm):
    open_dialog(page)
    click_or_js(page, "#interaction-tab-editor")
    type_into(page, "#interaction-editor_wpm", editor_wpm)
    type_into(page, "#interaction-editor_font", editor_font)
    click_or_js(page, "#interaction-tab-terminal")
    type_into(page, "#interaction-terminal_wpm", terminal_wpm)
    page.wait_for_timeout(500)
    status = None
    try:
        with page.expect_response(lambda r: "/interaction-settings/" in r.url and r.request.method == "POST",
                                  timeout=20000) as info:
            page.click("#interaction-settings-save")
        status = info.value.status
    except Exception as exc:
        say("NOTE saving the settings dialog failed: %s" % str(exc)[:200])
    page.wait_for_timeout(1200)
    close_dialog(page)
    return status


def dialog_defaults(page, label):
    dialog = read_dialog(page)
    check("%s: Live Editor & Terminater settings at the defaults" % label,
          same_dialog(dialog, DEFAULTS.get("dialog")),
          "%s (defaults %s)" % (json.dumps(dialog), json.dumps(DEFAULTS.get("dialog"))))


# ----------------------------------------------------------------- phase 1
def chat_changes(page):
    open_chat(page)
    base = page.evaluate(CHAT_JS)
    DEFAULTS["chat"] = base
    say("A, defaults on the chat page: " + json.dumps(base))
    click_or_js(page, "#internet-toggle")
    page.wait_for_timeout(500)
    widen = page.evaluate(WIDEN_JS)
    narrow = "ArrowLeft" if widen == "ArrowRight" else "ArrowRight"
    move_divider(page, "#drag-divider", "Shift+" + widen, narrow, 2)
    grow_avatar(page)
    move_divider(page, "#vertical-drag-divider", "Shift+ArrowUp", "Shift+ArrowDown", 2)
    page.wait_for_timeout(800)
    after = page.evaluate(CHAT_JS)
    CHANGED["chat"] = after
    say("A changed the chat page: " + json.dumps(after))
    check("chat: Internet box ticked", base["internet"] is False and after["internet"] is True,
          "%s -> %s" % (base["internet"], after["internet"]))
    check("chat: chat/canvas divider moved", moved(base["seam"], after["seam"]),
          "%s -> %s" % (base["seam"], after["seam"]))
    check("chat: message-box divider moved", moved(base["composer"], after["composer"]),
          "%s -> %s" % (base["composer"], after["composer"]))
    check("chat: avatar undocked and enlarged", after["floating"] is True and (after["avatar"] or 0) > 0,
          "floating %s, %s px" % (after["floating"], after["avatar"]))
    wait_saved(page, "chat page")


def acp_changes(page):
    open_acp(page)
    base = page.evaluate(ACP_JS)
    DEFAULTS["acp"] = base
    say("A, defaults on the Agentic Control Panel: " + json.dumps(base))
    DEFAULTS["dialog"] = read_dialog(page)
    say("A, default Live Editor & Terminater settings: " + json.dumps(DEFAULTS["dialog"]))
    for _ in range(2):
        page.click("#acp-zoom-in")
        page.wait_for_timeout(400)
    move_divider(page, "#drag-divider", "ArrowRight", "ArrowLeft", 5)
    status = change_dialog(page, EXPECT_DIALOG["editor_wpm"], EXPECT_DIALOG["editor_font"],
                           EXPECT_DIALOG["terminal_wpm"])
    check("settings dialog: Save reached the server", status is not None and 200 <= status < 300,
          "HTTP %s" % status)
    CHANGED["dialog"] = read_dialog(page)
    page.wait_for_timeout(800)
    after = page.evaluate(ACP_JS)
    CHANGED["acp"] = after
    say("A changed the Agentic Control Panel: %s; settings %s" % (json.dumps(after), json.dumps(CHANGED["dialog"])))
    check("ACP: zoom changed", after["zoom"] != base["zoom"] and bool(after["zoom"]),
          "%s -> %s" % (base["zoom"], after["zoom"]))
    check("ACP: agents/canvas divider moved", moved(base["seam"], after["seam"]),
          "%s -> %s" % (base["seam"], after["seam"]))
    check("settings dialog: new speeds and font size kept", same_dialog(CHANGED["dialog"], EXPECT_DIALOG),
          json.dumps(CHANGED["dialog"]))
    wait_saved(page, "Agentic Control Panel")
    shot(page, "02_A_changed_acp")


def pfp_changes(page):
    open_pfp(page)
    base = page.evaluate(PFP_JS)
    DEFAULTS["pfp"] = base
    say("A, defaults on the Prompt Flow Panel: " + json.dumps(base))
    if base["open"] is False:
        click_summary(page)
    zoom_in = page.locator('#pmt-zoom ~ button[data-action="zoom-in"]')
    if not zoom_in.count():
        zoom_in = page.locator('button[data-action="zoom-in"]:visible')
    for _ in range(2):
        zoom_in.first.click()
        page.wait_for_timeout(400)
    move_divider(page, "#drag-divider", "ArrowRight", "ArrowLeft", 5)
    move_divider(page, "#pmt-output-divider", "ArrowUp", "ArrowDown", 5)
    output = aria(page, "#pmt-output-divider")
    click_summary(page)
    after = page.evaluate(PFP_JS)
    after["output"] = output
    CHANGED["pfp"] = after
    say("A changed the Prompt Flow Panel: " + json.dumps(after))
    check("PFP: zoom changed", after["zoom"] != base["zoom"] and bool(after["zoom"]),
          "%s -> %s" % (base["zoom"], after["zoom"]))
    check("PFP: operations divider moved", moved(base["sidebar"], after["sidebar"]),
          "%s -> %s" % (base["sidebar"], after["sidebar"]))
    check("PFP: Run output divider moved", moved(base["output"], output),
          "%s -> %s" % (base["output"], output))
    check("PFP: Run output closed", after["open"] is False, str(after["open"]))
    wait_saved(page, "Prompt Flow Panel")
    shot(page, "03_A_changed_pfp")


def terminals_on(page):
    open_chat(page)
    again = page.evaluate(CHAT_JS)
    want = CHANGED.get("chat") or {}
    say("A's chat page after a reload in the same browser: " + json.dumps(again))
    check("same browser reload: the chat page kept A's changes",
          again["internet"] is True and near(again["seam"], want.get("seam"), 0.6)
          and near(again["composer"], want.get("composer"), 2) and again["floating"] is True,
          json.dumps(again))
    click_or_js(page, "#views-menu-button")
    page.wait_for_selector("#views-terminals-toggle", state="visible", timeout=8000)
    page.click("#views-terminals-toggle")
    shown = terminals_reach(page, True, 10)
    page.wait_for_timeout(1500)
    final = page.evaluate(CHAT_JS)
    CHANGED["chat"] = final
    say("A's final chat page: " + json.dumps(final))
    check("chat: Terminals area shown", shown and final["terminals"] is True)
    wait_saved(page, "chat page with Terminals")
    shot(page, "01_A_changed_chat")


def phase_one(pw):
    say("PHASE 1: account A changes its interface on all three panels")
    browser = launch(pw)
    try:
        page = new_page(browser, "phase1-A")
        login(page, USER_A)
        section("A changes the chat page", chat_changes, page)
        section("A changes the Agentic Control Panel", acp_changes, page)
        section("A changes the Prompt Flow Panel", pfp_changes, page)
        section("A shows the Terminals area", terminals_on, page)
    finally:
        browser.close()


# ----------------------------------------------------------------- phase 2
def chat_restored(page, label):
    open_chat(page)
    terminals_reach(page, True, 20)
    page.wait_for_timeout(1500)
    got = page.evaluate(CHAT_JS)
    want = CHANGED.get("chat") or {}
    say("%s, chat page: %s" % (label, json.dumps(got)))
    check("%s: Internet box ticked" % label, got["internet"] is True, str(got["internet"]))
    check("%s: chat/canvas divider where A left it" % label, near(got["seam"], want.get("seam"), 0.6),
          "%s (A left %s)" % (got["seam"], want.get("seam")))
    check("%s: message-box divider where A left it" % label, near(got["composer"], want.get("composer"), 2),
          "%s (A left %s)" % (got["composer"], want.get("composer")))
    check("%s: avatar undocked at A's size" % label,
          got["floating"] is True and near(got["avatar"], want.get("avatar"), 1),
          "floating %s, %s px (A left %s px)" % (got["floating"], got["avatar"], want.get("avatar")))
    check("%s: Terminals area shown" % label, got["terminals"] is True)


def acp_restored(page, label):
    open_acp(page)
    got = page.evaluate(ACP_JS)
    want = CHANGED.get("acp") or {}
    say("%s, Agentic Control Panel: %s" % (label, json.dumps(got)))
    check("%s: ACP zoom" % label, bool(got["zoom"]) and got["zoom"] == want.get("zoom"),
          "%s (A left %s)" % (got["zoom"], want.get("zoom")))
    check("%s: ACP divider" % label, near(got["seam"], want.get("seam"), 0.6),
          "%s (A left %s)" % (got["seam"], want.get("seam")))
    dialog = read_dialog(page)
    check("%s: Live Editor & Terminater settings" % label, same_dialog(dialog, EXPECT_DIALOG), json.dumps(dialog))
    shot(page, "05_A_restored_acp")


def pfp_restored(page, label):
    open_pfp(page)
    got = page.evaluate(PFP_JS)
    want = CHANGED.get("pfp") or {}
    say("%s, Prompt Flow Panel: %s" % (label, json.dumps(got)))
    check("%s: PFP zoom" % label, bool(got["zoom"]) and got["zoom"] == want.get("zoom"),
          "%s (A left %s)" % (got["zoom"], want.get("zoom")))
    check("%s: PFP operations divider" % label, near(got["sidebar"], want.get("sidebar"), 0.6),
          "%s (A left %s)" % (got["sidebar"], want.get("sidebar")))
    check("%s: Run output still closed" % label, got["open"] is False, str(got["open"]))
    shot(page, "06_A_restored_pfp")
    if got["open"] is False:
        click_summary(page)
    output = aria(page, "#pmt-output-divider")
    check("%s: Run output divider" % label, near(output, want.get("output"), 0.6),
          "%s (A left %s)" % (output, want.get("output")))


def assert_chat_defaults(label, got, stayed_off):
    base = DEFAULTS.get("chat") or {}
    check("%s: Internet box not ticked" % label, got["internet"] is False, str(got["internet"]))
    check("%s: chat/canvas divider at the default" % label, near(got["seam"], base.get("seam"), 0.6),
          "%s (default %s)" % (got["seam"], base.get("seam")))
    check("%s: message-box divider at the default" % label, near(got["composer"], base.get("composer"), 2),
          "%s (default %s)" % (got["composer"], base.get("composer")))
    check("%s: avatar docked" % label, got["floating"] is False,
          "floating %s, %s px" % (got["floating"], got["avatar"]))
    check("%s: Terminals area hidden" % label, stayed_off and got["terminals"] is False,
          "stayed hidden: %s" % stayed_off)


def chat_defaults(page, label):
    open_chat(page)
    stayed_off = terminals_stay_off(page, 6)
    got = page.evaluate(CHAT_JS)
    say("%s, chat page: %s" % (label, json.dumps(got)))
    assert_chat_defaults(label, got, stayed_off)


def acp_defaults(page, label):
    open_acp(page)
    got = page.evaluate(ACP_JS)
    base = DEFAULTS.get("acp") or {}
    say("%s, Agentic Control Panel: %s" % (label, json.dumps(got)))
    check("%s: ACP zoom at the default" % label, bool(got["zoom"]) and got["zoom"] == base.get("zoom"),
          "%s (default %s)" % (got["zoom"], base.get("zoom")))
    check("%s: ACP divider at the default" % label, near(got["seam"], base.get("seam"), 0.6),
          "%s (default %s)" % (got["seam"], base.get("seam")))


def pfp_defaults(page, label):
    open_pfp(page)
    got = page.evaluate(PFP_JS)
    base = DEFAULTS.get("pfp") or {}
    say("%s, Prompt Flow Panel: %s" % (label, json.dumps(got)))
    check("%s: PFP zoom at the default" % label, bool(got["zoom"]) and got["zoom"] == base.get("zoom"),
          "%s (default %s)" % (got["zoom"], base.get("zoom")))
    check("%s: PFP operations divider at the default" % label, near(got["sidebar"], base.get("sidebar"), 0.6),
          "%s (default %s)" % (got["sidebar"], base.get("sidebar")))
    check("%s: Run output open as by default" % label, got["open"] == base.get("open"),
          "%s (default %s)" % (got["open"], base.get("open")))
    if got["open"]:
        check("%s: Run output divider at the default" % label, near(got["output"], base.get("output"), 0.6),
              "%s (default %s)" % (got["output"], base.get("output")))


def reset_everything(page):
    label = "A after View > Reset"
    click_or_js(page, "#views-menu-button")
    page.wait_for_selector("#views-reset-all", state="visible", timeout=8000)
    page.click("#views-reset-all")
    page.wait_for_selector(".tlmpop-btn-danger", state="visible", timeout=8000)
    shot(page, "09_reset_confirm")
    with page.expect_navigation(timeout=30000):
        page.click(".tlmpop-btn-danger")
    page.wait_for_selector(C.SEL["chat_input"], timeout=60000)
    settle(page)
    resets = [h for h in HTTP if "ui-prefs/reset" in h[2]]
    check("Reset reached the server", bool(resets) and 200 <= resets[-1][3] < 300, str(resets[-1:]))
    stayed_off = terminals_stay_off(page, 8)
    got = page.evaluate(CHAT_JS)
    say("%s, chat page: %s" % (label, json.dumps(got)))
    assert_chat_defaults(label, got, stayed_off)
    dialog_defaults(page, label)
    shot(page, "10_A_after_reset_chat")
    acp_defaults(page, label)
    pfp_defaults(page, label)
    shot(page, "11_A_after_reset_pfp")


def phase_two(pw):
    say("PHASE 2: after the restart, in a fresh browser")
    browser = launch(pw)
    try:
        page = new_page(browser, "phase2")
        login(page, USER_A)
        section("A after the restart (chat)", chat_restored, page, "A after the restart")
        shot(page, "04_A_restored_chat")
        section("A after the restart (ACP)", acp_restored, page, "A after the restart")
        section("A after the restart (PFP)", pfp_restored, page, "A after the restart")
        page.context.clear_cookies()
        login(page, USER_B)
        section("B in the same browser", chat_defaults, page, "B in the same browser right after A")
        section("B in the same browser (settings)", dialog_defaults, page, "B in the same browser")
        shot(page, "07_B_same_browser")
        page.context.clear_cookies()
        login(page, USER_A)
        section("A again after B", chat_restored, page, "A again in the same browser after B")
        shot(page, "08_A_again")
        section("View > Reset", reset_everything, page)
    finally:
        browser.close()


# ----------------------------------------------------------------- phase 3
def phase_three(pw):
    say("PHASE 3: fresh browsers after the reset")
    browser = launch(pw)
    try:
        page = new_page(browser, "fresh-B")
        login(page, USER_B)
        section("B in a fresh browser", chat_defaults, page, "B in a fresh browser")
        section("B in a fresh browser (settings)", dialog_defaults, page, "B in a fresh browser")
        shot(page, "12_B_fresh_browser")
    finally:
        browser.close()
    browser = launch(pw)
    try:
        page = new_page(browser, "fresh-A")
        login(page, USER_A)
        label = "A in a fresh browser after Reset"
        section(label + " (chat)", chat_defaults, page, label)
        section(label + " (settings)", dialog_defaults, page, label)
        shot(page, "13_A_fresh_after_reset")
        section(label + " (ACP)", acp_defaults, page, label)
        section(label + " (PFP)", pfp_defaults, page, label)
    finally:
        browser.close()


# ------------------------------------------------------------- environment
def environment_refusal():
    pid = pid_on_port(APP_PORT)
    if pid:
        info = describe_pid(pid)
        if (REPO + os.sep).lower() in (info + os.sep).lower():
            return ("Tlamatini from this checkout is running on port %d (process %d). The test would cut its log "
                    "and share its terminal file. Close that Tlamatini and run the test again." % (APP_PORT, pid))
        say("NOTE port %d is used by another Tlamatini (%s); the test uses its own port %d"
            % (APP_PORT, (info or str(pid))[:160], PORT))
    for port in HELPER_PORTS:
        pid = pid_on_port(port)
        if pid:
            say("NOTE helper port %d is in use (process %d); the test server's own copy of that helper will not "
                "start, which this test does not need" % (port, pid))
    pid = pid_on_port(PORT)
    if pid:
        info = describe_pid(pid)
        if "manage.py" in info and "runserver" in info:
            say("a test server from an earlier run is still on port %d; stopping it" % PORT)
            if not stop_test_server():
                return "could not free port %d" % PORT
        else:
            return "port %d is taken by another program (%s)" % (PORT, (info or str(pid))[:160])
    return ""


def identity_refusal():
    rows = shell_lines(IDENTITY_CODE, "INSTALL_ROW")
    if not rows:
        return "could not read the installation row from the database"
    row_id = rows[-1].split(" ", 1)[1].strip()
    file_id, origin = "", ""
    if os.path.exists(IDENTITY_FILE):
        try:
            with open(IDENTITY_FILE, "r", encoding="utf-8-sig") as fh:
                data = json.load(fh)
            file_id = str(data.get("install_id") or "").strip()
            origin = str(data.get("origin") or "")
        except Exception as exc:
            return "installation.json cannot be read (%s)" % exc
    say("installation identity: database %s, installation.json %s (%s)" % (row_id, file_id or "absent", origin or "-"))
    if row_id != "none" and file_id != row_id:
        return ("the database remembers installation %s but installation.json says %s; the first page would reset "
                "the saved interface of EVERY account, so the test stops here" % (row_id, file_id or "nothing"))
    if row_id == "none" and origin == "installer":
        return "installation.json comes from the installer; the first page would reset every account's interface"
    return ""


def run_everything():
    say("setup: applying migrations (manage.py migrate)")
    res = manage(["migrate", "--noinput"])
    if res.returncode != 0:
        tail = (res.stderr or res.stdout or "").strip().splitlines()[-6:]
        check("database migrations", False, " / ".join(tail))
        return 1
    refusal = identity_refusal()
    if refusal:
        say("REFUSED: " + refusal)
        return 3
    accounts = shell_lines(ACCOUNTS_CODE, "ACCOUNT")
    if len(accounts) < 2:
        check("test accounts created", False, " / ".join(accounts))
        return 1
    say("test accounts: " + "; ".join(accounts))
    ready = ensure_ready(C.BASE_URL, USER_A, PASSWORD)
    if not ready.get("ok"):
        say("REFUSED: the test server did not come up: %s" % ready.get("reason"))
        return 3
    with sync_playwright() as pw:
        phase_one(pw)
        say("RESTART: stopping the server (the browser is already closed)")
        stopped = stop_test_server()
        check("the server stopped for the restart", stopped)
        keep_server_log("phase1")
        for line in shell_lines(DUMP_CODE, "DUMP"):
            say("saved on the server: " + line)
        ready = ensure_ready(C.BASE_URL, USER_A, PASSWORD)
        if not check("the server came back after the restart", ready.get("ok"), str(ready.get("reason") or "")):
            return 1
        phase_two(pw)
        phase_three(pw)
    return 0


def cleanup(log_saved, hub_saved):
    say("cleanup: stopping the test server")
    if pid_on_port(PORT):
        say("test server stopped" if stop_test_server() else "NOTE the test server did not stop")
    keep_server_log("phase2")
    for line in shell_lines(DUMP_CODE, "DUMP"):
        say("saved on the server at the end: " + line)
    for line in shell_lines(DELETE_CODE, "DELETED"):
        say("test accounts removed: " + line)
    if log_saved:
        try:
            shutil.copyfile(LOG_BACKUP, SERVER_LOG)
            say("Angela's tlamatini.log restored")
        except OSError as exc:
            say("NOTE could not restore tlamatini.log: %s" % exc)
    if hub_saved:
        try:
            shutil.copyfile(HUB_BACKUP, HUB_FILE)
        except OSError as exc:
            say("NOTE could not restore the terminal hub file: %s" % exc)
    else:
        try:
            os.remove(HUB_FILE)
        except OSError:
            pass


def summary(code):
    passed = sum(1 for r in RESULTS if r[1])
    failed = [r for r in RESULTS if not r[1]]
    refused = [h for h in HTTP if h[3] >= 400]
    say("server calls seen: %d to ui-prefs / interaction-settings, %d refused" % (len(HTTP), len(refused)))
    for item in refused[:12]:
        say("  refused: %s %s %s -> HTTP %s" % item)
    if CONSOLE:
        say("browser console lines worth reading (first 12 of %d):" % len(CONSOLE))
        for line in CONSOLE[:12]:
            say("  " + line)
    for name, _ok, detail in failed:
        say("FAILED: %s%s" % (name, " -- " + detail if detail else ""))
    if code == 3:
        verdict = "REFUSED"
    else:
        verdict = "PASS" if passed and not failed and code == 0 else "FAIL"
    final = "VERDICT %s (%s edition): %d passed, %d failed. Photos: %s" % (verdict, EDITION, passed, len(failed),
                                                                           PHOTOS_DIR)
    say(final)
    try:
        with open(DONE_FILE, "w", encoding="utf-8") as fh:
            fh.write(final + NL)
    except OSError:
        pass
    return 0 if verdict == "PASS" else (3 if verdict == "REFUSED" else 1)


def main():
    os.makedirs(PHOTOS_DIR, exist_ok=True)
    for path in (RUN_LOG, DONE_FILE):
        try:
            os.remove(path)
        except OSError:
            pass
    say("Tlamatini %s edition: does each account's interface come back after a restart? Test server %s"
        % (EDITION.upper(), C.BASE_URL))
    refusal = environment_refusal()
    if refusal:
        say("REFUSED: " + refusal)
        return summary(3)
    log_saved = os.path.exists(SERVER_LOG)
    hub_saved = os.path.exists(HUB_FILE)
    try:
        if log_saved:
            shutil.copyfile(SERVER_LOG, LOG_BACKUP)
        if hub_saved:
            shutil.copyfile(HUB_FILE, HUB_BACKUP)
    except OSError as exc:
        say("REFUSED: could not back up the log or the terminal hub file (%s)" % exc)
        return summary(3)
    code = 1
    try:
        code = run_everything()
    except Exception as exc:
        check("the test ran to the end", False, "%s: %s" % (type(exc).__name__, str(exc)[:300]))
        say(traceback.format_exc()[-2500:])
        code = 1
    finally:
        try:
            cleanup(log_saved, hub_saved)
        except Exception as exc:
            say("NOTE cleanup problem: %s" % exc)
    return summary(code)


if __name__ == "__main__":
    sys.exit(main())
