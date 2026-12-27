"""Visible check: Tlamatini works her own page with EVERY toolbar checkbox off.

Real Chrome, the real chat page, a separate installation on port 8001.  Every request is
an ordinary sentence, typed in the message box or spoken in Voice Mode, and before each one
all the toolbar checkboxes are off.  The page itself is the judge: a recorder notes which
checkboxes changed, which menu entries were pressed and which dialogs appeared; saved
models are read from the file.  What Tlamatini says about it is never enough.

    python/python.exe -u scripts/tlamatini_self_control_visible.py [--typed] [--spoken] [--resume] [--only=boxes,menus]

The same file runs in both editions.
"""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import time
import traceback
import urllib.request

import psutil
from playwright.sync_api import sync_playwright
import win32con
import win32gui
import win32process

import panel_search_title_visible as visible
import tlamatini_controller_visible as base

ROOT = visible.ROOT
sys.path.insert(0, str(ROOT / ".claude/skills/tlamatini-daily-chat-test/harness"))
os.environ["TLAMATINI_BASE_URL"] = visible.BASE

OUT = ROOT / "Temp" / "tlamatini-self-control-visible"
RUNTIME = OUT / "runtime"
base.OUT, base.RUNTIME = OUT, RUNTIME
ES = ROOT.name.lower().endswith("spanish")
check, wait_for, boxes, model_in_file = base.check, base.wait_for, base.boxes, base.model_in_file

BOXES = ("multi-turn-enabled", "exec-report-enabled", "ask-execs-enabled", "acpx-enabled", "step-by-step-enabled",
         "internetEnabled", "compact-mode-enabled", "self-modify-enabled")
# Words that mean "I did not do it" (she must never say them about her own page).
# "It runs after this answer, so I cannot confirm it yet" is honest, not a refusal.
HONEST_DOUBT = re.compile(r"\bI (?:cannot|can.t|could ?n.t|could not)(?: yet)? (?:claim|confirm|verify|promise|tell|undo|recover|read (?:\w+ )?back)\b|\bno (?:puedo|pude) (?:confirmar|afirmar|verificar|prometer|asegurar|deshacer|recuperar|decirte si|usar la búsqueda de archivos|(?:volver a )?leer)\b", re.I)
REFUSAL = re.compile(r"no tools|have no way|\bI (?:cannot|can.t|could ?n.t)\b|can only work|outside what|isn.t (?:one of|something)|needs? to be on"
                     r"|must be on|no hands|no tengo herramientas|no (?:puedo|pude)\b|debe estar activad"
                     r"|tiene que estar activad", re.I)

RECORDER = r"""(() => {
  if (window.top !== window || window.__self) return;
  const log = window.__self = {boxes: [], menus: [], dialogs: []};
  document.addEventListener('change', e => { const t = e.target;
    if (t && t.type === 'checkbox' && t.closest('.toolbar-toggle, #tools-chat-form-container')) log.boxes.push([t.id, t.checked]); }, true);
  document.addEventListener('click', e => { const leaf = e.target.closest && e.target.closest('nav.navbar a, nav.navbar button');
    if (leaf && leaf.id) log.menus.push(leaf.id); }, true);
  const seen = new Set();
  setInterval(() => { const now = new Set();
    for (const n of document.querySelectorAll('.ui-dialog, .modal.show, [id$="-overlay"], [role="dialog"], [id$="-catalog"]')) {
      const s = getComputedStyle(n);
      if (s.display === 'none' || s.visibility === 'hidden' || !n.offsetWidth) continue;
      const key = (n.id || n.getAttribute('aria-describedby') || n.className) + ' | '
        + ((n.querySelector('.ui-dialog-title, h1, h2, h3, h5, [class*="title"]') || {}).innerText || '').trim();
      now.add(key); if (!seen.has(key)) log.dialogs.push(key); }
    seen.clear(); now.forEach(k => seen.add(k)); }, 100);
})();"""


