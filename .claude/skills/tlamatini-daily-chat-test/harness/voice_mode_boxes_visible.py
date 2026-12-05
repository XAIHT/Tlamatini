# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode - her toolbar's boxes said aloud (Angela, 2026-12-05) - VISIBLE E2E.

A HEADED Chrome drives the real chat page of the SOURCE server on :8001 (never the installed
Tlamatini on :8000), and Shoter photographs the WHOLE desktop at every checkpoint. The
microphone plays silence, so only she speaks. The same file runs in both editions: her words
for each box come from the page itself (TlmVoiceMode.boxNotices()).

  B1  Voice Mode starts: she greets you and listens
  B2  each toolbar box ticked with a real click while she listens - Multi-Turn, Exec report,
      Ask Execs, ACPX, Step-by-Step, Compact mode, Self-modify and Add internet context: its
      words appear in the captions, she says exactly those words once, in her own voice (the
      voice socket and the server log agree), and she listens again
  B3  unticking a box says nothing
  B4  a new session with boxes already ticked: after her greeting she says the Multi-Turn
      words, and nothing about the other boxes
  B5  every box is put back as it was, and the Configure rows are as they were

Compact mode and Self-modify live on the server, for every chat. Compact mode is tested only
when it is off, not locked, and every Configure row is ticked (turning it off again ticks
every row); Self-modify only when the model can hold it. A box that cannot be tested is
named at the end, with the reason - never counted as passed.

Run (never against :8000, the installed Tlamatini):
    set TLAMATINI_BASE_URL=http://127.0.0.1:8001
    python voice_mode_boxes_visible.py
Exit codes as voice_mode_visible.py: 0 all passed, 1 failures, 4 environment not ready.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import voice_mode_visible as vm                  # noqa: E402

from playwright.sync_api import sync_playwright  # noqa: E402

C = vm.C
say, check, shot = vm.say, vm.check, vm.shot
vm.TAG = vm.EDITION + "_boxes"                   # its own photos, logs and summary
vm.RUN_LOG = os.path.join(vm.WORK, "run_%s_%s.log" % (vm.TAG, vm.STAMP))
vm.LATEST_LOG = os.path.join(vm.WORK, "latest_%s.log" % vm.TAG)
with open(vm.LATEST_LOG, "w", encoding="utf-8"):
    pass                                         # this run's own latest log starts empty
RUN = 1
DB = os.path.join(vm.REPO, "Tlamatini", "db.sqlite3")
SKIPPED = []                                     # (box, why): named at the end, never counted as passed

# The order the test ticks them: Exec report and Ask Execs work only with Multi-Turn on.
TICKS = ("multi-turn-enabled", "exec-report-enabled", "ask-execs-enabled", "acpx-enabled",
         "step-by-step-enabled", "compact-mode-enabled", "self-modify-enabled", "internetEnabled")
NAMES = {"multi-turn-enabled": "Multi-Turn", "exec-report-enabled": "Exec report",
         "ask-execs-enabled": "Ask Execs", "acpx-enabled": "ACPX", "step-by-step-enabled": "Step-by-Step",
         "compact-mode-enabled": "Compact mode", "self-modify-enabled": "Self-modify",
         "internetEnabled": "Add internet context"}
# The boxes this browser keeps for itself, in an order in which all of them can be unticked.
BROWSER_BOXES = ("exec-report-enabled", "ask-execs-enabled", "step-by-step-enabled", "multi-turn-enabled",
                 "acpx-enabled", "internetEnabled")
SERVER_BOXES = ("compact-mode-enabled", "self-modify-enabled")   # the server keeps them, for every chat
NOTICE_LINE = re.compile(r"she says a notice \((\d+) sentences?, (\d+) characters\)")

NOTICES_JS = ("() => (window.TlmVoiceMode && window.TlmVoiceMode.boxNotices"
              " && window.TlmVoiceMode.boxNotices()) || []")
BOX_JS = r"""id => { const b = document.getElementById(id);
  return { present: !!b, checked: !!(b && b.checked), enabled: !!(b && !b.disabled) }; }"""
LOCKS_JS = r"""() => ({
  compact: !!(window.TlmModelCapacity && window.TlmModelCapacity.isLocked && window.TlmModelCapacity.isLocked()),
  selfModify: !!(window.TlmSelfModify && window.TlmSelfModify.isLocked && window.TlmSelfModify.isLocked()) })"""
