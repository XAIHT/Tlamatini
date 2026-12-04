# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode day 4 (Phase 3) - VISIBLE E2E: spoken commands, Multi-Turn and Ask Execs by
voice, and the voice chosen in Config -> Voice Mode.

A HEADED Chrome drives the real chat page of the SOURCE server on :8001. The user is played
by a Windows voice through a test microphone that the page opens like a real one
(getUserMedia), so each recording plays at the right moment. Checked, with full-desktop
Shoter photos:

  D1 Config -> Voice Mode opens from the Config menu with its four voices, and saves
  D2 "Repeat that." after an answer: she says it again, and nothing goes to the chat
  D3 Multi-Turn by voice: while your request runs she keeps listening
  D4 ... other words steer her (the steering box); "Stop." cancels the request like Cancel
  D5 Ask Execs by voice: she asks "May I run ...?" and "Yes." answers the Proceed/Deny dialog
  D6 ... the tool runs, and she reads the Multi-Turn answer in her own voice
  D7 Config -> Voice Mode -> Browser voice: no voice model starts; the browser voice speaks
  D8 Config -> Voice Mode -> her processor voice: Supertonic speaks
  D9 Reset -> her own voice again (the default): Kokoro speaks

Run (never against :8000, the installed Tlamatini):
    set TLAMATINI_BASE_URL=http://127.0.0.1:8001
    python voice_mode_phase3_visible.py
Exit codes as voice_mode_visible.py: 0 all passed, 1 failures, 4 environment not ready.
"""
from __future__ import annotations

import base64
import json
import math
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import voice_mode_visible as vm                  # noqa: E402

from playwright.sync_api import sync_playwright  # noqa: E402

C = vm.C
say, check, shot = vm.say, vm.check, vm.shot
vm.TAG = vm.EDITION + "_phase3"                  # its own photos, logs and summary
vm.RUN_LOG = os.path.join(vm.WORK, "run_%s_%s.log" % (vm.TAG, vm.STAMP))
vm.LATEST_LOG = os.path.join(vm.WORK, "latest_%s.log" % vm.TAG)
with open(vm.LATEST_LOG, "w", encoding="utf-8"):
    pass                                         # this run's own latest log starts empty
RUN = 6
ONSET = {}           # recording -> seconds before its first word
LINES = {
    "en": {"question": "What is the capital of France?",
           "question_words": ("capital", "france"),
           "answer_words": ("paris",),
           "repeat": "Repeat that.",
           "wait_task": "Use the Executer tool to wait for thirty seconds, then tell me that you are done.",
           "wait_words": ("thirty", "30", "wait", "seconds"),
           "steer": "Keep your answer short, please.",
           "stop": "Stop.",
           "cancelled_words": ("stopped",),
           "echo_task": "Use the Executer tool to run the command echo hello voice.",
           "echo_heard": ("echo", "hello"),
           "echo_words": ("hello", "voice"),
           "ask_words": ("may", "run"),
           "busy_words": ("still answering another request",),
           # the chat card's links for a file she made: shown, never read aloud
           "screen_words": ("load in canvas", "save all files received"),
           "yes": "Yes."},
    "es": {"question": "¿Cuál es la capital de Francia?",
           "question_words": ("capital", "francia"),
           "answer_words": ("paris",),
           "repeat": "Repítelo.",
           "wait_task": "Usa la herramienta Executer para esperar treinta segundos y luego dime que terminaste.",
           "wait_words": ("treinta", "30", "esperar", "segundos"),
           "steer": "Hazlo breve, por favor.",
           "stop": "Detente.",
           "cancelled_words": ("detuve",),
           # "echo" said in Spanish is heard as "hecho": the Windows command "ver" is a Spanish word.
           "echo_task": "Usa la herramienta Executer para ejecutar el comando ver.",
           "echo_heard": ("comando", "ver"),
           "echo_words": ("windows",),
           "ask_words": ("puedo", "ejecutar"),
           "busy_words": ("todavia estoy respondiendo",),
           "screen_words": ("cargar en el canvas", "guardar todos los archivos recibidos"),
           "yes": "Sí."},
}[vm.EDITION]
SPOKEN = ("question", "repeat", "wait_task", "steer", "stop", "echo_task", "yes")
VOICES = ["auto", "processor", "orpheus", "browser"]

# The test microphone: getUserMedia gives the page a stream the harness speaks into
# (the same one as voice_mode_barge_visible.py).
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

THINKING_JS = "() => !!(window.TlmVoiceMode && window.TlmVoiceMode.thinking && window.TlmVoiceMode.thinking())"
ASKING_JS = "() => !!(window.TlmVoiceMode && window.TlmVoiceMode.asking && window.TlmVoiceMode.asking())"
DIALOG_JS = "() => (window.TlmExecPermission && window.TlmExecPermission.current()) || ''"
BUSY_JS = r"""() => {
  let running = false;
  try { running = !!inLongOperation; } catch (e) { running = false; }
  return running || !!document.getElementById('wait-spinner');
}"""
SETTINGS_JS = """() => { try { return JSON.parse(localStorage.getItem('tlm_voice_mode_v1') || '{}') || {}; }
  catch (e) { return {}; } }"""
VOICE_RADIOS_JS = """() => Array.from(document.querySelectorAll("input[name='tlm-voice-mode-voice']")).map(i => i.value)"""
VOICE_CHECKED_JS = """() => { const c = document.querySelector("input[name='tlm-voice-mode-voice']:checked");
  return c ? c.value : ''; }"""
COMPACT_JS = """() => { const m = window.TlmModelCapacity;
  try { return m ? { compact: !!m.isCompact(), locked: !!m.isLocked() } : null; } catch (e) { return null; } }"""
CLEAR_INPUT_JS = "() => { const i = document.querySelector('#chat-message-input'); if (i) i.value = ''; }"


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
    say("   the user says %r" % LINES[name])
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


def busy(page):
    return bool(page.evaluate(BUSY_JS))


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
    """Escape until Voice Mode is off. An open dialog (Proceed/Deny) takes the first Escape,
    so one press is not always enough: 2026-12-04 it only closed the dialog, she went on
    speaking, and the next check's Talk click ended her session instead of starting one."""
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