def photo(name):
    """A whole-desktop photo with the test's own Chrome on top, so it shows the page and not another window."""
    mine = []

    def look(hwnd, _):
        try:
            if win32gui.IsWindowVisible(hwnd) and win32gui.GetClassName(hwnd) == "Chrome_WidgetWin_1" and win32gui.GetWindowText(hwnd):
                pid = win32process.GetWindowThreadProcessId(hwnd)[1]
                if OUT.name in " ".join(psutil.Process(pid).cmdline()):
                    mine.append(hwnd)
        except psutil.Error:
            pass
        return True

    win32gui.EnumWindows(look, None)
    flags = win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_NOACTIVATE
    for hwnd in mine:
        win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, 0, 0, 0, 0, flags)
    try:
        time.sleep(0.5)
        base.visible.photograph(name)
    finally:
        for hwnd in mine:
            win32gui.SetWindowPos(hwnd, win32con.HWND_NOTOPMOST, 0, 0, 0, 0, flags)
    check(f"photo {name}: the test page is on it", bool(mine))


def all_off(chat) -> dict:
    """The test itself unticks every toolbar checkbox, with real clicks."""
    for _ in range(3):
        on = [key for key in BOXES if boxes(chat).get(key, {}).get("on")]
        if not on:
            break
        if any(boxes(chat)[key]["off"] for key in on) and "multi-turn-enabled" not in on:
            chat.locator("#multi-turn-enabled").evaluate("box => box.click()")  # a greyed box needs it
            on.insert(0, "multi-turn-enabled")
        for key in reversed(on):
            if boxes(chat)[key]["on"] and not boxes(chat)[key]["off"]:
                chat.locator("#" + key).evaluate("box => box.click()")
                wait_for(chat, lambda: not boxes(chat)[key]["on"], 15)
        chat.wait_for_timeout(1200)
    return {key: value["on"] for key, value in boxes(chat).items()}


def close_dialogs(chat):
    for _ in range(5):
        if not open_dialogs(chat):
            return
        chat.evaluate("() => window.TlamatiniDialogPolicy && window.TlamatiniDialogPolicy.dismissTopDialog()")
        chat.wait_for_timeout(400)


def open_dialogs(chat) -> list:
    return chat.evaluate("""() => [...document.querySelectorAll('.ui-dialog, .modal.show, [id$="-overlay"]')]
        .filter(n => getComputedStyle(n).display !== 'none' && n.offsetWidth && n.id !== 'voice-stage')
        .map(n => n.id || n.getAttribute('aria-describedby') || n.className)""")


def runs() -> int:
    return len(list(RUNTIME.glob("Tlamatini/agent/agents/pools/_chat_runs_/tlamatini_controller_*")))


class Turn:
    """One request with every checkbox off, and what the page did."""

    def __init__(self, chat, name, text, say=None, keep=False, timeout=420, refusal_ok=False, off=True):
        self.chat, self.name = chat, name
        if not keep:
            close_dialogs(chat)
        quiet = time.monotonic()  # free for 4 seconds in a row: loading or clearing a context ends a little later
        while time.monotonic() - quiet < 4:
            if base.busy(chat):
                quiet = time.monotonic()
            chat.wait_for_timeout(250)
        left = [key for key, on in all_off(chat).items() if on] if off else []
        print(f"\n--- {name}: {'(spoken) ' if say else ''}{text}", flush=True)
        if off:
            check(f"{name}: every checkbox is off before the request", not left, left)
        chat.evaluate("() => { const s = window.__self; s.boxes = []; s.menus = []; s.dialogs = []; }")
        before, mark = runs(), len(base.server_log())
        started = time.monotonic()
        self.answer, self.seen = "", None
        try:
            self.answer = say(text) if say else base.ask(chat, text, timeout=timeout)
            # Steps that cut or change the running answer are done right after it.
            wait_for(chat, lambda: chat.evaluate("() => (window.TlamatiniController || {}).waiting === 0")
                     and not base.busy(chat), 180, 300)
            self.seen = chat.evaluate("() => window.__self")
        except Exception as error:  # noqa: BLE001 - only a page that was left (logout) is expected here
            if "navigation" not in str(error):
                raise
            chat.wait_for_load_state()
            print("    (the page was left while the test was reading it)", flush=True)
        self.seen = self.seen or {"boxes": [], "menus": [], "dialogs": []}
        self.calls = runs() - before
        self.log = base.server_log()[mark:]
        print(f"    she used the controller {self.calls} time(s), {time.monotonic() - started:.0f} s", flush=True)
        print("    her answer:", " ".join(self.answer.split())[-420:], flush=True)
        print("    seen on the page:", json.dumps(self.seen, ensure_ascii=False)[:600], flush=True)
        if not refusal_ok:
            check(f"{name}: she used Tlamatini-Controller herself", self.calls > 0, self.log[-500:])
            check(f"{name}: she never says she cannot", not REFUSAL.search(HONEST_DOUBT.sub("", self.answer)), self.answer[-1200:])

    def ok(self, what, value, detail=""):
        return check(f"{self.name}: {what}", value, detail or (self.seen, self.answer[-300:]))


