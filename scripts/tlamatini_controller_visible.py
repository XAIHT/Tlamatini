"""Visible check of Tlamatini-Controller on the real chat page, in real Chrome.

It prepares a separate installation with its own database on port 8001, signs in, and
lets the agent work the chat page three ways: from a canvas flow, from a chat request
with Multi-Turn off, and from a chat request in Compact mode.  The answers of the agent
are never trusted alone: every checkbox, dialog and saved model is read again from the
page or from the file.  Shoter photographs the whole desktop.

Run it from a console you can see:

    python/python.exe -u scripts/tlamatini_controller_visible.py [--no-chat] [--resume] [--only=menus,parametrizer]
"""
from __future__ import annotations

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
import urllib.error
import urllib.request

from playwright.sync_api import expect, sync_playwright

import panel_search_title_visible as visible

ROOT = visible.ROOT
OUT = ROOT / "Temp" / "tlamatini-controller-visible"
RUNTIME = OUT / "runtime"
CHAT = visible.BASE + "/agent/agent/"
ACP = visible.BASE + "/agent/agentic_control_panel/"
NAME = "Tlamatini-Controller"
EXAMPLE = ("Tlamatini, please activate your Multi-turn checkbox, then check in your Usage of About menu "
           "the Usage credits available and if the credits are more than 100 then set the model "
           "Kimi-k3.1:cloud as the Chained reasoning model in its Models entry of the menu Config")

# The Windows file dialogs of these entries open only for a person's own click.
NEEDS_PERSON = {"open-button", "set-file-context"}
# They leave the page, close it or open a Windows dialog: checked on their own or left to the person.
NOT_IN_SWEEP = {"logout-button", "re-connect-button", "save-as-button", "set-dir-context", "views-reset-all",
                "clear-context", "contextMobile", "view-context-dir-in-canvas"}

RESULTS: list[dict] = []


def check(name: str, ok, detail: str = "") -> bool:
    ok = bool(ok)
    RESULTS.append({"check": name, "ok": ok, "detail": str(detail)[:600]})
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else "  -> " + str(detail)[:600]), flush=True)
    (OUT / "results.json").write_text(json.dumps(RESULTS, indent=2, ensure_ascii=False), encoding="utf-8")
    return ok


def wait_for(page, test, timeout=60.0, pause=250):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        value = test()
        if value:
            return value
        page.wait_for_timeout(pause)
    return test()


# ---- the canvas -------------------------------------------------------------------------

def graph(values: dict) -> dict:
    node = NAME.lower() + "-1"
    return {
        "schemaVersion": 2,
        "nodes": [
            {"id": "starter-1", "text": "Starter", "left": "60px", "top": "100px"},
            {"id": node, "text": NAME, "left": "320px", "top": "100px", "configData": values},
            {"id": "ender-1", "text": "Ender", "left": "620px", "top": "100px"},
        ],
        "connections": [
            {"sourceIndex": 0, "targetIndex": 1, "sourceId": "starter-1", "targetId": node,
             "inputSlot": 0, "outputSlot": 0},
            {"sourceIndex": 1, "targetIndex": 2, "sourceId": node, "targetId": "ender-1",
             "inputSlot": 0, "outputSlot": 0},
        ],
        "artifacts": {},
    }


def confirm(page):
    button = page.locator(".ui-dialog:visible button").filter(
        has_text=re.compile(r"^(Continue!?|Yes|OK|Run)$"))
    if button.count():
        button.last.click()


def dismiss(page):
    for _ in range(6):
        if not page.locator(".ui-dialog:visible").count():
            return
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)


def pool_log() -> str:
    logs = sorted((RUNTIME / "Tlamatini/agent/agents/pools").rglob("tlamatini_controller_1.log"),
                  key=lambda path: path.stat().st_mtime)
    return logs[-1].read_text(encoding="utf-8", errors="replace") if logs else ""