CAPTIONS_JS = r"""since => (window.__vm || []).filter(e => e.tag === 'caption' && e.t >= since).map(e => e.caption)"""
NOW_JS = "() => Date.now()"


# ------------------------------------------------------------------- the boxes
def box(page, box_id):
    return page.evaluate(BOX_JS, box_id) or {}


def click_box(page, box_id):
    """A real click on the box's label, as a person ticks it."""
    page.click('label[for="%s"]' % box_id)
    page.wait_for_timeout(300)


def settle(page, box_id, want, timeout=20):
    """Compact mode and Self-modify ask the server first: wait for its answer."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        state = box(page, box_id)
        if state.get("enabled") and state.get("checked") == want:
            return True
        page.wait_for_timeout(200)
    return False


def untick_browser_boxes(page):
    """Untick the boxes this browser keeps, so each tick below is the only change."""
    held = box(page, "exec-report-enabled").get("checked") or box(page, "ask-execs-enabled").get("checked")
    if held and not box(page, "multi-turn-enabled").get("checked"):
        click_box(page, "multi-turn-enabled")    # they can be unticked only while Multi-Turn is on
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


# ------------------------------------------------------------- what she says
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
        later = page.locator(".tlmpop-overlay .tlmpop-foot button:not(.tlmpop-btn-primary):not(.tlmpop-btn-danger)")
        say("   a dialog opened: %s" % overlay.first.inner_text().replace("\n", " ")[:160])
        if later.count():
            later.first.click()
            page.wait_for_timeout(400)


def start_session(page, number):
    """Click Talk: she greets you. Returns the voice socket mark and the page time of the click."""
    mark = len(vm.EVENTS)
    since = page.evaluate(NOW_JS)
    started = time.time()
    page.click(vm.TALK)
    greeted, last_note = False, started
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
    return mark, since


def hear_notice(page, box_id, expected, number, photo, neural):
    """Tick a box while she listens: she says its words once, in her own voice, and listens again."""
    name = NAMES[box_id]
    mark, offset = len(vm.EVENTS), vm.log_size()
    since = page.evaluate(NOW_JS)
    heard_before = len(vm.spoken(page))
    say("   ticking %s" % name)
    click_box(page, box_id)
    started = last_note = time.time()
    captioned = photographed = finished = False
    while time.time() - started < 90:
        captions = page.evaluate(CAPTIONS_JS, since) or []
        captioned = captioned or any(vm.has_words(c, [expected]) for c in captions)
        if captioned and not photographed:
            page.wait_for_timeout(1500)          # her voice is under way: photograph it
            shot(page, photo)
            photographed = True
        said = notices_since(mark)
        done = bool(said) and bool(events(mark, "answer_done", said[0][0]))
        if captioned and (done or not neural) and page.evaluate(vm.STATE_JS) == "listening":
            finished = True
            break
        if time.time() - last_note > 10:
            say("   ... waiting for the %s words (state %s)" % (name, page.evaluate(vm.STATE_JS)))
            last_note = time.time()
        page.wait_for_timeout(150)
    page.wait_for_timeout(1500)                  # nothing else may follow
    said = notices_since(mark)
    captions = page.evaluate(CAPTIONS_JS, since) or []
    check("%s %s: her words appear in the captions" % (number, name), captioned, " | ".join(captions[-2:])[:200])
    if neural:
        check("%s %s: she says exactly those words, once" % (number, name),
              len(said) == 1 and vm.words(said[0][1]) == vm.words(expected),
              "; ".join(text[:90] for _, text in said) or "nothing was said")
        sizes = [int(chars) for _, chars in NOTICE_LINE.findall(vm.server_log_from(offset))]
        check("%s %s: the server log shows a notice of %d characters" % (number, name, len(expected)),
              len(expected) in sizes, "notices in the log: %s" % (sizes or "none"))
        mine = [u for u in vm.spoken(page)[heard_before:] if u.get("neural")]
        check("%s %s: in her own voice" % (number, name), bool(mine), "%d sentence(s) played" % len(mine))
    else:
        first_words = " ".join(vm.words(expected)[:6])
        mine = [u for u in vm.spoken(page)[heard_before:] if vm.has_words(u.get("text"), [first_words])]
        check("%s %s: the browser voice says them" % (number, name), bool(mine))
    check("%s %s: then she listens again" % (number, name), finished, page.evaluate(vm.STATE_JS))


def untick_is_quiet(page, box_id, number):
    name = NAMES[box_id]
    mark = len(vm.EVENTS)
    say("   unticking %s" % name)
    click_box(page, box_id)
    page.wait_for_timeout(4000)                  # a click settles in half a second
    said = notices_since(mark)
    state = page.evaluate(vm.STATE_JS)
    check("%s unticking %s says nothing" % (number, name), not said and state == "listening",
          "%d notice(s), state %s" % (len(said), state))


def session_with_boxes_ticked(page, notices, neural):
    """A new session with boxes already ticked: after the greeting, only Multi-Turn is said."""
    ticked = [NAMES[b] for b in TICKS if box(page, b).get("checked")]
    say("   ticked now: %s" % ", ".join(ticked))
    mark, since = start_session(page, "B4")
    started = last_note = time.time()
    while time.time() - started < 90:
        said = notices_since(mark)
        state = page.evaluate(vm.STATE_JS)
        if state == "listening" and (not neural or (said and events(mark, "answer_done", said[0][0]))):
            break
        if time.time() - last_note > 10:
            say("   ... waiting for her (state %s)" % state)
            last_note = time.time()
        page.wait_for_timeout(150)
    page.wait_for_timeout(6000)                  # time for any other box to be said - none should be
    multi = notices["multi-turn-enabled"]
    captions = page.evaluate(CAPTIONS_JS, since) or []
    if neural:
        said = notices_since(mark)
        check("B4 right after her greeting she says the Multi-Turn words",
              bool(said) and vm.words(said[0][1]) == vm.words(multi), said[0][1][:160] if said else "nothing")
        check("B4 ... and nothing about the other ticked boxes", len(said) == 1,
              "%d notice(s): %s" % (len(said), "; ".join(text[:60] for _, text in said)))
    else:
        check("B4 right after her greeting she says the Multi-Turn words",
              any(vm.has_words(c, [multi]) for c in captions))
    others = [NAMES[b] for b in TICKS if b != "multi-turn-enabled" and notices.get(b)
              and any(vm.has_words(c, [notices[b]]) for c in captions)]
    check("B4 no other box appears in the captions", not others, ", ".join(others))
    shot(page, "04_new_session_says_only_multi_turn")


# ------------------------------------------------------------------- the run
def run_boxes(page, context):
    notices = {item.get("id"): item.get("text") for item in page.evaluate(NOTICES_JS)}
    missing = [NAMES[b] for b in TICKS if not notices.get(b)]
    check("B0 the page has her words for all eight boxes", not missing, ", ".join(missing))
    if missing:
        raise vm.EnvironmentNotReady("this page has no words for the boxes (is the new voice_mode.js served?)")
    locks = page.evaluate(LOCKS_JS) or {}
    compact0, self0 = box(page, "compact-mode-enabled"), box(page, "self-modify-enabled")
    rows_before = configure_rows()
    say("   at the start: Compact mode %s%s, Self-modify %s%s; Configure rows unticked: %s"
        % ("on" if compact0.get("checked") else "off", " (locked)" if locks.get("compact") else "",
           ("on" if self0.get("checked") else "off") if self0.get("present") else "absent",
           " (locked)" if locks.get("selfModify") else "",
           "unknown" if rows_before is None else (", ".join(unticked(rows_before)[:12]) or "none")))
    context.update(rows_before=rows_before, self0=self0, skip={}, ready=True)
    skip = context["skip"]
    left = untick_browser_boxes(page)
    check("B0 the boxes this browser keeps start unticked", not left, ", ".join(left))
    if locks.get("compact"):
        skip["compact-mode-enabled"] = "Compact mode is locked on for this model"
    elif compact0.get("checked"):
        skip["compact-mode-enabled"] = "Compact mode was already on, so your Configure rows are left alone"
    elif rows_before is None:
        skip["compact-mode-enabled"] = "the Configure rows could not be read"
    elif unticked(rows_before):
        skip["compact-mode-enabled"] = "some Configure rows are unticked, and turning Compact mode off would tick them"
    if not self0.get("present"):
        skip["self-modify-enabled"] = "this build has no Self-modify box"
    elif locks.get("selfModify"):
        skip["self-modify-enabled"] = "this model cannot hold her self-knowledge (Self-modify is locked off)"
    elif self0.get("checked"):
        click_box(page, "self-modify-enabled")   # off for now, so the test can tick it
        if not settle(page, "self-modify-enabled", False):
            skip["self-modify-enabled"] = "Self-modify could not be turned off before the test"
    shot(page, "00_boxes_unticked")

    say("-" * 78)
    say("B1 - Voice Mode starts")
    mark, _since = start_session(page, "B1")
    state = vm.wait_state(page, ("listening",), 120, "waiting for her to finish the greeting")
    check("B1 ... and listens", state == "listening", state)
    voice = vm.voice_of(mark, RUN)
    neural = bool(voice.get("engine")) and voice.get("engine") != "browser"
    say("   her voice: %s" % json.dumps(voice))
    shot(page, "01_she_greets_and_listens")
    if state != "listening":
        return

    say("-" * 78)
    say("B2 - each box ticked while she listens")
    for number, box_id in enumerate(TICKS, 1):
        if box_id in skip:
            SKIPPED.append((NAMES[box_id], skip[box_id]))
            say("   NOT TESTED %s: %s" % (NAMES[box_id], skip[box_id]))
            continue
        state = box(page, box_id)
        if not state.get("enabled") or state.get("checked"):
            check("B2.%d %s can be ticked" % (number, NAMES[box_id]), False, json.dumps(state))
            continue
        hear_notice(page, box_id, notices[box_id], "B2.%d" % number, "02_%d_%s" % (number, box_id), neural)
        if box_id in SERVER_BOXES:
            check("B2.%d %s: the server keeps it on" % (number, NAMES[box_id]), settle(page, box_id, True))

    say("-" * 78)
    say("B3 - unticking a box")
    untick_is_quiet(page, "acpx-enabled", "B3")
    shot(page, "03_unticking_says_nothing")

    say("-" * 78)
    say("B4 - a new session with boxes already ticked")
    page.keyboard.press("Escape")
    vm.wait_state(page, ("off",), 20)
    page.wait_for_timeout(1500)
    session_with_boxes_ticked(page, notices, neural)
    page.keyboard.press("Escape")
    vm.wait_state(page, ("off",), 20)


def put_back(page, context):
    say("-" * 78)
    say("B5 - every box as it was")
    if page.evaluate(vm.STATE_JS) not in ("off", ""):
        page.keyboard.press("Escape")
        vm.wait_state(page, ("off",), 20)
    left = untick_browser_boxes(page)
    check("B5 the boxes this browser keeps are unticked again", not left, ", ".join(left))
    skip, self0, rows_before = context["skip"], context["self0"], context["rows_before"]
    if "compact-mode-enabled" not in skip and box(page, "compact-mode-enabled").get("checked"):
        click_box(page, "compact-mode-enabled")
        check("B5 Compact mode is off again", settle(page, "compact-mode-enabled", False))
    if self0.get("present") and "self-modify-enabled" not in skip:
        now = box(page, "self-modify-enabled")
        if now.get("checked") != self0.get("checked"):
            click_box(page, "self-modify-enabled")
            settle(page, "self-modify-enabled", self0.get("checked"))
        check("B5 Self-modify is as it was (%s)" % ("on" if self0.get("checked") else "off"),
              box(page, "self-modify-enabled").get("checked") == self0.get("checked"))
    if rows_before is not None:
        rows_after = configure_rows()
        deadline = time.time() + 20
        while rows_after != rows_before and time.time() < deadline:
            page.wait_for_timeout(1000)
            rows_after = configure_rows()
        rows_after = rows_after or {}
        changed = sorted(k for k in set(rows_before) | set(rows_after) if rows_before.get(k) != rows_after.get(k))
        check("B5 every Configure row is as it was", not changed, ", ".join(changed[:12]))
    shot(page, "05_everything_as_it_was")


def main():
    say("=" * 78)
    say("VOICE MODE - HER TOOLBAR'S BOXES SAID ALOUD - VISIBLE E2E (%s)   Angela Lopez Mendoza"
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
    silent = os.path.join(vm.FIX, "silence_boxes.wav")
    vm.write_wav(silent, [vm.silence(900)])
    # A server that is already running serves the OLD code: start a fresh one.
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
                run_boxes(page, context)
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
