"""1000 general tests in the chat, the Agentic Control Panel and the Prompt Flow Panel.

Everything is visible: one normal server on port 8001 with its own database and three Chrome
windows, one per panel and per account. The real page, the real executor and the real agents do
the work. Two things are stand-ins, on purpose:

* the model is a small scripted server that asks for exactly the agent the test names;
* docker, ssh, git, nmap ... are one small program that ends at once (first half) or never
  ends and starts a second program (second half).

First half: the limits that ship. Second half: the three general entries of config.json are set
to 5 seconds and some runs name their own 3 seconds. A limit passes only when the agent reports
the real number AND no process of that program is alive afterwards.

    python scripts/time_limits_panels_visible.py            the whole run
    python scripts/time_limits_panels_visible.py --only chat,pfp      some panels
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import psutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'Tlamatini' / 'tests_e2e')]
import panel_search_title_visible as visible  # noqa: E402
import pqc_agents_visible as acp  # noqa: E402

OUT = ROOT / 'Temp' / 'time-limits-panels'
RUNTIME = OUT / 'runtime'
BIN, PIDS, WORK = OUT / 'bin', OUT / 'pids', RUNTIME / 'Templates' / 'work'
visible.OUT, visible.RUNTIME = OUT, RUNTIME
acp.OUT = OUT
acp.require_browser_foreground = lambda page: None
BASE = visible.BASE
MODEL_PORT = 11500
SPANISH = ROOT.name.lower().endswith('spanish')
KEYED = ('config.json', 'external_mcps.json') + tuple(
    f'agents/{name}/config.yaml' for name in
    ('discoverer', 'emailer', 'recmailer', 'telegrammer', 'teletlamatini', 'whatsapper'))
GENERAL, OWN = 5, 3
QUICK_LINE, HALF_LINE = 'normal work finished', 'half the work is written'
LIMIT_WORDS = re.compile(r'timed out|timeout|time limit|reaped as hanged|l[ií]mite', re.I)

FAKE_PROGRAM = r'''
using System; using System.Diagnostics; using System.IO; using System.Threading;
class Fake {
  static string Box = Environment.GetEnvironmentVariable("FAKE_PIDS");
  static void Note() { var me = Process.GetCurrentProcess();
      File.WriteAllText(Path.Combine(Box, me.ProcessName + "-" + me.Id + ".pid"), ""); }
  static int Main(string[] a) {
    string all = " " + string.Join(" ", a).ToLower() + " ";
    if (all.Contains("--child")) { Note(); Thread.Sleep(900000); return 0; }
    if (all.Contains("version") || all.Contains(" -v ")) { Console.WriteLine("Fake nmap PlatformIO Core, version 6.2.0 Version: 1.6.0"); return 0; }
    Note();
    if (File.Exists(Path.Combine(Box, "quick.flag"))) { Console.WriteLine("normal work finished"); return 0; }
    var p = new ProcessStartInfo(Process.GetCurrentProcess().MainModule.FileName, "--child");
    p.UseShellExecute = false; Process.Start(p);
    Console.WriteLine("half the work is written"); Console.Out.Flush();
    Thread.Sleep(900000); return 0;
  }
}
'''
PROGRAMS = ('docker', 'kubectl', 'ssh', 'scp', 'git', 'ruff', '7z', 'arduino-cli', 'pio', 'esphome',
            'nmap', 'subfinder', 'pdflatex', 'jd', 'hang')

_B, _W = BIN.as_posix(), WORK.as_posix()
# These agents show the script itself in their log, so the words are written in two halves:
# only a script that really ran can put them together.
_HALVES = ["'%s' '%s'" % (line[:9], line[9:]) for line in (QUICK_LINE, HALF_LINE)]
_SCRIPT = ("import os, time\nlogging.info(" + _HALVES[0] + " if os.path.exists(r'"
           + (PIDS / 'quick.flag').as_posix() + "') else " + _HALVES[1] + ")\n")
_WAIT = "if not os.path.exists(r'" + (PIDS / 'quick.flag').as_posix() + "'):\n    time.sleep(900)\n"
_TREE = "import subprocess\nsubprocess.run([r'" + _B + "/hang.exe'])\n"

# type: (canvas name, chat tool, own-limit key, settings, name of the program it starts)
AGENTS = {
    'executer': ('Executer', 'chat_agent_executer', 'command_timeout_seconds',
                 {'script': _B + '/hang.exe'}, 'hang'),
    'pythonxer': ('Pythonxer', 'chat_agent_pythonxer', 'command_timeout_seconds',
                  {'script': _TREE}, 'hang'),
    'sqler': ('SQLer', 'chat_agent_sqler', 'command_timeout_seconds', {'script': _SCRIPT + _WAIT}, ''),
    'mongoxer': ('Mongoxer', 'chat_agent_mongoxer', 'command_timeout_seconds', {'script': _SCRIPT + _WAIT}, ''),
    'dockerer': ('Dockerer', 'chat_agent_dockerer', 'command_timeout_seconds', {'command': 'ps'}, 'docker'),
    'kuberneter': ('Kuberneter', 'chat_agent_kuberneter', 'command_timeout_seconds', {'command': 'get pods'}, 'kubectl'),
    'ssher': ('SSHer', 'chat_agent_ssher', 'command_timeout_seconds',
              {'user': 'me', 'ip': '127.0.0.1', 'script': 'echo hi'}, 'ssh'),
    'scper': ('SCPer', 'chat_agent_scper', 'command_timeout_seconds',
              {'user': 'me', 'ip': '127.0.0.1', 'file': _W + '/a.py', 'direction': 'send'}, 'scp'),
    'gitter': ('Gitter', 'chat_agent_gitter', 'command_timeout_seconds',
               {'repo_path': _W, 'command': 'status'}, 'git'),
    'analyzer': ('Analyzer', 'chat_agent_analyzer', 'command_timeout_seconds',
                 {'target_path': _W, 'tools': ['ruff']}, 'ruff'),
    'de_compresser': ('De-Compresser', 'chat_agent_de_compresser', 'command_timeout_seconds',
                      {'input': _W + '/a.7z', 'output': _W + '/out', 'passwordless': True}, '7z'),
    'j_decompiler': ('J-Decompiler', 'chat_agent_j_decompiler', 'command_timeout_seconds',
                     {'directory': _W + '/*.jar'}, 'jd'),
    'arduiner': ('Arduiner', 'chat_agent_arduiner', 'command_timeout',
                 {'action': 'core_install', 'core_spec': 'arduino:avr',
                  'arduino_cli_executable': _B + '/arduino-cli.exe'}, 'arduino-cli'),
    'esp32er': ('ESP32er', 'chat_agent_esp32er', 'command_timeout',
                {'action': 'system_info', 'platform_profile': 'configured', 'pio_executable': _B + '/pio.exe'}, 'pio'),
    'stm32er': ('STM32er', 'chat_agent_stm32er', 'command_timeout',
                {'action': 'system_info', 'platform_profile': 'configured', 'stm32_backend': 'platformio',
                 'pio_executable': _B + '/pio.exe'}, 'pio'),
    'esphomer': ('ESPHomer', 'chat_agent_esphomer', 'command_timeout',
                 {'action': 'config', 'config_path': _W + '/device.yaml', 'esphome_executable': _B + '/esphome.exe'}, 'esphome'),
    'latexer': ('LaTeXer', 'chat_agent_latexer', 'command_timeout',
                {'action': 'compile', 'input_text': 'hello', 'repair': False, 'use_latexmk': 'never',
                 'engine': 'pdflatex', 'latex_executable': _B + '/pdflatex.exe', 'output_dir': _W}, 'pdflatex'),
    # Their scans follow their own watch for silent programs, so both halves use its settings.
    'nmapper': ('Nmapper', 'chat_agent_nmapper', '',
                {'action': 'quick', 'target': '127.0.0.1', 'nmap_executable': _B + '/nmap.exe',
                 'OOB_shift_reaper': 3, 'hang_detect_idle_seconds': 1}, 'nmap'),
    'discoverer': ('Discoverer', 'chat_agent_discoverer', '',
                   {'tool': 'subfinder', 'target': 'example.com',
                    'OOB_shift_reaper': 3, 'hang_detect_idle_seconds': 1}, 'subfinder'),
}


# --------------------------------------------------------------------------- scripted model
def _reply(body):
    """(text, tool call or None) for one request."""
    messages = body.get('messages') or []
    start = None
    for index, message in enumerate(messages):
        if message.get('role') == 'user' and re.search(r'@@(RUN|SAY) ', str(message.get('content'))):
            start = index
    if start is None:
        return 'NO', None
    asked = str(messages[start]['content'])
    asked = asked[max(asked.rfind('@@START@@'), 0):]
    said = re.findall(r'@@SAY (.*?)@@', asked, re.S)
    runs = re.findall(r'@@RUN (\S+) (\S+)@@', asked)
    if said:
        return said[-1].strip() + ' END-RESPONSE', None
    if not body.get('tools'):
        return 'NO', None
    calls, results = [], []
    for message in messages[start + 1:]:
        for call in message.get('tool_calls') or []:
            calls.append(call['function']['name'])
        if message.get('role') == 'tool':
            results.append(str(message.get('content')))
    if results:
        try:
            last = json.loads(results[-1])
        except ValueError:
            last = {}
        if last.get('status') == 'running' and last.get('run_id'):
            return '', ('chat_agent_run_wait', {'run_id': last['run_id']})
    done = sum(name != 'chat_agent_run_wait' for name in calls)
    if done < len(runs):
        name, packed = runs[done]
        return '', (name, {'request': base64.urlsafe_b64decode(packed).decode('utf-8')})
    lines = []
    for text in results:
        try:
            data = json.loads(text)
            if data.get('status') == 'running':
                continue
            text = '%s | %s | %s' % (data.get('agent') or data.get('agent_key') or data.get('template') or '',
                                     data.get('status'), str(data.get('log_excerpt') or data.get('message') or data)[-1500:])
        except (ValueError, AttributeError):
            text = text[-1500:]
        lines.append('RESULT ' + text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))
    return '\n\n'.join(lines) + '\n\nALL-RUNS-READ END-RESPONSE', None


class Model(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *_):
        pass

    def _send(self, data, kind='application/json'):
        self.send_response(200)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.startswith('/api/tags'):
            return self._send(b'{"models": []}')
        return self._send(b'{"version": "0.12.0"}')

    do_HEAD = do_GET

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        body = json.loads(raw or b'{}')
        now = time.strftime('%Y-%m-%dT%H:%M:%S.0Z', time.gmtime())
        if self.path.startswith('/api/show'):
            return self._send(json.dumps({
                'modified_at': now, 'details': {'family': 'scripted', 'parameter_size': '1B', 'quantization_level': 'Q4'},
                'capabilities': ['completion', 'tools'], 'template': '{{ .Prompt }}', 'parameters': '',
                'model_info': {'general.architecture': 'scripted', 'scripted.context_length': 1048576}}).encode())
        if self.path.startswith('/api/embed'):
            texts = body.get('input') or body.get('prompt') or ''
            count = len(texts) if isinstance(texts, list) else 1
            return self._send(json.dumps({'model': body.get('model'), 'embeddings': [[0.1] * 64] * count,
                                          'embedding': [0.1] * 64}).encode())
        text, call = _reply(body) if self.path.startswith('/api/chat') else ('NO', None)
        message = {'role': 'assistant', 'content': text}
        if call:
            message['tool_calls'] = [{'function': {'name': call[0], 'arguments': call[1]}}]
        end = {'model': body.get('model'), 'created_at': now, 'done': True, 'done_reason': 'stop',
               'total_duration': 1, 'load_duration': 1, 'prompt_eval_count': max(1, len(raw) // 4),
               'prompt_eval_duration': 1, 'eval_count': 5, 'eval_duration': 1}
        if self.path.startswith('/api/generate'):
            return self._send(json.dumps({**end, 'response': text}).encode() + b'\n', 'application/x-ndjson')
        if body.get('stream', True):
            first = {'model': body.get('model'), 'created_at': now, 'done': False, 'message': message}
            last = {**end, 'message': {'role': 'assistant', 'content': ''}}
            return self._send((json.dumps(first) + '\n' + json.dumps(last) + '\n').encode(), 'application/x-ndjson')
        return self._send(json.dumps({**end, 'message': message}).encode())


# --------------------------------------------------------------------------- results
class Book:
    """Every test is one line: name, passed or not, and what was seen."""

    def __init__(self, panel):
        self.panel, self.rows, self.file = panel, [], OUT / (panel + '.jsonl')
        self.file.write_text('', encoding='utf-8')

    def check(self, name, passed, seen=''):
        row = {'panel': self.panel, 'name': name, 'passed': bool(passed), 'seen': str(seen)[-400:]}
        self.rows.append(row)
        with self.file.open('a', encoding='utf-8') as book:
            book.write(json.dumps(row, ensure_ascii=False) + '\n')
        print('%s %4d %s%s' % ('PASS' if passed else 'FAIL', len(self.rows), name,
                               '' if passed else '  <- ' + str(seen)[-200:].replace('\n', ' / ')), flush=True)
        if len(self.rows) % 150 == 1:
            visible.photograph('%s-%04d' % (self.panel, len(self.rows)))
        return bool(passed)

    def attempt(self, name, action):
        """The action returns what it saw, or raises."""
        try:
            return self.check(name, True, action())
        except Exception as error:  # one broken test must never hide the next ones
            return self.check(name, False, '%s: %s' % (type(error).__name__, str(error)[:300]))


def noted():
    return {p.stem for p in PIDS.glob('*.pid')}


def dead(program, before, seconds=60):
    """(passed, seen): the program ran since `before` and nothing of it is alive now.

    Another panel may be running the same stand-in program, so its short run gets time to end.
    A program that was really left behind never ends by itself, and still fails here.
    """
    mine = {n for n in noted() - before if n.rsplit('-', 1)[0].lower() == program}
    if not mine:
        return False, 'the program never ran'
    end = time.time() + seconds
    while True:
        alive = []
        for name in mine:
            try:
                process = psutil.Process(int(name.rsplit('-', 1)[1]))
                if process.name().lower() == program + '.exe' and process.status() != psutil.STATUS_ZOMBIE:
                    alive.append(name)
            except psutil.Error:
                pass
        if not alive or time.time() > end:
            return not alive, 'alive: %s of %d' % (alive, len(mine))
        time.sleep(.5)


def says_limit(text, seconds):
    if 'reaped as hanged' in text:
        return True
    return bool(re.search(rf'(?<!\d){seconds}(\.0)?\s?s', text) and LIMIT_WORDS.search(text))


def wait_until(test, seconds, step=.3):
    end = time.time() + seconds
    while time.time() < end:
        value = test()
        if value:
            return value
        time.sleep(step)
    return None


def second_half(panel):
    (OUT / (panel + '.first-half')).write_text('done', encoding='utf-8')
    print('First half done; waiting for the other panels.', flush=True)
    if not wait_until((OUT / 'second-half').exists, 3600, 1):
        raise RuntimeError('The second half never started.')


def sentence(kind, own=None, number=0):
    """The request a model writes: Run X with key='value'."""
    settings = dict(AGENTS[kind][3])
    if 'output' in settings:
        settings['output'] += str(number)
    if own and AGENTS[kind][2]:
        settings['timeout'] = own
    parts = ["%s='%s'" % (k, ', '.join(v) if isinstance(v, list) else str(v).lower() if isinstance(v, bool) else v)
             for k, v in settings.items()]
    return 'Run %s with %s' % (AGENTS[kind][0], ', '.join(parts))


def ask_for(kinds, own=None, number=0):
    marks = ['@@RUN %s %s@@' % (AGENTS[k][1], base64.urlsafe_b64encode(sentence(k, own, number).encode()).decode())
             for k in kinds]
    return '@@START@@ Please run this. ' + ' '.join(marks)


def groups(size, chat=False):
    # Analyzer lives on the canvas only: it has no chat tool
    kinds = [kind for kind in AGENTS if not (chat and kind == 'analyzer')]
    # esp32er and stm32er start the same program, so they never share a group
    kinds.remove('stm32er')
    parts = [kinds[i:i + size] for i in range(0, len(kinds), size)]
    next(p for p in parts if 'esp32er' not in p).append('stm32er')
    return parts


def judge(book, kind, where, text, before, limit):
    """The three questions of every run: right result, right words, nothing left alive."""
    name = '%s in %s, %s' % (AGENTS[kind][0], where, 'normal work' if not limit else 'limit of %d s' % limit)
    if limit:
        book.check(name + ': the message shows the limit', says_limit(text, limit), text)
        book.check(name + ': the work done before is kept', HALF_LINE in text or 'reaped as hanged' in text, text)
    else:
        book.check(name + ': no time limit in the way', bool(text) and not re.search(r'timed out|reaped as hanged|not available in this session', text), text)
        if not AGENTS[kind][4]:
            book.check(name + ': the script really ran to its end', QUICK_LINE in text, text)
    if AGENTS[kind][4]:
        passed, seen = dead(AGENTS[kind][4], before)
        book.check(name + ': every program ended', passed, seen)


# --------------------------------------------------------------------------- the three panels
def sign_in(page, address):
    account = json.loads((OUT / 'accounts.json').read_text(encoding='utf-8'))
    page.goto(BASE + address)
    if page.locator('#id_username').count():
        page.locator('#id_username').fill(account['names'][PANEL])
        page.locator('#id_password').fill(account['password'])
        page.locator('button[type="submit"], input[type="submit"]').first.click()
        page.wait_for_load_state()
        page.goto(BASE + address)


def busy(page):
    return bool(re.search('cancel', page.locator('#chat-message-submit').evaluate('e => e.innerText || e.value || ""'), re.I))


NOT_READY = r"I'm not ready yet|Todavía no estoy lista"
# These three never start the next agent after a failure; the others always do.
STOPS_AFTER_FAILURE = ('ssher', 'scper', 'gitter')


def ask(page, text, seconds=240):
    """Ask in the chat. While a flow starts in the other panel the chat can answer "I'm not
    ready yet ... try again"; then ask again, as that message tells the user to do."""
    for _ in range(8):
        answer = ask_once(page, text, seconds)
        if not re.search(NOT_READY, answer):
            return answer
        print('      the chat was not ready; asking again')
        page.wait_for_timeout(3000)
    return answer