def wait_chat_idle(page, timeout=180):
    return wait_for(page, lambda: not busy(page), timeout, "waiting for the chat to be free")


def wait_out_stopped_tool(page, log_at, timeout=120):
    """A stopped request is not over when the chat looks free: its RUNNING tool is not killed
    (D3's 30-second wait goes on), and until that request really ends a new one is refused
    ("I'm still answering another request"). 2026-12-04 the Spanish D5 hit exactly that,
    twice: the model ran the wait with the direct execute_command tool, which prints no
    LAUNCH START / LAUNCH END lines, so counting those waited for nothing. D5 tests Ask
    Execs, not that race, so it waits for the stopped request's own end in the server log
    (its "[CONTEXT-TURN] answer finished" line, printed as the request lets go), plus a
    moment."""
    started = time.time()
    while time.time() - started < timeout:
        if "[CONTEXT-TURN] answer finished" in vm.server_log_from(log_at):
            say("   the stopped request has ended (waited %.0f s)" % (time.time() - started))
            page.wait_for_timeout(3000)
            return True
        page.wait_for_timeout(1000)
    say("   (the stopped request had not ended after %d s)" % timeout)
    return False


def busy_reply(page, start_index):
    """Her "I'm still answering another request" card after ``start_index``, or ''."""
    for card in vm.cards(page)[start_index:]:
        if card.get("bot") and has_any(card.get("text", ""), LINES["busy_words"]):
            return card.get("text", "")[:160]
    return ""


