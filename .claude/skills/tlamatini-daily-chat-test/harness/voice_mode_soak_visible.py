# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode day 3 - VISIBLE echo soak and interruptions.

A HEADED Chrome drives the real chat. The page's microphone is the room's REAL
microphone (opened with the page's own settings, so Chrome's echo cancellation works
as it does for a person) MIXED with a test microphone the harness speaks into with a
Windows voice. Her voice really comes out of the speakers; every word of "the user" is
played at a known moment, so anything the test did not say is counted. Checked, with
full-desktop Shoter photos:

  S  the echo soak: for 10 minutes she keeps telling stories out loud, and nothing that
     comes back from the speakers pauses her, interrupts her or becomes a turn
  I  30 times talking over her, at different moments of her answers: half only "okay"
     (she must go on where she paused), half a real interruption (she must stop, keep
     only what she said, and answer the new question). Every pause is timed, and it is
     marked when it fell inside the chat's after-answer work (the context gauge)

Run (never against :8000, the installed Tlamatini; keep the room quiet during S):
    set TLAMATINI_BASE_URL=http://127.0.0.1:8001
    python voice_mode_soak_visible.py [--minutes 10] [--interruptions 30] [--no-room] [--profile V1]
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


def _number(flag, default):
    args = sys.argv[1:]
    if flag in args and args.index(flag) + 1 < len(args):
        try:
            return float(args[args.index(flag) + 1])
        except ValueError:
            pass
    return default


C = vm.C
say, check, shot = vm.say, vm.check, vm.shot
MINUTES = _number("--minutes", 10.0)
COUNT = int(_number("--interruptions", 30))
ROOM = "--no-room" not in sys.argv[1:]
vm.TAG = vm.EDITION + "_soak" + ("_" + (re.sub(r"[^A-Z0-9]", "", vm.PROFILE) or "UNKNOWN")
                                 if vm.PROFILE else "")       # its own photos, logs and summary
vm.RUN_LOG = os.path.join(vm.WORK, "run_%s_%s.log" % (vm.TAG, vm.STAMP))
vm.LATEST_LOG = os.path.join(vm.WORK, "latest_%s.log" % vm.TAG)
RUN = 7
ONSET = {}           # recording -> seconds before its first word
CAUSED = []          # the seconds at which the test began to speak
DELAYS = (0.6, 1.1, 1.6)     # how far into her voice the early interruptions come
LATE_RETRIES = 2             # the words came after a short answer had ended: try again
LINES = {
    "en": {"questions": ("Tell me a long story about a clever fox, in about eight sentences.",
                         "Tell me a long story about a brave little owl, in about eight sentences.",
                         "Tell me a long story about a lost robot, in about eight sentences.",
                         "Tell me a long story about a curious cat, in about eight sentences."),
           "okays": ("Okay.", "Yeah.", "Right.", "Sure.", "Alright."),     # each under 0.8 s
           "cuts": (("Wait, stop. Tell me a long story about wolves instead.", ("wolves", "wolf", "story")),
                    ("Hold on. Tell me a long story about a dragon instead.", ("dragon", "story")),
                    ("Stop, please. Tell me a long story about the sea instead.", ("sea", "ocean", "story")),
                    ("Wait. Tell me a long story about a mountain instead.", ("mountain", "story"))),
           "mark": "[interrupted by the user]"},
    "es": {"questions": ("Cuéntame una historia larga sobre un zorro astuto, en unas ocho oraciones.",
                         "Cuéntame una historia larga sobre un búho valiente, en unas ocho oraciones.",
                         "Cuéntame una historia larga sobre un robot perdido, en unas ocho oraciones.",
                         "Cuéntame una historia larga sobre un gato curioso, en unas ocho oraciones."),
           "okays": ("Claro.", "Sí.", "Ajá.", "Ok.", "Ándale."),      # each under 0.8 s
           "cuts": (("Espera, para. Mejor cuéntame una historia larga sobre los lobos.", ("lobos", "lobo", "historia")),
                    ("Un momento. Mejor cuéntame una historia larga sobre un dragón.", ("dragon", "historia")),
                    ("Para, por favor. Mejor cuéntame una historia larga sobre el mar.", ("mar", "historia")),
                    ("Espera. Mejor cuéntame una historia larga sobre una montaña.", ("montana", "historia"))),
           "mark": "[interrumpida por la persona]"},
}[vm.EDITION]
TEXTS = {}           # clip name -> what it says
for _i, _q in enumerate(LINES["questions"]):
    TEXTS["q%d" % _i] = _q
