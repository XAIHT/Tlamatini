# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner - do not remove
r"""
VOICE MODE, PHASE 1 - VISIBLE END-TO-END SUITE (Angela Lopez Mendoza, 2026-11-29)
=================================================================================

Design section 14.2, checkpoints 1-4 and 9. HEADED real Chrome drives the real
chat page of the SOURCE server on :8001 (never the installed Tlamatini on :8000),
and Shoter photographs the WHOLE desktop at every checkpoint.

The microphone is a recording: Chrome's --use-file-for-fake-audio-capture plays a
WAV file into getUserMedia, so the real page, the real echo canceller, the real
WebSocket and the real Ear worker all run - only the person in the room is
replaced. The words are spoken here by a Windows voice (System.Speech), so
nothing is downloaded.

  Run 1 - a silent recording
    1  Talk sits between Mic and Send, with its tooltip and a keyboard focus ring
    2  a click opens the stage and the greeting appears in the captions; Esc
       ends the session. A second session measures a warm start, which sets
       the silence before the words in the next two recordings.
  Run 2 - a spoken question
    3  she hears it, shows the final words, reads the answer aloud and listens
       again; both turns are in the chat log, the question with the badge
    9  Esc ends the session; after a reload both turns are still there; Drop
       removes the spoken question, and it stays gone after another reload
  Run 3 - a question with a deliberate two-second pause in the middle
    4  she does not cut in: one turn holds the whole sentence

  --profile V1 - the same runs on the modest computer of design section 12.1
    The Ear is told it has 4 cores, 8 GB and no graphics card
    (TLAMATINI_VOICE_PROFILE), CUDA is hidden, and this script, the server,
    the Ear, Chrome and Shoter are all held to four logical processors.
    Extra checks: the Ear's own profile, the processors of every process, a
    frame time p95 of 50 ms or less in each run, and your words decoded once
    (the words check is the final, never a second decode). The time from the
    end of the recorded words to her voice is measured and reported, not
    judged: phase 1 speaks whole answers, and the 2.5-4 s target belongs to
    the streaming lane of phase 2.

  Phase 2, day 1 (2026-12-01): her answers come from the conversation lane,
  sentence by sentence, in her own voice (Kokoro on the graphics card here,
  Supertonic on a computer without one, the browser voice as the last
  resort). A sentence played with Web Audio counts like one the browser
  voice says, and runs 2 and 3 also check that the answer was streamed.

Exit codes: 0 all passed, 1 a check failed, 4 the environment could not be
established (a named reason, no traceback).
"""
from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
import time
import traceback
import unicodedata
import wave
from array import array

os.environ.setdefault("TLAMATINI_BASE_URL", "http://127.0.0.1:8001")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config as C                               # noqa: E402
from preflight import ensure_ready, stop_server  # noqa: E402
from shoter_shot import take_shot                # noqa: E402

from playwright.sync_api import sync_playwright  # noqa: E402

# ------------------------------------------------------------------ the edition
# The only lines that differ between the English and the Spanish copy.
EDITION = "en"
VOICE_CULTURE = "en"                       # the Windows voice that plays the user
QUESTION = "What is the capital of France?"
QUESTION_WORDS = ("capital", "france")
ANSWER_WORDS = ("paris",)
PAUSE_FIRST = "What is the"                # ends on an unfinished word ...
PAUSE_SECOND = "capital of Mexico?"        # ... and goes on two seconds later
PAUSE_WORDS = ("what", "capital", "mexico")
PAUSE_ANSWER_WORDS = ("mexico",)
GREETING_WORDS = ("listening",)
TITLE_WORDS = ("voice mode",)
BADGE_WORD = "spoken"
NOT_READY_WORDS = ("can't process your requests", "not ready yet")

# ----------------------------------------------------------------- the machine
# --profile V1 plays the modest computer of design section 12.1 (see the top).
PROFILES = {"V1": {"cores": 4, "ram_gb": 8, "gpu": False}}


def _profile_argument(argv):
    for index, arg in enumerate(argv):
        if arg.startswith("--profile="):
            return arg.split("=", 1)[1].strip().upper() or "?"
        if arg == "--profile":
            return argv[index + 1].strip().upper() if index + 1 < len(argv) else "?"
    return ""


PROFILE = _profile_argument(sys.argv[1:])
TAG = EDITION + ("_" + (re.sub(r"[^A-Z0-9]", "", PROFILE) or "UNKNOWN") if PROFILE else "")
CHOSEN_CPUS = []    # the logical processors the whole test is held to (--profile)
FRAMES = {}         # run -> frame times in ms while a session was live
TIMINGS = []        # from the end of the recorded words: written down, her voice begins
WORDS_END = {}      # recording -> the second at which its words end

# ------------------------------------------------------------------- the paths
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
STAMP = time.strftime("%Y%m%d_%H%M%S")
WORK = os.path.join(REPO, "Temp", "voice_mode_visible")
OUT = os.path.join(WORK, "photos")
FIX = os.path.join(WORK, "fixtures")
RUN_LOG = os.path.join(WORK, "run_%s_%s.log" % (TAG, STAMP))
LATEST_LOG = os.path.join(WORK, "latest_%s.log" % TAG)
SERVER_LOG = os.path.join(REPO, "Tlamatini", "tlamatini.log")
for _folder in (OUT, FIX):
    os.makedirs(_folder, exist_ok=True)
with open(LATEST_LOG, "w", encoding="utf-8"):
    pass

SR = 16000
PAUSE_SECONDS = 2.0
TALK = "#voice-mode-button"

RESULTS = []        # (name, ok, detail)
PHOTOS = []         # (name, path, page_focused, state)
EVENTS = []         # (time, run, data) - every text frame of /ws/voice-mode/


class EnvironmentNotReady(Exception):
    """The test cannot run here; the reason is named, never a traceback."""


def say(msg):
    line = time.strftime("%H:%M:%S ") + msg
    print(line, flush=True)
    for path in (RUN_LOG, LATEST_LOG):
        try:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), str(detail)[:400]))
    say(("[PASS] " if ok else "[FAIL] ") + name + (("   -> " + str(detail)[:240]) if detail else ""))
    return bool(ok)


# ------------------------------------------------------------------- the words
def words(text):
    text = unicodedata.normalize("NFKD", str(text or "").lower().replace("’", "'"))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9' ]+", " ", text).split()


def has_words(text, wanted):
    joined = " %s " % " ".join(words(text))
    return all((" %s " % " ".join(words(w))) in joined for w in wanted)


# ------------------------------------------------------- the recordings (WAV)
LIST_VOICES = (
    "Add-Type -AssemblyName System.Speech;"
    "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
    "$s.GetInstalledVoices() | Where-Object { $_.Enabled } | ForEach-Object { $_.VoiceInfo } |"
    " ForEach-Object { [pscustomobject]@{ Name = $_.Name; Culture = $_.Culture.Name; Gender = $_.Gender.ToString() } } |"
    " ConvertTo-Json -Compress"
)