def ask_once(page, text, seconds):
    wait_until(lambda: not busy(page), 60)
    before = page.locator('#chat-log > *').count()
    page.locator('#chat-message-input').fill(text)
    page.locator('#chat-message-input').press('Enter')
    wait_until(lambda: busy(page), 10, .1)
    if not wait_until(lambda: not busy(page), seconds):
        return ''
    page.wait_for_timeout(400)
    return page.evaluate('n => [...document.querySelectorAll("#chat-log > *")].slice(n).map(e => e.innerText).join("\\n")', before)


def set_box(page, name, on):
    box = page.locator('#%s-enabled' % name)
    if box.is_checked() != on:
        box.focus()
        page.keyboard.press('Space')
        page.wait_for_timeout(150)
    return box.is_checked() == on


CHAT_MENUS = {
    'views-menu-button': ['views-canvas-toggle', 'views-terminals-toggle', 'views-reset-layout'],
    'context-menu-button': ['set-dir-context', 'set-file-context', 'clear-context', 'set-omissions'],
    'panels-menu-button': ['agentic-control-panel', 'prompt-flow-panel'],
    'skills-menu-button': ['browse-skills', 'configure-skills', 'skills-diagnostics'],
    'external-menu-button': ['external-mcps'],
    'config-menu-button': ['enable-mcps', 'enable-agents', 'config-models', 'config-urls', 'config-contacts',
                           'access-keys-wizard', 'config-interaction', 'config-voice', 'config-mic', 'config-voice-mode'],
    'about-menu-button': ['about-button', 'usage-button', 'check-updates-button'],
}
CHAT_DIALOGS = ['set-omissions', 'browse-skills', 'configure-skills', 'skills-diagnostics', 'external-mcps', 'enable-mcps',
                'enable-agents', 'config-models', 'config-urls', 'config-contacts', 'access-keys-wizard',
                'config-interaction', 'config-voice', 'config-mic', 'config-voice-mode', 'about-button', 'usage-button']
