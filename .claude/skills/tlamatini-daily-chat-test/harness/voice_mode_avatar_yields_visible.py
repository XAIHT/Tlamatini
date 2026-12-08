# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode owns the speakers: the avatar yields (Angela, 2026-12-07) - VISIBLE E2E.

Angela ticked Self-modify, the avatar began to say what it does, and she clicked Talk. Voice
Mode was warm (not its first start), so it answered fast - and greeted her OVER the avatar: two
voices at once. Now, from the moment Talk is pressed until Voice Mode ends, Voice Mode owns the
speakers: whatever the avatar (or the editor and terminal narration, or another Tlamatini page)
is saying stops at once, and nothing of theirs plays over her. And the avatar explains every
toolbar box you tick, not only Self-modify, in the very words Voice Mode uses.

A HEADED Chrome drives the real chat page of the SOURCE server on :8001 (never :8000), and
Shoter photographs the WHOLE desktop at every checkpoint. The microphone plays silence. The
page itself times both voices: each sentence of her own voice (Web Audio, from its start to its
stop) and each phrase of the browser voice (speechSynthesis, from its start event to its end).

  Y1  warm-up: Voice Mode starts, greets you, listens with her own voice and ends
  Y2  with Voice Mode off, the avatar says each box you tick in Voice Mode's own words, once:
      Multi-Turn, Exec report, Ask Execs, ACPX, Step-by-Step and Add internet context;
      unticking them says nothing
  Y3  you tick Add internet context, the avatar starts saying it, and you click Talk (Voice Mode
      is warm): the avatar stops at once, nothing of it starts after the click, her greeting
      never sounds with it, Voice Mode owns the speakers, and she listens
  Y4  while she says a box in her own voice: the avatar does not say that box, and a phrase
      asked of the speech engine - even a forced one - or of the avatar is muted
  Y5  control: a phrase started straight in the browser while she speaks IS caught as two
      voices at once - so Y3, Y4 and Y7 can fail
  Y6  another Tlamatini page opened while Voice Mode is on stays quiet; when Voice Mode ends,
      that page may speak again
  Y7  Angela's case: you tick Self-modify, the avatar starts saying it (in Voice Mode's words;
      the server's own "is ON" line stays in the chat, unread), and you click Talk: the avatar
      stops at once and Voice Mode greets you alone
  Y8  the boxes and Self-modify are put back as they were

Compact mode is not ticked here: turning it on unticks every Configure row (the boxes test
covers it, only when that can be undone exactly).

Run (never against :8000, the installed Tlamatini):
    set TLAMATINI_BASE_URL=http://127.0.0.1:8001
    python voice_mode_avatar_yields_visible.py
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
vm.TAG = vm.EDITION + "_avatar_yields"           # its own photos, logs and summary
vm.RUN_LOG = os.path.join(vm.WORK, "run_%s_%s.log" % (vm.TAG, vm.STAMP))
vm.LATEST_LOG = os.path.join(vm.WORK, "latest_%s.log" % vm.TAG)
with open(vm.LATEST_LOG, "w", encoding="utf-8"):
    pass                                         # this run's own latest log starts empty
RUN = 1
CUT_MS = 300             # the avatar must be quiet this soon after Talk is clicked
ACP_PATH = "/agent/agentic_control_panel/"       # another Tlamatini page with the same speech engine
SELF_MODIFY = "self-modify-enabled"
# The boxes this browser keeps for itself, in an order in which all of them can be unticked ...
BROWSER_BOXES = ("exec-report-enabled", "ask-execs-enabled", "step-by-step-enabled", "multi-turn-enabled",
                 "acpx-enabled", "internetEnabled")
# ... and in an order in which each of them can be ticked (Exec report and Ask Execs need Multi-Turn).
TICK_ORDER = ("multi-turn-enabled", "exec-report-enabled", "ask-execs-enabled", "acpx-enabled",
              "step-by-step-enabled", "internetEnabled")
NAMES = {"multi-turn-enabled": "Multi-Turn", "exec-report-enabled": "Exec report",
         "ask-execs-enabled": "Ask Execs", "acpx-enabled": "ACPX", "step-by-step-enabled": "Step-by-Step",
         "internetEnabled": "Add internet context", SELF_MODIFY: "Self-modify"}