SPEAK_PS1 = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$jobs = Get-Content -Raw -Encoding UTF8 -LiteralPath $args[0] | ConvertFrom-Json
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
foreach ($j in @($jobs)) {
  $s.SelectVoice($j.voice)
  $s.SetOutputToWaveFile($j.out, $fmt)
  $s.Speak($j.text)
  $s.SetOutputToNull()
  Write-Output ("spoken " + $j.out)
}
$s.Dispose()
"""


def powershell(args, timeout=300):
    res = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass"] + list(args),
                         capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    if res.returncode:
        raise RuntimeError("PowerShell failed (%s): %s" % (res.returncode, (res.stderr or res.stdout or "").strip()[:600]))
    return res.stdout or ""


def pick_voice():
    raw = powershell(["-Command", LIST_VOICES]).strip()
    voices = json.loads(raw) if raw else []
    if isinstance(voices, dict):
        voices = [voices]
    mine = [v for v in voices if str(v.get("Culture", "")).lower().startswith(VOICE_CULTURE)]
    female = [v for v in mine if v.get("Gender") == "Female"]
    return (female or mine or [None])[0], voices


def read_samples(path):
    with wave.open(path, "rb") as w:
        if w.getnchannels() != 1 or w.getsampwidth() != 2:
            raise RuntimeError("%s is not 16-bit mono" % path)
        rate = w.getframerate()
        samples = array("h", w.readframes(w.getnframes()))
    if sys.byteorder != "little":
        samples.byteswap()
    return rate, samples


def trim(samples, threshold_db=-45.0, frame=320, margin=3):
    """Cut the voice's own silence at both ends, keeping 60 ms around the words."""
    count = len(samples) // frame
    loud = []
    for i in range(count):
        chunk = samples[i * frame:(i + 1) * frame]
        rms = math.sqrt(sum(s * s for s in chunk) / frame) / 32768.0
        loud.append(20.0 * math.log10(max(rms, 1e-9)) > threshold_db)
    if True not in loud:
        raise RuntimeError("the synthesised speech is silent")
    first = max(0, loud.index(True) - margin)
    last = min(count, count - loud[::-1].index(True) + margin)
    return samples[first * frame:last * frame]


def silence(seconds):
    return array("h", bytes(2 * int(round(seconds * SR))))


def write_wav(path, parts):
    out = array("h")
    for part in parts:
        out.extend(part)
    if sys.byteorder != "little":
        out.byteswap()
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(out.tobytes())
    return len(out) / float(SR)


def synthesize(voice, items):
    """[(name, text)] -> {name: samples}: each spoken once, its edge silence trimmed."""
    jobs = [{"voice": voice, "text": text, "out": os.path.join(FIX, "raw_%s_%s.wav" % (EDITION, name))}
            for name, text in items]
    jobs_path = os.path.join(FIX, "speak_jobs_%s.json" % EDITION)
    script_path = os.path.join(FIX, "speak.ps1")
    with open(jobs_path, "w", encoding="utf-8") as fh:
        json.dump(jobs, fh)
    with open(script_path, "w", encoding="utf-8") as fh:
        fh.write(SPEAK_PS1)
    powershell(["-File", script_path, jobs_path])
    clips = {}
    for (name, text), job in zip(items, jobs):
        rate, samples = read_samples(job["out"])
        if rate != SR:
            raise RuntimeError("the Windows voice wrote %d Hz instead of %d Hz" % (rate, SR))
        clips[name] = trim(samples)
        say("   recorded %-13s %.2f s  %r" % (name, len(clips[name]) / float(SR), text))
    return clips


