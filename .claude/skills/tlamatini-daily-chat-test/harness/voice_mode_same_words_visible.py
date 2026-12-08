# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Every toolbar box, said the same way by both voices (Angela, 2026-12-07) - VISIBLE E2E.

Angela: "both must say exactly the same but in its corresponding voice generation's nature".
With Voice Mode off, the avatar says a ticked box with the browser voice; with Voice Mode on, she
says it in her own rendered voice. The same words in both, each voice in its own way - and
unticking a box says nothing in either.

A HEADED Chrome drives the real chat page of the SOURCE server on :8001 (never :8000), and Shoter
photographs the WHOLE desktop at every checkpoint, this test's Chrome brought to the front first;
a photo that does not show the page is a failed check. The microphone plays silence, so only she
speaks.

  S0  ready: the boxes this browser keeps start unticked; Compact mode, Self-modify and the
      Configure rows are noted (Compact mode is tested only when it is off, not locked and every
      row is ticked: turning it off again ticks every row)
  S1  Voice Mode off - every box ticked with a real click: the avatar says the box's words, all of
      them and nothing else, once, and its balloon shows them; for Compact mode and Self-modify the
      server's own "is ON" line stays in the chat, unread
  S2  Voice Mode off - every box unticked: nothing is said; for Compact mode and Self-modify the
      server's own "is OFF" line stays in the chat, unread
  S3  Voice Mode on - every box ticked: she says the box's words once, in her own voice, and
      listens again
  S4  both voices said every box in exactly the same words, word for word; control: the same
      comparison does tell two different boxes apart
  S5  Voice Mode on - every box unticked: nothing is said
  S6  everything as it was: Voice Mode off, the boxes unticked, Compact mode off, Self-modify as it
      was, every Configure row as it was

Run (never against :8000, the installed Tlamatini):
    set TLAMATINI_BASE_URL=http://127.0.0.1:8001
    python voice_mode_same_words_visible.py
