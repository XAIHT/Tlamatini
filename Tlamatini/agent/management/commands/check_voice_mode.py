# Tlamatini Author Banner — Angela López Mendoza
"""Offline Voice Mode checks for source and real frozen releases.

Run from a verified visible foreground console and leave its output open. It starts the REAL
listening worker (the Ear) and speaking worker (the Mouth) under the interpreter a Voice Mode
session uses, checks that the Ear's interpreter can import its speech libraries, and talks to the
browser's Voice Mode WebSocket consumer. It contacts no model, opens no microphone, plays no
sound, starts no browser and changes no user file, and it loads no speech-recognition model (that
happens at a session's first words).

Why it exists: both workers are LOOSE scripts in the agents tree, run by another interpreter,
and they import the standard-library settings module from beside the agents tree (in an
installation: its root, carried by build_runtime_assets). None of that is visible to the import
graph, so archive membership proves nothing: only starting them in the frozen layout does (the
same reason check_terminater and check_prompt_flow_panel exist).

A Mouth without a neural voice ("engine": "none") is NOT a failure: until her voice files are
on the computer the page speaks with the browser voice.
"""

import asyncio
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.management.base import BaseCommand, CommandError
from django.template.loader import get_template
from django.urls import NoReverseMatch, reverse

from agent import voice_mode_runtime as runtime
from agent import voice_mode_settings as vms
from agent import voice_packs
from agent.routing import websocket_urlpatterns
from agent.services.agent_paths import get_agents_root

WORKERS = ('whisperer/voice_ear_worker.py', 'talker/voice_mouth_worker.py')
STATIC_ASSETS = ('agent/js/voice_mode.js', 'agent/js/voice_mode_capture_worklet.js',
                 'agent/js/voice_mode_config.js', 'agent/css/voice_mode.css')
PAGE_MARKERS = ('voice_mode.js', 'voice_mode_config.js', 'voice_mode_capture_worklet.js', 'voice_mode.css',
                'id="voice-mode-button"', 'id="config-voice-mode"', 'id="tlm-voice-mode-overlay"',
                'id="tlm-voice-packs"')
VOICE_PACK_ROUTES = ('voice_packs', 'voice_packs_start', 'voice_packs_cancel')
EAR_LIBRARIES = 'import numpy, onnxruntime, ctranslate2, faster_whisper; print("ear libraries ok")'
MOUTH_ENGINES = ('kokoro', 'supertonic', 'orpheus', 'none')
IMPORT_WAIT_SECONDS = 120         # a first import under an antivirus scan can be slow


def fail(message):
    raise CommandError('Voice Mode check failed: ' + message)


def asset_path(relative, frozen):
    target = Path(settings.STATIC_ROOT) / relative if frozen else finders.find(relative)
    return Path(target) if target else None


def worker_env():
    """The environment a worker gets (see voice_mode_runtime._Worker.ensure_ready): a frozen web
    process must not hand its own Python or DLL folder to the worker's interpreter."""
    env = os.environ.copy()
    env['PYTHONIOENCODING'] = 'utf-8'
    if getattr(sys, 'frozen', False):
        bundle = os.path.normcase(str(getattr(sys, '_MEIPASS', '')))
        env['PATH'] = os.pathsep.join(p for p in env.get('PATH', '').split(os.pathsep)
                                      if os.path.normcase(p) != bundle)
        for key in ('PYTHONHOME', 'PYTHONPATH'):
            env.pop(key, None)
    return env


async def websocket_round_trip(port):
    """As the browser does: an anonymous socket is refused; a signed-in same-origin socket is
    accepted, answers a ping and refuses an unknown command. No session is started."""
    from asgiref.testing import ApplicationCommunicator
    from channels.routing import URLRouter

    def scope(user):
        return {'type': 'websocket', 'path': '/ws/voice-mode/', 'server': ('127.0.0.1', port),
                'headers': [(b'host', f'127.0.0.1:{port}'.encode()), (b'origin', f'http://127.0.0.1:{port}'.encode())],
                'user': user}

    outcome = {}
    anonymous = ApplicationCommunicator(URLRouter(websocket_urlpatterns),
                                        scope(SimpleNamespace(pk=None, is_authenticated=False)))
    await anonymous.send_input({'type': 'websocket.connect'})
    first = await anonymous.receive_output(timeout=30)
    if first.get('type') != 'websocket.close' or first.get('code') != 4401:
        fail(f'an anonymous Voice Mode socket was not refused with 4401: {first}')
    outcome['anonymous'] = 4401

    user = SimpleNamespace(pk=990, is_authenticated=True, username='release-check', first_name='')
    communicator = ApplicationCommunicator(URLRouter(websocket_urlpatterns), scope(user))
    try:
        await communicator.send_input({'type': 'websocket.connect'})
        first = await communicator.receive_output(timeout=30)
        if first.get('type') != 'websocket.accept':
            fail(f'a signed-in same-origin Voice Mode socket was refused: {first}')

        async def answer(command):
            await communicator.send_input({'type': 'websocket.receive', 'text': json.dumps(command)})
            message = await communicator.receive_output(timeout=30)
            if message.get('type') != 'websocket.send':
                fail(f'the Voice Mode socket did not answer {command}: {message}')
            return json.loads(message['text']).get('event')

        outcome['ping'] = await answer({'action': 'ping'})
        outcome['unknown'] = await answer({'action': 'release-check'})
        if (outcome['ping'], outcome['unknown']) != ('pong', 'rejected'):
            fail(f'the Voice Mode socket answered {outcome}')
        return outcome
    finally:
        try:
            await communicator.send_input({'type': 'websocket.disconnect', 'code': 1000})
            await communicator.wait(timeout=10)
        except Exception:  # noqa: BLE001 - the verdict does not depend on a tidy goodbye
            pass


