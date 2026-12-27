#!/usr/bin/env python
# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner - do not remove
"""VISIBLE proof: Tlamatini with LOCAL models only (Angela, 2026-12-26).

Angela: *"TEST TLAMATINI (english) using not a cloud model at all and using
instead gemma4:12b-it-qat as for everything as possible ... make automated
visible tests in development environment!, REMEMBER TO USE compat-mode"*

Headed real Chrome, the real login and chat page, Compact mode ON.  Every
cloud model of the dev config.json is replaced by the local model for the run
and the file is put back byte for byte afterwards.  A verdict comes from the
disk, the Exec Report table or a planted fact, never from the prose alone.

Phases (--phase, comma separated; each one starts and stops its own server):
  shipped  the shipped ollama_num_ctx with the local model: what window is
           asked for and does Compact mode lock?  No question is asked.
  chat     plain questions, history, a table, a file as context.
  tools    Multi-Turn with the agents that use no model of their own.
  agents   Multi-Turn with the agents that call the model themselves.
--only m1,a5 runs just those cases.

A watcher reads Ollama's /api/ps every second: every (re)load of a model is
counted per case with its window, and the lowest free RAM is recorded.

Exit codes: 0 = every case passed, 1 = a case failed, 4 = environment.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
import urllib.request

import compact_switch_visible as K               # sets the port, reuses its helpers
import preflight as P

import psutil
from playwright.sync_api import sync_playwright

C = K.C
MODEL = "gemma4:12b-it-qat"
WINDOW = 32768          # measured on this laptop: 13 tok/s, 66% on the GPU
OLLAMA = "http://127.0.0.1:11434"
PASSWORD = "changeme"
REPO = K.REPO
RUN_DIR = os.path.join(REPO, "Temp", "local_model_visible")
WORK = os.path.join(RUN_DIR, "work")
OUT = os.path.join(RUN_DIR, "out")
MCPS = os.path.join(REPO, "Tlamatini", "agent", "external_mcps.json")
MCPS_BACKUP = os.path.join(RUN_DIR, "external_mcps.backup.json")
RUNS_ROOT = os.path.join(REPO, "Tlamatini", "agent", "agents", "pools", "_chat_runs_")
WEB_PORT = 8031
CLOUD = re.compile(r"[\w.\-/]+(?::[\w.\-]*)?[:\-]cloud\b")

K.RUN_DIR, K.PHOTOS_DIR = RUN_DIR, os.path.join(RUN_DIR, "photos")
K.BACKUP = os.path.join(RUN_DIR, "config.backup.json")
say, _shoter = K.say, K.shot
CASES: list = []
MIN_BATTERY = 30


def my_window_in_front():
    """Is the window in front the Chrome this test opened?"""
    user32 = ctypes.windll.user32
    user32.GetForegroundWindow.restype = ctypes.wintypes.HWND
    pid = ctypes.wintypes.DWORD()
    user32.GetWindowThreadProcessId(ctypes.wintypes.HWND(user32.GetForegroundWindow()), ctypes.byref(pid))
    try:
        line = " ".join(psutil.Process(pid.value).cmdline())
    except psutil.Error:
        return False
    return "--mute-audio" in line and "playwright" in line


def shot(page, name):
    """Shoter's photo, only while the test window is in front.

    Shoter takes the whole desktop.  With another window in front the photo
    would prove nothing and would show what the person is doing.
    """
    try:
        page.bring_to_front()
        page.wait_for_timeout(500)
    except Exception:                               # noqa: BLE001
        pass
    path = _shoter(page, name) if my_window_in_front() else None
    if path and not my_window_in_front():
        os.remove(path)
        path = None
    if not path:
        say("   NO PHOTO of %s: another window is in front (the desktop is in use)" % name)
    return path


K.shot = shot


def power():
    """(plugged in, percent); a computer without a battery is always plugged in."""
    b = psutil.sensors_battery()
    return (True, 100) if b is None else (bool(b.power_plugged), int(b.percent))


# ------------------------------------------------------------------ watcher
class Watcher(threading.Thread):
    """Reads /api/ps every second; notes every load with its window."""

    def __init__(self):
        super().__init__(daemon=True)
        self.loads, self.now, self.min_free, self.stop = [], {}, 99.0, False

    def run(self):
        while not self.stop:
            try:
                with urllib.request.urlopen(OLLAMA + "/api/ps", timeout=5) as r:
                    models = json.load(r).get("models") or []
                seen = {m["name"]: (m.get("context_length"), m.get("size_vram", 0)) for m in models}
                for name, (ctx, _) in seen.items():
                    if self.now.get(name, (None,))[0] != ctx:
                        self.loads.append((time.time(), name, ctx))
                self.now = seen
            except Exception:                       # noqa: BLE001 - a busy server
                pass
            self.min_free = min(self.min_free, psutil.virtual_memory().available / 2 ** 30)
            time.sleep(1.0)

    def since(self, started):
        return [(n, c) for t, n, c in self.loads if t >= started]


WATCH = Watcher()


# ------------------------------------------------------------------ fixtures
class _Page(http.server.BaseHTTPRequestHandler):
    def do_GET(self):                               # noqa: N802
        body = ("<html><head><title>Garden news</title></head><body><h1>Garden news</h1>"
                "<p>The butterfly garden opens on Tuesday at nine.</p>"
                "<p>The access word of this page is MARIPOSA-88.</p></body></html>").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def write(name, text):
    with open(os.path.join(WORK, name), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def fixtures():
    shutil.rmtree(WORK, ignore_errors=True)
    for folder in (WORK, OUT, K.PHOTOS_DIR):
        os.makedirs(folder, exist_ok=True)
    write("inventory.txt", "shelf A: 12 lamps\nshelf B: 7 chairs\nsecret marker JADE-4471 is here\n")
    write("letter.txt", "Dear team,\nthe meeting is on Monday.\nJADE-4471\nBye\n")
    write("colors.txt", "sky = red\ngrass = green\n")
    write("sales.csv", "day,amount\nmon,1200.50\ntue,980.25\nwed,1436.75\nthu,600.00\n")   # 4217.50
    write("north.csv", "a,b\n1,2\n")
    write("notes.md", "# Trip notes\n\nThe boat to the island leaves from pier 14 at 06:45.\n\n"
                      "The captain is called Ximena Robles and the boat is the *Colibri*.\n\n"
                      "Bring water, a hat and the blue ticket.\n")
    lines = ["Project code name: OBSIDIAN-7302. This is the first line of the report.", ""]
    nouns = "pump valve sensor motor filter panel cable router tank engine".split()
    for i in range(1, 331):
        lines.append("Entry %d: the technician inspected the %s in building %d, found it in normal "
                     "condition, and scheduled the next visit for week %d." %
                     (i, nouns[i % 10], i % 9 + 1, i % 52 + 1))
    lines += ["", "Closing code: AMBER-1188. This is the last line of the report."]
    write("long_report.txt", "\n".join(lines) + "\n")

    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (900, 520), "white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 84)
    draw.text((80, 40), "GATE 4826", fill="black", font=font)
    draw.ellipse((120, 220, 360, 460), fill=(220, 20, 20))
    draw.rectangle((520, 220, 760, 460), fill=(20, 60, 220))
    img.save(os.path.join(WORK, "sign.png"))

    import cv2
    import numpy as np
    video = cv2.VideoWriter(os.path.join(WORK, "clip.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 10, (640, 360))
    for i in range(40):
        frame = np.full((360, 640, 3), 255, np.uint8)
        cv2.putText(frame, "TEST 55", (30, 70), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 0), 5)
        cv2.circle(frame, (60 + i * 13, 230), 45, (0, 160, 0), -1)
        video.write(frame)
    video.release()

    wav = os.path.join(WORK, "speech.wav")
    code = ("Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$s.SelectVoiceByHints('Female'); $s.SetOutputToWaveFile('%s'); "
            "$s.Speak('Good morning. The green suitcase is waiting at platform nine.'); $s.Dispose()" % wav)
    subprocess.run(["powershell.exe", "-NoProfile", "-Command", code], capture_output=True, timeout=60)
    try:
        threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", WEB_PORT), _Page).serve_forever,
                         daemon=True).start()
    except OSError as exc:
        say("!! the small test web page could not start: %s" % exc)


# ------------------------------------------------------------------ page helpers
EXEC_JS = """() => Array.from(document.querySelectorAll('#chat-log table.exec-report-table')).map(t =>
  ({caption: t.caption ? t.caption.innerText.trim() : '',
    rows: Array.from(t.querySelectorAll('tbody tr')).map(r => r.innerText.replace(/\\s+/g, ' ').slice(0, 260))}))"""
TABLES_JS = """() => { const m = document.querySelectorAll('#chat-log .message.bot-message');
  return m.length ? m[m.length - 1].querySelectorAll('table:not(.exec-report-table)').length : 0; }"""
SAID_JS = """() => window.TlamatiniChat && window.TlamatiniChat.cancelRun ? (window.TlamatiniChat.cancelRun(), true) : false"""


def launch(pw):
    browser = pw.chromium.launch(headless=False, channel="chrome",
                                 args=["--start-maximized", "--mute-audio"])
    page = browser.new_context(no_viewport=True).new_page()
    page.set_default_timeout(C.NAV_TIMEOUT_MS)
    page.on("dialog", lambda d: d.accept())
    page.add_init_script("try { localStorage.setItem('tlm_voice_settings', JSON.stringify({mode:'silent'})); } catch (e) {}")
    return browser, page


# The whole card is its identity (its header carries the time to the millisecond);
# the Exec Report tables are hidden while the answer is read, so a command shown
# there can never pass for something she said.
CARDS_JS = """() => Array.from(document.querySelectorAll('#chat-log .message.bot-message')).map(m => {
  const t = Array.from(m.querySelectorAll('.exec-report-table')), old = t.map(e => e.style.display);
  t.forEach(e => { e.style.display = 'none'; });
  const text = m.innerText || '';
  t.forEach((e, i) => { e.style.display = old[i]; });
  return text; })"""
HEADER = re.compile(r"^\s*Tlamatini \([^)]*\)\s*(?:(?:Copy|Drop|Create Flow)\s*)*")
FIXED = re.compile(r"^(I'm working on your request|I'm ready, |I've cleared our chat history|Please wait a moment"
                   r"|I'm still answering|I'm still getting ready|I'm loading the context|I restored our session"
                   r"|Agents activation|Referenced Rephrase|\W*Tactic\b)", re.I)
REFUSED = "I'm still answering another request"
BUSY_AFTER_ANSWER: list = []                        # refusals although Send was back on


def own_words(cards):
    """Only what the model answered: no header, no fixed status line."""
    bodies = [HEADER.sub("", card).strip() for card in cards]
    return "\n".join(b for b in bodies if b and not FIXED.match(b)).strip()


def self_check():
    """The real false PASS of 2026-12-26 18:06 must come out empty, a real answer must not."""
    head = "Tlamatini (2026/12/26 18:05:53.584)\n\nCopy\nDrop\n"
    false_pass = [head + "I'm still answering another request for you, Local_chat. Please wait for it to finish, "
                  "or cancel it first.", head + "I'm ready, Local_chat! You can start chatting with me now.",
                  head + "I've cleared our chat history, Local_chat, and I'm connected again. We have a fresh start!"]
    ok = own_words(false_pass) == "" and own_words([head + "I am Tlamatini."]) == "I am Tlamatini."
    say("[%s] control: the earlier false PASS is now read as 'no answer'" % ("PASS" if ok else "FAIL"))
    # The broken table of 2026-12-26 21:38 that an earlier check let through.
    head = ["Planet", "Diameter (km)"]
    broken = broken_rows([head, ["Jupiter", "~139,820"], ["~116,460"], ["~50,738"]])
    good = broken_rows([head, ["Jupiter", "~139,820"], ["Saturn", "116,460 km"], ["Uranus", "50,724"]])
    rows_ok = broken == ["Saturn", "Uranus"] and good == []
    say("[%s] control: a table with names out of place is refused, a good one is not" % ("PASS" if rows_ok else "FAIL"))
    # 2026-12-26 21:59: Pythonxer failed three times and the right total passed anyway.
    check = ran("Pythonxer", lambda answer, tables, page: (True, "right total"))
    rows = [{"caption": "List of Pythonxer Operations", "rows": ["code FAILURE"] * 3}]
    red = check("", rows, None)[0]
    green = check("", [dict(rows[0], rows=["code FAILURE", "code SUCCESS"])], None)[0]
    ran_ok = not red and green
    say("[%s] control: a right answer with only failed agent runs is refused" % ("PASS" if ran_ok else "FAIL"))
    # 2026-12-26 22:02 and 22:05: File-Creator and Prompter did nothing and still showed green.
    stamp = "2026-12-26 22:05:35,361 - "
    log_ok = (not worked(stamp + "ERROR - No prompt configured. Set the 'prompt' field in config.yaml.")
              and not worked(stamp + "ERROR - No file_path configured. Skipping file creation.") and not worked("")
              and worked(stamp + "INFO - done") and worked(stamp + "ERROR - GPU busy\nINI_SECTION_WHISPERER<<<"))
    say("[%s] control: a green agent whose own log says it failed is refused" % ("PASS" if log_ok else "FAIL"))
    return ok and rows_ok and ran_ok and log_ok


def settle(page, timeout, quiet=2.0):
    """Idle, and still idle after a short quiet time."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if not K.wait_idle(page, max(1, deadline - time.time())):
            return False
        page.wait_for_timeout(int(quiet * 1000))
        if page.evaluate(K.IDLE_JS):
            return True
    return False


