# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode day 5 - VISIBLE E2E: her voice files on first use (agent/voice_packs.py).

A HEADED Chrome drives the real chat page of the SOURCE server on :8001, which this test
starts with TEST folders instead of the real ones:

  TLAMATINI_VOICE_PYTHON      the system Python, which has no voice library of its own: her
                              voices come only from the voice files, as in an installation
  TLAMATINI_VOICE_PACK_ROOT   Temp/voice_mode_phase0/pack_test, where her own voice already is
                              (the real 1.5 GB download of 2026-12-04) and her processor voice is not
  TLAMATINI_VOICE_PACK_CACHE  the processor voice's 14 files, already on this computer and equal
                              to their pins: its "download" copies them, so no internet is used

The user is played by a Windows voice through a test microphone the page opens like a real
one. Checked, with full-desktop Shoter photos:

  F1 Config -> Voice Mode lists her voice files: her own voice installed, her processor voice
     not yet, with a Download button
  F2 Saving her processor voice without its files asks once; "Not now" downloads nothing
  F3 Talk: the browser voice speaks until the files are there, and she does not ask again
  F4 A browser never asked: the first Talk asks once; "Download" copies every file from this
     computer, and the note line says when her voice is ready
  F5 Talk again: her processor voice (Supertonic) answers from the downloaded files
  F6 Config shows both installed; Reset: her own voice (Kokoro, graphics card) answers from
     her voice files

Run (never against :8000, the installed Tlamatini):
    set TLAMATINI_BASE_URL=http://127.0.0.1:8001
    python voice_packs_visible.py
