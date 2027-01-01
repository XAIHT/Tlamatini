# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
# Executer Agent - Deterministic agent to execute a command
# Logs EXECUTION SUCCESS or EXECUTION FAILED based on result
# Always triggers downstream agents regardless of success/failure

import os
import sys

# FIX: Disable Intel Fortran runtime Ctrl+C handler
os.environ['FOR_DISABLE_CONSOLE_CTRL_HANDLER'] = '1'

# ── Tlamatini Temp policy: temporary files ONLY under <app>/Temp ─────────
# Honor TLAMATINI_TEMP (exported by the Tlamatini core and inherited by every
# spawned agent via get_agent_env's os.environ.copy()) so every temp file this
# agent writes lands under <app>/Temp — never C:\Temp, %TEMP%, or the OS default
# temp dir. Fail-open: when the handle is unset (agent launched fully standalone)
# Python's default tempdir is used.
if (os.environ.get('TLAMATINI_TEMP') or '').strip():
    try:
        import tempfile as _tlt_tempfile
        _tlt_temp_root = os.environ['TLAMATINI_TEMP'].strip()
        os.makedirs(_tlt_temp_root, exist_ok=True)
        _tlt_tempfile.tempdir = _tlt_temp_root
        os.environ['TEMP'] = _tlt_temp_root
        os.environ['TMP'] = _tlt_temp_root
    except Exception:
        pass

import time
import re
import yaml
import logging
import subprocess

# -- conhost.exe orphan guard ------------------------------------------
# When Tlamatini's runtime launches us with DETACHED_PROCESS we have no
# console attached. Any child we Popen WITHOUT CREATE_NO_WINDOW makes
# Windows allocate a fresh console (and a companion conhost.exe) for the
# child -- which lingers as an orphan bearing the Tlamatini icon if we
# exit before the child detaches. Default every Popen to
# CREATE_NO_WINDOW unless the caller explicitly asked for a console
# (CREATE_NEW_CONSOLE) or detached the child themselves.
if os.name == 'nt' and not getattr(subprocess, '_conhost_guard_applied', False):
    _CHG_NO_WINDOW = subprocess.CREATE_NO_WINDOW
    _CHG_RESPECT = (
        _CHG_NO_WINDOW
        | getattr(subprocess, 'CREATE_NEW_CONSOLE', 0)
        | getattr(subprocess, 'DETACHED_PROCESS', 0)
    )
    _chg_orig_init = subprocess.Popen.__init__
    def _chg_guarded_init(self, *args, **kwargs):
        cf = kwargs.get('creationflags', 0) or 0
        if not (cf & _CHG_RESPECT):
            kwargs['creationflags'] = cf | _CHG_NO_WINDOW
        return _chg_orig_init(self, *args, **kwargs)
    subprocess.Popen.__init__ = _chg_guarded_init
    subprocess._conhost_guard_applied = True
from typing import Dict


# >>> SHARED TIME LIMIT HELPERS (keep byte-identical in every agent that runs programs) >>>
class _OwnLimit(float):
    """A limit somebody set for this agent or this run. It is kept exactly."""


def _shared_limit(own_value, entry, default):
    """Seconds a program may run.

    The agent's own setting wins. Without one, the general entry in Tlamatini's
    main config.json decides. ``default`` is used when neither holds a number.
    Only an own setting is exact: a general limit never stops a program that is
    still working (see ``_WorkWatch``).
    """
    import json
    import math
    values = [own_value]
    try:
        path = (os.environ.get('CONFIG_PATH') or '').strip()
        folder = os.path.dirname(os.path.abspath(__file__))
        while not path:
            parent = os.path.dirname(folder)
            if parent == folder:
                break
            if os.path.basename(folder).lower() == 'agents':
                candidate = os.path.join(parent, 'config.json')
                if os.path.isfile(candidate):
                    path = candidate
            folder = parent
        if path:
            with open(path, 'r', encoding='utf-8-sig') as stream:
                values.append(json.load(stream).get(entry))
    except Exception:
        pass
    for position, value in enumerate(values):
        if value is None or isinstance(value, bool):
            continue
        try:
            seconds = float(value)
        except (TypeError, ValueError):
            continue
        if math.isfinite(seconds) and seconds > 0:
            seconds = min(seconds, 604800.0)
            return seconds if position else _OwnLimit(seconds)
    return default if isinstance(default, _OwnLimit) else float(default)


def _start_program(cmd, **options):
    """``subprocess.Popen`` with a mark that lets ``_stop_tree`` find all its programs.

    Windows links a program to its parent only while that parent is open. The mark
    stays in the environment of every program of this run, whoever started it.
    """
    import time
    import uuid
    mark = uuid.uuid4().hex
    env = dict(os.environ if options.get('env') is None else options['env'])
    env['TLAMATINI_RUN_MARKS'] = (env.get('TLAMATINI_RUN_MARKS', '') + ' ' + mark).strip()
    options['env'] = env
    started = time.time()
    process = subprocess.Popen(cmd, **options)
    process._tlm_started, process._tlm_mark = started, mark
    return process


def _stop_tree(process):
    """Stop a program and every program it started. Never raises."""
    import time
    known, older = {}, {}
    mark = getattr(process, '_tlm_mark', None)
    try:
        import psutil

        def parents():
            try:
                return psutil._ppid_map()
            except Exception:
                return {item.pid: item.info['ppid'] for item in psutil.process_iter(['ppid'])}

        try:
            born = psutil.Process(process.pid).create_time()
        except Exception:
            born = (getattr(process, '_tlm_started', 0) or 0) - 2
        for attempt in range(5):
            children, running = {}, parents()
            for pid, parent in running.items():
                children.setdefault(parent, []).append(pid)
            known.setdefault(process.pid, born)
            pending, found = list(known), []
            while pending:
                parent = pending.pop(0)
                for pid in children.get(parent, []):
                    if pid in known or pid == os.getpid():
                        continue
                    try:
                        child = psutil.Process(pid)
                        child_born = child.create_time()
                    except Exception:
                        continue
                    # Windows uses process numbers again: a program older than its
                    # "parent" belongs to somebody else.
                    if child_born < known[parent] - 0.1:
                        continue
                    known[pid] = child_born
                    pending.append(pid)
                    found.append(child)
            # Parents first: a stopped script must not leave its wrapper running.
            for victim in ([] if attempt else [process]) + found:
                try:
                    victim.kill()
                except Exception:
                    pass
            # A helper that closed at once left no link to its programs: read the mark.
            for pid in (running if mark else ()):
                if pid in known or older.get(pid, 0) > 2 or pid == os.getpid():
                    continue
                older[pid] = older.get(pid, 0) + 1
                try:
                    child = psutil.Process(pid)
                    if mark in child.environ().get('TLAMATINI_RUN_MARKS', ''):
                        known[pid] = child.create_time()
                        found.append(child)
                        child.kill()
                    else:
                        older[pid] = 3
                except Exception:
                    pass
            time.sleep(0.02)
            if attempt and not found:
                break
    except Exception:
        pass
    if not known and os.name == 'nt':
        try:
            if process.poll() is None:
                subprocess.run(['taskkill', '/F', '/T', '/PID', str(process.pid)],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=15,
                               creationflags=0x08000000)
        except Exception:
            pass
    try:
        process.kill()
    except Exception:
        pass
    try:
        process.wait(timeout=5)
    except Exception:
        pass


