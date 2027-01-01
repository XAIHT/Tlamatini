# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
# Pythonxer Agent - Deterministic agent to execute a Python script
# Validates with Ruff, executes the script, and triggers downstream
# agents ONLY if the script returns True (exit code 0).

import os
import sys

# FIX: Disable Intel Fortran runtime Ctrl+C handler
os.environ['FOR_DISABLE_CONSOLE_CTRL_HANDLER'] = '1'

import re
import time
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
            
    env['PYTHONIOENCODING'] = 'utf-8'
    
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


# Strict Ruff gate: when True (default, from config 'ruff_blocking' read in main()),
# any Ruff finding ABORTS execution (Pythonxer returns non-zero) instead of running
# a lint-failing script. Ruff being absent/timeout never blocks — the compile()
# syntax floor in execute_python_script still guarantees the script at least parses.
_RUFF_BLOCKING = True


def validate_with_ruff(script_path: str) -> bool:
    """
    Run Ruff linter on the script. Returns True if no errors, False if errors found.
    Logs warnings but does NOT block execution.

    Invokes Ruff as a Python module via the same interpreter that runs this
    agent (``<python> -m ruff check``) so the lookup never depends on PATH:
    in source mode this is the venv where ``requirements.txt`` is installed,
    in frozen mode it is the PYTHON_HOME (or bundled) Python the build
    pipeline installed the same requirements into. A legacy ``ruff`` exe on
    PATH is used as a last-resort fallback.
    """
    python_cmd = get_python_command()
    primary_cmd = python_cmd + ['-m', 'ruff', 'check', script_path]
    fallback_cmd = ['ruff', 'check', script_path]

    def _run(cmd):
        return _run_bounded(
            cmd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            env=get_agent_env(),
            timeout=30,
        )

    try:
        try:
            result = _run(primary_cmd)
        except FileNotFoundError:
            # Could not even spawn the interpreter — try the bare CLI.
            result = _run(fallback_cmd)

        stderr_text = (result.stderr or '').strip()
        stdout_text = (result.stdout or '').strip()

        # Detect "Ruff is not installed in this Python" without confusing it
        # with "Ruff ran and found issues" (both produce non-zero exit codes).
        ruff_missing = (
            result.returncode != 0
            and (
                'No module named ruff' in stderr_text
                or 'No module named \'ruff\'' in stderr_text
            )
        )
        if ruff_missing:
            try:
                result = _run(fallback_cmd)
                stderr_text = (result.stderr or '').strip()
                stdout_text = (result.stdout or '').strip()
                ruff_missing = False
            except FileNotFoundError:
                logging.warning(
                    "⚠️ Ruff is not installed in %s and no `ruff` CLI on PATH - skipping validation. "
                    "Install with: %s -m pip install --user ruff",
                    python_cmd[0], python_cmd[0],
                )
                return True

        if stdout_text:
            for line in stdout_text.split('\n'):
                if line.strip():
                    logging.warning(f"   [Ruff] {line}")

        if stderr_text:
            for line in stderr_text.split('\n'):
                if line.strip():
                    logging.warning(f"   [Ruff stderr] {line}")

        if result.returncode == 0:
            logging.info("✅ Ruff validation passed - no issues found")
            return True
        else:
            logging.warning(f"⚠️ Ruff found issues (exit code {result.returncode}) - see [Ruff] findings above")
            return False

    except FileNotFoundError:
        logging.warning("⚠️ Ruff is not installed - skipping validation")
        return True
    except subprocess.TimeoutExpired:
        logging.warning("⚠️ Ruff validation timed out - skipping")
        return True
    except Exception as e:
        logging.warning(f"⚠️ Ruff validation error: {e} - skipping")
        return True