def build_recordings(clips, voice, lead):
    question = os.path.join(FIX, "question_%s.wav" % EDITION)
    pause = os.path.join(FIX, "pause_%s.wav" % EDITION)
    q_seconds = write_wav(question, [silence(lead), clips["question"], silence(90)])
    p_seconds = write_wav(pause, [silence(lead), clips["pause_first"], silence(PAUSE_SECONDS),
                                  clips["pause_second"], silence(90)])
    WORDS_END[question] = lead + len(clips["question"]) / float(SR)
    WORDS_END[pause] = (lead + len(clips["pause_first"]) / float(SR) + PAUSE_SECONDS
                        + len(clips["pause_second"]) / float(SR))
    manifest = {
        "edition": EDITION, "voice": voice, "sample_rate": SR, "lead_seconds": lead,
        "pause_seconds": PAUSE_SECONDS,
        "question": {"file": question, "text": QUESTION, "seconds": q_seconds},
        "pause": {"file": pause, "text": "%s ... %s" % (PAUSE_FIRST, PAUSE_SECOND), "seconds": p_seconds,
                  "first_ends_at": lead + len(clips["pause_first"]) / float(SR)},
    }
    with open(os.path.join(FIX, "manifest_%s.json" % EDITION), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    say("   the words start %.1f s after the microphone opens; the pause lasts %.1f s"
        % (lead, PAUSE_SECONDS))
    return question, pause


# ------------------------------------------------------------------- the page
OBSERVE = r"""
window.__vm = [];
window.__spoken = [];
window.__frames = [];
window.__mic = [];
(function () {
  function text(id) {
    var n = document.getElementById(id);
    return n ? (n.textContent || '').trim() : '';
  }
  function snap(tag) {
    try {
      var b = document.getElementById('voice-mode-button');
      window.__vm.push({ t: Date.now(), tag: tag, state: b ? (b.dataset.state || '') : '',
                         label: text('voice-stage-label'), caption: text('voice-stage-caption') });
    } catch (e) { /* observation only */ }
  }
  try {
    var synth = window.speechSynthesis;
    if (synth && typeof synth.speak === 'function') {
      var original = synth.speak.bind(synth);
      synth.speak = function (utterance) {
        try {
          var entry = { t: Date.now(), started: 0, text: String((utterance && utterance.text) || '') };
          window.__spoken.push(entry);
          if (utterance && typeof utterance.addEventListener === 'function') {
            utterance.addEventListener('start', function () { if (!entry.started) entry.started = Date.now(); });
          }
        } catch (e) { /* observation only */ }
        return original(utterance);
      };
    }
  } catch (e) { /* observation only */ }
  // Her own voice (phase 2) plays each sentence with Web Audio, not speechSynthesis.
  try {
    var Source = window.AudioBufferSourceNode;
    if (Source && Source.prototype && typeof Source.prototype.start === 'function') {
      var play = Source.prototype.start;
      Source.prototype.start = function () {
        try {
          window.__spoken.push({ t: Date.now(), started: Date.now(), neural: true,
                                 text: text('voice-stage-caption') });
        } catch (e) { /* observation only */ }
        return play.apply(this, arguments);
      };
    }
  } catch (e) { /* observation only */ }
  // When the microphone opened: Chrome's fake device starts the recording then.
  try {
    var media = navigator.mediaDevices;
    if (media && typeof media.getUserMedia === 'function') {
      var open = media.getUserMedia.bind(media);
      media.getUserMedia = function (constraints) {
        return open(constraints).then(function (stream) {
          try { window.__mic.push(Date.now()); } catch (e) { /* observation only */ }
          return stream;
        });
      };
    }
  } catch (e) { /* observation only */ }
  // Frame times while a session is live: how smooth the page stays (design 3.3).
  var last = 0;
  function frame(now) {
    try {
      var b = document.getElementById('voice-mode-button');
      var state = b ? (b.dataset.state || '') : '';
      if (last && state && state !== 'off' && !document.hidden) window.__frames.push(now - last);
    } catch (e) { /* observation only */ }
    last = now;
    window.requestAnimationFrame(frame);
  }
  window.requestAnimationFrame(frame);
  document.addEventListener('DOMContentLoaded', function () {
    var b = document.getElementById('voice-mode-button');
    var c = document.getElementById('voice-stage-caption');
    if (b) new MutationObserver(function () { snap('state'); }).observe(b, { attributes: true, attributeFilter: ['data-state'] });
    if (c) new MutationObserver(function () { snap('caption'); }).observe(c, { childList: true, characterData: true, subtree: true });
    snap('loaded');
  });
})();
"""

STATE_JS = "() => (window.TlmVoiceMode && window.TlmVoiceMode.state()) || ''"

STAGE_JS = r"""() => {
  const s = document.getElementById('voice-stage');
  const t = id => { const n = document.getElementById(id); return n ? (n.textContent || '').trim() : ''; };
  return { hidden: !s || s.hidden, state: s ? (s.dataset.state || '') : '',
           label: t('voice-stage-label'), caption: t('voice-stage-caption'), note: t('voice-stage-note') };
}"""

CARDS_JS = r"""() => Array.from(document.querySelectorAll('#chat-log .message')).map(e => {
  const badge = e.querySelector('.voice-mode-badge');
  return { id: e.dataset.messageId || '', bot: e.classList.contains('bot-message'),
           text: ((e.querySelector('.automated-message') || e.querySelector('.message-content') || e).innerText || '').trim(),
           badge: badge ? (badge.textContent || '').trim() : '' };
})"""

IDLE_JS = r"""() => { const i = document.querySelector('#chat-message-input');
  return !!i && !i.readOnly && !document.getElementById('wait-spinner'); }"""

GEOMETRY_JS = r"""() => {
  const box = id => {
    const n = document.getElementById(id);
    if (!n) return null;
    const b = n.getBoundingClientRect();
    return { l: b.left, r: b.right, t: b.top, b: b.bottom, w: b.width, h: b.height };
  };
  const talk = document.getElementById('voice-mode-button');
  return { mic: box('chat-microphone'), talk: box('voice-mode-button'), send: box('chat-message-submit'),
           title: talk ? (talk.title || '') : '', label: talk ? (talk.textContent || '').trim() : '' };
}"""

FOCUS_JS = r"""() => {
  const t = document.getElementById('voice-mode-button');
  if (!t) return { focused: false, visible: false, outline: '', shadow: '' };
  const s = getComputedStyle(t);
  return { focused: document.activeElement === t, visible: t.matches(':focus-visible'),
           outline: s.outlineStyle + ' ' + s.outlineWidth, shadow: s.boxShadow || 'none' };
}"""


def describe(data):
    kind = data.get("event")
    if kind == "final":
        return ": %r (%.1f s of speech, decoded in %s ms)" % (
            data.get("text", ""), float(data.get("speech_seconds") or 0), data.get("decode_ms"))
    if kind == "ready":
        return ": ear %s, voice %s" % (json.dumps(data.get("ear", {})), json.dumps(data.get("voice", {})))
    if kind in ("error", "notice"):
        return ": %s" % data.get("code")
    if kind == "dropped":
        return ": %s" % data.get("reason")
    if kind == "sentence":
        return ": %r%s" % (str(data.get("text", ""))[:80], "" if data.get("audio") else " (browser voice)")
    if kind == "voice":
        return ": %s" % json.dumps(data.get("voice", {}))
    return ""


def watch_voice_socket(page, run):
    def on_socket(ws):
        if "/ws/voice-mode/" not in ws.url:
            return

        def received(payload):
            if not isinstance(payload, str):
                return
            try:
                data = json.loads(payload)
            except ValueError:
                return
            if isinstance(data, dict):
                EVENTS.append((time.time(), run, data))
                if data.get("event") not in ("level", "pong"):
                    say("   [voice socket] %s%s" % (data.get("event"), describe(data)))

        ws.on("framereceived", received)
        say("   [voice socket] opened %s" % ws.url)

    page.on("websocket", on_socket)


def first_event(mark, run, kind):
    for t, r, data in EVENTS[mark:]:
        if r == run and data.get("event") == kind:
            return dict(data, _t=t)
    return None


def dropped_reason(mark, run):
    for _, r, data in EVENTS[mark:]:
        if r == run and data.get("event") in ("dropped", "error"):
            return "the Ear reported %s: %s" % (data.get("event"), data.get("reason") or data.get("code"))
    return "no speech reached the Ear (did Chrome play the recording?)"


def cards(page):
    return page.evaluate(CARDS_JS) or []


def spoken(page):
    return page.evaluate("() => window.__spoken || []") or []


def wait_idle(page, timeout):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if page.evaluate(IDLE_JS):
            return True
        page.wait_for_timeout(500)
    return False


def wait_state(page, wanted, timeout, what="", stop_if=None):
    """Wait for one of the Voice Mode states; report progress every 10 s."""
    start = time.time()
    last_note = start
    while time.time() - start < timeout:
        state = page.evaluate(STATE_JS)
        if state in wanted:
            return state
        if stop_if:
            why = stop_if(page)
            if why:
                say("   stopped waiting: %s" % why)
                return None
        if what and time.time() - last_note > 10:
            say("   ... %s (state %s, %d s)" % (what, state or "?", int(time.time() - start)))
            last_note = time.time()
        page.wait_for_timeout(100)
    return None


def wait_event(page, mark, run, kind, timeout, what=""):
    start = time.time()
    last_note = start
    while time.time() - start < timeout:
        found = first_event(mark, run, kind)
        if found:
            return found
        if what and time.time() - last_note > 10:
            say("   ... %s (state %s, %d s)" % (what, page.evaluate(STATE_JS) or "?", int(time.time() - start)))
            last_note = time.time()
        page.wait_for_timeout(100)
    return None


def ended_early(started):
    """A stop_if for the start: Voice Mode went back to off on its own."""
    def check_page(page):
        if time.time() - started < 2.0 or page.evaluate(STATE_JS) != "off":
            return None
        stage = page.evaluate(STAGE_JS)
        return "Voice Mode turned itself off: %s" % (stage.get("label") or "no message")
    return check_page


def chat_refused(start_index):
    """A stop_if while she thinks: the chat answered with a refusal, not an answer."""
    markers = [" ".join(words(m)) for m in tuple(C.NOT_READY_MARKERS) + NOT_READY_WORDS]

    def check_page(page):
        for card in cards(page)[start_index:]:
            if card["bot"]:
                text = " ".join(words(card["text"]))
                if any(m and m in text for m in markers):
                    return "the chat did not answer: %s" % card["text"][:160]
        return None
    return check_page


def front_test_chrome():
    """Bring THIS test's Chrome window to the front (Windows). Returns True when it is in front.

    page.bring_to_front() only picks the tab: Windows lets a console that opened a moment earlier
    keep the front (2026-12-07: all 13 photos of an English boxes run showed the server's console,
    not the page). Only the chrome.exe Playwright started - its command line carries
    --remote-debugging-pipe - is touched, never Angela's own Chrome. Never raises.
    """
    if os.name != "nt":
        return False
    try:
        import ctypes
        from ctypes import wintypes
        import psutil
        ours = set()
        for proc in psutil.process_iter(["pid", "name", "cmdline"]):
            try:
                if ((proc.info["name"] or "").lower() in ("chrome.exe", "chromium.exe")
                        and "--remote-debugging-pipe" in " ".join(proc.info["cmdline"] or [])):
                    ours.add(proc.info["pid"])
            except Exception:                       # noqa: BLE001
                continue
        if not ours:
            return False
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        each_window = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        user32.EnumWindows.argtypes = [each_window, wintypes.LPARAM]
        user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        for name in ("IsWindowVisible", "IsIconic", "BringWindowToTop", "SetForegroundWindow",
                     "GetWindowTextLengthW"):
            getattr(user32, name).argtypes = [wintypes.HWND]
        user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.GetForegroundWindow.restype = wintypes.HWND
        user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
        found = []

        def visit(hwnd, _param):
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value in ours and user32.IsWindowVisible(hwnd) and user32.GetWindowTextLengthW(hwnd):
                kind = ctypes.create_unicode_buffer(64)
                user32.GetClassNameW(hwnd, kind, 64)
                if kind.value == "Chrome_WidgetWin_1":
                    found.append(hwnd)
            return True

        user32.EnumWindows(each_window(visit), 0)
        if not found:
            return False
        hwnd = found[0]                             # the topmost of its windows
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, 9)              # SW_RESTORE
        me = kernel32.GetCurrentThreadId()
        threads = {user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), None),
                   user32.GetWindowThreadProcessId(hwnd, None)} - {0, me}
        attached = [thread for thread in threads if user32.AttachThreadInput(me, thread, True)]
        try:
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
        finally:
            for thread in attached:
                user32.AttachThreadInput(me, thread, False)
        return user32.GetForegroundWindow() == hwnd
    except Exception:                               # noqa: BLE001
        return False


