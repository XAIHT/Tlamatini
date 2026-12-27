# Tlamatini Author Banner — Angela López Mendoza
"""Offline Tlamatini-Controller checks for source and real frozen releases.

Run from a verified visible foreground console and leave its output open. It checks the shipped files and
routes, connects a pretend chat page to the real WebSocket consumer and sends it a real command, and runs the
shipped agent under the carried Python against a small local server that answers like the page would. It opens
no browser, contacts no model and changes no user file.

Why it exists: the agent and its step reader are LOOSE files in the agents tree, the page script comes from the
collected static files, and the chat tool is imported fail-open. None of the three is visible to the import
graph, so only running them in the frozen layout proves that they work.
"""

import asyncio
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.management.base import BaseCommand, CommandError
from django.template.loader import get_template
from django.urls import reverse

from agent import compact_mode, controller_hub, tlamatini_controller_tool
from agent.path_guard import get_app_temp_root
from agent.routing import websocket_urlpatterns
from agent.services.agent_paths import get_agents_root

AGENT = 'tlamatini_controller'
AGENT_FILES = ('tlamatini_controller.py', 'controller_steps.py', 'config.yaml')
STATIC_ASSET = 'agent/js/tlamatini_controller.js'
STEPS = ('set checkbox Multi-turn = on\n'
         'read usage\n'
         'set model Chained reasoning = gate-model:latest if credits > 100\n'
         'set checkbox ACPX = on if credits > 1000')


def fail(message):
    raise CommandError('Tlamatini-Controller check failed: ' + message)


async def websocket_round_trip(port):
    """Connect as a chat page does, receive one real command through the hub and answer it."""
    from asgiref.testing import ApplicationCommunicator
    from channels.routing import URLRouter

    scope = {'type': 'websocket', 'path': '/ws/tlamatini-controller/', 'server': ('127.0.0.1', port),
             'headers': [(b'host', f'127.0.0.1:{port}'.encode()), (b'origin', f'http://127.0.0.1:{port}'.encode())],
             'user': SimpleNamespace(pk=991, username='release-check', is_authenticated=True,
                                     get_username=lambda: 'release-check'),
             'session': SimpleNamespace(session_key='release-check-session')}
    page = ApplicationCommunicator(URLRouter(websocket_urlpatterns), scope)

    async def frame(kind):
        for _ in range(20):
            message = await page.receive_output(timeout=20)
            if message.get('type') == 'websocket.close':
                fail(f'the page socket was closed by the server (code {message.get("code")})')
            if message.get('type') == 'websocket.send':
                data = json.loads(message['text'])
                if data.get('t') == kind:
                    return data
        fail(f'the page never received a {kind} frame')

    async def send(data):
        await page.send_input({'type': 'websocket.receive', 'text': json.dumps(data)})

    try:
        await page.send_input({'type': 'websocket.connect'})
        first = await page.receive_output(timeout=30)
        if first.get('type') != 'websocket.accept':
            fail(f'a signed-in chat page was refused: {first}')
        await frame('hello')
        await send({'t': 'state', 'client_id': 'release-check', 'visible': True, 'focused': True})
        ticket = controller_hub.issue_ticket('991')
        for attempt in range(100):              # the server reads the state frame on its own turn
            try:
                target = controller_hub.resolve_page(ticket=ticket)
                break
            except controller_hub.ControllerError:
                if attempt == 99:
                    raise
                await asyncio.sleep(0.1)
        request = asyncio.create_task(controller_hub.call(target, 'get_checkbox', 'Multi-turn', timeout=20))
        command = await frame('command')
        await send({'t': 'receipt', 'id': command['id'], 'result': {'ok': True, 'message': 'gate', 'value': 'on'}})
        return await request
    finally:
        try:
            await page.send_input({'type': 'websocket.disconnect', 'code': 1000})
            await page.wait(timeout=10)
        except Exception:  # noqa: BLE001 - the verdict does not depend on a tidy goodbye
            pass


class PretendPage(http.server.BaseHTTPRequestHandler):
    """Answers the agent's requests the way the hub and the page do."""

    token, seen = '', []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode('utf-8'))
        if self.headers.get('X-Tlamatini-Controller-Token') != self.token:
            answer = {'ok': False, 'code': 'refused', 'message': 'bad token'}
        elif body.get('op') == 'call':
            self.seen.append((body.get('action'), body.get('name'), body.get('value')))
            answer = {'ok': True, 'message': 'done', 'name': body.get('name'), 'value': body.get('value')}
            if body.get('action') == 'read_usage':
                answer.update(value='250', variables={'usage.credits_available': 250})
        else:
            answer = {'ok': True, 'message': 'page ready', 'page': 'gate', 'user': 'release-check'}
        data = json.dumps(answer).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        """Keep the console for the verdict."""