def ask_question(page, mark, clips, start_index):
    """Play the question; wait for her whole answer. Returns (final, turn)."""
    play(page, "question", clips)
    final = vm.wait_event(page, mark, RUN, "final", 60, "waiting for her to write the question down")
    text = (final or {}).get("text", "")
    check("%s she hears the question" % CURRENT[0], bool(final) and vm.has_words(text, LINES["question_words"]),
          text or vm.dropped_reason(mark, RUN))
    if not final:
        return None, None
    vm.wait_state(page, ("speaking",), 240, "waiting for her answer", vm.chat_refused(start_index))
    vm.wait_state(page, ("listening",), 240, "waiting for her to finish her answer")
    return final, final["turn_id"]


def open_voice_settings(page):
    page.click("#config-menu-button")
    page.wait_for_timeout(400)
    page.click("#config-voice-mode")
    try:
        page.wait_for_selector("#tlm-voice-mode-overlay", state="visible", timeout=10000)
        return True
    except Exception:                               # noqa: BLE001
        return False


def save_voice_settings(page, voice=None, reset=False):
    """Choose a voice (or Reset) in Config -> Voice Mode and Save. Returns what was saved."""
    if not open_voice_settings(page):
        return {}
    if reset:
        page.click("#tlm-voice-mode-reset")
    else:
        page.locator("input[name='tlm-voice-mode-voice'][value='%s']" % voice).check(force=True)
    page.click("#tlm-voice-mode-save")
    try:
        page.wait_for_selector("#tlm-voice-mode-overlay", state="hidden", timeout=10000)
    except Exception:                               # noqa: BLE001
        pass
    return page.evaluate(SETTINGS_JS) or {}


CURRENT = ["D0"]     # the check being run, for shared helpers' names
TOOLS_SINCE = [None]  # server-log offset where D3's request (and its tool) began


def step(name, func, *args):
    """One block of checks; a crash in it is a FAIL with its reason, and the next block runs."""
    CURRENT[0] = name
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
def d1_settings(page):
    say("D1 - Config -> Voice Mode")
    opened = open_voice_settings(page)
    values = page.evaluate(VOICE_RADIOS_JS) if opened else []
    chosen = page.evaluate(VOICE_CHECKED_JS) if opened else ""
    check("D1 Config -> Voice Mode opens from the Config menu with its four voices",
          opened and values == VOICES, "voices %s, chosen now %s" % (values, chosen or "-"))
    shot(page, "D1_config_voice_mode")
    if opened:
        page.locator("input[name='tlm-voice-mode-voice'][value='auto']").check(force=True)
        page.click("#tlm-voice-mode-save")
        page.wait_for_selector("#tlm-voice-mode-overlay", state="hidden", timeout=10000)
    saved = page.evaluate(SETTINGS_JS) or {}
    check("D1 ... Save keeps the choice in this browser",
          saved.get("voice") == "auto" and saved.get("language") == vm.EDITION, json.dumps(saved))


def d2_repeat(page, clips):
    say("D2 - 'repeat' after an answer")
    start_index = len(vm.cards(page))
    mark, listening = start_session(page)
    check("D2 Voice Mode listens", listening, page.evaluate(vm.STATE_JS))
    if not listening:
        shot(page, "D2_not_listening")
        return
    final, turn = ask_question(page, mark, clips, start_index)
    if not final:
        shot(page, "D2_question_not_heard")
        end_session(page)
        return
    first = her_words(mark, turn)
    check("D2 she answers the question", has_any(first, LINES["answer_words"]), first[:200])
    before = len(vm.cards(page))
    mark2 = len(vm.EVENTS)
    play(page, "repeat", clips)
    final2 = vm.wait_event(page, mark2, RUN, "final", 60, "waiting for her to hear %r" % LINES["repeat"])
    check("D2 %r is heard as a command" % LINES["repeat"], bool(final2) and final2.get("command") == "repeat",
          json.dumps(final2 or {}, ensure_ascii=False)[:200])
    again = wait_for(page, lambda: find(mark2, "answer_start", lambda d: d.get("kind") == "repeat"), 30,
                     "waiting for her to say it again")
    if again:
        page.wait_for_timeout(1200)
        shot(page, "D2_she_repeats_her_answer")
    vm.wait_state(page, ("listening",), 120, "waiting for her to finish repeating")
    said = her_words(mark2, (again or {}).get("turn_id"))
    check("D2 she says the same answer again", bool(again) and has_any(said, LINES["answer_words"]),
          said[:200] or "no repeat turn")
    page.wait_for_timeout(1500)
    after = len(vm.cards(page))
    check("D2 ... and nothing goes to the chat", after == before and (stats(page).get("repeats") or 0) >= 1,
          "%d chat cards before, %d after; repeats %s" % (before, after, stats(page).get("repeats")))
    end_session(page)