class _WorkWatch:
    """Says when a program's time is really over.

    A general limit never stops a program that is working, however long it takes.
    It is working while it, or any program it started, uses the processor, reads,
    writes, prints, or starts or ends a program. It is stopped only when its limit
    has passed AND it did none of that for ``quiet`` seconds. What cannot be
    measured counts as work, and time nobody watched (a sleeping computer) is not
    silence. A limit somebody set (``_OwnLimit``) is kept exactly.
    """

    def __init__(self, process, limit, quiet=None):
        import time
        self._clock = time.monotonic
        self.process, self.limit = process, limit
        self.exact = limit is None or isinstance(limit, _OwnLimit)
        if quiet is None:
            quiet = _shared_limit(None, 'chat_agent_run_wait_hang_seconds', 180)
            quiet = min(quiet, limit or quiet)
        self.quiet = float(quiet)
        self.step = min(60.0, max(0.25, self.quiet / 12.0))
        self.started, self.silence = self._clock(), 0.0
        self._looked = self._seen = self._said = None
        self._known, self._read = {}, {}

    def wait_seconds(self):
        """How long to wait for the program before asking ``over()`` again."""
        passed = self._clock() - self.started
        if self.limit is None:
            return 3600.0
        if self.exact:
            return min(3600.0, max(0.01, self.limit - passed))
        return min(3600.0, max(self.step, self.limit - self.quiet - self.step - passed))

    def over(self):
        """True when the program must be stopped now."""
        passed = self._clock() - self.started
        if self.limit is None or self.exact:
            return self.limit is not None and passed >= self.limit
        if passed < self.limit - self.quiet - self.step:
            return False
        silent = self.silent_seconds()
        if passed < self.limit:
            return False
        if silent >= self.quiet:
            self._say('warning', f'No sign of work for {silent:.0f}s and the {self.limit:g}s limit '
                                 'has passed: the program is stopped.')
            return True
        if silent < 2 * self.step and (self._said is None or passed - self._said >= 600):
            self._said = passed
            self._say('info', f'Still working after {passed:.0f}s, so it is not stopped. '
                              f'Its {self.limit:g}s limit is only for a program without any work.')
        return False

    def silent_seconds(self):
        """How long the program has shown no sign of work, as far as it was watched."""
        if self._looked is None or self._clock() - self._looked >= self.step:
            self._look()
        return self.silence

    @staticmethod
    def _say(level, text):
        try:
            import logging
            getattr(logging, level)('\u23f3 ' + text)
        except Exception:
            pass

    def _look(self):
        try:
            ended = self.process.poll() is not None
            seen = self._measure()
        except Exception:
            ended, seen = False, None
        before, looked, self._looked = self._seen, self._looked, self._clock()
        self._seen = seen
        if looked is None:
            return
        passed = self._looked - looked
        if seen is None or before is None or self._worked(before, seen, passed, ended):
            self.silence = 0.0
        else:
            # After a longer gap the computer was asleep: that time counts for nothing.
            self.silence += min(passed, 2 * self.step) if passed <= 60 + 2 * self.step else 0.0

    @staticmethod
    def _worked(before, after, seconds, ended=False):
        if set(before) != set(after):
            return True
        processor = data = 0
        for program, (used, operations, moved) in after.items():
            if used is None or before[program][0] is None:
                return True
            # Once the program itself has ended, the pulse of a service it left open is not work.
            if operations > before[program][1] and not ended:
                return True
            processor += used - before[program][0]
            data += moved - before[program][2]
        # Windows counts processor time in steps of 16 ms; an idle program takes one sometimes.
        part = max(seconds, 5.0) / 15.0
        return processor >= 0.10 * part or data >= 65536 * part

    def _measure(self):
        """{program: (processor seconds, operations, bytes)} of everything this run has open."""
        import time
        import psutil
        try:
            links = psutil._ppid_map()
        except Exception:
            links = {item.pid: item.info['ppid'] for item in psutil.process_iter(['ppid'])}
        mark = getattr(self.process, '_tlm_mark', None)
        known, found = self._known, {}
        if not known:
            try:
                known[self.process.pid] = psutil.Process(self.process.pid).create_time()
            except Exception:
                known[self.process.pid] = (getattr(self.process, '_tlm_started', 0) or time.time()) - 2
        for pid in list(known):
            if pid in links:
                try:
                    program = psutil.Process(pid)
                    if abs(program.create_time() - known[pid]) <= 2.1:
                        found[pid] = program
                    else:
                        known.pop(pid)
                except Exception:
                    pass
        children = {}
        for pid, parent in links.items():
            children.setdefault(parent, []).append(pid)
        pending = list(known)
        while pending:
            parent = pending.pop()
            for pid in children.get(parent, []):
                if pid in known or pid == os.getpid():
                    continue
                try:
                    program = psutil.Process(pid)
                    born = program.create_time()
                except Exception:
                    continue
                if born >= known[parent] - 0.1:
                    known[pid], found[pid] = born, program
                    pending.append(pid)
        # A helper that closed at once left no link to its programs: read the mark.
        for pid in [pid for pid in self._read if pid not in links]:
            del self._read[pid]
        for pid in (links if mark else ()):
            if pid in known or self._read.get(pid, 0) > 2 or pid == os.getpid():
                continue
            self._read[pid] = self._read.get(pid, 0) + 1
            try:
                program = psutil.Process(pid)
                if mark in program.environ().get('TLAMATINI_RUN_MARKS', ''):
                    known[pid], found[pid] = program.create_time(), program
                else:
                    self._read[pid] = 3
            except Exception:
                pass
        used = {}
        for pid, program in found.items():
            try:
                times = program.cpu_times()
                processor = float(times.user) + float(times.system)
            except psutil.NoSuchProcess:
                continue
            except Exception:
                processor = None
            operations = moved = 0
            try:
                io = program.io_counters()
                operations = sum(int(getattr(io, name, 0))
                                 for name in ('read_count', 'write_count', 'other_count'))
                moved = sum(int(getattr(io, name, 0))
                            for name in ('read_bytes', 'write_bytes', 'other_bytes'))
            except Exception:
                pass
            used[(pid, known[pid])] = (processor, operations, moved)
        return used