Exit codes as voice_mode_visible.py: 0 all passed, 1 failures, 4 environment not ready.
"""
from __future__ import annotations

import json
import os
import sqlite3
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import voice_mode_visible as vm                  # noqa: E402

from playwright.sync_api import sync_playwright  # noqa: E402

C = vm.C
say, check = vm.say, vm.check
vm.TAG = vm.EDITION + "_same_words"              # its own photos, logs and summary
vm.RUN_LOG = os.path.join(vm.WORK, "run_%s_%s.log" % (vm.TAG, vm.STAMP))
vm.LATEST_LOG = os.path.join(vm.WORK, "latest_%s.log" % vm.TAG)
with open(vm.LATEST_LOG, "w", encoding="utf-8"):
    pass                                         # this run's own latest log starts empty
RUN = 1
DB = os.path.join(vm.REPO, "Tlamatini", "db.sqlite3")
SKIPPED = []                                     # (box, why): named at the end, never counted as passed

COMPACT, SELF_MODIFY = "compact-mode-enabled", "self-modify-enabled"
SERVER_BOXES = (COMPACT, SELF_MODIFY)            # the server keeps them, for every chat
# Every box, in an order in which each one can be ticked (Exec report and Ask Execs need Multi-Turn) ...
TICKS = ("multi-turn-enabled", "exec-report-enabled", "ask-execs-enabled", "acpx-enabled",
         "step-by-step-enabled", COMPACT, SELF_MODIFY, "internetEnabled")
# ... and in an order in which each one can be unticked (Step-by-Step holds Multi-Turn on).
UNTICKS = ("exec-report-enabled", "ask-execs-enabled", "step-by-step-enabled", "multi-turn-enabled",
           "acpx-enabled", "internetEnabled", COMPACT, SELF_MODIFY)
BROWSER_BOXES = tuple(b for b in UNTICKS if b not in SERVER_BOXES)
NAMES = {"multi-turn-enabled": "Multi-Turn", "exec-report-enabled": "Exec report",
         "ask-execs-enabled": "Ask Execs", "acpx-enabled": "ACPX", "step-by-step-enabled": "Step-by-Step",
         COMPACT: "Compact mode", SELF_MODIFY: "Self-modify", "internetEnabled": "Add internet context"}
# The server's own answer to a click on Compact mode or Self-modify (agent/constants.py: MSG_COMPACT_ON
# and _OFF, MSG_SELF_MODIFY_ON and _OFF). It stays in the chat: neither voice reads it aloud.
SERVER_LINES = {
    "en": {(COMPACT, True): "I unticked every MCP, tool, agent and skill except",
           (COMPACT, False): "I ticked every MCP, tool, agent and skill again",
           (SELF_MODIFY, True): "my self-knowledge now goes with every request",
           (SELF_MODIFY, False): "I no longer receive my self-knowledge"},
    "es": {(COMPACT, True): "desmarqué todos los MCPs, tools, agents y skills excepto",
           (COMPACT, False): "volví a marcar todos los MCPs, tools, agents y skills",
           (SELF_MODIFY, True): "ahora mi autoconocimiento va con cada solicitud",
           (SELF_MODIFY, False): "ya no recibo mi autoconocimiento"},
}.get(vm.EDITION, {})

# Every phrase of the browser voice (speechSynthesis), as the page itself hands it over.
SPEECH_JS = r"""() => {
  if (window.__sameWords) return true;
  const tl = window.__sameWords = { speech: [] };
  const now = () => performance.now();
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
  return true;
}"""
TIMES_JS = "() => window.__sameWords || null"
NOW_JS = "() => performance.now()"
STATS_JS = "() => (window.TlmVoiceMode && window.TlmVoiceMode.stats && window.TlmVoiceMode.stats()) || {}"
NOTICES_JS = ("() => (window.TlmVoiceMode && window.TlmVoiceMode.boxNotices"
              " && window.TlmVoiceMode.boxNotices()) || []")
BOX_JS = r"""id => { const b = document.getElementById(id);
  return { present: !!b, checked: !!(b && b.checked), enabled: !!(b && !b.disabled) }; }"""
BUBBLE_JS = "() => { const b = document.getElementById('tlm-avatar-bubble'); return b ? b.textContent : ''; }"
ENGINE_JS = r"""() => { const v = window.TLM_VOICE;
  return v ? { owner: v.owner || '', speaking: !!v.isSpeaking() } : null; }"""
LOCKS_JS = r"""() => ({
  compact: !!(window.TlmModelCapacity && window.TlmModelCapacity.isLocked && window.TlmModelCapacity.isLocked()),
  selfModify: !!(window.TlmSelfModify && window.TlmSelfModify.isLocked && window.TlmSelfModify.isLocked()) })"""


# ------------------------------------------------------------------- the boxes
def box(page, box_id):
    return page.evaluate(BOX_JS, box_id) or {}


def click_box(page, box_id):
    """A real click on the box's label, as a person ticks it."""
    page.click('label[for="%s"]' % box_id)
    page.wait_for_timeout(300)