OPEN_DIALOGS = """() => [...document.querySelectorAll(
    '.ui-dialog, .modal.show, dialog[open], [role="dialog"], [id$="-overlay"], [class*="-overlay"]')].filter(e => {
    const s = getComputedStyle(e), r = e.getBoundingClientRect();
    return s.display !== 'none' && s.visibility !== 'hidden' && +s.opacity > .05 && r.width > 120 && r.height > 80
        && !e.classList.contains('ui-widget-overlay'); }).length"""


def open_menu_of(page, entry):
    toggle = page.locator('#' + entry).evaluate(
        "e => { const m = e.closest('.dropdown'); const t = m && m.querySelector('[data-bs-toggle]');"
        " if (t && !t.id) t.id = 'test-toggle-' + e.id; return t ? t.id : ''; }")
    page.locator('#' + toggle).click()
    page.locator('#' + entry).wait_for(state='visible', timeout=5000)


def chat_panel(page, book):
    from test_prompts_catalog_visual import verify_catalog_insertions
    sign_in(page, '/agent/agent/')
    wait_until(lambda: not busy(page) and page.locator('#chat-message-input').is_editable(), 120)
    page.wait_for_timeout(1500)
    for entries in CHAT_MENUS.values():
        for entry in entries:
            def look(entry=entry):
                if entry == 'clear-context':  # no context is loaded, so there is nothing to clear
                    assert page.locator('#' + entry).count() == 1 and not page.locator('#' + entry).is_visible()
                    return 'hidden while no context is loaded'
                open_menu_of(page, entry)
                text = page.locator('#' + entry).inner_text().strip()
                page.keyboard.press('Escape')
                assert text
                return text
            book.attempt('menu entry %s is offered' % entry, look)
    for entry in CHAT_DIALOGS:
        if entry == 'usage-button':
            open_menu_of(page, entry)
            off = page.locator('#usage-button').get_attribute('aria-disabled') == 'true'
            reason = page.locator('#usage-menu-status').inner_text().strip()
            page.keyboard.press('Escape')
            if off:  # the stand-in has no Ollama account, so the entry must say why it is off
                book.check('Usage says why it is off', bool(reason), reason)
                continue
        def show(entry=entry):
            before = page.evaluate(OPEN_DIALOGS)
            open_menu_of(page, entry)
            page.locator('#' + entry).click()
            assert wait_until(lambda: page.evaluate(OPEN_DIALOGS) > before, 12), 'no dialog appeared'
            page.wait_for_timeout(500)
        opened = book.attempt('dialog of %s opens' % entry, show)

        def hide():
            for _ in range(5):
                page.keyboard.press('Escape')
                page.wait_for_timeout(400)
                if not page.evaluate(OPEN_DIALOGS):
                    return
            raise AssertionError('still open')
        if opened:
            book.attempt('dialog of %s closes with Escape' % entry, hide)
    for name in ('multi-turn', 'exec-report', 'acpx', 'ask-execs', 'step-by-step'):
        if name in ('exec-report', 'ask-execs'):
            set_box(page, 'multi-turn', True)
        book.check('box %s can be ticked' % name, set_box(page, name, True))
        book.check('box %s can be unticked' % name, set_box(page, name, False))
    set_box(page, 'multi-turn', False)
    for name in ('exec-report', 'ask-execs'):
        book.check('box %s waits for Multi-Turn' % name, page.locator('#%s-enabled' % name).is_disabled())
    last = [0]

    def card(line):
        match = re.match(r'\s*(\d+)/(\d+)', str(line))
        if match:
            last[0] = int(match.group(1))
            book.check('catalog card %s: text and boxes' % str(line).strip()[:70], True)
    try:
        verify_catalog_insertions(page, progress=card)
    except Exception as error:
        book.check('catalog card %d: text and boxes' % (last[0] + 1), False, error)
    page.keyboard.press('Escape')
    page.locator('#chat-message-input').fill('')
    for name, on in (('step-by-step', False), ('acpx', False), ('ask-execs', False), ('multi-turn', False)):
        set_box(page, name, on)
    for number in range(1, 11):
        answer = ask(page, '@@START@@ @@SAY Plain answer number %d@@' % number)
        book.check('plain question %d is answered' % number, 'Plain answer number %d' % number in answer, answer)
    set_box(page, 'multi-turn', True)
    set_box(page, 'exec-report', True)
    chat_runs(page, book, None, None, 0)
    second_half('chat')
    chat_runs(page, book, GENERAL, None, 1)
    chat_runs(page, book, OWN, OWN, 2)


