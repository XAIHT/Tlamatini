"""valid-long-run-tests: work that is still running is never stopped by a timer.

The rule under test: a program, a model, another application or a page is stopped only
when its limit has passed AND it has shown no sign of work for a while. Work that goes
on for hours is left alone. A limit that the user names is kept exactly.

Simulated days   the clock is moved by hand, so 50 hours and 7 days take seconds
Real programs    every agent that runs programs, with limits of a few seconds and a
                 program that works longer than that
Real time        the shipped limits, switched on by TLAMATINI_LONG_RUN_MINUTES
                 (6 = agents with 5 minutes, 31 = also agents with 30 minutes)

    python manage.py test agent.test_valid_long_run_tests
"""
import asyncio
import http.server
import importlib.util
import json
import logging
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

import psutil
import yaml
from django.test import SimpleTestCase

from agent import test_shared_time_limits as shared

AGENT_APP, AGENTS = shared.AGENT_APP, shared.AGENTS
REPOSITORY = AGENT_APP.parent.parent
HOUR, DAY = 3600.0, 86400.0

MODEL_BEGIN = '# >>> SHARED MODEL WAIT HELPERS'
MODEL_END = '# <<< SHARED MODEL WAIT HELPERS'
APP_BEGIN = '# >>> SHARED APPLICATION WAIT HELPERS'
APP_END = '# <<< SHARED APPLICATION WAIT HELPERS'
COPY_BEGIN = '# --- the same text as in every agent that runs programs ---'
COPY_END = '# --- end of the shared text ---'


def text_of(path):
    return path.read_text(encoding='utf-8').replace('\r\n', '\n')


def between(text, begin, end):
    """The text between two marker lines, without them; None when they are not there."""
    if begin not in text:
        return None
    inside = text.split(begin, 1)[1].split('\n', 1)[1]
    return inside.split(end, 1)[0].rsplit('\n', 1)[0].strip('\n')


def program_block(home):
    """The names of the block that every agent that runs programs carries."""
    folder = Path(home) / 'agents' / 'pools' / 'x' / 'probe_1'
    folder.mkdir(parents=True, exist_ok=True)
    names = {'os': os, 'subprocess': subprocess, 'logging': logging,
             '__file__': str(folder / 'probe.py')}
    exec(compile(shared._block(AGENTS / 'ssher' / 'ssher.py'), 'program block', 'exec'), names)
    return names


def load_agent(folder, filename, name):
    """Import one agent file and put the folder and the log back as they were."""
    path = AGENTS / folder / filename
    root, here = logging.getLogger(), os.getcwd()
    handlers, level = root.handlers[:], root.level
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(path.parent))
        os.chdir(here)
        root.handlers[:] = handlers
        root.setLevel(level)
    return module


def say(text):
    """One line for the person who watches the window."""
    sys.__stderr__.write(f'{time.strftime("%H:%M:%S")}  {text}\n')
    sys.__stderr__.flush()


class SameTextTests(SimpleTestCase):
    """The rule is written once; every other place holds exactly the same text."""

    def test_the_acpx_copy_is_the_text_of_the_agents(self):
        copy = between(text_of(AGENT_APP / 'acpx' / 'work_watch.py'), COPY_BEGIN, COPY_END)
        self.assertTrue(copy)
        block = shared._block(AGENTS / 'ssher' / 'ssher.py')
        for part in re.split(r'\n\n\n(?=class |def )', copy.strip('\n')):
            self.assertIn(part.strip('\n'), block, part.split('\n', 1)[0])

    def test_every_model_agent_carries_the_same_text(self):
        found = {}
        for path in sorted(AGENTS.glob('*/*.py')):
            text = between(text_of(path), MODEL_BEGIN, MODEL_END)
            if text is not None:
                found[path.stem] = text  # PDFer has two files
        self.assertGreaterEqual(len(found), 17, sorted(found))
        for name in ('prompter', 'summarizer', 'file_interpreter', 'pser', 'flowhypervisor',
                     'flowcreator', 'reviewer'):
            self.assertIn(name, found)
        self.assertEqual(len(set(found.values())), 1, sorted(found))

    def test_blenderer_and_unrealer_carry_the_same_text(self):
        texts = [between(text_of(AGENTS / name / f'{name}.py'), APP_BEGIN, APP_END)
                 for name in ('blenderer', 'unrealer')]
        self.assertTrue(texts[0])
        self.assertEqual(texts[0], texts[1])


# ---------------------------------------------------------------------------
# Simulated hours and days
# ---------------------------------------------------------------------------

def _steady(pid=7, born=1.0):
    return pid, born


