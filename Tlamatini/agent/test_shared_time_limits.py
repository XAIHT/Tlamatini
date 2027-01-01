"""Time limits that every agent shares, and that really stop the program.

Real agents run here, each in its own copy, with a program that never ends and that
starts two more: one itself, and one through a helper that closes at once. A limit passes only when the agent reports the real number of
seconds AND no process of that program is alive afterwards.
"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import psutil
import yaml
from django.test import SimpleTestCase

AGENT_APP = Path(__file__).resolve().parent
AGENTS = AGENT_APP / 'agents'
BEGIN = '# >>> SHARED TIME LIMIT HELPERS'
END = '# <<< SHARED TIME LIMIT HELPERS <<<'
ENTRIES = {
    'command_timeout_seconds': 86400,
    'quick_task_timeout_seconds': 300,
    'long_task_timeout_seconds': 1800,
}
CSC = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'

# Prints a version when asked for one. Otherwise it starts a second copy of itself, and a
# third one through a helper that closes at once, as Perl from Git does with pdflatex.
# It notes the three process numbers, writes one line and never ends.
FAKE_PROGRAM = r'''
using System; using System.Diagnostics; using System.IO; using System.Threading;
class Fake {
  static void Note() { File.WriteAllText(Path.Combine(Environment.GetEnvironmentVariable("FAKE_PIDS"),
      Process.GetCurrentProcess().Id + ".pid"), ""); }
  static int Main(string[] a) {
    string all = " " + string.Join(" ", a).ToLower() + " ";
    if (all.Contains("--child")) { Note(); Thread.Sleep(120000); return 0; }
    if (all.Contains("version") || all.Contains(" -v ")) { Console.WriteLine("Fake nmap PlatformIO Core, version 6.2.0 Version: 1.6.0"); return 0; }
    string me = Process.GetCurrentProcess().MainModule.FileName;
    if (all.Contains("--helper")) { Process.Start(new ProcessStartInfo(me, "--child") { UseShellExecute = false }); return 0; }
    Note();
    foreach (string mode in new[] { "--child", "--helper" }) {
      var p = Process.Start(new ProcessStartInfo(me, mode) { UseShellExecute = false });
      if (mode == "--helper") p.WaitForExit();
    }
    Console.WriteLine("half the work is written"); Console.Out.Flush();
    Thread.Sleep(120000); return 0;
  }
}
'''


def _block(path):
    text = path.read_bytes().decode('utf-8').replace('\r\n', '\n')
    if BEGIN not in text:
        return None
    return text[text.index(BEGIN):text.index(END) + len(END)]


def _programs():
    return sorted(p for p in AGENTS.glob('*/*.py') if _block(p))


class SharedLimitSourceTests(SimpleTestCase):
    """The rules that keep the limits general and identical."""

    def test_every_agent_that_runs_programs_carries_the_same_helpers(self):
        blocks = {p: _block(p) for p in _programs()}
        self.assertGreaterEqual(len(blocks), 28)
        self.assertEqual(len(set(blocks.values())), 1)

    def test_config_holds_the_three_general_entries_and_none_per_agent(self):
        config = json.loads((AGENT_APP / 'config.json').read_text(encoding='utf-8-sig'))
        for entry, seconds in ENTRIES.items():
            self.assertEqual(config.get(entry), seconds, entry)
        names = {p.name for p in AGENTS.iterdir() if p.is_dir()}
        per_agent = [k for k in config if re.match(r'(.+)_(command_)?timeout', k)
                     and re.match(r'(.+?)_(command_)?timeout', k).group(1) in names]
        self.assertEqual(per_agent, [])

    def test_no_agent_uses_the_call_that_leaves_programs_running(self):
        allowed = {'_stop_tree', '_kill_tree', 'render_with_powerpoint'}
        found = []
        for path in _programs():
            tree = ast.parse(path.read_bytes())
            for function in ast.walk(tree):
                if not isinstance(function, ast.FunctionDef) or function.name in allowed:
                    continue
                for node in ast.walk(function):
                    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                            and node.func.attr == 'run' and getattr(node.func.value, 'id', '') == 'subprocess'
                            and not self._is_taskkill(node)):
                        found.append(f'{path.name}:{node.lineno} {function.name}')
        self.assertEqual(found, [])

    @staticmethod
    def _is_taskkill(node):
        return bool(node.args) and 'taskkill' in ast.dump(node.args[0]).lower()

    def test_templates_leave_the_limit_to_the_general_entry(self):
        for folder in sorted({p.parent for p in _programs()}):
            if folder.name == 'pptxer':  # it keeps its own 600 s for the PowerPoint worker
                continue
            settings = yaml.safe_load((folder / 'config.yaml').read_text(encoding='utf-8')) or {}
            for key in ('command_timeout_seconds', 'command_timeout'):
                if key in settings:
                    self.assertIsNone(settings[key], f'{folder.name}.{key}')

    def test_the_chat_word_timeout_reaches_the_agents_own_setting(self):
        from agent import tools
        for name, key in (('ssher', 'command_timeout_seconds'), ('pythonxer', 'command_timeout_seconds'),
                          ('latexer', 'command_timeout'), ('nmapper', 'command_timeout')):
            config = yaml.safe_load((AGENTS / name / 'config.yaml').read_text(encoding='utf-8'))
            config, error, _ = tools._apply_requested_assignments_to_config(
                config, "Run it with timeout='45'", aliases=tools._timeout_alias(config))
            self.assertFalse(error, name)
            self.assertEqual(float(config[key]), 45.0, name)
        self.assertIsNone(tools._timeout_alias({'timeout': 30, 'command_timeout': 300}))

    def test_settings_after_a_script_of_several_lines_are_not_part_of_the_script(self):
        from agent import tools
        agents = {name: yaml.safe_load((AGENTS / name / 'config.yaml').read_text(encoding='utf-8'))
                  for name in ('executer', 'pythonxer')}
        script = "script='import os\nprint(1)\n'"
        limit = 'command_timeout_seconds'
        for name, tail, expected in (
                ('pythonxer', ", timeout='900'", {limit: 900}),
                ('pythonxer', ", timeout=2.5 seconds.", {limit: 2.5}),
                ('pythonxer', ', execute_forked_window=true', {'execute_forked_window': True}),
                ('executer', ", execute_forked_window=true, timeout='900'", {'execute_forked_window': True, limit: 900}),
                ('executer', "; timeout='900', and non_blocking=false", {limit: 900, 'non_blocking': False}),
                ('pythonxer', ', ruff_blocking=false', {'ruff_blocking': False})):
            with self.subTest(agent=name, tail=tail):
                self.assertEqual(tools._split_settings_tail(f'Run it with {script}{tail}', agents[name]),
                                 (f'Run it with {script}', expected))
        for untouched in ("Run Executer with script='dir', timeout='900'", "script='a\ntimeout=5\nb'",
                          "script='a\nb', other='900'", "script='a\nb', execute_forked_window=true, other=1",
                          "script='a\nb', timeout='soon'", "script='a = \"x\"\nf(\"b\", timeout=5)\n'"):
            with self.subTest(untouched=untouched):
                self.assertEqual(tools._split_settings_tail(untouched, agents['executer']), (untouched, {}))
        self.assertEqual(tools._split_settings_tail(script + ', script=1', {'script': ''}), (script + ', script=1', {}))

    def test_every_agent_that_stops_a_program_keeps_what_it_wrote(self):
        for name in ('de_compresser', 'j_decompiler', 'gitter', 'dockerer', 'kuberneter', 'ssher', 'scper'):
            source = (AGENTS / name / (name + '.py')).read_text(encoding='utf-8')
            with self.subTest(agent=name):
                self.assertIn('_partial_output(expired)', source)

    def test_every_agent_finds_the_next_agent_of_a_flow(self):
        """In a flow the folder is `sleeper_3` and its script is `sleeper.py`."""
        for script in sorted(AGENTS.glob('*/*.py')):
            source = script.read_text(encoding='utf-8')
            if script.stem != script.parent.name or 'def start_agent(' not in source:
                continue
            with self.subTest(agent=script.stem):
                self.assertRegex(source, r"def get_agent_script_path|number\.isdigit\(\)")

    def test_mongoxer_writes_its_log_inside_its_own_folder(self):
        source = (AGENTS / 'mongoxer/mongoxer.py').read_text(encoding='utf-8')
        self.assertIn("LOG_FILE_PATH = f'{CURRENT_DIR_NAME}.log'", source)

    def test_direct_command_and_decompiler_stop_the_whole_tree(self):
        source = (AGENT_APP / 'tools.py').read_text(encoding='utf-8')
        body = source[source.index('def decompile_java('):source.index('def agent_parametrizer(')]
        self.assertIn('_run_command_bounded(cmd', body)
        self.assertNotIn('subprocess.run(', body)

    def test_direct_commands_use_the_same_stop_code_as_the_agents(self):
        def functions(path):
            text = path.read_bytes().decode('utf-8').replace('\r\n', '\n')
            return {n.name: ast.get_source_segment(text, n) for n in ast.parse(text).body
                    if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
        chat, agent = functions(AGENT_APP / 'tools.py'), functions(AGENTS / 'ssher' / 'ssher.py')
        for name in ('_start_program', '_stop_tree', '_OwnLimit', '_WorkWatch'):
            self.assertEqual(chat[name], agent[name], name)
        self.assertIn('_start_program(', chat['_run_command_bounded'])
        self.assertNotIn('subprocess.Popen(', chat['_run_command_bounded'])


class SharedLimitValueTests(SimpleTestCase):
    """Which number wins."""

    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix='limits-'))
        self.addCleanup(shutil.rmtree, self.home, True)
        folder = self.home / 'agents' / 'pools' / 'x' / 'probe_1'
        folder.mkdir(parents=True)
        self.namespace = {'os': os, 'subprocess': subprocess, '__file__': str(folder / 'probe.py')}
        exec(_block(AGENTS / 'ssher' / 'ssher.py'), self.namespace)
        self.saved = os.environ.pop('CONFIG_PATH', None)
        self.addCleanup(lambda: os.environ.update({'CONFIG_PATH': self.saved}) if self.saved else None)

    def limit(self, own, general=None, default=300):
        path = self.home / 'config.json'
        if general is None:
            path.unlink(missing_ok=True)
        else:
            path.write_text(general if isinstance(general, str) else json.dumps({'entry': general}),
                            encoding='utf-8')
        return self.namespace['_shared_limit'](own, 'entry', default)

    def test_own_value_wins_then_general_then_default(self):
        self.assertEqual(self.limit(12, 40), 12)
        self.assertEqual(self.limit('12.5', 40), 12.5)
        self.assertEqual(self.limit(None, 40), 40)
        self.assertEqual(self.limit(None, None), 300)

    def test_wrong_values_never_stop_an_agent(self):
        for wrong in (0, -5, '', 'abc', True, 'nan', 'inf', [], {}):
            self.assertEqual(self.limit(wrong, 40), 40, repr(wrong))
            self.assertEqual(self.limit(None, wrong), 300, repr(wrong))
        self.assertEqual(self.limit(None, '{broken'), 300)
        self.assertEqual(self.limit(None, '\ufeff{"entry": 41}'), 41)

    def test_an_unrelated_program_with_a_reused_number_is_never_closed(self):
        """Windows gives old numbers to new programs. An older program cannot be a child."""
        wait = [sys.executable, '-c', 'import time; time.sleep(60)']
        stranger = subprocess.Popen(wait)
        self.addCleanup(stranger.wait)
        self.addCleanup(stranger.kill)
        time.sleep(1.0)
        program = subprocess.Popen(wait)
        with mock.patch.object(psutil, '_ppid_map', return_value={stranger.pid: program.pid}):
            self.namespace['_stop_tree'](program)
        self.assertIsNotNone(program.poll())
        self.assertIsNone(stranger.poll())

    def test_the_result_of_a_window_is_read_after_it_is_written(self):
        """The file exists a moment before its number does."""
        for name in ('executer', 'pythonxer'):
            source = (AGENTS / name / (name + '.py')).read_text(encoding='utf-8')
            part = next(n for n in ast.parse(source).body
                        if isinstance(n, ast.FunctionDef) and n.name == '_read_exit_code')
            space = {'os': os, 're': re, 'time': time}
            exec(ast.get_source_segment(source, part), space)
            result = self.home / f'{name}.txt'
            result.write_text('')
            late = threading.Timer(0.4, result.write_text, args=('3',))
            late.start()
            with self.subTest(agent=name):
                self.assertEqual(space['_read_exit_code'](str(result)), 3)
                result.write_text('')
                self.assertIsNone(space['_read_exit_code'](str(result), 0.2))
            late.join()

    def test_one_week_is_the_longest(self):
        self.assertEqual(self.limit(9_999_999, 40), 604800)

    def test_config_path_points_to_another_config(self):
        other = self.home / 'other.json'
        other.write_text('{"entry": 77}', encoding='utf-8')
        os.environ['CONFIG_PATH'] = str(other)
        self.addCleanup(os.environ.pop, 'CONFIG_PATH', None)
        self.assertEqual(self.limit(None, 40), 77)

    def test_stopping_one_program_leaves_every_other_program_open(self):
        start, wait = self.namespace['_start_program'], [sys.executable, '-c', 'import time; time.sleep(60)']
        first, second, plain = start(wait), start(wait), subprocess.Popen(wait)
        for program in (first, second, plain):
            self.addCleanup(program.wait)
            self.addCleanup(program.kill)
        self.namespace['_stop_tree'](first)
        self.assertIsNotNone(first.poll())
        self.assertIsNone(second.poll())
        self.assertIsNone(plain.poll())

    def test_a_program_left_open_by_a_normal_run_stays_open(self):
        """Also one that Windows must start outside every group (0x01000000)."""
        for flags in (8, 0x01000008):
            left = self.namespace['_run_bounded'](
                [sys.executable, '-c', 'import subprocess, sys\n'
                 'print(subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"],'
                 f' stdin=-3, stdout=-3, stderr=-3, creationflags={flags}).pid)'],
                capture_output=True, text=True, timeout=30)
            self.assertEqual(left.returncode, 0, left.stderr)
            program = psutil.Process(int(left.stdout))
            self.addCleanup(program.kill)
            time.sleep(0.5)
            self.assertTrue(program.is_running())

    def test_a_normal_program_is_not_changed(self):
        run = self.namespace['_run_bounded']
        done = run([sys.executable, '-c', 'import sys;print("a"+sys.stdin.read());sys.exit(3)'],
                   input='b', capture_output=True, text=True, timeout=30)
        self.assertEqual((done.returncode, done.stdout.strip()), (3, 'ab'))
        with self.assertRaises(subprocess.CalledProcessError):
            run([sys.executable, '-c', 'raise SystemExit(2)'], check=True, timeout=30)
        with self.assertRaises(FileNotFoundError):
            run(['no-such-program-here'], timeout=30)


@unittest.skipUnless(sys.platform == 'win32' and CSC.exists(), 'needs Windows and its C# compiler')
class RealAgentLimitTests(SimpleTestCase):
    """Every agent runs for real against a program that never ends."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.home = Path(tempfile.mkdtemp(prefix='limit-runs-'))
        cls.programs = cls.home / 'programs'
        cls.programs.mkdir()
        (cls.home / 'fake.cs').write_text(FAKE_PROGRAM, encoding='utf-8')
        subprocess.run([str(CSC), '/nologo', f'/out:{cls.programs / "fake.exe"}', str(cls.home / 'fake.cs')],
                       check=True, capture_output=True, timeout=120)
        for name in ('docker', 'kubectl', 'ssh', 'scp', 'git', 'ruff', '7z', 'arduino-cli', 'pio', 'esphome',
                     'nmap', 'subfinder', 'pdflatex'):
            shutil.copy2(cls.programs / 'fake.exe', cls.programs / f'{name}.exe')
        cls.count = 0

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.home, ignore_errors=True)
        super().tearDownClass()

    def run_agent(self, name, settings, general=3, files=None, env=None, wait=75, code=None):
        """Run a copy of the agent, or ``code`` beside it; the general entries say 3 s."""
        type(self).count += 1
        root = self.home / f'app{self.count}'
        folder = root / 'agents' / 'pools' / 'session' / f'{name}_1'
        shutil.copytree(AGENTS / name, folder, ignore=shutil.ignore_patterns('__pycache__', '*.log', 'agent.pid'))
        for helper in ('tlamatini_hardware.py', 'firmware_boards.json', 'model_settings.py', 'visual_errors.py'):
            if (AGENTS / helper).is_file():  # the panel and the chat copy these beside the agent
                shutil.copy2(AGENTS / helper, folder / helper)
        (root / 'config.json').write_text(json.dumps(dict.fromkeys(ENTRIES, general)), encoding='utf-8')
        (root / 'jd-cli').mkdir()  # J-Decompiler looks for it above its own folder
        (root / 'jd-cli' / 'jd-cli.bat').write_text(f'@"{self.programs / "fake.exe"}"\r\n', encoding='ascii')
        config = yaml.safe_load((folder / 'config.yaml').read_text(encoding='utf-8')) or {}
        config.update(settings)
        (folder / 'config.yaml').write_text(yaml.safe_dump(config, allow_unicode=True), encoding='utf-8')
        for file, text in (files or {}).items():
            (folder / file).write_text(text, encoding='utf-8')
        pids = root / 'pids'
        pids.mkdir()
        environment = {**os.environ, 'FAKE_PIDS': str(pids), 'PYTHONUTF8': '1',
                       'PATH': f'{self.programs}{os.pathsep}{os.environ["PATH"]}'}
        for key in ('CONFIG_PATH', 'TLAMATINI_COMMAND_TIMEOUT', 'AGENT_REANIMATED'):
            environment.pop(key, None)
        environment.update(env or {})
        started = time.time()
        with open(root / 'errors.txt', 'wb') as errors:
            done = subprocess.run([sys.executable, *(['-c', code] if code else [f'{name}.py'])], cwd=folder, env=environment, timeout=wait,
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=errors)
        log = ''.join(p.read_text(encoding='utf-8', errors='replace')
                      for p in (*folder.glob('*.log'), *folder.parent.glob('*.log')))
        log = log or (root / 'errors.txt').read_text(encoding='utf-8', errors='replace')
        time.sleep(0.5)
        numbers = [int(p.stem) for p in pids.glob('*.pid')]
        alive = [n for n in numbers if psutil.pid_exists(n)]
        for number in alive:
            psutil.Process(number).kill()
        return {'log': log, 'numbers': numbers, 'alive': alive, 'seconds': time.time() - started,
                'exit': done.returncode, 'folder': folder}

    def assert_stopped(self, name, result, seconds=3, programs=3):
        log = result['log'][-3000:]
        self.assertGreaterEqual(len(result['numbers']), programs, f'{name}: the program did not run\n{log}')
        self.assertEqual(result['alive'], [], f'{name}: programs were left running\n{log}')
        self.assertLess(result['seconds'], 60, name)
        self.assertRegex(log, rf'(?<!\d){seconds}(\.0)?\s?s', f'{name}: the real limit is not in the log')
        self.assertRegex(log.lower(), r'timed out|timeout|time limit|reaped as hanged', name)

    def script(self):
        """A Python script that starts the program and waits for it."""
        return textwrap.dedent(f'''
            import subprocess
            print("half the work is written", flush=True)
            subprocess.run([r"{self.programs / 'fake.exe'}"])
        ''')

    def test_executer(self):
        fake = str(self.programs / 'fake.exe')
        result = self.run_agent('executer', {'script': fake})
        self.assert_stopped('executer', result)
        self.assertIn('half the work is written', result['log'])
        self.assert_stopped('executer own value', self.run_agent(
            'executer', {'script': fake, 'command_timeout_seconds': 2}, general=50), seconds=2)
        self.assert_stopped('executer variable', self.run_agent(
            'executer', {'script': fake}, general=50, env={'TLAMATINI_COMMAND_TIMEOUT': '4'}), seconds=4)
        self.assert_stopped('executer window', self.run_agent(
            'executer', {'script': fake, 'execute_forked_window': True}))

    def test_pythonxer(self):
        result = self.run_agent('pythonxer', {'script': self.script()})
        self.assert_stopped('pythonxer', result)
        self.assertIn('half the work is written', result['log'])
        self.assert_stopped('pythonxer own value', self.run_agent(
            'pythonxer', {'script': self.script(), 'command_timeout_seconds': 2}, general=50), seconds=2)
        self.assert_stopped('pythonxer window', self.run_agent(
            'pythonxer', {'script': self.script(), 'execute_forked_window': True}))

    def test_text_written_by_a_python_script_is_kept_when_it_is_stopped(self):
        script = 'import time\nprint("half the work is written")\ntime.sleep(120)\n'
        (self.programs / 'waits.py').write_text(script, encoding='utf-8')
        command = f'"{sys.executable}" "{self.programs / "waits.py"}"'
        for name, settings in (('pythonxer', {'script': script}), ('executer', {'script': command})):
            with self.subTest(agent=name):
                result = self.run_agent(name, settings)
                self.assertIn('timed out (3s limit)', result['log'])
                self.assertIn('half the work is written', result['log'].split('timed out')[0])

    def test_a_program_that_the_script_leaves_open_does_not_hold_the_agent(self):
        fake = self.programs / 'fake.exe'
        script = (f'import subprocess\nsubprocess.Popen([r"{fake}"], creationflags=8)\n'
                  'print("the script ended")\n')
        result = self.run_agent('pythonxer', {'script': script}, general=30)
        self.assertLess(result['seconds'], 20)
        self.assertIn('the script ended', result['log'])
        self.assertNotIn('timed out', result['log'])

    def test_monitors_servers_and_downloads_leave_nothing_running(self):
        fake, env = repr(str(self.programs / 'fake.exe')), 'dict(__import__("os").environ)'
        for name, code in (
                ('arduiner', f'import arduiner\narduiner._bounded_monitor([{fake}], {{"monitor_seconds": 2}}, {env})'),
                ('esphomer', f'import esphomer\nesphomer._bounded_logs([{fake}], '
                             f'{{"monitor_seconds": 2, "config_path": "x.yaml"}}, {env})'),
                ('stm32er', f'import stm32er\nclient = stm32er._McpStdioClient([{fake}], "x", {env}, ".", 2, 2)\n'
                            'client.start()\ntry:\n    client.initialize()\nexcept RuntimeError:\n'
                            '    pass\nfinally:\n    client.close()'),
                ('video_analyzer', f'import logging, video_fetch\nvideo_fetch._run([{fake}], {env}, 2, logging)')):
            with self.subTest(agent=name):
                result = self.run_agent(name, {}, code=code)
                self.assertEqual(len(result['numbers']), 3, result['log'][-2000:])
                self.assertEqual(result['alive'], [])
        result = self.run_agent('acpxer', {'agent_id': 'claude', 'command': str(self.programs / 'fake.exe'),
                                           'task': 'hello', 'timeout_seconds': 3})
        self.assertEqual((len(result['numbers']), result['alive']), (3, []), result['log'][-2000:])

    def test_sqler_and_mongoxer(self):
        quiet = 'import time\ntime.sleep(120)\n'
        driver = ('class _X:\n'
                  '    def __getattr__(self, name): return lambda *a, **k: _X()\n'
                  '    def __getitem__(self, name): return _X()\n')
        for name, files in (('sqler', {'pyodbc.py': driver + 'def connect(*a, **k): return _X()\nError = Exception\n'}),
                            ('mongoxer', {'pymongo.py': driver + 'class MongoClient(_X):\n'
                                                                 '    def __init__(self, *a, **k): pass\n'})):
            result = self.run_agent(name, {'script': quiet}, files=files)
            self.assertIn('timed out (3s limit)', result['log'], name)
            self.assertLess(result['seconds'], 40, name)
            self.assertFalse((result['folder'] / 'agent.pid').exists(), name)
            normal = self.run_agent(name, {'script': 'logging.info("the work is done")'}, files=files)
            self.assertIn('the work is done', normal['log'], name)
            self.assertNotIn('timed out', normal['log'], name)

    def workspace(self):
        """Small real files for the agents that need one."""
        work = self.home / f'work{self.count}'
        for folder in ('.git', 'src', 'blink'):
            (work / folder).mkdir(parents=True)
        for file, text in (('a.py', 'x = 1\n'), ('src/main.cpp', 'void setup(){}\nvoid loop(){}\n'),
                           ('blink/blink.ino', 'void setup(){}\nvoid loop(){}\n'),
                           ('platformio.ini', '[env:esp32dev]\nplatform = espressif32\nboard = esp32dev\n'
                                              'framework = arduino\n'),
                           ('device.yaml', 'esphome:\n  name: x\nesp32:\n  board: esp32dev\n')):
            (work / file).write_text(text, encoding='utf-8')
        (work / 'a.jar').write_bytes(b'PK\x05\x06' + b'\0' * 18)
        (work / 'a.7z').write_bytes(b"7z\xbc\xaf'\x1c" + b'\0' * 64)
        return work

    def check(self, name, settings):
        work = self.workspace()

        def fill(value):
            if isinstance(value, str):
                return value.replace('@work', str(work)).replace('@bin', str(self.programs))
            return value
        self.assert_stopped(name, self.run_agent(name, {k: fill(v) for k, v in settings.items()}))