def clean_history(page):
    """Clear history and WAIT for her own words saying it is done."""
    K.close_compact_dialog(page)
    for _ in range(10):
        seen = set(page.evaluate(CARDS_JS))
        page.click(C.SEL["clean_history"])
        K.press_dialog_button(page, "Continue")
        deadline = time.time() + 60
        while time.time() < deadline:
            new = [c for c in page.evaluate(CARDS_JS) if c not in seen]
            if any("cleared our chat history" in c for c in new):
                if settle(page, 120):
                    return
                break
            if any(REFUSED in c for c in new):
                BUSY_AFTER_ANSWER.append(round(time.time()))
                break
            page.wait_for_timeout(300)
        page.wait_for_timeout(2500)                 # as a person would: wait and try again
    raise RuntimeError("Clear history never finished")


THINK = {"off": False}
_TICKED = {"now": None}


def tick_agents(page, names):
    """Leave exactly these agents ticked, through the real Configure Agents dialog."""
    if _TICKED["now"] == sorted(names):
        return True
    K.open_config_dialog(page, "enable-agents", "agents-dialog-message", "agents-list")
    page.evaluate(K.UNTICK_ALL_JS, "agents-list")
    missing = [n for n in names if page.evaluate(K.TICK_JS, ["agents-list", n, True]) is not True]
    page.wait_for_timeout(500)
    before = len(page.evaluate(K.BOT_TEXTS_JS))
    K.press_dialog_button(page, "Continue")
    K.wait_bot_text(page, "Agents activation", before)
    settle(page, 240)
    if missing:
        say("   !! no such agent row: %s" % missing)
        return False
    _TICKED["now"] = sorted(names)
    return True