for _i, _o in enumerate(LINES["okays"]):
    TEXTS["ok%d" % _i] = _o
for _i, (_c, _w) in enumerate(LINES["cuts"]):
    TEXTS["cut%d" % _i] = _c

# The microphone: the room's real one, mixed with a test microphone the harness speaks into.
MIC = r"""
(function () {
  var mic = window.__tlmMic = { ctx: null, dest: null, played: [], room: '', roomError: '' };
  var media = navigator.mediaDevices;
  if (!media) return;
  var original = media.getUserMedia ? media.getUserMedia.bind(media) : null;
  var useRoom = __ROOM__;
  media.getUserMedia = function (constraints) {
    if (!constraints || !constraints.audio) {
      return Promise.reject(new DOMException('only the microphone is part of this test', 'NotAllowedError'));
    }
    try {
      if (!mic.ctx) mic.ctx = new AudioContext();
      if (mic.ctx.state === 'suspended') mic.ctx.resume();
      mic.dest = mic.ctx.createMediaStreamDestination();
    } catch (e) { return Promise.reject(e); }
    if (!useRoom || !original) return Promise.resolve(mic.dest.stream);
    // The room: the real microphone with the page's own settings (its echo cancellation).
    return original(constraints).then(function (stream) {
      var track = stream.getAudioTracks()[0];
      mic.room = track ? (track.label || 'a microphone') : '';
      mic.ctx.createMediaStreamSource(stream).connect(mic.dest);
      return mic.dest.stream;
    }, function (error) {
      mic.roomError = String((error && (error.name || error.message)) || error);
      return mic.dest.stream;
    });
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
""".replace("__ROOM__", "true" if ROOM else "false")

ROOM_JS = "() => { const m = window.__tlmMic || {}; return { room: m.room || '', error: m.roomError || '' }; }"


# ------------------------------------------------------------------- helpers
class LogWatch:
    """Reads the server log as it grows; notes when the chat's after-answer work ends."""
    MARKER = re.compile(r"\[CONTEXT-REAL\] \[(?:next message|siguiente mensaje)")

    def __init__(self):
        self.pos = os.path.getsize(vm.SERVER_LOG) if os.path.exists(vm.SERVER_LOG) else 0
        self.settled = []        # seconds at which an after-answer work was seen to end

    def poll(self):
        try:
            size = os.path.getsize(vm.SERVER_LOG)
            if size < self.pos:
                self.pos = 0
            if size == self.pos:
                return
            with open(vm.SERVER_LOG, "rb") as fh:
                fh.seek(self.pos)
                chunk = fh.read(size - self.pos)
            self.pos = size
            found = len(self.MARKER.findall(chunk.decode("utf-8", "replace")))
            self.settled.extend([time.time()] * found)
        except OSError:
            pass


LOG = None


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
    say("   the user says %r" % TEXTS[name])
    at = began / 1000.0 + ONSET[name]
    CAUSED.append(at)
    return at


def find(mark, kind, test=None):
    for t, r, data in vm.EVENTS[mark:]:
        if r == RUN and data.get("event") == kind and (test is None or test(data)):
            return dict(data, _t=t)
    return None


def state(page):
    return page.evaluate(vm.STATE_JS)


def state_in(page, wanted):
    now = state(page)
    return now if now in wanted else None


def wait_until(page, probe, timeout, what=""):
    start = last = time.time()
    while time.time() - start < timeout:
        LOG.poll()
        value = probe()
        if value:
            return value
        if what and time.time() - last > 10:
            say("   ... %s (state %s, %d s)" % (what, state(page) or "?", int(time.time() - start)))
            last = time.time()
        page.wait_for_timeout(50)
    return None


def has_any(text, wanted):
    return any(vm.has_words(text, (w,)) for w in wanted)


def percentile(values, share):
    ordered = sorted(values)
    return ordered[max(0, math.ceil(share * len(ordered)) - 1)] if ordered else 0.0