def execute_python_script(script_content: str, execute_forked_window: bool = False) -> bool:
    """
    Write the Python script to a temp file and execute it.
    Returns True if exit code == 0, False otherwise.

    If execute_forked_window is True, the script runs in a new console
    window so that stdout/stderr are visible in real time.
    """
    if not script_content or not script_content.strip():
        logging.error("❌ No script content specified to execute.")
        return False

    try:
        script_path = os.path.abspath("temp_script.py")
        logging.info(f"📝 Writing Python script to: {script_path}")

        _nl = chr(10)
        _tab = chr(9)
        _bs = chr(92)
        _has_real_nl = _nl in script_content
        _has_escape = (_bs + "n") in script_content or (_bs + "t") in script_content
        if (not _has_real_nl) and _has_escape:
            # AUTO-REPAIR: the model sometimes flattens a multi-line script into
            # ONE physical line using literal escape sequences (a backslash
            # followed by n/t/r) instead of real newlines, which makes compile()
            # fail with "unexpected character after line continuation character"
            # and forces the caller into a retry storm. Decode the escapes and
            # keep the result ONLY if it then compiles.
            _candidate = (
                script_content
                .replace(_bs + "r" + _bs + "n", _nl)
                .replace(_bs + "n", _nl)
                .replace(_bs + "t", _tab)
                .replace(_bs + "r", _nl)
            )
            if _candidate != script_content:
                try:
                    compile(_candidate, script_path, "exec")
                    logging.info(
                        "AUTO-REPAIRED script: decoded literal escape sequences "
                        "to real newlines (now %d lines).",
                        len(_candidate.splitlines()),
                    )
                    script_content = _candidate
                except SyntaxError:
                    pass

        with open(script_path, "w", encoding="utf-8") as f:
            f.write(script_content)

        # ── STRICT correctness gate (runs BEFORE any execution) ──
        # 1. Deterministic syntax floor: a script that does not even parse is
        #    refused outright — it is never executed. Works even if Ruff is absent.
        try:
            compile(script_content, script_path, "exec")
        except SyntaxError as se:
            loc = f"line {se.lineno}" + (f", col {se.offset}" if se.offset else "")
            logging.error("=" * 60)
            logging.error(f"⛔ SYNTAX ERROR - refusing to execute. {type(se).__name__}: {se.msg} ({loc})")
            if (se.text or "").strip():
                logging.error(f"   {se.text.rstrip()}")
            logging.error("   Fix the script (rewrite it IN FULL if truncated) and run Pythonxer again.")
            logging.error("=" * 60)
            return False
        # 2. Ruff gate: when _RUFF_BLOCKING (default), ANY Ruff finding ABORTS
        #    execution so the caller can fix the script and retry. Findings are
        #    logged as [Ruff] lines. Ruff absent/timeout fails open (the syntax
        #    floor above already ran).
        logging.info("🔍 Running Ruff validation (strict gate)...")
        ruff_ok = validate_with_ruff(script_path)
        if _RUFF_BLOCKING and not ruff_ok:
            logging.error("=" * 60)
            logging.error("⛔ RUFF FAILED - refusing to execute the script.")
            logging.error("   The script has lint/static errors (see the [Ruff] findings above).")
            logging.error("   Fix the reported issues and run Pythonxer again.")
            logging.error("=" * 60)
            return False

        # Execute the script
        cmd = get_python_command() + [script_path]

        if execute_forked_window:
            logging.info("🚀 Executing Python script in forked window...")
            return _execute_in_forked_window(cmd, script_path)

        logging.info("🚀 Executing Python script...")
        # The -X mark tells the command watchdog that this script has its own time
        # limit, so a shell it starts may be quiet. Python ignores the mark.
        cmd[-1:-1] = ['-X', 'tlamatini_long_running']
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
            logging.info(f"✅ Script returned True (exit code: {result.returncode})")
            return True
        else:
            logging.info(f"⛔ Script returned False (exit code: {result.returncode})")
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