def ask(page, question, timeout):
    """Send, wait for busy then idle; cancel a run that passes its time limit."""
    seen = set(page.evaluate(CARDS_JS))
    page.fill(C.SEL["chat_input"], question)
    page.click(C.SEL["chat_submit"])
    deadline = time.time() + 45
    while page.evaluate(K.IDLE_JS):
        if any(REFUSED in c for c in page.evaluate(CARDS_JS) if c not in seen):
            BUSY_AFTER_ANSWER.append(round(time.time()))
            page.wait_for_timeout(2500)             # as a person would: wait and try again
            seen = set(page.evaluate(CARDS_JS))
            page.fill(C.SEL["chat_input"], question)
            page.click(C.SEL["chat_submit"])
        elif own_words([c for c in page.evaluate(CARDS_JS) if c not in seen]):
            break                                   # answered faster than we could look
        if time.time() > deadline:
            raise RuntimeError("the question was never taken: the page did not go busy in 45 s")
        page.wait_for_timeout(200)
    finished = settle(page, timeout)
    if not finished:
        say("   !! still running after %ds - cancelling" % timeout)
        page.evaluate(SAID_JS)
        settle(page, 180)
    cards = [c for c in page.evaluate(CARDS_JS) if c not in seen]
    retries = sum(bool(re.search(r"^\W*Tactic\b", HEADER.sub("", c).strip(), re.I)) for c in cards)
    if retries:
        say("   she retried the model %d time(s)" % retries)
    return finished, own_words(cards)


def worked(log):
    """One agent run really did something: it gave a result, or at least logged no error."""
    return "INI_SECTION_" in log or bool(log.strip()) and " - ERROR - " not in log


def idle_agents(agents, since):
    """Agents whose every run since `since` failed in its own log, whatever colour the chat shows."""
    idle = []
    for agent in agents or []:
        prefix, runs = agent.lower().replace("-", "_") + "_", []
        for name in os.listdir(RUNS_ROOT) if os.path.isdir(RUNS_ROOT) else []:
            path = os.path.join(RUNS_ROOT, name, name + ".log")
            if name.startswith(prefix) and os.path.isfile(path) and os.path.getmtime(path) >= since:
                with open(path, "r", encoding="utf-8", errors="replace") as fh:
                    runs.append(fh.read())
        if runs and not any(worked(log) for log in runs):
            errors = [ln.split(" - ERROR - ", 1)[1] for ln in runs[-1].splitlines() if " - ERROR - " in ln]
            idle.append("%s did nothing: %s" % (agent, (errors or ["its log is empty"])[0][:160]))
    return idle