def launch(pw):
    args = ["--start-maximized", "--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required"]
    say("   the user speaks through a test microphone%s"
        % (" mixed with the room's real microphone" if ROOM else " only (--no-room)"))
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
    # A soak starts from an empty chat history (2026-12-04): the last run's cut-off stories
    # made the model answer in two sentences, and her voice then filled only half the soak.
    try:
        page.click(C.SEL["clean_history"])
        page.locator(".ui-dialog-buttonpane button:has-text('Continu')").last.click(timeout=8000)
    except Exception as exc:                        # noqa: BLE001
        return page, "the chat history could not be cleared: %s" % str(exc)[:160]
    say("   the chat history was cleared, so the last run's answers do not shape this one")
    page.wait_for_timeout(2000)
    if not vm.wait_idle(page, 240):
        return page, "the chat never became ready after its history was cleared"
    try:
        page.wait_for_selector(vm.TALK + ":not([disabled])", timeout=120000)
    except Exception:                               # noqa: BLE001
        return page, "the Talk button never became available (is this the Voice Mode build?)"
    return page, ""


def current_answer():
    """(turn, the second her voice began, the index of its answer_start) of her latest answer."""
    for i in range(len(vm.EVENTS) - 1, -1, -1):
        t, r, data = vm.EVENTS[i]
        if r == RUN and data.get("event") == "answer_start":
            turn = data.get("turn_id")
            for t2, r2, d2 in vm.EVENTS[i:]:
                if r2 == RUN and d2.get("event") == "speech":
                    return turn, t2, i
            return turn, None, i
    return None, None, None


def during_work(turn, at):
    """Was the chat's after-answer work (the context gauge) still running at this second?"""
    done = None
    for t, r, data in vm.EVENTS:
        if r == RUN and data.get("event") == "answer_done" and data.get("turn_id") == turn:
            done = t
    if done is None or at < done:
        return False
    settled = next((s for s in LOG.settled if s >= done), None)
    return settled is None or at < settled


def ensure_speaking(page, clips, asked):
    """She is telling a story; if she is listening, ask for one. Returns (turn, voice began)."""
    for _ in range(3):
        now = state(page)
        if now == "off":
            return None, None
        if now == "listening":
            play(page, "q%d" % (asked[0] % len(LINES["questions"])), clips)
            asked[0] += 1
        if wait_until(page, lambda: state_in(page, ("speaking", "off")), 150, "waiting for her to speak") != "speaking":
            continue
        if wait_until(page, lambda: current_answer()[1], 30, "waiting for her voice"):
            turn, began, _ = current_answer()
            return turn, began
    return None, None