# The server's own answer to a click on Self-modify (agent/constants.py: MSG_SELF_MODIFY_ON). It
# stays in the chat and is not read aloud: the avatar says that box in Voice Mode's words instead.
SERVER_ON_WORDS = {"en": "my self-knowledge now goes with every request",
                   "es": "ahora mi autoconocimiento va con cada solicitud"}.get(vm.EDITION, "")

# Both voices, timed by the page: her own (Web Audio sources) and the browser's (speechSynthesis).
TIMELINE_JS = r"""() => {
  if (window.__oneVoice) return true;
  const tl = window.__oneVoice = { sources: [], speech: [], clicks: [], closes: [] };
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
    try { if (event.target.closest('#voice-mode-button')) tl.clicks.push(now()); } catch (e) { /* timing only */ }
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
# Who owns the speakers, as the shared speech engine (voice_runtime.js) of a page sees it.
ENGINE_JS = r"""() => { const v = window.TLM_VOICE;
  return v ? { owner: v.owner || '', listening: !!v.listening, speaking: !!v.isSpeaking() } : null; }"""
SELF_LOCK_JS = "() => document.documentElement.getAttribute('data-tlm-self-modify') || ''"
# Something asked to speak while Voice Mode is on: the speech engine (plain or forced, as a voice
# test is) or the avatar. Reports what became of it within `wait` ms - a muted phrase settles at once.
ASK_JS = r"""async ([how, text, wait]) => {
  if (how === 'avatar') {
    const avatar = window.TlmAvatar;
    if (!avatar || typeof avatar.say !== 'function') return 'no avatar';
    return avatar.say(text, 'yields-test-' + Date.now()) ? 'balloon' : 'refused';
  }
  const engine = window.TLM_VOICE;
  if (!engine) return 'no engine';
  const asked = engine.speak(text, how === 'forced' ? { force: true } : {});
  return await Promise.race([asked, new Promise(done => setTimeout(() => done('still pending'), wait))]);
}"""
# The control: a short phrase started straight in the browser (her own female browser voice),
# past the speech engine - the way a second voice would sound over her without the fix.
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


def wait_box(page, box_id, checked, timeout):
    """Wait until a box is (and stays for a moment) ticked or unticked - the server may answer."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if bool(box(page, box_id).get("checked")) == bool(checked):
            page.wait_for_timeout(700)
            if bool(box(page, box_id).get("checked")) == bool(checked):
                return True
        page.wait_for_timeout(150)
    return False


def notices(page):
    return {item.get("id"): item.get("text") or "" for item in page.evaluate(NOTICES_JS)}


# ------------------------------------------------------------------- the voices
def times(page):
    return page.evaluate(TIMES_JS) or {}


def phrases_since(page, t0):
    return [p for p in (times(page).get("speech") or []) if p.get("queued", 0) >= t0]


def engine(page):
    return page.evaluate(ENGINE_JS) or {}


def wait_quiet(page, timeout):
    """Wait until the page's speech engine has said nothing for 600 ms."""
    start = time.time()
    quiet_since = None
    while time.time() - start < timeout:
        if engine(page).get("speaking"):
            quiet_since = None
        elif quiet_since is None:
            quiet_since = time.time()
        elif time.time() - quiet_since > 0.6:
            return True
        page.wait_for_timeout(100)
    return False


def wait_first_phrase(page, t0, timeout):
    """The first browser-voice phrase queued since t0 that began to sound."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        started = [p for p in phrases_since(page, t0) if p.get("start")]
        if started:
            return started[0]
        page.wait_for_timeout(50)
    return None


def wait_phrases_done(page, t0, timeout):
    """The browser-voice phrases queued since t0, once all of them have been said."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        phrases = phrases_since(page, t0)
        begun = [p for p in phrases if p.get("start")]
        if begun and all(p.get("end") for p in phrases) and not engine(page).get("speaking"):
            page.wait_for_timeout(500)           # a last piece may still be on its way
            again = phrases_since(page, t0)
            if len(again) == len(phrases) and not engine(page).get("speaking"):
                return again
        page.wait_for_timeout(100)
    return phrases_since(page, t0)