def run_case(page, cid, title, question, verify, agents=None, timeout=420, keep_history=False):
    say("-" * 78)
    say("%s  %s" % (cid, title))
    WATCH.min_free = 99.0
    plugged, percent = power()
    if not plugged and percent < MIN_BATTERY:
        say("!! STOPPED: on battery at %d%% - plug the computer in and run this again" % percent)
        raise SystemExit(5)
    record = {"id": cid, "title": title, "question": question, "ok": False, "detail": ""}
    try:
        if not keep_history:
            clean_history(page)
        if agents is not None and not tick_agents(page, agents):
            raise RuntimeError("the agent could not be ticked")
        started = time.time()
        log_at = len(K.server_log())
        finished, answer = ask(page, question, timeout)
        seconds = time.time() - started
        tables = page.evaluate(EXEC_JS)
        ran = ["%s x%d" % (re.sub(r"^List of | Operations$", "", t["caption"]), len(t["rows"])) for t in tables]
        ok, detail = verify(answer, tables, page) if answer else (False, "she gave no answer")
        idle = idle_agents(agents, started)
        if idle:
            ok, detail = False, "%s; %s" % ("; ".join(idle), detail)
        loads = WATCH.since(started)
        tail = K.server_log()[log_at:]
        record.update(ok=bool(ok and finished), detail=str(detail)[:400], seconds=round(seconds),
                      finished=finished, answer=answer[:3000], agents_ran=ran, tables=tables, loads=loads,
                      min_free_ram_gb=round(WATCH.min_free, 2),
                      cloud=sorted(set(CLOUD.findall(tail)))[:5],
                      cut_warning="CONTEXT-WINDOW exceeded" in answer)
        say("   ANSWER (%.0fs, %d chars): %s" % (seconds, len(answer), answer.replace("\n", " | ")[:300]))
        say("   agents: %s | model loads: %s | lowest free RAM %.1f GB" %
            (ran or "none", ["%s@%s" % (n.split(":")[0], c) for n, c in loads] or "none", WATCH.min_free))
    except Exception as exc:                        # noqa: BLE001
        if page.is_closed():
            # Somebody closed the window: that is not a verdict, and the next cases cannot run either.
            say("!! STOPPED: the test window was closed during %s - it and the cases after it were NOT tested" % cid)
            raise SystemExit(7)
        record["detail"] = "the case crashed: %s" % exc
        say(traceback.format_exc()[-700:])
    shot(page, cid)
    CASES.append(record)
    say("[%s] %s %s   -> %s" % ("PASS" if record["ok"] else "FAIL", cid, title, record["detail"]))


# ------------------------------------------------------------------ verdict helpers
def has(*words):
    def verify(answer, tables, page):
        low = answer.lower()
        missing = [w for w in words if not any(p.lower() in low for p in w.split("|"))]
        return not missing, "missing in the answer: %s" % missing if missing else "all expected facts are there"
    return verify


def ran(agent, inner):
    """The agent really ran (Exec Report) AND the inner check holds."""
    def verify(answer, tables, page):
        rows = [r for t in tables for r in t["rows"] if agent.lower() in t["caption"].lower()]
        if not rows:
            return False, "%s never ran (Exec Report: %s)" % (agent, [t["caption"] for t in tables])
        ok, detail = inner(answer, tables, page)
        good = sum("SUCCESS" in r.upper() for r in rows)
        # A right answer after nothing but red rows is the model's own guess, not the agent's work.
        return ok and good > 0, "%s ran %d time(s), %d green; %s" % (agent, len(rows), good, detail)
    return verify


def disk(name, *needles, folder=OUT, exact=None):
    def verify(answer, tables, page):
        path = os.path.join(folder, name)
        if not os.path.isfile(path):
            return False, "file not on disk: %s" % name
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        if exact is not None:
            return text.strip().replace("\r\n", "\n") == exact, "file content: %r" % text[:160]
        missing = [n for n in needles if n not in text]
        return not missing, "file content: %r" % text[:160]
    return verify


def memory_in_use(answer, tables, page):
    """She must repeat the live value her System-Metrics service sent her."""
    sent = [float(v) for v in re.findall(r"Actual system metrics: \{[^}]*'memory_usage': ([\d.]+)", K.server_log())]
    sent = [v for v in sent if v != 68.7]           # 68.7 is the service's built-in sample
    if not sent:
        return False, "she was never sent the live metrics"
    said = [float(v) for v in re.findall(r"\d+(?:\.\d+)?", answer)]
    return any(abs(v - sent[-1]) <= 1 for v in said), "sent to her: %s%%, she said: %s" % (sent[-1], said)


def written_code(answer, page):
    """Her code: opened in the canvas from its link, else as shown in the chat."""
    link = re.search(r"Load in canvas:\s*(.+?)\s*---", answer)
    if not link:
        return page.inner_text("body")
    page.locator("#chat-log a", has_text="Load in canvas").last.click()
    page.wait_for_timeout(1500)
    return page.evaluate("async n => (await fetch('/agent/load_canvas/' + encodeURIComponent(n) + '/')).text()",
                         link.group(1))


def code_works(answer, tables, page):
    found = re.search(r"(?:^|\n)((?:import \w+\s*\n|from \w+ import [\w, ]+\s*\n)*\s*def is_palindrome\(.*)",
                      written_code(answer, page), re.S)
    if not found:
        return False, "no is_palindrome function in her code"
    kept = []
    for line in found.group(1).splitlines():
        if kept and line.strip() and not line.startswith((" ", "\t", "import ", "from ", "def ")):
            break
        kept.append(line)
    source = "\n".join(kept)
    if re.search(r"import (?!re\b|string\b)|open\(|exec|eval|__", source):
        return False, "the code uses more than this check runs: %s" % source[:200]
    test = source + ("\nassert is_palindrome('A man, a plan, a canal: Panama')\n"
                     "assert not is_palindrome('Tlamatini')\nprint('OK')\n")
    done = subprocess.run([sys.executable, "-I", "-c", test], capture_output=True, text=True, timeout=20)
    return "OK" in done.stdout, "her code passed both checks" if "OK" in done.stdout else done.stderr[-250:]


ROWS_JS = """() => { const t = Array.from(document.querySelectorAll('#chat-log table')).pop();
  return t ? Array.from(t.rows).map(r => Array.from(r.cells).map(c => c.innerText.trim())) : []; }"""