def chat_runs(page, book, limit, own, number):
    for kinds in groups(3, chat=True):
        before = noted()
        cards = page.locator('#chat-log > *').count()
        answer = ask(page, ask_for(kinds, own, number))
        parts = re.split(r'RESULT ', answer)[1:]
        rows = page.evaluate("""n => [...document.querySelectorAll('#chat-log > *')].slice(n).flatMap(card =>
            [...card.querySelectorAll('.exec-report-table')].map(t => [t.caption ? t.caption.innerText : '', t.innerText]))""", cards)
        for position, kind in enumerate(kinds):
            text = parts[position] if position < len(parts) else ''
            table = ' '.join(body for title, body in rows if AGENTS[kind][0].lower() in title.lower())
            seen = limit if AGENTS[kind][2] or not limit else 3
            name = '%s in chat, %s' % (AGENTS[kind][0], 'normal work' if not limit else 'limit of %d s' % seen)
            if limit:
                book.check(name + ': Exec Report says FAILURE', 'FAILURE' in table and 'SUCCESS' not in table, table or 'no row')
            else:
                book.check(name + ': Exec Report has its finished row', 'SUCCESS' in table or 'FAILURE' in table, table or 'no row')
            judge(book, kind, 'chat', text, before, seen)


def node_type(name):
    return re.sub(r'[\s-]+', '_', name.strip().lower())


def acp_panel(page, book):
    import yaml
    sign_in(page, '/agent/agentic_control_panel/')
    page.locator('#agents-list[aria-busy="false"] .agent-tool-item').first.wait_for(timeout=90000)
    page.wait_for_timeout(500)
    names = page.locator('#agents-list .agent-tool-item').evaluate_all('all => all.map(e => e.dataset.content)')
    templates = RUNTIME / 'Tlamatini/agent/agents'
    book.check('the panel offers every agent of the disk', len(names) == len(
        [p for p in templates.iterdir() if (p / (p.name + '.py')).is_file() and (p / 'config.yaml').is_file()]), len(names))
    items = page.locator('#canvas-content .canvas-item')
    for name in names:
        kind = node_type(name)
        path = templates / kind / 'config.yaml'
        wanted = set(yaml.safe_load(path.read_text(encoding='utf-8-sig')) or {}) if path.is_file() else set()
        search, tile = page.locator('#acp-agent-search'), page.locator('#agents-list .agent-tool-item[data-content="%s"]' % name)

        def find(search=search, tile=tile, name=name):
            search.fill(name)
            tile.wait_for(state='visible', timeout=5000)

        def place(tile=tile):
            assert wait_until(lambda: page.evaluate('() => ACP.canEdit()'), 15), 'the panel is still busy'
            tile.drag_to(page.locator('#submonitor-container'), target_position={'x': 260, 'y': 170}, force=True)
            items.first.wait_for(timeout=15000)
            assert items.count() == 1

        def look():
            style = items.first.evaluate('e => [e.innerText, getComputedStyle(e).backgroundImage, getComputedStyle(e).backgroundColor]')
            coloured = 'gradient' in style[1] or style[2] not in ('rgba(0, 0, 0, 0)', 'transparent')
            assert name.lower() in style[0].lower() and coloured, style
            return style

        def settings():
            node = items.first.get_attribute('id')
            served = wait_until(lambda: acp.config(page, node), 15)
            assert wanted <= set(served), wanted - set(served)

        def dialog():
            items.first.dblclick()
            if kind == 'parametrizer':  # with nothing connected it explains what it needs, in its own window
                note = page.locator('#parametrizer-error-overlay')
                note.wait_for(timeout=12000)
                assert note.inner_text().strip()
                page.locator('#parametrizer-error-ok').click()
                return
            assert wait_until(lambda: page.locator('.ui-dialog:visible').count(), 12), 'no dialog'
            page.wait_for_timeout(200)
            assert page.locator('.ui-dialog:visible').last.inner_text().strip()

        def limit_setting(key):
            def save():
                field = page.locator('#canvas-item-dialog-message [data-key="%s"]' % key)
                field.fill('77')
                page.locator('.ui-dialog:visible button').filter(has_text=re.compile(r'^(Save|Guardar)$')).first.click()
                node = items.first.get_attribute('id')
                assert wait_until(lambda: str(acp.config(page, node).get(key)) in ('77', '77.0'), 15), acp.config(page, node).get(key)
            return save

        def remove():
            acp.dismiss(page)
            items.first.click()
            # Undo comes after the server has really deleted the folder, as it does for a person.
            with page.expect_response(re.compile('delete_agent_pool_dir'), timeout=20000):
                page.locator('#acp-delete').click()
            assert wait_until(lambda: items.count() == 0, 15), 'still there'

        def undo():
            page.locator('#acp-undo').click()
            assert wait_until(lambda: items.count() == 1, 15), 'not back'

        def redo():
            page.locator('#acp-redo').click()
            assert wait_until(lambda: items.count() == 0, 15), 'still there'
        book.attempt('%s: the search finds it' % name, find)
        if not book.attempt('%s: it goes on the canvas' % name, place):
            page.reload()
            page.locator('#agents-list[aria-busy="false"] .agent-tool-item').first.wait_for(timeout=90000)
            continue
        book.attempt('%s: name and colours' % name, look)
        book.attempt('%s: all its settings arrive' % name, settings)
        book.attempt('%s: its dialog opens' % name, dialog)
        if kind in AGENTS and AGENTS[kind][2]:
            book.attempt('%s: its own time limit is saved' % name, limit_setting(AGENTS[kind][2]))
        book.attempt('%s: Delete removes it' % name, remove)
        book.attempt('%s: Undo brings it back' % name, undo)
        book.attempt('%s: Redo removes it again' % name, redo)
        acp.dismiss(page)
        if items.count():
            page.reload()
            page.locator('#agents-list .agent-tool-item').first.wait_for(timeout=60000)
    page.locator('#acp-agent-search').fill('')
    acp_runs(page, book, None, None, 0)
    second_half('acp')
    acp_runs(page, book, GENERAL, None, 1)
    acp_runs(page, book, OWN, OWN, 2)