def wait_own_sentence(page, first_source, timeout):
    """The first sentence of her own voice (Web Audio) begun after `first_source`."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        sources = (times(page).get("sources") or [])[first_source:]
        if sources:
            return sources[0]
        page.wait_for_timeout(50)
    return None


def wait_sounding(page, first_source, timeout):
    """Wait until a sentence of hers is sounding - not the short pause between two."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if any(not s.get("end") for s in (times(page).get("sources") or [])[first_source:]):
            return True
        page.wait_for_timeout(20)
    return False


def wait_owner(page, wanted, timeout):
    deadline = time.time() + timeout
    owner = engine(page).get("owner")
    while owner != wanted and time.time() < deadline:
        page.wait_for_timeout(100)
        owner = engine(page).get("owner")
    return owner


def spans(entries, finished):
    return [{"start": e["start"], "end": e.get("end") or finished} for e in entries if e.get("start")]


def overlap_ms(own, browser):
    """How long her own voice and the browser voice sounded at the same time."""
    together = 0.0
    for mine in own:
        for theirs in browser:
            together += max(0.0, min(mine["end"], theirs["end"]) - max(mine["start"], theirs["start"]))
    return together


def covers(said, wanted, share=0.95):
    """Nearly every word she was to say is in what was said (or shown)."""
    want = vm.words(wanted)
    have = set(vm.words(said))
    return bool(want) and sum(1 for word in want if word in have) >= share * len(want)


def within(said, wanted, share=0.95):
    """Nearly every word that was said is one of the words she was to say."""
    got = vm.words(said)
    allowed = set(vm.words(wanted))
    return bool(got) and sum(1 for word in got if word in allowed) >= share * len(got)


# -------------------------------------------------------------- Voice Mode itself
def answer_offer(page):
    """Her voice files offered for download: 'not now' - this test downloads nothing."""
    overlay = page.locator(".tlmpop-overlay")
    if overlay.count() and overlay.first.is_visible():
        later = page.locator(".tlmpop-overlay .tlmpop-foot button:not(.tlmpop-btn-primary):not(.tlmpop-btn-danger)")
        say("   a dialog opened: %s" % overlay.first.inner_text().replace("\n", " ")[:160])
        if later.count():
            later.first.click()
            page.wait_for_timeout(400)


def start_voice_mode(page):
    """Click Talk and wait for her greeting. Returns (voice socket mark, greeted)."""
    mark = len(vm.EVENTS)
    started = last_note = time.time()
    page.click(vm.TALK)
    while time.time() - started < 240:
        answer_offer(page)
        stage = page.evaluate(vm.STAGE_JS)
        if vm.has_words(stage["caption"], vm.GREETING_WORDS):
            return mark, True
        if stage["state"] in ("off", "notice") and time.time() - started > 2.0:
            break
        if time.time() - last_note > 10:
            say("   ... waiting for her greeting (state %s: %s)" % (stage["state"], stage["label"]))
            last_note = time.time()
        page.wait_for_timeout(100)
    return mark, False


def end_voice_mode(page):
    if page.evaluate(vm.STATE_JS) in ("off", ""):
        return "off"
    page.bring_to_front()
    page.keyboard.press("Escape")
    off = vm.wait_state(page, ("off",), 20, "waiting for Voice Mode to end")
    wait_quiet(page, 20)
    return off


# ------------------------------------------------------------------- the run
def warm_up(page):
    say("-" * 78)
    say("Y1 - warm-up: Voice Mode starts once, so the next start is the fast one")
    mark, greeted = start_voice_mode(page)
    check("Y1 she greets you", greeted, page.evaluate(vm.STAGE_JS).get("caption"))
    state = vm.wait_state(page, ("listening",), 120, "waiting for her to finish the greeting")
    check("Y1 ... and listens", state == "listening", state)
    voice = vm.voice_of(mark, RUN)
    say("   her voice: %s" % json.dumps(voice))
    if not voice.get("engine") or voice.get("engine") == "browser":
        raise vm.EnvironmentNotReady("her own voice is not ready here (%s): this test needs her own voice"
                                     % (voice.get("engine") or "no engine"))
    info = engine(page)
    check("Y1 while Voice Mode is on it owns the speakers", info.get("owner") == "voice-mode", json.dumps(info))
    shot(page, "01_warm_up_listening")
    off = end_voice_mode(page)
    info = engine(page)
    check("Y1 when it ends it gives the speakers back", off == "off" and info.get("owner") == "",
          "%s, %s" % (off, json.dumps(info)))
    return state == "listening" and off == "off"