# ----------------------------------------------------------------- the soak
def soak(page, clips, minutes):
    say("-" * 78)
    say("S - the echo soak: %.0f minutes of her voice through the speakers%s"
        % (minutes, ", the room's microphone open" if ROOM else ""))
    say("   please keep the room quiet: every sound the Ear notices is counted")
    mark = len(vm.EVENTS)
    caused_from = len(CAUSED)
    start = time.time()
    end = start + minutes * 60
    speaking_s, last, asked, halfway, off = 0.0, start, 0, False, ""
    next_note = start + 60
    shot(page, "S0_soak_begins")
    while time.time() < end:
        LOG.poll()
        now = state(page)
        tick = time.time()
        if now == "speaking":
            speaking_s += tick - last
        last = tick
        if now == "off":
            off = (page.evaluate(vm.STAGE_JS) or {}).get("label") or "no message"
            break
        if now == "listening":
            play(page, "q%d" % (asked % len(LINES["questions"])), clips)
            asked += 1
            # Until the Ear hears it, she is still "listening": never ask twice at once.
            wait_until(page, lambda: state_in(page, ("hearing", "thinking", "speaking", "off")), 12)
            last = time.time()
            continue
        if not halfway and tick - start > minutes * 30:
            shot(page, "S1_soak_halfway")
            halfway = True
        if tick >= next_note:
            say("   ... %d of %.0f minutes: she has spoken %.0f s, %d question(s) asked"
                % (round((tick - start) / 60), minutes, speaking_s, asked))
            next_note += 60
        page.wait_for_timeout(250)
    lasted = time.time() - start
    shot(page, "S2_soak_ends")
    events = [(t, d) for t, r, d in vm.EVENTS[mark:] if r == RUN]
    caused = list(CAUSED[caused_from:])
    pauses = [d for t, d in events if d.get("event") == "barge"]
    finals = [(t, d) for t, d in events if d.get("event") == "final"]
    unmatched, false_turns = list(caused), []
    for t, d in finals:
        match = next((c for c in unmatched if c - 1.0 <= t <= c + 45.0), None)
        if match is None:
            false_turns.append(d.get("text", ""))
        else:
            unmatched.remove(match)
    starts = [t for t, d in events if d.get("event") == "speech_start"]
    noticed = [t for t in starts if not any(c - 1.0 <= t <= c + 10.0 for c in caused)]
    answers = sum(1 for t, d in events if d.get("event") == "answer_start")
    check("S1 Voice Mode stayed on for the whole soak", not off and lasted >= minutes * 60 - 5,
          "%.1f minutes%s" % (lasted / 60, ("; it turned off: " + off) if off else ""))
    check("S2 she kept talking through the speakers", speaking_s >= lasted * 0.5,
          "she spoke %.0f s of %.0f s, %d answers to %d questions" % (speaking_s, lasted, answers, asked))
    check("S3 nothing that came back from the speakers paused her", not pauses,
          "%d pause(s): %s" % (len(pauses), json.dumps(pauses[:3])[:200]) if pauses else "0 pauses")
    check("S4 nothing that came back from the speakers became a turn", not false_turns,
          "%d: %s" % (len(false_turns), "; ".join(false_turns[:3])) if false_turns else "every turn was the test's question")
    say("   (information) the Ear noticed %d sound(s) the test did not make" % len(noticed))
    return {"minutes": round(lasted / 60, 2), "spoken_s": round(speaking_s, 1), "answers": answers,
            "questions": asked, "pauses": len(pauses), "false_turns": false_turns, "noticed": len(noticed)}


# -------------------------------------------------------- the interruptions
def make_plan(count):
    """[(kind, seconds into her voice)]: early interruptions on their own, and stories
    that hear one or two "okay" first and are cut later."""
    plan, okays, cuts, story = [], 0, 0, 0
    want_cuts = count // 2
    want_okays = count - want_cuts
    while okays + cuts < count:
        shift = DELAYS[story % len(DELAYS)]
        if story % 2 == 1 and okays < want_okays:
            for when in (shift, shift + 3.0):
                if okays < want_okays:
                    plan.append(("okay", when))
                    okays += 1
            if cuts < want_cuts:
                plan.append(("cut", shift + 6.0))
                cuts += 1
        elif cuts < want_cuts:
            plan.append(("cut", shift))
            cuts += 1
        elif okays < want_okays:
            plan.append(("okay", shift))
            okays += 1
        story += 1
    return plan