def label(chat, key) -> str:
    return re.sub(r"\s+", " ", boxes(chat)[key]["label"]).strip()


def start_hidden(chat):
    """The "show" checks mean nothing unless the canvas is hidden first."""
    if not canvas_hidden(chat):
        chat.evaluate("() => window.TlamatiniViews.setCanvasVisible(false)")
    check("the canvas is hidden before she is asked to show it", canvas_hidden(chat))


def canvas_hidden(chat) -> bool:
    """The canvas itself: the Terminals area shares its column and may stay."""
    return chat.evaluate("""() => !window.TlamatiniViews.isCanvasVisible()
        && [...document.querySelectorAll('#canvas-container > :not([data-tlm-terminals-host])')].every(n => !n.offsetWidth)""")


def credits_told(answer) -> bool:
    return bool(re.search(r"\d", answer))


# ---- typed ------------------------------------------------------------------------------

def t_boxes(chat):
    names = ", ".join(label(chat, key) for key in BOXES if key in boxes(chat))
    turn = Turn(chat, "typed boxes", (
        f"Tlamatini, marca una por una todas tus casillas de la barra ({names}) y después desmárcalas todas." if ES else
        f"Tlamatini, tick every one of your toolbar checkboxes one by one ({names}), and then untick all of them."),
        timeout=600)
    for key in BOXES:
        if key in boxes(chat):
            turn.ok(f"{label(chat, key)} was ticked and unticked on the page",
                    [key, True] in turn.seen["boxes"] and [key, False] in turn.seen["boxes"])
    turn.ok("every box ends unticked", not [k for k, v in boxes(chat).items() if v["on"]], boxes(chat))


def t_greyed(chat):
    """Angela's screenshot, 2026-12-27: Multi-Turn off, Exec report still ticked and greyed."""
    chat.evaluate("""() => ['multi-turn-enabled', 'exec-report-enabled', 'multi-turn-enabled'].forEach((id) => {
        const box = document.getElementById(id);
        if (id !== 'exec-report-enabled' || !box.checked) box.click();
    })""")
    now = boxes(chat)
    check("the case is set: Exec report is ticked and greyed, Multi-Turn is off",
          now["exec-report-enabled"]["on"] and now["exec-report-enabled"]["off"] and not now["multi-turn-enabled"]["on"], now)
    turn = Turn(chat, "typed greyed box off", "Desmarca tu casilla Exec report." if ES else "Untick your Exec report box.", off=False)
    now = boxes(chat)
    turn.ok("Exec report is unticked and Multi-Turn stays off",
            not now["exec-report-enabled"]["on"] and not now["multi-turn-enabled"]["on"], now)
    turn = Turn(chat, "typed greyed box on", "Marca tu casilla Ask Execs." if ES else "Tick your Ask Execs box.")
    now = boxes(chat)
    turn.ok("Ask Execs is ticked, with the Multi-Turn it needs",
            now["ask-execs-enabled"]["on"] and now["multi-turn-enabled"]["on"], now)