def avatar_says_each_box(page):
    say("-" * 78)
    say("Y2 - Voice Mode off: the avatar says each box you tick, in Voice Mode's own words")
    words_of = notices(page)
    for index, box_id in enumerate(TICK_ORDER):
        name, wanted = NAMES[box_id], words_of.get(box_id) or ""
        state = box(page, box_id)
        if not state.get("present") or not state.get("enabled") or state.get("checked"):
            check("Y2 %s can be ticked" % name, False, json.dumps(state))
            continue
        wait_quiet(page, 30)
        told_before = int((page.evaluate(STATS_JS) or {}).get("avatarBoxNotices") or 0)
        t0 = page.evaluate(NOW_JS)
        click_box(page, box_id)
        first = wait_first_phrase(page, t0, 20)
        bubble = (page.evaluate(BUBBLE_JS) or "").strip()
        if index == 0 and first:
            page.wait_for_timeout(600)
            shot(page, "02_the_avatar_explains_multi_turn")
        phrases = wait_phrases_done(page, t0, 60)
        said = " ".join(p.get("text", "") for p in phrases if p.get("start"))
        told = int((page.evaluate(STATS_JS) or {}).get("avatarBoxNotices") or 0) - told_before
        check("Y2 %s: the avatar says it in Voice Mode's words" % name, bool(first) and covers(said, wanted),
              ("'%s'" % said[:140]) if said else "no phrase of the browser voice began in 20 s")
        check("Y2 %s: ... once, and its balloon shows the same words" % name,
              told == 1 and len(vm.words(said)) <= 1.3 * len(vm.words(wanted)) and covers(bubble, wanted),
              "%d notice(s), %d of %d words, balloon '%s'"
              % (told, len(vm.words(said)), len(vm.words(wanted)), bubble[:80]))
    wait_quiet(page, 30)
    t0 = page.evaluate(NOW_JS)
    left = untick_browser_boxes(page)
    page.wait_for_timeout(1500)                  # a click settles in half a second
    begun = [p for p in phrases_since(page, t0) if p.get("start")]
    check("Y2 unticking them says nothing", not left and not begun,
          "still ticked: %s; %d phrase(s) of the browser voice" % (", ".join(left) or "none", len(begun)))