def _run_script_with_capture(cmd: list, script_path: str, timeout: float):
    """Wait for the script, not for programs it left running with its output open.

    The output goes to files in the run's folder. Pipes would make the agent wait
    for EVERY program that inherited them, even after the script ended.
    """
    import tempfile

    folder = os.path.dirname(os.path.abspath(script_path))
    with tempfile.NamedTemporaryFile(mode='wb', prefix='pythonxer_stdout_', suffix='.txt',
                                     dir=folder, delete=False) as stdout_file, \
            tempfile.NamedTemporaryFile(mode='wb', prefix='pythonxer_stderr_', suffix='.txt',
                                        dir=folder, delete=False) as stderr_file:
        paths = (stdout_file.name, stderr_file.name)

        def snapshot(path):
            # Its own handle, and only up to the size of now: a program that is
            # still writing can neither be disturbed nor keep this read going.
            with open(path, 'rb') as stream:
                text = stream.read(os.fstat(stream.fileno()).st_size)
            return text.decode('utf-8', errors='replace').replace('\r\n', '\n')

        expired = None
        try:
            result = _run_bounded(cmd, stdout=stdout_file, stderr=stderr_file,
                                  cwd=os.getcwd(), env=_script_environment(), timeout=timeout,
                                  quiet=timeout)
        except subprocess.TimeoutExpired as limit:
            expired = limit
        output, errors = snapshot(paths[0]), snapshot(paths[1])

    for path in paths:
        try:
            os.remove(path)
        except OSError:
            pass  # A program the script left running still writes to it.
    if expired is not None:
        raise subprocess.TimeoutExpired(cmd, timeout, output=output, stderr=errors) from None
    return subprocess.CompletedProcess(cmd, result.returncode, output, errors)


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