AGENT_RUNS = {
    'dockerer': {'command': 'ps'},
    'kuberneter': {},
    'ssher': {'ip': '127.0.0.1', 'script': 'echo hi'},
    'scper': {'ip': '127.0.0.1', 'file': '@work\\a.py'},
    'gitter': {'repo_path': '@work', 'command': 'status'},
    'analyzer': {'target_path': '@work', 'tools': ['ruff']},
    'de_compresser': {'input': '@work\\a.7z', 'output': '@work\\out', 'passwordless': True},
    'arduiner': {'action': 'core_install', 'core_spec': 'arduino:avr', 'arduino_cli_executable': '@bin\\arduino-cli.exe'},
    'esp32er': {'action': 'system_info', 'platform_profile': 'configured',
                'pio_executable': '@bin\\pio.exe'},
    'stm32er': {'action': 'system_info', 'platform_profile': 'configured',
                'stm32_backend': 'platformio', 'pio_executable': '@bin\\pio.exe'},
    'esphomer': {'action': 'config', 'config_path': '@work\\device.yaml',
                 'esphome_executable': '@bin\\esphome.exe'},
    'j_decompiler': {'directory': '@work\\*.jar'},
    'latexer': {'action': 'compile', 'input_text': 'hello', 'repair': False, 'use_latexmk': 'auto',
                'engine': 'pdflatex', 'latex_executable': '@bin\\pdflatex.exe', 'output_dir': '@work'},
}
# A scan runs freely while it writes, and ends only when it is silent past its own window.
SCAN_RUNS = {
    'nmapper': {'action': 'quick', 'target': '127.0.0.1', 'nmap_executable': '@bin\\nmap.exe',
                'OOB_shift_reaper': 3, 'hang_detect_idle_seconds': 1},
    'discoverer': {'tool': 'subfinder', 'target': 'example.com', 'OOB_shift_reaper': 3,
                   'hang_detect_idle_seconds': 1},
}


def _agent_test(name, settings):
    def test(self):
        self.check(name, settings)
    return test


for _name, _settings in {**AGENT_RUNS, **SCAN_RUNS}.items():
    setattr(RealAgentLimitTests, f'test_{_name}', _agent_test(_name, _settings))


if __name__ == '__main__':
    unittest.main()