def shot(page, name):
    """Photograph the WHOLE desktop with Shoter - the browser in front first."""
    try:
        page.bring_to_front()
        page.wait_for_timeout(400)
        focused = page.evaluate("document.hasFocus()")
        if not focused and front_test_chrome():     # Windows kept another window in front
            page.wait_for_timeout(500)
            focused = page.evaluate("document.hasFocus()")
        state = page.evaluate(STATE_JS)
    except Exception:                               # noqa: BLE001
        focused, state = False, "?"
    if not focused:
        say("   (the page reports no focus - photographing anyway, flagged)")
    path = take_shot(OUT, "%s_%s.png" % (TAG, name))
    PHOTOS.append((name, path, focused, state))
    say("   PHOTO %s (state %s) -> %s" % (name, state or "-", path))
    return path


def launch(pw, wav):
    args = ["--start-maximized", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
            "--use-file-for-fake-audio-capture=%s%%noloop" % wav]
    say("   Chrome's microphone plays %s" % wav)
    try:
        return pw.chromium.launch(headless=False, channel="chrome", args=args)
    except Exception as exc:                        # noqa: BLE001
        say("real Chrome unavailable (%s) - bundled Chromium, STILL HEADED" % str(exc)[:120])
        return pw.chromium.launch(headless=False, args=args)


def open_chat(browser, run):
    ctx = browser.new_context(no_viewport=True)
    ctx.add_init_script(OBSERVE)
    page = ctx.new_page()
    page.set_default_timeout(C.NAV_TIMEOUT_MS)
    watch_voice_socket(page, run)
    page.goto(C.BASE_URL + C.LOGIN_PATH)
    page.fill(C.SEL["login_user"], C.USERNAME)
    page.fill(C.SEL["login_pass"], C.PASSWORD)
    page.click(C.SEL["login_submit"])
    page.wait_for_load_state("networkidle")
    page.goto(C.BASE_URL + C.CHAT_PATH)
    page.wait_for_selector(C.SEL["chat_input"])
    page.bring_to_front()
    if not wait_idle(page, 240):
        return page, "the chat never became ready"
    # A plain question: one-shot, so the answer is quick and nothing runs.
    for key in ("t_multi_turn", "t_acpx", "t_ask_execs", "t_internet", "t_exec_report"):
        selector = C.SEL[key]
        if page.locator(selector).count() and page.is_checked(selector) and page.is_enabled(selector):
            page.click(selector, force=True)
            page.wait_for_timeout(300)
    try:
        page.wait_for_selector(TALK + ":not([disabled])", timeout=120000)
    except Exception:                               # noqa: BLE001
        return page, "the Talk button never became available (is this the Voice Mode build?)"
    return page, ""


def reload_chat(page):
    page.reload()
    page.wait_for_selector(C.SEL["chat_input"])
    wait_idle(page, 240)
    page.wait_for_timeout(1500)


def card_gone(page, selector, timeout=20):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if page.locator(selector).count() == 0:
            return True
        page.wait_for_timeout(300)
    return False


def log_size():
    try:
        return os.path.getsize(SERVER_LOG)
    except OSError:
        return 0


def server_log_from(offset):
    try:
        with open(SERVER_LOG, "rb") as fh:
            fh.seek(offset)
            return fh.read().decode("utf-8", "replace")
    except OSError:
        return ""


def _middle(box):
    return (box["t"] + box["b"]) / 2.0


def between(geometry):
    mic, talk, send = geometry.get("mic"), geometry.get("talk"), geometry.get("send")
    if not (mic and talk and send) or talk["w"] <= 0 or talk["h"] <= 0:
        return False
    in_order = mic["r"] <= talk["l"] + 1 and talk["r"] <= send["l"] + 1
    same_row = abs(_middle(mic) - _middle(talk)) < 24 and abs(_middle(talk) - _middle(send)) < 24
    return in_order and same_row


def geometry_text(geometry):
    parts = []
    for key in ("mic", "talk", "send"):
        box = geometry.get(key)
        parts.append("%s %s" % (key, ("x %.0f-%.0f y %.0f" % (box["l"], box["r"], box["t"])) if box else "missing"))
    return ", ".join(parts)