def wait_box(page, box_id, checked, timeout=20):
    """Wait until a box is (and stays for a moment) ticked or unticked - the server may answer."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if bool(box(page, box_id).get("checked")) == bool(checked):
            page.wait_for_timeout(700)
            if bool(box(page, box_id).get("checked")) == bool(checked):
                return True
        page.wait_for_timeout(150)
    return False


def untick_browser_boxes(page):
    """Untick the boxes this browser keeps (Exec report and Ask Execs only while Multi-Turn is on)."""
    held = box(page, "exec-report-enabled").get("checked") or box(page, "ask-execs-enabled").get("checked")
    if held and not box(page, "multi-turn-enabled").get("checked"):
        click_box(page, "multi-turn-enabled")
    for box_id in BROWSER_BOXES:
        state = box(page, box_id)
        if state.get("checked") and state.get("enabled"):
            click_box(page, box_id)
    return [NAMES[b] for b in BROWSER_BOXES if box(page, b).get("checked")]


def configure_rows():
    """Every Configure row (MCPs, tools, agents, skills) as the server keeps it - read only."""
    rows = {}
    try:
        db = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True, timeout=10)
        try:
            for table, name, value in (("agent_mcp", "mcpName", "mcpContent"),
                                       ("agent_tool", "toolName", "toolContent"),
                                       ("agent_agent", "agentName", "agentContent"),
                                       ("agent_skill", "name", "enabled")):
                for key, val in db.execute("SELECT %s, %s FROM %s" % (name, value, table)):
                    rows["%s %s" % (table[6:], key)] = str(val).strip().lower() in ("true", "1")
        finally:
            db.close()
    except sqlite3.Error as exc:
        say("   (the Configure rows could not be read: %s)" % exc)
        return None
    return rows


def unticked(rows):
    return sorted(name for name, on in (rows or {}).items() if not on)


def photo(page, name, number):
    """Shoter photographs the whole desktop; a photo that does not show this page is a failure."""
    vm.shot(page, name)
    focused = bool(vm.PHOTOS) and bool(vm.PHOTOS[-1][2])
    check("%s the photo shows this test's page in front" % number, focused,
          vm.PHOTOS[-1][1] if vm.PHOTOS else "no photo")


# ------------------------------------------------------- the browser voice (the avatar)
def phrases_since(page, t0):
    return [p for p in ((page.evaluate(TIMES_JS) or {}).get("speech") or []) if p.get("queued", 0) >= t0]


def speaking(page):
    return bool((page.evaluate(ENGINE_JS) or {}).get("speaking"))


def wait_quiet(page, timeout):
    """Wait until the page's speech engine has said nothing for 600 ms."""
    start = time.time()
    quiet_since = None
    while time.time() - start < timeout:
        if speaking(page):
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
        if begun and all(p.get("end") for p in phrases) and not speaking(page):
            page.wait_for_timeout(500)           # a last piece may still be on its way
            again = phrases_since(page, t0)
            if len(again) == len(phrases) and not speaking(page):
                return again
        page.wait_for_timeout(100)
    return phrases_since(page, t0)


def covers(said, wanted, share=0.95):
    """Nearly every word she was to say is in what was said (or shown)."""
    want = vm.words(wanted)
    have = set(vm.words(said))
    return bool(want) and sum(1 for word in want if word in have) >= share * len(want)


# ------------------------------------------------------- her own voice (Voice Mode)
def events(mark, kind=None, turn=None):
    found = []
    for _, run, data in vm.EVENTS[mark:]:
        if run != RUN or (kind and data.get("event") != kind):
            continue
        if turn is not None and data.get("turn_id") != turn:
            continue
        found.append(data)
    return found


def notices_since(mark):
    """Her notices since mark, from the voice socket: [(turn, the words she said)]."""
    said = []
    for start in events(mark, "answer_start"):
        if start.get("kind") == "notice":
            turn = start.get("turn_id")
            said.append((turn, " ".join(str(d.get("text", "")) for d in events(mark, "sentence", turn))))
    return said


def answer_offer(page):
    """Her voice files offered for download: 'not now' - this test downloads nothing."""
    overlay = page.locator(".tlmpop-overlay")
    if overlay.count() and overlay.first.is_visible():
        later = page.locator(".tlmpop-overlay .tlmpop-foot button"
                             ":not(.tlmpop-btn-primary):not(.tlmpop-btn-danger)")
        say("   a dialog opened: %s" % overlay.first.inner_text().replace("\n", " ")[:160])
        if later.count():
            later.first.click()
            page.wait_for_timeout(400)


def start_voice_mode(page):
    """Click Talk and wait for her greeting."""
    started = last_note = time.time()
    page.click(vm.TALK)
    while time.time() - started < 240:
        answer_offer(page)
        stage = page.evaluate(vm.STAGE_JS)
        if vm.has_words(stage["caption"], vm.GREETING_WORDS):
            return True
        if stage["state"] in ("off", "notice") and time.time() - started > 2.0:
            return False
        if time.time() - last_note > 10:
            say("   ... waiting for her greeting (state %s: %s)" % (stage["state"], stage["label"]))
            last_note = time.time()
        page.wait_for_timeout(100)
    return False