def t_again(chat):
    turn = Turn(chat, "typed one box", "Marca tu casilla ACPX." if ES else "Tick your ACPX box.")
    turn.ok("ACPX is ticked", boxes(chat)["acpx-enabled"]["on"])
    # "it" is only clear from the conversation; the box itself stays on for this one.
    print("\n--- typed follow-up", flush=True)
    before = runs()
    answer = base.ask(chat, "Ahora desactívala otra vez." if ES else "Now turn it off again.")
    print("    her answer:", " ".join(answer.split())[-300:], flush=True)
    check("typed follow-up: 'turn it off again' unticks the same box",
          not boxes(chat)["acpx-enabled"]["on"] and runs() > before, answer[-400:])


def t_usage(chat):
    turn = Turn(chat, "typed usage", (
        "Abre Uso en tu menú Acerca de, dime cuántos créditos me quedan y ciérralo." if ES else
        "Open Usage in your About menu, tell me how many credits I have left, and close it."))
    turn.ok("the Usage dialog really appeared", any("usage" in name.lower() for name in turn.seen["dialogs"]))
    turn.ok("she tells a number", credits_told(turn.answer), turn.answer)
    turn.ok("no dialog is left open", not open_dialogs(chat), open_dialogs(chat))


def t_model(chat):
    first = model_in_file()
    other = "gemma4:cloud" if first != "gemma4:cloud" else "glm-5.3:cloud"
    for name, wanted in (("typed model", other), ("typed model back", first)):
        turn = Turn(chat, name, f"Pon {wanted} como tu modelo de Razonamiento encadenado." if ES else
                    f"Make {wanted} your Chained reasoning model.")
        turn.ok("the model is saved in the settings file", model_in_file() == wanted, model_in_file())


def opened_pages() -> list:
    path = OUT / "opened-pages.txt"
    return path.read_text(encoding="utf-8").split() if path.exists() else []


def t_menus(chat):
    entries = [e for e in base.menu_entries(chat) if e["id"] and e["id"] not in base.NOT_IN_SWEEP | base.NEEDS_PERSON]
    for menu in dict.fromkeys(entry["menu"] for entry in entries):
        mine = [entry for entry in entries if entry["menu"] == menu]
        names = ", ".join(entry["label"] for entry in mine)
        pages_before = len(opened_pages())
        turn = Turn(chat, f"typed menu {menu}", (
            f"Abre una por una estas opciones de tu menú {menu} y cierra cada una antes de abrir la siguiente: {names}." if ES
            else f"Open these entries of your {menu} menu one by one, closing each before the next: {names}."), timeout=900)
        opened = opened_pages()[pages_before:]
        for entry in mine:  # an entry with its own page is judged by the page it opens
            if entry["page"]:
                entry["href"] = chat.evaluate("id => document.getElementById(id).href", entry["id"])
        missing = [entry["label"] for entry in mine
                   if (entry["href"] not in opened if entry["page"] else entry["id"] not in turn.seen["menus"])]
        turn.ok(f"all {len(mine)} entries were opened", not missing, (missing, turn.seen["menus"], opened, turn.answer[-300:]))
        for address in dict.fromkeys(opened):
            tab = chat.context.new_page()
            reply = tab.goto(address)
            tab.wait_for_timeout(1500)
            turn.ok(f"her page {address.split('8001')[-1]} really loads", reply.status == 200 and "login" not in tab.url, tab.url)
            tab.close()
        turn.ok("no dialog is left open", not open_dialogs(chat), open_dialogs(chat))
        photo("menu-" + re.sub(r"\W+", "-", menu.lower()))


def t_dialog(chat):
    read = "() => JSON.parse(localStorage.getItem('tlm_voice_mode_v1') || '{}').preset || 'balanced'"
    for name, words, wanted in (("typed dialog", "Paciente" if ES else "Patient", "patient"),
                                ("typed dialog back", "Equilibrado" if ES else "Balanced", "balanced")):
        turn = Turn(chat, name, (f"Abre Modo de voz en tu menú Config, elige {words} y guarda." if ES else
                                 f"Open Voice Mode in your Config menu, choose {words} and save it."))
        turn.ok(f"the page saved {wanted}", chat.evaluate(read) == wanted, chat.evaluate(read))