def keyboard_focus(page):
    page.evaluate("() => { const m = document.getElementById('chat-microphone'); if (m) m.focus(); }")
    page.keyboard.press("Tab")
    focus = page.evaluate(FOCUS_JS)
    if not focus.get("focused"):
        page.evaluate("() => { const s = document.getElementById('chat-message-submit'); if (s) s.focus(); }")
        page.keyboard.press("Shift+Tab")
        focus = page.evaluate(FOCUS_JS)
    return focus


def ring_visible(focus):
    outline = str(focus.get("outline") or "")
    shadow = str(focus.get("shadow") or "none")
    drawn = not outline.startswith("none") or shadow != "none"
    return bool(focus.get("focused") and focus.get("visible")) and drawn


# ------------------------------------------------ the modest machine (--profile)
def apply_profile():
    """Become the modest computer before the server, the Ear and Chrome start: they inherit it."""
    spec = PROFILES[PROFILE]
    try:
        import psutil
    except ImportError:
        raise EnvironmentNotReady("--profile %s needs psutil to hold the test to %d logical processors"
                                  % (PROFILE, spec["cores"])) from None
    me = psutil.Process()
    available = sorted(me.cpu_affinity())
    if len(available) < spec["cores"]:
        raise EnvironmentNotReady("this computer offers only %d logical processors" % len(available))
    chosen = available[:spec["cores"]]
    me.cpu_affinity(chosen)
    if sorted(me.cpu_affinity()) != chosen:
        raise EnvironmentNotReady("Windows did not hold this test to logical processors %s" % chosen)
    CHOSEN_CPUS[:] = chosen
    os.environ["TLAMATINI_VOICE_PROFILE"] = json.dumps(spec)
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    say("the machine is %s: the Ear is told %d cores, %d GB and no graphics card; CUDA is hidden"
        % (PROFILE, spec["cores"], spec["ram_gb"]))
    say("   and every process of this test is held to logical processors %s (of %d)"
        % (", ".join(str(c) for c in chosen), os.cpu_count() or len(available)))


def server_process(port):
    import psutil
    try:
        for conn in psutil.net_connections(kind="tcp"):
            if conn.status == psutil.CONN_LISTEN and conn.laddr and conn.laddr.port == port and conn.pid:
                return psutil.Process(conn.pid)
    except (psutil.Error, OSError):
        pass
    return None


def processes_held():
    """This test, Chrome, the server and the Ear: is each held to the chosen processors?"""
    import psutil
    found, wrong = {}, []

    def look(proc, role):
        try:
            cpus = sorted(proc.cpu_affinity())
        except (psutil.Error, OSError):
            return
        found[role] = found.get(role, 0) + 1
        if cpus != CHOSEN_CPUS:
            wrong.append("%s (pid %d) may use %d" % (role, proc.pid, len(cpus)))

    me = psutil.Process()
    look(me, "this test")
    for child in me.children(recursive=True):
        try:
            if "chrome" in child.name().lower():
                look(child, "Chrome")
        except (psutil.Error, OSError):
            continue
    server = server_process(int(C.BASE_URL.rsplit(":", 1)[1]))
    if server is not None:
        look(server, "the server")
        for child in server.children(recursive=True):
            try:
                if any("voice_ear_worker" in part for part in child.cmdline()):
                    look(child, "the Ear")
            except (psutil.Error, OSError):
                continue
    missing = [role for role in ("Chrome", "the server", "the Ear") if role not in found]
    detail = ", ".join("%s x%d" % (role, count) for role, count in found.items())
    if missing:
        detail += "; not found: " + ", ".join(missing)
    if wrong:
        detail += "; NOT held: " + ", ".join(wrong[:6])
    return not missing and not wrong, detail


def check_machine(ready):
    """The Ear's own account of the machine, and the processors every process may use."""
    spec = PROFILES[PROFILE]
    ear = (ready or {}).get("ear") or {}
    profile = ear.get("profile") or {}
    believed = (profile.get("injected") is True and profile.get("cores") == spec["cores"]
                and float(profile.get("ram_gb") or 0) == float(spec["ram_gb"])
                and profile.get("gpu") is spec["gpu"] and profile.get("small") is True)
    check("V1 the Ear works as the modest machine (%d cores, %d GB, no graphics card)"
          % (spec["cores"], spec["ram_gb"]), believed, json.dumps(profile))
    check("V1 she leaves the page a core and lowers her own priority",
          int(profile.get("threads") or 99) <= spec["cores"] - 1 and profile.get("priority") == "below-normal",
          "cpu_threads %s, priority %s" % (profile.get("threads"), profile.get("priority")))
    check("V1 she recognizes speech on the processor, not a graphics card", ear.get("device") == "cpu",
          "device %s" % ear.get("device"))
    held, detail = processes_held()
    check("V1 every process of the test is held to %d logical processors" % spec["cores"], held, detail)


# ---------------------------------------------- smoothness and the answer delay
FRAMES_JS = "() => { const f = window.__frames || []; window.__frames = []; return f; }"


def percentile(values, share):
    ordered = sorted(values)
    return ordered[max(0, math.ceil(share * len(ordered)) - 1)] if ordered else 0.0


def collect_frames(page, run):
    try:
        FRAMES.setdefault(run, []).extend(float(x) for x in (page.evaluate(FRAMES_JS) or []))
    except Exception:                               # noqa: BLE001
        say("   (the frame times of run %d could not be read)" % run)


def judge_frames(run):
    frames = FRAMES.get(run) or []
    if frames:
        p95 = percentile(frames, 0.95)
        text = ("%d frames while a session was live: median %.1f ms, p95 %.1f ms, worst %.0f ms, %d over 50 ms"
                % (len(frames), percentile(frames, 0.5), p95, max(frames), sum(1 for f in frames if f > 50.0)))
    else:
        p95, text = None, "no frames were recorded while a session was live"
    if PROFILE:
        check("V1 run %d stays smooth: frame time p95 <= 50 ms" % run, p95 is not None and p95 <= 50.0, text)
    else:
        say("   smoothness (information): " + text)


MIC_JS = "() => window.__mic || []"


def answer_delay(page, final, run, wav):
    """From the end of the recorded words: when they were written down, when her voice began."""
    if not final:
        return
    opened = [t / 1000.0 for t in (page.evaluate(MIC_JS) or []) if t / 1000.0 <= final["_t"]]
    after = [u for u in spoken(page) if u.get("t", 0) / 1000.0 >= final["_t"] - 1.0]
    if not opened or wav not in WORDS_END or not after:
        say("   after you stopped: not measured (%s)" % ("no microphone time" if not opened else
                                                       "unknown recording" if wav not in WORDS_END
                                                       else "nothing was spoken"))
        return
    stopped = opened[-1] + WORDS_END[wav]   # the recording plays from the moment the microphone opens
    began = min((u.get("started") or u.get("t", 0)) for u in after) / 1000.0
    decode = float(final.get("decode_ms") or 0) / 1000.0
    timing = {"run": run, "written_s": round(final["_t"] - stopped, 2),
              "voice_s": round(began - stopped, 2), "decode_s": round(decode, 2)}
    TIMINGS.append(timing)
    say("   after you stopped speaking (information): your words were written down %.1f s later"
        " (its decode took %.1f s) and her voice began %.1f s later"
        % (timing["written_s"], decode, timing["voice_s"]))