def interruptions(page, clips, count):
    say("-" * 78)
    say("I - %d times talking over her: half only %r, half a real interruption" % (count, LINES["okays"][0]))
    results, asked, n_ok, n_cut, late = [], [0], 0, 0, 0
    for i, (kind, delay) in enumerate(make_plan(count)):
        for _attempt in range(1 + LATE_RETRIES):
            turn, began = ensure_speaking(page, clips, asked)
            if turn is None:
                break
            wait_until(page, lambda: time.time() >= began + delay or state(page) != "speaking", delay + 60)
            if state(page) != "speaking":             # her story ended first: a new one
                turn, began = ensure_speaking(page, clips, asked)
                if turn is None:
                    break
                wait_until(page, lambda: time.time() >= began + delay or state(page) != "speaking", delay + 60)
            mark = len(vm.EVENTS)
            if kind == "okay":
                name = "ok%d" % (n_ok % len(LINES["okays"]))
                n_ok += 1
            else:
                name = "cut%d" % (n_cut % len(LINES["cuts"]))
                n_cut += 1
            first_word = play(page, name, clips)
            into = first_word - began
            work = during_work(turn, first_word)
            wait_until(page, lambda: find(mark, "barge", lambda d: d.get("phase") == "pause")
                       or find(mark, "speech_start"), 15)
            paused = find(mark, "barge", lambda d: d.get("phase") == "pause")
            if paused or not find(mark, "speech_start"):
                break
            # Measured 2026-12-02: a short answer had already ended, so the Ear heard an
            # ordinary turn, not the user talking over her. That is no test of it: again.
            late += 1
            say("   I%02d %s came after her short answer had ended - not talking over her; trying again"
                % (i + 1, kind))
            if kind == "cut":                         # the words became her next question
                wait_until(page, lambda: state(page) == "speaking", 60)
        if turn is None:
            results.append({"n": i + 1, "kind": kind, "ok": False, "latency": None, "into": None, "work": False,
                            "detail": "she was not speaking (state %s)" % state(page)})
            say("   I%02d %s: she was not speaking" % (i + 1, kind))
            continue
        latency = (paused["_t"] + 0.030 - first_word) if paused else None
        if kind == "okay":
            resumed = wait_until(page, lambda: find(mark, "barge", lambda d: d.get("phase") == "resume"), 15)
            cut = find(mark, "interrupt")
            ok = bool(paused and resumed and not cut)
            detail = ("she went on (%s)" % resumed.get("reason") if ok else
                      "she was interrupted: %s" % json.dumps(cut)[:120] if cut else
                      "no pause" if not paused else "no resume")
            page.wait_for_timeout(600)
        else:
            words = LINES["cuts"][(n_cut - 1) % len(LINES["cuts"])][1]
            stop = wait_until(page, lambda: find(mark, "interrupt"), 20)
            new = (stop or {}).get("new_turn_id")
            final = wait_until(page, lambda: find(mark, "final", lambda d: d.get("turn_id") == new), 60) if new else None
            kept = wait_until(page, lambda: find(mark, "truncated"), 60)
            answer = wait_until(page, lambda: find(mark, "answer_start", lambda d: d.get("turn_id") == new), 90) if new else None
            heard = (final or {}).get("text", "")
            kept_text = (kept or {}).get("text", "")
            ok = bool(paused and stop and new == (turn or 0) + 1 and final and has_any(heard, words)
                      and kept_text.endswith(LINES["mark"]) and answer)
            detail = ("stopped; kept '...%s'; heard %r; she answers" % (kept_text[-60:], heard[:70]) if ok else
                      "no pause" if not paused else "she did not stop" if not stop else
                      "heard %r" % heard[:80] if not (final and has_any(heard, words)) else
                      "kept %r" % kept_text[-80:] if not kept_text.endswith(LINES["mark"]) else "no new answer")
        results.append({"n": i + 1, "kind": kind, "said": TEXTS[name], "into": round(into, 2), "work": work,
                        "latency": None if latency is None else round(latency, 3), "ok": ok, "detail": detail})
        say("   I%02d %-4s at %4.1f s into her voice%s: %s - %s" % (
            i + 1, kind, into, " (during the after-answer work)" if work else "",
            "paused in %.0f ms" % (latency * 1000) if latency is not None else "NO PAUSE", detail))
        if i in (0, 1):
            shot(page, "I%02d_%s" % (i + 1, kind))
    shot(page, "I99_after_the_interruptions")
    okays = [r for r in results if r["kind"] == "okay"]
    cuts = [r for r in results if r["kind"] == "cut"]
    timed = [r["latency"] for r in results if r["latency"] is not None]
    slow = [r for r in results if r["latency"] is not None and r["latency"] > 0.300]
    check("I1 every %r let her go on where she paused" % LINES["okays"][0], okays and all(r["ok"] for r in okays),
          "%d of %d%s" % (sum(1 for r in okays if r["ok"]), len(okays),
                          "".join("; I%02d %s" % (r["n"], r["detail"]) for r in okays if not r["ok"])[:200]))
    check("I2 every interruption stopped her, kept what she said and became her next question",
          cuts and all(r["ok"] for r in cuts),
          "%d of %d%s" % (sum(1 for r in cuts if r["ok"]), len(cuts),
                          "".join("; I%02d %s" % (r["n"], r["detail"]) for r in cuts if not r["ok"])[:200]))
    check("I3 talking over her pauses her voice within 300 ms (median)",
          bool(timed) and percentile(timed, 0.5) <= 0.300,
          "median %.0f ms, p90 %.0f ms, worst %.0f ms; %d over 300 ms (%d during the after-answer work)"
          % (percentile(timed, 0.5) * 1000, percentile(timed, 0.9) * 1000, max(timed) * 1000, len(slow),
             sum(1 for r in slow if r["work"])) if timed else "no pause was timed")
    if late:
        say("   (information) %d time(s) the test's words came after a short answer had ended; tried again"
            % late)
    return results