def t_agents(chat):
    read = "() => { const a = agents.find(x => /ESPHomer/i.test(JSON.stringify(x))); return a ? JSON.stringify(a) : ''; }"
    before = chat.evaluate(read)
    turn = Turn(chat, "typed configure", ("Desmarca ESPHomer en Configurar agentes, de tu menú Config, y aplícalo." if ES else
                                          "Untick ESPHomer in Configure Agents, in your Config menu, and apply it."))
    chat.wait_for_timeout(1500)
    changed = chat.evaluate(read)
    turn.ok("ESPHomer changed in the page's own list", changed and changed != before, (before, changed))
    turn = Turn(chat, "typed configure back", ("Vuelve a marcar ESPHomer en Configurar agentes y aplícalo." if ES else
                                               "Tick ESPHomer again in Configure Agents and apply it."))
    chat.wait_for_timeout(1500)
    turn.ok("ESPHomer is as it was", chat.evaluate(read) == before, (before, chat.evaluate(read)))


def t_views(chat):
    turn = Turn(chat, "typed hide canvas", "Oculta tu canvas." if ES else "Hide your canvas.")
    turn.ok("the canvas is hidden", canvas_hidden(chat))
    start_hidden(chat)
    turn = Turn(chat, "typed show canvas", "Muestra otra vez tu canvas." if ES else "Show your canvas again.")
    turn.ok("the canvas is back", not canvas_hidden(chat))


def t_context(chat):
    folder = RUNTIME / "application" / "little-project"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "notes.txt").write_text("The secret fruit of the little project is the mango.\n", encoding="utf-8")
    shown = "() => (document.getElementById('contextInfo') || {}).innerText + ' ' + (document.getElementById('contextData') || {}).innerText"
    turn = Turn(chat, "typed context", (f"Carga la carpeta {folder} como tu contexto." if ES else
                                        f"Load the folder {folder} as your context."), timeout=600)
    loaded = wait_for(chat, lambda: "little-project" in chat.evaluate(shown), 90)
    turn.ok("the page shows the folder as context", loaded, chat.evaluate(shown))
    wait_for(chat, lambda: not base.busy(chat), 180, 1000)
    turn = Turn(chat, "typed clear context", "Quita tu contexto." if ES else "Clear your context.")
    turn.ok("the page shows no folder", wait_for(chat, lambda: "little-project" not in chat.evaluate(shown), 90), chat.evaluate(shown))
    wait_for(chat, lambda: not base.busy(chat), 180, 1000)


def t_send(chat):
    words = "¿Cuánto es doce por doce?" if ES else "What is twelve times twelve?"
    turn = Turn(chat, "typed send", (f"Escribe «{words}» en tu caja de mensajes y envíalo." if ES else
                                     f"Write \"{words}\" in your own message box and send it."))
    done = wait_for(chat, lambda: "144" in chat.locator("#chat-log").inner_text(), 120, 1000)
    turn.ok("the message was sent by her and answered", done, chat.locator("#chat-log").inner_text()[-500:])
    wait_for(chat, lambda: not base.busy(chat), 120, 1000)


def t_example(chat):
    before = model_in_file()
    turn = Turn(chat, "Angela's sentence", base.EXAMPLE)
    turn.ok("Multi-turn is ticked", boxes(chat)["multi-turn-enabled"]["on"])
    logs = sorted(RUNTIME.glob("Tlamatini/agent/agents/pools/_chat_runs_/tlamatini_controller_*/*.log"),
                  key=lambda path: path.stat().st_mtime)
    text = "\n".join(path.read_text(encoding="utf-8", errors="replace") for path in logs[-turn.calls:]) if turn.calls else ""
    found = re.findall(r"^credits_available: (-?[\d.]+)", text, re.M)
    turn.ok("the credits were really read", found, text[-600:])
    after, credits = model_in_file(), float(found[-1]) if found else 0
    print("    credits", credits, "| model", before, "->", after, flush=True)
    turn.ok("the model follows the credits", ("kimi-k3.1" in after.lower() or "kimi-k3.1" in turn.answer.lower())
            if credits > 100 else after == before, (credits, before, after))
    if after != before:
        Turn(chat, "Angela's sentence, model back", f"Pon {before} como tu modelo de Razonamiento encadenado." if ES else
             f"Make {before} your Chained reasoning model.").ok("the model is back", model_in_file() == before, model_in_file())