def section(text: str) -> dict:
    found = re.findall(r"INI_SECTION_TLAMATINI_CONTROLLER<<<\n(.*?)>>>END_SECTION_TLAMATINI_CONTROLLER",
                       text, re.S)
    if not found:
        return {}
    header, _, body = found[-1].partition("\n\n")
    values = dict(line.split(": ", 1) if ": " in line else (line.rstrip(":"), "")
                  for line in header.splitlines() if line.strip())
    values["body"] = body
    return values


def open_file(acp, path, boxes):
    acp.bring_to_front()
    dismiss(acp)
    if acp.locator("#canvas-content .canvas-item").count():
        acp.locator("#file-dropdown").click()
        acp.locator("#file-close-button").click()
        acp.wait_for_timeout(300)
        confirm(acp)
        expect(acp.locator("#canvas-content .canvas-item")).to_have_count(0, timeout=30000)
    acp.locator("#file-dropdown").click()
    with acp.expect_file_chooser() as chooser:
        acp.locator("#file-open-button").click()
    chooser.value.set_files(str(path))
    expect(acp.locator("#canvas-content .canvas-item")).to_have_count(boxes, timeout=30000)
    acp.wait_for_timeout(500)
    dismiss(acp)


def open_graph(acp, flow, case):
    path = OUT / (case + ".flw")
    path.write_text(json.dumps(flow, indent=2), encoding="utf-8")
    open_file(acp, path, len(flow["nodes"]))


def open_flow(acp, steps, case, **extra):
    open_graph(acp, graph({"steps": "\n".join(steps), **extra}), case)


def run_flow(chat, acp, steps, case, timeout=300, **extra) -> dict:
    """Load a flow, press Start, and watch the chat page while the agent works on it."""
    open_flow(acp, steps, case, **extra)
    before = pool_log()
    acp.locator("#btn-start").click()
    acp.wait_for_timeout(300)
    confirm(acp)
    acp.wait_for_timeout(700)
    chat.bring_to_front()
    print("Flow", case, "started:", len(steps), "step(s)", flush=True)
    result = wait_for(chat, lambda: section(pool_log()) if pool_log() != before else None, timeout=timeout)
    (OUT / (case + ".log")).write_text(pool_log(), encoding="utf-8")
    visible.photograph(case)
    acp.bring_to_front()
    wait_for(acp, lambda: not acp.locator("#btn-stop").is_enabled(), timeout=90)
    dismiss(acp)
    return result or {}


# ---- with Parametrizer --------------------------------------------------------------------
def chain(*boxes) -> dict:
    """A flow file with the boxes joined one after another: (name on the canvas, its settings)."""
    names = [text.lower() + "-1" for text, _ in boxes]
    nodes = [{"id": name, "text": text, "left": f"{40 + 230 * i}px", "top": "150px",
              **({"configData": values} if values else {})} for i, (name, (text, values)) in enumerate(zip(names, boxes))]
    wires = [{"sourceIndex": i, "targetIndex": i + 1, "sourceId": names[i], "targetId": names[i + 1],
              "inputSlot": 0, "outputSlot": 0} for i in range(len(names) - 1)]
    return {"schemaVersion": 2, "nodes": nodes, "connections": wires, "artifacts": {}}


def press_start(chat, acp, case, finished, timeout=300):
    acp.locator("#btn-start").click()
    acp.wait_for_timeout(300)
    confirm(acp)
    acp.wait_for_timeout(700)
    chat.bring_to_front()
    print("Flow", case, "started", flush=True)
    result = wait_for(chat, finished, timeout=timeout)
    (OUT / (case + ".log")).write_text(pool_log(), encoding="utf-8")
    visible.photograph(case)
    acp.bring_to_front()
    wait_for(acp, lambda: not acp.locator("#btn-stop").is_enabled(), timeout=90)
    dismiss(acp)
    return result