PLANETS = {"Jupiter": (138000, 144000), "Saturn": (108000, 121500), "Uranus": (49500, 51500)}


def broken_rows(rows):
    """The planets that do not share a row with their own diameter."""
    bad = []
    for planet, (low, high) in PLANETS.items():
        cells = next((r for r in rows if any(planet.lower() in c.lower() for c in r)), [])
        numbers = [int(re.sub(r"\D", "", n)) for c in cells for n in re.findall(r"\d[\d,. ]{3,}", c)]
        if not any(low <= n <= high for n in numbers):
            bad.append(planet)
    return bad


def has_table(answer, tables, page):
    rows = page.evaluate(ROWS_JS)
    bad = broken_rows(rows)
    return not bad, "rows without their diameter: %s; rows shown: %s" % (bad or "none", rows)


def new_file(folder, suffix, words=(), since=None):
    def verify(answer, tables, page):
        found = [os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith(suffix)] \
            if os.path.isdir(folder) else []
        if not found:
            return False, "no %s in %s" % (suffix, folder)
        path = max(found, key=os.path.getmtime)
        size = os.path.getsize(path)
        text = ""
        if suffix == ".pdf":
            import fitz
            with fitz.open(path) as doc:
                text = " ".join(p.get_text() for p in doc)
        elif suffix == ".pptx":
            import pptx
            text = " ".join(s.text_frame.text for sl in pptx.Presentation(path).slides
                            for s in sl.shapes if s.has_text_frame)
        missing = [w for w in words if w.lower() not in " ".join(text.lower().split())]
        return size > 1000 and not missing, "%s, %d bytes%s" % (
            os.path.basename(path), size, ", missing words %s" % missing if missing else "")
    return verify


# ------------------------------------------------------------------ phases
def phase_shipped(page, tag):
    page.wait_for_timeout(3000)
    box = None
    for _ in range(60):
        box = page.evaluate(K.BOX_JS)
        cap = page.evaluate(K.CAPACITY_JS)
        if cap:
            break
        page.wait_for_timeout(1000)
    page.wait_for_timeout(3000)
    box = page.evaluate(K.BOX_JS)
    cap = page.evaluate(K.CAPACITY_JS) or {}
    brain = [ln for ln in K.server_log().splitlines() if "[MODEL-BRAIN] model=" in ln]
    asked = re.search(r"num_ctx=(\d+)", brain[-1]) if brain else None
    gauge = page.evaluate(K.GAUGE_JS)
    detail = "window asked for: %s tokens; Compact box %s; gauge %s" % (
        asked.group(1) if asked else "?", "ON and locked" if box and box["disabled"] else
        "ON" if box and box["checked"] else "OFF and not locked", gauge.get("tokens"))
    shot(page, "S1_shipped_window")
    CASES.append({"id": "s1", "title": "shipped window with the local model", "detail": detail, "box": box,
                  "ok": bool(box and box["checked"] and box["disabled"]),
                  "capacity": {k: v for k, v in cap.items() if not isinstance(v, (list, dict))}})
    say("[%s] s1 Compact mode locks by itself with the shipped window -> %s" %
        ("PASS" if CASES[-1]["ok"] else "FAIL", detail))


def compact_is_on(page, tag):
    box = K.wait_box(page, checked=True, disabled=True, timeout=120)
    shot(page, "%s_compact_on" % tag)
    ok = bool(box and box["checked"])
    CASES.append({"id": "%s0" % tag[0], "title": "Compact mode is ON for %s" % tag, "ok": ok, "detail": str(box)})
    say("[%s] Compact mode is ON (%s)" % ("PASS" if ok else "FAIL", box))
    K.close_compact_dialog(page)


def toggles(page, multi):
    K.set_toggle(page, C.SEL["t_multi_turn"], multi)
    K.set_toggle(page, C.SEL["t_exec_report"], multi)
    for key in ("t_ask_execs", "t_internet", "t_acpx"):
        K.set_toggle(page, C.SEL[key], False)


def wanted(cid, only):
    return not only or cid in only


def phase_chat(page, only):
    toggles(page, False)
    plan = [
        ("c1", "who she is", "Who are you? Answer in one sentence.", has("tlamatini"), {}),
        ("c2", "live system metrics", "What percentage of this computer's memory is in use right now?",
         memory_in_use, {}),
        ("c3", "writes code that runs", "Write a Python function called is_palindrome(text) that ignores case, "
         "spaces and punctuation. Give only the code, no example.", code_works, {}),
        ("c4", "Spanish", "En español y en una frase: ¿cuál es la capital de Australia y en qué año se fundó?",
         has("canberra", "1913"), {}),
        ("c5", "a small calculation", "A train leaves at 14:35 and arrives at 17:20 the same day. "
         "How many minutes does the trip take?", has("165"), {}),
        ("c6", "remembers the question before", "What vehicle was my previous question about? One word.",
         has("train"), {"keep_history": True}),
        ("c7", "a readable table", "Make a table with the three largest planets of the Solar System and "
         "their diameter in km.", has_table, {}),
        ("c8", "finds a file on disk", "Search for the file named inventory.txt inside the folder %s and tell me "
         "its full path." % WORK, has("inventory.txt"), {}),
    ]
    for cid, title, question, verify, extra in plan:
        if wanted(cid, only):
            run_case(page, cid, title, question, verify, **extra)
    if wanted("c9", only):
        say("-" * 78)
        say("loading notes.md as context (local embeddings: Nomic-Embed-Text)")
        clean_history(page)
        # Windows' own file window cannot be driven from here: use the page's ordinary file chooser instead.
        page.evaluate("() => { window.showOpenFilePicker = undefined; }")
        with page.expect_file_chooser(timeout=20000) as chooser:
            page.click("#open-button")
        chooser.value.set_files(os.path.join(WORK, "notes.md"))
        page.wait_for_timeout(2500)
        page.click("#context-button")
        page.wait_for_timeout(1500)
        if page.locator("#pdf-context-progress[open]").count():
            page.click("#pdf-context-continue")
        page.wait_for_timeout(2500)
        K.wait_idle(page, 300)
        shot(page, "c9_context_loaded")
        run_case(page, "c9", "answers from a loaded file", "According to the loaded context, from which pier does "
                 "the boat leave, at what time, and what is the captain's name?", has("14", "6:45", "ximena"),
                 keep_history=True)


