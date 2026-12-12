# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Run the permanent PQC source gates from a verified visible console.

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
    'agent.test_pqc_crypto', 'agent.test_pqc_lifecycle',
    'agent.test_pqc_integration', 'agent.test_pqc_surface_documentation',
    'agent.test_agent_display_names', 'agent.test_status_vocabulary',
    'agent.test_ask_execs_allowlist', 'agent.tests.ExecReportCaptureTests',
    'agent.test_self_knowledge_is_current', 'agent.test_self_modify_gate',
    'agent.test_self_modify_switch', 'agent.test_self_update', 'agent.test_build_root_assets',
    'agent.test_legacy_buffer_keys_migration', 'agent.test_flow_file_open',
    'agent.test_flow_contracts', 'agent.test_flow_file_views', 'agent.test_flow_knowledge',
)


def main():
    require_visible_console()
    folder = ROOT / 'Temp' / 'pqc-regressions' / str(time.time_ns())
    folder.mkdir(parents=True)
    config = folder / 'config.json'
    config.write_bytes((ROOT / 'Tlamatini/agent/config.json').read_bytes())
    settings = folder / 'pqc_isolated_settings.py'
    settings.write_text(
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
           'DJANGO_SETTINGS_MODULE': 'pqc_isolated_settings',
           'TLAMATINI_TEMP': str(folder), 'TEMP': str(folder), 'TMP': str(folder)}
    manage = [sys.executable, str(ROOT / 'Tlamatini/manage.py')]
    commands = [
        ('migrate', manage + ['migrate', '--noinput']),
        ('model-drift', manage + ['makemigrations', '--check', '--dry-run']),
        ('regressions', manage + ['test', *SUITES, '--noinput', '--verbosity', '2']),
        ('runtime-carriage', manage + ['check_agent_runtimes']),
        ('flow-catalog', [sys.executable, 'scripts/update_flow_catalog.py', '--check']),
        ('skill-mirrors', [sys.executable, 'scripts/sync_assistant_skills.py', '--check']),
        ('runtime-skills', [sys.executable, 'Tlamatini/agent/skills_pkg/_meta/lint.py']),
        ('self-modify-carriage', [sys.executable, str(ROOT / '.claude/skills/tlamatini-self-modify-inclusion/scripts/sweep_self_modify.py')]),
        ('self-update-carriage', [sys.executable, str(ROOT / '.claude/skills/tlamatini-self-update-inclusion/scripts/sweep_self_update.py')]),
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
        print('\nPQC GATE: ' + name, flush=True)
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
        print('PQC GATE FINISHED: ' + name + ' = ' + str(return_code), flush=True)
    failed = any(check['exit_code'] for check in report['checks'])
    print('PQC report: ' + str(folder / 'results.json'), flush=True)
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