def open_mapping(acp) -> dict:
    """Double-click Parametrizer and read what its dialog offers."""
    acp.locator("#canvas-content .canvas-item").filter(has_text="Parametrizer").dblclick()
    acp.locator("#parametrizer-dialog-overlay").wait_for(timeout=15000)
    acp.wait_for_timeout(600)
    return acp.evaluate("""() => {
        const all = (kind, key) => [...document.querySelectorAll('.parametrizer-' + kind)].map((el) => el.dataset[key]);
        return {fields: all('source-item', 'field'), settings: all('target-item', 'param'),
                markers: all('target-marker-item', 'marker'),
                lines: document.querySelectorAll('#parametrizer-dialog-overlay path[data-mapping-key]').length};
    }""")


def join(acp, offered, field, marker):
    acp.locator(f'.parametrizer-source-item[data-field="{field}"]').click()
    name = next(value for value in offered["markers"] if value.strip("{}") == marker)
    acp.locator(f'.parametrizer-target-marker-item[data-marker="{name}"]').click()


def save_mapping(acp):
    acp.locator("#parametrizer-dialog-overlay button").filter(
        has_text=re.compile(r"^(Save Mappings|Guardar mapeos)$")).click()
    acp.locator("#parametrizer-dialog-overlay").wait_for(state="detached", timeout=15000)


def the_parametrizer(chat, acp):
    """Its results go into another agent, and another agent's results go into its steps."""
    before = model_in_file()
    other = "gemma4:cloud" if before != "gemma4:cloud" else "glm-5.3:cloud"

    # 1. Tlamatini-Controller -> Parametrizer -> File-Creator, joined by hand and saved as a flow file.
    note = OUT / "from-the-controller.txt"
    note.unlink(missing_ok=True)
    open_graph(acp, chain(("Starter", None),
                          (NAME, {"steps": "read usage\nread model Chained reasoning"}), ("Parametrizer", None),
                          ("File-Creator", {"file_path": note.as_posix(),
                                            "content": "Credits: {credits}\nModel: {model}\nResult: {result}"}),
                          ("Ender", None)), "mapping-source")
    offered = open_mapping(acp)
    needed = {"status", "value", "credits_available", "model", "checkbox", "message", "response_body"}
    check("the mapping dialog offers the controller's results", needed <= set(offered["fields"]), offered)
    join(acp, offered, "credits_available", "credits")
    join(acp, offered, "model", "model")
    join(acp, offered, "status", "result")
    acp.wait_for_timeout(400)
    visible.photograph("mapping-source-dialog")
    save_mapping(acp)
    saved = OUT / "mapping-saved.flw"
    acp.once("dialog", lambda box: box.accept("mapping-saved"))
    acp.locator("#file-dropdown").click()
    with acp.expect_download() as download:
        acp.locator("#save-as-button").click()
    download.value.save_as(saved)
    acp.wait_for_timeout(500)
    dismiss(acp)
    open_file(acp, saved, 5)
    again = open_mapping(acp)
    check("the saved flow brings its three mappings back", again["lines"] == 3, again)
    save_mapping(acp)
    log_before = pool_log()
    text = press_start(chat, acp, "mapping-source-run",
                       lambda: note.read_text(encoding="utf-8") if note.exists() and pool_log() != log_before else None)
    result = section(pool_log())
    check("File-Creator writes the credits, the model and the result",
          text and text.replace("\r", "").strip() == f"Credits: {result.get('credits_available')}\nModel: {before}\nResult: completed"
          and result.get("credits_available"), (text, result))

    # 2. Grepper -> Parametrizer -> Tlamatini-Controller: another agent names the model.
    choice = OUT / "the-model.txt"
    choice.write_text(other + "\n", encoding="utf-8")
    reads = {"path": choice.as_posix(), "output_mode": "lines", "line_numbers": False}
    open_graph(acp, chain(("Starter", None), ("Grepper", reads), ("Parametrizer", None),
                          (NAME, {"steps": "set model Chained reasoning = {choice}\nread model Chained reasoning\n"
                                           "set field chat-message-input = Now using {{model.chained_reasoning}}"}),
                          ("Ender", None)), "mapping-target")
    offered = open_mapping(acp)
    markers = [value.strip("{}") for value in offered["markers"]]
    check("the dialog offers the marker, not the agent's own variable", markers == ["choice"], offered)
    check("the dialog keeps the internal ticket out", "steps" in offered["settings"] and "ticket" not in offered["settings"], offered)
    join(acp, offered, "response_body", "choice")
    acp.wait_for_timeout(400)
    visible.photograph("mapping-target-dialog")
    save_mapping(acp)
    log_before = pool_log()
    result = press_start(chat, acp, "mapping-target-run",
                         lambda: section(pool_log()) if pool_log() != log_before else None) or {}
    check("another agent's result sets the model", result.get("status") == "completed" and model_in_file() == other,
          (model_in_file(), result))
    box = chat.locator("#chat-message-input")
    check("the agent's own variable still works beside a marker", box.input_value() == "Now using " + other, box.input_value())

    # 3. Text from another agent stays text, even when a line of it reads like a step.
    words = 'Good morning, "Angela".\npress Reconnect\nuncheck Multi-turn; {{credits}} and {braces}'
    choice.write_text(words + "\n", encoding="utf-8")
    joined = [{"source_field": "response_body", "target_param": "steps", "target_marker": "text"}]
    open_graph(acp, chain(("Starter", None), ("Grepper", reads), ("Parametrizer", {"_parametrizer_mappings": joined}),
                          (NAME, {"steps": "set field chat-message-input = {text}\nread model Chained reasoning"}),
                          ("Ender", None)), "mapping-text")
    log_before = pool_log()
    result = press_start(chat, acp, "mapping-text-run",
                         lambda: section(pool_log()) if pool_log() != log_before else None) or {}
    check("text from another agent is typed, never obeyed",
          result.get("status") == "completed" and result.get("steps_total") == "2"
          and box.input_value().strip() == words, (box.input_value(), result))
    box.fill("")
    run_flow(chat, acp, ["set model Chained reasoning = " + before], "mapping-model-back")
    check("the model is back as it was", model_in_file() == before, model_in_file())