def server_line(page, cards_before, t0, box_id, on):
    """The server's own answer to a click on Compact mode or Self-modify: (in the chat, read aloud)."""
    wanted = SERVER_LINES.get((box_id, on), "")
    lines, deadline = [], time.time() + 10
    while wanted and time.time() < deadline:
        lines = [c for c in vm.cards(page)[cards_before:]
                 if c.get("bot") and vm.has_words(c.get("text"), [wanted])]
        if lines:
            break
        page.wait_for_timeout(250)
    spoken = [p for p in phrases_since(page, t0) if p.get("start") and vm.has_words(p.get("text", ""), [wanted])]
    return len(lines), len(spoken)


def first_difference(one, other):
    for index, (a, b) in enumerate(zip(one, other)):
        if a != b:
            return index
    return min(len(one), len(other))


# ------------------------------------------------------------------- the run
def ready(page, context):
    say("-" * 78)
    say("S0 - ready")
    page.evaluate(SPEECH_JS)
    words_of = {item.get("id"): item.get("text") or "" for item in page.evaluate(NOTICES_JS)}
    missing = [NAMES[b] for b in TICKS if not words_of.get(b)]
    check("S0 the page has the words of all eight boxes", not missing, ", ".join(missing))
    if missing:
        raise vm.EnvironmentNotReady("this page has no words for the boxes (is the new voice_mode.js served?)")
    locks = page.evaluate(LOCKS_JS) or {}
    compact0, self0 = box(page, COMPACT), box(page, SELF_MODIFY)
    rows_before = configure_rows()
    say("   Compact mode %s%s, Self-modify %s%s; Configure rows unticked: %s"
        % ("on" if compact0.get("checked") else "off", " (locked)" if locks.get("compact") else "",
           ("on" if self0.get("checked") else "off") if self0.get("present") else "absent",
           " (locked)" if locks.get("selfModify") else "",
           "unknown" if rows_before is None else (", ".join(unticked(rows_before)[:12]) or "none")))
    skip = context["skip"]
    context.update(words=words_of, rows_before=rows_before, self0=self0, ready=True)
    if locks.get("compact"):
        skip[COMPACT] = "Compact mode is locked on for this model"
    elif compact0.get("checked"):
        skip[COMPACT] = "Compact mode was already on, so your Configure rows are left alone"
    elif rows_before is None:
        skip[COMPACT] = "the Configure rows could not be read"
    elif unticked(rows_before):
        skip[COMPACT] = "some Configure rows are unticked, and turning Compact mode off would tick them"
    if not self0.get("present"):
        skip[SELF_MODIFY] = "this build has no Self-modify box"
    elif locks.get("selfModify"):
        skip[SELF_MODIFY] = "this model cannot hold her self-knowledge (Self-modify is locked off)"
    left = untick_browser_boxes(page)
    check("S0 the boxes this browser keeps start unticked", not left, ", ".join(left))
    if SELF_MODIFY not in skip and box(page, SELF_MODIFY).get("checked"):
        wait_quiet(page, 30)
        click_box(page, SELF_MODIFY)                # off for now, so the test can tick it
        if not wait_box(page, SELF_MODIFY, False):
            skip[SELF_MODIFY] = "Self-modify could not be turned off before the test"
    for box_id, why in skip.items():
        SKIPPED.append((NAMES[box_id], why))
        say("   NOT TESTED %s: %s" % (NAMES[box_id], why))
    wait_quiet(page, 30)
    photo(page, "00_ready", "S0")