def check_one_decode(run, offset):
    """V1: the words check is the final - the same words are never decoded twice."""
    text = server_log_from(offset)
    checks = len(re.findall(r"VOICE-EAR decode trial", text))
    seconds = len(re.findall(r"VOICE-EAR decode final", text))
    check("V1 run %d: your words are decoded once, never twice" % run, checks >= 1 and seconds == 0,
          "%d words check(s), %d second decode(s) in the server log" % (checks, seconds))


STATS_JS = "() => (window.TlmVoiceMode && window.TlmVoiceMode.stats && window.TlmVoiceMode.stats()) || {}"


def voice_of(mark, run):
    """Her voice in this session: from the ready event, or a later 'voice' event."""
    voice = {}
    for _, r, data in EVENTS[mark:]:
        if r == run and data.get("event") in ("ready", "voice"):
            voice = data.get("voice") or voice
    return voice


def check_streamed(page, mark, run, number, final, after, offset):
    """Phase 2: the answer came from the conversation lane, sentence by sentence, in her own voice."""
    turn = final.get("turn_id")
    events = [d for _, r, d in EVENTS[mark:] if r == run and d.get("turn_id") == turn]
    kinds = [d.get("event") for d in events]
    sentences = [d for d in events if d.get("event") == "sentence"]
    check("%s the answer came sentence by sentence" % number,
          "answer_start" in kinds and bool(sentences) and "answer_done" in kinds,
          "%d sentence(s): %s" % (len(sentences), " | ".join(str(d.get("text", ""))[:60] for d in sentences[:4])))
    lane = re.search(r"\[VOICE-BRAIN\] Answer", server_log_from(offset)) is not None
    check("%s the conversation lane answered it (not the full chain)" % number, lane)
    if not PROFILE:
        mine = [u for u in after if u.get("neural")]
        check("%s she said it in her own voice" % number, bool(mine),
              "%d of %d spoken sentence(s) in her own voice" % (len(mine), len(after)))
    stats = page.evaluate(STATS_JS) or {}
    say("   her voice (information): %s; her first sentence began %s ms after your words were written down"
        % (stats.get("engine") or "the browser voice", stats.get("firstSoundMs")))


def start_and_hear(page, mark, run, lead, number, photo):
    """Click Talk; she greets, listens before the recording speaks, and hears it."""
    started = time.time()
    page.click(TALK)
    state = wait_state(page, ("listening",), lead + 30, "waiting for her to listen", ended_early(started))
    waited = time.time() - started
    check("%s she listens before the recording speaks" % number, state == "listening" and waited < lead - 1.0,
          "listening %.1f s after the click; the words start at %.1f s" % (waited, lead))
    heard = wait_event(page, mark, run, "speech_start", lead + 30, "waiting for the recorded words")
    check("%s she hears the spoken words" % number, bool(heard), "" if heard else dropped_reason(mark, run))
    shot(page, photo)
    return heard


# ------------------------------------------------------------------- the runs
def run_one(pw, wav):
    say("-" * 78)
    say("RUN 1 - a silent recording: the button, the stage, the greeting, Esc")
    browser = launch(pw, wav)
    try:
        page, problem = open_chat(browser, 1)
        if problem:
            shot(page, "00_chat_not_ready")
            raise EnvironmentNotReady(problem)
        # 1 ---------------------------------------------------------------
        geometry = page.evaluate(GEOMETRY_JS)
        check("1 Talk sits between Mic and Send", between(geometry), geometry_text(geometry))
        check("1 its tooltip names Voice Mode", has_words(geometry.get("title"), TITLE_WORDS), geometry.get("title"))
        focus = keyboard_focus(page)
        check("1 the keyboard reaches it and a focus ring shows", ring_visible(focus), focus)
        page.hover(TALK)
        page.wait_for_timeout(1600)                 # the tooltip appears after a hover
        shot(page, "01_talk_focus_ring_and_tooltip")
        # 2 ---------------------------------------------------------------
        mark = len(EVENTS)
        started = time.time()
        page.click(TALK)
        opened = greeted = False
        stage = page.evaluate(STAGE_JS)
        last_note = started
        while time.time() - started < 240:
            stage = page.evaluate(STAGE_JS)
            if not stage["hidden"] and stage["state"] not in ("off", "notice"):
                opened = True
            if has_words(stage["caption"], GREETING_WORDS):
                greeted = True
                break
            if stage["state"] in ("off", "notice") and time.time() - started > 2.0:
                break
            if time.time() - last_note > 10:
                say("   ... waiting for the greeting (state %s: %s)" % (stage["state"], stage["label"]))
                last_note = time.time()
            page.wait_for_timeout(100)
        check("2 a click opens the stage", opened, stage.get("label"))
        check("2 the greeting appears in the captions", greeted, stage.get("caption"))
        shot(page, "02_greeting_in_the_captions")
        state = wait_state(page, ("listening",), 120, "waiting for her to finish the greeting", ended_early(started))
        cold = time.time() - started
        said = any(has_words(u.get("text"), GREETING_WORDS) for u in spoken(page))
        check("2 she says the greeting aloud, then listens", state == "listening" and said,
              "listening %.1f s after the click" % cold)
        ready = first_event(mark, 1, "ready")
        if ready:
            say("   the Ear: %s" % json.dumps(ready.get("ear", {})))
        voice = voice_of(mark, 1)
        say("   her voice: %s" % json.dumps(voice))
        if not PROFILE:
            check("2 her own voice is ready: Kokoro on the graphics card",
                  voice.get("engine") == "kokoro" and voice.get("device") == "cuda", json.dumps(voice))
            mine = [u for u in spoken(page) if u.get("neural") and has_words(u.get("text"), GREETING_WORDS)]
            check("2 she greets you in her own voice", bool(mine),
                  "%d greeting sentence(s) in her own voice" % len(mine))
        if PROFILE:
            check_machine(ready)
        page.keyboard.press("Escape")
        off = wait_state(page, ("off",), 15)
        stage = page.evaluate(STAGE_JS)
        check("2 Esc ends the session and hides the stage", off == "off" and stage["hidden"], stage.get("state"))
        shot(page, "02b_esc_ends_the_session")
        # a warm start sets the silence before the words of the next runs
        page.wait_for_timeout(1500)
        started = time.time()
        page.click(TALK)
        state = wait_state(page, ("listening",), 120, "a second session (warm start)", ended_early(started))
        warm = time.time() - started
        check("2 a second session starts warm and listens", state == "listening",
              "%.1f s (the first took %.1f s)" % (warm, cold))
        page.keyboard.press("Escape")
        wait_state(page, ("off",), 15)
        collect_frames(page, 1)
        judge_frames(1)
        return warm if state == "listening" else None
    finally:
        browser.close()