class Command(BaseCommand):
    help = 'Checks for the Tlamatini-Controller agent, its page connection and its chat tool (source and frozen).'

    def handle(self, *args, **options):
        frozen = bool(getattr(sys, 'frozen', False))
        folder = Path(get_agents_root()) / AGENT
        for name in AGENT_FILES:
            if not (folder / name).is_file():
                fail(f'agents/{AGENT}/{name} is not shipped (looked in {folder})')
        if frozen and Path(get_agents_root()).parent != Path(sys.executable).resolve().parent:
            fail(f'the agents tree does not sit next to the executable: {get_agents_root()}')

        asset = Path(settings.STATIC_ROOT) / STATIC_ASSET if frozen else finders.find(STATIC_ASSET)
        if not asset or not Path(asset).is_file() or not Path(asset).stat().st_size:
            fail(f'static asset is missing: {STATIC_ASSET}')
        if 'tlamatini_controller.js' not in get_template('agent/agent_page.html').template.source:
            fail('the chat page does not load the page script')

        if not reverse('tlamatini_controller_api').endswith('/tlamatini_controller/api/'):
            fail('the loopback API route does not resolve')
        if not any('ws/tlamatini-controller' in str(pattern.pattern) for pattern in websocket_urlpatterns):
            fail('the page WebSocket route is not registered')

        if len(tlamatini_controller_tool.steps_module().parse_steps(STEPS)) != len(STEPS.splitlines()):
            fail('the chat tool did not read the shipped step grammar')
        if 'chat-agent-tlamatini-controller' not in {str(key).lower() for key in compact_mode.ALWAYS_ON_TOOLS}:
            fail('the chat tool is not on the always-available list')

        receipt = asyncio.run(websocket_round_trip(8000))
        if not receipt.get('ok') or receipt.get('value') != 'on':
            fail(f'the page answer did not come back: {receipt}')

        outcome = {
            'with_tlamatini': self.run_agent(frozen, folder, connected=True),
            'without_tlamatini': self.run_agent(frozen, folder, connected=False),
        }
        self.stdout.write(self.style.SUCCESS(json.dumps({
            'frozen': frozen, 'agent_loaded_from': str(folder), 'page_round_trip': 'ok', **outcome})))

    def run_agent(self, frozen, folder, connected):
        """Run the shipped agent exactly as a pool does: its own directory, the carried interpreter."""
        python = Path(sys.executable).resolve().parent / 'python' / 'python.exe' if frozen else Path(sys.executable)
        if not python.is_file():
            fail(f'the carried Python is missing: {python}')
        pool = Path(get_app_temp_root()) / 'tlamatini-controller-gate' / f'{AGENT}_1'
        shutil.rmtree(pool.parent, ignore_errors=True)
        PretendPage.token, PretendPage.seen = 'gate-token', []
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), PretendPage)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            shutil.copytree(folder, pool, ignore=shutil.ignore_patterns('__pycache__'))
            import yaml
            config = pool / 'config.yaml'
            data = yaml.safe_load(config.read_text(encoding='utf-8')) or {}
            data.update(steps=STEPS, page_wait_seconds=5, step_timeout_seconds=10, target_agents=[], source_agents=[])
            config.write_text(yaml.safe_dump(data, sort_keys=False), encoding='utf-8')
            env = os.environ.copy()
            env.update(PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8')
            for name in (controller_hub.ENV_TOKEN, controller_hub.ENV_URL):
                env.pop(name, None)
            if connected:
                env[controller_hub.ENV_TOKEN] = PretendPage.token
                env[controller_hub.ENV_URL] = f'http://127.0.0.1:{server.server_address[1]}'
            run = subprocess.run([str(python), '-u', f'{AGENT}.py'], cwd=pool, env=env, capture_output=True,
                                 text=True, encoding='utf-8', errors='replace', timeout=120)
            log_path = pool / f'{AGENT}_1.log'
            log = log_path.read_text(encoding='utf-8', errors='replace') if log_path.is_file() else ''
            expected = 'completed' if connected else 'refused'
            if 'INI_SECTION_TLAMATINI_CONTROLLER' not in log or f'status: {expected}' not in log:
                fail(f'the agent did not report "{expected}": ' + (log or run.stdout + run.stderr)[-900:])
            wanted = [('set_checkbox', 'Multi-turn', 'on'), ('set_model', 'Chained reasoning', 'gate-model:latest')]
            done = [step for step in PretendPage.seen if step[0] != 'read_usage']
            if connected and [tuple(map(str, step)) for step in done] != wanted:
                fail(f'the page received other steps than the ones asked for: {PretendPage.seen}')
            if not connected and PretendPage.seen:
                fail(f'an agent without Tlamatini still reached a page: {PretendPage.seen}')
            return expected
        finally:
            server.shutdown()
            server.server_close()
            shutil.rmtree(pool.parent, ignore_errors=True)