def open_flow(page, path, count):
    if page.locator('#canvas-content .canvas-item').count():
        acp.close_flow(page)
    acp.open_file_menu(page)
    with page.expect_file_chooser() as chooser:
        page.locator('#file-open-button').click()
    chooser.value.set_files(str(path))
    items = page.locator('#canvas-content .canvas-item')

    def loaded():
        if items.count() != count and page.locator('.ui-dialog:visible').count():
            acp.confirm(page)  # "Replace this diagram?" after the edits before it
        return items.count() == count
    assert wait_until(loaded, 40), items.count()
    # The boxes appear before their wires: Start only when the whole flow is in place.
    assert wait_until(lambda: page.evaluate('() => ACP.fileLoading !== true'), 90), 'the flow is still loading'
    acp.dismiss(page)


def acp_runs(page, book, limit, own, number):
    for part, kinds in enumerate(groups(4)):
        nodes, wires = [{'id': 'starter-1', 'text': 'Starter', 'left': '40px', 'top': '60px'}], []
        for lane, kind in enumerate(kinds):
            values = dict(AGENTS[kind][3])
            if 'output' in values:
                values['output'] += 'p%d' % number
            if own and AGENTS[kind][2]:
                values[AGENTS[kind][2]] = own
            item, after = kind.replace('_', '-') + '-1', 'sleeper-%d' % (lane + 1)
            first = len(nodes)
            nodes += [{'id': item, 'text': AGENTS[kind][0], 'left': '260px', 'top': '%dpx' % (40 + 95 * lane), 'configData': values},
                      {'id': after, 'text': 'Sleeper', 'left': '520px',
                       'top': '%dpx' % (40 + 95 * lane), 'configData': {'duration_ms': 1}}]
            wires += [{'sourceIndex': 0, 'targetIndex': first, 'sourceId': 'starter-1', 'targetId': item, 'inputSlot': 0, 'outputSlot': 0},
                      {'sourceIndex': first, 'targetIndex': first + 1, 'sourceId': item, 'targetId': after, 'inputSlot': 0, 'outputSlot': 0}]
        path = OUT / ('flow-%d-%d.flw' % (number, part))
        path.write_text(json.dumps({'schemaVersion': 2, 'nodes': nodes, 'connections': wires, 'artifacts': {}}), encoding='utf-8')
        words = ', '.join(AGENTS[k][0] for k in kinds)
        if not book.attempt('flow with %s opens' % words, lambda: open_flow(page, path, len(nodes))):
            continue
        before, started = noted(), time.time()

        def start():
            with page.expect_response(lambda r: '/execute_starter_agent/' in r.url, timeout=90000) as answer:
                page.locator('#btn-start').click()
                page.wait_for_timeout(300)
                acp.confirm(page)
            assert answer.value.json().get('success'), answer.value.json()
        if not book.attempt('flow with %s starts' % words, start):
            continue
        page.wait_for_timeout(500)
        acp.dismiss(page)
        pools = RUNTIME / 'Tlamatini/agent/agents/pools'

        def log_of(folder, extra=False):
            found = [p for p in pools.glob('*/%s/*.log' % folder) if p.stat().st_mtime > started]
            if extra:
                found += [p for p in pools.glob('*/%s*.log' % folder) if p.stat().st_mtime > started]
            return '\n'.join(p.read_text(encoding='utf-8', errors='replace') for p in found)

        def finished(kind, lane):
            return 'finished' in log_of('sleeper_%d' % (lane + 1)).lower()
        for lane, kind in enumerate(kinds):
            seen = limit if AGENTS[kind][2] or not limit else 3
            stays = bool(limit) and kind in STOPS_AFTER_FAILURE
            if stays:
                wait_until(lambda: says_limit(log_of(kind + '_1', True), seen), 90)
                page.wait_for_timeout(4000)
            went_on = finished(kind, lane) if stays else wait_until(lambda: finished(kind, lane), 90)
            text = log_of(kind + '_1', True)
            name = '%s in the control panel, %s' % (AGENTS[kind][0], 'normal work' if not limit else 'limit of %d s' % seen)
            if stays:
                book.check(name + ': the next agent does not start after a failure, as always', not went_on, text)
            else:
                book.check(name + ': the next agent of the flow runs', went_on, text)
            judge(book, kind, 'the control panel', text, before, seen)
            left = [p for p in pools.glob('*/%s_1/agent.pid' % kind)]
            book.check(name + ': the agent itself ended', wait_until(lambda: not [p for p in left if p.exists()], 15) is not None
                       or not left, left)
        book.attempt('flow with %s closes' % words, lambda: acp.close_flow(page))


OPERATIONS = ('prompt', 'programmed_prompt', 'decision', 'feed_embeddings', 'flush_embeddings',
              'clean_history', 'user_input', 'terminater', 'user_commentary')


def pfp_ready(page):
    page.wait_for_function('() => window.PromptFlowPanelModel && document.querySelector("#pmt-file-input")')