def avatar_ticks(page, context):
    say("-" * 78)
    say("S1 - Voice Mode off: the avatar says every box you tick, with the browser voice")
    for number, box_id in enumerate(TICKS, 1):
        if box_id in context["skip"]:
            continue
        name, wanted, tag = NAMES[box_id], context["words"][box_id], "S1.%d" % number
        state = box(page, box_id)
        if state.get("checked") or not state.get("enabled"):
            check("%s %s can be ticked" % (tag, name), False, json.dumps(state))
            continue
        wait_quiet(page, 60)
        told_before = int((page.evaluate(STATS_JS) or {}).get("avatarBoxNotices") or 0)
        cards_before = len(vm.cards(page))
        t0 = page.evaluate(NOW_JS)
        click_box(page, box_id)
        if box_id in SERVER_BOXES:
            check("%s %s: the server switched it on" % (tag, name), wait_box(page, box_id, True))
        first = wait_first_phrase(page, t0, 20)
        bubble = (page.evaluate(BUBBLE_JS) or "").strip()
        if first and (number == 1 or box_id in SERVER_BOXES):
            page.wait_for_timeout(600)
            photo(page, "01_%d_the_avatar_says_%s" % (number, box_id), tag)
        phrases = wait_phrases_done(page, t0, 120)
        text = " ".join(p.get("text", "") for p in phrases if p.get("start"))
        told = int((page.evaluate(STATS_JS) or {}).get("avatarBoxNotices") or 0) - told_before
        context["avatar"][box_id] = text
        have, want = vm.words(text), vm.words(wanted)
        check("%s %s: the avatar says the box's words - all of them, nothing else" % (tag, name),
              bool(first) and have == want,
              ("%d of %d words: '%s'" % (len(have), len(want), text[:120])) if text
              else "no phrase of the browser voice began in 20 s")
        check("%s %s: ... once, and its balloon shows them" % (tag, name),
              told == 1 and covers(bubble, wanted), "%d notice(s), balloon '%s'" % (told, bubble[:80]))
        if box_id in SERVER_BOXES:
            lines, spoken = server_line(page, cards_before, t0, box_id, True)
            check("%s %s: the server's own 'is ON' line stays in the chat, unread" % (tag, name),
                  lines and not spoken, "%d line(s) in the chat, %d read aloud" % (lines, spoken))


def avatar_unticks(page, context):
    say("-" * 78)
    say("S2 - Voice Mode off: unticking a box says nothing")
    for box_id in UNTICKS:
        if box_id in context["skip"] or not box(page, box_id).get("checked"):
            continue
        name = NAMES[box_id]
        wait_quiet(page, 60)
        cards_before = len(vm.cards(page))
        t0 = page.evaluate(NOW_JS)
        click_box(page, box_id)
        off = wait_box(page, box_id, False)
        page.wait_for_timeout(2500)              # a click settles in half a second; the server answers too
        begun = [p for p in phrases_since(page, t0) if p.get("start")]
        check("S2 unticking %s says nothing" % name, off and not begun,
              "%s; %d phrase(s) of the browser voice%s"
              % ("unticked" if off else "STILL TICKED", len(begun),
                 (": '%s'" % begun[0].get("text", "")[:90]) if begun else ""))
        if box_id in SERVER_BOXES:
            lines, spoken = server_line(page, cards_before, t0, box_id, False)
            check("S2 %s: the server's own 'is OFF' line stays in the chat, unread" % name,
                  lines and not spoken, "%d line(s) in the chat, %d read aloud" % (lines, spoken))
            if box_id == COMPACT:
                photo(page, "02_unticking_compact_mode_the_avatar_says_nothing", "S2")