def talk_cuts_the_avatar(page, box_id, number, photo):
    """With Voice Mode off, tick `box_id`; while the avatar says it, click Talk. Returns the facts."""
    facts = {"state": None, "t0": None}
    wanted = notices(page).get(box_id) or ""
    wait_quiet(page, 60)
    t0 = page.evaluate(NOW_JS)
    facts["t0"] = t0
    click_box(page, box_id)
    first = wait_first_phrase(page, t0, 20)
    check("%s the avatar starts saying %s in Voice Mode's words" % (number, NAMES[box_id]),
          bool(first) and within(first.get("text", ""), wanted),
          ("'%s'" % first.get("text", "")[:120]) if first else "no phrase of the browser voice began in 20 s")
    if not first:
        return facts
    page.wait_for_timeout(700)                   # well into its phrase ...
    deadline = time.time() + 10                  # ... and click while a phrase sounds, not between two
    while time.time() < deadline:
        if any(p.get("start") and not p.get("end") for p in phrases_since(page, t0)):
            break
        page.wait_for_timeout(20)
    say("   clicking Talk while the avatar speaks")
    mark, greeted = start_voice_mode(page)
    info = engine(page)
    shot(page, photo)
    state = vm.wait_state(page, ("listening",), 120, "waiting for her to finish the greeting")
    page.wait_for_timeout(500)
    tl = times(page)
    finished = page.evaluate(NOW_JS)
    clicks = [c for c in (tl.get("clicks") or []) if c >= t0]
    if not clicks:
        check("%s the page saw the click on Talk" % number, False)
        return facts
    click = clicks[0]
    speech = tl.get("speech") or []
    avatar = [p for p in speech if t0 <= p.get("queued", 0) < click]
    sounding = [p for p in avatar if p.get("start") and p["start"] <= click and (not p.get("end") or p["end"] > click)]
    later = [p for p in speech if p.get("start") and p["start"] > click]
    own = [s for s in (tl.get("sources") or []) if s["start"] >= click]
    check("%s the avatar was speaking when you clicked Talk" % number, bool(sounding),
          "%d phrase(s) sounding" % len(sounding))
    delays = [(p.get("end") or finished) - click for p in sounding]
    check("%s the avatar stops at once (within %d ms)" % (number, CUT_MS),
          bool(sounding) and all(p.get("end") for p in sounding) and max(delays) <= CUT_MS,
          "%s ms after the click" % (", ".join("%.0f" % d for d in delays) or "-"))
    check("%s nothing of the browser voice starts after the click" % number, not later,
          "%d began: %s" % (len(later), [p.get("text", "")[:50] for p in later]))
    check("%s she greets you in her own voice" % number, greeted and bool(own),
          ("her voice began %.0f ms after the click" % (min(s["start"] for s in own) - click)) if own
          else "no sentence of hers")
    together = overlap_ms(spans(own, finished), spans(avatar, finished))
    check("%s the two voices never sound together" % number, bool(own) and together == 0,
          "%.0f ms together (%d sentence(s) of hers, %d phrase(s) of the avatar)" % (together, len(own), len(avatar)))
    check("%s Voice Mode owns the speakers from the click" % number, info.get("owner") == "voice-mode",
          json.dumps(info))
    check("%s she listens" % number, state == "listening", state)
    facts.update(state=state, click=click, mark=mark)
    return facts


def nothing_else_while_she_speaks(page):
    say("-" * 78)
    say("Y4 - while she says a box in her own voice, nothing else speaks")
    state = page.evaluate(vm.STATE_JS)
    if state != "listening":
        check("Y4 Voice Mode is listening", False, state)
        return state
    stats_before = page.evaluate(STATS_JS) or {}
    first_source = len(times(page).get("sources") or [])
    t0 = page.evaluate(NOW_JS)
    click_box(page, "multi-turn-enabled")
    began = wait_own_sentence(page, first_source, 30)
    check("Y4 she says Multi-Turn in her own voice", began is not None,
          "a sentence of hers began" if began else "no sentence of hers began in 30 s")
    if began is None:
        return page.evaluate(vm.STATE_JS)
    page.wait_for_timeout(600)                   # well into her sentence
    wait_sounding(page, first_source, 10)
    info = engine(page)
    plain = page.evaluate(ASK_JS, ["plain", "This phrase must not sound over her.", 1500])
    forced = page.evaluate(ASK_JS, ["forced", "Nor may a forced phrase sound over her.", 1500])
    avatar = page.evaluate(ASK_JS, ["avatar", "The avatar would like to say something.", 0])
    shot(page, "04_she_speaks_alone")
    state = vm.wait_state(page, ("listening",), 90, "waiting for her to finish the Multi-Turn words")
    page.wait_for_timeout(500)
    begun = [p for p in phrases_since(page, t0) if p.get("start")]
    stats_after = page.evaluate(STATS_JS) or {}
    told = int(stats_after.get("avatarBoxNotices") or 0) - int(stats_before.get("avatarBoxNotices") or 0)
    spoke = int(stats_after.get("boxNotices") or 0) - int(stats_before.get("boxNotices") or 0)
    check("Y4 while she speaks the speakers are hers (the microphone is not what keeps others quiet)",
          info.get("owner") == "voice-mode" and not info.get("listening"), json.dumps(info))
    check("Y4 a phrase asked of the speech engine is muted", plain == "muted", plain)
    check("Y4 ... and so is a forced one", forced == "muted", forced)
    check("Y4 the avatar's own line shows only in its balloon", avatar == "balloon", avatar)
    check("Y4 no phrase of the browser voice begins", not begun,
          "%d began: %s" % (len(begun), [p.get("text", "")[:50] for p in begun]))
    check("Y4 the avatar does not say the box she says", told == 0 and spoke >= 1,
          "%d notice(s) by the avatar, %d by her" % (told, spoke))
    return state