# ---- the chat page ----------------------------------------------------------------------

def boxes(chat) -> dict:
    """Every toolbar checkbox, read by this script and not by the agent's own code."""
    return chat.evaluate("""() => Object.fromEntries(
        [...document.querySelectorAll('.toolbar-toggle input[type=checkbox], #internetEnabled')]
          .map(box => [box.id, {on: box.checked, off: box.disabled,
               label: (box.closest('label') || document.querySelector(`label[for="${box.id}"]`)
                       || box.parentElement).innerText.replace(/🔒/g, '').trim()}]))""")


def menu_entries(chat) -> list:
    return chat.evaluate("""() => [...document.querySelectorAll('nav.navbar .dropdown-menu a, nav.navbar .dropdown-menu button')]
        .map(leaf => ({id: leaf.id, label: leaf.textContent.replace(/\\s+/g, ' ').trim(),
              menu: (leaf.closest('.dropdown')?.querySelector('[data-bs-toggle], [id$=-menu-button]')?.textContent || '')
                    .replace(/\\s+/g, ' ').trim(), page: leaf.target === '_blank'}))""")


def busy(chat) -> bool:
    return chat.evaluate("() => /cancel/i.test(document.getElementById('chat-message-submit').innerText"
                         " || document.getElementById('chat-message-submit').value || '')")