def pfp_popup(page):
    """Close whatever asks something and return its words."""
    text = ''
    for _ in range(4):
        box = page.locator('.tlmpop-card:visible, .ui-dialog:visible')
        if not box.count():
            break
        text += box.last.inner_text() + '\n'
        buttons = box.last.locator('button').filter(has_text=re.compile(
            r'^\s*(Continue|Continuar|Replace|Reemplazar|OK|Aceptar|Yes|Sí|Close|Cerrar)\s*$'))
        if buttons.count():
            buttons.last.click()
        else:
            page.keyboard.press('Escape')
        page.wait_for_timeout(250)
    return text


def pfp_open(page, flow, name):
    path = OUT / (name + '.fpmt')
    path.write_text(json.dumps(flow), encoding='utf-8')
    page.set_input_files('#pmt-file-input', str(path))
    page.wait_for_timeout(450)
    return pfp_popup(page)


def make_flow(page, name, steps, links=None):
    """steps = [(type, settings)]; links = [(from, to, branch)], or one after another."""
    nodes = page.evaluate("steps => steps.map((s, i) => { const n = PromptFlowPanelModel.node(s[0], 60 + 240 * (i % 5),"
                          " 60 + 170 * Math.floor(i / 5)); n.id = 'step_' + i; Object.assign(n.config, s[1]); return n; })", steps)
    links = links if links is not None else [(i, i + 1, 'next') for i in range(len(steps) - 1)]
    return {'format': 'tlamatini-prompting-flow', 'version': 2, 'name': name, 'start': 'step_0', 'max_steps': 60, 'nodes': nodes,
            'edges': [{'id': 'edge_%d' % i, 'source': 'step_%d' % a, 'target': 'step_%d' % b, 'branch': branch}
                      for i, (a, b, branch) in enumerate(links)]}


def pfp_play(page, seconds=240, reply=None):
    page.locator('#pmt-play').click()
    page.wait_for_timeout(300)
    end = time.time() + seconds
    while time.time() < end:
        state = page.locator('#pmt-run-state').inner_text().strip().lower()
        if state in ('completed', 'failed', 'stopped', 'completado', 'fallido', 'detenido', 'completada', 'detenida'):
            break
        field = page.locator('#pmt-field-reply')
        if reply is not None and field.count() and field.is_visible():
            field.fill(reply)
            page.locator('.ui-dialog:visible .ui-dialog-buttonpane button').filter(
                has_text=re.compile('^(Continue|Continuar)')).click()
        page.wait_for_timeout(200)
    return state, page.locator('#pmt-run-log').evaluate('e => e.innerText')


def good_state(state):
    return state.startswith('complet')


def pfp_panel(page, book):
    page.on('dialog', lambda dialog: dialog.accept())
    sign_in(page, '/agent/prompt_flow_panel/')
    pfp_ready(page)
    page.wait_for_timeout(1000)
    items = page.locator('.pmt-node')

    def press(action):
        page.locator('[data-action="%s"]' % action).first.evaluate('e => e.click()')
        page.wait_for_timeout(250)
    for kind in OPERATIONS:
        def fresh():
            press('new')
            pfp_popup(page)
            assert wait_until(lambda: items.count() == 0, 5), items.count()

        def add(kind=kind):
            page.locator('#agents-list .agent-tool-item[data-type="%s"]' % kind).click()
            assert wait_until(lambda: page.locator('.pmt-node[data-type="%s"]' % kind).count() == 1, 5)
            page.wait_for_timeout(200)
            if kind == 'user_commentary':
                page.keyboard.press('Escape')
            pfp_popup(page)

        def pick():
            page.locator('.pmt-node').first.click(position={'x': 100, 'y': 12} if kind == 'user_commentary' else None, force=True)
            page.wait_for_timeout(150)

        def copy_it():
            pick()
            press('duplicate')
            assert wait_until(lambda: items.count() == 2, 5), items.count()

        def step(action, count):
            def go():
                press(action)
                assert wait_until(lambda: items.count() == count, 5), items.count()
            return go

        def configure(kind=kind):
            pick()
            press('configure')
            assert wait_until(lambda: page.locator('.ui-dialog:visible').count(), 5), 'no dialog'
            field = page.locator('#pmt-field-text')
            if field.count():
                field.fill('words for ' + kind)
            page.locator('.ui-dialog:visible .ui-dialog-buttonpane button').last.click()
            page.wait_for_timeout(300)
            pfp_popup(page)

        def erase():
            pick()
            press('delete')
            pfp_popup(page)
            assert wait_until(lambda: items.count() == 0, 5), items.count()
        book.attempt('%s: an empty diagram' % kind, fresh)
        book.attempt('%s: one click adds it' % kind, add)
        book.attempt('%s: Duplicate copies it' % kind, copy_it)
        book.attempt('%s: Undo removes the copy' % kind, step('undo', 1))
        book.attempt('%s: Redo repeats the copy' % kind, step('redo', 2))
        book.attempt('%s: Undo again' % kind, step('undo', 1))
        if kind not in ('user_commentary', 'flush_embeddings', 'clean_history'):
            book.attempt('%s: its settings are saved' % kind, configure)
        book.attempt('%s: Delete removes it' % kind, erase)
        book.attempt('%s: Undo brings it back' % kind, step('undo', 1))
    press('new')
    pfp_popup(page)
    zoom = page.locator('#pmt-zoom')
    for action in ('zoom-in', 'zoom-in', 'zoom-out', 'zoom-out', 'fit'):
        before = zoom.inner_text()
        press(action)
        book.check('%s answers' % action, action == 'fit' or zoom.inner_text() != before, zoom.inner_text())
    pfp_wrong_files(page, book)
    pfp_plain_runs(page, book)
    pfp_runs(page, book, None, None, 0)
    second_half('pfp')
    pfp_runs(page, book, GENERAL, None, 1)
    pfp_runs(page, book, OWN, OWN, 2)


def pfp_wrong_files(page, book):
    good = make_flow(page, 'good', [('prompt', {'text': 'one'}), ('prompt', {'text': 'two'})])
    pfp_open(page, good, 'good')
    book.check('a good file opens', page.locator('.pmt-node').count() == 2)

    def broken(change):
        flow = json.loads(json.dumps(good))
        change(flow)
        return flow
    cases = {
        'another format': lambda f: f.update(format='something-else'),
        'an unknown version': lambda f: f.update(version=99),
        'no version': lambda f: f.pop('version'),
        'steps that are not a list': lambda f: f.update(nodes='x'),
        'connections that are not a list': lambda f: f.update(edges='x'),
        'an unknown operation': lambda f: f['nodes'][0].update(type='dance'),
        'two steps with one number': lambda f: f['nodes'][1].update(id='step_0'),
        'a connection to nowhere': lambda f: f['edges'][0].update(target='nobody'),
        'a connection from nowhere': lambda f: f['edges'][0].update(source='nobody'),
        'a start that does not exist': lambda f: f.update(start='nobody'),
        'a text that is a number': lambda f: f['nodes'][0]['config'].update(text=5),
        'ACPX without Multi-Turn': lambda f: f['nodes'][0]['config'].update(acpx=True),
        'a place that is not a number': lambda f: f['nodes'][0].update(x='left'),
        'two ways out of one step': lambda f: f['edges'].append({**f['edges'][0], 'id': 'edge_9'}),
        'a wrong branch': lambda f: f['edges'][0].update(branch='maybe'),
        'more than 500 steps': lambda f: f.update(nodes=f['nodes'] + [dict(f['nodes'][0], id='n%d' % i) for i in range(500)]),
        'max_steps out of range': lambda f: f.update(max_steps=999999),
    }
    for name, change in cases.items():
        text = pfp_open(page, broken(change), 'wrong')
        book.check('a file with %s is refused' % name, bool(text.strip()) and page.locator('.pmt-node').count() == 2,
                   text or 'opened without a word')