def run_two(pw, wav, lead):
    say("-" * 78)
    say("RUN 2 - a spoken question: she hears it, answers aloud, listens again; Esc, reload, Drop")
    browser = launch(pw, wav)
    try:
        page, problem = open_chat(browser, 2)
        if problem:
            shot(page, "00_chat_not_ready_run2")
            raise EnvironmentNotReady(problem)
        before = cards(page)
        known = {c["id"] for c in before if c["id"]}
        start_index = len(before)
        offset = log_size()
        mark = len(EVENTS)
        start_and_hear(page, mark, 2, lead, "3", "03a_hearing_you")
        final = wait_event(page, mark, 2, "final", 60, "waiting for her to write the question down")
        text = (final or {}).get("text", "")
        check("3 the final words are the question", bool(final) and has_words(text, QUESTION_WORDS),
              text or dropped_reason(mark, 2))
        stage = page.evaluate(STAGE_JS)
        check("3 the captions show the final words", has_words(stage["caption"], QUESTION_WORDS), stage["caption"])
        shot(page, "03b_final_words")
        if not final:
            return
        state = wait_state(page, ("speaking",), 300, "waiting for her answer", chat_refused(start_index))
        stage = page.evaluate(STAGE_JS)
        check("3 she starts reading the answer aloud", state == "speaking", stage["caption"])
        shot(page, "03c_reading_the_answer")
        state = wait_state(page, ("listening",), 240, "waiting for her to finish the answer")
        answer_delay(page, final, 2, wav)
        if PROFILE:
            check_one_decode(2, offset)
        after = [u for u in spoken(page) if u.get("t", 0) / 1000.0 >= final["_t"] - 1.0]
        said = [u.get("text", "") for u in after]
        check("3 her voice spoke the answer", any(has_words(s, ANSWER_WORDS) for s in said),
              " | ".join(s[:80] for s in said[:4]) or "nothing was spoken")
        check_streamed(page, mark, 2, "3", final, after, offset)
        check("3 she listens again after answering", state == "listening")
        shot(page, "03d_listening_again")
        fresh = [c for c in cards(page)[start_index:] if c["id"] and c["id"] not in known]
        question = next((c for c in fresh if not c["bot"] and has_words(c["text"], QUESTION_WORDS)), None)
        answer = next((c for c in fresh if c["bot"] and has_words(c["text"], ANSWER_WORDS)), None)
        check("3 the question is in the chat log with the spoken badge",
              bool(question) and BADGE_WORD in (question or {}).get("badge", ""), question)
        check("3 her answer is in the chat log", bool(answer), (answer or {}).get("text", "")[:160])
        shot(page, "03e_both_turns_in_the_chat")
        # 9 ---------------------------------------------------------------
        page.keyboard.press("Escape")
        off = wait_state(page, ("off",), 15)
        collect_frames(page, 2)
        judge_frames(2)
        stage = page.evaluate(STAGE_JS)
        # The server can be busy for a moment after an answer (the context gauge), so its
        # end is waited for, and how long it took is reported.
        pressed, ended = time.time(), False
        while not ended and time.time() - pressed < 10:
            ended = re.search(r"\[VOICE-MODE\] Session \w+ ended", server_log_from(offset)) is not None
            if not ended:
                page.wait_for_timeout(200)
        check("9 Esc ends the session (and the server ends it too)", off == "off" and stage["hidden"] and ended,
              "state %s, server says ended: %s%s" % (stage.get("state"), ended,
                                                     " (after %.1f s)" % (time.time() - pressed) if ended else ""))
        shot(page, "09a_esc_ends_the_session")
        reload_chat(page)
        after = {c["id"] for c in cards(page) if c["id"]}
        check("9 after a reload the spoken question is still there", bool(question) and question["id"] in after)
        check("9 after a reload her answer is still there", bool(answer) and answer["id"] in after)
        shot(page, "09b_both_turns_after_a_reload")
        if question and question["id"] in after:
            selector = '#chat-log .message[data-message-id="%s"]' % question["id"]
            page.locator(selector + " .message-drop-btn").first.click()
            page.wait_for_selector(".tlmpop-overlay", state="visible", timeout=8000)
            page.wait_for_timeout(400)
            page.locator(".tlmpop-overlay .tlmpop-foot button.tlmpop-btn-danger").first.click()
            check("9 Drop removes the spoken question", card_gone(page, selector))
            shot(page, "09c_spoken_question_dropped")
            reload_chat(page)
            again = {c["id"] for c in cards(page) if c["id"]}
            check("9 after another reload the dropped question stays gone", question["id"] not in again)
            check("9 ... and her answer stays", bool(answer) and answer["id"] in again)
            shot(page, "09d_still_gone_after_a_reload")
    finally:
        browser.close()


def run_three(pw, wav, lead):
    say("-" * 78)
    say("RUN 3 - a question with a %.0f-second pause in the middle: she must not cut in" % PAUSE_SECONDS)
    browser = launch(pw, wav)
    try:
        page, problem = open_chat(browser, 3)
        if problem:
            shot(page, "00_chat_not_ready_run3")
            raise EnvironmentNotReady(problem)
        before = cards(page)
        known = {c["id"] for c in before if c["id"]}
        start_index = len(before)
        offset = log_size()
        mark = len(EVENTS)
        start_and_hear(page, mark, 3, lead, "4", "04a_hearing_you")
        final = wait_event(page, mark, 3, "final", 60, "waiting through the pause for the whole sentence")
        text = (final or {}).get("text", "")
        check("4 she waits through the pause: the turn holds the whole sentence",
              bool(final) and has_words(text, PAUSE_WORDS), text or dropped_reason(mark, 3))
        shot(page, "04b_whole_sentence")
        if not final:
            return
        state = wait_state(page, ("speaking",), 300, "waiting for her answer", chat_refused(start_index))
        shot(page, "04c_answer")
        wait_state(page, ("listening",), 240, "waiting for her to finish the answer")
        after = [u for u in spoken(page) if u.get("t", 0) / 1000.0 >= final["_t"] - 1.0]
        said = [u.get("text", "") for u in after]
        check("4 she answers the whole question",
              state == "speaking" and any(has_words(s, PAUSE_ANSWER_WORDS) for s in said),
              " | ".join(s[:80] for s in said[:4]) or "nothing was spoken")
        check_streamed(page, mark, 3, "4", final, after, offset)
        answer_delay(page, final, 3, wav)
        if PROFILE:
            check_one_decode(3, offset)
        page.keyboard.press("Escape")
        wait_state(page, ("off",), 15)
        collect_frames(page, 3)
        judge_frames(3)
        page.wait_for_timeout(1500)
        finals = [d for _, r, d in EVENTS[mark:] if r == 3 and d.get("event") == "final"]
        heard = re.findall(r"\[VOICE-MODE\] Turn \d+ heard", server_log_from(offset))
        users = [c for c in cards(page)[start_index:] if c["id"] and c["id"] not in known and not c["bot"]]
        check("4 exactly one spoken turn reached the chat",
              len(finals) == 1 and len(users) == 1 and has_words(users[0]["text"], PAUSE_WORDS),
              "%d final(s), %d new question card(s), %d heard line(s) in the server log"
              % (len(finals), len(users), len(heard)))
        shot(page, "04d_one_turn_in_the_chat")
    finally:
        browser.close()