def d3_d4_multiturn(page, clips):
    say("D3/D4 - Multi-Turn by voice: she listens while she works; steering and %r" % LINES["stop"])
    on = set_toggle(page, "t_multi_turn", True) and set_toggle(page, "t_ask_execs", False)
    check("D3 Multi-Turn is on, Ask Execs off", on,
          "multi-turn %s, ask execs %s" % (page.is_checked(C.SEL["t_multi_turn"]), page.is_checked(C.SEL["t_ask_execs"])))
    mark, listening = start_session(page)
    if not listening:
        check("D3 Voice Mode listens", False, page.evaluate(vm.STATE_JS))
        shot(page, "D3_not_listening")
        return
    TOOLS_SINCE[0] = vm.log_size()             # D5 first waits for this request to end
    play(page, "wait_task", clips)
    final = vm.wait_event(page, mark, RUN, "final", 90, "waiting for her to write the request down")
    text = (final or {}).get("text", "")
    check("D3 she hears the request", bool(final) and has_any(text, LINES["wait_words"]),
          text or vm.dropped_reason(mark, RUN))
    if not final:
        shot(page, "D3_request_not_heard")
        end_session(page)
        return
    thinking = wait_for(page, lambda: page.evaluate(THINKING_JS) and busy(page), 30,
                        "waiting for her to listen while she works")
    stage = page.evaluate(vm.STAGE_JS) or {}
    check("D3 while your request runs she keeps listening", bool(thinking),
          "thinking %s, chat busy %s, stage %r" % (page.evaluate(THINKING_JS), busy(page), stage.get("label")))
    shot(page, "D3_she_works_and_listens")
    if not thinking:
        end_session(page)
        return
    page.wait_for_timeout(1500)
    mark2 = len(vm.EVENTS)
    play(page, "steer", clips)
    heard = wait_for(page, lambda: find(mark2, "thinking_heard"), 40, "waiting for her to hear you while she works")
    steered = wait_for(page, lambda: (stats(page).get("steers") or 0) >= 1, 10)
    check("D4 your words while she works steer her (the steering box)",
          bool(heard) and not (heard or {}).get("command") and bool(steered),
          "%s; steers %s" % (json.dumps(heard or {}, ensure_ascii=False)[:180], stats(page).get("steers")))
    shot(page, "D4_steered_while_working")
    still = busy(page)
    say("   (information) the request is %s when you say %r" % ("still running" if still else "ALREADY OVER", LINES["stop"]))
    mark3 = len(vm.EVENTS)
    play(page, "stop", clips)
    heard3 = wait_for(page, lambda: find(mark3, "thinking_heard", lambda d: d.get("command") == "stop")
                      or find(mark3, "final", lambda d: d.get("command") == "stop"), 40,
                      "waiting for her to hear %r" % LINES["stop"])
    notice = wait_for(page, lambda: find(mark3, "answer_start", lambda d: d.get("kind") == "notice"), 20,
                      "waiting for her to say she stopped")
    idle = wait_chat_idle(page, 90)
    words_heard = [d.get("text") for _, r, d in vm.EVENTS[mark3:]
                   if r == RUN and d.get("event") in ("thinking_heard", "final")]
    check("D4 %r cancels the request, like Cancel" % LINES["stop"],
          still and bool(heard3) and bool(idle) and (stats(page).get("stops") or 0) >= 1,
          "heard %s (words written down: %s), chat free %s, stops %s"
          % (json.dumps(heard3 or {}, ensure_ascii=False)[:160], words_heard, bool(idle), stats(page).get("stops")))
    if notice:
        page.wait_for_timeout(800)
    told = her_words(mark3, (notice or {}).get("turn_id"))
    check("D4 ... and she says so", bool(notice) and has_any(told, LINES["cancelled_words"]), told[:200] or "no notice")
    shot(page, "D4_request_stopped")
    vm.wait_state(page, ("listening",), 60, "waiting for her to listen again")
    end_session(page)