def pfp_plain_runs(page, book):
    say = '@@START@@ @@SAY %s@@'
    flows = {
        'one prompt': ([('prompt', {'text': say % 'alpha'})], None, ['alpha'], [], None),
        'three prompts': ([('prompt', {'text': say % w}) for w in ('alpha', 'beta', 'gamma')], None, ['alpha', 'beta', 'gamma'], [], None),
        'a prompt after a delay': ([('programmed_prompt', {'text': say % 'later', 'delay_seconds': 2})], None, ['later'], [], None),
        'a decision that says yes': ([('prompt', {'text': say % 'YES'}), ('decision', {'comparison': 'equals', 'value': 'YES'}),
                                      ('prompt', {'text': say % 'took-yes'}), ('prompt', {'text': say % 'took-no'})],
                                     [(0, 1, 'next'), (1, 2, 'yes'), (1, 3, 'no')], ['took-yes'], ['took-no'], None),
        'a decision that says no': ([('prompt', {'text': say % 'NO'}), ('decision', {'comparison': 'equals', 'value': 'YES'}),
                                     ('prompt', {'text': say % 'took-yes'}), ('prompt', {'text': say % 'took-no'})],
                                    [(0, 1, 'next'), (1, 2, 'yes'), (1, 3, 'no')], ['took-no'], ['took-yes'], None),
        'clean history': ([('prompt', {'text': say % 'before'}), ('clean_history', {}), ('prompt', {'text': say % 'after'})],
                          None, ['before', 'after'], [], None),
        'a question to the user': ([('user_input', {'text': 'Your name?'}), ('prompt', {'text': say % 'thanks'})],
                                   None, ['Angela-here', 'thanks'], [], 'Angela-here'),
        'text for the embeddings': ([('feed_embeddings', {'text': 'The sky is green today.'}), ('prompt', {'text': say % 'fed'})],
                                    None, ['fed'], [], None),
        'empty embeddings': ([('flush_embeddings', {}), ('prompt', {'text': say % 'flushed'})], None, ['flushed'], [], None),
    }
    for name, (steps, links, wanted, unwanted, reply) in flows.items():
        pfp_open(page, make_flow(page, name, steps, links), 'plain')
        state, log = pfp_play(page, 120, reply)
        pfp_popup(page)
        book.check('flow with %s completes' % name, good_state(state), state + ' ' + log)
        for word in wanted:
            book.check('flow with %s shows %s' % (name, word), word in log, log)
        for word in unwanted:
            answers = [line for line in log.splitlines() if word in line and '@@' not in line]
            book.check('flow with %s leaves %s out' % (name, word), not answers, answers)


def pfp_runs(page, book, limit, own, number):
    for part, kinds in enumerate(groups(4, chat=True)):
        steps = [('prompt', {'text': ask_for([kind], own, 'f%d' % number), 'multi_turn': True}) for kind in kinds]
        pfp_open(page, make_flow(page, 'agents', steps), 'agents-%d-%d' % (number, part))
        before = noted()
        state, log = pfp_play(page, 400)
        pfp_popup(page)
        words = ', '.join(AGENTS[k][0] for k in kinds)
        book.check('flow with %s completes%s' % (words, ' with a limit' if limit else ''), good_state(state), state + log)
        parts = re.split(r'RESULT ', log)[1:]
        for position, kind in enumerate(kinds):
            seen = limit if AGENTS[kind][2] or not limit else 3
            judge(book, kind, 'the prompt flow', parts[position] if position < len(parts) else '', before, seen)


PANELS = {'chat': chat_panel, 'acp': acp_panel, 'pfp': pfp_panel}
PANEL = ''


def run_panel(panel):
    global PANEL
    PANEL = panel
    # One Shoter folder per panel: the three panels take their photos at the same time.
    visible.OUT = OUT / 'photos' / panel
    visible.OUT.mkdir(parents=True, exist_ok=True)
    book = Book(panel)
    place = list(PANELS).index(panel)
    with sync_playwright() as play:
        browser = play.chromium.launch(headless=False, channel='chrome', args=[
            '--window-position=%d,%d' % (20 + 190 * place, 10 + 60 * place), '--window-size=1240,860',
            '--disable-backgrounding-occluded-windows', '--disable-renderer-backgrounding',
            '--disable-background-timer-throttling', '--mute-audio'])
        page = browser.new_context(no_viewport=True, accept_downloads=True).new_page()
        page.set_default_timeout(20000)
        try:
            PANELS[panel](page, book)
        except Exception as error:
            book.check('the %s panel reached the end' % panel, False, '%s: %s' % (type(error).__name__, error))
        finally:
            (OUT / (panel + '.first-half')).write_text('done', encoding='utf-8')
            visible.photograph(panel + '-end')
            browser.close()
    failed = [r for r in book.rows if not r['passed']]
    print('%s: %d tests, %d passed, %d failed' % (panel, len(book.rows), len(book.rows) - len(failed), len(failed)), flush=True)
    (OUT / (panel + '.finished')).write_text('done', encoding='utf-8')


# --------------------------------------------------------------------------- the driver
def set_limits(values):
    path = RUNTIME / 'Tlamatini/agent/config.json'
    config = json.loads(path.read_text(encoding='utf-8-sig'))
    config.update(values)
    path.write_text(json.dumps(config, indent=2), encoding='utf-8')


def only_the_stand_in():
    """Point every model address and name of the test copy at the stand-in.

    A real Ollama does not know the model name 'standin:cloud', so an address missed here fails
    and never reaches a real (paid) model.
    """
    names = re.compile(r'[A-Za-z0-9][\w./-]*:(?:[\w.-]*-)?cloud\b')
    for path in (RUNTIME / 'Tlamatini/agent').rglob('*'):
        if path.suffix not in ('.py', '.yaml', '.json') or not path.is_file():
            continue
        text = path.read_bytes().decode('utf-8', 'surrogateescape')
        new = text.replace('11434', str(MODEL_PORT))
        if path.name in ('config.yaml', 'config.json'):
            new = names.sub('standin:cloud', new)
        if new != text:
            path.write_bytes(new.encode('utf-8', 'surrogateescape'))
    config = json.loads((RUNTIME / 'Tlamatini/agent/config.json').read_text(encoding='utf-8-sig'))
    for key, value in config.items():
        if key.endswith('_base_url') and 'ollama' in key or key == 'unified_agent_base_url':
            assert value == 'http://127.0.0.1:%d' % MODEL_PORT, key