# ------------------------------------------------------------------- the end
def finish(code):
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    if code == 4:
        verdict = "ENVIRONMENT NOT READY"
    else:
        verdict = "ALL PASSED" if RESULTS and passed == len(RESULTS) else "FAILURES"
    say("=" * 78)
    say("RESULT (%s): %d / %d checks passed  -> %s" % (TAG, passed, len(RESULTS), verdict))
    for name, ok, detail in RESULTS:
        if not ok:
            say("   FAILED: %s   %s" % (name, detail))
    if TIMINGS:
        say("after you stopped speaking (information): your words were written down after %s s, "
            "her voice began after %s s%s"
            % (" / ".join("%.1f" % t["written_s"] for t in TIMINGS),
               " / ".join("%.1f" % t["voice_s"] for t in TIMINGS),
               " - the design's V1 target is 2.5-4 s (the streaming lane, measured on Voice Mode day 3)"
               if PROFILE else ""))
    frames = {str(run): {"count": len(f), "median_ms": round(percentile(f, 0.5), 1),
                         "p95_ms": round(percentile(f, 0.95), 1), "worst_ms": round(max(f), 1)}
              for run, f in sorted(FRAMES.items()) if f}
    summary = {"stamp": STAMP, "edition": EDITION, "profile": PROFILE, "cpus": CHOSEN_CPUS,
               "passed": passed, "total": len(RESULTS), "verdict": verdict,
               "checks": [{"name": n, "ok": o, "detail": d} for n, o, d in RESULTS],
               "photos": [{"name": n, "path": p, "page_focused": f, "state": s} for n, p, f, s in PHOTOS],
               "frames": frames, "answer_delays": TIMINGS}
    with open(os.path.join(OUT, "SUMMARY_%s.json" % TAG), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    rows = "".join("<tr><td>%s</td><td style='color:%s'>%s</td><td>%s</td></tr>"
                   % (re.sub(r"[<>&]", "", n), "#2e7d32" if o else "#c62828", "PASS" if o else "FAIL",
                      re.sub(r"[<>&]", "", d)) for n, o, d in RESULTS)
    pics = "".join("<figure><figcaption>%s (state %s)</figcaption><img src='%s' style='max-width:100%%'></figure>"
                   % (n, s or "-", os.path.basename(p or "")) for n, p, _, s in PHOTOS)
    with open(os.path.join(OUT, "SUMMARY_%s.html" % TAG), "w", encoding="utf-8") as fh:
        fh.write("<html><body style='font-family:sans-serif'><h1>Voice Mode - visible E2E (%s) %s</h1>"
                 "<h2>%d / %d passed - %s</h2><table border=1 cellpadding=4>%s</table>%s</body></html>"
                 % (TAG, STAMP, passed, len(RESULTS), verdict, rows, pics))
    say("summary: %s" % os.path.join(OUT, "SUMMARY_%s.html" % TAG))
    say("=== VERDICT: exit code %d ===" % code)
    return code


def main():
    say("=" * 78)
    say("VOICE MODE (PHASES 1-2) - VISIBLE E2E (%s)   Angela Lopez Mendoza"
        % (EDITION.upper() + (", %s modest machine" % PROFILE if PROFILE else "")))
    say("target %s   server log %s" % (C.BASE_URL, SERVER_LOG))
    say("=" * 78)
    if ":8000" in C.BASE_URL:
        say("!! refusing to run against :8000 - that is the INSTALLED Tlamatini, not this code")
        return finish(4)
    if PROFILE and PROFILE not in PROFILES:
        say("!! unknown --profile %s (known: %s)" % (PROFILE, ", ".join(sorted(PROFILES))))
        return finish(4)
    others = tuple(("%s_%s_" % (EDITION, name)).lower() for name in PROFILES)
    for old in os.listdir(OUT):
        low = old.lower()
        if low.startswith(TAG.lower() + "_") and low.endswith(".png") and (PROFILE or not low.startswith(others)):
            try:
                os.remove(os.path.join(OUT, old))
            except OSError:
                pass
    if PROFILE:
        apply_profile()             # before the server, the Ear and Chrome start: they inherit it
    # The words first: without a voice there is nothing to test.
    try:
        voice, voices = pick_voice()
        if not voice:
            say("!! no Windows voice for '%s' is installed (found: %s)"
                % (VOICE_CULTURE, ", ".join("%s %s" % (v.get("Name"), v.get("Culture")) for v in voices) or "none"))
            return finish(4)
        say("the user is played by the Windows voice %s (%s, %s)" % (voice["Name"], voice["Culture"], voice["Gender"]))
        clips = synthesize(voice["Name"], [("question", QUESTION), ("pause_first", PAUSE_FIRST),
                                           ("pause_second", PAUSE_SECOND)])
        silent = os.path.join(FIX, "silence.wav")
        write_wav(silent, [silence(240)])
    except Exception as exc:                        # noqa: BLE001
        say("!! the test recordings could not be made: %s" % exc)
        return finish(4)
    # A server that is already running serves the OLD code: start a fresh one.
    port = int(C.BASE_URL.rsplit(":", 1)[1])
    if stop_server(port):
        time.sleep(2.0)
    state = ensure_ready(C.BASE_URL, C.USERNAME, C.PASSWORD)
    if not state.get("ok"):
        say("!! ENVIRONMENT NOT READY: %s" % state.get("reason"))
        return finish(4)
    with sync_playwright() as pw:
        warm = run_one(pw, silent)
        if warm is None:
            say("!! Voice Mode never listened in run 1, so runs 2 and 3 cannot be measured")
            return finish(1)
        lead = min(40.0, max(10.0, warm + 6.0))
        question, pause = build_recordings(clips, voice["Name"], lead)
        run_two(pw, question, lead)
        run_three(pw, pause, lead)
    return finish(0 if RESULTS and all(ok for _, ok, _ in RESULTS) else 1)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except EnvironmentNotReady as exc:
        say("!! ENVIRONMENT NOT READY: %s" % exc)
        sys.exit(finish(4))
    except Exception:                               # noqa: BLE001
        say("!! the run crashed:\n" + traceback.format_exc())
        sys.exit(finish(1))
