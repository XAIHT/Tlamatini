# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner - do not remove
r"""
STEERING - VISIBLE END-TO-END SUITE (Angela Lopez Mendoza, 2026-12-01)
=====================================================================

You type into the chat while Tlamatini works, to correct what she is doing, or
just tell her "stop" (agent/steering.py, chat_steering.js).

HEADED real Chrome drives the real chat page of the SOURCE server on :8001
(never the installed Tlamatini on :8000). The model is real, nothing is faked,
and Shoter photographs the WHOLE desktop at every checkpoint.

  Run 1 - Multi-Turn: a message typed while a tool runs is read at the next step
    1  while she works the box stays open, the button still says Cancel, the
       Steer button stands beside it (dimmed while the box is empty), and Steer
       or Enter on an empty box does nothing (no Cancel dialog, nothing sent)
    2  the message (sent with Enter) shows as a waiting chip ("her next step")
    3  she reads it: its card appears with the "read while working" badge, the
       server log says so, and her answer follows the new instruction
    4  at the end the button says Send again, the Steer button is gone, and no
       chip is left
  Run 2 - without Multi-Turn the message goes next (sent with the Steer button)
    5  a click on Steer sends it, and the chip says she answers it right after
       this reply
    6  after the first answer, the message runs as the next request and is answered
  Run 3 - Cancel gives the words back
    7  typing wakes the Steer button beside Cancel; a click on Steer queues the
       message; then Cancel: it is not sent, it is back in the message box, and
       a note says why
  Run 4 - "stop" works like Cancel
    8  typing stop and Enter cancels the run at once, with no dialog

Exit codes: 0 all passed, 1 a check failed, 4 the environment could not be
established (a named reason, no traceback).
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import traceback
import unicodedata
import urllib.request

os.environ.setdefault("TLAMATINI_BASE_URL", "http://127.0.0.1:8001")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config as C                               # noqa: E402
from preflight import ensure_ready, stop_server  # noqa: E402
from shoter_shot import take_shot                # noqa: E402

from playwright.sync_api import sync_playwright  # noqa: E402

# ------------------------------------------------------------------ the edition
# The only lines that differ between the English and the Spanish copy.
EDITION = "en"
SEND_LABEL = "Send"
CANCEL_LABEL = "Cancel"
CONTINUE_LABEL = "Continue"
STEER_LABEL = "Steer"
TASK = ("Please use your execute_command tool to run exactly this command: {cmd} . "
        "Wait for it to finish, then tell me in one short sentence that it finished.")
STEER = "Also end your reply with the word PINEAPPLE."
STEER_WORD = "pineapple"
ONE_SHOT = "Write a paragraph of about 150 words about the ocean."
NEXT_QUESTION = "What is the capital of Japan? Answer with one word."
NEXT_WORDS = ("tokyo",)
RETURNED = "Please keep these words for later."
STOP = "stop"
STEP_NOTE = "next step"
NEXT_NOTE = "right after this reply"
READ_BADGE = "read while working"
DROPPED_NOTE = "back in the message box"
CANCELLED_WORDS = ("you cancelled it",)
NOT_READY_WORDS = ("can't process your requests", "not ready yet")

PING_SHORT = "ping -n 9 127.0.0.1"
PING_LONG = "ping -n 25 127.0.0.1"

# ------------------------------------------------------------------- the paths
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
STAMP = time.strftime("%Y%m%d_%H%M%S")
WORK = os.path.join(REPO, "Temp", "steering_visible")
OUT = os.path.join(WORK, "photos")
RUN_LOG = os.path.join(WORK, "run_%s_%s.log" % (EDITION, STAMP))
LATEST_LOG = os.path.join(WORK, "latest_%s.log" % EDITION)
SERVER_LOG = os.path.join(REPO, "Tlamatini", "tlamatini.log")
os.makedirs(OUT, exist_ok=True)
with open(LATEST_LOG, "w", encoding="utf-8"):
    pass

INPUT = "#chat-message-input"
SUBMIT = "#chat-message-submit"
STEER_BUTTON = "#chat-steer-button"
RESULTS = []        # (name, ok, detail)
PHOTOS = []         # (name, path)
PAGE_ERRORS = []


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


def words(text):
    text = unicodedata.normalize("NFKD", str(text or "").lower().replace("’", "'"))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9' ]+", " ", text).split()


def has_words(text, wanted):
    joined = " %s " % " ".join(words(text))
    return all((" %s " % " ".join(words(w))) in joined for w in wanted)


# --------------------------------------------------------------- the page probes
CARDS_JS = r"""() => Array.from(document.querySelectorAll('#chat-log .message')).map(e => {
  const badge = e.querySelector('.steer-read-badge');
  return { id: e.dataset.messageId || '', bot: e.classList.contains('bot-message'),
           steered: e.classList.contains('steered-message'),
           text: ((e.querySelector('.automated-message') || e.querySelector('.message-content') || e).innerText || '').trim(),
           badge: badge ? (badge.textContent || '').trim() : '' };
})"""

BOX_JS = r"""() => {
  const i = document.getElementById('chat-message-input');
  const b = document.getElementById('chat-message-submit');
  const strip = document.getElementById('steer-queue');
  const chips = strip ? Array.from(strip.querySelectorAll('.steer-chip')).map(c => ({
      id: c.dataset.steerId || '', state: c.dataset.state || '',
      text: (c.querySelector('.steer-chip-text') || {}).textContent || '',
      note: (c.querySelector('.steer-chip-note') || {}).textContent || '' })) : [];
  const note = strip ? strip.querySelector('.steer-note') : null;
  const dialogs = Array.from(document.querySelectorAll('.ui-dialog')).filter(d => d.offsetParent !== null);
  const sb = document.getElementById('chat-steer-button');
  return { steerShown: !!(sb && !sb.hidden && sb.offsetParent !== null),
           steerLabel: sb ? (sb.textContent || '').trim() : '',
           steerDimmed: sb ? sb.getAttribute('aria-disabled') === 'true' : null,
           readOnly: i ? i.readOnly : null, steering: i ? (i.dataset.steering || '') : '',
           value: i ? i.value : '', placeholder: i ? i.placeholder : '',
           button: b ? (b.textContent || '').trim() : '', spinner: !!document.getElementById('wait-spinner'),
           stripHidden: strip ? strip.hidden : true, chips, note: note ? (note.textContent || '') : '',
           dialog: dialogs.length > 0 };
}"""


def box(page):
    return page.evaluate(BOX_JS) or {}


def cards(page):
    return page.evaluate(CARDS_JS) or []


def idle(page):
    state = box(page)
    return state.get("button") == SEND_LABEL and not state.get("spinner")


def wait_for(page, test, timeout, what="", step=0.25):
    start = time.time()
    last_note = start
    while time.time() - start < timeout:
        try:
            value = test()
        except Exception:                           # noqa: BLE001
            value = None
        if value:
            return value
        if what and time.time() - last_note > 10:
            state = box(page)
            say("   ... %s (%d s, button %r, chips %d)" % (what, int(time.time() - start),
                                                         state.get("button"), len(state.get("chips") or [])))
            last_note = time.time()
        page.wait_for_timeout(int(step * 1000))
    return None


def wait_idle(page, timeout, what="waiting for her answer"):
    return wait_for(page, lambda: idle(page), timeout, what)


def send_request(page, text, tries=6):
    """Send a request and wait until it really runs with the box open.

    Right after a fresh server start the page can look idle a moment before
    her chat is built, and she answers "I'm not ready yet": then wait and send
    the same words again. Returns "" when the request runs, else why not."""
    for attempt in range(1, tries + 1):
        before = len(cards(page))
        type_and_enter(page, text)

        def outcome(before=before):
            state = box(page)
            if state.get("button") == CANCEL_LABEL and state.get("steering") == "on":
                return "running"
            return "refused" if refused(page, before) else None

        if wait_for(page, outcome, 60, "waiting for the request to start") == "running":
            return ""
        why = refused(page, before)
        if not why:
            state = box(page)
            return "it never ran with the box open (button %r, steering %r)" % (
                state.get("button"), state.get("steering"))
        say("   she was not ready yet (try %d of %d): %s" % (attempt, tries, why[:120]))
        wait_idle(page, 120, "waiting for her to be ready")
        page.wait_for_timeout(10000)
    raise EnvironmentNotReady("she still was not ready after %d tries" % tries)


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


def wait_log(page, offset, needle, timeout, what=""):
    return wait_for(page, lambda: needle in server_log_from(offset), timeout, what, step=0.5)


def refused(page, start_index):
    markers = [" ".join(words(m)) for m in tuple(C.NOT_READY_MARKERS) + NOT_READY_WORDS]
    for card in cards(page)[start_index:]:
        if card["bot"] and any(m and m in " ".join(words(card["text"])) for m in markers):
            return card["text"][:200]
    return ""


def shot(page, name):
    """Photograph the WHOLE desktop with Shoter - the browser in front first."""
    try:
        page.bring_to_front()
        page.wait_for_timeout(400)
    except Exception:                               # noqa: BLE001
        pass
    path = take_shot(OUT, "%s_%s.png" % (EDITION, name))
    PHOTOS.append((name, path))
    say("   PHOTO %s -> %s" % (name, path))
    return path


def type_and_enter(page, text):
    page.fill(INPUT, text)
    page.press(INPUT, "Enter")


def set_toggle(page, selector, wanted):
    if not page.locator(selector).count():
        return
    if page.is_checked(selector) != wanted and page.is_enabled(selector):
        page.click(selector, force=True)
        page.wait_for_timeout(300)


def set_modes(page, multi_turn):
    set_toggle(page, C.SEL["t_multi_turn"], multi_turn)
    for key in ("t_acpx", "t_ask_execs", "t_internet", "t_exec_report"):
        set_toggle(page, C.SEL[key], False)
    set_toggle(page, "#step-by-step-enabled", False)


def launch(pw):
    try:
        return pw.chromium.launch(headless=False, channel="chrome", args=["--start-maximized"])
    except Exception as exc:                        # noqa: BLE001
        say("real Chrome unavailable (%s) - bundled Chromium, STILL HEADED" % str(exc)[:120])
        return pw.chromium.launch(headless=False, args=["--start-maximized"])


def open_chat(browser):
    ctx = browser.new_context(no_viewport=True)
    page = ctx.new_page()
    page.on("pageerror", lambda exc: PAGE_ERRORS.append(str(exc)[:300]))
    page.set_default_timeout(C.NAV_TIMEOUT_MS)
    page.goto(C.BASE_URL + C.LOGIN_PATH)
    page.fill(C.SEL["login_user"], C.USERNAME)
    page.fill(C.SEL["login_pass"], C.PASSWORD)
    page.click(C.SEL["login_submit"])
    page.wait_for_load_state("networkidle")
    page.goto(C.BASE_URL + C.CHAT_PATH)
    page.wait_for_selector(INPUT)
    page.bring_to_front()
    if not wait_idle(page, 240, "waiting for the chat to be ready"):
        raise EnvironmentNotReady("the chat never became ready")
    if not page.evaluate("() => !!(window.TlamatiniSteering && document.getElementById('steer-queue'))"):
        raise EnvironmentNotReady("this page has no steering (is :8001 serving the new code?)")
    return page


def start_tool_run(page, command, label):
    """Send a Multi-Turn task and wait until the model really started the tool."""
    offset = log_size()
    before = len(cards(page))
    why = send_request(page, TASK.format(cmd=command))
    if why:
        check("%s: the request started" % label, False, why)
        return None
    if not wait_log(page, offset, "Tool calls requested: ['execute_command']", 120,
                    "waiting for the model to start the command (%s)" % label):
        why = refused(page, before)
        check("%s: the model started the command" % label, False,
              why or "no 'Tool calls requested: [execute_command]' in the server log")
        return None
    check("%s: the model started the command" % label, True, command)
    return offset


# ------------------------------------------------------------------------ runs
def run_one(page):
    say("-" * 78)
    say("RUN 1 - Multi-Turn: a message typed while a tool runs is read at the next step")
    set_modes(page, multi_turn=True)
    before = len(cards(page))
    offset = start_tool_run(page, PING_SHORT, "run 1")
    if offset is None:
        wait_idle(page, 240)
        return
    state = box(page)
    check("1 the box stays open while she works",
          state.get("readOnly") is False and state.get("steering") == "on",
          "readOnly=%s steering=%r placeholder=%r" % (state.get("readOnly"), state.get("steering"), state.get("placeholder")))
    check("1 the button still says Cancel", state.get("button") == CANCEL_LABEL, state.get("button"))
    check("1 the Steer button stands beside Cancel, dimmed while the box is empty",
          state.get("steerShown") and STEER_LABEL in (state.get("steerLabel") or "") and state.get("steerDimmed") is True,
          "shown=%s label=%r dimmed=%s" % (state.get("steerShown"), state.get("steerLabel"), state.get("steerDimmed")))
    page.fill(INPUT, "")
    # The dimmed button carries aria-disabled, and Playwright waits forever for
    # "enabled": click it the way a person would (force skips that wait).
    page.click(STEER_BUTTON, force=True)
    page.wait_for_timeout(900)
    state = box(page)
    check("1 Steer on an empty box sends nothing",
          not state.get("dialog") and state.get("button") == CANCEL_LABEL and not state.get("chips"),
          "dialog=%s button=%r chips=%d note=%r" % (state.get("dialog"), state.get("button"),
                                                    len(state.get("chips") or []), state.get("note")))
    page.press(INPUT, "Enter")
    page.wait_for_timeout(900)
    state = box(page)
    check("1 Enter on an empty box does nothing", not state.get("dialog") and state.get("button") == CANCEL_LABEL,
          "dialog=%s button=%r" % (state.get("dialog"), state.get("button")))
    type_and_enter(page, STEER)
    chip = wait_for(page, lambda: next((c for c in box(page).get("chips") or [] if c["state"] == "queued"), None),
                    10, "waiting for the chip")
    state = box(page)
    check("2 the message shows as a waiting chip", bool(chip) and STEER_WORD in " ".join(words(chip["text"])),
          json.dumps(chip or state.get("chips"))[:240])
    check("2 the chip says she reads it at her next step", bool(chip) and STEP_NOTE in chip["note"].lower(),
          chip["note"] if chip else "-")
    check("2 the box is empty and the button still says Cancel",
          state.get("value") == "" and state.get("button") == CANCEL_LABEL,
          "value=%r button=%r" % (state.get("value"), state.get("button")))
    shot(page, "1_waiting_chip")
    card = wait_for(page, lambda: next((c for c in cards(page)[before:] if c["steered"]), None), 150,
                    "waiting for her to read it at her next step")
    check("3 she read it: its card carries the badge", bool(card) and READ_BADGE in card["badge"].lower(),
          json.dumps(card)[:240] if card else "no steered card")
    log = server_log_from(offset)
    check("3 the server log says she read it at a step", "[STEER] read 1 message(s)" in log,
          next((ln for ln in log.splitlines() if "[STEER]" in ln), "no [STEER] line")[:200])
    shot(page, "2_read_while_working")
    if not wait_idle(page, 240):
        check("4 the answer arrived", False, "still busy after 240 s")
        return
    page.wait_for_timeout(800)
    answer = next((c for c in reversed(cards(page)) if c["bot"]), {"text": ""})
    check("3 her answer follows the new instruction", STEER_WORD in words(answer["text"]), answer["text"][:200])
    state = box(page)
    check("4 the button says Send, the Steer button is gone, and no chip is left",
          state.get("button") == SEND_LABEL and not state.get("steerShown")
          and not state.get("chips") and state.get("stripHidden"),
          "button=%r steer=%s chips=%d" % (state.get("button"), state.get("steerShown"),
                                           len(state.get("chips") or [])))
    shot(page, "3_answer")


def run_two(page):
    say("-" * 78)
    say("RUN 2 - without Multi-Turn the message goes next")
    set_modes(page, multi_turn=False)
    before = len(cards(page))
    why = send_request(page, ONE_SHOT)
    if why:
        check("5 the request started", False, why)
        return
    # Sent with the Steer button this time (Run 1 used Enter). No photo between
    # typing and the click: a one-shot answer can end within seconds.
    page.fill(INPUT, NEXT_QUESTION)
    page.click(STEER_BUTTON)
    chip = wait_for(page, lambda: next((c for c in box(page).get("chips") or [] if c["state"] == "queued"), None),
                    10, "waiting for the chip")
    check("5 a click on Steer sent it and emptied the box",
          bool(chip) and has_words(chip["text"], [NEXT_QUESTION]) and box(page).get("value") == "",
          json.dumps(chip or box(page).get("chips"))[:200])
    check("5 the chip says she answers it right after this reply", bool(chip) and NEXT_NOTE in chip["note"].lower(),
          chip["note"] if chip else json.dumps(box(page).get("chips"))[:200])
    shot(page, "4_goes_next_chip")

    def follow_up_done():
        found = cards(page)[before:]
        texts = [c["text"] for c in found]
        asked = next((i for i, c in enumerate(found) if not c["bot"] and has_words(c["text"], [NEXT_QUESTION])), None)
        if asked is None or not idle(page):
            return None
        return found, asked, texts
    done = wait_for(page, follow_up_done, 300, "waiting for both answers")
    if not done:
        check("6 the message ran as the next request", False, "no follow-up card, or still busy after 300 s")
        return
    found, asked, _ = done
    first_answer = next((i for i, c in enumerate(found) if c["bot"] and len(words(c["text"])) > 40), None)
    check("6 it ran after the first answer", first_answer is not None and first_answer < asked,
          "first long answer at %s, the follow-up card at %s" % (first_answer, asked))
    last = next((c for c in reversed(found) if c["bot"]), {"text": ""})
    check("6 and it was answered", any(w in words(last["text"]) for w in NEXT_WORDS), last["text"][:160])
    shot(page, "5_next_answered")


def wait_cancelled_run_gone(page, offset):
    """A cancelled run still holds the account until its tool returns, and the
    chat rebuilds its chain after a Cancel: wait for both."""
    wait_log(page, offset, "USER CANCELLED", 90, "waiting for the cancelled run to wind down")
    wait_log(page, offset, "[CANCEL] Agent rebuild completed", 120, "waiting for the chat to rebuild")
    wait_idle(page, 180, "waiting for the chat to be ready again")
    page.wait_for_timeout(1500)


def run_three(page):
    say("-" * 78)
    say("RUN 3 - Cancel gives the words back")
    set_modes(page, multi_turn=True)
    offset = start_tool_run(page, PING_LONG, "run 3")
    if offset is None:
        wait_idle(page, 240)
        return
    page.fill(INPUT, RETURNED)
    page.wait_for_timeout(300)
    ready = box(page)
    check("7 typing wakes the Steer button beside Cancel",
          ready.get("steerShown") and ready.get("steerDimmed") is False and ready.get("button") == CANCEL_LABEL,
          "shown=%s dimmed=%s button=%r" % (ready.get("steerShown"), ready.get("steerDimmed"), ready.get("button")))
    shot(page, "6a_steer_button_ready")
    page.click(STEER_BUTTON)
    chip = wait_for(page, lambda: next((c for c in box(page).get("chips") or [] if c["state"] == "queued"), None),
                    10, "waiting for the chip")
    check("7 the message is waiting", bool(chip), json.dumps(box(page).get("chips"))[:200])
    page.click(SUBMIT)
    try:
        page.click(".ui-dialog:visible .ui-dialog-buttonpane button:has-text('%s')" % CONTINUE_LABEL, timeout=10000)
    except Exception as exc:                        # noqa: BLE001
        check("7 the Cancel dialog asked", False, str(exc)[:200])
        return
    back = wait_for(page, lambda: has_words(box(page).get("value"), [RETURNED]) and not box(page).get("chips"), 15,
                    "waiting for the words to come back")
    state = box(page)
    check("7 the words are back in the message box", bool(back), "value=%r" % state.get("value"))
    check("7 a note says why", DROPPED_NOTE in (state.get("note") or "").lower(), state.get("note"))
    shot(page, "6_cancel_gives_words_back")
    page.fill(INPUT, "")
    wait_cancelled_run_gone(page, offset)


def run_four(page):
    say("-" * 78)
    say("RUN 4 - 'stop' works like Cancel")
    set_modes(page, multi_turn=True)
    before = len(cards(page))
    offset = start_tool_run(page, PING_LONG, "run 4")
    if offset is None:
        wait_idle(page, 240)
        return
    type_and_enter(page, STOP)
    page.wait_for_timeout(600)
    dialog = box(page).get("dialog")
    cancelled = wait_for(page, lambda: next((c for c in cards(page)[before:]
                                             if c["bot"] and any(has_words(c["text"], [w]) for w in CANCELLED_WORDS)), None),
                         20, "waiting for the cancel")
    state = box(page)
    check("8 stop cancelled the run at once, with no dialog",
          bool(cancelled) and not dialog and state.get("button") == SEND_LABEL,
          "dialog=%s button=%r cancelled=%s" % (dialog, state.get("button"), bool(cancelled)))
    check("8 the server latched the run cancelled", "[CANCEL] Run latched cancelled" in server_log_from(offset), "")
    shot(page, "7_stop_cancels")
    wait_cancelled_run_gone(page, offset)


def ollama_problem():
    """The model server must answer before Chrome opens: without it every
    request only retries and the run proves nothing. Returns (url, why)."""
    url = "http://127.0.0.1:11434"
    try:
        with open(os.path.join(REPO, "Tlamatini", "agent", "config.json"), encoding="utf-8-sig") as fh:
            url = (json.load(fh).get("ollama_base_url") or url).rstrip("/")
    except (OSError, ValueError):
        pass
    try:
        with urllib.request.urlopen(url + "/api/version", timeout=5) as resp:
            resp.read(200)
        return url, ""
    except Exception as exc:                        # noqa: BLE001
        return url, str(exc)[:160]


def finish(code):
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    verdict = "ENVIRONMENT NOT READY" if code == 4 else (
        "ALL PASSED" if RESULTS and passed == len(RESULTS) else "FAILURES")
    say("=" * 78)
    say("RESULT (%s): %d / %d checks passed  -> %s" % (EDITION, passed, len(RESULTS), verdict))
    for name, ok, detail in RESULTS:
        if not ok:
            say("   FAILED: %s   %s" % (name, detail))
    summary = {"stamp": STAMP, "edition": EDITION, "passed": passed, "total": len(RESULTS), "verdict": verdict,
               "checks": [{"name": n, "ok": o, "detail": d} for n, o, d in RESULTS],
               "photos": [{"name": n, "path": p} for n, p in PHOTOS], "page_errors": PAGE_ERRORS}
    with open(os.path.join(OUT, "SUMMARY_%s.json" % EDITION), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    rows = "".join("<tr><td>%s</td><td style='color:%s'>%s</td><td>%s</td></tr>"
                   % (re.sub(r"[<>&]", "", n), "#2e7d32" if o else "#c62828", "PASS" if o else "FAIL",
                      re.sub(r"[<>&]", "", d)) for n, o, d in RESULTS)
    pics = "".join("<figure><figcaption>%s</figcaption><img src='%s' style='max-width:100%%'></figure>"
                   % (n, os.path.basename(p or "")) for n, p in PHOTOS)
    with open(os.path.join(OUT, "SUMMARY_%s.html" % EDITION), "w", encoding="utf-8") as fh:
        fh.write("<html><body style='font-family:sans-serif'><h1>Steering - visible E2E (%s) %s</h1>"
                 "<h2>%d / %d passed - %s</h2><table border=1 cellpadding=4>%s</table>%s</body></html>"
                 % (EDITION, STAMP, passed, len(RESULTS), verdict, rows, pics))
    say("summary: %s" % os.path.join(OUT, "SUMMARY_%s.html" % EDITION))
    say("=== VERDICT: exit code %d ===" % code)
    return code


def main():
    say("=" * 78)
    say("STEERING - VISIBLE E2E (%s)   Angela Lopez Mendoza" % EDITION.upper())
    say("target %s   server log %s" % (C.BASE_URL, SERVER_LOG))
    say("=" * 78)
    if ":8000" in C.BASE_URL:
        say("!! refusing to run against :8000 - that is the INSTALLED Tlamatini, not this code")
        return finish(4)
    url, why = ollama_problem()
    if why:
        say("!! ENVIRONMENT NOT READY: Ollama does not answer at %s (%s) - start Ollama, then run this again"
            % (url, why))
        return finish(4)
    for old in os.listdir(OUT):
        if old.lower().startswith(EDITION + "_") and old.lower().endswith(".png"):
            try:
                os.remove(os.path.join(OUT, old))
            except OSError:
                pass
    # A server that is already running serves the OLD code: start a fresh one.
    port = int(C.BASE_URL.rsplit(":", 1)[1])
    if stop_server(port):
        time.sleep(2.0)
    state = ensure_ready(C.BASE_URL, C.USERNAME, C.PASSWORD)
    if not state.get("ok"):
        say("!! ENVIRONMENT NOT READY: %s" % state.get("reason"))
        return finish(4)
    with sync_playwright() as pw:
        browser = launch(pw)
        try:
            page = open_chat(browser)
            run_one(page)
            run_two(page)
            run_three(page)
            run_four(page)
            check("no script errors on the page", not PAGE_ERRORS, "; ".join(PAGE_ERRORS)[:300])
        finally:
            try:
                browser.close()
            except Exception:                       # noqa: BLE001
                pass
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