def voice_mode_ticks(page, context):
    say("-" * 78)
    say("S3 - Voice Mode on: she says every box you tick, in her own voice")
    mark = len(vm.EVENTS)
    greeted = start_voice_mode(page)
    check("S3 she greets you", greeted, page.evaluate(vm.STAGE_JS).get("caption"))
    state = vm.wait_state(page, ("listening",), 120, "waiting for her to finish the greeting")
    check("S3 ... and listens", state == "listening", state)
    voice = vm.voice_of(mark, RUN)
    say("   her voice: %s" % json.dumps(voice))
    if not voice.get("engine") or voice.get("engine") == "browser":
        raise vm.EnvironmentNotReady("her own voice is not ready here (%s): this test needs it"
                                     % (voice.get("engine") or "no engine"))
    photo(page, "03_voice_mode_listens", "S3")
    if state != "listening":
        return
    for number, box_id in enumerate(TICKS, 1):
        if box_id in context["skip"]:
            continue
        name, wanted, tag = NAMES[box_id], context["words"][box_id], "S3.%d" % number
        state = box(page, box_id)
        if state.get("checked") or not state.get("enabled"):
            check("%s %s can be ticked" % (tag, name), False, json.dumps(state))
            continue
        mark = len(vm.EVENTS)
        heard_before = len(vm.spoken(page))
        cards_before = len(vm.cards(page))
        t0 = page.evaluate(NOW_JS)
        click_box(page, box_id)
        if box_id in SERVER_BOXES:
            check("%s %s: the server switched it on" % (tag, name), wait_box(page, box_id, True))
        started = last_note = time.time()
        photographed = finished = False
        while time.time() - started < 90:
            notes = notices_since(mark)
            if notes and not photographed and (number == 1 or box_id in SERVER_BOXES):
                page.wait_for_timeout(1200)      # her voice is under way: photograph it
                photo(page, "03_%d_she_says_%s" % (number, box_id), tag)
                photographed = True
                continue
            if notes and events(mark, "answer_done", notes[0][0]) and page.evaluate(vm.STATE_JS) == "listening":
                finished = True
                break
            if time.time() - last_note > 10:
                say("   ... waiting for the %s words (state %s)" % (name, page.evaluate(vm.STATE_JS)))
                last_note = time.time()
            page.wait_for_timeout(150)
        page.wait_for_timeout(1500)              # nothing else may follow
        notes = notices_since(mark)
        text = notes[0][1] if notes else ""
        context["voice_mode"][box_id] = text
        have, want = vm.words(text), vm.words(wanted)
        check("%s %s: she says the box's words once - all of them, nothing else" % (tag, name),
              len(notes) == 1 and have == want,
              "%d notice(s); %d of %d words: '%s'" % (len(notes), len(have), len(want), text[:120]))
        mine = [u for u in vm.spoken(page)[heard_before:] if u.get("neural")]
        check("%s %s: in her own voice" % (tag, name), bool(mine), "%d sentence(s) played" % len(mine))
        check("%s %s: then she listens again" % (tag, name), finished, page.evaluate(vm.STATE_JS))
        if box_id in SERVER_BOXES:
            lines, spoken = server_line(page, cards_before, t0, box_id, True)
            check("%s %s: the server's own 'is ON' line stays in the chat, unread" % (tag, name),
                  lines and not spoken, "%d line(s) in the chat, %d read aloud" % (lines, spoken))


def compare(context):
    say("-" * 78)
    say("S4 - the two voices, word for word")
    avatar, voice_mode = context["avatar"], context["voice_mode"]
    compared = [b for b in TICKS if b in avatar and b in voice_mode]
    for box_id in compared:
        one, other = vm.words(avatar[box_id]), vm.words(voice_mode[box_id])
        at = first_difference(one, other)
        check("S4 %s: both voices said exactly the same words" % NAMES[box_id], bool(one) and one == other,
              ("%d words each" % len(one)) if one == other else
              "the avatar %d words, Voice Mode %d; word %d: the avatar '%s', Voice Mode '%s'"
              % (len(one), len(other), at + 1, (one[at:at + 1] or ["-"])[0], (other[at:at + 1] or ["-"])[0]))
    check("S4 every box was said by both voices", len(compared) + len(context["skip"]) == len(TICKS),
          "compared %d, not tested %d, of %d" % (len(compared), len(context["skip"]), len(TICKS)))
    if len(compared) >= 2:
        one, other = compared[0], compared[1]
        check("S4 control: the same comparison tells %s from %s" % (NAMES[one], NAMES[other]),
              vm.words(avatar[one]) != vm.words(voice_mode[other]))