def phase_tools(page, only):
    toggles(page, True)
    files = ["File-Creator", "Editor", "Grepper", "Globber"]
    plan = [
        ("m1", "File-Creator writes a file", "Create the file %s\\hello.txt with exactly these two lines:\n"
         "first line: maize\nsecond line: cacao" % OUT, files,
         ran("File-Creator", disk("hello.txt", exact="first line: maize\nsecond line: cacao"))),
        ("m2", "Grepper finds a word", "Using Grepper, search for JADE-4471 in the folder %s and tell me which "
         "files contain it." % WORK, files, ran("Grepper", has("inventory.txt", "letter.txt"))),
        ("m3", "Globber counts files", "Using Globber, how many .csv files are directly inside %s? Name them." % WORK,
         files, ran("Globber", has("sales.csv", "north.csv", "2|two"))),
        ("m4", "Editor changes one word", "Using Editor, in the file %s\\colors.txt change 'sky = red' to "
         "'sky = blue'." % WORK, files, ran("Editor", disk("colors.txt", folder=WORK,
                                                           exact="sky = blue\ngrass = green"))),
        ("m5", "Pythonxer computes a total", "Using Pythonxer, read %s\\sales.csv and add up the amount column. "
         "What is the total?" % WORK, ["Pythonxer"], ran("Pythonxer", has("4217.5|4,217.5"))),
        ("m6", "Executer runs a command", "Using Executer, run the command: python --version  and tell me the "
         "exact version.", ["Executer"], ran("Executer", has("%d.%d.%d" % sys.version_info[:3]))),
        ("m7", "two agents in one task", "Read %s\\sales.csv, add up the amount column with Pythonxer, and then "
         "save only that total as text in %s\\total.txt with File-Creator." % (WORK, OUT),
         ["Pythonxer", "File-Creator"], ran("Pythonxer", ran("File-Creator", disk("total.txt", "4217.5")))),
        ("m8", "a question with no agent needed", "What is the current date and time?", ["Executer"],
         has(time.strftime("%Y"))),
    ]
    for cid, title, question, agents, verify in plan:
        if wanted(cid, only):
            run_case(page, cid, title, question, verify, agents=agents)


def phase_agents(page, only):
    toggles(page, True)
    out = OUT
    plan = [
        ("a1", "Prompter", "Use Prompter with prompt='Name the largest ocean on Earth in one word' and tell me "
         "its answer.", ["Prompter"], ran("Prompter", has("pacific")), 420),
        ("a2", "Summarizer", "Use the Summarize Text agent with target_words=25 on this text and give me its "
         "summary: 'The library of the old town closed in March because of a water leak. Volunteers moved nine "
         "thousand books to the school gym. The town will reopen the library in October with a new roof.'",
         ["Summarizer"], ran("Summar", has("library", "october|roof|leak")), 420),
        ("a3", "File-Interpreter, short file", "Use File-Interpreter with reading_type='summarized' on "
         "%s\\notes.md and tell me the name of the boat." % WORK, ["File-Interpreter"],
         ran("File-Interpreter", has("colibri")), 420),
        ("a4", "File-Interpreter, long file (first line must survive)", "Use File-Interpreter with "
         "reading_type='summarized' on %s\\long_report.txt. From its summary, tell me the project code name and "
         "the closing code of the report." % WORK, ["File-Interpreter"],
         ran("File-Interpreter", has("OBSIDIAN-7302", "AMBER-1188")), 600),
        ("a5", "Image-Interpreter", "Use Image-Interpreter on the image %s\\sign.png. What text is written on it "
         "and which shapes and colors does it show?" % WORK, ["Image-Interpreter"],
         ran("Image-Interpreter", has("4826", "red", "blue", "circle", "square")), 900),
        ("a6", "PSer", "Use PSer to find the process that looks like 'chrome' and tell me its exact process name.",
         ["PSer"], ran("PSer", has("chrome.exe")), 480),
        ("a7", "Crawler", "Use Crawler on url='http://127.0.0.1:%d/' with content_mode='text' and "
         "system_prompt='Give the access word written in the page'. What is the access word?" % WEB_PORT,
         ["Crawler"], ran("Crawler", has("MARIPOSA-88")), 480),
        ("a8", "PDFer", "Use PDFer to make a one-page PDF titled 'Coffee guide' with a short heading and three "
         "bullet points about brewing coffee. Save it with output_dir='%s' and filename='coffee.pdf'." % out,
         ["PDFer"], ran("PDFer", new_file(out, ".pdf", ("coffee guide",))), 600),
        ("a9", "PPTXer", "Use PPTXer to make a presentation of three slides about honey bees, title 'Honey bees'. "
         "Save it with output_dir='%s' and filename='bees.pptx'." % out, ["PPTXer"],
         ran("PPTXer", new_file(out, ".pptx", ("bees",))), 700),
        ("a10", "LaTeXer", "Use LaTeXer to compile a one-page PDF that shows the quadratic formula with a title "
         "'Quadratic formula'. Save it with output_dir='%s' and filename='quadratic.pdf'." % out, ["LaTeXer"],
         ran("LaTeXer", lambda a, t, p: (os.path.isfile(os.path.join(out, "quadratic.pdf")),
                                         "quadratic.pdf on disk: %s" %
                                         os.path.isfile(os.path.join(out, "quadratic.pdf")))), 700),
        ("a11", "Talker (Orpheus, local)", "Use Talker with input_text='Good morning from Tlamatini', "
         "voice='tara', play_audio=false and output_dir='%s'. Tell me the status." % out, ["Talker"],
         ran("Talker", new_file(out, ".wav")), 700),
        ("a12", "Whisperer (faster-whisper, local)", "Use Whisperer with input_source='file' and "
         "audio_file='%s\\speech.wav' and tell me the transcript." % WORK, ["Whisperer"],
         ran("Whisperer", has("green suitcase", "nine|9")), 480),
        ("a13", "Video-Analyzer", "Use Video-Analyzer with analysis_type='summary' on %s\\clip.mp4. What moves in "
         "the video and what text is shown?" % WORK, ["Video-Analyzer"],
         ran("Video-Analyzer", has("circle|ball|dot", "55")), 1200),
        ("a14", "FlowCreator", "Use FlowCreator with prompt='Wait 5 seconds and then end' and "
         "flow_filename='wait5.flw' and output_dir='%s'. How many agents does the flow have?" % out,
         ["FlowCreator"], ran("FlowCreator", new_file(out, ".flw")), 1200),
    ]
    for cid, title, question, agents, verify, limit in plan:
        if wanted(cid, only):
            run_case(page, cid, title, question, verify, agents=agents, timeout=limit)


