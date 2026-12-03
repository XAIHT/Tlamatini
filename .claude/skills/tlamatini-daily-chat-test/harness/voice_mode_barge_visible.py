# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode day 2 - VISIBLE E2E: talking over her (barge-in).

A HEADED Chrome drives the real chat. The user is played by a Windows voice through a
test microphone that the page opens like a real one (getUserMedia), so each recording
plays at the right moment: the question while she listens, then "okay" and "wait,
stop" while she speaks in her own voice. Checked, with full-desktop Shoter photos:

  B1 Voice Mode listens; the Ear ends a turn with Smart Turn
  B2 she hears the question, and Smart Turn judged its end (server log)
  B3 she answers in her own voice and the Ear watches for you
  B4 her lips follow the loudness of her real voice
  B5 "okay" pauses her voice and she goes on where she paused
  B6 "wait, stop..." pauses her within 300 ms, then interrupts her; it is your next turn
  B7 the chat keeps only what she said, marked interrupted - also after a reload
  B8 she answers your new question

Run (never against :8000, the installed Tlamatini):
    set TLAMATINI_BASE_URL=http://127.0.0.1:8001
    python voice_mode_barge_visible.py
    python voice_mode_barge_visible.py --profile V1     (the modest computer, as voice_mode_visible.py)