class Command(BaseCommand):
    help = 'Real-worker checks for Voice Mode (the Talk button): both workers, their libraries and the socket.'

    def handle(self, *args, **options):
        frozen = bool(getattr(sys, 'frozen', False))
        agents = Path(get_agents_root())

        # 1) the loose files the workers run, and the settings module they import from beside the agents tree
        for relative in WORKERS:
            if not (agents / relative).is_file():
                fail(f'agents/{relative} is not shipped (looked in {agents})')
        settings_module = agents.parent / 'voice_mode_settings.py'
        if not settings_module.is_file():
            fail(f'the workers import voice_mode_settings.py from beside the agents tree, and it is missing: {settings_module}')
        if frozen and agents.parent != Path(sys.executable).resolve().parent:
            fail(f'the agents tree does not sit next to the executable: {agents}')

        # 2) the page: its assets and the Talk button, Config -> Voice Mode and their scripts
        for relative in STATIC_ASSETS:
            target = asset_path(relative, frozen)
            if not target or not target.is_file() or not target.stat().st_size:
                fail(f'static asset is missing: {relative}')
        page = get_template('agent/agent_page.html').template.source
        for marker in PAGE_MARKERS:
            if marker not in page:
                fail(f'agent_page.html does not carry {marker}')

        # 3) the socket route
        if not any('ws/voice-mode' in str(pattern.pattern) for pattern in websocket_urlpatterns):
            fail('the Voice Mode WebSocket route is not registered')

        # 3b) her voice files: their addresses, and Smart Turn, which the installer carries
        #     (voice_packs.py; her voices themselves download only when someone asks)
        for name in VOICE_PACK_ROUTES:
            try:
                reverse(name)
            except NoReverseMatch:
                fail(f'the voice files address {name} is not registered')
        smart_turn = runtime.smart_turn_model()
        if frozen and (smart_turn is None or smart_turn.stat().st_size != voice_packs.SMART_TURN.size):
            fail(f'Smart Turn is not carried beside the executable (voice_models/{voice_packs.SMART_TURN.name}): '
                 f'{smart_turn}')
        packs = voice_packs.status()

        report = {'frozen': frozen, 'agents_root': str(agents), 'assets_resolved': len(STATIC_ASSETS),
                  'smart_turn': str(smart_turn) if smart_turn else None,
                  'voice_packs': {name: item.get('installed') for name, item in packs.get('packs', {}).items()},
                  'her_voice_card': packs.get('gpu')}
        try:
            # 4) the REAL Ear, as a session starts it: carried interpreter, token handshake, ready event
            started = time.monotonic()
            runtime.ear.ensure_ready()
            ear = dict(runtime.ear.info)
            if ear.get('vad') != 'silero':
                fail(f'the Ear started without Silero voice detection (it would mistake noise for speech): {ear}')
            if not str(ear.get('stt', '')).startswith('faster-whisper'):
                fail(f'the Ear reports no speech recognition: {ear}')
            report['ear'] = {key: ear.get(key) for key in ('vad', 'turn', 'stt', 'device')}
            report['ear_ready_seconds'] = round(time.monotonic() - started, 1)

            # 5) the Ear's interpreter can import what it writes the words down with (loaded at a
            #    session's first words, so starting the worker alone does not prove it)
            executable, _script = runtime.worker_launch()
            imported = subprocess.run([str(executable), '-c', EAR_LIBRARIES], env=worker_env(),
                                      capture_output=True, text=True, encoding='utf-8', errors='replace',
                                      timeout=IMPORT_WAIT_SECONDS)
            if imported.returncode != 0 or 'ear libraries ok' not in imported.stdout:
                fail(f'the Ear\'s interpreter cannot import its speech libraries ({executable}): '
                     + (imported.stderr or imported.stdout)[-600:])
            report['ear_libraries'] = 'ok'

            # 6) the REAL Mouth: it starts and says which voice it can use ("none" = browser voice)
            started = time.monotonic()
            runtime.mouth.ensure_ready()
            mouth = dict(runtime.mouth.info)
            if mouth.get('engine') not in MOUTH_ENGINES:
                fail(f'the Mouth reported an unknown voice engine: {mouth}')
            report['mouth'] = {key: mouth.get(key) for key in ('engine', 'device', 'voices', 'problems')}
            report['mouth_ready_seconds'] = round(time.monotonic() - started, 1)
        finally:
            runtime.ear.close()
            runtime.mouth.close()

        # 7) the browser's socket, through the real router and consumer
        report['websocket'] = asyncio.run(websocket_round_trip(8000))
        report['languages'] = sorted(vms.BACKCHANNEL_HINT)
        time.sleep(0.5)
        self.stdout.write(self.style.SUCCESS(json.dumps(report, ensure_ascii=False)))