def phase_exact(page, only):
    """The same agents, but she is handed the finished request: is it the call or the agent that fails?"""
    toggles(page, True)
    def work(name):
        return os.path.join(WORK, name)
    code = "import csv; print(sum(float(r[\"amount\"]) for r in csv.DictReader(open(r\"%s\"))))" % work("sales.csv")
    plan = [
        ("x1", "Prompter", "Run prompt with prompt='Name the largest ocean on Earth in one word'",
         "its answer", ran("Prompter", has("pacific")), 420),
        ("x2", "Summarizer", "Summarize with input_text='The library of the old town closed in March because of a "
         "water leak. Volunteers moved nine thousand books to the school gym. The town will reopen the library in "
         "October with a new roof.' and target_words=25", "its summary",
         ran("Summar", has("library", "october|roof|leak")), 420),
        ("x3", "File-Interpreter", "Analyze file with path_filenames='%s' and reading_type='summarized'"
         % work("long_report.txt"), "the project code name and the closing code it reports",
         ran("File-Interpreter", has("OBSIDIAN-7302", "AMBER-1188")), 600),
        ("x4", "Image-Interpreter", "Analyze image with images_pathfilenames='%s' and prompt_user='Read the text "
         "and name every shape with its color'" % work("sign.png"), "the text, the shapes and the colors it reports",
         ran("Image-Interpreter", has("4826", "red", "blue", "circle", "square")), 900),
        ("x5", "File-Creator", "Create file with filepath='%s' and content='maize and cacao'"
         % os.path.join(OUT, "exact.txt"), "if the file was created",
         ran("File-Creator", disk("exact.txt", exact="maize and cacao")), 420),
        ("x6", "Pythonxer", "Run python with script='%s'" % code, "the number it printed",
         ran("Pythonxer", has("4217.5|4,217.5")), 420),
        ("x7", "Globber", "Run Globber with pattern='*.csv' and path='%s'" % WORK, "the files it found",
         ran("Globber", has("sales.csv", "north.csv")), 420),
        ("x8", "PDFer", "Create PDF with title='Coffee guide' and input_text='# Coffee guide\n\n- Use fresh water\n"
         "- Grind just before brewing\n- Brew for four minutes' and output_dir='%s' and filename='coffee.pdf'" % OUT,
         "where the PDF was saved", ran("PDFer", new_file(OUT, ".pdf", ("coffee guide",))), 600),
        ("x9", "PPTXer", "Run PPTXer with title='Honey bees' and input_text='# Honey bees\n\n## The hive\n- One queen\n"
         "- Many workers\n\n## The honey\n- Made from nectar' and output_dir='%s' and filename='bees.pptx'" % OUT,
         "where the presentation was saved", ran("PPTXer", new_file(OUT, ".pptx", ("bees",))), 700),
        ("x10", "Talker", "Run Talker with input_text='Good morning from Tlamatini' and voice='tara' and "
         "play_audio=false and output_dir='%s'" % OUT, "its status", ran("Talker", new_file(OUT, ".wav")), 700),
        ("x11", "LaTeXer", "Run LaTeXer with action='compile' and title='Quadratic formula' and "
         "filename='quadratic.pdf' and output_dir='%s' and input_text='The solutions are "
         "$x = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}$.'" % OUT, "where the PDF was saved",
         ran("LaTeXer", new_file(OUT, ".pdf", ("quadratic",))), 900),
    ]
    for cid, agent, request, wanted_back, verify, limit in plan:
        if wanted(cid, only):
            run_case(page, cid, agent + ", exact request", "Call the %s agent once. Copy this request to it word for "
                     "word and change nothing: %s  Then tell me %s." % (agent, request, wanted_back),
                     verify, agents=[agent], timeout=limit)


PHASES = {"shipped": phase_shipped, "chat": phase_chat, "tools": phase_tools, "agents": phase_agents,
          "exact": phase_exact}


# ------------------------------------------------------------------ main
def local_config(shipped):
    with open(K.BACKUP, "r", encoding="utf-8-sig") as fh:
        base = json.load(fh)
    update = {k: MODEL for k, v in base.items()
              if isinstance(v, str) and re.search(r"[:\-]cloud$", v.strip())}
    say("%d cloud model settings -> %s" % (len(update), MODEL))
    update.update({"context_compact_mode": "auto", "context_ceiling_tokens": 0})
    if shipped:
        update.update({"context_gauge_probe_enable": False, "context_gauge_probe_after_answer": False})
    else:
        update["ollama_num_ctx"] = WINDOW
    if THINK["off"]:
        update["model_brain_overrides"] = {MODEL: {"think": False}}
    K.write_config(update)
    left = [k for k, v in json.load(open(K.REAL_CONFIG, encoding="utf-8")).items()
            if isinstance(v, str) and re.search(r"[:\-]cloud$", v.strip())]
    return not left


def cloud_in_runs(since):
    """Any cloud model name in the logs or configs of the agents that ran."""
    hits = []
    for folder, _, names in os.walk(RUNS_ROOT):
        for name in names:
            path = os.path.join(folder, name)
            if name.endswith((".log", "config.yaml")) and os.path.getmtime(path) >= since:
                with open(path, "r", encoding="utf-8", errors="replace") as fh:
                    text = "\n".join(ln for ln in fh.read().splitlines() if not ln.lstrip().startswith("#"))
                hits += ["%s: %s" % (os.path.relpath(path, RUNS_ROOT), m) for m in CLOUD.findall(text)]
    return sorted(set(hits))