def _run_bounded(cmd, timeout=None, input=None, capture_output=False, check=False, quiet=None,
                 **options):
    """``subprocess.run`` whose limit never stops a program that is still working.

    When the time is really over (see ``_WorkWatch``) the whole program is stopped.
    """
    if input is not None:
        options['stdin'] = subprocess.PIPE
    if capture_output:
        options['stdout'] = subprocess.PIPE
        options['stderr'] = subprocess.PIPE
    process = _start_program(cmd, **options)
    try:
        watch = _WorkWatch(process, timeout, quiet)
        while True:
            try:
                output, errors = process.communicate(input, timeout=watch.wait_seconds())
                break
            except subprocess.TimeoutExpired as expired:
                input = None
                if not watch.over():
                    continue
                _stop_tree(process)
                output, errors = expired.output, expired.stderr
                try:
                    output, errors = process.communicate(timeout=5)
                except Exception:
                    pass
                raise subprocess.TimeoutExpired(cmd, timeout, output=output, stderr=errors) from None
    except subprocess.TimeoutExpired:
        raise
    except BaseException:
        _stop_tree(process)
        raise
    finished = subprocess.CompletedProcess(cmd, process.returncode, output, errors)
    if check:
        finished.check_returncode()
    return finished


def _partial_output(expired):
    """The text a stopped program had written, or an empty string."""
    parts = []
    for part in (expired.output, expired.stderr):
        if isinstance(part, bytes):
            part = part.decode('utf-8', 'replace')
        if part and part.strip():
            parts.append(part.strip())
    return '\n'.join(parts)
# <<< SHARED TIME LIMIT HELPERS <<<

# Set working directory to script location
try:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
except Exception as e:
    sys.stderr.write(f"Critical Error: Failed to set working directory: {e}\n")

# Use directory name for log file
CURRENT_DIR_NAME = os.path.basename(os.path.dirname(os.path.abspath(__file__)))
LOG_FILE_PATH = f"{CURRENT_DIR_NAME}.log"

# Reanimation detection: AGENT_REANIMATED=1 means resume from pause
_IS_REANIMATED = os.environ.get('AGENT_REANIMATED') == '1'
if not _IS_REANIMATED:
    open(LOG_FILE_PATH, 'w').close()
