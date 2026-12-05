# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode - one voice at a time (Angela, 2026-12-05) - VISIBLE E2E.

Angela clicked Talk while Tlamatini was saying a long answer in her own voice, and the
browser voice (the avatar's) said the goodbye OVER it: two voices at once. Now her own voice
gives way: it fades out and stops, and only then does the browser voice begin. A click on her
portrait in Voice Mode never adds a second voice either: while her own voice sounds it stops
her, as Space does, and the avatar says nothing; otherwise only the avatar's balloon shows.

A HEADED Chrome drives the real chat page of the SOURCE server on :8001 (never :8000), and
Shoter photographs the WHOLE desktop at every checkpoint. The microphone plays silence. The
page itself times both voices: each sentence of her own voice (Web Audio, from its start to
its stop, or to the close of HER player) and each phrase of the browser voice
(speechSynthesis, from its start event to its end event). Two voices at once is any moment
inside both.

  O1  Voice Mode starts: she greets you and listens, with her own voice ready
  O2  ticking Multi-Turn: she starts saying what it does, in her own voice
  O3  clicking Talk while her own voice sounds: her own voice stops at once, no sentence of
      hers starts after the click, the goodbye is said in the browser voice, the two voices
      never sound together, and Voice Mode ends
  O4  clicking her portrait while her own voice sounds: her own voice stops at once, no sentence
      of hers starts after the click, the avatar says nothing of its own, its balloon says she
      stops, and Voice Mode goes on listening; a click while she listens, or while Voice Mode is
      muted, adds no voice either - only the balloon
  O5  control: a phrase started straight in the browser, past Voice Mode, while she speaks
      (as the goodbye was before the fix) IS caught as two voices at once - so O3 and O4 can fail
  O6  the boxes are put back as they were

Run (never against :8000, the installed Tlamatini):
    set TLAMATINI_BASE_URL=http://127.0.0.1:8001
    python voice_mode_one_voice_visible.py
Exit codes as voice_mode_visible.py: 0 all passed, 1 failures, 4 environment not ready.
"""
from __future__ import annotations

import json
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import voice_mode_visible as vm                  # noqa: E402

from playwright.sync_api import sync_playwright  # noqa: E402

C = vm.C
say, check, shot = vm.say, vm.check, vm.shot
vm.TAG = vm.EDITION + "_one_voice"               # its own photos, logs and summary
vm.RUN_LOG = os.path.join(vm.WORK, "run_%s_%s.log" % (vm.TAG, vm.STAMP))
vm.LATEST_LOG = os.path.join(vm.WORK, "latest_%s.log" % vm.TAG)
with open(vm.LATEST_LOG, "w", encoding="utf-8"):
    pass                                         # this run's own latest log starts empty
RUN = 1
STOP_MS = 250            # her own voice must be quiet this soon after the click (it fades in 30 ms)
PORTRAIT = "#tlm-avatar-dock"                    # her portrait (avatar.js)
# What her balloon says when a click on her portrait stops her (avatar.js, in each edition).
STOP_BUBBLE = {"en": "Okay, I'll stop talking.", "es": "Listo, dejo de hablar."}.get(vm.EDITION, "")
# The boxes this browser keeps for itself, in an order in which all of them can be unticked.
BROWSER_BOXES = ("exec-report-enabled", "ask-execs-enabled", "step-by-step-enabled", "multi-turn-enabled",
                 "acpx-enabled", "internetEnabled")

# Both voices, timed by the page: her own (Web Audio sources) and the browser's (speechSynthesis).
TIMELINE_JS = r"""() => {
  if (window.__oneVoice) return true;
  const tl = window.__oneVoice = { sources: [], speech: [], clicks: [], portrait: [], closes: [] };
  const now = () => performance.now();
  const owner = new Map();     // each sentence's own player: closing another context (the microphone's) ends none
  const Source = window.AudioBufferSourceNode;
  if (Source && Source.prototype) {
    const begin = Source.prototype.start, halt = Source.prototype.stop;
    Source.prototype.start = function () {
      const entry = { start: now(), end: 0, how: '' };
      tl.sources.push(entry);
      owner.set(entry, this.context);
      this.__oneVoice = entry;
      try {
        this.addEventListener('ended', () => { if (!entry.end) { entry.end = now(); entry.how = 'ended'; } });
      } catch (e) { /* timing only */ }
      return begin.apply(this, arguments);
    };
    Source.prototype.stop = function () {
      const entry = this.__oneVoice;
      if (entry && !entry.end) { entry.end = now(); entry.how = 'stopped'; }
      return halt.apply(this, arguments);
    };
  }
  const Context = window.AudioContext || window.webkitAudioContext;
  if (Context && Context.prototype && typeof Context.prototype.close === 'function') {
    const close = Context.prototype.close;
    Context.prototype.close = function () {
      const t = now();
      tl.closes.push(t);
      tl.sources.forEach(entry => {
        if (!entry.end && owner.get(entry) === this) { entry.end = t; entry.how = 'closed'; }
      });
      return close.apply(this, arguments);
    };
  }
  const synth = window.speechSynthesis;
  if (synth && typeof synth.speak === 'function') {
    const speak = synth.speak.bind(synth);
    synth.speak = function (utterance) {
      const entry = { text: String((utterance && utterance.text) || ''), queued: now(), start: 0, end: 0 };
      tl.speech.push(entry);
      try {
        utterance.addEventListener('start', () => { if (!entry.start) entry.start = now(); });
        const done = () => { if (!entry.end) entry.end = now(); };
        utterance.addEventListener('end', done);
        utterance.addEventListener('error', done);
      } catch (e) { /* timing only */ }
      return speak(utterance);
    };
  }
  document.addEventListener('click', event => {
    try {
      if (event.target.closest('#voice-mode-button')) tl.clicks.push(now());
      if (event.target.closest('#tlm-avatar-dock')) tl.portrait.push(now());
    } catch (e) { /* timing only */ }
  }, true);
  return true;
}"""
TIMES_JS = "() => window.__oneVoice || null"
NOW_JS = "() => performance.now()"
STATS_JS = "() => (window.TlmVoiceMode && window.TlmVoiceMode.stats && window.TlmVoiceMode.stats()) || {}"
NOTICES_JS = ("() => (window.TlmVoiceMode && window.TlmVoiceMode.boxNotices"
              " && window.TlmVoiceMode.boxNotices()) || []")
BOX_JS = r"""id => { const b = document.getElementById(id);
  return { present: !!b, checked: !!(b && b.checked), enabled: !!(b && !b.disabled) }; }"""
BUBBLE_JS = "() => { const b = document.getElementById('tlm-avatar-bubble'); return b ? b.textContent : ''; }"
# The control: a short phrase started straight in the browser (her own female browser voice),
# past Voice Mode - exactly how the goodbye began before the fix.
CONTROL_JS = r"""() => {
  const phrase = new SpeechSynthesisUtterance('Control.');
  try {
    const engine = window.TLM_VOICE;
    const chosen = engine && engine.pickVoice && engine.pickVoice(engine.loadSettings());
    if (chosen) { phrase.voice = chosen; phrase.lang = chosen.lang; }
  } catch (e) { /* the default voice */ }
  window.speechSynthesis.speak(phrase);
  return true;
}"""


# ------------------------------------------------------------------- the boxes
def box(page, box_id):
    return page.evaluate(BOX_JS, box_id) or {}


def click_box(page, box_id):
    """A real click on the box's label, as a person ticks it."""
    page.click('label[for="%s"]' % box_id)
    page.wait_for_timeout(300)


def untick_browser_boxes(page):
    """Untick the boxes this browser keeps, so the test starts from a known toolbar."""
    held = box(page, "exec-report-enabled").get("checked") or box(page, "ask-execs-enabled").get("checked")
    if held and not box(page, "multi-turn-enabled").get("checked"):
        click_box(page, "multi-turn-enabled")    # they can be unticked only while Multi-Turn is on
    for box_id in BROWSER_BOXES:
        state = box(page, box_id)
        if state.get("checked") and state.get("enabled"):
            click_box(page, box_id)
    return [b for b in BROWSER_BOXES if box(page, b).get("checked")]


# ------------------------------------------------------------------ her voices
def events(mark, kind=None):
    return [data for _, run, data in vm.EVENTS[mark:] if run == RUN and (not kind or data.get("event") == kind)]


def answer_offer(page):
    """Her voice files offered for download: 'not now' - this test downloads nothing."""
    overlay = page.locator(".tlmpop-overlay")
    if overlay.count() and overlay.first.is_visible():
        later = page.locator(".tlmpop-overlay .tlmpop-foot button:not(.tlmpop-btn-primary):not(.tlmpop-btn-danger)")
        say("   a dialog opened: %s" % overlay.first.inner_text().replace("\n", " ")[:160])
        if later.count():
            later.first.click()
            page.wait_for_timeout(400)


def start_voice_mode(page, number):
    """Click Talk: she greets you. Returns the voice socket mark."""
    mark = len(vm.EVENTS)
    started = last_note = time.time()
    page.click(vm.TALK)
    greeted = False
    while time.time() - started < 240:
        answer_offer(page)
        stage = page.evaluate(vm.STAGE_JS)
        if vm.has_words(stage["caption"], vm.GREETING_WORDS):
            greeted = True
            break
        if stage["state"] in ("off", "notice") and time.time() - started > 2.0:
            break
        if time.time() - last_note > 10:
            say("   ... waiting for her greeting (state %s: %s)" % (stage["state"], stage["label"]))
            last_note = time.time()
        page.wait_for_timeout(100)
    check("%s she greets you" % number, greeted, page.evaluate(vm.STAGE_JS).get("caption"))
    return mark


def overlap_ms(own, browser):
    """How long her own voice and the browser voice sounded at the same time."""
    together = 0.0
    for mine in own:
        for theirs in browser:
            together += max(0.0, min(mine["end"], theirs["end"]) - max(mine["start"], theirs["start"]))
    return together


def same_words(said, wanted):
    """Most of the words she was to say are in what the browser voice said."""
    want = set(vm.words(wanted))
    return bool(want) and len(want & set(vm.words(said))) >= 0.6 * len(want)


# ------------------------------------------------------------------- the run
def run_one_voice(page, context):
    page.evaluate(TIMELINE_JS)
    left = untick_browser_boxes(page)
    check("O0 the boxes this browser keeps start unticked", not left, ", ".join(left))
    context["ready"] = True
    shot(page, "00_ready")

    say("-" * 78)
    say("O1 - Voice Mode starts")
    mark = start_voice_mode(page, "O1")
    state = vm.wait_state(page, ("listening",), 120, "waiting for her to finish the greeting")
    check("O1 ... and listens", state == "listening", state)
    voice = vm.voice_of(mark, RUN)
    say("   her voice: %s" % json.dumps(voice))
    ready = events(mark, "ready")
    farewell = str((ready[0] if ready else {}).get("farewell") or "")
    say("   her goodbye: %s" % (farewell or "(none)"))
    if not voice.get("engine") or voice.get("engine") == "browser":
        raise vm.EnvironmentNotReady("her own voice is not ready here (%s): this test needs her own voice"
                                     % (voice.get("engine") or "no engine"))
    if state != "listening":
        return

    say("-" * 78)
    say("O2 - ticking Multi-Turn: she says what it does, in her own voice")
    first_source = len((page.evaluate(TIMES_JS) or {}).get("sources") or [])
    click_box(page, "multi-turn-enabled")
    started = time.time()
    began = None
    while time.time() - started < 30:
        sources = ((page.evaluate(TIMES_JS) or {}).get("sources") or [])[first_source:]
        if sources:
            began = sources[0]
            break
        page.wait_for_timeout(50)
    check("O2 her own voice starts", began is not None,
          "a sentence of hers began" if began else "no sentence of hers began in 30 s")
    if began is None:
        return
    page.wait_for_timeout(1200)                  # well into her first sentence
    shot(page, "01_she_speaks_in_her_own_voice")
    deadline = time.time() + 10                  # click while a sentence of hers sounds,
    while time.time() < deadline:                # not in the short pause between two
        sources = ((page.evaluate(TIMES_JS) or {}).get("sources") or [])[first_source:]
        if any(not s.get("end") for s in sources):
            break
        page.wait_for_timeout(20)
    stats_before = page.evaluate(STATS_JS) or {}

    say("-" * 78)
    say("O3 - clicking Talk while her own voice sounds")
    page.click(vm.TALK)
    page.wait_for_timeout(300)
    shot(page, "02_the_goodbye_alone")
    off = vm.wait_state(page, ("off",), 20, "waiting for the goodbye and the end of Voice Mode")
    page.wait_for_timeout(800)
    times = page.evaluate(TIMES_JS) or {}
    stats_after = page.evaluate(STATS_JS) or {}
    finished = page.evaluate(NOW_JS)
    clicks = times.get("clicks") or []
    if not clicks:
        check("O3 the page saw the click on Talk", False)
        return
    click = clicks[-1]
    sources = (times.get("sources") or [])[first_source:]
    sounding = [s for s in sources if s["start"] <= click and (not s.get("end") or s["end"] > click)]
    later = [s for s in sources if s["start"] > click]
    phrases = [p for p in (times.get("speech") or []) if p.get("queued", 0) >= click]
    spoken = [p for p in phrases if p.get("start")]
    check("O3 her own voice was sounding when you clicked", bool(sounding),
          "%d sentence(s) sounding" % len(sounding))
    delays = [(s.get("end") or finished) - click for s in sounding]
    quiet = bool(sounding) and all(s.get("end") for s in sounding) and max(delays) <= STOP_MS
    check("O3 her own voice stops at once (within %d ms)" % STOP_MS, quiet,
          "%s ms after the click (%s)" % (", ".join("%.0f" % d for d in delays) or "-",
                                         ", ".join(s.get("how") or "still sounding" for s in sounding)))
    check("O3 no sentence of hers starts after the click", not later, "%d started after it" % len(later))
    said = " ".join(p.get("text", "") for p in spoken)
    check("O3 the goodbye is said in the browser voice", bool(spoken) and same_words(said, farewell),
          ("'%s' began %.0f ms after the click" % (said[:80], spoken[0]["start"] - click)) if spoken
          else "no phrase of the browser voice began (%d queued)" % len(phrases))
    own = [{"start": s["start"], "end": s.get("end") or finished} for s in sources]
    browser = [{"start": p["start"], "end": p.get("end") or finished} for p in spoken]
    together = overlap_ms(own, browser)
    check("O3 the two voices never sound together", bool(own) and bool(browser) and together == 0,
          "%.0f ms together (%d sentence(s) of hers, %d phrase(s) of the browser voice)"
          % (together, len(own), len(browser)))
    gave_way = int(stats_after.get("yields") or 0) - int(stats_before.get("yields") or 0)
    check("O3 her own voice gave way once", gave_way == 1, str(gave_way))
    check("O3 Voice Mode ends after the goodbye", off == "off", off)
    shot(page, "03_voice_mode_off")
    if off == "off":
        portrait(page)
        control(page)


def portrait_while_she_speaks(page, first_source):
    """Click her portrait while a sentence of hers sounds. Returns Voice Mode's state after it."""
    stats_before = page.evaluate(STATS_JS) or {}
    page.click(PORTRAIT)
    page.wait_for_timeout(300)
    shot(page, "04_portrait_stops_her")
    state = vm.wait_state(page, ("listening",), 20, "waiting for her to listen again")
    page.wait_for_timeout(800)
    times = page.evaluate(TIMES_JS) or {}
    stats_after = page.evaluate(STATS_JS) or {}
    finished = page.evaluate(NOW_JS)
    clicks = times.get("portrait") or []
    if not clicks:
        check("O4 the page saw the click on her portrait", False)
        return state
    click = clicks[-1]
    sources = (times.get("sources") or [])[first_source:]
    sounding = [s for s in sources if s["start"] <= click and (not s.get("end") or s["end"] > click)]
    later = [s for s in sources if s["start"] > click]
    phrases = [p for p in (times.get("speech") or []) if p.get("queued", 0) >= click]
    check("O4 her own voice was sounding when you clicked her portrait", bool(sounding),
          "%d sentence(s) sounding" % len(sounding))
    delays = [(s.get("end") or finished) - click for s in sounding]
    quiet = bool(sounding) and all(s.get("end") for s in sounding) and max(delays) <= STOP_MS
    check("O4 her own voice stops at once (within %d ms)" % STOP_MS, quiet,
          "%s ms after the click (%s)" % (", ".join("%.0f" % d for d in delays) or "-",
                                         ", ".join(s.get("how") or "still sounding" for s in sounding)))
    check("O4 no sentence of hers starts after the click", not later, "%d started after it" % len(later))
    check("O4 the avatar says nothing of its own", not phrases,
          "%d phrase(s) of the browser voice %s" % (len(phrases), [p.get("text", "")[:60] for p in phrases]))
    bubble = (page.evaluate(BUBBLE_JS) or "").strip()
    check("O4 its balloon says she stops", bool(STOP_BUBBLE) and bubble == STOP_BUBBLE, repr(bubble))
    stopped = int(stats_after.get("portraitStops") or 0) - int(stats_before.get("portraitStops") or 0)
    check("O4 Voice Mode stopped her through the portrait, once", stopped == 1, str(stopped))
    check("O4 Voice Mode goes on listening", state == "listening", state)
    return state


def portrait_while_quiet(page, when, photo):
    """Click her portrait while she says nothing: no voice starts, only the balloon shows."""
    times = page.evaluate(TIMES_JS) or {}
    first_source, first_phrase = len(times.get("sources") or []), len(times.get("speech") or [])
    stops = int((page.evaluate(STATS_JS) or {}).get("portraitStops") or 0)
    page.click(PORTRAIT)
    page.wait_for_timeout(1500)
    shot(page, photo)
    times = page.evaluate(TIMES_JS) or {}
    phrases = (times.get("speech") or [])[first_phrase:]
    sources = (times.get("sources") or [])[first_source:]
    bubble = (page.evaluate(BUBBLE_JS) or "").strip()
    check("O4 a click while %s adds no voice" % when, not phrases and not sources,
          "%d phrase(s) of the browser voice, %d sentence(s) of hers" % (len(phrases), len(sources)))
    stopped = int((page.evaluate(STATS_JS) or {}).get("portraitStops") or 0) != stops
    check("O4 ... it only shows the avatar's balloon", bool(bubble) and bubble != STOP_BUBBLE and not stopped,
          repr(bubble))


def portrait(page):
    """A click on her portrait in Voice Mode never adds a second voice: while her own voice
    sounds it stops her, as Space does, and the avatar says nothing of its own; while she
    listens, or while Voice Mode is muted, it only shows the avatar's balloon."""
    say("-" * 78)
    say("O4 - clicking her portrait while her own voice sounds")
    notices = {item.get("id"): item.get("text") for item in page.evaluate(NOTICES_JS)}
    first_words = " ".join(vm.words(notices.get("multi-turn-enabled") or "")[:4])
    if not box(page, "multi-turn-enabled").get("checked"):
        click_box(page, "multi-turn-enabled")    # a new session then says its words after the greeting
    first_source = len((page.evaluate(TIMES_JS) or {}).get("sources") or [])
    start_voice_mode(page, "O4")
    started = time.time()
    heard = False
    while time.time() - started < 60:
        if first_words and vm.has_words(page.evaluate(vm.STAGE_JS).get("caption"), [first_words]):
            heard = True
            break
        page.wait_for_timeout(100)
    check("O4 she says the Multi-Turn words in her own voice", heard, page.evaluate(vm.STAGE_JS).get("caption"))
    if heard:
        page.wait_for_timeout(700)               # well into her sentence
        deadline = time.time() + 10              # click while a sentence of hers sounds,
        while time.time() < deadline:            # not in the short pause between two
            sources = ((page.evaluate(TIMES_JS) or {}).get("sources") or [])[first_source:]
            if any(not s.get("end") for s in sources):
                break
            page.wait_for_timeout(20)
        if portrait_while_she_speaks(page, first_source) == "listening":
            portrait_while_quiet(page, "she listens", "05_portrait_while_she_listens")
            page.keyboard.press("m")             # muted: the browser voice would be free to speak
            muted = vm.wait_state(page, ("muted",), 5)
            check("O4 Voice Mode is muted", muted == "muted", muted)
            if muted == "muted":
                portrait_while_quiet(page, "Voice Mode is muted", "06_portrait_while_muted")
    page.keyboard.press("Escape")
    vm.wait_state(page, ("off",), 20)


def control(page):
    """Proof that O3 and O4 can fail: a phrase started straight in the browser while she speaks,
    as the goodbye was before the fix, must be caught as two voices at once."""
    say("-" * 78)
    say("O5 - control: a phrase started straight in the browser while she speaks")
    notices = {item.get("id"): item.get("text") for item in page.evaluate(NOTICES_JS)}
    first_words = " ".join(vm.words(notices.get("multi-turn-enabled") or "")[:4])
    if not box(page, "multi-turn-enabled").get("checked"):
        click_box(page, "multi-turn-enabled")    # a new session then says its words after the greeting
    times = page.evaluate(TIMES_JS) or {}
    first_source, first_phrase = len(times.get("sources") or []), len(times.get("speech") or [])
    start_voice_mode(page, "O5")
    started = time.time()
    heard = False
    while time.time() - started < 60:
        stage = page.evaluate(vm.STAGE_JS)
        if first_words and vm.has_words(stage.get("caption"), [first_words]):
            heard = True
            break
        page.wait_for_timeout(100)
    check("O5 she says the Multi-Turn words in her own voice", heard, page.evaluate(vm.STAGE_JS).get("caption"))
    if heard:
        page.wait_for_timeout(700)
        say("   the control phrase starts now, past Voice Mode")
        page.evaluate(CONTROL_JS)
        page.wait_for_timeout(600)
        shot(page, "07_control_two_voices")
        page.wait_for_timeout(1500)
        times = page.evaluate(TIMES_JS) or {}
        finished = page.evaluate(NOW_JS)
        own = [{"start": s["start"], "end": s.get("end") or finished}
               for s in (times.get("sources") or [])[first_source:]]
        browser = [{"start": p["start"], "end": p.get("end") or finished}
                   for p in (times.get("speech") or [])[first_phrase:] if p.get("start")]
        together = overlap_ms(own, browser)
        check("O5 the timer catches two voices at once when they really happen", together > 0,
              "%.0f ms together (%d sentence(s) of hers, %d phrase(s) of the browser voice)"
              % (together, len(own), len(browser)))
    page.keyboard.press("Escape")
    vm.wait_state(page, ("off",), 20)


def put_back(page):
    say("-" * 78)
    say("O6 - the boxes as they were")
    if page.evaluate(vm.STATE_JS) not in ("off", ""):
        page.keyboard.press("Escape")
        vm.wait_state(page, ("off",), 20)
    left = untick_browser_boxes(page)
    check("O6 the boxes this browser keeps are unticked again", not left, ", ".join(left))
    shot(page, "08_everything_as_it_was")


def main():
    say("=" * 78)
    say("VOICE MODE - ONE VOICE AT A TIME - VISIBLE E2E (%s)   Angela Lopez Mendoza" % vm.EDITION.upper())
    say("target %s   server log %s" % (C.BASE_URL, vm.SERVER_LOG))
    say("=" * 78)
    if ":8000" in C.BASE_URL:
        say("!! refusing to run against :8000 - that is the INSTALLED Tlamatini, not this code")
        return vm.finish(4)
    for old in os.listdir(vm.OUT):
        if old.lower().startswith(vm.TAG.lower() + "_") and old.lower().endswith(".png"):
            try:
                os.remove(os.path.join(vm.OUT, old))
            except OSError:
                pass
    silent = os.path.join(vm.FIX, "silence_one_voice.wav")
    vm.write_wav(silent, [vm.silence(600)])
    # A server that is already running may be another edition's: start a fresh one.
    port = int(C.BASE_URL.rsplit(":", 1)[1])
    if vm.stop_server(port):
        time.sleep(2.0)
    state = vm.ensure_ready(C.BASE_URL, C.USERNAME, C.PASSWORD)
    if not state.get("ok"):
        say("!! ENVIRONMENT NOT READY: %s" % state.get("reason"))
        return vm.finish(4)
    with sync_playwright() as pw:
        browser = vm.launch(pw, silent)
        try:
            page, problem = vm.open_chat(browser, RUN)
            if problem:
                shot(page, "00_chat_not_ready")
                raise vm.EnvironmentNotReady(problem)
            context = {}
            try:
                run_one_voice(page, context)
            finally:
                if context.get("ready"):
                    put_back(page)
        finally:
            browser.close()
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