def run_phase(pw, phase, only):
    user = "local_%s" % phase
    if K.stop_server(K.PORT):
        time.sleep(2.0)
    if not local_config(phase == "shipped"):
        say("!! a cloud model is still configured - not running")
        return False
    ok, notes = P._repair_database(user, PASSWORD)
    say("database: %s" % notes)
    if not ok:
        return False
    C.USERNAME, C.PASSWORD = user, PASSWORD
    state = K.ensure_ready(C.BASE_URL, user, PASSWORD)
    if not state.get("ok"):
        say("!! ENVIRONMENT NOT READY: %s" % state.get("reason"))
        return False
    started = time.time()
    _TICKED["now"] = None
    browser, page = launch(pw)
    try:
        K.login(page)
        if not K.wait_idle(page, 300):
            say("!! the chat page never became ready")
            shot(page, "%s_not_ready" % phase)
            return False
        page.evaluate("() => window.TLM_VOICE && window.TLM_VOICE.setSilent(true)")
        if phase != "shipped":
            compact_is_on(page, phase)
        PHASES[phase](page, only)
    except Exception:                               # noqa: BLE001
        CASES.append({"id": phase, "title": "phase %s crashed" % phase, "ok": False,
                      "detail": traceback.format_exc()[-600:]})
        say(traceback.format_exc()[-900:])
        shot(page, "%s_crash" % phase)
    finally:
        try:
            browser.close()
        except Exception:                           # noqa: BLE001
            pass
        K.stop_server(K.PORT)
        time.sleep(1.5)
    shutil.copyfile(K.SERVER_LOG, os.path.join(RUN_DIR, "tlamatini_%s.log" % phase))
    log_names = sorted(set(CLOUD.findall(K.server_log())))
    run_names = cloud_in_runs(started)
    CASES.append({"id": "%s_cloud" % phase, "title": "no cloud model used in phase %s" % phase,
                  "ok": not log_names and not run_names,
                  "detail": "app log: %s; agent runs: %s" % (log_names or "none", run_names[:6] or "none")})
    say("[%s] no cloud model in phase %s -> %s" % ("PASS" if CASES[-1]["ok"] else "FAIL", phase, CASES[-1]["detail"]))
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="shipped,chat,tools,agents")
    ap.add_argument("--only", default="")
    ap.add_argument("--think", choices=("model", "off"), default="model",
                    help="off = Tlamatini asks the model not to think first (much faster)")
    args = ap.parse_args()
    THINK["off"] = args.think == "off"
    phases = [p for p in args.phase.split(",") if p in PHASES]
    only = [c for c in args.only.split(",") if c]
    os.makedirs(K.PHOTOS_DIR, exist_ok=True)
    tag = "_".join(phases) + ("_nothink" if THINK["off"] else "") + ("_part" if only else "")
    K.RUN_LOG = os.path.join(RUN_DIR, "run_%s.log" % tag)
    if os.path.isfile(K.RUN_LOG):
        os.remove(K.RUN_LOG)
    say("=" * 78)
    say("TLAMATINI WITH LOCAL MODELS ONLY - VISIBLE TEST   (Angela Lopez Mendoza)")
    say("model %s, window %d, phases %s %s" % (MODEL, WINDOW, phases, only or ""))
    say("=" * 78)
    os.environ["TLAMATINI_NO_AUDIO"] = "1"          # Talker saves the WAV and stays silent
    os.environ["TLAMATINI_LOG_FULL_ANSWERS"] = "1"  # test accounts only: keep her raw answers in the log
    if not self_check():
        return 4
    try:
        names = [m["name"] for m in json.load(urllib.request.urlopen(OLLAMA + "/api/tags", timeout=5))["models"]]
    except OSError as exc:
        say("!! NOT STARTED: Ollama does not answer at %s (%s)" % (OLLAMA, exc))
        return 6
    if MODEL not in names:
        say("!! NOT STARTED: Ollama does not have %s" % MODEL)
        return 6
    plugged, percent = power()
    say("power: %s, battery %d%%" % ("plugged in" if plugged else "ON BATTERY", percent))
    if not plugged:
        say("!! NOT STARTED: on battery the graphics card is slowed down and the times would not be fair")
        return 5
    shutil.copyfile(K.REAL_CONFIG, K.BACKUP)
    shutil.copyfile(MCPS, MCPS_BACKUP)
    sha = K.sha256(K.REAL_CONFIG)
    ready = True
    try:
        fixtures()
        WATCH.start()
        with sync_playwright() as pw:
            for phase in phases:
                ready = run_phase(pw, phase, only) and ready
    finally:
        WATCH.stop = True
        K.stop_server(K.PORT)
        shutil.copyfile(K.BACKUP, K.REAL_CONFIG)
        shutil.copyfile(MCPS_BACKUP, MCPS)
        say("config.json and external_mcps.json restored; config identical: %s" % (K.sha256(K.REAL_CONFIG) == sha))
        for left in (K.BACKUP, MCPS_BACKUP):        # they hold live keys
            os.remove(left)
        shutil.rmtree(os.path.join(RUN_DIR, "_shoter_runtime"), ignore_errors=True)
        say("refused although Send was back on: %d time(s)" % len(BUSY_AFTER_ANSWER))
        with open(os.path.join(RUN_DIR, "results_%s.json" % tag), "w", encoding="utf-8") as fh:
            json.dump(CASES, fh, indent=1, ensure_ascii=False)
    bad = [c for c in CASES if not c["ok"]]
    say("=" * 78)
    for case in CASES:
        say("%s  %-7s %5ss  %s" % ("PASS" if case["ok"] else "FAIL", case["id"][:7], case.get("seconds", "-"),
                                   case["title"]))
    say("VERDICT: %d of %d passed" % (len(CASES) - len(bad), len(CASES)))
    return 4 if not ready else 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