def _execute_in_forked_window(cmd: list, script_path: str) -> bool:
    """
    Execute a Python script in a new console window and wait for the
    window to be closed.

    Result logic:
      - Script exits 0  → True
      - Script exits !=0 → False
      - User closes the window (X button) → True
        (the exit code file written by the wrapper is used to distinguish
         a script failure from a manual close)
    """
    # File where the wrapper records the real script exit code
    exitcode_file = os.path.abspath("temp_forked_exitcode.txt")

    # Remove stale file from a previous run
    try:
        if os.path.exists(exitcode_file):
            os.remove(exitcode_file)
    except Exception:
        pass

    try:
        if sys.platform.startswith('win'):
            python_exe = cmd[0]
            wrapper_path = os.path.abspath("temp_forked_wrapper.bat")
            # The wrapper:
            #   1. Runs the Python script
            #   2. Saves %ERRORLEVEL% to a file (persists even if window is closed)
            #   3. Prints a summary banner
            #   4. HOLDS the window open so the user can read stdout/stderr
            #   5. Exits with the original error level
            #
            # Do not use `@pause` here. A pool agent's stdin is
            # NOT an interactive console, so `pause` sees EOF and returns
            # INSTANTLY - the window flashed and vanished before anything could
            # be read, while the log still claimed success. Same bug, same fix
            # as Executer: a BOUNDED PowerShell Start-Sleep (needs no stdin),
            # with the exit code handed back through the sentinel file so the
            # agent returns as soon as the WORK is done instead of waiting out
            # the hold.
            try:
                _hold = int(os.environ.get("FORKED_WINDOW_HOLD_SECONDS", "900"))
            except (TypeError, ValueError):
                _hold = 900
            _hold = max(5, min(_hold, 86400))

            with open(wrapper_path, "w", encoding="utf-8") as wf:
                wf.write(f'@"{python_exe}" "{script_path}"\n')
                wf.write('@set EC=%ERRORLEVEL%\n')
                # ⚠️ THE PARENTHESES ARE LOAD-BEARING (2026-08-13). Written as
                # `@echo %EC%> "file"`, cmd.exe reads the digit glued to `>` as
                # a REDIRECTION HANDLE - `echo 1> file` is "echo, stdout to
                # file" - so the sentinel received the literal text
                # "ECHO is on." for EVERY run. int() then raised, the reader
                # fell back to 0, and a script that CRASHED was reported as
                # "✅ Script returned True (exit code: 0)". Pythonxer's exit
                # code drives the canvas LED and the Multi-Turn
                # fix->re-ruff->retry loop, so that lie silently disabled both.
                # `(echo %EC%)> "file"` groups the echo first, so the digit is
                # an ARGUMENT again. Do NOT "simplify" it back.
                wf.write(f'@(echo %EC%)> "{exitcode_file}"\n')
                wf.write('@echo.\n')
                wf.write('@echo ============================================\n')
                wf.write('@echo   Script finished  (exit code: %EC%)\n')
                wf.write(f'@echo   This window stays open for {_hold} seconds - or close it now.\n')
                wf.write('@echo ============================================\n')
                # BOUNDED hold, never an unbounded `cmd /k`, and it carries the
                # keep-console marker in its OWN command line (see below).
                wf.write(f'@powershell -NoProfile -Command "$env:TLAMATINI_KEEP_CONSOLE_ALIVE=1; Start-Sleep -Seconds {_hold}"\n')
                wf.write('@exit /b %EC%\n')

            process = _start_program(
                # TLAMATINI_KEEP_CONSOLE_ALIVE is a MARKER, not an argument the
                # wrapper reads: the orphan reaper spares any console whose
                # COMMAND LINE carries it (orphan_reaper.py,
                # INTERACTIVE_CONSOLE_MARKERS; compared lowercased). Without it
                # the bounded Start-Sleep above looks exactly like a hung shell
                # - zero CPU, zero I/O - and on the invisible window station the
                # reaper cannot see the window either, so it would kill the very
                # window this code exists to keep open.
                ['cmd.exe', '/c', wrapper_path,
                 'TLAMATINI_KEEP_CONSOLE_ALIVE'],
                cwd=os.getcwd(),
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )
        else:
            # On Linux/macOS, try common terminal emulators
            terminal_cmds = [
                ['x-terminal-emulator', '-e'] + cmd,
                ['gnome-terminal', '--', *cmd],
                ['xterm', '-hold', '-e'] + cmd,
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
                process = subprocess.Popen(cmd, cwd=os.getcwd())

        # Wait for the SCRIPT to finish - NOT for the user to close the window.
        # The window is deliberately held open above, so an unbounded
        # `process.wait()` here would hang the agent until somebody closed it
        # BY HAND. The sentinel file says the work is done while the console
        # stays on screen, readable.
        if sys.platform.startswith('win'):
            # Wait for the SENTINEL, up to the same limit as a run without a
            # window (24 hours unless the user sets another one). A long build
            # is a valid reason to take hours, so never shorten that default.
            # At the limit the script is stopped and its window closes.
            #
            # The wait is keyed on the WORK, not on the window: the wrapper
            # writes the exit code the moment the script ends, so the agent
            # continues while the console stays on screen. It cannot hang
            # forever either - the wrapper's hold is BOUNDED, so the console
            # always exits in the end and `process.poll()` sees it.
            watch = _WorkWatch(process, _TIMEOUT, _TIMEOUT)
            while True:
                # First the result, then the clock: a script that finished in
                # time is never called timed out.
                if os.path.exists(exitcode_file):
                    break
                if process.poll() is not None:
                    # Console closed before the script wrote its code.
                    break
                if watch.over():
                    _stop_tree(process)
                    if os.path.exists(exitcode_file) and _read_exit_code(exitcode_file, 0.2) == 0:
                        logging.info("✅ Script returned True (exit code: 0; "
                                     "it finished exactly at its time limit)")
                        return True
                    logging.error(f"❌ Forked window script execution timed out ({_TIMEOUT:g}s limit)")
                    return False
                time.sleep(0.25)
        else:
            try:
                process.wait(timeout=_TIMEOUT)
            except subprocess.TimeoutExpired:
                _stop_tree(process)
                logging.error(f"❌ Forked window script execution timed out ({_TIMEOUT:g}s limit)")
                return False

        # Determine the script result.
        # If the exit code file exists, the script actually finished and
        # wrote its real exit code before the window was closed/dismissed.
        # If the file does NOT exist, the window was closed before the
        # script completed (or the script never ran) — treat as True.
        script_exitcode = 0  # default: closing the window = success
        if os.path.exists(exitcode_file):
            script_exitcode = _read_exit_code(exitcode_file)
            if script_exitcode is None:
                # The sentinel EXISTS, so the script really finished - we just
                # cannot tell HOW. Claiming success here is exactly the lie the
                # 2026-08-13 redirection bug produced for months, so report the
                # failure loudly instead of inventing a green result.
                logging.error(
                    "⛔ Exit-code sentinel is unreadable "
                    "- refusing to report success."
                )
                script_exitcode = 1

        if script_exitcode == 0:
            logging.info(f"✅ Script returned True (exit code: {script_exitcode})")
            return True
        else:
            logging.info(f"⛔ Script returned False (exit code: {script_exitcode})")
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

    script_result = False

    try:
        # Configuration
        script_content = config.get('script', '')
        target_agents = config.get('target_agents', [])
        execute_forked_window = config.get('execute_forked_window', False)
        global _RUFF_BLOCKING
        _RUFF_BLOCKING = bool(config.get('ruff_blocking', True))

        logging.info("🐍 PYTHONXER AGENT STARTED")
        logging.info(f"🎯 Targets: {target_agents}")
        logging.info(f"🪟 Forked window: {execute_forked_window}")
        logging.info(f"🔒 Ruff blocking (strict gate): {_RUFF_BLOCKING}")
        logging.info("=" * 60)

        # Execute the Python script
        script_result = execute_python_script(script_content, execute_forked_window=execute_forked_window)

        # Log the result. The detailed errors (SyntaxError / RUFF FAILED + [Ruff]
        # findings / traceback / stderr) are ALWAYS logged above by the gate and
        # execution paths — Pythonxer ALWAYS reports its errors.
        if script_result:
            logging.info("PYTHONXER RESULT: TRUE")
        else:
            logging.info("PYTHONXER RESULT: FALSE (errors are logged above)")

        logging.info("=" * 60)

        # ALWAYS trigger the downstream / output agents — NO MATTER WHAT: success, a
        # Ruff/syntax gate refusal, OR a runtime failure. Pythonxer MUST NEVER
        # dead-end an agentic-control-panel flow. The agents wired to Pythonxer's
        # output are responsible for inspecting its result/log and acting accordingly
        # (the user wires any validation they want downstream). The process still
        # exits with the REAL code (0 success / 1 on any failure) for the LED state
        # and the Multi-Turn chat fix->re-ruff->retry loop — but the exit code NEVER
        # gates whether the downstream agents start.
        total_triggered = 0
        if target_agents:
            wait_for_agents_to_stop(target_agents)
            logging.info(f"🚀 Triggering {len(target_agents)} downstream agent(s) "
                         "(ALWAYS - regardless of Pythonxer's result)...")
            for target in target_agents:
                logging.info(f"   ► Triggering: {target}")
                if start_agent(target):
                    total_triggered += 1
            logging.info(f"✨ Triggered {total_triggered}/{len(target_agents)} agents.")
        else:
            logging.info("ℹ️ No downstream agents configured.")

        logging.info(f"🏁 Pythonxer agent finished. Result: {'TRUE' if script_result else 'FALSE'}")

    except Exception as e:
        logging.error(f"❌ Pythonxer agent error: {e}")
        logging.error("PYTHONXER RESULT: FALSE")
    finally:
        # Keep LED green for 400ms for visual feedback
        time.sleep(0.4)
        remove_pid_file()

    sys.exit(0 if script_result else 1)


if __name__ == "__main__":
    main()