def control(page):
    """Proof that Y3, Y4 and Y7 can fail: a phrase started straight in the browser while she
    speaks must be caught as two voices at once."""
    say("-" * 78)
    say("Y5 - control: a phrase started straight in the browser while she speaks")
    state = page.evaluate(vm.STATE_JS)
    if state != "listening":
        check("Y5 Voice Mode is listening", False, state)
        return state
    tl = times(page)
    first_source, first_phrase = len(tl.get("sources") or []), len(tl.get("speech") or [])
    click_box(page, "acpx-enabled")
    began = wait_own_sentence(page, first_source, 30)
    check("Y5 she says ACPX in her own voice", began is not None,
          "a sentence of hers began" if began else "no sentence of hers began in 30 s")
    if began is None:
        return page.evaluate(vm.STATE_JS)
    page.wait_for_timeout(700)
    wait_sounding(page, first_source, 10)
    say("   the control phrase starts now, past the speech engine")
    page.evaluate(CONTROL_JS)
    page.wait_for_timeout(600)
    shot(page, "05_control_two_voices")
    state = vm.wait_state(page, ("listening",), 90, "waiting for her to finish the ACPX words")
    page.wait_for_timeout(1500)
    tl = times(page)
    finished = page.evaluate(NOW_JS)
    own = spans((tl.get("sources") or [])[first_source:], finished)
    browser = spans((tl.get("speech") or [])[first_phrase:], finished)
    together = overlap_ms(own, browser)
    check("Y5 the timer catches two voices at once when they really happen", together > 0,
          "%.0f ms together (%d sentence(s) of hers, %d phrase(s) of the browser voice)"
          % (together, len(own), len(browser)))
    return state


def other_page(page):
    say("-" * 78)
    say("Y6 - another Tlamatini page while Voice Mode is on")
    state = page.evaluate(vm.STATE_JS)
    if state != "listening":
        check("Y6 Voice Mode is listening", False, state)
        return
    other = page.context.new_page()
    try:
        other.set_default_timeout(C.NAV_TIMEOUT_MS)
        other.goto(C.BASE_URL + ACP_PATH)
        other.wait_for_function("() => !!window.TLM_VOICE", timeout=60000)
        other.evaluate(TIMELINE_JS)
        owner = wait_owner(other, "elsewhere", 10)
        check("Y6 the other page knows Voice Mode owns the speakers", owner == "elsewhere", repr(owner))
        t0 = other.evaluate(NOW_JS)
        asked = other.evaluate(ASK_JS, ["plain", "This is the other page speaking.", 1500])
        other.wait_for_timeout(1000)
        shot(other, "06_the_other_page_stays_quiet")
        begun = [p for p in phrases_since(other, t0) if p.get("start")]
        check("Y6 a phrase asked there is muted", asked == "muted" and not begun,
              "%s, %d phrase(s) began" % (asked, len(begun)))
        off = end_voice_mode(page)
        check("Y6 Voice Mode ends", off == "off", off)
        owner = wait_owner(other, "", 10)
        check("Y6 the other page gets the speakers back", owner == "", repr(owner))
        t1 = other.evaluate(NOW_JS)
        other.evaluate(ASK_JS, ["plain", "Now the other page may speak again.", 50])
        first = wait_first_phrase(other, t1, 20)
        shot(other, "07_the_other_page_speaks_again")
        check("Y6 ... and its phrase is spoken", bool(first),
              ("'%s'" % first.get("text", "")[:60]) if first else "no phrase began in 20 s")
        wait_quiet(other, 20)
    finally:
        try:
            other.close()
        except Exception:                           # noqa: BLE001
            pass
        page.bring_to_front()