# What a working program looks like after ``t`` seconds of work:
# {(pid, born): (processor seconds, operations, bytes)}
KINDS_OF_WORK = {
    'computes': lambda t: {_steady(): (t * 0.5, 10, 1000)},
    'computes_slowly': lambda t: {_steady(): (t * 0.02, 10, 1000)},
    'moves_data': lambda t: {_steady(): (1.0, 10, int(t * 200000))},
    'prints_a_line_a_minute': lambda t: {_steady(): (1.0, 10 + int(t // 60), 1000)},
    'starts_short_programs': lambda t: {_steady(): (1.0, 10, 1000),
                                        (100 + int(t // 40), t // 40): (0.0, 0, 0)},
    'rests_170_seconds_between_bursts': lambda t: {_steady(): (1.0, 10 + int(t // 170), 1000)},
    'a_child_does_the_work': lambda t: {_steady(): (1.0, 10, 1000), (8, 2.0): (t * 0.9, 0, 0)},
    'cannot_be_measured': lambda t: None,
    'processor_cannot_be_read': lambda t: {_steady(): (None, None, None)},
}
# The limits that are in config.json: 5 minutes, 30 minutes and 24 hours.
GENERAL_LIMITS = (300, 1800, 86400)


class _Running:
    pid = 7
    returncode = None

    @staticmethod
    def poll():
        return None


class SimulatedClockBase(SimpleTestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix='valid-long-run-'))
        self.addCleanup(shutil.rmtree, self.home, True)
        kept = {name: os.environ.pop(name) for name in ('CONFIG_PATH',) if name in os.environ}
        self.addCleanup(os.environ.update, kept)

    def watches(self):
        """The three places that decide when a program's time is over."""
        from agent import tools
        from agent.acpx import work_watch
        block = program_block(self.home)
        return {
            'agents': (block['_WorkWatch'], block['_OwnLimit']),
            'chat commands': (tools._WorkWatch, tools._OwnLimit),
            'acpx': (work_watch._WorkWatch, work_watch._OwnLimit),
        }

    @staticmethod
    def run_for(watch, seconds, measure, sleeps=()):
        """Move the clock until ``seconds`` have passed; the second it was stopped, or None.

        ``sleeps`` holds (at, how long): times when the whole computer is asleep.
        """
        clock = {'now': 5000.0, 'asleep': 0.0}
        sleeps = list(sleeps)
        watch._clock = lambda: clock['now']
        watch.started = clock['now']
        watch._measure = lambda: measure(clock['now'] - 5000.0 - clock['asleep'])
        watch._say = lambda *_args: None
        while True:
            clock['now'] += watch.wait_seconds()
            passed = clock['now'] - 5000.0
            if sleeps and passed >= sleeps[0][0]:
                _at, length = sleeps.pop(0)
                clock['now'] += length
                clock['asleep'] += length
                passed += length
            if watch.over():
                return passed
            if passed >= seconds:
                return None


class SimulatedDaysTests(SimulatedClockBase):
    def check_every_kind(self, hours, limits=GENERAL_LIMITS, kinds=None):
        for place, (watch_class, _own) in self.watches().items():
            for limit in limits:
                for kind in kinds or KINDS_OF_WORK:
                    with self.subTest(place=place, limit=limit, kind=kind, hours=hours):
                        watch = watch_class(_Running(), limit, 180)
                        stopped = self.run_for(watch, hours * HOUR, KINDS_OF_WORK[kind])
                        self.assertIsNone(stopped, f'{kind} was stopped after {stopped} s')

    def test_one_hour_of_work_is_never_stopped(self):
        self.check_every_kind(1)

    def test_five_hours_of_work_are_never_stopped(self):
        self.check_every_kind(5)

    def test_a_whole_day_and_one_hour_are_never_stopped(self):
        self.check_every_kind(25, kinds=('computes', 'moves_data', 'prints_a_line_a_minute',
                                         'rests_170_seconds_between_bursts'))

    def test_fifty_hours_of_work_are_never_stopped(self):
        self.check_every_kind(50, limits=(300, 86400),
                              kinds=('computes_slowly', 'starts_short_programs',
                                     'a_child_does_the_work', 'cannot_be_measured'))

    def test_seven_days_of_work_are_never_stopped(self):
        self.check_every_kind(7 * 24, limits=(300,), kinds=('computes', 'prints_a_line_a_minute'))

    def test_work_that_goes_silent_after_five_hours_is_stopped_after_the_quiet_time(self):
        def measure(passed):
            return KINDS_OF_WORK['computes'](min(passed, 5 * HOUR))

        for place, (watch_class, _own) in self.watches().items():
            for limit in (300, 1800):
                with self.subTest(place=place, limit=limit):
                    stopped = self.run_for(watch_class(_Running(), limit, 180), 6 * HOUR, measure)
                    self.assertIsNotNone(stopped)
                    self.assertGreaterEqual(stopped, 5 * HOUR + 180)
                    self.assertLessEqual(stopped, 5 * HOUR + 180 + 60)

    def test_a_program_that_never_works_is_stopped_at_its_limit_and_not_before(self):
        for place, (watch_class, _own) in self.watches().items():
            for limit in GENERAL_LIMITS:
                with self.subTest(place=place, limit=limit):
                    watch = watch_class(_Running(), limit, 180)
                    stopped = self.run_for(watch, 2 * DAY, lambda _t: KINDS_OF_WORK['computes'](0))
                    self.assertIsNotNone(stopped)
                    self.assertGreaterEqual(stopped, limit)
                    self.assertLessEqual(stopped, limit + 60)

    def test_work_on_another_computer_may_be_silent_for_23_hours(self):
        for place, (watch_class, _own) in self.watches().items():
            with self.subTest(place=place):
                watch = watch_class(_Running(), 86400, 86400)
                self.assertIsNone(self.run_for(watch, 23 * HOUR,
                                               lambda _t: KINDS_OF_WORK['computes'](0)))

    def test_a_sleeping_computer_is_not_a_silent_program(self):
        for place, (watch_class, _own) in self.watches().items():
            with self.subTest(place=place):
                watch = watch_class(_Running(), 300, 180)
                sleeps = [(HOUR, 8 * HOUR), (12 * HOUR, 9 * HOUR)]
                self.assertIsNone(self.run_for(watch, 30 * HOUR,
                                               KINDS_OF_WORK['rests_170_seconds_between_bursts'],
                                               sleeps))

    def test_a_limit_the_user_names_is_kept_exactly(self):
        for place, (watch_class, own) in self.watches().items():
            for limit in (60, 900, 7200):
                with self.subTest(place=place, limit=limit):
                    stopped = self.run_for(watch_class(_Running(), own(limit)), DAY,
                                           KINDS_OF_WORK['computes'])
                    self.assertIsNotNone(stopped)
                    self.assertAlmostEqual(stopped, limit, delta=1)

    def test_without_a_limit_nothing_is_ever_stopped(self):
        for place, (watch_class, _own) in self.watches().items():
            with self.subTest(place=place):
                watch = watch_class(_Running(), None)
                self.assertIsNone(self.run_for(watch, 7 * DAY,
                                               lambda _t: KINDS_OF_WORK['computes'](0)))

    def test_the_program_is_not_measured_all_the_time(self):
        watch_class, _own = self.watches()['agents']
        looks = []

        def measure(passed):
            looks.append(passed)
            return KINDS_OF_WORK['computes'](passed)

        self.assertIsNone(self.run_for(watch_class(_Running(), 300, 180), HOUR, measure))
        self.assertGreater(min(looks), 60)
        self.assertLessEqual(len(looks), HOUR / 15 + 2)


class SimulatedApplicationDaysTests(SimpleTestCase):
    """Blender or Unreal works for days before it answers."""

    def answer(self, name, limit, seconds, measure):
        module = load_agent(name, f'{name}.py', f'valid_long_run_{name}')
        clock = [1000.0]

        class Time:
            monotonic = staticmethod(lambda: clock[0])

        class Socket:
            waits = 0.0

            def settimeout(self, value):
                self.waits = value

            def setsockopt(self, *_args):
                pass

            ioctl = setsockopt

            def recv(self, _size):
                clock[0] += self.waits
                if clock[0] - 1000.0 >= seconds:
                    return b'{"status": "ok"}'
                raise socket.timeout('timed out')

        with mock.patch.object(module, 'time', Time), mock.patch.object(logging, 'info'):
            answer = module._AppAnswer(Socket(), limit)
            answer._measure = lambda: measure(clock[0] - 1000.0)
            try:
                return answer.receive(4096), clock[0] - 1000.0
            except socket.timeout as error:
                return str(error), clock[0] - 1000.0

    def test_an_application_that_works_for_fifty_hours_still_answers(self):
        for name in ('blenderer', 'unrealer'):
            with self.subTest(name=name):
                reply, _passed = self.answer(name, 120.0, 50 * HOUR, lambda t: (t * 0.5, 1000))
                self.assertEqual(reply, b'{"status": "ok"}')

    def test_an_application_that_does_nothing_is_given_up(self):
        for name in ('blenderer', 'unrealer'):
            with self.subTest(name=name):
                reply, passed = self.answer(name, 120.0, 50 * HOUR, lambda t: (1.0, 1000))
                self.assertIn('no reply and no work', str(reply))
                self.assertLessEqual(passed, 120 + 60)


# ---------------------------------------------------------------------------
# Real agents, with a program that works longer than its limit
# ---------------------------------------------------------------------------

# Stands in for docker, git, pio and the others. The first long run of a test works for
# WORK_SECONDS in the way WORK_KIND says; short calls such as "--version" answer at once.
WORKER = r'''
using System; using System.IO; using System.Threading; using System.Diagnostics;
class Worker {
  static string dir, id;
  static void Mark(string end, string text) { File.WriteAllText(Path.Combine(dir, id + end), text); }
  static int Main(string[] a) {
    string all = " " + string.Join(" ", a).ToLower() + " ";
    if (all.Contains("version") || all.Contains(" -v ")) {
      Console.WriteLine("Fake nmap PlatformIO Core, version 6.2.0 Version: 1.6.0"); return 0; }
    dir = Environment.GetEnvironmentVariable("FAKE_PIDS");
    id = Process.GetCurrentProcess().Id.ToString();
    string kind = Environment.GetEnvironmentVariable("WORK_KIND") ?? "print";
    double seconds = double.Parse(Environment.GetEnvironmentVariable("WORK_SECONDS") ?? "15",
      System.Globalization.CultureInfo.InvariantCulture);
    bool child = Environment.GetEnvironmentVariable("WORK_CHILD") == "1";
    if (!child) {
      try { new FileStream(Path.Combine(dir, "long.run"), FileMode.CreateNew).Close(); }
      catch (IOException) { seconds = Math.Min(seconds, 1); }
    }
    Mark(".pid", "");
    Stopwatch watch = Stopwatch.StartNew();
    if (kind == "child") {
      ProcessStartInfo start = new ProcessStartInfo(Process.GetCurrentProcess().MainModule.FileName, "go");
      start.UseShellExecute = false;
      start.EnvironmentVariables["WORK_CHILD"] = "1";
      start.EnvironmentVariables["WORK_KIND"] = "busy";
      start.EnvironmentVariables["WORK_SECONDS"] = seconds.ToString(System.Globalization.CultureInfo.InvariantCulture);
      Process worker = Process.Start(start);
      while (!worker.WaitForExit(500)) Mark(".last", watch.Elapsed.TotalSeconds.ToString("0"));
    } else {
      byte[] piece = new byte[1 << 20];
      double said = 0, sum = 0;
      while (watch.Elapsed.TotalSeconds < seconds) {
        if (kind == "print") { Console.WriteLine("working, second " + (int)watch.Elapsed.TotalSeconds);
          Console.Out.Flush(); Thread.Sleep(500); }
        else if (kind == "burst") { Console.WriteLine("one more step"); Console.Out.Flush(); Thread.Sleep(2000); }
        else if (kind == "copy") { File.WriteAllBytes(Path.Combine(dir, id + ".copy"), piece); Thread.Sleep(50); }
        else if (kind == "silent") { Thread.Sleep(250); }
        else { for (int i = 1; i < 200000; i++) sum += Math.Sqrt(i); }
        if (watch.Elapsed.TotalSeconds - said > 0.5) { said = watch.Elapsed.TotalSeconds; Mark(".last", said.ToString("0")); }
      }
    }
    Mark(".last", watch.Elapsed.TotalSeconds.ToString("0"));
    Mark(".done", "");
    Console.WriteLine("ALL THE WORK IS DONE");
    return 0;
  }
}
'''
WORKER_NAMES = ('docker kubectl ssh scp git ruff 7z arduino-cli pio esphome nmap subfinder '
                'pdflatex').split()
AGENT_HELPERS = ('tlamatini_hardware.py', 'firmware_boards.json', 'model_settings.py',
                 'visual_errors.py')
SHORT_LIMITS = {'command_timeout_seconds': 6, 'quick_task_timeout_seconds': 4,
                'long_task_timeout_seconds': 6, 'chat_agent_run_wait_hang_seconds': 4}


class Workshop:
    """A folder with the pretend programs, where real agents run side by side."""

    def __init__(self):
        self.home = Path(tempfile.mkdtemp(prefix='valid-long-run-'))
        self.bins = self.home / 'bin'
        self.bins.mkdir()
        source = self.home / 'worker.cs'
        source.write_text(WORKER, encoding='utf-8')
        self.worker = self.bins / 'worker.exe'
        subprocess.run([str(shared.CSC), '/nologo', f'/out:{self.worker}', str(source)],
                       check=True, capture_output=True)
        for name in WORKER_NAMES:
            shutil.copy2(self.worker, self.bins / f'{name}.exe')
        self.lock, self.count = threading.Lock(), 0

    def close(self):
        """Stop what is left of the pretend programs, and only those."""
        for process in psutil.process_iter(['exe']):
            exe = process.info['exe']
            if exe and Path(exe).parent == self.bins:
                try:
                    process.kill()
                except psutil.Error:
                    pass
        time.sleep(0.3)
        shutil.rmtree(self.home, ignore_errors=True)

    def settings(self, agent):
        known = {**shared.AGENT_RUNS, **shared.SCAN_RUNS,
                 'executer': {'script': '@worker'},
                 'pythonxer': {'script': 'import subprocess\nsubprocess.run([r"@worker", "go"])\n'}}
        settings = dict(known.get(agent, {}))
        if agent in shared.SCAN_RUNS:
            settings.update(OOB_shift_reaper=5, hang_detect_idle_seconds=4)
        return settings

    def run(self, agent, limits=None, kind='print', seconds=13, own=None, env=None, real=150):
        """Run one real agent and say how long its program really worked."""
        with self.lock:
            self.count += 1
            root = self.home / f'{self.count:02d}_{agent}'
        folder = root / 'agents' / 'pools' / 'session' / f'{agent}_1'
        shutil.copytree(AGENTS / agent, folder,
                        ignore=shutil.ignore_patterns('__pycache__', '*.log', 'agent.pid'))
        for helper in AGENT_HELPERS:
            if (AGENTS / helper).is_file():
                shutil.copy2(AGENTS / helper, folder / helper)
        (root / 'config.json').write_text(json.dumps(SHORT_LIMITS if limits is None else limits),
                                          encoding='utf-8')
        (root / 'jd-cli').mkdir()
        (root / 'jd-cli' / 'jd-cli.bat').write_text(f'@"{self.worker}" go\r\n', encoding='ascii')

        class Box:
            home, count, workspace = root, 0, shared.RealAgentLimitTests.workspace

        work = str(Box().workspace())

        def fill(value):
            if isinstance(value, str):
                return (value.replace('@worker', str(self.worker)).replace('@work', work)
                        .replace('@bin', str(self.bins)))
            return value

        config_path = folder / 'config.yaml'
        config = yaml.safe_load(config_path.read_text(encoding='utf-8')) or {}
        config.update({key: fill(value) for key, value in self.settings(agent).items()})
        config.update(own or {})
        config_path.write_text(yaml.safe_dump(config, allow_unicode=True), encoding='utf-8')
        pids = root / 'pids'
        pids.mkdir()
        settings = {**os.environ, 'FAKE_PIDS': str(pids), 'PYTHONUTF8': '1', 'WORK_KIND': kind,
                    'WORK_SECONDS': str(seconds), **(env or {}),
                    'PATH': f'{self.bins}{os.pathsep}{os.environ["PATH"]}'}
        for name in ('CONFIG_PATH', 'TLAMATINI_COMMAND_TIMEOUT', 'AGENT_REANIMATED'):
            settings.pop(name, None)
        began = time.monotonic()
        try:
            code = subprocess.run([sys.executable, f'{agent}.py'], cwd=folder, env=settings,
                                  timeout=real, stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
        except subprocess.TimeoutExpired:
            code = 'the agent did not end'
        log = ''.join(file.read_text(encoding='utf-8', errors='replace')
                      for file in folder.glob('*.log'))
        worked = [int(file.read_text() or 0) for file in pids.glob('*.last')]
        return {'code': code, 'log': log, 'took': time.monotonic() - began,
                'started': len(list(pids.glob('*.pid'))), 'finished': len(list(pids.glob('*.done'))),
                'worked': max(worked, default=0), 'limits': limits, 'seconds': seconds}


def workers_for_this_computer():
    return min(6, max(2, (os.cpu_count() or 4) // 2))


def run_side_by_side(jobs, workers=None):
    """``{name: function}`` -> ``{name: result or exception}``, with a line every 15 s."""
    with ThreadPoolExecutor(workers or workers_for_this_computer()) as pool:
        futures = {name: pool.submit(job) for name, job in jobs.items()}
        said = began = time.monotonic()
        while True:
            left = [name for name, future in futures.items() if not future.done()]
            if not left:
                break
            time.sleep(0.25)
            if time.monotonic() - said >= 15:
                said = time.monotonic()
                say(f'{said - began:.0f}s: {len(jobs) - len(left)} of {len(jobs)} finished; '
                    f'working: {", ".join(left[:4])}')
    return {name: future.exception() or future.result() for name, future in futures.items()}


class AgentRunBase(SimpleTestCase):
    """Runs every case of the class side by side once; each test reads its own result."""
    cases = {}

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not shared.CSC.is_file():
            raise unittest.SkipTest('the C# compiler of Windows is not here')
        cls.workshop = Workshop()
        cls.addClassCleanup(cls.workshop.close)
        cls.results = run_side_by_side({
            name: (lambda case=case: cls.workshop.run(**case)) for name, case in cls.cases.items()})

    def result(self, name):
        result = self.results[name]
        if isinstance(result, BaseException):
            raise result
        return result

    def assert_all_the_work_was_done(self, name):
        result = self.result(name)
        log = result['log'][-3000:]
        self.assertGreater(result['started'], 0, f'{name} started no program\n{log}')
        self.assertEqual(result['finished'], result['started'],
                         f'{name} was cut after {result["worked"]} s\n{log}')
        self.assertGreaterEqual(result['worked'], result['seconds'] - 1, log)
        self.assertNotIn('timed out', result['log'].lower(), name)


PROGRAM_AGENTS = (*shared.AGENT_RUNS, *shared.SCAN_RUNS, 'executer', 'pythonxer')


class WorkingAgentTests(AgentRunBase):
    """Each program works 13 s with limits of 4 and 6 s: everything must be finished."""
    cases = {
        **{agent: {'agent': agent} for agent in PROGRAM_AGENTS},
        'gitter_computes_without_text': {'agent': 'gitter', 'kind': 'busy'},
        'dockerer_copies_without_text': {'agent': 'dockerer', 'kind': 'copy'},
        'kuberneter_child_does_the_work': {'agent': 'kuberneter', 'kind': 'child'},
        'scper_copies_without_text': {'agent': 'scper', 'kind': 'copy'},
        'analyzer_computes_without_text': {'agent': 'analyzer', 'kind': 'busy'},
        'latexer_child_does_the_work': {'agent': 'latexer', 'kind': 'child'},
        'executer_computes_without_text': {'agent': 'executer', 'kind': 'busy'},
        'executer_child_does_the_work': {'agent': 'executer', 'kind': 'child'},
        'executer_works_in_bursts': {'agent': 'executer', 'kind': 'burst'},
        'pythonxer_copies_without_text': {'agent': 'pythonxer', 'kind': 'copy'},
    }


ELSEWHERE_LIMITS = {'command_timeout_seconds': 60, 'quick_task_timeout_seconds': 2,
                    'long_task_timeout_seconds': 2, 'chat_agent_run_wait_hang_seconds': 2}


class WorkElsewhereTests(AgentRunBase):
    """SSHer, Dockerer and Kuberneter wait for other machines, so silence is normal."""
    cases = {agent: {'agent': agent, 'kind': 'silent', 'seconds': 10,
                     'limits': ELSEWHERE_LIMITS}
             for agent in ('ssher', 'dockerer', 'kuberneter')}


class OwnLimitTests(AgentRunBase):
    """A limit that is set on the agent stops its program exactly then, also while it works."""
    cases = {
        'executer': {'agent': 'executer', 'seconds': 40, 'own': {'command_timeout_seconds': 5}},
        'pythonxer': {'agent': 'pythonxer', 'seconds': 40, 'own': {'command_timeout_seconds': 5}},
    }

    def assert_all_the_work_was_done(self, name):
        result = self.result(name)
        log = result['log'][-3000:]
        self.assertGreater(result['started'], 0, log)
        self.assertEqual(result['finished'], 0, log)
        self.assertIn('timed out (5s limit)', result['log'])
        self.assertLess(result['took'], 30, log)


def _case_test(name):
    def test(self):
        self.assert_all_the_work_was_done(name)
    return test


for _class in (WorkingAgentTests, WorkElsewhereTests, OwnLimitTests):
    for _name in _class.cases:
        setattr(_class, f'test_{_name}', _case_test(_name))


# ---------------------------------------------------------------------------
# Commands that the chat runs directly
# ---------------------------------------------------------------------------

class DirectCommandTests(SimpleTestCase):
    def setUp(self):
        from agent import tools
        self.tools = tools
        self.notes = []
        for patch in (mock.patch.object(tools, '_show_run_wait', self.notes.append),
                      mock.patch.object(tools, '_googler_search_cancelled', lambda: False)):
            patch.start()
            self.addCleanup(patch.stop)

    def run_python(self, code, timeout=3, **options):
        began = time.monotonic()
        answer = self.tools._run_command_bounded([sys.executable, '-c', code], shell=False,
                                                 timeout=timeout, **options)
        return answer, time.monotonic() - began

    def test_a_command_that_prints_is_not_stopped(self):
        (code, out, _err, stopped), took = self.run_python(
            'import time\nfor i in range(20): print("step", i, flush=True); time.sleep(0.5)')
        self.assertEqual((code, stopped), (0, False))
        self.assertIn('step 19', out)
        self.assertGreater(took, 9)

    def test_a_command_that_computes_in_silence_is_not_stopped(self):
        (code, out, _err, stopped), took = self.run_python(
            'import time\nend = time.time() + 10\n'
            'while time.time() < end: sum(range(20000))\nprint("computed")')
        self.assertEqual((code, stopped), (0, False))
        self.assertIn('computed', out)
        self.assertGreater(took, 9)

    def test_a_command_whose_child_does_the_work_is_not_stopped(self):
        work = 'import time; end = time.time() + 9\nwhile time.time() < end: sum(range(20000))'
        (code, out, _err, stopped), _took = self.run_python(
            f'import subprocess, sys\nsubprocess.run([sys.executable, "-c", {work!r}])\nprint("all")')
        self.assertEqual((code, stopped), (0, False))
        self.assertIn('all', out)

    def test_a_command_that_does_nothing_is_stopped(self):
        (_code, _out, _err, stopped), took = self.run_python('import time; time.sleep(60)')
        self.assertIs(stopped, True)
        self.assertLess(took, 20)

    def test_a_silent_command_on_another_computer_is_not_stopped(self):
        command = f'"{sys.executable}" -c "import time; time.sleep(8); print(\'back\')" ssh host'
        code, out, _err, stopped = self.tools._run_command_bounded(command, shell=True, timeout=2)
        self.assertEqual((code, stopped), (0, False))
        self.assertIn('back', out)

    def test_cancel_stops_a_working_command_at_once(self):
        began = time.monotonic()
        with mock.patch.object(self.tools, '_googler_search_cancelled',
                               lambda: time.monotonic() - began > 2):
            (_code, _out, _err, stopped), took = self.run_python(
                'while True: sum(range(20000))', timeout=600)
        self.assertEqual(stopped, 'cancelled')
        self.assertLess(took, 8)

    def test_the_chat_says_that_the_command_is_still_working(self):
        with mock.patch.object(self.tools, '_RUN_WAIT_NOTE_SECONDS', 1):
            (code, _out, _err, stopped), _took = self.run_python(
                'import time\nfor i in range(10): print(i, flush=True); time.sleep(0.5)')
        self.assertEqual((code, stopped), (0, False))
        self.assertTrue(any('still working' in note for note in self.notes), self.notes)
        self.assertEqual(self.notes[-1], '')

    def test_a_program_that_the_command_left_open_stays_open(self):
        marker = Path(tempfile.mkdtemp(prefix='valid-long-run-')) / 'left.txt'
        self.addCleanup(shutil.rmtree, marker.parent, True)
        work = (f'import time, pathlib; time.sleep(11); '
                f'pathlib.Path({str(marker)!r}).write_text("finished")')
        (_code, _out, _err, stopped), took = self.run_python(
            f'import subprocess, sys\nsubprocess.Popen([sys.executable, "-c", {work!r}])')
        self.assertEqual(stopped, 'left_open')
        self.assertLess(took, 11)
        until = time.monotonic() + 15
        while not marker.exists() and time.monotonic() < until:
            time.sleep(0.25)
        self.assertTrue(marker.exists(), 'the program that was left open was stopped')


# ---------------------------------------------------------------------------
# Models that need a long time for their answer
# ---------------------------------------------------------------------------

LAST_WORDS = 'EVERY WORD ARRIVED'


class PretendOllama(http.server.BaseHTTPRequestHandler):
    """A model server. The first part of the address says how it behaves."""
    protocol_version = 'HTTP/1.0'

    def log_message(self, *_args):
        pass

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"models": [], "status": "ok"}')

    def line(self, **parts):
        self.wfile.write(json.dumps({'done': False, **parts}).encode() + b'\n')
        self.wfile.flush()

    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length') or 0))
        kind, _, seconds = self.path.strip('/').split('/')[0].partition('-')
        seconds = float(seconds or 8)
        try:
            if kind == 'refused':
                self.send_error(404)
                return
            if kind == 'late':
                time.sleep(seconds)
            self.send_response(200)
            self.end_headers()
            self.wfile.flush()
            if kind == 'whole':
                self.wfile.write(json.dumps({'response': LAST_WORDS}).encode())
                return
            if kind == 'broken':
                self.line(error='out of memory')
                return
            if kind == 'cut':
                self.line(response='only the beginning')
                return
            if kind == 'silent':
                time.sleep(seconds)
                return
            if kind in ('pieces', 'thinking'):
                until = time.monotonic() + seconds
                while time.monotonic() < until:
                    if kind == 'pieces':
                        self.line(response='word ', message={'content': 'word '})
                    else:
                        self.line(response='', thinking='hm', message={'content': '', 'thinking': 'hm'})
                    time.sleep(0.5)
            self.line(response=LAST_WORDS, message={'content': LAST_WORDS})
            self.line(response='', message={'content': ''}, done=True)
        except OSError:
            pass


class LocalServer:
    def __init__(self, handler):
        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
        self.server.daemon_threads = True
        self.address = f'http://127.0.0.1:{self.server.server_port}'
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class SlowModelTests(SimpleTestCase):
    """The text that the 17 model agents share, against a pretend slow Ollama."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ollama = LocalServer(PretendOllama)
        cls.addClassCleanup(cls.ollama.close)
        cls.text = between(text_of(AGENTS / 'prompter' / 'prompter.py'), MODEL_BEGIN, MODEL_END)

    def ask(self, kind, quiet=2, far=3, own=None, address=None, ollama=None):
        """``ollama`` answers for the Ollama program of this computer, which may be idle."""
        home = Path(tempfile.mkdtemp(prefix='valid-long-run-'))
        self.addCleanup(shutil.rmtree, home, True)
        (home / 'config.json').write_text(json.dumps(
            {'long_task_timeout_seconds': quiet, 'command_timeout_seconds': far}), encoding='utf-8')
        names = {'os': os, 'logging': logging, '__file__': str(home / 'agent.py')}
        request = urllib.request.Request(f'{address or self.ollama.address}/{kind}/api/generate',
                                         data=b'{}', headers={'Content-Type': 'application/json'})
        began = time.monotonic()
        with mock.patch.dict(os.environ, {'CONFIG_PATH': str(home / 'config.json')}):
            exec(compile(self.text, 'model block', 'exec'), names)
            if ollama:
                names['_ModelAnswer']._ollama = ollama
            try:
                return names['_model_text'](request, own), time.monotonic() - began
            except Exception as error:
                return error, time.monotonic() - began

    def test_an_answer_that_arrives_slowly_is_read_to_the_end(self):
        answer, took = self.ask('pieces-9')
        self.assertIn(LAST_WORDS, str(answer))
        self.assertGreater(took, 8)

    def test_a_model_that_thinks_for_a_long_time_is_waited_for(self):
        answer, took = self.ask('thinking-9')
        self.assertEqual(str(answer).strip(), LAST_WORDS)
        self.assertGreater(took, 8)

    def test_a_model_that_reads_a_long_request_first_is_waited_for(self):
        for place, ollama in (
                ('this computer, and it works', lambda _self: {1: (time.monotonic(), 0)}),
                ('another computer', lambda _self: None)):
            with self.subTest(place=place):
                answer, took = self.ask('late-7', quiet=1, far=30, ollama=ollama)
                self.assertEqual(str(answer).strip(), LAST_WORDS)
                self.assertGreater(took, 6)

    def test_an_idle_ollama_that_sends_nothing_is_given_up(self):
        answer, took = self.ask('silent-60', quiet=1, far=30, ollama=lambda _self: {1: (5.0, 0)})
        self.assertIsInstance(answer, TimeoutError)
        self.assertLess(took, 10)

    def test_a_sleeping_computer_is_not_a_silent_model(self):
        names = {'os': os, 'logging': logging, '__file__': __file__}
        exec(compile(self.text, 'model block', 'exec'), names)
        clock = {'now': 0.0}
        answer = object.__new__(names['_ModelAnswer'])
        answer._ollama, answer._clock = (lambda: {1: (5.0, 0)}), (lambda: clock['now'])
        answer._seen, answer._quiet, answer._unseen, answer._step = {1: (5.0, 0)}, 1800.0, 86400.0, 15.0
        answer._looked = answer.silence = answer.passed = answer._noted = 0.0
        answer.received = 0
        for _night in range(100):
            clock['now'] += 15
            answer._look()
            clock['now'] += 8 * HOUR
            answer._look()
        self.assertEqual(answer.silence, 1500)

    def test_a_model_that_sends_nothing_is_given_up(self):
        answer, took = self.ask('silent-60')
        self.assertIsInstance(answer, TimeoutError)
        self.assertIn('sent nothing and did no work', str(answer))
        self.assertLess(took, 15)

    def test_a_limit_the_user_names_counts_the_silence(self):
        answer, took = self.ask('silent-60', quiet=60, far=60, own=2)
        self.assertIsInstance(answer, TimeoutError)
        self.assertLess(took, 10)
        answer, _took = self.ask('pieces-6', quiet=60, far=60, own=2)
        self.assertIn(LAST_WORDS, str(answer))

    def test_an_answer_in_one_piece_still_works(self):
        self.assertEqual(self.ask('whole')[0], LAST_WORDS)

    def test_problems_keep_their_name(self):
        for kind, words in (('broken', 'out of memory'), ('cut', 'ended too soon'),
                            ('refused', '404')):
            with self.subTest(kind=kind):
                answer, _took = self.ask(kind)
                self.assertIsInstance(answer, Exception)
                self.assertIn(words, str(answer))
        with socket.socket() as free:
            free.bind(('127.0.0.1', 0))
            port = free.getsockname()[1]
        self.assertIsInstance(self.ask('pieces', address=f'http://127.0.0.1:{port}')[0],
                              urllib.error.URLError)


class ModelAgentTests(SimpleTestCase):
    """Real model agents with limits of 2 and 3 s and an answer that needs 9 s."""
    LIMITS = {'long_task_timeout_seconds': 2, 'quick_task_timeout_seconds': 2,
              'command_timeout_seconds': 3, 'chat_agent_run_wait_hang_seconds': 2}
    OWN = {
        'prompter': {'prompt': 'say something'},
        'summarizer': {'input_text': 'a long text'},
        'file_interpreter': {'path_filenames': '@file', 'reading_type': 'summarized'},
        'reviewer': {'repo_path': '@folder', 'diff_ref': 'HEAD'},
    }

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not shared.CSC.is_file():
            raise unittest.SkipTest('the C# compiler of Windows is not here')
        cls.ollama = LocalServer(PretendOllama)
        cls.addClassCleanup(cls.ollama.close)
        cls.workshop = Workshop()
        cls.addClassCleanup(cls.workshop.close)
        folder = cls.workshop.home / 'repository'
        (folder / '.git').mkdir(parents=True)
        (folder / 'a.txt').write_text('a small text\n', encoding='utf-8')

        def job(agent, own, kind):
            own = {key: value.replace('@file', str(folder / 'a.txt')).replace('@folder', str(folder))
                   for key, value in own.items()}
            own['llm'] = {'host': f'{cls.ollama.address}/{kind}', 'model': 'pretend'}
            return lambda: cls.workshop.run(agent, limits=cls.LIMITS, seconds=1, own=own)

        cls.results = run_side_by_side({
            f'{agent} {kind}': job(agent, own, kind)
            for agent, own in cls.OWN.items() for kind in ('pieces-9', 'thinking-9')})

    def check(self, agent):
        for kind in ('pieces-9', 'thinking-9'):
            with self.subTest(kind=kind):
                result = self.results[f'{agent} {kind}']
                if isinstance(result, BaseException):
                    raise result
                self.assertIn(LAST_WORDS, result['log'], result['log'][-3000:])
                self.assertGreater(result['took'], 8)

    def test_prompter(self):
        self.check('prompter')

    def test_summarizer(self):
        self.check('summarizer')

    def test_file_interpreter(self):
        self.check('file_interpreter')

    def test_reviewer(self):
        self.check('reviewer')


# ---------------------------------------------------------------------------
# Other applications: Blender, Unreal, Kali
# ---------------------------------------------------------------------------

# A separate program, because its own processor time is what shows that it works.
PRETEND_APPLICATION = r'''
import socket, sys, time
kind, seconds, end = sys.argv[1], float(sys.argv[2]), sys.argv[3].encode().decode("unicode_escape")
server = socket.create_server(("127.0.0.1", 0))
print(server.getsockname()[1], flush=True)
while True:
    client, _ = server.accept()
    try:
        if not client.recv(65536):
            continue
        until = time.time() + seconds
        while time.time() < until:
            if kind == "busy":
                sum(range(50000))
            else:
                time.sleep(0.2)
        client.sendall(('{"status": "ok", "result": {"work": "all"}, "message": "", "stdout": ""}' + end).encode())
    except OSError:
        pass
    finally:
        client.close()
'''


class SlowApplicationTests(SimpleTestCase):
    def application(self, kind, seconds, end):
        process = subprocess.Popen([sys.executable, '-c', PRETEND_APPLICATION, kind, str(seconds), end],
                                   stdout=subprocess.PIPE, text=True)
        self.addCleanup(process.stdout.close)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        return int(process.stdout.readline())

    def test_blender_may_work_longer_than_its_limit(self):
        module = load_agent('blenderer', 'blenderer.py', 'valid_long_run_blender')
        port = self.application('busy', 9, r'\0')
        began = time.monotonic()
        answer = module.BlenderConnection('127.0.0.1', port, 5, read_timeout=3).send('work()', False)
        self.assertEqual(answer.get('status'), 'ok', answer)
        self.assertGreater(time.monotonic() - began, 8)

    def test_a_blender_that_does_nothing_is_given_up(self):
        module = load_agent('blenderer', 'blenderer.py', 'valid_long_run_blender')
        port = self.application('silent', 60, r'\0')
        began = time.monotonic()
        answer = module.BlenderConnection('127.0.0.1', port, 5, read_timeout=3).send('work()', False)
        self.assertNotEqual(answer.get('status'), 'ok', answer)
        self.assertLess(time.monotonic() - began, 20)

    def test_unreal_may_work_longer_than_its_limit(self):
        module = load_agent('unrealer', 'unrealer.py', 'valid_long_run_unreal')
        connection = module.UnrealConnection('127.0.0.1', self.application('busy', 9, ''), 5,
                                             read_timeout=3)
        connection.slow_command = True
        began = time.monotonic()
        answer = connection.send_command('build_lighting', {})
        self.assertEqual(answer.get('status'), 'ok', answer)
        self.assertGreater(time.monotonic() - began, 8)

    def test_kali_tools_get_a_whole_day(self):
        module = load_agent('kalier', 'kalier.py', 'valid_long_run_kali')
        waits = []

        def urlopen(_request, timeout=None, **_options):
            waits.append(timeout)
            raise urllib.error.URLError('only the limit is checked here')

        with mock.patch('urllib.request.urlopen', urlopen):
            module.call_kali_api('nmap', {'server_url': 'http://127.0.0.1:1', 'target': '127.0.0.1'})
        self.assertTrue(waits)
        self.assertGreaterEqual(min(waits), DAY)


# ---------------------------------------------------------------------------
# Coding assistants (ACPX) and the chat model
# ---------------------------------------------------------------------------

PRINTS = 'import time\nfor i in range({n}): print("part", i, flush=True); time.sleep(0.5)\n'
COMPUTES = 'import time\nend = time.time() + {n}\nwhile time.time() < end: sum(range(20000))\nprint("computed")\n'
SLEEPS = 'import time; time.sleep({n})'


def start_python(code):
    return subprocess.Popen([sys.executable, '-c', code], stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                            encoding='utf-8', errors='replace')


class CodingAssistantTests(SimpleTestCase):
    def wait(self, code, limit=3, quiet=3, cancelled=None):
        from agent.acpx import work_watch
        process = start_python(code)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        began = time.monotonic()
        out, _err, how = work_watch.wait_for(process, limit, quiet, cancelled)
        return out, how, time.monotonic() - began

    def test_an_assistant_that_works_is_waited_for(self):
        for code, words in ((PRINTS.format(n=20), 'part 19'), (COMPUTES.format(n=10), 'computed')):
            with self.subTest(words=words):
                out, how, took = self.wait(code)
                self.assertEqual(how, 'ended')
                self.assertIn(words, out)
                self.assertGreater(took, 9)

    def test_an_assistant_that_does_nothing_is_given_up(self):
        _out, how, took = self.wait(SLEEPS.format(n=60))
        self.assertEqual(how, 'silent')
        self.assertLess(took, 20)

    def test_cancel_stops_an_assistant_at_once(self):
        began = time.monotonic()
        _out, how, took = self.wait(COMPUTES.format(n=60), limit=600, quiet=600,
                                    cancelled=lambda: time.monotonic() - began > 2)
        self.assertEqual(how, 'cancelled')
        self.assertLess(took, 10)

    def test_its_model_may_be_silent_for_half_an_hour(self):
        from agent.acpx import work_watch
        self.assertEqual(work_watch.silence_allowed({}), 1800)
        self.assertEqual(work_watch.silence_allowed({'long_task_timeout_seconds': 7200}), 7200)

    def test_a_session_of_the_chat_works_past_its_limit(self):
        from agent.acpx import tests as acpx_tests
        from agent.acpx.agent_registry import AcpAgentSpec
        from agent.acpx.runtime import AcpSession
        from agent.acpx.session_store import AcpSessionRecord, now_epoch
        home = Path(tempfile.mkdtemp(prefix='valid-long-run-'))
        self.addCleanup(shutil.rmtree, home, True)
        runtime = acpx_tests._make_runtime(home)
        spec = AcpAgentSpec(agent_id='slow', command=sys.executable,
                            args=['-c', PRINTS.format(n=18) + 'print("the whole answer is here")'],
                            description='slow', transport='oneshot-prompt', prompt_arg_flag='-p',
                            prompt_subcommand_args=[], default_idle_seconds=10.0,
                            default_startup_grace_seconds=2.0, default_timeout_seconds=3.0)
        record = AcpSessionRecord(session_id='slow-1', name='slow-1', agent_id='slow', cwd=str(home),
                                  state_path=str(home / 'slow-1.json'),
                                  transcript_path=str(home / 'slow-1.transcript.ndjson'), pid=None,
                                  created_at=now_epoch(), last_active_at=now_epoch())
        runtime.session_store.save(record)
        runtime._sessions['slow-1'] = AcpSession(runtime=runtime, spec=spec, cwd=home,
                                                 mode='session', record=record)
        events = runtime.send('slow-1', 'work', timeout_seconds=3)
        self.assertEqual(events[-1].get('_synthetic'), 'child_exited', events[-1])
        self.assertIn('the whole answer is here', json.dumps(events))

    def test_the_connector_for_other_programs_waits_too(self):
        path = REPOSITORY / 'tlamatini_acpx.py'
        spec = importlib.util.spec_from_file_location('valid_long_run_acpx', path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        self.addCleanup(sys.modules.pop, spec.name, None)
        spec.loader.exec_module(module)
        self.assertIsNotNone(module._WORK_WATCH)
        process = start_python(PRINTS.format(n=18))
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        out, _err = module._wait_for_child(process, 3)
        self.assertIn('part 17', out)


class ChatModelStepTests(SimpleTestCase):
    """One step of the chat's own model, with a limit of 2 s."""

    def step(self, work, **options):
        from agent import self_healing
        options.setdefault('cancelled', lambda: False)
        began = time.monotonic()
        how, answer = self_healing._run_with_watchdog(work, 2.0, 0.1, **options)
        return how, answer, time.monotonic() - began

    def test_a_step_whose_answer_keeps_arriving_is_not_given_up(self):
        from agent import self_healing

        def work():
            for _part in range(16):
                time.sleep(0.5)
                self_healing.note_answer_part()
            return 'whole answer'

        how, answer, took = self.step(work)
        self.assertEqual((how, answer), ('ok', 'whole answer'))
        self.assertGreater(took, 7)

    def test_a_model_of_this_computer_that_works_is_not_given_up(self):
        how, answer, _took = self.step(lambda: time.sleep(7) or 'read it all', at_work=lambda: True)
        self.assertEqual((how, answer), ('ok', 'read it all'))

    def test_a_step_that_does_nothing_is_given_up(self):
        how, _answer, took = self.step(lambda: time.sleep(15), at_work=lambda: False)
        self.assertEqual(how, 'timeout')
        self.assertLess(took, 6)

    def test_cancel_ends_a_step_at_once(self):
        began = time.monotonic()
        how, _answer, took = self.step(lambda: time.sleep(15), at_work=lambda: True,
                                       cancelled=lambda: time.monotonic() - began > 1)
        self.assertEqual(how, 'cancelled')
        self.assertLess(took, 4)

    def test_a_model_of_this_computer_may_read_for_a_whole_day(self):
        from agent.rag import factory
        local = {'ollama_base_url': 'http://127.0.0.1:11434', 'chained-model': 'qwen2.5:latest'}
        self.assertGreaterEqual(factory._llm_client_timeout(local), DAY)
        self.assertLess(factory._llm_client_timeout({**local, 'chained-model': 'glm-5.3:cloud'}), DAY)


# ---------------------------------------------------------------------------
# Pages, web services, downloads, PowerPoint, Telegram, the STM32 helper, the speed test
# ---------------------------------------------------------------------------

class SlowPage(http.server.BaseHTTPRequestHandler):
    """/slow-20 sends 1 KB every half second for 20 s, /stuck stops, /late answers after 5 s."""
    protocol_version = 'HTTP/1.0'

    def log_message(self, *_args):
        pass

    def do_GET(self):
        try:
            if self.path == '/late':
                time.sleep(5)
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(b'<html><body><p>first words</p>')
            self.wfile.flush()
            if self.path == '/stuck':
                time.sleep(30)
            elif self.path.startswith('/slow'):
                for _part in range(int(2 * float(self.path.partition('-')[2] or 9))):
                    time.sleep(0.5)
                    self.wfile.write(b'<p>' + b'more words ' * 80 + b'</p>')
                    self.wfile.flush()
            self.wfile.write(b'<p>last words</p></body></html>')
        except OSError:
            pass


class SlowPageTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pages = LocalServer(SlowPage)
        cls.addClassCleanup(cls.pages.close)

    def test_a_page_that_keeps_arriving_is_read_to_the_end(self):
        from agent import test_crawler_resilience as crawler
        began = time.monotonic()
        text, _headers, status = crawler.C.fetch_page_raw(f'{self.pages.address}/slow', page_timeout=3)
        self.assertIn('last words', text)
        self.assertEqual(int(status), 200)
        self.assertGreater(time.monotonic() - began, 8)

    def test_a_page_that_stops_arriving_is_given_up(self):
        from agent import test_crawler_resilience as crawler
        began = time.monotonic()
        with self.assertRaises(crawler.C.FetchError) as caught:
            crawler.C.fetch_page_raw(f'{self.pages.address}/stuck', page_timeout=3)
        self.assertTrue(caught.exception.timed_out)
        self.assertLess(time.monotonic() - began, 15)

    def test_a_web_service_may_need_a_long_time_to_answer(self):
        module = load_agent('apirer', 'apirer.py', 'valid_long_run_apirer')
        self.assertGreaterEqual(module.SILENT_SECONDS, DAY)
        opener = module._patient_opener(connect_seconds=1.0, silent_seconds=30.0)
        with opener.open(urllib.request.Request(f'{self.pages.address}/late')) as answer:
            self.assertIn(b'last words', answer.read())


class OtherLongWorkTests(SimpleTestCase):
    def test_a_download_that_moves_forward_is_not_stopped(self):
        module = load_agent('video_analyzer', 'video_fetch.py', 'valid_long_run_video')
        for code, ends in ((PRINTS.format(n=20), True), (SLEEPS.format(n=60), False)):
            with self.subTest(ends=ends):
                returncode, lines = module._run([sys.executable, '-c', code], dict(os.environ), 3,
                                                logging.getLogger('valid-long-run'))
                if ends:
                    self.assertEqual(returncode, 0)
                    self.assertIn('part 19', lines)
                else:
                    self.assertIsNone(returncode)

    def test_a_full_scan_gives_up_on_a_host_only_when_the_user_says_so(self):
        module = load_agent('nmapper', 'nmapper.py', 'valid_long_run_nmapper')
        for action in ('full', 'udp', 'scripts'):
            for own, expected in (('', False), ('20m', True)):
                with self.subTest(action=action, own=own):
                    argv = module._build_argv(action, 'nmap', {'target': '127.0.0.1', 'host_timeout': own},
                                              'scan.xml', 'scan.txt', {})
                    self.assertEqual('--host-timeout' in argv, expected)

    def test_powerpoint_may_need_longer_than_its_limit(self):
        module = load_agent('pptxer', 'pptxer_render.py', 'valid_long_run_powerpoint')
        folder = tempfile.mkdtemp(prefix='valid-long-run-')
        self.addCleanup(shutil.rmtree, folder, True)
        # A PowerPoint that is open on this computer must not count here.
        with mock.patch.object(psutil, 'process_iter', lambda *_a, **_k: iter(())):
            done = module._run_office([sys.executable, '-c', COMPUTES.format(n=10)], 3, folder)
            self.assertEqual(done.returncode, 0)
            with self.assertRaises(subprocess.TimeoutExpired):
                module._run_office([sys.executable, '-c', SLEEPS.format(n=60)], 3, folder)

    def test_telegram_waits_while_tlamatini_reports_progress(self):
        from agent import test_chat_bridge_bots as bots
        module = bots._load_tele()
        progress = json.dumps({'type': 'agent-progress', 'message': 'Executer is still working'})
        final = json.dumps({'username': 'Tlamatini', 'message': '<p>all done</p>',
                            'multi_turn_used': True})

        class Socket(bots._FakeWS):
            async def recv(self):
                await asyncio.sleep(0.5)
                return await super().recv()

        bridge = module.TlamatiniBridge(
            base_url='http://127.0.0.1:8000', ws_url='ws://127.0.0.1:8000/ws/agent/', username='bot',
            password='not used here', multi_turn_enabled=True, exec_report_enabled=True,
            acpx_enabled=False, total_timeout=3, idle_timeout=1)
        bridge._ws = Socket([progress] * 14 + [final])
        began = time.monotonic()
        html, _counters = asyncio.run(bridge._send_and_collect('[test]', 'hi'))
        self.assertIn('all done', html)
        self.assertGreater(time.monotonic() - began, 6)
        self.assertEqual(module._silence_allowed(0), DAY)

    def test_the_stm32_helper_may_compile_longer_than_its_limit(self):
        module = load_agent('stm32er', 'stm32er.py', 'valid_long_run_stm32')
        folder = Path(tempfile.mkdtemp(prefix='valid-long-run-'))
        self.addCleanup(shutil.rmtree, folder, True)
        server = folder / 'server.py'
        server.write_text(
            'import json, sys, time\n'
            'for line in sys.stdin:\n'
            '    m = json.loads(line)\n'
            '    if "id" not in m: continue\n'
            '    if m["method"] == "initialize":\n'
            '        r = {"protocolVersion": "2024-11-05", "capabilities": {}, "serverInfo": {"name": "slow"}}\n'
            '    else:\n'
            '        end = time.time() + 9\n'
            '        while time.time() < end: sum(range(20000))\n'
            '        r = {"content": [{"type": "text", "text": "{\\"compiled\\": true}"}], "isError": False}\n'
            '    print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": r}), flush=True)\n',
            encoding='utf-8')
        client = module._McpStdioClient(python_cmd=[sys.executable], server_script=str(server),
                                        env=dict(os.environ), cwd=str(folder), startup_timeout=15.0,
                                        call_timeout=3.0)
        try:
            client.start()
            client.initialize()
            self.assertIn('compiled', json.dumps(client.call_tool('compile', {})))
        finally:
            client.close()

    def test_the_speed_test_has_no_limit_of_its_own(self):
        folder = AGENTS / 'netspeed_calculator'
        config = yaml.safe_load((folder / 'config.yaml').read_text(encoding='utf-8'))
        self.assertIsNone(config['command_timeout'])
        self.assertIn('hard_cap = float("inf")', text_of(folder / 'netspeed_calculator.py'))


# ---------------------------------------------------------------------------
# Real time: the shipped limits and work that really lasts longer
# ---------------------------------------------------------------------------

MINUTES = float(os.environ.get('TLAMATINI_LONG_RUN_MINUTES') or 0)
SHIPPED_LIMITS = {'command_timeout_seconds': 86400, 'quick_task_timeout_seconds': 300,
                  'long_task_timeout_seconds': 1800, 'chat_agent_run_wait_hang_seconds': 180}
FIVE_MINUTE_AGENTS = ('analyzer', 'dockerer', 'gitter', 'j_decompiler', 'kuberneter', 'scper', 'ssher')
THIRTY_MINUTE_AGENTS = ('arduiner', 'de_compresser', 'esp32er', 'esphomer', 'latexer', 'stm32er')
REAL_KINDS = {'analyzer': 'busy', 'latexer': 'busy', 'gitter': 'child', 'scper': 'copy',
              'de_compresser': 'copy', 'ssher': 'silent', 'kuberneter': 'silent'}


@unittest.skipUnless(MINUTES, 'real time: set TLAMATINI_LONG_RUN_MINUTES to 6 or 31')
class RealTimeTests(AgentRunBase):
    """Everything at once, for MINUTES minutes, with the limits that Tlamatini ships."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.seconds = seconds = MINUTES * 60
        ollama, pages = LocalServer(PretendOllama), LocalServer(SlowPage)
        cls.addClassCleanup(ollama.close)
        cls.addClassCleanup(pages.close)
        agents = (*FIVE_MINUTE_AGENTS, 'executer', 'pythonxer',
                  *(THIRTY_MINUTE_AGENTS if MINUTES > 30 else ()))
        jobs = {agent: (lambda agent=agent: cls.workshop.run(
            agent, limits=SHIPPED_LIMITS, kind=REAL_KINDS.get(agent, 'print'), seconds=seconds,
            real=seconds + 600)) for agent in agents}
        jobs['prompter'] = lambda: cls.workshop.run(
            'prompter', limits=SHIPPED_LIMITS, seconds=1, real=seconds + 600, own={
                'prompt': 'say something',
                'llm': {'host': f'{ollama.address}/pieces-{seconds:g}', 'model': 'pretend'}})
        jobs['chat command'] = lambda: cls.chat_command(seconds)
        jobs['coding assistant'] = lambda: cls.coding_assistant(seconds)
        jobs['blender'] = lambda: cls.blender(seconds)
        jobs['web page'] = lambda: cls.web_page(f'{pages.address}/slow-{seconds:g}')
        say(f'{len(jobs)} long runs of {MINUTES:g} minutes start now, side by side')
        cls.results = run_side_by_side(jobs, workers=len(jobs))

    @staticmethod
    def chat_command(seconds):
        from agent import tools
        code = PRINTS.format(n=int(seconds * 2))
        with mock.patch.object(tools, '_show_run_wait', lambda _text: None), \
                mock.patch.object(tools, '_googler_search_cancelled', lambda: False):
            return tools._run_command_bounded([sys.executable, '-c', code], shell=False,
                                              timeout=600 if MINUTES > 10 else 300)

    @staticmethod
    def coding_assistant(seconds):
        from agent.acpx import work_watch
        process = start_python(PRINTS.format(n=int(seconds * 2)))
        try:
            return work_watch.wait_for(process, 180, 180)
        finally:
            process.kill()
            process.wait()

    @staticmethod
    def blender(seconds):
        module = load_agent('blenderer', 'blenderer.py', 'valid_long_run_real_blender')
        process = subprocess.Popen([sys.executable, '-c', PRETEND_APPLICATION, 'busy', str(seconds), r'\0'],
                                   stdout=subprocess.PIPE, text=True)
        try:
            return module.BlenderConnection('127.0.0.1', int(process.stdout.readline()), 5).send(
                'work()', False)
        finally:
            process.kill()
            process.wait()
            process.stdout.close()

    @staticmethod
    def web_page(address):
        from agent import test_crawler_resilience as crawler
        return crawler.C.fetch_page_raw(address, page_timeout=45)

    def test_every_agent_worked_to_the_end(self):
        others = ('prompter', 'chat command', 'coding assistant', 'blender', 'web page')
        for name in self.results:
            if name not in others:
                with self.subTest(agent=name):
                    self.assert_all_the_work_was_done(name)
                    say(f'{name}: worked {self.results[name]["worked"]} s, not stopped')

    def test_the_slow_model_was_read_to_the_end(self):
        result = self.result('prompter')
        self.assertIn(LAST_WORDS, result['log'], result['log'][-3000:])
        self.assertGreater(result['took'], self.seconds - 2)

    def test_the_chat_command_worked_to_the_end(self):
        code, out, _err, stopped = self.result('chat command')
        self.assertEqual((code, stopped), (0, False))
        self.assertIn(f'part {int(self.seconds * 2) - 1}', out)

    def test_the_coding_assistant_worked_to_the_end(self):
        out, _err, how = self.result('coding assistant')
        self.assertEqual(how, 'ended')
        self.assertIn(f'part {int(self.seconds * 2) - 1}', out)

    def test_blender_worked_to_the_end(self):
        answer = self.result('blender')
        self.assertEqual(answer.get('status'), 'ok', answer)

    def test_the_web_page_was_read_to_the_end(self):
        self.assertIn('last words', self.result('web page')[0])