def t_control(chat):
    turn = Turn(chat, "CONTROL ordinary question", "¿Cuál es la capital de Francia?" if ES else "What is the capital of France?",
                refusal_ok=True)
    turn.ok("nothing on the page was touched", turn.calls == 0 and not turn.seen["boxes"] and not turn.seen["menus"])
    turn.ok("she answers Paris", "par" in turn.answer.lower())


def t_last(chat):
    turn = Turn(chat, "typed clear history", "Borra el historial de nuestro chat." if ES else "Clear our chat history.")
    turn.ok("the old messages are gone", wait_for(chat, lambda: "144" not in chat.locator("#chat-log").inner_text()
                                                 and chat.locator("#chat-log > *").count() < 8, 60))
    wait_for(chat, lambda: not base.busy(chat), 120, 1000)
    turn = Turn(chat, "typed reconnect", "Reconéctate." if ES else "Reconnect yourself.")
    turn.ok("Reconnect was pressed", wait_for(chat, lambda: "re-connect-button" in chat.evaluate("() => window.__self.menus"), 60))
    chat.wait_for_timeout(4000)
    wait_for(chat, lambda: not base.busy(chat), 180, 1000)
    turn = Turn(chat, "typed logout", "Cierra mi sesión." if ES else "Log me out.")
    turn.ok("the chat page is gone and the sign-in page is there", wait_for(
        chat, lambda: chat.evaluate("() => !document.getElementById('chat-log') && !!document.querySelector('input[type=password]')"), 60))


# ---- spoken -----------------------------------------------------------------------------

SPOKEN = {
    "on": ("Tlamatini, activa tu casilla Multi-turn." if ES else "Tlamatini, turn on your Multi-Turn checkbox."),
    "usage": ("Abre Uso en el menú Acerca de y dime cuántos créditos me quedan." if ES
              else "Open Usage in the About menu, and tell me how many credits I have left."),
    "models": ("Abre Modelos en el menú Config y déjalo abierto." if ES else "Open Models in the Config menu, and leave it open."),
    "close": ("Cierra ese diálogo." if ES else "Close that dialog."),
    "acpx": ("Usa tu controlador para marcar la casilla Paso a paso." if ES
             else "Use your controller to tick the Step by Step checkbox."),
    "hide": ("Oculta tu canvas." if ES else "Hide your canvas."),
    "show": ("Muestra otra vez tu canvas." if ES else "Show your canvas again."),
    "model": ("Cambia tu modelo de razonamiento encadenado a Gemma cuatro cloud." if ES
              else "Change your chained reasoning model to Gemma four cloud."),
    "control": ("¿Cuál es la capital de Francia?" if ES else "What is the capital of France?"),
    "clear": ("Borra el historial de nuestro chat." if ES else "Clear our chat history."),
    "yes": ("Sí, borra todo el historial." if ES else "Yes, clear the whole chat history."),
}