def main():
    global LOG
    say("=" * 78)
    say("VOICE MODE DAY 3 - ECHO SOAK AND INTERRUPTIONS - VISIBLE E2E (%s)   Angela Lopez Mendoza"
        % (vm.EDITION.upper() + (", %s modest machine" % vm.PROFILE if vm.PROFILE else "")))
    say("target %s   server log %s" % (C.BASE_URL, vm.SERVER_LOG))
    say("=" * 78)
    if ":8000" in C.BASE_URL:
        say("!! refusing to run against :8000 - that is the INSTALLED Tlamatini, not this code")
        return vm.finish(4)
    if vm.PROFILE and vm.PROFILE not in vm.PROFILES:
        say("!! unknown --profile %s (known: %s)" % (vm.PROFILE, ", ".join(sorted(vm.PROFILES))))
        return vm.finish(4)
    others = tuple(("%s_soak_%s_" % (vm.EDITION, name)).lower() for name in vm.PROFILES)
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
        made = vm.synthesize(voice["Name"], [("soak_" + name, text) for name, text in TEXTS.items()])
        clips = {name: made["soak_" + name] for name in TEXTS}
    except Exception as exc:                        # noqa: BLE001
        say("!! the test recordings could not be made: %s" % exc)
        return vm.finish(4)
    ONSET.update({name: onset(samples) for name, samples in clips.items()})
    port = int(C.BASE_URL.rsplit(":", 1)[1])
    if vm.stop_server(port):
        time.sleep(2.0)
    ready = vm.ensure_ready(C.BASE_URL, C.USERNAME, C.PASSWORD)
    if not ready.get("ok"):
        say("!! ENVIRONMENT NOT READY: %s" % ready.get("reason"))
        return vm.finish(4)
    LOG = LogWatch()
    report = {"edition": vm.EDITION, "profile": vm.PROFILE, "room": ROOM}
    with sync_playwright() as pw:
        browser = launch(pw)
        try:
            page, problem = open_chat(browser)
            if problem:
                shot(page, "S0_chat_not_ready")
                raise vm.EnvironmentNotReady(problem)
            mark = len(vm.EVENTS)
            started = time.time()
            page.click(vm.TALK)
            now = vm.wait_state(page, ("listening",), 240, "waiting for her to listen", vm.ended_early(started))
            ear = (find(mark, "ready") or {}).get("ear") or {}
            check("S0 Voice Mode listens (the room's microphone and the test's)", now == "listening",
                  "listening %.1f s after the click; ear %s" % (time.time() - started, json.dumps(ear)[:160]))
            if vm.PROFILE:
                vm.check_machine(find(mark, "ready"))
            room = page.evaluate(ROOM_JS) or {}
            if ROOM:
                check("S0 the room's real microphone is open", bool(room.get("room")),
                      room.get("room") or ("it could not open: %s" % (room.get("error") or "no reason")))
            if now != "listening":
                shot(page, "S0_not_listening")
                return vm.finish(1)
            wait_until(page, lambda: state(page) == "listening" and current_answer()[0] is not None, 30)
            page.wait_for_timeout(1500)              # after her greeting
            if MINUTES > 0:
                report["soak"] = soak(page, clips, MINUTES)
            if COUNT > 0:
                report["interruptions"] = interruptions(page, clips, COUNT)
            vm.collect_frames(page, RUN)
            frames = vm.FRAMES.get(RUN) or []
            if frames:
                say("   (information) %d frames while she was live: median %.1f ms, p95 %.1f ms, worst %.0f ms"
                    % (len(frames), percentile(frames, 0.5), percentile(frames, 0.95), max(frames)))
            page.keyboard.press("Escape")
            vm.wait_state(page, ("off",), 15)
        finally:
            browser.close()
    report["settled_seen"] = len(LOG.settled)
    out = os.path.join(vm.WORK, "soak_%s_%s.json" % (vm.TAG, vm.STAMP))
    try:
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=2)
        say("details: %s" % out)
    except OSError as exc:
        say("   (the details could not be written: %s)" % exc)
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