def prepare(panels):
    shutil.rmtree(OUT, ignore_errors=True)
    if RUNTIME.exists():
        raise RuntimeError('A file of the last run is still in use: %s' % RUNTIME)
    for folder in (OUT, BIN, PIDS):
        folder.mkdir(parents=True, exist_ok=True)
    password = secrets.token_urlsafe(16)
    names = {panel: 'tester_' + panel for panel in panels}
    (OUT / 'accounts.json').write_text(json.dumps({'names': names, 'password': password}), encoding='utf-8')
    (OUT / 'login.json').write_text(json.dumps({'username': 'tester', 'password': password}), encoding='utf-8')
    source = OUT / 'fake.cs'
    source.write_text(FAKE_PROGRAM, encoding='utf-8')
    compiler = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    subprocess.run([str(compiler), '/nologo', '/out:' + str(OUT / 'fake.exe'), str(source)], check=True)
    for name in PROGRAMS:
        shutil.copy2(OUT / 'fake.exe', BIN / (name + '.exe'))
    (PIDS / 'quick.flag').write_text('', encoding='utf-8')
    env, _ = visible.prepare_runtime()
    app = RUNTIME / 'Tlamatini/agent'
    shipped = json.loads((ROOT / 'Tlamatini/agent/config.json').read_text(encoding='utf-8-sig'))
    limits = {k: shipped[k] for k in ('command_timeout_seconds', 'quick_task_timeout_seconds', 'long_task_timeout_seconds')}
    ports = {k: v for k, v in json.loads((app / 'config.json').read_text(encoding='utf-8-sig')).items()
             if k in ('django_port', 'mcp_system_server_port', 'mcp_files_search_server_port',
                      'mcp_system_client_uri', 'mcp_files_search_client_uri')}
    for name in KEYED:  # the committed files, so no key of this computer is copied or used
        text = subprocess.run(['git', 'show', 'HEAD:Tlamatini/agent/' + name], cwd=ROOT, capture_output=True, check=True).stdout
        (app / name).write_bytes(text)
    set_limits({**ports, **limits, 'ollama_base_url': 'http://127.0.0.1:%d' % MODEL_PORT, 'model_brain_research': False})
    only_the_stand_in()
    for name in ('agents_descriptions.md', 'README.md', 'BookOfTlamatini.md'):
        shutil.copy2(ROOT / name, RUNTIME / name)
    for folder in ('.git', 'src', 'blink'):
        (WORK / folder).mkdir(parents=True, exist_ok=True)
    files = {'a.py': b'x = 1\n', 'src/main.cpp': b'int main(){}\n', 'blink/blink.ino': b'void setup(){}\nvoid loop(){}\n',
             'platformio.ini': b'[env:x]\nboard = x\n', 'device.yaml': b'esphome:\n  name: x\n',
             'a.jar': b'PK\x05\x06' + bytes(18), 'a.7z': b"7z\xbc\xaf'\x1c" + bytes(64)}
    for name, data in files.items():
        (WORK / name).write_bytes(data)
    (app / 'agents/sqler/pyodbc.py').write_text(
        'class Error(Exception):\n    pass\n\n\nclass _Base:\n    def cursor(self):\n        return self\n\n'
        '    def commit(self):\n        pass\n\n    close = cancel = rollback = commit\n\n\n'
        'def connect(*args, **kwargs):\n    return _Base()\n', encoding='utf-8')
    (app / 'agents/mongoxer/pymongo.py').write_text(
        'class MongoClient:\n    def __init__(self, *args, **kwargs):\n        pass\n\n'
        '    def __getitem__(self, name):\n        return self\n\n    def close(self):\n        pass\n', encoding='utf-8')
    (RUNTIME / 'Tlamatini/jd-cli').mkdir(exist_ok=True)
    (RUNTIME / 'Tlamatini/jd-cli/jd-cli.bat').write_text('@"%s" %%*\r\n' % (BIN / 'jd.exe'), encoding='utf-8')
    env.update(OLLAMA_HOST='127.0.0.1:%d' % MODEL_PORT)
    env.update(PATH=str(BIN) + os.pathsep + env['PATH'], FAKE_PIDS=str(PIDS), BROWSER=str(BIN / 'none.exe') + ' %s')
    for name in ('TLAMATINI_CONTROLLER_TOKEN', 'TLAMATINI_CONTROLLER_URL', 'TLAMATINI_COMMAND_TIMEOUT', 'TLAMATINI_TEMP',
                 'TLAMATINI_TEMPLATES', 'TLAMATINI_AGENTS_ROOT'):
        env.pop(name, None)
    manage = [sys.executable, '-u', 'Tlamatini/manage.py']
    for name in names.values():
        subprocess.run(manage + ['createsuperuser', '--noinput'], cwd=RUNTIME, check=True, stdout=subprocess.DEVNULL,
                       env={**env, 'DJANGO_SUPERUSER_USERNAME': name, 'DJANGO_SUPERUSER_PASSWORD': password,
                            'DJANGO_SUPERUSER_EMAIL': name + '@example.com'})
    subprocess.run(manage + ['collectstatic', '--noinput'], cwd=RUNTIME, env=env, check=True, stdout=subprocess.DEVNULL)
    return env


def main():
    import urllib.request
    parser = argparse.ArgumentParser()
    parser.add_argument('--panel')
    parser.add_argument('--only', default='chat,acp,pfp')
    options = parser.parse_args()
    if options.panel:
        return run_panel(options.panel)
    panels = options.only.split(',')
    registered = visible.read_discovery()
    env = prepare(panels)
    model = ThreadingHTTPServer(('127.0.0.1', MODEL_PORT), Model)
    threading.Thread(target=model.serve_forever, daemon=True).start()
    server, children = visible.start_server(env), []
    try:
        def ready():
            try:
                return urllib.request.urlopen(BASE, timeout=5).status == 200
            except OSError:
                return False
        if not wait_until(ready, 180, 1):
            raise RuntimeError('The server did not start; read server.log')
        for panel in panels:
            script = '"%s" -X utf8 -u "%s" --panel %s' % (sys.executable, __file__, panel)
            children.append(subprocess.Popen(
                ['powershell', '-NoProfile', '-Command', "$Host.UI.RawUI.WindowTitle='Tests: %s'; cmd /c '%s 2>&1' | "
                 "ForEach-Object { $_; Add-Content -Encoding utf8 -Path '%s' -Value $_ }" % (panel, script, OUT / (panel + '.log'))],
                creationflags=subprocess.CREATE_NEW_CONSOLE))
        wait_until(lambda: all((OUT / (p + '.first-half')).exists() for p in panels), 5400, 1)
        (PIDS / 'quick.flag').unlink()
        set_limits({'command_timeout_seconds': GENERAL, 'quick_task_timeout_seconds': GENERAL, 'long_task_timeout_seconds': GENERAL})
        (OUT / 'second-half').write_text('go', encoding='utf-8')
        print('Second half: the three general entries are %d seconds now.' % GENERAL, flush=True)
        for child in children:
            child.wait(timeout=5400)
    finally:
        visible.stop_server(server)
        model.shutdown()
        visible.restore_discovery(registered)
    rows = [json.loads(line) for p in panels for line in (OUT / (p + '.jsonl')).read_text(encoding='utf-8').splitlines()]
    failed = [r for r in rows if not r['passed']]
    summary = {'edition': ROOT.name, 'tests': len(rows), 'passed': len(rows) - len(failed), 'failed': len(failed),
               'by_panel': {p: [sum(r['panel'] == p for r in rows), sum(r['panel'] == p and r['passed'] for r in rows)] for p in panels}}
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=2))
    for row in failed:
        print('FAIL', row['panel'], row['name'], '<-', row['seen'][:200].replace('\n', ' / '))
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