def d5_d6_ask_execs(page, clips):
    say("D5/D6 - Ask Execs by voice")
    if TOOLS_SINCE[0] is not None:
        wait_out_stopped_tool(page, TOOLS_SINCE[0])
    on = set_toggle(page, "t_multi_turn", True) and set_toggle(page, "t_ask_execs", True)
    check("D5 Multi-Turn and Ask Execs are on", on,
          "multi-turn %s, ask execs %s" % (page.is_checked(C.SEL["t_multi_turn"]), page.is_checked(C.SEL["t_ask_execs"])))
    start_index = len(vm.cards(page))
    mark, listening = start_session(page)
    if not listening:
        check("D5 Voice Mode listens", False, page.evaluate(vm.STATE_JS))
        shot(page, "D5_not_listening")
        return
    play(page, "echo_task", clips)
    final = vm.wait_event(page, mark, RUN, "final", 90, "waiting for her to write the request down")
    text = (final or {}).get("text", "")
    check("D5 she hears the request", bool(final) and vm.has_words(text, LINES["echo_heard"]),
          text or vm.dropped_reason(mark, RUN))
    if not final:
        shot(page, "D5_request_not_heard")
        end_session(page)
        return
    dialog = wait_for(page, lambda: page.evaluate(DIALOG_JS) or busy_reply(page, start_index), 300,
                      "waiting for the Proceed/Deny dialog")
    refused = busy_reply(page, start_index)
    if refused and not page.evaluate(DIALOG_JS):
        check("D5 the chat takes the request", False, "refused while another request was finishing: %s" % refused)
        shot(page, "D5_refused_busy")
        end_session(page)
        return
    question = wait_for(page, lambda: find(mark, "answer_start", lambda d: d.get("kind") == "question"), 30,
                        "waiting for her to ask")
    if question:
        page.wait_for_timeout(1200)
    shot(page, "D5_she_asks_aloud")
    ready = wait_for(page, lambda: page.evaluate(vm.STATE_JS) == "listening" and page.evaluate(ASKING_JS), 90,
                     "waiting for her to listen for your answer")
    asked = her_words(mark, (question or {}).get("turn_id"))
    check("D5 the Proceed/Deny dialog opens and she asks it aloud",
          bool(dialog) and bool(question) and vm.has_words(asked, LINES["ask_words"]),
          "dialog %s; %s" % (bool(dialog), asked[:200] or "no question"))
    check("D5 ... then she listens for your answer", bool(ready), "state %s" % page.evaluate(vm.STATE_JS))
    if not (dialog and ready):
        end_session(page)
        return
    mark2 = len(vm.EVENTS)
    play(page, "yes", clips)
    final2 = vm.wait_event(page, mark2, RUN, "final", 40, "waiting for her to hear your answer")
    closed = wait_for(page, lambda: not page.evaluate(DIALOG_JS), 20, "waiting for the dialog to close")
    check("D5 %r answers the dialog with Proceed" % LINES["yes"],
          bool(final2) and final2.get("answer") == "yes" and bool(closed) and (stats(page).get("answered") or 0) >= 1,
          "%s; dialog closed %s; answered %s" % (json.dumps(final2 or {}, ensure_ascii=False)[:160], bool(closed),
                                                 stats(page).get("answered")))
    shot(page, "D5_yes_proceed")
    if not closed:
        check("D6 the tool ran after your answer", False, "the dialog was never answered: nothing ran")
        end_session(page)
        return
    # The model may run more than one command, and each one asks again ("May I run ...?"): a
    # real user answers each by voice. 2026-12-04 the Spanish run asked twice and waited.
    answer, again, started = None, 0, time.time()
    while time.time() - started < 300:
        answer = find(mark2, "answer_start", lambda d: d.get("kind") == "answer")
        if answer:
            break
        if again < 3 and page.evaluate(DIALOG_JS) and page.evaluate(vm.STATE_JS) == "listening" \
                and page.evaluate(ASKING_JS):
            again += 1
            say("   she asks again (another command needs your OK): the user says %r" % LINES["yes"])
            mark3 = len(vm.EVENTS)
            play(page, "yes", clips)
            vm.wait_event(page, mark3, RUN, "final", 40, "waiting for her to hear your answer")
            wait_for(page, lambda: not page.evaluate(DIALOG_JS), 20, "waiting for the dialog to close")
            continue
        elapsed = int(time.time() - started)
        if elapsed and elapsed % 10 == 0:
            say("   ... waiting for her Multi-Turn answer (state %s, %d s)" % (page.evaluate(vm.STATE_JS), elapsed))
        page.wait_for_timeout(1000)
    if again:
        say("   %d more question(s) answered by voice" % again)
    if answer:
        page.wait_for_timeout(1500)
        shot(page, "D6_she_reads_the_answer")
    vm.wait_state(page, ("listening",), 240, "waiting for her to finish the answer")
    idle = wait_chat_idle(page, 60)
    bot = next((c for c in reversed(vm.cards(page)[start_index:]) if c["bot"]), {})
    check("D6 the tool ran: its output is in the answer", bool(idle) and vm.has_words(bot.get("text", ""), LINES["echo_words"]),
          bot.get("text", "")[:220] or "no answer card")
    said = her_words(mark2, (answer or {}).get("turn_id"))
    neural = [d for d in her_sentences(mark2, (answer or {}).get("turn_id")) if d.get("audio")]
    check("D6 she reads the Multi-Turn answer in her own voice",
          bool(answer) and answer.get("voice") == "neural" and bool(neural),
          "voice %s, %d sentence(s) with her audio: %s" % ((answer or {}).get("voice"), len(neural), said[:160]))
    # 2026-12-04 she read the card's "load in canvas" and "save all files" links aloud.
    screen = [w for w in LINES["screen_words"] if vm.has_words(said, (w,))]
    check("D6 ... and does not read the screen's links aloud", bool(said) and not screen,
          ("read aloud: %s" % ", ".join(screen)) if screen else said[:160])
    end_session(page)