def angelas_case(page, context):
    say("-" * 78)
    say("Y7 - Angela's case: tick Self-modify, the avatar starts saying it, and click Talk")
    state = box(page, SELF_MODIFY)
    lock = page.evaluate(SELF_LOCK_JS)
    if not state.get("present") or lock == "locked" or not state.get("enabled"):
        check("Y7 Self-modify can be ticked with this model", False,
              "%s, lock %s" % (json.dumps(state), lock or "none"))
        return
    if state.get("checked"):
        say("   Self-modify is on: unticking it first (the server answers that it is off)")
        wait_quiet(page, 60)
        click_box(page, SELF_MODIFY)
        if not wait_box(page, SELF_MODIFY, False, 15):
            check("Y7 Self-modify could be turned off before the test", False, json.dumps(box(page, SELF_MODIFY)))
            return
        page.wait_for_timeout(1500)              # the server's "is OFF" line arrives and is read
        wait_quiet(page, 60)
    cards_before = len(vm.cards(page))
    facts = talk_cuts_the_avatar(page, SELF_MODIFY, "Y7", "08_angelas_case_talk_cuts_the_avatar")
    if facts.get("t0") is None:
        return
    check("Y7 the server switched Self-modify on", wait_box(page, SELF_MODIFY, True, 10),
          json.dumps(box(page, SELF_MODIFY)))
    lines = [c for c in vm.cards(page)[cards_before:]
             if c.get("bot") and vm.has_words(c.get("text"), [SERVER_ON_WORDS])]
    spoken = [p for p in phrases_since(page, facts["t0"]) if vm.has_words(p.get("text", ""), [SERVER_ON_WORDS])]
    check("Y7 the server's 'is ON' line stays in the chat, unread", bool(lines) and not spoken,
          "%d line(s) in the chat, %d read aloud" % (len(lines), len(spoken)))
    end_voice_mode(page)


def run_yields(page, context):
    page.evaluate(TIMELINE_JS)
    left = untick_browser_boxes(page)
    check("Y0 the boxes this browser keeps start unticked", not left, ", ".join(left))
    self0 = box(page, SELF_MODIFY)
    context["self_modify_was"] = self0.get("checked") if self0.get("present") else None
    say("   Self-modify: %s (lock: %s)" % (json.dumps(self0), page.evaluate(SELF_LOCK_JS) or "none"))
    context["ready"] = True
    wait_quiet(page, 30)
    shot(page, "00_ready")
    if not warm_up(page):
        return

    avatar_says_each_box(page)

    say("-" * 78)
    say("Y3 - you tick Add internet context, the avatar starts saying it, and you click Talk")
    facts = talk_cuts_the_avatar(page, "internetEnabled", "Y3", "03_talk_cuts_the_avatar")
    if facts.get("state") == "listening":
        nothing_else_while_she_speaks(page)
        control(page)
        other_page(page)
    end_voice_mode(page)
    left = untick_browser_boxes(page)
    check("Y6 the boxes are unticked before Angela's case", not left, ", ".join(left))

    angelas_case(page, context)


def put_back(page, context):
    say("-" * 78)
    say("Y8 - everything as it was")
    end_voice_mode(page)
    left = untick_browser_boxes(page)
    check("Y8 the boxes this browser keeps are unticked again", not left, ", ".join(left))
    was = context.get("self_modify_was")
    if was is not None:
        now = box(page, SELF_MODIFY)
        if bool(now.get("checked")) != bool(was) and now.get("enabled"):
            wait_quiet(page, 60)
            click_box(page, SELF_MODIFY)
            wait_box(page, SELF_MODIFY, bool(was), 15)
        check("Y8 Self-modify is as it was (%s)" % ("on" if was else "off"),
              bool(box(page, SELF_MODIFY).get("checked")) == bool(was), json.dumps(box(page, SELF_MODIFY)))
    wait_quiet(page, 60)
    shot(page, "09_everything_as_it_was")


def main():
    say("=" * 78)
    say("VOICE MODE OWNS THE SPEAKERS - THE AVATAR YIELDS - VISIBLE E2E (%s)   Angela Lopez Mendoza"
        % vm.EDITION.upper())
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
    silent = os.path.join(vm.FIX, "silence_avatar_yields.wav")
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
                run_yields(page, context)
            finally:
                if context.get("ready"):
                    put_back(page, context)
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