def ask(chat, text, timeout=600) -> str:
    chat.bring_to_front()
    wait_for(chat, lambda: not busy(chat), timeout=120)
    count = chat.locator("#chat-log > *").count()
    chat.locator("#chat-message-input").fill(text)
    chat.locator("#chat-message-submit").click()
    chat.wait_for_timeout(2500)
    wait_for(chat, lambda: not busy(chat), timeout=timeout, pause=1000)
    chat.wait_for_timeout(1500)
    return "\n".join(chat.locator("#chat-log > *").all_inner_texts()[count:])


def model_in_file(key="chained-model") -> str:
    path = RUNTIME / "Tlamatini/agent/config.json"
    return str(json.loads(path.read_text(encoding="utf-8-sig")).get(key))


def server_log() -> str:
    path = OUT / "server.log"
    return path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""


def sign_in(page, address, credentials):
    page.goto(address)
    if page.locator("#id_username").count() and page.locator("#id_username").is_visible():
        page.locator("#id_username").fill(credentials["username"])
        page.locator("#id_password").fill(credentials["password"])
        page.locator('button[type="submit"], input[type="submit"]').first.click()
        page.goto(address)


# ---- the checks -------------------------------------------------------------------------

def the_canvas(chat, acp):
    expect(acp.locator("#agents-list")).to_have_attribute("aria-busy", "false", timeout=60000)
    names = acp.locator(".agent-tool-item").evaluate_all("nodes => nodes.map(n => n.dataset.content || n.innerText.trim())")
    mine = [name for name in names if "controller" in name.lower()]
    check("the panel lists exactly one Tlamatini-Controller, spelled right", mine == [NAME], mine)
    open_flow(acp, ["read usage"], "look")
    colors = acp.evaluate("""() => [...document.querySelectorAll('#canvas-content .canvas-item')]
        .map(node => [node.id, getComputedStyle(node).backgroundImage, node.className])""")
    own = [row for row in colors if "controller" in row[0]]
    check("its box has its own color", own and "tlamatini-controller-agent" in own[0][2] and "212, 175, 55" in own[0][1], own)
    visible.photograph("canvas-color")


def the_checkboxes(chat, acp):
    start = boxes(chat)
    print("Checkboxes on the page:", {key: value["label"] for key, value in start.items()}, flush=True)
    steps = ["set checkbox Multi-turn = on"]
    for key, value in start.items():
        if key != "multi-turn-enabled":
            steps += [f"set checkbox {value['label']} = on", f"read checkbox {value['label']}",
                      f"set checkbox {value['label']} = off", f"read checkbox {value['label']}"]
    steps += ["read checkbox Multi-turn"]
    result = run_flow(chat, acp, steps, "checkboxes", timeout=420, stop_on_error=False)
    check("the flow sets and reads every checkbox", result.get("status") == "completed", result)
    now = boxes(chat)
    check("Multi-turn is really ticked on the page", now["multi-turn-enabled"]["on"], now)
    left = [key for key, value in now.items() if value["on"] and key != "multi-turn-enabled"]
    check("the others are really unticked on the page", not left, left)
    result = run_flow(chat, acp, [f"set checkbox {value['label']} = {'on' if value['on'] else 'off'}"
                                  for value in start.values()], "checkboxes-back", timeout=300, stop_on_error=False)
    now = boxes(chat)
    check("every checkbox is back as it was", {k: v["on"] for k, v in now.items()} == {k: v["on"] for k, v in start.items()},
          (now, result.get("body", "")))
    is_now, is_not = ("on", "off") if now["multi-turn-enabled"]["on"] else ("off", "on")
    old, new = ("on", "off") if now["acpx-enabled"]["on"] else ("off", "on")
    result = run_flow(chat, acp, [f"if checkbox Multi-turn is {is_now} then set checkbox ACPX = {new}",
                                  f"if checkbox Multi-turn is {is_not} then set checkbox ACPX = {old}"], "checkbox-condition")
    check("a condition reads the checkbox by itself", boxes(chat)["acpx-enabled"]["on"] == (new == "on")
          and result.get("steps_done") == "1" and result.get("steps_skipped") == "1", result)
    run_flow(chat, acp, [f"set checkbox ACPX = {old}"], "checkbox-condition-back")


