# Tlamatini Author Banner — Angela López Mendoza
"""Offline Tlachihuani-Controller checks for source and real frozen releases.

Run from a verified visible foreground console and leave its output open. It checks the shipped files, the
guides in both languages and the ability list, builds a gesture and a flow pill, and runs the shipped agent
under the carried Python with steps that only read a guide and write into a temporary folder. It never
touches Tlachihuani, contacts no model and changes no user file.

Why it exists: the agent, its step language and its guides are LOOSE files in the agents tree, and the chat
tool is imported fail-open. Neither is visible to the import graph, so only running them in the frozen layout
proves that they work.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml
from django.core.management.base import BaseCommand, CommandError
from django.urls import reverse

from agent import tlachihuani_controller_tool
from agent.path_guard import get_app_temp_root
from agent.services.agent_paths import get_agents_root
from agent.services.prompt_flow_panel import validate_flow

AGENT = 'tlachihuani_controller'
AGENT_FILES = ('tlachihuani_controller.py', 'tlachihuani_steps.py', 'tlachihuani_client.py', 'tlachihuani_gestures.py',
               'tlachihuani_pills.py', 'config.yaml', 'knowledge/catalog.json')
STEPS = '''guide gestures
new gesture Release check = close window
stage 1: right open hand
stage 2: right closed fist, finish
save gesture
new pill Release check
ask person: What topic?
prompt: Write one line about {{last_output}}
save pill'''


def fail(message):
    raise CommandError('Tlachihuani-Controller check failed: ' + message)


class Command(BaseCommand):
    help = 'Checks for the Tlachihuani-Controller agent, its guides and its chat tool (source and frozen).'

    def handle(self, *args, **options):
        frozen = bool(getattr(sys, 'frozen', False))
        folder = Path(get_agents_root()) / AGENT
        steps = tlachihuani_controller_tool.steps_module()
        guides = tuple(f'knowledge/{language}/{topic}.md' for language in ('en', 'es') for topic in steps.TOPICS)
        for name in AGENT_FILES + guides:
            if not (folder / name).is_file() or not (folder / name).stat().st_size:
                fail(f'agents/{AGENT}/{name} is not shipped (looked in {folder})')
        if frozen and Path(get_agents_root()).parent != Path(sys.executable).resolve().parent:
            fail(f'the agents tree does not sit next to the executable: {get_agents_root()}')

        abilities = json.loads((folder / 'knowledge' / 'catalog.json').read_text(encoding='utf-8')).get('abilities') or []
        if not abilities or any(item['protection'] not in 'RCAXU' or item['guide'] not in steps.TOPICS for item in abilities):
            fail('the ability list is empty or has an ability without its protection or its guide')
        if not reverse('update_tlachihuani_controller_connection', args=['tlachihuani-controller-1']):
            fail('the canvas route does not resolve')
        prepared = tlachihuani_controller_tool.prepare({'steps': STEPS})
        if len(prepared.steps) != 3:
            fail(f'the chat tool read {len(prepared.steps)} steps instead of 3')

        files = self.run_agent(frozen, folder)
        self.stdout.write(self.style.SUCCESS(json.dumps({
            'frozen': frozen, 'agent_loaded_from': str(folder), 'abilities': len(abilities), 'guides': len(guides), 'files': files})))

    def run_agent(self, frozen, folder):
        """Run the shipped agent exactly as a pool does: its own directory, the carried interpreter."""
        python = Path(sys.executable).resolve().parent / 'python' / 'python.exe' if frozen else Path(sys.executable)
        if not python.is_file():
            fail(f'the carried Python is missing: {python}')
        work = Path(get_app_temp_root()) / 'tlachihuani-controller-gate'
        pool = work / f'{AGENT}_1'
        shutil.rmtree(work, ignore_errors=True)
        try:
            shutil.copytree(folder, pool, ignore=shutil.ignore_patterns('__pycache__'))
            config = pool / 'config.yaml'
            data = yaml.safe_load(config.read_text(encoding='utf-8')) or {}
            data.update(steps=STEPS, target_agents=[], source_agents=[])
            config.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding='utf-8')
            env = os.environ.copy()
            # Where Tlachihuani is installed, the agent would ask the real HandGI to save this gesture. A door that
            # does not exist makes it work as on a computer without Tlachihuani and write its files in this folder.
            env.update(PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', TLAMATINI_TEMPLATES=str(work / 'Templates'),
                       TLACHIHUANI_CONTROL_EXE=str(work / 'no-door' / 'Tlachihuani.Control.exe'),
                       TLACHIHUANI_USER_DIR=str(work / 'user'))
            run = subprocess.run([str(python), '-u', f'{AGENT}.py'], cwd=pool, env=env, capture_output=True,
                                 text=True, encoding='utf-8', errors='replace', timeout=120)
            log_path = pool / f'{AGENT}_1.log'
            log = log_path.read_text(encoding='utf-8', errors='replace') if log_path.is_file() else ''
            if 'INI_SECTION_TLACHIHUANI_CONTROLLER' not in log or 'status: completed' not in log:
                fail('the agent did not finish its steps: ' + (log or run.stdout + run.stderr)[-1200:])
            if 'catalog: bundled' not in log:
                fail('the agent used the Tlachihuani of this computer instead of working without it')
            made = {path.suffix: path for path in (work / 'Templates' / 'Tlachihuani').glob('Release check*')}
            if '.fpmt' not in made:
                fail('the agent did not write the flow pill')
            validate_flow(json.loads(made['.fpmt'].read_text(encoding='utf-8')))
            gesture = next((path for path in made.values() if path.suffix == '.json'), None)
            if gesture is None or json.loads(gesture.read_text(encoding='utf-8'))['Gesture']['Enabled'] is not False:
                fail('the agent did not write the gesture switched off')
            return sorted(path.name for path in made.values())
        finally:
            shutil.rmtree(work, ignore_errors=True)