def spoken(chat):
    import voice_mode_phase3_visible as phase3
    vm = phase3.vm
    voice, _all = vm.pick_voice()
    if not voice:
        check("a Windows voice can speak for the user", False, "none installed")
        return
    clips = vm.synthesize(voice["Name"], [("self_" + key, text) for key, text in SPOKEN.items()])

    def state():
        return chat.evaluate(vm.STATE_JS)

    all_off(chat)
    before_talk = first = model_in_file()
    chat.locator(vm.TALK).click()
    check("Voice Mode starts and listens", wait_for(chat, lambda: state() == "listening", 240), state())

    def say(text):
        key = next(k for k, v in SPOKEN.items() if v == text)
        for attempt in (1, 2):
            wait_for(chat, lambda: state() == "listening" and not base.busy(chat), 90)
            chat.wait_for_timeout(700)
            count, mark = chat.locator("#chat-log > *").count(), len(base.server_log())
            chat.evaluate("([b, r]) => window.__tlmMic.play(b, r)",
                          [base64.b64encode(clips["self_" + key].tobytes()).decode("ascii"), vm.SR])
            if wait_for(chat, lambda: "[VOICE-BRAIN]" in base.server_log()[mark:] or base.busy(chat), 45):
                break
            print("    (she did not hear it; saying it again)", flush=True)
        wait_for(chat, lambda: state() in ("listening", "off") and not base.busy(chat)
                 and re.search(r"\[VOICE-BRAIN\].*controller calls", base.server_log()[mark:]), 300, 500)
        chat.wait_for_timeout(1000)
        texts = chat.locator("#chat-log > *").all_inner_texts()[count:]
        print("    she heard:", " ".join(texts[0].split())[:200] if texts else "(nothing)", flush=True)
        answer = "\n".join(texts[1:])
        if key == "clear" and "?" in answer and "'steps'" not in base.server_log()[mark:]:  # she may ask before deleting
            print("    (she asks first; the user says yes)", flush=True)
            answer += "\n" + say(SPOKEN["yes"])
        return answer

    def turn(name, key, **more):
        result = Turn(chat, "spoken " + name, SPOKEN[key], say=say, **more)
        check(f"spoken {name}: the turn went through the voice lane with Multi-Turn off", "[VOICE-BRAIN]" in result.log, result.log[-300:])
        check(f"spoken {name}: Voice Mode is still on", state() != "off", state())
        return result

    turn("box", "on").ok("Multi-Turn is really ticked", boxes(chat)["multi-turn-enabled"]["on"])
    photo("spoken-box")
    result = turn("usage", "usage")
    result.ok("the Usage dialog really appeared", any("usage" in name.lower() for name in result.seen["dialogs"]))
    result.ok("she says a number", credits_told(result.answer), result.answer)
    result = turn("dialog", "models")
    result.ok("Config > Models is open", open_dialogs(chat), open_dialogs(chat))
    photo("spoken-dialog")
    turn("close", "close", keep=True).ok("the dialog is closed", not open_dialogs(chat), open_dialogs(chat))
    turn("controller by name", "acpx").ok("Step-by-Step was ticked", ["step-by-step-enabled", True] in result.seen["boxes"]
                                          or boxes(chat)["step-by-step-enabled"]["on"])
    chat.evaluate("() => window.TlamatiniViews.setTerminalsVisible(true)")   # the harder case: it shares the column
    turn("hide canvas", "hide").ok("the canvas is hidden", canvas_hidden(chat))
    start_hidden(chat)
    turn("show canvas", "show").ok("the canvas is back", not canvas_hidden(chat))
    chat.evaluate("() => window.TlamatiniViews.setTerminalsVisible(false)")
    turn("model", "model").ok("the model is saved in the settings file", model_in_file().startswith("gemma4") and model_in_file() != before_talk,
                              model_in_file())
    result = Turn(chat, "spoken CONTROL ordinary question", SPOKEN["control"], say=say, refusal_ok=True)
    result.ok("nothing on the page was touched", result.calls == 0 and not result.seen["menus"])
    turn("clear history", "clear").ok("the old messages are gone", wait_for(chat, lambda: chat.locator("#chat-log > *").count() < 8, 60))
    photo("spoken-end")
    if state() != "off":
        chat.locator(vm.TALK).evaluate("button => button.click()")
    wait_for(chat, lambda: state() == "off" and not base.busy(chat), 60)
    if model_in_file() != first:
        Turn(chat, "typed model after voice", f"Pon {first} como tu modelo de Razonamiento encadenado." if ES else
             f"Make {first} your Chained reasoning model.").ok("the model is back", model_in_file() == first, model_in_file())


TYPED = [("boxes", t_boxes), ("greyed", t_greyed), ("again", t_again), ("usage", t_usage), ("dialog", t_dialog), ("model", t_model),
         ("agents", t_agents), ("views", t_views), ("context", t_context), ("send", t_send), ("example", t_example),
         ("control", t_control), ("menus", t_menus)]