def the_menus(chat, acp):
    entries = [entry for entry in menu_entries(chat) if entry["id"] not in NOT_IN_SWEEP]
    steps, wanted = [], []
    for entry in entries:
        steps += [f"open menu {entry['menu']} > {entry['label']}", "close"]
        wanted.append(entry)
    bad, lines = [], {}
    half = 2 * ((len(wanted) + 1) // 2)  # one run takes 60 steps at most
    for part, chunk in enumerate((steps[:half], steps[half:])):
        result = run_flow(chat, acp, chunk, f"menus-{part + 1}", timeout=900, stop_on_error=False,
                          step_timeout_seconds=45)
        for line in result.get("body", "").splitlines():
            if re.match(r"\d+\. ", line):
                lines[part * half + int(line.split(".")[0])] = line
    for index, entry in enumerate(wanted):
        line = lines.get(2 * index + 1, "missing: " + entry["label"])
        if entry["id"] in NEEDS_PERSON:
            if "FAILED" not in line:
                bad.append(line)
        elif "DONE" not in line and "SCHEDULED" not in line:
            bad.append(line)
    print("Menu entries worked:", len(wanted) - len(bad), "of", len(wanted), flush=True)
    check(f"every menu entry opens ({len(wanted)})", not bad, bad)
    pages = (OUT / "opened-pages.txt").read_text(encoding="utf-8").split() if (OUT / "opened-pages.txt").exists() else []
    expected = [entry for entry in entries if entry["page"]]
    check("entries that open another page really open it", len(set(pages)) >= len(expected), (pages, expected))
    visible_dialogs = chat.evaluate("() => [...document.querySelectorAll('.ui-dialog, .modal.show, [id$=-overlay]')]"
                                    ".filter(n => n.offsetParent !== null || getComputedStyle(n).position === 'fixed' && getComputedStyle(n).display !== 'none' && n.offsetWidth)"
                                    ".map(n => n.id || n.className)")
    check("no dialog is left open", not visible_dialogs, visible_dialogs)


def the_model(chat, acp, credentials):
    before = model_in_file()
    other = "gemma4:cloud" if before != "gemma4:cloud" else "glm-5.3:cloud"
    result = run_flow(chat, acp, ["read usage", "read model Chained reasoning",
                                  f"if usage.credits_available >= 0 then set model Chained reasoning = {other}",
                                  "read model Chained reasoning"], "model")
    print("Credits:", result.get("credits_available"), "| model:", result.get("model"), flush=True)
    check("a true condition sets the model", result.get("status") == "completed" and other in result.get("model", ""), result)
    check("the model is really saved", model_in_file() == other, model_in_file())
    result = run_flow(chat, acp, [f"set model Chained reasoning = {before}",
                                  "if usage.credits_available < 0 then set model Chained reasoning = " + other], "model-back")
    check("a false condition leaves the model alone",
          model_in_file() == before and result.get("steps_skipped") == "1", (model_in_file(), result))


def the_refusals(chat, acp):
    result = run_flow(chat, acp, ["set checkbox This box does not exist = on"], "unknown-box")
    check("CONTROL: a checkbox that does not exist is reported as failed",
          result.get("status") == "failed" and result.get("success", "").lower() == "false", result)
    copy = OUT / "alone"
    shutil.rmtree(copy, ignore_errors=True)
    shutil.copytree(RUNTIME / "Tlamatini/agent/agents/tlamatini_controller", copy)
    env = {key: value for key, value in os.environ.items() if not key.startswith("TLAMATINI_CONTROLLER")}
    env["PYTHONIOENCODING"] = "utf-8"
    subprocess.run([sys.executable, "tlamatini_controller.py"], cwd=copy, env=env, timeout=120)
    alone = section((copy / "alone.log").read_text(encoding="utf-8", errors="replace"))
    check("without Tlamatini it refuses to work", alone.get("status") == "refused", alone)
    request = urllib.request.Request(visible.BASE + "/agent/tlamatini_controller/api/", data=b'{"op": "page"}',
                                     headers={"Content-Type": "application/json", "X-Tlamatini-Controller-Token": "wrong"})
    try:
        code = urllib.request.urlopen(request, timeout=15).status
    except urllib.error.HTTPError as error:
        code = error.code
    check("a wrong token is refused", code in (401, 403), code)


def controller_answered(since: int) -> str:
    return "\n".join(line for line in server_log()[since:].splitlines() if "tlamatini_controller" in line.lower())


def the_chat(chat):
    chat.bring_to_front()
    for key in ("multi-turn-enabled",):
        if chat.locator("#" + key).is_checked():
            chat.locator("#" + key).uncheck()
    before, mark = model_in_file(), len(server_log())
    answer = ask(chat, EXAMPLE)
    (OUT / "chat-example.txt").write_text(answer, encoding="utf-8")
    print("ANSWER:", answer[:900], flush=True)
    visible.photograph("chat-example")
    check("Angela's sentence, Multi-Turn off: the agent was called", controller_answered(mark), server_log()[mark:][-600:])
    check("Angela's sentence: Multi-turn is really ticked", chat.locator("#multi-turn-enabled").is_checked())
    after = model_in_file()
    runs = sorted(RUNTIME.glob("Tlamatini/agent/agents/pools/_chat_runs_/tlamatini_controller_*/*.log"),
                  key=lambda path: path.stat().st_mtime)
    own = runs[-1].read_text(encoding="utf-8", errors="replace") if runs else ""
    found = re.search(r"^credits_available: (-?[\d.]+)", own, re.MULTILINE)
    credits = float(found.group(1)) if found else None
    print("Model before / after:", before, "/", after, "| credits:", credits, flush=True)
    check("Angela's sentence: the credits were really read", credits is not None, own[-900:])
    moved, named = after != before, "kimi-k3.1" in answer.lower()
    check("Angela's sentence: the model follows the credits", credits is not None and (
        ("kimi-k3.1" in after.lower() if moved else named) if credits > 100 else not moved), [before, after, answer[-500:]])

    chat.locator("#compact-mode-toggle").click()
    wait_for(chat, lambda: chat.locator("#compact-mode-enabled").is_checked(), timeout=30)
    chat.wait_for_timeout(3000)
    exec_before, mark = chat.locator("#exec-report-enabled").is_checked(), len(server_log())
    word = "Untick" if exec_before else "Tick"
    answer = ask(chat, f"{word} your Exec report checkbox, please.")
    (OUT / "chat-compact.txt").write_text(answer, encoding="utf-8")
    print("ANSWER:", answer[:600], flush=True)
    visible.photograph("chat-compact")
    check("Compact mode: the agent was called", controller_answered(mark), server_log()[mark:][-600:])
    check("Compact mode: the checkbox really changed", chat.locator("#exec-report-enabled").is_checked() != exec_before, answer)
    chat.locator("#compact-mode-toggle").click()
    chat.wait_for_timeout(3000)


def the_way_out(chat, acp):
    run_flow(chat, acp, ["reconnect", "wait 4", "wait idle 90 s", "get state"], "reconnect", timeout=240, page_wait_seconds=60)
    check("after Reconnect the page is connected again", wait_for(chat, lambda: chat.evaluate("() => window.TlamatiniController.connected"), 60))
    run_flow(chat, acp, ["open menu Logout"], "logout")
    chat.bring_to_front()
    check("Logout leaves the chat", wait_for(chat, lambda: "/agent/agent/" not in chat.url, 30), chat.url)


def main() -> int:
    if any("headless" in argument.lower() for argument in sys.argv[1:]):
        print("This check is always visible; there is no headless mode.")
        return 2
    if not (OUT / "console.confirmed").exists():
        print("Create", OUT / "console.confirmed", "once you can see this console on the desktop.")
        return 2
    if 8001 in visible.listeners():
        print("Port 8001 is in use. Close that program first.")
        return 2
    resume = "--resume" in sys.argv
    if not resume:
        shutil.rmtree(RUNTIME, ignore_errors=True)
        (OUT / "login.json").write_text(json.dumps({"username": "angela", "password": secrets.token_urlsafe(18)}), encoding="utf-8")
    visible.OUT, visible.RUNTIME = OUT, RUNTIME
    for old in ("opened-pages.txt", "results.json"):
        (OUT / old).unlink(missing_ok=True)
    discovery, server = visible.read_discovery(), None
    try:
        env, credentials = visible.prepare_runtime()
        for name in ("agents_descriptions.md", "README.md", "BookOfTlamatini.md"):
            shutil.copy2(ROOT / name, RUNTIME / name)
        # A page the agent opens is written down here instead of appearing in the person's own browser.
        opener = OUT / "opened_page.py"
        opener.write_text("import sys, pathlib\n"
                          "with (pathlib.Path(__file__).parent / 'opened-pages.txt').open('a', encoding='utf-8') as pages:\n"
                          "    pages.write(sys.argv[1] + '\\n')\n", encoding="utf-8")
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
                str(OUT / ("chrome-" + str(time.time_ns()))), channel="chrome", headless=False,
                chromium_sandbox=True, no_viewport=True, slow_mo=60, accept_downloads=True,
                args=["--start-maximized"])
            chat = context.pages[0] if context.pages else context.new_page()
            errors: list[str] = []
            chat.on("pageerror", lambda error: errors.append(str(error)))
            sign_in(chat, CHAT, credentials)
            check("the chat page connects to the controller",
                  wait_for(chat, lambda: chat.evaluate("() => !!(window.TlamatiniController && window.TlamatiniController.connected)"), 60))
            wait_for(chat, lambda: not busy(chat), timeout=180)
            acp = context.new_page()
            sign_in(acp, ACP, credentials)
            acp.locator("#acp-agent-search").wait_for()
            acp.wait_for_timeout(2500)
            parts = [("canvas", lambda: the_canvas(chat, acp)), ("checkboxes", lambda: the_checkboxes(chat, acp)),
                     ("menus", lambda: the_menus(chat, acp)), ("model", lambda: the_model(chat, acp, credentials)),
                     ("refusals", lambda: the_refusals(chat, acp)),
                     ("parametrizer", lambda: the_parametrizer(chat, acp))]
            if "--no-chat" not in sys.argv:
                parts.append(("chat", lambda: the_chat(chat)))
            parts.append(("way out", lambda: the_way_out(chat, acp)))
            only = next((a.split("=", 1)[1].split(",") for a in sys.argv if a.startswith("--only=")), None)
            for name, part in [row for row in parts if not only or row[0] in only]:
                print("=====", name, "=====", flush=True)
                try:
                    part()
                except Exception as error:
                    traceback.print_exc()
                    visible.photograph("stopped-" + name.replace(" ", "-"))
                    check(name + " finished", False, repr(error))
            check("the chat page has no script errors", not errors, errors)
            context.close()
    finally:
        if server:
            visible.stop_server(server)
        visible.restore_discovery(discovery)
    failed = [row for row in RESULTS if not row["ok"]]
    print(f"\nRESULT: {len(RESULTS) - len(failed)} of {len(RESULTS)} checks passed", flush=True)
    for row in failed:
        print("  FAIL", row["check"], "->", row["detail"][:300], flush=True)
    if not failed:
        shutil.rmtree(RUNTIME, ignore_errors=True)  # it holds a copy of the settings
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