Exit codes as voice_mode_visible.py: 0 all passed, 1 failures, 4 environment not ready.
The server this test started (with the test folders) is stopped at the end.
"""
from __future__ import annotations

import base64
import json
import math
import os
import shutil
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import voice_mode_visible as vm                  # noqa: E402

from playwright.sync_api import sync_playwright  # noqa: E402

C = vm.C
say, check, shot = vm.say, vm.check, vm.shot
vm.TAG = vm.EDITION + "_voice_files"             # its own photos, logs and summary
vm.RUN_LOG = os.path.join(vm.WORK, "run_%s_%s.log" % (vm.TAG, vm.STAMP))
vm.LATEST_LOG = os.path.join(vm.WORK, "latest_%s.log" % vm.TAG)
with open(vm.LATEST_LOG, "w", encoding="utf-8"):
    pass                                         # this run's own latest log starts empty
RUN = 7
ONSET = {}           # recording -> seconds before its first word

# The test folders. Both editions use the English checkout's Phase 0 folder.
PHASE0 = Path(r"C:/Development/XAIHT/Tlamatini/Temp/voice_mode_phase0")
PACK_ROOT = PHASE0 / "pack_test"
CACHE = (PHASE0 / "pack_cache", PHASE0 / "models" / "supertonic-3",
         PHASE0 / "models" / "supertonic-3" / "onnx", PHASE0 / "models" / "supertonic-3" / "voice_styles")
SYSTEM_PYTHON = r"C:\Program Files\Python312\python.exe"
MARKER = ".tlamatini-pack.json"
PROCESSOR_FILES = 14                              # 1 wheel + 13 model files, every one from CACHE
WORDS = {
    "en": {"ask_title": "Her processor voice", "offer_title": "Her processor voice",
           "ready": ("processor voice is ready",), "processor_off": ("processor voice is not available",),
           "question": "What is the capital of France?",
           "question_words": ("capital", "france"), "answer_words": ("paris",)},
    "es": {"ask_title": "Su voz del procesador", "offer_title": "Su voz del procesador",
           "ready": ("voz del procesador esta lista",),
           "processor_off": ("voz del procesador no esta disponible",), "question": "¿Cuál es la capital de Francia?",
           "question_words": ("capital", "francia"), "answer_words": ("paris",)},
}[vm.EDITION]

# The test microphone: getUserMedia gives the page a stream the harness speaks into
# (the same one as voice_mode_phase3_visible.py).
MIC = r"""
(function () {
  var mic = window.__tlmMic = { ctx: null, dest: null, played: [] };
  var media = navigator.mediaDevices;
  if (!media) return;
  media.getUserMedia = function (constraints) {
    if (!constraints || !constraints.audio) {
      return Promise.reject(new DOMException('only the microphone is part of this test', 'NotAllowedError'));
    }
    try {
      if (!mic.ctx) mic.ctx = new AudioContext();
      if (mic.ctx.state === 'suspended') mic.ctx.resume();
      mic.dest = mic.ctx.createMediaStreamDestination();
      return Promise.resolve(mic.dest.stream);
    } catch (e) { return Promise.reject(e); }
  };
  // A recording (16-bit mono PCM, base64) plays into the microphone; returns when it began.
  mic.play = function (b64, rate) {
    var bin = atob(b64), n = bin.length >> 1;
    var buffer = mic.ctx.createBuffer(1, n, rate), data = buffer.getChannelData(0);
    for (var i = 0; i < n; i++) {
      var v = bin.charCodeAt(2 * i) | (bin.charCodeAt(2 * i + 1) << 8);
      data[i] = (v >= 32768 ? v - 65536 : v) / 32768;
    }
    var source = mic.ctx.createBufferSource();
    source.buffer = buffer;
    source.connect(mic.dest);
    source.start();
    var at = Date.now();
    mic.played.push({ at: at, seconds: n / rate });
    return at;
  };
  // Why a voice socket closed (its code), written to the test log through the console.
  var NativeSocket = window.WebSocket;
  var Watched = function (url, protocols) {
    var ws = protocols === undefined ? new NativeSocket(url) : new NativeSocket(url, protocols);
    if (String(url).indexOf('/ws/voice-mode/') >= 0) {
      ws.addEventListener('close', function (e) {
        console.warn('[voice socket closed] code ' + e.code + (e.reason ? ' ' + e.reason : '') +
                     (e.wasClean ? '' : ' (not clean)'));
      });
    }
    return ws;
  };
  Watched.prototype = NativeSocket.prototype;
  ['CONNECTING', 'OPEN', 'CLOSING', 'CLOSED'].forEach(function (k) { Watched[k] = NativeSocket[k]; });
  window.WebSocket = Watched;
})();
"""

SETTINGS_JS = """() => { try { return JSON.parse(localStorage.getItem('tlm_voice_mode_v1') || '{}') || {}; }
  catch (e) { return {}; } }"""
ASKED_JS = """() => { try { return JSON.parse(localStorage.getItem('tlm_voice_pack_asked_v1') || '{}') || {}; }
  catch (e) { return {}; } }"""
FORGET_ASKED_JS = "() => { localStorage.removeItem('tlm_voice_pack_asked_v1'); return true; }"
STATUS_JS = """async () => {
  try { const r = await fetch('/agent/voice_packs/', { credentials: 'same-origin' }); return await r.json(); }
  catch (e) { return { ok: false, error: String(e) }; } }"""
ROWS_JS = """() => Array.from(document.querySelectorAll('#tlm-voice-packs .tlm-voice-pack')).map(row => {
  const action = row.querySelector('[data-role="action"]'), bar = row.querySelector('[data-role="bar"]');
  const shown = !!action && !action.hidden;
  return { pack: row.dataset.pack || '', state: row.dataset.state || '',
           text: ((row.querySelector('[data-role="status"]') || {}).textContent || '').trim(),
           action: shown ? (action.dataset.kind || '') : '', label: shown ? action.textContent.trim() : '',
           bar: !!bar && !bar.hidden }; })"""
POPUP_JS = """() => {
  const host = document.querySelector('.tlmpop-overlay');
  if (!host || host.style.display === 'none') return null;
  const text = sel => ((host.querySelector(sel) || {}).textContent || '').trim();
  return { title: text('.tlmpop-title'), message: text('.tlmpop-msg'), detail: text('.tlmpop-sub'),
           buttons: Array.from(host.querySelectorAll('.tlmpop-btn')).map(b => b.textContent.trim()) }; }"""
# Every text the note line shows is recorded by the page itself: a note can be replaced a
# second later (the "speech recognition runs on the processor" notice), before a check looks.
NOTES_OBSERVER = r"""
(function () {
  window.__tlmNotes = [];
  function hook() {
    var el = document.getElementById('voice-stage-note');
    if (!el) { setTimeout(hook, 200); return; }
    new MutationObserver(function () {
      var text = (el.textContent || '').trim();
      if (text) window.__tlmNotes.push(text);
    }).observe(el, { childList: true, characterData: true, subtree: true });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', hook); else hook();
})();
"""
NOTES_JS = "() => (window.__tlmNotes || []).slice()"
COMPACT_JS = """() => { const m = window.TlmModelCapacity;
  try { return m ? { compact: !!m.isCompact(), locked: !!m.isLocked() } : null; } catch (e) { return null; } }"""
CLEAR_INPUT_JS = "() => { const i = document.querySelector('#chat-message-input'); if (i) i.value = ''; }"
NOT_NOW = ".tlmpop-overlay .tlmpop-btn:not(.tlmpop-btn-primary)"
DOWNLOAD = ".tlmpop-overlay .tlmpop-btn-primary"
OVERLAY = "#tlm-voice-mode-overlay"


# ------------------------------------------------------------------- the test folders
def prepare():
    """Her own voice must already be in the test folder and her processor voice must not
    (the two folders this test itself installed last time are removed, nothing else). The
    server this test starts inherits the three test variables. Returns a problem or ''."""
    if not (PACK_ROOT / "voice_packages" / "her_voice" / MARKER).is_file():
        return "her voice files are not in %s (prove_her_voice_pack.py download puts them there)" % PACK_ROOT
    for folder in (PACK_ROOT / "voice_packages" / "processor_voice", PACK_ROOT / "voice_models" / "supertonic-3"):
        for attempt in range(10):
            if not folder.exists():
                break
            try:
                shutil.rmtree(folder)
                say("   removed what the last run installed: %s" % folder)
            except OSError as exc:
                if attempt == 9:
                    return "could not remove %s: %s" % (folder, exc)
                time.sleep(1.0)
    if not (CACHE[0] / "supertonic-1.3.1-py3-none-any.whl").is_file():
        return "the processor voice's wheel is not in %s" % CACHE[0]
    if not os.path.isfile(SYSTEM_PYTHON):
        return "the system Python is missing: %s" % SYSTEM_PYTHON
    os.environ.update({"TLAMATINI_VOICE_PYTHON": SYSTEM_PYTHON,
                       "TLAMATINI_VOICE_PACK_ROOT": str(PACK_ROOT),
                       "TLAMATINI_VOICE_PACK_CACHE": os.pathsep.join(str(folder) for folder in CACHE)})
    for name in ("TLAMATINI_VOICE_PROFILE", "TLAMATINI_VOICE_MODELS", "TLAMATINI_SMART_TURN", "CUDA_VISIBLE_DEVICES"):
        os.environ.pop(name, None)
    say("   the server starts with TLAMATINI_VOICE_PYTHON=%s, TLAMATINI_VOICE_PACK_ROOT=%s and a cache of %d folder(s)"
        % (SYSTEM_PYTHON, PACK_ROOT, len(CACHE)))
    return ""


# ------------------------------------------------------------------- helpers
def launch(pw):
    args = ["--start-maximized", "--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required"]
    say("   the user speaks through the page's test microphone (Windows voice recordings)")
    try:
        return pw.chromium.launch(headless=False, channel="chrome", args=args)
    except Exception as exc:                        # noqa: BLE001
        say("real Chrome unavailable (%s) - bundled Chromium, STILL HEADED" % str(exc)[:120])
        return pw.chromium.launch(headless=False, args=args)


def set_toggle(page, key, on):
    selector = C.SEL[key]
    if not page.locator(selector).count():
        return False
    if page.is_checked(selector) != on and page.is_enabled(selector):
        page.click(selector, force=True)
        page.wait_for_timeout(400)
    return page.is_checked(selector) == on


def open_chat(browser):
    ctx = browser.new_context(no_viewport=True)
    ctx.add_init_script(MIC)                        # first: the page's microphone is the test's
    ctx.add_init_script(vm.OBSERVE)
    ctx.add_init_script(NOTES_OBSERVER)
    page = ctx.new_page()
    page.set_default_timeout(C.NAV_TIMEOUT_MS)
    vm.watch_voice_socket(page, RUN)
    page.on("console", lambda m: say("   [page %s] %s" % (m.type, m.text[:300]))
            if m.type in ("warning", "error") else None)
    page.goto(C.BASE_URL + C.LOGIN_PATH)
    page.fill(C.SEL["login_user"], C.USERNAME)
    page.fill(C.SEL["login_pass"], C.PASSWORD)
    page.click(C.SEL["login_submit"])
    page.wait_for_load_state("networkidle")
    page.goto(C.BASE_URL + C.CHAT_PATH)
    page.wait_for_selector(C.SEL["chat_input"])
    page.bring_to_front()
    if not vm.wait_idle(page, 240):
        return page, "the chat never became ready"
    for key in ("t_ask_execs", "t_multi_turn", "t_acpx", "t_internet", "t_exec_report"):
        set_toggle(page, key, False)
    try:
        page.wait_for_selector(vm.TALK + ":not([disabled])", timeout=120000)
    except Exception:                               # noqa: BLE001
        return page, "the Talk button never became available (is this the Voice Mode build?)"
    say("   compact mode on this page: %s" % json.dumps(page.evaluate(COMPACT_JS)))
    return page, ""


def onset(samples, threshold_db=-45.0, frame=320):
    """Seconds before the first word of a trimmed recording (its edge margin)."""
    for i in range(len(samples) // frame):
        chunk = samples[i * frame:(i + 1) * frame]
        rms = math.sqrt(sum(s * s for s in chunk) / frame) / 32768.0
        if 20.0 * math.log10(max(rms, 1e-9)) > threshold_db:
            return i * frame / float(vm.SR)
    return 0.0


def play(page, name, clips):
    """The user says this recording now; returns the wall-clock second its first word begins."""
    b64 = base64.b64encode(clips[name].tobytes()).decode("ascii")
    began = page.evaluate("([b64, rate]) => window.__tlmMic.play(b64, rate)", [b64, vm.SR])
    say("   the user says %r" % WORDS[name])
    return began / 1000.0 + ONSET[name]


def find(mark, kind, test=None):
    for t, r, data in vm.EVENTS[mark:]:
        if r == RUN and data.get("event") == kind and (test is None or test(data)):
            return dict(data, _t=t)
    return None


def wait_for(page, probe, timeout, what=""):
    start = last = time.time()
    while time.time() - start < timeout:
        value = probe()
        if value:
            return value
        if what and time.time() - last > 10:
            say("   ... %s (state %s, %d s)" % (what, page.evaluate(vm.STATE_JS) or "?", int(time.time() - start)))
            last = time.time()
        page.wait_for_timeout(50)
    return None


def stats(page):
    return page.evaluate(vm.STATS_JS) or {}


def has_any(text, wanted):
    return any(vm.has_words(text, (w,)) for w in wanted)


def her_sentences(mark, turn):
    return [d for _, r, d in vm.EVENTS[mark:]
            if r == RUN and d.get("event") == "sentence" and d.get("turn_id") == turn]


def her_words(mark, turn):
    return " ".join(str(d.get("text", "")) for d in her_sentences(mark, turn))


def voice_info(mark):
    """The voice of the session started after mark: a late 'voice' event, else 'ready'."""
    late = None
    for _, r, data in vm.EVENTS[mark:]:
        if r == RUN and data.get("event") == "voice":
            late = data.get("voice") or {}
    if late is not None:
        return late
    ready = find(mark, "ready")
    voice = (ready or {}).get("voice") or {}
    return None if not ready or voice.get("pending") else voice


def start_session(page):
    """Click Talk and wait until she listens. Returns (mark, listening)."""
    page.evaluate(CLEAR_INPUT_JS)
    mark = len(vm.EVENTS)
    started = time.time()
    page.click(vm.TALK)
    state = vm.wait_state(page, ("listening",), 240, "waiting for her to listen", vm.ended_early(started))
    return mark, state == "listening"


def end_session(page):
    """Escape until Voice Mode is off (an open question takes the first Escape)."""
    try:
        for _ in range(3):
            if page.evaluate(vm.STATE_JS) in ("", "off"):
                break
            page.keyboard.press("Escape")
            vm.wait_state(page, ("off",), 10)
        page.wait_for_timeout(800)
        page.evaluate(CLEAR_INPUT_JS)
    except Exception as exc:                        # noqa: BLE001
        say("   (could not end the session cleanly: %s)" % str(exc)[:160])


def open_voice_settings(page):
    page.click("#config-menu-button")
    page.wait_for_timeout(400)
    page.click("#config-voice-mode")
    try:
        page.wait_for_selector(OVERLAY, state="visible", timeout=10000)
        return True
    except Exception:                               # noqa: BLE001
        return False


def dialog_closed(page):
    return not page.locator(OVERLAY).is_visible()


def pack_rows(page):
    """Config -> Voice Mode's two voice-file rows, once the server's answer painted both."""
    rows = {row["pack"]: row for row in (page.evaluate(ROWS_JS) or [])}
    return rows if all((rows.get(p) or {}).get("state") for p in ("her_voice", "processor_voice")) else None


def both_installed(page):
    rows = pack_rows(page)
    return rows if rows and all(rows[p].get("state") == "installed" for p in ("her_voice", "processor_voice")) else None


def show_voice_files(page):
    """Scroll Config -> Voice Mode down to its voice files, so the photo shows them."""
    try:
        page.locator("#tlm-voice-packs").scroll_into_view_if_needed(timeout=3000)
        page.wait_for_timeout(300)
    except Exception:                               # noqa: BLE001
        pass


def notes_since(page, start):
    return (page.evaluate(NOTES_JS) or [])[start:]


def note_count(page):
    return len(page.evaluate(NOTES_JS) or [])


def server_status(page):
    return page.evaluate(STATUS_JS) or {}


def pack_state(status, pack):
    return (status.get("packs") or {}).get(pack) or {}


def mouth_line(log):
    """The server's last "[VOICE-MODE] Mouth interpreter: ..." line (interpreter, packs, engine)."""
    lines = [line for line in log.splitlines() if "Mouth interpreter:" in line]
    return lines[-1].strip() if lines else ""


def ask(page, mark, clips, start_index, name):
    """Play the question; wait for her whole answer. Returns (final, turn)."""
    play(page, "question", clips)
    final = vm.wait_event(page, mark, RUN, "final", 60, "waiting for her to write the question down")
    text = (final or {}).get("text", "")
    check("%s she hears the question" % name, bool(final) and vm.has_words(text, WORDS["question_words"]),
          text or vm.dropped_reason(mark, RUN))
    if not final:
        return None, None
    vm.wait_state(page, ("speaking",), 240, "waiting for her answer", vm.chat_refused(start_index))
    vm.wait_state(page, ("listening",), 240, "waiting for her to finish her answer")
    return final, final["turn_id"]


def check_answer(page, mark, turn, name, engine):
    sentences = her_sentences(mark, turn)
    st = stats(page)
    words = her_words(mark, turn)
    with_audio = sum(1 for s in sentences if s.get("audio"))
    check("%s ... and she answers in that voice" % name,
          bool(sentences) and with_audio > 0 and st.get("engine") == engine and has_any(words, WORDS["answer_words"]),
          "engine %s, %d sentence(s), %d with her audio: %s"
          % (st.get("engine") or "-", len(sentences), with_audio, words[:150]))


def step(name, func, *args):
    """One block of checks; a crash in it is a FAIL with its reason, and the next block runs."""
    say("-" * 78)
    try:
        func(*args)
    except Exception:                               # noqa: BLE001
        check("%s ran to the end" % name, False, traceback.format_exc()[-400:])
        try:
            shot(args[0], "%s_crashed" % name)
        except Exception:                           # noqa: BLE001
            pass
        end_session(args[0])


# ------------------------------------------------------------------- the checks
def f1_config_lists_the_files(page):
    say("F1 - Config -> Voice Mode lists her voice files")
    status = server_status(page)
    her, proc = pack_state(status, "her_voice"), pack_state(status, "processor_voice")
    root = status.get("root") or ""
    same_root = bool(root) and Path(root).resolve() == PACK_ROOT.resolve()
    check("F1 the server uses the test folder: her own voice there, her processor voice not, an NVIDIA "
          "card, no developer voice",
          status.get("ok") is True and status.get("nvidia") is True and status.get("developer_voice") is False
          and her.get("installed") is True and proc.get("installed") is False and same_root,
          "ok %s, nvidia %s, developer_voice %s, root %s, her_voice %s, processor_voice %s"
          % (status.get("ok"), status.get("nvidia"), status.get("developer_voice"), root or "-",
             her.get("state"), proc.get("state")))
    opened = open_voice_settings(page)
    rows = wait_for(page, lambda: pack_rows(page), 15, "waiting for the voice files to be listed") or {}
    her_row, proc_row = rows.get("her_voice") or {}, rows.get("processor_voice") or {}
    check("F1 Config -> Voice Mode: her own voice installed; her processor voice not, with a Download button",
          opened and her_row.get("state") == "installed" and not her_row.get("action")
          and proc_row.get("state") == "missing" and proc_row.get("action") == "start",
          "her_voice %s (%s) / processor_voice %s (%s, button %r)"
          % (her_row.get("state"), her_row.get("text", "")[:60], proc_row.get("state"),
             proc_row.get("text", "")[:80], proc_row.get("label")))
    show_voice_files(page)
    shot(page, "F1_config_voice_files")


def f2_save_asks_once(page):
    say("F2 - Saving her processor voice without its files asks once")
    if dialog_closed(page) and not open_voice_settings(page):
        check("F2 Config -> Voice Mode opens", False, "the dialog did not open")
        return
    page.locator("input[name='tlm-voice-mode-voice'][value='processor']").check(force=True)
    page.click("#tlm-voice-mode-save")
    popup = wait_for(page, lambda: page.evaluate(POPUP_JS), 15, "waiting for the question")
    check("F2 Save asks once to download her processor voice's files",
          bool(popup) and popup.get("title") == WORDS["ask_title"] and len(popup.get("buttons") or []) == 2,
          json.dumps(popup, ensure_ascii=False)[:300] if popup else "no question appeared")
    shot(page, "F2_save_asks")
    if popup:
        page.click(NOT_NOW)
    closed = wait_for(page, lambda: dialog_closed(page), 10, "waiting for the dialog to close")
    saved = page.evaluate(SETTINGS_JS) or {}
    asked = page.evaluate(ASKED_JS) or {}
    proc = pack_state(server_status(page), "processor_voice")
    check("F2 'Not now': the choice is saved, nothing downloads, and it will not be asked again",
          bool(closed) and saved.get("voice") == "processor" and asked.get("processor_voice") is True
          and proc.get("state") == "idle" and proc.get("installed") is False,
          "dialog closed %s, saved voice %s, asked %s, server %s"
          % (bool(closed), saved.get("voice"), json.dumps(asked), proc.get("state")))


def f3_talk_without_files(page):
    say("F3 - Talk without the files: the browser voice speaks, and she does not ask again")
    notes_at = note_count(page)
    mark, listening = start_session(page)
    voice = wait_for(page, lambda: voice_info(mark), 120, "waiting for her voice to be chosen") or {}
    offer = voice.get("offer") or {}
    check("F3 without her processor voice's files the browser voice speaks, and the files are offered",
          listening and voice.get("engine") == "browser" and offer.get("pack") == "processor_voice",
          json.dumps(voice, ensure_ascii=False)[:300])
    note = wait_for(page, lambda: next((t for t in notes_since(page, notes_at)
                                        if has_any(t, WORDS["processor_off"])), None), 8, "waiting for the note line")
    check("F3 ... the note line says her processor voice is not available (not 'her own voice')", bool(note),
          note or " | ".join(notes_since(page, notes_at))[:300] or "no note line")
    page.wait_for_timeout(3000)
    popup = page.evaluate(POPUP_JS)
    check("F3 ... but she does not ask again (Save asked already)", popup is None,
          json.dumps(popup, ensure_ascii=False)[:200] if popup else "no question on the screen")
    shot(page, "F3_browser_voice_no_second_ask")
    end_session(page)


def f4_first_talk_asks_and_downloads(page):
    say("F4 - A browser never asked: the first Talk asks once, and Download brings her voice")
    page.evaluate(FORGET_ASKED_JS)
    notes_at = note_count(page)
    log_at = vm.log_size()
    mark, listening = start_session(page)
    voice = wait_for(page, lambda: voice_info(mark), 120, "waiting for her voice to be chosen") or {}
    popup = wait_for(page, lambda: page.evaluate(POPUP_JS), 20, "waiting for her question")
    check("F4 the first Talk asks once to download her processor voice",
          listening and bool(popup) and popup.get("title") == WORDS["offer_title"]
          and (page.evaluate(ASKED_JS) or {}).get("processor_voice") is True,
          json.dumps(popup, ensure_ascii=False)[:300] if popup else json.dumps(voice, ensure_ascii=False)[:200])
    shot(page, "F4_talk_asks")
    if not popup:
        end_session(page)
        return
    page.click(DOWNLOAD)
    shown = [0]

    def ready():
        notes = notes_since(page, notes_at)
        for text in notes[shown[0]:]:
            say("   note line: %s" % text)
        shown[0] = len(notes)
        return next((text for text in notes if has_any(text, WORDS["ready"])), None)

    ready_note = wait_for(page, ready, 300, "waiting for her processor voice to be ready")
    shot(page, "F4_voice_ready")
    proc = pack_state(server_status(page), "processor_voice")
    check("F4 Download: the note line follows it and then says her voice is ready",
          bool(ready_note) and proc.get("installed") is True,
          "%s ; server: %s, installed %s" % (" | ".join(notes_since(page, notes_at))[:300], proc.get("state"),
                                             proc.get("installed")))
    log = vm.server_log_from(log_at)
    taken = log.count("taken from this computer")
    installed = "processor_voice installed in" in log
    check("F4 ... and every file came from this computer, none from the internet (%d of %d)"
          % (taken, PROCESSOR_FILES),
          taken == PROCESSOR_FILES and installed,
          "server log: %d '[VOICE-PACK] ... taken from this computer' line(s), the installed line %s"
          % (taken, "is there" if installed else "is MISSING"))
    end_session(page)


def f5_processor_voice_from_the_files(page, clips):
    say("F5 - Talk again: her processor voice answers from the downloaded files")
    log_at = vm.log_size()
    start_index = len(vm.cards(page))
    mark, listening = start_session(page)
    voice = wait_for(page, lambda: voice_info(mark), 240, "waiting for her processor voice to load") or {}
    line = mouth_line(vm.server_log_from(log_at))
    check("F5 her processor voice (Supertonic) starts from her voice files; nothing is offered",
          listening and voice.get("engine") == "supertonic" and not voice.get("offer")
          and "processor_voice" in line and "TLAMATINI_VOICE_PYTHON" in line,
          "%s ; %s" % (json.dumps(voice, ensure_ascii=False)[:200], line[-260:] or "no Mouth line in the server log"))
    if not listening:
        shot(page, "F5_not_listening")
        return
    final, turn = ask(page, mark, clips, start_index, "F5")
    if final:
        check_answer(page, mark, turn, "F5", "supertonic")
    shot(page, "F5_processor_voice_answer")
    end_session(page)


def f6_both_installed_and_her_own_voice(page, clips):
    say("F6 - Config shows both voices installed; Reset brings her own voice from her voice files")
    opened = open_voice_settings(page)
    # The rows keep their last painting until the dialog's own request answers: wait for it.
    asked_at = time.time()
    rows = wait_for(page, lambda: both_installed(page), 15, "waiting for the voice files to be listed") \
        or pack_rows(page) or {}
    say("   the rows were painted from the server %.1f s after the dialog opened" % (time.time() - asked_at))
    states = {p: (rows.get(p) or {}).get("state") for p in ("her_voice", "processor_voice")}
    check("F6 Config -> Voice Mode: both voices installed, no Download button",
          opened and all(state == "installed" for state in states.values())
          and not any((rows.get(p) or {}).get("action") for p in states),
          json.dumps(states))
    show_voice_files(page)
    shot(page, "F6_both_installed")
    if opened:
        page.click("#tlm-voice-mode-reset")
        page.click("#tlm-voice-mode-save")
        wait_for(page, lambda: dialog_closed(page), 10, "waiting for the dialog to close")
    saved = page.evaluate(SETTINGS_JS) or {}
    log_at = vm.log_size()
    start_index = len(vm.cards(page))
    mark, listening = start_session(page)
    voice = wait_for(page, lambda: voice_info(mark), 240, "waiting for her own voice to load") or {}
    line = mouth_line(vm.server_log_from(log_at))
    check("F6 Reset: her own voice (Kokoro) on the graphics card, from her voice files",
          saved.get("voice") == "auto" and listening and voice.get("engine") == "kokoro"
          and "cuda" in str(voice.get("device", "")).lower() and "her_voice" in line,
          "saved %s ; %s ; %s" % (saved.get("voice"), json.dumps(voice, ensure_ascii=False)[:200],
                                  line[-260:] or "no Mouth line in the server log"))
    if not listening:
        shot(page, "F6_not_listening")
        return
    final, turn = ask(page, mark, clips, start_index, "F6")
    if final:
        check_answer(page, mark, turn, "F6", "kokoro")
    shot(page, "F6_her_own_voice_answer")
    end_session(page)


# ------------------------------------------------------------------- the run
def run_all(pw, clips):
    browser = launch(pw)
    try:
        page, problem = open_chat(browser)
        if problem:
            shot(page, "F0_chat_not_ready")
            raise vm.EnvironmentNotReady(problem)
        step("F1", f1_config_lists_the_files, page)
        step("F2", f2_save_asks_once, page)
        step("F3", f3_talk_without_files, page)
        step("F4", f4_first_talk_asks_and_downloads, page)
        step("F5", f5_processor_voice_from_the_files, page, clips)
        step("F6", f6_both_installed_and_her_own_voice, page, clips)
    finally:
        browser.close()


def main():
    say("=" * 78)
    say("VOICE MODE DAY 5 - HER VOICE FILES - VISIBLE E2E (%s)   Angela Lopez Mendoza" % vm.EDITION.upper())
    say("target %s   server log %s" % (C.BASE_URL, vm.SERVER_LOG))
    say("test folder %s   files copied from %s" % (PACK_ROOT, CACHE[0]))
    say("=" * 78)
    if ":8000" in C.BASE_URL:
        say("!! refusing to run against :8000 - that is the INSTALLED Tlamatini, not this code")
        return vm.finish(4)
    for old in os.listdir(vm.OUT):
        low = old.lower()
        if low.startswith(vm.TAG.lower() + "_") and low.endswith(".png"):
            try:
                os.remove(os.path.join(vm.OUT, old))
            except OSError:
                pass
    try:
        voice, voices = vm.pick_voice()
        if not voice:
            say("!! no Windows voice for '%s' is installed (found: %s)"
                % (vm.VOICE_CULTURE, ", ".join("%s %s" % (v.get("Name"), v.get("Culture")) for v in voices) or "none"))
            return vm.finish(4)
        say("the user is played by the Windows voice %s (%s, %s)" % (voice["Name"], voice["Culture"], voice["Gender"]))
        made = vm.synthesize(voice["Name"], [("vf_question", WORDS["question"])])
        clips = {"question": made["vf_question"]}
    except Exception as exc:                        # noqa: BLE001
        say("!! the test recording could not be made: %s" % exc)
        return vm.finish(4)
    ONSET.update({name: onset(samples) for name, samples in clips.items()})
    port = int(C.BASE_URL.rsplit(":", 1)[1])
    if vm.stop_server(port):                        # it must start again with the test folders
        time.sleep(3.0)
    problem = prepare()
    if problem:
        say("!! ENVIRONMENT NOT READY: %s" % problem)
        return vm.finish(4)
    try:
        state = vm.ensure_ready(C.BASE_URL, C.USERNAME, C.PASSWORD)
        if not state.get("ok"):
            say("!! ENVIRONMENT NOT READY: %s" % state.get("reason"))
            return vm.finish(4)
        with sync_playwright() as pw:
            run_all(pw, clips)
    finally:
        # This server runs with the test folders: no later run may use it by mistake.
        if vm.stop_server(port):
            say("   stopped the test server (it ran with the test folders)")
    return vm.finish(0 if vm.RESULTS and all(ok for _, ok, _ in vm.RESULTS) else 1)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except vm.EnvironmentNotReady as exc:
        say("!! ENVIRONMENT NOT READY: %s" % exc)
        sys.exit(vm.finish(4))
    except Exception:                               # noqa: BLE001
        say("!! the run crashed:\n" + traceback.format_exc())
        sys.exit(vm.finish(1))