def voice_mode_unticks(page, context):
    say("-" * 78)
    say("S5 - Voice Mode on: unticking a box says nothing")
    for box_id in UNTICKS:
        if box_id in context["skip"] or not box(page, box_id).get("checked"):
            continue
        name = NAMES[box_id]
        mark = len(vm.EVENTS)
        cards_before = len(vm.cards(page))
        t0 = page.evaluate(NOW_JS)
        click_box(page, box_id)
        off = wait_box(page, box_id, False)
        page.wait_for_timeout(3000)              # a click settles in half a second; the server answers too
        notes = notices_since(mark)
        begun = [p for p in phrases_since(page, t0) if p.get("start")]
        state = page.evaluate(vm.STATE_JS)
        check("S5 unticking %s says nothing" % name, off and not notes and not begun and state == "listening",
              "%s; %d notice(s) of hers, %d phrase(s) of the browser voice, state %s"
              % ("unticked" if off else "STILL TICKED", len(notes), len(begun), state))
        if box_id in SERVER_BOXES:
            lines, spoken = server_line(page, cards_before, t0, box_id, False)
            check("S5 %s: the server's own 'is OFF' line stays in the chat, unread" % name,
                  lines and not spoken, "%d line(s) in the chat, %d read aloud" % (lines, spoken))
            if box_id == COMPACT:
                photo(page, "05_unticking_compact_mode_she_says_nothing", "S5")


def run(page, context):
    ready(page, context)
    avatar_ticks(page, context)
    avatar_unticks(page, context)
    voice_mode_ticks(page, context)
    compare(context)
    if page.evaluate(vm.STATE_JS) == "listening":
        voice_mode_unticks(page, context)


def put_back(page, context):
    say("-" * 78)
    say("S6 - everything as it was")
    if page.evaluate(vm.STATE_JS) not in ("off", ""):
        page.bring_to_front()
        page.keyboard.press("Escape")
        vm.wait_state(page, ("off",), 20)
    wait_quiet(page, 30)
    left = untick_browser_boxes(page)
    check("S6 the boxes this browser keeps are unticked again", not left, ", ".join(left))
    skip = context.get("skip", {})
    if COMPACT not in skip:
        if box(page, COMPACT).get("checked"):
            click_box(page, COMPACT)
            wait_box(page, COMPACT, False)
        check("S6 Compact mode is off again", not box(page, COMPACT).get("checked"))
    self0 = context.get("self0") or {}
    if self0.get("present"):
        was = bool(self0.get("checked"))
        if bool(box(page, SELF_MODIFY).get("checked")) != was and box(page, SELF_MODIFY).get("enabled"):
            wait_quiet(page, 30)
            click_box(page, SELF_MODIFY)
            wait_box(page, SELF_MODIFY, was)
        check("S6 Self-modify is as it was (%s)" % ("on" if was else "off"),
              bool(box(page, SELF_MODIFY).get("checked")) == was)
    rows_before = context.get("rows_before")
    if rows_before is not None:
        rows_after = configure_rows()
        deadline = time.time() + 20
        while rows_after != rows_before and time.time() < deadline:
            page.wait_for_timeout(1000)
            rows_after = configure_rows()
        rows_after = rows_after or {}
        changed = sorted(k for k in set(rows_before) | set(rows_after) if rows_before.get(k) != rows_after.get(k))
        check("S6 every Configure row is as it was", not changed, ", ".join(changed[:12]))
    wait_quiet(page, 60)
    photo(page, "06_everything_as_it_was", "S6")


def main():
    say("=" * 78)
    say("EVERY BOX, THE SAME WORDS IN BOTH VOICES - VISIBLE E2E (%s)   Angela Lopez Mendoza"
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
    silent = os.path.join(vm.FIX, "silence_same_words.wav")
    vm.write_wav(silent, [vm.silence(900)])
    # A server that is already running may be another edition's, or serve old code: start a fresh one.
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
                vm.shot(page, "00_chat_not_ready")
                raise vm.EnvironmentNotReady(problem)
            context = {"skip": {}, "avatar": {}, "voice_mode": {}}
            try:
                run(page, context)
            finally:
                if context.get("ready"):
                    put_back(page, context)
        finally:
            browser.close()
    for name, why in SKIPPED:
        say("NOT TESTED (named, not counted as passed): %s - %s" % (name, why))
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