def d7_browser_voice(page, clips):
    say("D7 - Config -> Voice Mode -> Browser voice")
    set_toggle(page, "t_ask_execs", False)
    set_toggle(page, "t_multi_turn", False)
    saved = save_voice_settings(page, "browser")
    check("D7 Config -> Voice Mode saves the browser voice", saved.get("voice") == "browser", json.dumps(saved))
    start_index = len(vm.cards(page))
    mark, listening = start_session(page)
    voice = wait_for(page, lambda: voice_info(mark), 30, "waiting for her voice to be chosen") or {}
    check("D7 no voice model starts: the browser voice was chosen",
          listening and voice.get("engine") == "browser" and voice.get("chosen") is True, json.dumps(voice))
    if not listening:
        shot(page, "D7_not_listening")
        return
    final, turn = ask_question(page, mark, clips, start_index)
    if not final:
        shot(page, "D7_question_not_heard")
        end_session(page)
        return
    sentences = her_sentences(mark, turn)
    words = her_words(mark, turn)
    browser = [s for s in vm.spoken(page) if not s.get("neural") and s.get("t", 0) / 1000.0 >= final["_t"] - 1.0]
    check("D7 the browser voice says her answer",
          bool(sentences) and not any(s.get("audio") for s in sentences) and bool(browser)
          and has_any(words, LINES["answer_words"]),
          "%d sentence(s), with audio %d, said by the browser voice %d: %s"
          % (len(sentences), sum(1 for s in sentences if s.get("audio")), len(browser), words[:150]))
    shot(page, "D7_browser_voice_answer")
    end_session(page)