logging.basicConfig(
    filename=LOG_FILE_PATH,
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

# Also log to console
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
logging.getLogger().addHandler(console_handler)


def load_config(path: str = "config.yaml") -> Dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        logging.error(f"❌ Error: {path} not found.")
        sys.exit(1)
    except Exception as e:
        logging.error(f"❌ Error parsing {path}: {e}")
        sys.exit(1)


def get_python_command() -> list:
    """Get the command to run a Python script."""
    if not getattr(sys, 'frozen', False):
        return [sys.executable]
    
    # Prefer PYTHON_HOME from USER environment variables
    python_home = get_user_python_home()
    if python_home:
        python_exe = os.path.join(python_home, 'python.exe' if sys.platform.startswith('win') else 'python3')
        if os.path.exists(python_exe):
            return [python_exe]

    if sys.platform.startswith('win'):
        bundled_python = os.path.join(os.path.dirname(sys.executable), 'python.exe')
        if os.path.exists(bundled_python):
            return [bundled_python]
        return ['python']
    
    return ['python3']



def get_user_python_home() -> str:
    """Resolve the Python home used to spawn pool-agent subprocesses.

    FROZEN: ALWAYS prefer the Python interpreter CARRIED INSIDE Tlamatini's
    installation (``<install_dir>/python``) so pool agents NEVER depend on a
    system Python or a user-set ``PYTHON_HOME``. The carried interpreter is
    pinned to Python 3.12.10 (shipped by the installer). Only when the carried
    interpreter is somehow absent (e.g. running from source) does this fall
    back to the registry / environment ``PYTHON_HOME``.
    """
    if getattr(sys, 'frozen', False):
        _carried = os.path.join(os.path.dirname(sys.executable), 'python')
        if sys.platform.startswith('win'):
            _exe = os.path.join(_carried, 'python.exe')
        else:
            _exe = os.path.join(_carried, 'bin', 'python3')
        if os.path.isfile(_exe):
            return _carried
    if not sys.platform.startswith('win'):
        return os.environ.get('PYTHON_HOME', '')
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Environment') as key:
            value, _ = winreg.QueryValueEx(key, 'PYTHON_HOME')
            return str(value) if value else ''
    except (FileNotFoundError, OSError):
        return ''


def get_agent_env() -> dict:
    """Build environment for child processes with PYTHON_HOME from USER env vars on PATH."""
    env = os.environ.copy()
    
    # Reset PyInstaller's DLL search path alteration on Windows
    # If we don't do this, child Python processes will WinError 1114 when loading C extensions (like torch)
    if sys.platform.startswith('win'):
        try:
            import ctypes
            if hasattr(ctypes.windll.kernel32, 'SetDllDirectoryW'):
                ctypes.windll.kernel32.SetDllDirectoryW(None)
        except Exception:
            pass

    # Remove PyInstaller's _MEIPASS from PATH to prevent DLL conflicts in child processes
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        meipass = getattr(sys, '_MEIPASS')
        if meipass:
            path_parts = env.get('PATH', '').split(os.pathsep)
            path_parts = [p for p in path_parts if os.path.normpath(p) != os.path.normpath(meipass)]
            env['PATH'] = os.pathsep.join(path_parts)
            
    python_home = get_user_python_home()
    if not python_home:
        return env
        
    env['PYTHON_HOME'] = python_home
    scripts_dir = os.path.join(python_home, 'Scripts')
    current_path = env.get('PATH', '')
    env['PATH'] = f"{python_home};{scripts_dir};{current_path}"
    return env

def get_pool_path() -> str:
    """Get the pool directory path where deployed agents reside."""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    
    parent = os.path.dirname(current_dir)
    grandparent = os.path.dirname(parent)
    
    if os.path.basename(grandparent) == 'pools':
        return parent
    
    if os.path.basename(parent) == 'pools':
        return parent
        
    return os.path.join(os.path.dirname(current_dir), 'pools')


def get_agent_directory(agent_name: str) -> str:
    return os.path.join(get_pool_path(), agent_name)


def get_agent_script_path(agent_name: str) -> str:
    agent_dir = get_agent_directory(agent_name)
    if os.path.exists(os.path.join(agent_dir, f"{agent_name}.py")):
        return os.path.join(agent_dir, f"{agent_name}.py")
        
    parts = agent_name.rsplit('_', 1)
    if len(parts) == 2 and parts[1].isdigit():
        base = parts[0]
        if os.path.exists(os.path.join(agent_dir, f"{base}.py")):
            return os.path.join(agent_dir, f"{base}.py")
             
    return os.path.join(agent_dir, f"{agent_name}.py")


def is_agent_running(agent_name: str) -> bool:
    """Check if an agent is currently running by verifying its PID file and process."""
    agent_dir = get_agent_directory(agent_name)
    pid_path = os.path.join(agent_dir, "agent.pid")

    if not os.path.exists(pid_path):
        return False

    try:
        with open(pid_path, "r") as f:
            pid = int(f.read().strip())
    except (ValueError, OSError):
        return False

    try:
        import psutil
        if not psutil.pid_exists(pid):
            return False
        proc = psutil.Process(pid)
        if proc.status() == psutil.STATUS_ZOMBIE:
            return False
        return True
    except Exception:
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False


def wait_for_agents_to_stop(agent_names: list):
    """
    Wait until ALL specified agents have stopped running.
    Logs ERROR every 10 seconds while waiting. Never proceeds until all have stopped.
    """
    if not agent_names:
        return

    waited = 0.0
    poll_interval = 0.5

    while True:
        still_running = [name for name in agent_names if is_agent_running(name)]
        if not still_running:
            return

        if waited >= 10.0:
            logging.error(
                f"❌ WAITING FOR AGENTS TO STOP: {still_running} still running "
                f"after {int(waited)}s. Will keep waiting..."
            )
            waited = 0.0

        time.sleep(poll_interval)
        waited += poll_interval


def start_agent(agent_name: str) -> bool:
    """Start a downstream agent."""
    agent_dir = get_agent_directory(agent_name)
    script_path = get_agent_script_path(agent_name)

    if not os.path.exists(script_path):
        logging.error(f"❌ Agent script not found: {script_path}")
        return False

    try:
        cmd = get_python_command() + [script_path]
        logging.info(f"   Command: {cmd}")

        process = subprocess.Popen(
            cmd,
            cwd=agent_dir,
            env=get_agent_env(),
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
        )

        # Write PID file for fast status checking
        try:
            pid_path = os.path.join(agent_dir, "agent.pid")
            with open(pid_path, "w") as f:
                f.write(str(process.pid))
        except Exception as pid_err:
            logging.error(f"⚠️ Failed to write PID file for target {agent_name}: {pid_err}")

        logging.info(f"✅ Started agent '{agent_name}' with PID: {process.pid}")
        return True
    except Exception as e:
        logging.error(f"❌ Failed to start agent '{agent_name}': {e}")
        return False


# ============================================================
#  VISIBLE-WINDOW CHECK (best effort; never touches the script)
# ============================================================
#
# Angela's standing rule is that she must SEE what runs - and that the log must
# say truthfully whether she can.
#
# MEASURED 2026-10-09 on Windows 11, with this agent launched by the session
# MCP host: the agent runs on the interactive desktop (window station WinSta0,
# desktop Default) and the forked console DOES reach the screen. Windows 11
# hands every new console to Windows Terminal, its default console, so what
# appears is a Windows Terminal window (class CASCADIA_HOSTING_WINDOW_CLASS,
# owned by WindowsTerminal.exe) - or a new TAB in a Windows Terminal window
# that was already open. Next to it, the console host keeps a zero-size helper
# window (class PseudoConsoleWindow) that is never meant to be seen.
#
# The earlier version of this check counted that helper as "the console". When
# the helper stayed invisible it logged "could NOT be shown - it is on another
# window station/desktop". That was FALSE: the real window was on screen the
# whole time, and the message sent several investigations after a problem that
# did not exist. So the helper is now counted on its own ("handed to Windows
# Terminal"), and only a real console or terminal window counts as on screen.
#
# A classic console (class ConsoleWindowClass) still appears when the default
# console is the classic host. A classic window that EXISTS but was never SHOWN
# can still be revealed with ShowWindow, which is what this check tries.
#
# TWO HARD RULES:
#   1. NEVER let this affect whether the user's script RUNS. It runs first; this
#      only looks for its window afterwards, and every call is wrapped so a
#      failure is logged and swallowed.
#   2. NEVER relaunch the script to get a window - that would run the user's
#      work TWICE (double writes, double tests). Reveal only.
#
# Why NEW-window detection instead of matching the PID: the window is owned by
# conhost.exe or WindowsTerminal.exe, NOT by the cmd.exe we spawned.
# Snapshotting the windows before the launch and diffing afterwards is the
# reliable identification.

_REAL_CONSOLE_WINDOW_CLASSES = (
    "ConsoleWindowClass",               # classic conhost window
    "CASCADIA_HOSTING_WINDOW_CLASS",    # Windows Terminal window
)
# Zero-size helper the console host keeps when Windows Terminal draws the
# console. It means "handed to Windows Terminal"; it is never a window to see.
_HANDOFF_HELPER_CLASS = "PseudoConsoleWindow"
_CONSOLE_WINDOW_CLASSES = _REAL_CONSOLE_WINDOW_CLASSES + (_HANDOFF_HELPER_CLASS,)

# After a handoff, how long to wait for Windows Terminal to draw a NEW window
# before concluding that it opened a tab in a window that was already open.
_HANDOFF_GRACE_SECONDS = 2.5

SW_SHOWNORMAL = 1
SW_SHOW = 5
SW_RESTORE = 9


def _console_window_snapshot():
    """Every console-ish top-level window right now (visible OR hidden).

    Returns a set of HWND ints. NEVER raises — an empty set simply means
    "cannot tell", and the caller degrades to doing nothing.
    """
    handles = set()
    if os.name != 'nt':
        return handles
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.WinDLL("user32", use_last_error=True)
        enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def _collect(hwnd, _lparam):
            try:
                buf = ctypes.create_unicode_buffer(256)
                user32.GetClassNameW(hwnd, buf, 256)
                if buf.value in _CONSOLE_WINDOW_CLASSES:
                    handles.add(int(hwnd))
            except Exception:
                pass
            return True

        user32.EnumWindows(enum_proc(_collect), 0)
    except Exception:
        return handles
    return handles


def _force_show_new_consoles(before, timeout_seconds=6.0):
    """BEST EFFORT: find the console window(s) that appeared since *before*.

    Real console or terminal windows are brought to the front, and a hidden
    classic console is revealed with ShowWindow. Returns
    {"appeared", "revealed", "already_visible", "still_visible", "handed_off"}.
    The first four count REAL windows only; "handed_off" counts the zero-size
    PseudoConsoleWindow helpers, which mean Windows Terminal received the
    console. NEVER raises.
    """
    result = {"appeared": 0, "revealed": 0, "already_visible": 0,
              "still_visible": 0, "handed_off": 0}
    if os.name != 'nt':
        return result
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.WinDLL("user32", use_last_error=True)
        deadline = time.time() + max(0.5, float(timeout_seconds))
        seen = set()
        real = set()

        def _class_of(hwnd):
            buf = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(wintypes.HWND(hwnd), buf, 256)
            return buf.value

        while time.time() < deadline:
            nuevos = _console_window_snapshot() - before - seen
            for hwnd in nuevos:
                seen.add(hwnd)
                try:
                    handle = wintypes.HWND(hwnd)
                    if _class_of(hwnd) == _HANDOFF_HELPER_CLASS:
                        # Not a window anyone can see. Asking it to show is
                        # harmless (the console host passes the request on to
                        # the terminal), so keep asking - but never count it
                        # as a window on screen.
                        result["handed_off"] += 1
                        user32.ShowWindow(handle, SW_SHOWNORMAL)
                        user32.ShowWindow(handle, SW_SHOW)
                        if not real:
                            deadline = min(deadline,
                                           time.time() + _HANDOFF_GRACE_SECONDS)
                        continue
                    real.add(hwnd)
                    result["appeared"] += 1
                    if user32.IsWindowVisible(handle):
                        result["already_visible"] += 1
                        # Still pull it forward - a window buried behind a
                        # maximized editor is, to a human, not visible.
                        user32.ShowWindow(handle, SW_RESTORE)
                        user32.SetForegroundWindow(handle)
                        continue
                    # A real console that exists but was never shown: if it
                    # lives on this desktop, these calls put it on screen.
                    user32.ShowWindow(handle, SW_SHOWNORMAL)
                    user32.ShowWindow(handle, SW_SHOW)
                    user32.BringWindowToTop(handle)
                    user32.SetForegroundWindow(handle)
                    if user32.IsWindowVisible(handle):
                        result["revealed"] += 1
                except Exception:
                    continue
            if real:
                break
            time.sleep(0.25)

        # VERIFY AT THE END, and report ONLY what survives: short-lived consoles
        # from our own launcher come and go, so count only the real windows that
        # are STILL alive and STILL visible after a moment.
        time.sleep(0.4)
        for hwnd in real:
            try:
                if (user32.IsWindow(wintypes.HWND(hwnd))
                        and user32.IsWindowVisible(wintypes.HWND(hwnd))):
                    result["still_visible"] += 1
            except Exception:
                continue
    except Exception:
        return result
    return result


def _describe_window_check(rescue):
    """Turn a _force_show_new_consoles() result into ("info"|"warning", text).

    Pure and total: a missing key or a non-dict reads as zero. It never says a
    window is on screen unless a REAL console or terminal window was seen
    there, and it never blames another window station (measured false - see
    the VISIBLE-WINDOW CHECK note above).
    """
    def count(key):
        try:
            return int(rescue.get(key, 0) or 0)
        except Exception:
            return 0

    if count("revealed") and count("still_visible"):
        return ("info",
                "Window REVEALED: %d hidden console(s) shown with ShowWindow; "
                "%d window(s) on screen now."
                % (count("revealed"), count("still_visible")))
    if count("still_visible"):
        return ("info",
                "The window is on screen: %d new console/terminal window(s), "
                "brought to the front." % count("still_visible"))
    if count("handed_off"):
        return ("info",
                "The console was handed to Windows Terminal (the default console "
                "on Windows 11), but no NEW window appeared, so it most likely "
                "opened as a new TAB in a Windows Terminal window that was "
                "already open. Look there; the Windower agent can confirm.")
    if count("appeared"):
        return ("warning",
                "A new console window appeared but stayed hidden; ShowWindow "
                "could not reveal it. The script IS running.")
    return ("warning",
            "No new console window was detected on this desktop. The script IS "
            "running (its output still reaches its own log). If this agent runs "
            "without an interactive desktop (a service or a scheduled task), "
            "launch it from a shell on the user's desktop instead.")


def _report_forked_window(before, timeout_seconds=6.0):
    """Look for the forked window and LOG what was found. Never raises."""
    try:
        level, message = _describe_window_check(
            _force_show_new_consoles(before, timeout_seconds=timeout_seconds))
        log = logging.warning if level == "warning" else logging.info
        log("   🪟 " + message)
    except Exception as error:
        logging.warning("   🪟 Window check failed harmlessly: %s" % error)


def quote_playwright_cache_assignment(script: str) -> str:
    """CMD includes the whitespace before && in an unquoted SET value."""
    return re.sub(
        r'(?im)^([ \t]*@?set[ \t]+)(PLAYWRIGHT_BROWSERS_PATH='
        r'(?:[^"\r\n&|<>^]*[\\/])?ms-playwright)([ \t]+)(?=[&|]|\r?$)',
        r'\1"\2"\3', script,
    )


def _read_exit_code(path, patience=2.0):
    """The number the window's script left, or None when there is none.

    The file exists a moment before its number does, so an empty file is read again.
    """
    give_up = time.monotonic() + patience
    while True:
        try:
            with open(path, 'r', encoding='utf-8', errors='replace') as stream:
                number = re.search(r'-?\d+', stream.read())
            if number:
                return int(number.group(0))
        except OSError:
            pass
        if time.monotonic() >= give_up:
            return None
        time.sleep(0.05)


def _script_environment():
    """Python scripts write at once, so nothing is lost when a script is stopped."""
    environment = os.environ.copy()
    environment.setdefault('PYTHONUNBUFFERED', '1')
    return environment


def _run_script_with_capture(cmd, script_path: str, timeout: float):
    """Wait for the script, not EOF from detached descendants holding its output.

    Regular capture files preserve CMD's explicit ``start`` semantics. Pipes
    make communicate() wait for EVERY inherited writer, even after the script
    exits. Keep the files in this run's directory so later child output remains
    available; the returned strings are a snapshot at script completion.
    """
    import tempfile

    capture_dir = os.path.dirname(os.path.abspath(script_path))
    with tempfile.NamedTemporaryFile(mode="wb", prefix="executer_stdout_", suffix=".txt",
                                     dir=capture_dir, delete=False) as stdout_file, \
            tempfile.NamedTemporaryFile(mode="wb", prefix="executer_stderr_", suffix=".txt",
                                         dir=capture_dir, delete=False) as stderr_file:
        stdout_path, stderr_path = stdout_file.name, stderr_file.name
        logging.info("stdout capture (retained): %s", stdout_path)
        logging.info("stderr capture (retained): %s", stderr_path)

        def snapshot(path):
            # A separate handle is essential: seeking the inherited writer would
            # change a live child's file position. Bound the read to the current
            # size so a continuously writing descendant cannot extend the read.
            with open(path, "rb") as stream:
                size = os.fstat(stream.fileno()).st_size
                return stream.read(size).decode("utf-8", errors="replace")

        try:
            result = _run_bounded(cmd, shell=True, stdout=stdout_file, stderr=stderr_file,
                                  cwd=os.getcwd(), env=_script_environment(), timeout=timeout,
                                  quiet=timeout)
        except subprocess.TimeoutExpired:
            # The script and everything it started are stopped; keep what it wrote.
            raise subprocess.TimeoutExpired(cmd, timeout, output=snapshot(stdout_path),
                                            stderr=snapshot(stderr_path)) from None

    logging.info("Script exited; captured output is a snapshot. Detached children may still append.")
    return subprocess.CompletedProcess(result.args, result.returncode,
                                       snapshot(stdout_path), snapshot(stderr_path))


def execute_script(script_content: str, non_blocking: bool = False,
                    execute_forked_window: bool = False) -> bool:
    """
    Write the script content to a temporary file and execute it.
    Returns True on success, False on failure.

    If non_blocking=True, the script is launched as a detached process and
    the function returns immediately without waiting for completion.
    This is useful for starting long-running services like GlassFish.

    If execute_forked_window=True, the script runs in a visible console
    window so stdout/stderr are shown in real time.  This works in both
    blocking and non_blocking modes.
    """
    if not script_content or not script_content.strip():
        logging.error("❌ No script content specified to execute.")
        return False
    
    try:
        # Determine file extension and execution command based on OS
        is_windows = sys.platform.startswith('win')
        if is_windows:
            script_content = quote_playwright_cache_assignment(script_content)
        ext = '.bat' if is_windows else '.sh'
        
        # For NON-BLOCKING mode: Save script to the Tlamatini Temp directory.
        # This sits OUTSIDE the pool (so the Ender agent / flow cleanup, which
        # scan the pool directory, do NOT kill the script or its spawned
        # processes) yet still INSIDE Tlamatini (<app>/Temp), honoring the
        # "never write temp outside Tlamatini" policy. TLAMATINI_TEMP is
        # exported by the core; gettempdir() also returns it because the
        # module-load _enforce_tlamatini_temp() pinned tempfile.tempdir.
        if non_blocking:
            import tempfile
            # Use a unique filename to avoid conflicts
            temp_dir = (os.environ.get('TLAMATINI_TEMP') or '').strip() or tempfile.gettempdir()
            script_filename = f"tlamatini_nb_{os.getpid()}{ext}"
            script_path = os.path.join(temp_dir, script_filename)
            logging.info(f"📝 Non-blocking: Writing script to Tlamatini Temp: {script_path}")
        else:
            # For blocking mode: Use pool directory as before
            script_filename = f"temp_script{ext}"
            script_path = os.path.abspath(script_filename)
            logging.info(f"📝 Writing script to: {script_path}")
        
        # Write content to file
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(script_content)
        
        # Make executable (important for Linux)
        try:
            st = os.stat(script_path)
            os.chmod(script_path, st.st_mode | 0o111)
        except Exception as e:
            logging.warning(f"⚠️ Failed to set execution permissions: {e}")

        logging.info(f"🚀 Executing script... (non_blocking={non_blocking})")
        
        # Declares a long-running job so the watchdog does not treat it as
        # a hang. Extra argv element the script receives as %1 and ignores.
        cmd = [script_path, 'TLAMATINI_LONG_RUNNING']
        
        # NON-BLOCKING MODE: Fire-and-forget for long-running processes
        if non_blocking:
            logging.info("🔥 Non-blocking mode: Launching script as detached process...")

            if is_windows:
                # VISIBILITY - measured 2026-10-09 with this agent launched by the
                # session MCP host: this Start-Process DOES put a window on Angela's
                # desktop. On Windows 11 it is a Windows Terminal window, or a new
                # tab in one that is already open. An older note here said the
                # window could never appear under the MCP host; it came from a
                # check that counted Windows Terminal's invisible helper window as
                # the console (see the VISIBLE-WINDOW CHECK note above). The flags
                # below were always right. The log reports what the window check
                # actually finds, never the bare request.
                #
                # Use PowerShell Start-Process which creates a TRULY independent process
                # This is the most reliable method on Windows to break free from:
                # - Windows Job Objects
                # - Console associations
                # - Parent-child process relationships
                #
                # -FilePath: The script to run
                # -WindowStyle: Normal (visible) when execute_forked_window is on,
                #               Hidden when off
                # -PassThru is NOT used so we don't wait for process object

                # Escape the path for PowerShell
                escaped_path = script_path.replace("'", "''")

                # CRITICAL: Use TEMP as working directory (not pool!)
                # This ensures the spawned process has no association with the pool
                # and won't be killed by Ender/cleanup scans
                temp_dir = os.path.dirname(script_path)  # Already in TEMP

                window_style = 'Normal' if execute_forked_window else 'Hidden'
                ps_command = (
                    f'Start-Process -FilePath "{escaped_path}" '
                    f'-WorkingDirectory "{temp_dir}" '
                    f'-WindowStyle {window_style}'
                )

                logging.info(f"   PowerShell command: {ps_command}")

                # Snapshot console windows BEFORE launching, so the rescue below can
                # tell OUR new console apart from every console already on the box.
                consoles_before = (_console_window_snapshot()
                                   if execute_forked_window else set())

                # Run PowerShell to execute Start-Process
                # PowerShell Start-Process creates a process NOT tied to this session
                process = subprocess.Popen(
                    ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', ps_command],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    cwd=temp_dir,  # Also run PowerShell from TEMP
                    creationflags=subprocess.CREATE_NO_WINDOW
                )

                # Wait for PowerShell to finish executing Start-Process
                # (PowerShell exits immediately after spawning the independent process)
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    logging.warning("⚠️ PowerShell took too long, continuing anyway...")

                # Look for the window and LOG what was found. The script is
                # ALREADY running by now, so nothing here can stop it.
                if execute_forked_window:
                    _report_forked_window(consoles_before, timeout_seconds=6.0)

            else:
                # Unix: Use start_new_session to detach from parent
                # Also use nohup-style approach for maximum independence
                if execute_forked_window:
                    # Try to launch in a visible terminal emulator
                    terminal_cmds = [
                        ['x-terminal-emulator', '-e', script_path],
                        ['gnome-terminal', '--', script_path],
                        ['xterm', '-hold', '-e', script_path],
                    ]
                    launched = False
                    for tcmd in terminal_cmds:
                        try:
                            subprocess.Popen(
                                tcmd,
                                cwd=os.getcwd(),
                                start_new_session=True,
                                close_fds=True
                            )
                            launched = True
                            break
                        except FileNotFoundError:
                            continue
                    if not launched:
                        logging.warning("⚠️ No terminal emulator found, falling back to hidden")
                        subprocess.Popen(
                            ['nohup', script_path],
                            stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            cwd=os.getcwd(),
                            start_new_session=True,
                            close_fds=True
                        )
                else:
                    subprocess.Popen(
                        ['nohup', script_path],
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        cwd=os.getcwd(),
                        start_new_session=True,
                        close_fds=True
                    )

            # The line logged just above says what the window check FOUND; this
            # one says what was REQUESTED. The old unconditional
            # "window=visible" was a claim nobody had checked.
            if execute_forked_window:
                window_note = "window=visible REQUESTED"
            else:
                window_note = "window=hidden"
            logging.info("✅ Script launched as independent process "
                         "(detached, not waiting, %s)" % window_note)
            return True
        
        # FORKED WINDOW MODE: Run in a visible console window
        if execute_forked_window:
            logging.info("🪟 Forked window mode: Launching script in new console...")
            return _execute_in_forked_window(script_path)

        # Wait for the outer script. An explicit `start` child can outlive it
        # without withholding the script's already-produced output.
        result = _run_script_with_capture(cmd, script_path, _TIMEOUT)
        
        # Log stdout if present
        if result.stdout:
            for line in result.stdout.strip().split('\n'):
                if line.strip():
                    logging.info(f"   [stdout] {line}")
        
        # Log stderr if present
        if result.stderr:
            for line in result.stderr.strip().split('\n'):
                if line.strip():
                    logging.warning(f"   [stderr] {line}")
        
        # Check return code
        if result.returncode == 0:
            logging.info(f"✅ Script execution completed with exit code: {result.returncode}")
            return True
        else:
            logging.error(f"❌ Script execution failed with exit code: {result.returncode}")
            return False
            
    except subprocess.TimeoutExpired as expired:
        partial = _partial_output(expired)
        if partial:
            logging.warning(f"Output before the limit:\n{partial}")
        logging.error(f"❌ Script execution timed out ({_TIMEOUT:g}s limit)")
        return False
    except Exception as e:
        logging.error(f"❌ Script execution error: {e}")
        return False
    finally:
        # User requested: "The temporary file must be created... and overwriten... each time"
        # Since we overwrite on next run, we technically don't HAVE to delete it, 
        # but cleanup is usually good practice. 
        # However, the user said "overwritten... each time", implying it stays there?
        # "At execution time ... the script should be writen ... and finally execute."
        # No explicit instruction to delete it. Leaving it might be useful for debugging.
        pass


def _resolve_command_timeout(config=None) -> float:
    """Seconds a command may run before it is stopped. NEVER raises.

    First match wins:

        config.yaml       command_timeout_seconds: 3600   (this agent only)
        environment       TLAMATINI_COMMAND_TIMEOUT=3600
        main config.json  command_timeout_seconds         (general entry)

    A missing or invalid value is skipped; without any, the limit is 24 hours.
    The longest limit is one week.
    """
    try:
        own = config.get("command_timeout_seconds") if isinstance(config, dict) else None
        from_env = _shared_limit(os.environ.get("TLAMATINI_COMMAND_TIMEOUT"),
                                 "command_timeout_seconds", 86400)
        return _shared_limit(own, "", from_env)
    except Exception:
        return 86400.0


# The general value; main() resolves it again with the agent's own config.
_TIMEOUT = _resolve_command_timeout()


def _execute_in_forked_window(script_path: str) -> bool:
    """
    Execute a script in a new console window and wait for it to finish.
    The forked window stays open after the script completes so the user
    can read stdout and stderr.  Returns True if exit code == 0.
    """
    try:
        if sys.platform.startswith('win'):
            # Build a tiny wrapper .bat that:
            #   1. Calls the real script
            #   2. Saves %ERRORLEVEL%
            #   3. Prints a separator so the user knows it finished
            #   4. Pauses so the window stays open
            #   5. Exits with the original error level
            wrapper_path = os.path.abspath("temp_forked_wrapper.bat")

            # Do not use `@pause` here. A pool agent's
            # stdin is NOT an interactive console, so `pause` sees EOF and returns
            # INSTANTLY — the window flashed and vanished before Angela could read
            # a single line, while the log still claimed success. Measured on this
            # machine: plain `@pause` exited after 0.97s, and `@pause < CON`
            # (the usual workaround) after 2.32s — both useless. `timeout /t` is
            # no good either ("ERROR: Input redirection is not supported").
            # So the window is held open by a BOUNDED PowerShell Start-Sleep (which
            # needs no stdin) and the script's exit code is handed back through this
            # sentinel file, so the agent returns as soon as the WORK is done
            # instead of waiting out the hold.
            sentinel_path = os.path.abspath("temp_forked_exitcode.txt")
            # How long the finished window stays readable. Bounded on purpose —
            # see the wrapper below. Override with FORKED_WINDOW_HOLD_SECONDS.
            try:
                _hold = int(os.environ.get("FORKED_WINDOW_HOLD_SECONDS", "900"))
            except (TypeError, ValueError):
                _hold = 900
            _hold = max(5, min(_hold, 86400))
            try:
                if os.path.exists(sentinel_path):
                    os.remove(sentinel_path)
            except OSError:
                pass

            with open(wrapper_path, "w", encoding="utf-8") as wf:
                wf.write(f'@call "{script_path}"\n')
                wf.write('@set EC=%ERRORLEVEL%\n')
                wf.write('@echo.\n')
                wf.write('@echo ============================================\n')
                wf.write('@echo   Script finished  (exit code: %EC%)\n')
                wf.write(f'@echo   This window stays open for {_hold} seconds - or close it now.\n')
                wf.write('@echo ============================================\n')
                # ⚠️ THE PARENTHESES ARE LOAD-BEARING (2026-08-13, same defect
                # fixed in pythonxer.py the same day). `@echo %EC%> "file"`
                # makes cmd.exe read the digit glued to `>` as a REDIRECTION
                # HANDLE, so the sentinel got the literal "ECHO is on." on
                # EVERY run and the real exit code was lost. Group the echo so
                # the digit stays an ARGUMENT. Do NOT "simplify" it back.
                wf.write(f'@(echo %EC%)> "{sentinel_path}"\n')
                # BOUNDED hold, never an unbounded `cmd /k`. An unbounded hold
                # leaks one cmd.exe per run whenever nobody closes the window -
                # exactly the orphan-process class the three-tier reaper exists
                # to prevent. Start-Sleep needs no stdin, so unlike `pause` it
                # actually holds.
                wf.write(f'@powershell -NoProfile -Command "$env:TLAMATINI_KEEP_CONSOLE_ALIVE=1; Start-Sleep -Seconds {_hold}"\n')
                wf.write('@exit /b %EC%\n')

            # Same best-effort rescue as the non-blocking path: snapshot the
            # consoles that exist BEFORE, so we can find and force-show ours.
            consoles_before = _console_window_snapshot()

            # `/c`, NOT `/k`: the wrapper's bounded Start-Sleep is what keeps the
            # window readable, and it TERMINATES. `/k` holds the console FOREVER
            # and leaks one cmd.exe per run whenever the window is never closed.
            # The agent still does not block on this process - it waits on the
            # sentinel file below instead.
            process = _start_program(
                # TLAMATINI_KEEP_CONSOLE_ALIVE es una MARCA, no un argumento
                # que el wrapper lea: el orphan reaper perdona a toda consola
                # cuya LINEA DE COMANDOS la lleve (orphan_reaper.py,
                # INTERACTIVE_CONSOLE_MARKERS; la comparacion es en minusculas).
                # Sin ella el Start-Sleep acotado de abajo se ve identico a un
                # shell colgado -- cero CPU, cero I/O -- y como la ventana la
                # dibuja Windows Terminal, cmd.exe no es dueno de ninguna ventana
                # visible: el reaper no la reconoce como ventana en primer plano
                # y mataria justo la ventana que este codigo mantiene abierta.
                ['cmd.exe', '/c', wrapper_path,
                 'TLAMATINI_KEEP_CONSOLE_ALIVE'],
                cwd=os.getcwd(),
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )

            # This path BLOCKS on the window below, so the rescue runs on a
            # daemon thread. It is pure best-effort: it can only reveal a
            # window, never affect the script that is already running.
            try:
                # Imported HERE, not at module top: this file is a pool agent whose
                # import block is guarded (ruff E402 around the TLAMATINI_TEMP pin),
                # and a rescue helper must never be able to break the module import.
                import threading as _threading

                _threading.Thread(
                    target=_report_forked_window,
                    args=(consoles_before,),
                    kwargs={"timeout_seconds": 6.0},
                    daemon=True,
                ).start()
            except Exception as rescue_error:
                logging.warning("   🪟 Window rescue thread not started (%s) — the "
                                "script still runs normally." % rescue_error)
        else:
            # On Linux/macOS, try common terminal emulators
            # xterm -hold keeps the window open after the command exits
            terminal_cmds = [
                ['x-terminal-emulator', '-e'] + [script_path],
                ['gnome-terminal', '--', script_path],
                ['xterm', '-hold', '-e', script_path],
            ]
            process = None
            for tcmd in terminal_cmds:
                try:
                    process = subprocess.Popen(tcmd, cwd=os.getcwd())
                    break
                except FileNotFoundError:
                    continue
            if process is None:
                logging.warning("⚠️ No terminal emulator found, falling back to direct execution")
                process = subprocess.Popen([script_path], cwd=os.getcwd())

        # Wait for the SCRIPT to finish — NOT for the user to close the window.
        # The window is deliberately held open by `cmd /k` (see above), so
        # process.wait() here would block until the window is closed BY HAND,
        # hanging the agent. The sentinel file tells us the work is done while the
        # console stays on screen, readable, for as long as Angela wants it.
        if sys.platform.startswith('win'):
            watch = _WorkWatch(process, _TIMEOUT, _TIMEOUT)
            while True:
                # First the result, then the clock: a script that finished in
                # time is never called timed out.
                if os.path.exists(sentinel_path):
                    exit_code = _read_exit_code(sentinel_path)
                    if exit_code is None:
                        logging.error("❌ The script finished but left no exit code; "
                                      "it cannot be reported as a success.")
                        return False
                    break
                if process.poll() is not None:
                    # Console was closed before the script wrote its code.
                    exit_code = process.returncode
                    break
                if watch.over():
                    _stop_tree(process)
                    if os.path.exists(sentinel_path) and _read_exit_code(sentinel_path, 0.2) == 0:
                        logging.info("✅ Script execution completed with exit code: 0 "
                                     "(it finished exactly at its time limit)")
                        return True
                    logging.error(f"❌ Forked window script execution timed out ({_TIMEOUT:g}s limit)")
                    return False
                time.sleep(0.25)

            try:
                os.remove(sentinel_path)
            except OSError:
                pass
        else:
            process.wait(timeout=_TIMEOUT)
            exit_code = process.returncode

        if exit_code == 0:
            logging.info(f"✅ Script execution completed with exit code: {exit_code}")
            logging.info("   🪟 The forked window is STILL OPEN — close it when you have read it.")
            return True
        else:
            logging.error(f"❌ Script execution failed with exit code: {exit_code}")
            logging.info("   🪟 The forked window is STILL OPEN — close it when you have read it.")
            return False

    except subprocess.TimeoutExpired:
        _stop_tree(process)
        logging.error(f"❌ Forked window script execution timed out ({_TIMEOUT:g}s limit)")
        return False
    except Exception as e:
        logging.error(f"❌ Forked window execution error: {e}")
        return False


# PID Management
PID_FILE = "agent.pid"

def write_pid_file():
    try:
        with open(PID_FILE, "w") as f:
            f.write(str(os.getpid()))
    except Exception as e:
        logging.error(f"❌ Failed to write PID file: {e}")

def remove_pid_file():
    for attempt in range(5):
        try:
            if os.path.exists(PID_FILE):
                os.remove(PID_FILE)
            return
        except PermissionError:
            time.sleep(0.1)
        except Exception as e:
            logging.error(f"❌ Failed to remove PID file: {e}")
            return


def main():
    global _TIMEOUT
    config = load_config()
    _TIMEOUT = _resolve_command_timeout(config)
    
    # Write PID file immediately
    write_pid_file()
    if _IS_REANIMATED:
        logging.info(f"🔄 {CURRENT_DIR_NAME} REANIMATED (resuming from pause)")
        logging.info("=" * 60)
    
    execution_success = False
    
    try:
        # Configuration
        # Support both 'script' (new) and 'command' (legacy fallback)
        script_content = config.get('script', config.get('command', ''))
        target_agents = config.get('target_agents', [])
        non_blocking = config.get('non_blocking', False)
        execute_forked_window = config.get('execute_forked_window', False)

        logging.info("🔥 EXECUTER AGENT STARTED (SCRIPT MODE)")
        # logging.info(f"📋 Script Content: {script_content}") # Don't log full script to avoid clutter
        logging.info(f"🎯 Targets: {target_agents}")
        logging.info(f"⚡ Non-blocking: {non_blocking}")
        logging.info(f"🪟 Forked window: {execute_forked_window}")
        logging.info("=" * 60)

        # Execute the script
        execution_success = execute_script(
            script_content, non_blocking=non_blocking,
            execute_forked_window=execute_forked_window
        )
        
        # Log the required status message
        if execution_success:
            logging.info("EXECUTION SUCCESS")
        else:
            logging.error("EXECUTION FAILED")
        
        logging.info("=" * 60)
        
        # Trigger downstream agents REGARDLESS of success/failure
        total_triggered = 0
        if target_agents:
            wait_for_agents_to_stop(target_agents)
            logging.info(f"🚀 Triggering {len(target_agents)} downstream agents...")
            for target in target_agents:
                logging.info(f"   ► Triggering: {target}")
                if start_agent(target):
                    total_triggered += 1
            logging.info(f"✨ Triggered {total_triggered}/{len(target_agents)} agents.")
        else:
            logging.info("ℹ️ No downstream agents configured.")
        
        logging.info(f"🏁 Executer agent finished. Result: {'SUCCESS' if execution_success else 'FAILED'}")
        
    except Exception as e:
        logging.error(f"❌ Executer agent error: {e}")
        logging.error("EXECUTION FAILED")
    finally:
        # Keep LED green for 400ms for visual feedback
        time.sleep(0.4)
        remove_pid_file()
    
    sys.exit(0 if execution_success else 1)


if __name__ == "__main__":
    main()