Exit codes as voice_mode_visible.py: 0 all passed, 1 failures, 4 environment not ready.
"""
from __future__ import annotations

import base64
import json
import math
import os
import re
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import voice_mode_visible as vm                  # noqa: E402

from playwright.sync_api import sync_playwright  # noqa: E402

C = vm.C
say, check, shot = vm.say, vm.check, vm.shot
vm.TAG = vm.EDITION + "_barge" + ("_" + (re.sub(r"[^A-Z0-9]", "", vm.PROFILE) or "UNKNOWN")
                                  if vm.PROFILE else "")      # its own photos, logs and summary
vm.RUN_LOG = os.path.join(vm.WORK, "run_%s_%s.log" % (vm.TAG, vm.STAMP))
vm.LATEST_LOG = os.path.join(vm.WORK, "latest_%s.log" % vm.TAG)
RUN = 5
ONSET = {}           # recording -> seconds before its first word
LINES = {
    "en": {"question": "Tell me a long story about a clever fox, in about eight sentences.",
           "question_words": ("story", "clever"),       # "fox" was once heard as "box" (V1, 2026-12-02)
           "okay": "Okay.",
           "interrupt": "Wait, stop. Tell me about wolves instead.",
           "first_word": "wait",
           "interrupt_words": ("wolves",),
           "answer_words": ("wolf", "wolves"),
           "mark": "[interrupted by the user]"},
    "es": {"question": "Cuéntame una historia larga sobre un zorro astuto, en unas ocho oraciones.",
           "question_words": ("historia", "astuto"),     # "zorro" sounds like "sorro" in Mexico
           "okay": "Claro.",
           "interrupt": "Espera, para. Mejor háblame de los lobos.",
           "first_word": "espera",
           "interrupt_words": ("lobos",),
           "answer_words": ("lobo", "lobos"),
           "mark": "[interrumpida por la persona]"},
}[vm.EDITION]

# The test microphone: getUserMedia gives the page a stream the harness speaks into.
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

LIPS_JS = "() => { const p = window.TlamatiniPresence; return p && p.stats ? p.stats() : {}; }"

CARD_JS = r"""(id) => {
  const c = document.querySelector('#chat-log .message[data-message-id="' + id + '"]');
  if (!c) return {};
  const body = c.querySelector('.automated-message');
  const badge = c.querySelector('.voice-mode-cut');
  return { text: body ? (body.innerText || '').trim() : '', badge: badge ? (badge.textContent || '').trim() : '' };
}"""


# ------------------------------------------------------------------- helpers
def launch(pw):
    args = ["--start-maximized", "--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required"]
    say("   the user speaks through the page's test microphone (Windows voice recordings)")
    try:
        return pw.chromium.launch(headless=False, channel="chrome", args=args)
    except Exception as exc:                        # noqa: BLE001
        say("real Chrome unavailable (%s) - bundled Chromium, STILL HEADED" % str(exc)[:120])
        return pw.chromium.launch(headless=False, args=args)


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
    # One-shot (the conversation lane): Multi-Turn and the rest off.
    for key in ("t_multi_turn", "t_acpx", "t_ask_execs", "t_internet", "t_exec_report"):
        selector = C.SEL[key]
        if page.locator(selector).count() and page.is_checked(selector) and page.is_enabled(selector):
            page.click(selector, force=True)
            page.wait_for_timeout(300)
    try:
        page.wait_for_selector(vm.TALK + ":not([disabled])", timeout=120000)
    except Exception:                               # noqa: BLE001
        return page, "the Talk button never became available (is this the Voice Mode build?)"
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
    return " ".join(str(d.get("text", "")) for _, r, d in vm.EVENTS[mark:]
                    if r == RUN and d.get("event") == "sentence" and d.get("turn_id") == turn)


# ------------------------------------------------------------------- the run
def run_barge(pw, clips):
    say("-" * 78)
    say("RUN B - talking over her: %r lets her go on, %r interrupts her" % (LINES["okay"], LINES["interrupt"]))
    browser = launch(pw)
    try:
        page, problem = open_chat(browser)
        if problem:
            shot(page, "B0_chat_not_ready")
            raise vm.EnvironmentNotReady(problem)
        start_index = len(vm.cards(page))
        offset = vm.log_size()
        mark = len(vm.EVENTS)
        # B1 ---------------------------------------------------------------
        started = time.time()
        page.click(vm.TALK)
        state = vm.wait_state(page, ("listening",), 240, "waiting for her to listen", vm.ended_early(started))
        ear = (find(mark, "ready") or {}).get("ear") or {}
        check("B1 Voice Mode listens through the test microphone", state == "listening",
              "listening %.1f s after the click" % (time.time() - started))
        check("B1 the Ear ends a turn with Smart Turn", ear.get("turn") == "smart-turn+words", json.dumps(ear)[:220])
        if vm.PROFILE:
            vm.check_machine(find(mark, "ready"))
        if state != "listening":
            shot(page, "B1_not_listening")
            return
        # B2 ---------------------------------------------------------------
        play(page, "question", clips)
        final = vm.wait_event(page, mark, RUN, "final", 60, "waiting for her to write the question down")
        text = (final or {}).get("text", "")
        check("B2 she hears the question", bool(final) and vm.has_words(text, LINES["question_words"]),
              text or vm.dropped_reason(mark, RUN))
        if not final:
            shot(page, "B2_question_not_heard")
            return
        turn = final["turn_id"]
        judged = re.search(r"turn %d: Smart Turn ([0-9.]+) in (\d+) ?ms -> ([^\r\n]+)" % turn,
                           vm.server_log_from(offset))
        check("B2 Smart Turn judged the end of the question", bool(judged),
              judged.group(0) if judged else "no Smart Turn line for turn %d in the server log" % turn)
        # B3 ---------------------------------------------------------------
        state = vm.wait_state(page, ("speaking",), 300, "waiting for her answer", vm.chat_refused(start_index))
        watching = wait_for(page, lambda: (stats(page).get("watches") or 0) >= 1
                            and (stats(page).get("neuralSentences") or 0) >= 1, 120, "waiting for her own voice")
        st = stats(page)
        check("B3 she answers in her own voice and the Ear watches for you", state == "speaking" and bool(watching),
              "engine %s, %s sentence(s) in her voice, watching %s time(s)"
              % (st.get("engine") or "-", st.get("neuralSentences"), st.get("watches")))
        if not watching:
            shot(page, "B3_no_own_voice")
            return
        page.wait_for_timeout(1500)                 # well into her first sentence
        shot(page, "B3_she_speaks_the_ear_watches")
        # B4 ---------------------------------------------------------------
        looks = []
        for _ in range(30):
            looks.append(page.evaluate(LIPS_JS) or {})
            page.wait_for_timeout(50)
        voiced = [s for s in looks if s.get("driver") == "voice"]
        widest = max((float(s.get("mouth") or 0) for s in voiced), default=0.0)
        st = stats(page)
        check("B4 her lips follow the loudness of her real voice",
              bool(voiced) and widest > 0.05 and (st.get("lipFrames") or 0) > 10 and (st.get("lipMax") or 0) > 0.2,
              "%d of %d looks driven by her voice, mouth open up to %.2f; %s loudness frames, loudest %.2f"
              % (len(voiced), len(looks), widest, st.get("lipFrames"), float(st.get("lipMax") or 0)))
        # The chat's own work after an answer (the context gauge measuring the next message)
        # can hold the server for seconds (measured 2026-12-02); talk over her after it, so
        # what is measured is her, not that pause. How long it took is reported.
        began = (find(mark, "answer_start", lambda d: d.get("turn_id") == turn) or {}).get("_t") or time.time()
        settled = wait_for(page, lambda: re.search(r"\[CONTEXT-REAL\] \[(?:next message|siguiente mensaje)", vm.server_log_from(offset)),
                           30, "waiting for the chat's after-answer work")
        say("   (information) the chat's after-answer work %s %.1f s after her answer began"
            % ("finished" if settled else "was not seen in the server log by", time.time() - began))
        # B5 ---------------------------------------------------------------
        mark5 = len(vm.EVENTS)
        play(page, "okay", clips)
        paused = wait_for(page, lambda: find(mark5, "barge", lambda d: d.get("phase") == "pause"), 10,
                          "waiting for her voice to pause")
        resumed = wait_for(page, lambda: find(mark5, "barge", lambda d: d.get("phase") == "resume"), 15,
                           "waiting for her to go on")
        cut = find(mark5, "interrupt")
        check("B5 %r pauses her voice" % LINES["okay"], bool(paused), "" if paused else "her voice never paused")
        check("B5 ... and she goes on where she paused", bool(resumed) and not cut,
              (resumed or {}).get("reason") or ("she was interrupted: %s" % json.dumps(cut) if cut else "no resume"))
        page.wait_for_timeout(2500)
        st = stats(page)
        check("B5 she is still saying her answer", page.evaluate(vm.STATE_JS) == "speaking"
              and (st.get("interruptions") or 0) == 0, "state %s, interruptions %s"
              % (page.evaluate(vm.STATE_JS), st.get("interruptions")))
        shot(page, "B5_she_goes_on_after_okay")
        # B6 ---------------------------------------------------------------
        mark6 = len(vm.EVENTS)
        first_word = play(page, "interrupt", clips)
        paused = wait_for(page, lambda: find(mark6, "barge", lambda d: d.get("phase") == "pause"), 10,
                          "waiting for her voice to pause")
        interrupt = wait_for(page, lambda: find(mark6, "interrupt"), 20, "waiting for her to stop")
        latency = paused["_t"] + 0.030 - first_word if paused else None     # + the page's 30 ms fade
        check("B6 talking over her pauses her voice within 300 ms", latency is not None and latency <= 0.300,
              "%.0f ms from your first word until her voice faded out" % (latency * 1000)
              if latency is not None else "her voice never paused")
        check("B6 going on interrupts her: she stops and listens to you",
              bool(interrupt) and interrupt.get("new_turn_id") == turn + 1, json.dumps(interrupt or {})[:200])
        shot(page, "B6_interrupted_she_listens")
        final6 = vm.wait_event(page, mark6, RUN, "final", 60, "waiting for the words you said over her")
        text6 = (final6 or {}).get("text", "")
        check("B6 what you said over her is your next turn, from its first word",
              bool(final6) and final6.get("turn_id") == turn + 1 and has_any(text6, LINES["interrupt_words"])
              and vm.has_words(text6, (LINES["first_word"],)), text6 or vm.dropped_reason(mark6, RUN))
        # B7 ---------------------------------------------------------------
        truncated = vm.wait_event(page, mark6, RUN, "truncated", 60, "waiting for the chat to keep what she said")
        kept = (truncated or {}).get("text", "")
        check("B7 the chat keeps only what she said, marked interrupted",
              bool(truncated) and kept.endswith(LINES["mark"]) and len(kept) > len(LINES["mark"]), kept[-180:])
        card = page.evaluate(CARD_JS, str(truncated["message_id"])) if truncated else {}
        check("B7 her answer's card shows it, with the interrupted badge",
              str(card.get("text", "")).endswith(LINES["mark"]) and bool(card.get("badge")), json.dumps(card)[-220:])
        shot(page, "B7_her_card_marked_interrupted")
        # B8 ---------------------------------------------------------------
        vm.wait_state(page, ("speaking",), 300, "waiting for her new answer", vm.chat_refused(start_index))
        vm.wait_state(page, ("listening",), 240, "waiting for her to finish the new answer")
        said = her_sentences(mark6, turn + 1)
        check("B8 she answers your new question", has_any(said, LINES["answer_words"]), said[:220])
        shot(page, "B8_she_answered_the_new_question")
        # B7 again, after a reload ------------------------------------------
        page.keyboard.press("Escape")
        vm.wait_state(page, ("off",), 15)
        vm.reload_chat(page)
        saved = next((c for c in vm.cards(page) if truncated and c["id"] == str(truncated["message_id"])), None)
        check("B7 after a reload her saved answer is still the shortened one",
              bool(saved) and saved["text"].endswith(LINES["mark"]), (saved or {}).get("text", "")[-180:])
        shot(page, "B9_after_a_reload")
    finally:
        browser.close()


def main():
    say("=" * 78)
    say("VOICE MODE DAY 2 - TALKING OVER HER - VISIBLE E2E (%s)   Angela Lopez Mendoza"
        % (vm.EDITION.upper() + (", %s modest machine" % vm.PROFILE if vm.PROFILE else "")))
    say("target %s   server log %s" % (C.BASE_URL, vm.SERVER_LOG))
    say("=" * 78)
    if ":8000" in C.BASE_URL:
        say("!! refusing to run against :8000 - that is the INSTALLED Tlamatini, not this code")
        return vm.finish(4)
    if vm.PROFILE and vm.PROFILE not in vm.PROFILES:
        say("!! unknown --profile %s (known: %s)" % (vm.PROFILE, ", ".join(sorted(vm.PROFILES))))
        return vm.finish(4)
    others = tuple(("%s_barge_%s_" % (vm.EDITION, name)).lower() for name in vm.PROFILES)
    for old in os.listdir(vm.OUT):
        low = old.lower()
        if low.startswith(vm.TAG.lower() + "_") and low.endswith(".png") and (vm.PROFILE or not low.startswith(others)):
            try:
                os.remove(os.path.join(vm.OUT, old))
            except OSError:
                pass
    if vm.PROFILE:
        vm.apply_profile()          # before the server, the Ear and Chrome start: they inherit it
    try:
        voice, voices = vm.pick_voice()
        if not voice:
            say("!! no Windows voice for '%s' is installed (found: %s)"
                % (vm.VOICE_CULTURE, ", ".join("%s %s" % (v.get("Name"), v.get("Culture")) for v in voices) or "none"))
            return vm.finish(4)
        say("the user is played by the Windows voice %s (%s, %s)" % (voice["Name"], voice["Culture"], voice["Gender"]))
        made = vm.synthesize(voice["Name"], [("barge_" + name, LINES[name]) for name in ("question", "okay", "interrupt")])
        clips = {name: made["barge_" + name] for name in ("question", "okay", "interrupt")}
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
        run_barge(pw, clips)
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