def d8_processor_voice(page, clips):
    say("D8 - Config -> Voice Mode -> her processor voice")
    saved = save_voice_settings(page, "processor")
    check("D8 Config -> Voice Mode saves her processor voice", saved.get("voice") == "processor", json.dumps(saved))
    start_index = len(vm.cards(page))
    mark, listening = start_session(page)
    voice = wait_for(page, lambda: voice_info(mark), 240, "waiting for her processor voice to load") or {}
    check("D8 her processor voice (Supertonic) is chosen", listening and voice.get("engine") == "supertonic",
          json.dumps(voice)[:220])
    if not listening:
        shot(page, "D8_not_listening")
        return
    final, turn = ask_question(page, mark, clips, start_index)
    if not final:
        shot(page, "D8_question_not_heard")
        end_session(page)
        return
    sentences = her_sentences(mark, turn)
    st = stats(page)
    check("D8 ... and she answers with it",
          bool(sentences) and any(s.get("audio") for s in sentences) and st.get("engine") == "supertonic"
          and has_any(her_words(mark, turn), LINES["answer_words"]),
          "engine %s, %d sentence(s): %s" % (st.get("engine") or "-", len(sentences), her_words(mark, turn)[:150]))
    shot(page, "D8_processor_voice_answer")
    end_session(page)


def d9_back_to_default(page):
    say("D9 - Reset -> her own voice again")
    saved = save_voice_settings(page, reset=True)
    check("D9 Reset brings back her own voice (the default)", saved.get("voice") == "auto", json.dumps(saved))
    mark, listening = start_session(page)
    voice = wait_for(page, lambda: voice_info(mark), 240, "waiting for her own voice to load") or {}
    check("D9 ... and Kokoro speaks again (the voice worker restarted)",
          listening and voice.get("engine") == "kokoro", json.dumps(voice)[:220])
    wait_for(page, lambda: page.evaluate(vm.STATE_JS) == "listening", 30)
    shot(page, "D9_her_own_voice_again")
    end_session(page)


# ------------------------------------------------------------------- the run
def run_all(pw, clips):
    browser = launch(pw)
    try:
        page, problem = open_chat(browser)
        if problem:
            shot(page, "D0_chat_not_ready")
            raise vm.EnvironmentNotReady(problem)
        step("D1", d1_settings, page)
        step("D2", d2_repeat, page, clips)
        step("D3", d3_d4_multiturn, page, clips)
        step("D5", d5_d6_ask_execs, page, clips)
        step("D7", d7_browser_voice, page, clips)
        step("D8", d8_processor_voice, page, clips)
        step("D9", d9_back_to_default, page)
    finally:
        try:
            if (page.evaluate(SETTINGS_JS) or {}).get("voice") != "auto":
                save_voice_settings(page, reset=True)
        except Exception:                           # noqa: BLE001
            pass
        browser.close()


def main():
    say("=" * 78)
    say("VOICE MODE DAY 4 (PHASE 3) - VISIBLE E2E (%s)   Angela Lopez Mendoza" % vm.EDITION.upper())
    say("target %s   server log %s" % (C.BASE_URL, vm.SERVER_LOG))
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
        made = vm.synthesize(voice["Name"], [("p3_" + name, LINES[name]) for name in SPOKEN])
        clips = {name: made["p3_" + name] for name in SPOKEN}
    except Exception as exc:                        # noqa: BLE001
        say("!! the test recordings could not be made: %s" % exc)
        return vm.finish(4)
    ONSET.update({name: onset(samples) for name, samples in clips.items()})
    port = int(C.BASE_URL.rsplit(":", 1)[1])
    if vm.stop_server(port):
        time.sleep(2.0)
    state = vm.ensure_ready(C.BASE_URL, C.USERNAME, C.PASSWORD)
    if not state.get("ok"):
        say("!! ENVIRONMENT NOT READY: %s" % state.get("reason"))
        return vm.finish(4)
    with sync_playwright() as pw:
        run_all(pw, clips)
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