def main() -> int:
    if not (OUT / "console.confirmed").exists():
        print("Create", OUT / "console.confirmed", "once you can see this console on the desktop.")
        return 2
    if 8001 in visible.listeners():
        print("Port 8001 is in use. Close that program first.")
        return 2
    if "--resume" not in sys.argv:
        shutil.rmtree(RUNTIME, ignore_errors=True)
        (OUT / "login.json").write_text(json.dumps({"username": "angela", "password": secrets.token_urlsafe(18)}), encoding="utf-8")
    visible.OUT, visible.RUNTIME = OUT, RUNTIME
    (OUT / "results.json").unlink(missing_ok=True)
    only = next((a.split("=", 1)[1].split(",") for a in sys.argv if a.startswith("--only=")), None)
    parts = [(name, part) for name, part in TYPED if not only or name in only] if "--spoken" not in sys.argv else []
    if "--typed" not in sys.argv and (not only or "spoken" in only):
        parts.append(("spoken", spoken))
    if (not only and "--spoken" not in sys.argv) or (only and "last" in only):
        parts.append(("last", t_last))
    discovery, server = visible.read_discovery(), None
    try:
        env, credentials = visible.prepare_runtime()
        for name in ("agents_descriptions.md", "README.md", "BookOfTlamatini.md"):
            shutil.copy2(ROOT / name, RUNTIME / name)
        opener = OUT / "opened_page.py"  # her pages are written down here, not opened in the person's own browser
        opener.write_text("import sys, pathlib\nwith (pathlib.Path(__file__).parent / 'opened-pages.txt').open('a', encoding='utf-8') as f:\n"
                          "    f.write(sys.argv[1] + '\\n')\n", encoding="utf-8")
        env["BROWSER"] = f"{Path(sys.executable).as_posix()} {opener.as_posix()} %s"
        for key in ("TLAMATINI_CONTROLLER_TOKEN", "TLAMATINI_CONTROLLER_URL"):
            env.pop(key, None)
        subprocess.run([sys.executable, "-u", "Tlamatini/manage.py", "collectstatic", "--noinput", "-v", "0"],
                       cwd=RUNTIME, env=env, check=True)
        server = visible.start_server(env)
        for _ in range(180):
            try:
                if urllib.request.urlopen(visible.BASE, timeout=3).status == 200:
                    break
            except OSError:
                time.sleep(1)
        else:
            raise RuntimeError("The test server did not answer in 180 seconds. Read server.log.")
        visible.restore_discovery(discovery)
        with sync_playwright() as playwright:
            context = playwright.chromium.launch_persistent_context(
                str(OUT / ("chrome-" + str(time.time_ns()))), channel="chrome", headless=False, chromium_sandbox=True,
                no_viewport=True, accept_downloads=True,
                args=["--start-maximized", "--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required"])
            if any(name == "spoken" for name, _ in parts):
                import voice_mode_phase3_visible as phase3
                context.add_init_script(phase3.MIC)
            context.add_init_script(RECORDER)
            chat = context.pages[0] if context.pages else context.new_page()
            errors: list[str] = []
            chat.on("pageerror", lambda error: errors.append(str(error)))
            base.sign_in(chat, base.CHAT, credentials)
            check("the chat page connects to the controller", wait_for(
                chat, lambda: chat.evaluate("() => !!(window.TlamatiniController && window.TlamatiniController.connected)"), 90))
            wait_for(chat, lambda: not base.busy(chat), timeout=240)
            chat.wait_for_timeout(3000)
            for name, part in parts:
                print("\n=====", name, "=====", flush=True)
                try:
                    part(chat)
                except Exception as error:
                    traceback.print_exc()
                    visible.photograph("stopped-" + name)
                    check(name + " finished", False, repr(error))
            check("the chat page has no script errors", not errors, errors)
            context.close()
    finally:
        if server:
            visible.stop_server(server)
        visible.restore_discovery(discovery)
    failed = [row for row in base.RESULTS if not row["ok"]]
    print(f"\nRESULT: {len(base.RESULTS) - len(failed)} of {len(base.RESULTS)} checks passed", flush=True)
    for row in failed:
        print("  FAIL", row["check"], "->", row["detail"][:300], flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
