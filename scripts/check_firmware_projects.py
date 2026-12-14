# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Run the permanent firmware source gates from a verified visible console.

Uses an isolated app-owned database/configuration and never the live account DB.
No release build, installation, commit, push or publication is performed.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import time

from check_python_quality import require_visible_console

ROOT = Path(__file__).resolve().parents[1]
SUITES = (
    'agent.test_firmware_profiles', 'agent.test_esp32er_agent', 'agent.test_arduiner_agent',
    'agent.test_stm32er_agent', 'agent.test_esphomer_agent', 'agent.test_flow_contracts',
    'agent.test_flow_knowledge', 'agent.test_self_knowledge_is_current', 'agent.test_agent_display_names',
    'agent.test_ask_execs_allowlist', 'agent.test_pqc_surface_documentation', 'agent.test_build_root_assets',
)


def main():
    require_visible_console()
    folder = ROOT / 'Temp' / 'firmware-regressions' / str(time.time_ns())
    folder.mkdir(parents=True)
    for sub in ('local', 'roaming', 'templates'):
        (folder / sub).mkdir()
    config = folder / 'config.json'
    config.write_bytes((ROOT / 'Tlamatini/agent/config.json').read_bytes())
    settings = folder / 'firmware_isolated_settings.py'
    settings.write_text(
        'import subprocess\n'
        'subprocess._conhost_guard_applied = True\n'
        'subprocess.CREATE_NO_WINDOW = 0\n'
        'import serial.tools.list_ports\n'
        'serial.tools.list_ports.comports = lambda: []\n'
        'from tlamatini.settings import *\n'
        'import copy\n'
        'DATABASES = copy.deepcopy(DATABASES)\n'
        "DATABASES['default']['NAME'] = " + repr(str(folder / 'checks.sqlite3')) + '\n'
        "DATABASES['default']['TEST'] = {'NAME': " + repr(str(folder / 'test.sqlite3')) + '}\n'
        'LOGGING = copy.deepcopy(LOGGING)\n'
        "for handler in LOGGING.get('handlers', {}).values():\n"
        "    if 'filename' in handler: handler['filename'] = " + repr(str(folder / 'django.log')) + '\n',
        encoding='utf-8')
    env = {**os.environ, 'CONFIG_PATH': str(config), 'PYTHONUTF8': '1', 'PYTHONNOUSERSITE': '1',
           'PYTHONIOENCODING': 'utf-8', 'PYTHONUNBUFFERED': '1',
           'PYTHONPATH': os.pathsep.join((str(folder), str(ROOT / 'Tlamatini'))),
           'DJANGO_SETTINGS_MODULE': 'firmware_isolated_settings',
           'TLAMATINI_TEMP': str(folder), 'TEMP': str(folder), 'TMP': str(folder),
           'TMPDIR': str(folder), 'TLAMATINI_TEMPLATES': str(folder / 'templates'),
           'LOCALAPPDATA': str(folder / 'local'), 'APPDATA': str(folder / 'roaming'),
           'HOME': str(folder), 'USERPROFILE': str(folder)}
    manage = [sys.executable, str(ROOT / 'Tlamatini/manage.py')]
    commands = [
        ('migrate', manage + ['migrate', '--noinput']),
        ('model-drift', manage + ['makemigrations', '--check', '--dry-run']),
        ('regressions', manage + ['test', *SUITES, '--noinput', '--verbosity', '1']),
        ('runtime-carriage', manage + ['check_agent_runtimes']),
        ('flow-catalog', [sys.executable, 'scripts/update_flow_catalog.py', '--check']),
    ]
    report = {'repository': str(ROOT), 'isolated_directory': str(folder), 'checks': []}
    for name, command in commands:
        # Recheck the console between tools, including after child test processes.
        deadline = time.monotonic() + 300
        while True:
            try:
                require_visible_console()
                break
            except SystemExit:
                if time.monotonic() >= deadline:
                    raise
                print('PAUSED: bring this development console back to the foreground.', flush=True)
                time.sleep(5)
        print('\nfirmware GATE: ' + name, flush=True)
        log_path = folder / (name + '.log')
        with log_path.open('w', encoding='utf-8') as log_file:
            process = subprocess.Popen(command, cwd=ROOT, env=env,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                       text=True, encoding='utf-8', errors='replace')
            for line in process.stdout:
                log_file.write(line)
                log_file.flush()
                print(line, end='', flush=True)
            return_code = process.wait()
        report['checks'].append({'name': name, 'exit_code': return_code,
                                 'log': str(log_path)})
        (folder / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        print('firmware GATE FINISHED: ' + name + ' = ' + str(return_code), flush=True)
    failed = any(check['exit_code'] for check in report['checks'])
    print('firmware report: ' + str(folder / 'results.json'), flush=True)
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
