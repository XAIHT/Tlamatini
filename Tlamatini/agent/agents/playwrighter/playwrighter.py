# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
# Playwrighter Agent — scripted, interactive browser automation via Playwright.
#
# Action: Triggered by upstream -> launch a real browser (Chromium/Firefox/
#         WebKit) -> run an ordered list of declarative steps (goto / click /
#         fill / wait_for / extract_text / screenshot / assert / download) ->
#         persist results + an INI_SECTION_PLAYWRIGHTER block -> trigger
#         downstream agents (on success OR failure, so a Forker can branch on
#         the section's status/assert_result).
#
# Self-contained: this pool agent runs as a separate Python subprocess with no
# path back into the Django app, so it uses playwright.sync_api directly (no
# ThreadPoolExecutor needed — that is only required by the in-process wrapped
# tool, which runs inside Django Channels' asyncio loop).

import os
import sys

# FIX: Disable Intel Fortran runtime Ctrl+C handler
os.environ['FOR_DISABLE_CONSOLE_CTRL_HANDLER'] = '1'

import json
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
from datetime import datetime
from typing import Any, Dict, List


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


# ========================================
# HELPER FUNCTIONS (from shoter.py boilerplate)
# ========================================

def load_config(path: str = "config.yaml") -> Dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        logging.error(f"Error: {path} not found.")
        sys.exit(1)
    except Exception as e:
        logging.error(f"Error parsing {path}: {e}")
        sys.exit(1)


def get_python_command() -> list:
    if not getattr(sys, 'frozen', False):
        return [sys.executable]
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
    env = os.environ.copy()
    if sys.platform.startswith('win'):
        try:
            import ctypes
            if hasattr(ctypes.windll.kernel32, 'SetDllDirectoryW'):
                ctypes.windll.kernel32.SetDllDirectoryW(None)
        except Exception:
            pass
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
                f"WAITING FOR AGENTS TO STOP: {still_running} still running "
                f"after {int(waited)}s. Will keep waiting..."
            )
            waited = 0.0
        time.sleep(poll_interval)
        waited += poll_interval


def start_agent(agent_name: str) -> bool:
    agent_dir = get_agent_directory(agent_name)
    script_path = get_agent_script_path(agent_name)
    if not os.path.exists(script_path):
        logging.error(f"Agent script not found: {script_path}")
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
        try:
            pid_path = os.path.join(agent_dir, "agent.pid")
            with open(pid_path, "w") as f:
                f.write(str(process.pid))
        except Exception as pid_err:
            logging.error(f"Failed to write PID file for target {agent_name}: {pid_err}")
        logging.info(f"Started agent '{agent_name}' with PID: {process.pid}")
        return True
    except Exception as e:
        logging.error(f"Failed to start agent '{agent_name}': {e}")
        return False


# PID Management
PID_FILE = "agent.pid"


def write_pid_file():
    try:
        with open(PID_FILE, "w") as f:
            f.write(str(os.getpid()))
    except Exception as e:
        logging.error(f"Failed to write PID file: {e}")


def remove_pid_file():
    for _attempt in range(5):
        try:
            if os.path.exists(PID_FILE):
                os.remove(PID_FILE)
            return
        except PermissionError:
            time.sleep(0.1)
        except Exception as e:
            logging.error(f"Failed to remove PID file: {e}")
            return


# ============================================================
# Playwright Step Interpreter
# ============================================================

_VALID_BROWSERS = ("chromium", "firefox", "webkit")
_VALID_WAIT_UNTIL = ("load", "domcontentloaded", "networkidle", "commit")
_VALID_WAIT_STATES = ("visible", "hidden", "attached", "detached")
# Steps that DO NOT need a selector to be present.
_NO_SELECTOR_ACTIONS = ("goto", "wait", "screenshot")


def _abs_under_script(path: str) -> str:
    """Resolve a (possibly relative) path under the agent's own directory."""
    if not path:
        return path
    return path if os.path.isabs(path) else os.path.join(script_dir, path)


def _truncate(text: str, limit: int = 200000) -> str:
    if text and len(text) > limit:
        return text[:limit] + "\n...[truncated]"
    return text


def _coerce_int(value: Any, default: int = 0) -> int:
    """Best-effort int coercion (handles ints, numeric strings, floats).

    The wrapped-tool config path can hand us an int (``hold_open_seconds=10``)
    or, on odd LLM phrasing, a string ("10" / "10.0"); never raise on a bad
    value — fall back to ``default`` so a malformed linger value cannot abort
    an otherwise-good browser run."""
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _find_shoter_template(explicit: str = "") -> str:
    """Locate the SHOTER agent template.

    Playwrighter runs from three different places — the template itself, a
    canvas session pool (``agents/pools/<session>/playwrighter_1/``) and a
    chat run (``<app>/Temp/mcp_agent_runs/playwrighter__.../``) — so the
    distance to ``agents/`` is NOT fixed. The chat-run case is why the first
    version failed: from ``<app>/Temp/mcp_agent_runs/x`` no ancestor
    directly contains ``shoter/``, only ``agents/shoter/``.

    Order: an explicit path from the step, then ``TLAMATINI_AGENTS_ROOT``,
    then a walk up testing BOTH ``<dir>/shoter`` and ``<dir>/agents/shoter``.
    """
    if explicit:
        candidate = os.path.join(explicit, "shoter.py")
        if os.path.isfile(candidate):
            return explicit
        nested = os.path.join(explicit, "shoter", "shoter.py")
        if os.path.isfile(nested):
            return os.path.dirname(nested)

    env_root = (os.environ.get("TLAMATINI_AGENTS_ROOT") or "").strip()
    if env_root:
        candidate = os.path.join(env_root, "shoter", "shoter.py")
        if os.path.isfile(candidate):
            return os.path.dirname(candidate)

    here = os.path.dirname(os.path.abspath(__file__))
    for _ in range(8):
        for relative in (("shoter", "shoter.py"),
                         ("agents", "shoter", "shoter.py"),
                         ("agent", "agents", "shoter", "shoter.py"),
                         ("Tlamatini", "agent", "agents", "shoter", "shoter.py")):
            candidate = os.path.join(here, *relative)
            if os.path.isfile(candidate):
                return os.path.dirname(candidate)
        parent = os.path.dirname(here)
        if parent == here:
            break
        here = parent
    return ""


def _run_shoter(target_dir: str, filename: str, all_screens: Any = True,
                explicit_template: str = "") -> str:
    """Take a FULL-DESKTOP photo with Tlamatini's Shoter agent.

    Never PIL. `PIL.ImageGrab` is forbidden in this codebase, and the reason
    is concrete: while tests grabbed their own shots, nobody exercised
    Shoter, so its missing ``all_screens`` went unnoticed and a two-monitor
    desktop was silently cropped to one. Using the agent IS the test of the
    agent.

    Returns the photo path, or "" if Shoter could not run — the caller
    records the miss rather than failing the browser run over a photo.
    """
    import shutil
    import tempfile

    template = _find_shoter_template(str(explicit_template or ""))
    if not template:
        logging.error("shoter step: could not locate the Shoter agent template")
        return ""

    os.makedirs(target_dir, exist_ok=True)
    runtime = tempfile.mkdtemp(prefix="pw_shoter_")
    try:
        for entry in os.listdir(template):
            src = os.path.join(template, entry)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(runtime, entry))

        wanted = str(all_screens).strip().lower() not in ("false", "0", "no", "")
        # `output_dir` + `filename` + `all_screens` are Shoter's real keys —
        # the same three the daily-test launcher writes. Forward slashes so a
        # Windows path never looks like a YAML escape.
        with open(os.path.join(runtime, "config.yaml"), "w",
                  encoding="utf-8", newline="\n") as fh:
            fh.write("output_dir: %s\n" % target_dir.replace("\\", "/"))
            fh.write("all_screens: %s\n" % ("true" if wanted else "false"))
            fh.write("filename: %s\n" % filename)
            fh.write("target_agents: []\n")

        # encoding=utf-8: Shoter prints emoji and the Windows codepage chokes.
        _run_bounded([sys.executable, "shoter.py"], cwd=runtime, timeout=90,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
        produced = os.path.join(target_dir, filename)
        if os.path.isfile(produced):
            logging.info(f"Shoter photo: {produced}")
            return produced
        logging.error("shoter step: Shoter produced no file at %s" % produced)
        return ""
    except Exception as exc:
        logging.error(f"shoter step failed: {exc}")
        return ""
    finally:
        shutil.rmtree(runtime, ignore_errors=True)


def _resolve_env_placeholders(step: Dict[str, Any]) -> Dict[str, Any]:
    """Replace every ``${ENV:NAME}`` in a step's string values.

    Returns a COPY, so whatever is logged, echoed into the INI_SECTION or
    persisted to config.yaml still shows ``${ENV:TLAMATINI_PASS}`` and never
    the password itself - a secret that reaches a log is already leaked.

    Deliberately written without ``re``: this module does not import it, and a
    helper whose only job is to keep a secret out of a file has no business
    adding an import to do it. Total by construction - an unset variable
    resolves to "" and any failure returns the step untouched, because a
    substitution helper must never be able to abort a browser run.
    """
    try:
        resolved = dict(step)
        for key, value in step.items():
            if not isinstance(value, str) or "${ENV:" not in value:
                continue
            out = value
            while "${ENV:" in out:
                head, rest = out.split("${ENV:", 1)
                if "}" not in rest:
                    break
                name, tail = rest.split("}", 1)
                out = head + os.environ.get(name.strip(), "") + tail
            resolved[key] = out
        return resolved
    except Exception:
        return step


def _run_one_step(page, step: Dict[str, Any], idx: int, default_timeout: int,
                  extracted: Dict[str, str], asserts: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Execute a single declarative step. Returns a per-step result dict.

    Never raises — a failed step is recorded with ``ok=False`` and the caller
    decides whether to keep going (we do, so the section + downstream still
    fire and a Forker can branch on the final status)."""
    # ${ENV:NAME} substitution (Angela, 2026-08-13). A credential must never be
    # typed into a config.yaml, a .flw, a chat prompt or a log - all of which
    # are stored, exported or echoed. A step may write ${ENV:TLAMATINI_PASS}
    # and the value is resolved HERE, from the environment the agent already
    # inherits, so the secret exists only in memory for the length of the fill.
    # Unset variables resolve to "" rather than raising: a login that silently
    # fails is debuggable, a crashed browser run is not.
    step = _resolve_env_placeholders(step)

    action = str(step.get("action", "")).strip().lower()
    selector = step.get("selector")
    timeout = int(step.get("timeout", 0) or 0) or default_timeout
    result: Dict[str, Any] = {"index": idx, "action": action, "ok": True}

    try:
        if action == "goto":
            url = step.get("url", "")
            if not url:
                raise ValueError("goto step requires a 'url'")
            wait_until = str(step.get("wait_until", "domcontentloaded"))
            if wait_until not in _VALID_WAIT_UNTIL:
                wait_until = "domcontentloaded"
            page.goto(url, wait_until=wait_until, timeout=timeout)
            result["url"] = url

        elif action == "click":
            page.click(selector, timeout=timeout)

        elif action == "dblclick":
            page.dblclick(selector, timeout=timeout)

        # ── Added 2026-08-12 (Angela) ─────────────────────────────────
        # Playwrighter could navigate and read TEXT, but it could not open a
        # context menu, could not drag anything, and could not tell you what
        # something LOOKS like. So a UI-consistency sweep of the canvas -
        # right-click an agent, open its dialog, measure the panel - was
        # impossible to express, and the work fell back to hand-written
        # Playwright. These three actions close that gap.
        elif action == "right_click":
            page.click(selector, button="right", timeout=timeout)

        elif action == "drag_to":
            target = step.get("target") or step.get("target_selector")
            if not target:
                raise ValueError("drag_to step requires a 'target' selector")
            source_loc = page.locator(selector).first
            target_loc = page.locator(target).first
            source_loc.wait_for(state="visible", timeout=timeout)
            source_loc.scroll_into_view_if_needed(timeout=timeout)
            # An explicit drop point matters on a canvas: dropping dead-centre
            # stacks every node on the same coordinates.
            pos = step.get("target_position")
            if isinstance(pos, dict) and "x" in pos and "y" in pos:
                source_loc.drag_to(
                    target_loc, timeout=timeout,
                    target_position={"x": float(pos["x"]), "y": float(pos["y"])})
            else:
                source_loc.drag_to(target_loc, timeout=timeout)
            result["target"] = target

        elif action == "evaluate":
            # Run page JS. Needed for dialogs that only exist during a live
            # runtime EVENT (a hypervisor alert, a notifier toast, an Asker
            # blocking a flow): there is no click path to them, so the only
            # honest way to inspect their chrome is to ask the page to paint
            # one with its OWN renderer. Also the only way to tear a modal
            # overlay down deterministically between steps.
            expression = step.get("expression") or step.get("script")
            if not expression:
                raise ValueError("evaluate step requires an 'expression'")
            value = (page.evaluate(str(expression), step["arg"])
                     if "arg" in step else page.evaluate(str(expression)))
            name = step.get("name")
            if name:
                extracted[str(name)] = ("" if value is None else str(value))
                result["name"] = str(name)
            result["value"] = value

        elif action == "shoter":
            # FULL-DESKTOP photo taken by Tlamatini's OWN Shoter agent.
            # Angela's standing rule: PIL.ImageGrab is forbidden, every
            # screenshot goes through Shoter — and `all_screens` matters,
            # because without it a two-monitor desktop silently loses half
            # the picture. Playwright's own `screenshot` only ever sees the
            # page, so a dialog that escaped the viewport, or the taskbar
            # clock that proves WHEN the shot was taken, could never appear.
            shot_dir = str(step.get("dir") or step.get("path") or "").strip()
            filename = str(step.get("filename") or f"shoter_{idx}.png").strip()
            if not shot_dir:
                raise ValueError("shoter step requires a 'dir'")
            shot_path = _run_shoter(shot_dir, filename,
                                    all_screens=step.get("all_screens", True),
                                    explicit_template=step.get("template_dir", ""))
            result["path"] = shot_path
            extracted[f"shot_{step.get('name') or idx}"] = shot_path
            if not shot_path:
                # A step that took NO photo must not report ok. The first
                # version returned "" and still logged "ok", i.e. a run with
                # zero evidence looked identical to a documented one - the
                # same untruthful-self-report class the Exec-Report verdict
                # engine exists to kill.
                raise RuntimeError(
                    "Shoter produced no photo (template not found or the "
                    "agent failed) - pass 'template_dir' or set "
                    "TLAMATINI_AGENTS_ROOT")

        elif action == "computed_style":
            # The measurement primitive. A screenshot proves a dialog RENDERED;
            # only the computed style proves it rendered with the right
            # identity - which is the whole point of a look-and-feel check.
            props = step.get("properties") or step.get("property") or [
                "backgroundColor", "color", "borderTopLeftRadius", "fontFamily",
            ]
            if isinstance(props, str):
                props = [p.strip() for p in props.split(",") if p.strip()]
            values = page.evaluate(
                """([sel, wanted]) => {
                    const el = document.querySelector(sel);
                    if (!el) return null;
                    const cs = getComputedStyle(el);
                    const out = {};
                    for (const p of wanted) out[p] = cs[p];
                    return out;
                }""", [selector, list(props)])
            if values is None:
                raise ValueError(f"computed_style: no element matched {selector!r}")
            name = str(step.get("name") or f"style_{idx}")
            for prop, value in values.items():
                extracted[f"{name}.{prop}"] = str(value)
            result["name"] = name
            result["style"] = values

        elif action == "fill":
            page.fill(selector, str(step.get("value", "")), timeout=timeout)

        elif action == "type":
            delay = int(step.get("delay", 0) or 0)
            page.type(selector, str(step.get("text", "")), delay=delay, timeout=timeout)

        elif action == "press":
            key = str(step.get("key", ""))
            if not key:
                raise ValueError("press step requires a 'key'")
            if selector:
                page.press(selector, key, timeout=timeout)
            else:
                page.keyboard.press(key)

        elif action == "select":
            page.select_option(selector, str(step.get("value", "")), timeout=timeout)

        elif action == "check":
            page.check(selector, timeout=timeout)

        elif action == "uncheck":
            page.uncheck(selector, timeout=timeout)

        elif action == "wait_for":
            state = str(step.get("state", "visible"))
            if state not in _VALID_WAIT_STATES:
                state = "visible"
            page.wait_for_selector(selector, state=state, timeout=timeout)

        elif action == "wait":
            ms = int(step.get("ms", 1000) or 0)
            page.wait_for_timeout(ms)
            result["ms"] = ms

        elif action == "extract_text":
            if selector:
                text = page.inner_text(selector, timeout=timeout)
            else:
                text = page.inner_text("body", timeout=timeout)
            text = _truncate((text or "").strip())
            name = str(step.get("name") or f"text_{idx}")
            extracted[name] = text
            result["name"] = name
            result["chars"] = len(text)

        elif action == "extract_attr":
            attr = str(step.get("attr", ""))
            if not attr:
                raise ValueError("extract_attr step requires an 'attr'")
            value = page.get_attribute(selector, attr, timeout=timeout) or ""
            name = str(step.get("name") or f"attr_{idx}")
            extracted[name] = value
            result["name"] = name
            result["attr"] = attr

        elif action == "screenshot":
            path = _abs_under_script(str(step.get("path") or f"playwrighter_step_{idx}.png"))
            full_page = bool(step.get("full_page", False))
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            page.screenshot(path=path, full_page=full_page)
            result["path"] = path

        elif action == "assert_visible":
            visible = page.is_visible(selector)
            asserts.append({"kind": "visible", "selector": selector, "passed": bool(visible)})
            result["passed"] = bool(visible)
            if not visible:
                result["ok"] = False

        elif action == "assert_text":
            contains = str(step.get("contains", ""))
            if selector:
                haystack = page.inner_text(selector, timeout=timeout)
            else:
                haystack = page.inner_text("body", timeout=timeout)
            passed = contains in (haystack or "")
            asserts.append({"kind": "text", "contains": contains, "passed": passed})
            result["passed"] = passed
            if not passed:
                result["ok"] = False

        elif action == "download":
            save_path = _abs_under_script(str(step.get("save_path") or ""))
            with page.expect_download(timeout=timeout) as dl_info:
                page.click(selector, timeout=timeout)
            download = dl_info.value
            if not save_path:
                save_path = _abs_under_script(download.suggested_filename)
            os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
            download.save_as(save_path)
            result["path"] = save_path

        else:
            raise ValueError(f"Unknown action: {action!r}")

        # Selector-requiring actions must actually have one.
        if action not in _NO_SELECTOR_ACTIONS and action in (
            "click", "dblclick", "fill", "type", "select", "check", "uncheck",
            "wait_for", "extract_attr", "assert_visible", "download",
            "right_click", "drag_to", "computed_style",
        ) and not selector:
            raise ValueError(f"{action} step requires a 'selector'")

    except Exception as e:
        result["ok"] = False
        result["error"] = str(e)
        logging.error(f"Step {idx} ({action}) failed: {e}")
    else:
        logging.info(f"Step {idx} ({action}) ok"
                     + (f" -> {result.get('name')}" if result.get('name') else ""))
    return result


def run_browser_flow(config: Dict) -> Dict[str, Any]:
    """Drive a browser through the configured steps. Returns a result dict
    with status, final_url, extracted values, per-step results and asserts."""
    out: Dict[str, Any] = {
        "start_url": config.get("start_url", ""),
        "final_url": "",
        "status": "ok",
        "steps_total": 0,
        "steps_run": 0,
        "assert_result": "n/a",
        "extracted": {},
        "step_results": [],
        "error": "",
    }

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        out["status"] = "error"
        out["error"] = ("Playwright is not installed. Install with: "
                        "pip install playwright && playwright install")
        logging.error(out["error"])
        return out

    browser_kind = str(config.get("browser", "chromium")).lower()
    if browser_kind not in _VALID_BROWSERS:
        browser_kind = "chromium"
    headless = bool(config.get("headless", True))
    default_timeout = int(config.get("timeout_ms", 30000) or 30000)
    nav_wait_until = str(config.get("nav_wait_until", "domcontentloaded"))
    if nav_wait_until not in _VALID_WAIT_UNTIL:
        nav_wait_until = "domcontentloaded"
    user_agent = str(config.get("user_agent", "") or "")
    vw = int(config.get("viewport_width", 1920) or 1920)
    vh = int(config.get("viewport_height", 1080) or 1080)
    storage_state_in = _abs_under_script(str(config.get("storage_state_in", "") or ""))
    storage_state_out = _abs_under_script(str(config.get("storage_state_out", "") or ""))
    start_url = str(config.get("start_url", "") or "")

    # "Hold open" linger: keep the browser visible AFTER the last step finishes
    # and BEFORE we tear it down, so a human can actually watch the result. This
    # is what makes an explicit "wait N seconds before closing the browser"
    # request real — without it the finally block closes the browser the instant
    # the final step returns. hold_open_seconds is the natural unit; hold_open_ms
    # is the finer-grained alias and wins when both are > 0. Honored regardless
    # of headless (harmless when headless=true).
    hold_open_ms = _coerce_int(config.get("hold_open_ms", 0))
    hold_open_seconds = _coerce_int(config.get("hold_open_seconds", 0))
    hold_open_total_ms = hold_open_ms if hold_open_ms > 0 else hold_open_seconds * 1000

    steps = config.get("steps") or []
    if not isinstance(steps, list):
        steps = []

    # Chat / wrapped-tool path: the LLM passes the whole script as a single
    # JSON string (``steps_json='[{...},{...}]'``) because the flat key=value
    # request grammar cannot express a list-of-dicts. When present it WINS
    # over the YAML ``steps`` (which is the canvas-friendly authoring form).
    steps_json = config.get("steps_json")
    if steps_json:
        try:
            parsed = json.loads(steps_json) if isinstance(steps_json, str) else steps_json
            if isinstance(parsed, list):
                steps = [s for s in parsed if isinstance(s, dict)]
                logging.info(f"Using steps_json ({len(steps)} steps) instead of config steps")
            else:
                logging.warning("steps_json did not decode to a list; ignoring it")
        except Exception as e:
            logging.warning(f"steps_json provided but failed to parse as JSON: {e}")

    # If there's a start_url and the first step isn't already a goto, prepend one.
    effective_steps: List[Dict[str, Any]] = []
    first_is_goto = bool(steps) and str(steps[0].get("action", "")).lower() == "goto"
    if start_url and not first_is_goto:
        effective_steps.append({"action": "goto", "url": start_url, "wait_until": nav_wait_until})
    effective_steps.extend(s for s in steps if isinstance(s, dict))
    out["steps_total"] = len(effective_steps)

    extracted: Dict[str, str] = {}
    asserts: List[Dict[str, Any]] = []

    try:
        with sync_playwright() as p:
            launcher = getattr(p, browser_kind)
            launch_args = {"headless": headless}
            if browser_kind == "chromium":
                launch_args["args"] = [
                    '--disable-blink-features=AutomationControlled',
                    '--no-first-run',
                    '--no-default-browser-check',
                ]
                # ── Added 2026-08-12 (Angela) ─────────────────────────
                # Prefer the REAL installed Chrome. Playwright's bundled
                # chromium build has to be downloaded separately
                # (`playwright install`), and on a machine that never ran
                # it every Playwrighter run died at launch with
                # "Executable doesn't exist at ...chromium-1234...". A
                # visible test the user is meant to WATCH should also run
                # in the browser she actually uses.
                #
                # `channel: ""` opts back into the bundled build, and an
                # unavailable channel falls back to it automatically - so
                # this can only ever add a way to start, never remove one.
                channel = str(config.get("browser_channel", "chrome") or "").strip()
                if channel:
                    try:
                        browser = launcher.launch(channel=channel, **launch_args)
                        logging.info(f"Launched the installed '{channel}' browser")
                    except Exception as exc:
                        logging.warning(
                            f"Channel '{channel}' unavailable ({str(exc)[:90]}); "
                            f"falling back to the bundled chromium")
                        browser = launcher.launch(**launch_args)
                else:
                    browser = launcher.launch(**launch_args)
            else:
                browser = launcher.launch(**launch_args)

            context_args: Dict[str, Any] = {"viewport": {"width": vw, "height": vh}}
            if user_agent:
                context_args["user_agent"] = user_agent
            if storage_state_in and os.path.exists(storage_state_in):
                context_args["storage_state"] = storage_state_in
                logging.info(f"Loaded storage_state from {storage_state_in}")

            context = browser.new_context(**context_args)
            page = context.new_page()

            try:
                for i, step in enumerate(effective_steps, 1):
                    res = _run_one_step(page, step, i, default_timeout, extracted, asserts)
                    out["step_results"].append(res)
                    out["steps_run"] += 1
                    if not res.get("ok") and res.get("error"):
                        # A hard error (not a soft assert) aborts the remaining
                        # steps but we still report + trigger downstream.
                        out["status"] = "error"
                        out["error"] = res.get("error", "")
                        break

                try:
                    out["final_url"] = page.url
                except Exception:
                    pass

                # Persist session if requested.
                if storage_state_out:
                    try:
                        os.makedirs(os.path.dirname(storage_state_out) or ".", exist_ok=True)
                        context.storage_state(path=storage_state_out)
                        logging.info(f"Saved storage_state to {storage_state_out}")
                    except Exception as ss_err:
                        logging.warning(f"Could not save storage_state: {ss_err}")

                # Hold the browser open for the configured linger so a human can
                # watch the final state before it closes. Runs on success OR a
                # mid-flow error (a failed run is still worth seeing), while the
                # page/browser are still alive — the very next thing the finally
                # block does is tear them down.
                if hold_open_total_ms > 0:
                    try:
                        logging.info(
                            f"Holding browser open for {hold_open_total_ms} ms "
                            f"before close (headless={headless})"
                        )
                        page.wait_for_timeout(hold_open_total_ms)
                    except Exception as hold_err:
                        logging.warning(f"hold-open wait interrupted: {hold_err}")
            finally:
                try:
                    context.close()
                except Exception:
                    pass
                browser.close()

    except Exception as e:
        out["status"] = "error"
        out["error"] = str(e)
        logging.error(f"Playwright run failed: {e}")

    out["extracted"] = extracted

    # Roll up assertion verdicts.
    if asserts:
        all_passed = all(a.get("passed") for a in asserts)
        out["assert_result"] = "pass" if all_passed else "fail"
        if not all_passed and out["status"] == "ok":
            out["status"] = "assert_failed"

    return out


def _build_section_body(result: Dict[str, Any]) -> str:
    """Compose the human-readable body stored under ``response_body``: the
    extracted key/values first, then a compact JSON of the per-step trace."""
    lines: List[str] = []
    extracted = result.get("extracted") or {}
    if extracted:
        lines.append("=== EXTRACTED ===")
        for name, value in extracted.items():
            lines.append(f"[{name}]")
            lines.append(value)
            lines.append("")
    if result.get("error"):
        lines.append(f"ERROR: {result['error']}")
        lines.append("")
    try:
        trace = json.dumps(result.get("step_results", []), ensure_ascii=False, indent=2, default=str)
    except Exception:
        trace = repr(result.get("step_results", []))
    lines.append("=== STEP TRACE ===")
    lines.append(trace)
    return _truncate("\n".join(lines), 256 * 1024)


def save_results(result: Dict[str, Any], output_file: str) -> str:
    """Save the run report to a file. Returns the absolute file path."""
    output_file = _abs_under_script(output_file)
    os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("=== PLAYWRIGHTER RESULTS ===\n")
        f.write(f"Start URL: {result.get('start_url', '')}\n")
        f.write(f"Final URL: {result.get('final_url', '')}\n")
        f.write(f"Status: {result.get('status', '')}\n")
        f.write(f"Steps run: {result.get('steps_run', 0)}/{result.get('steps_total', 0)}\n")
        f.write(f"Assert result: {result.get('assert_result', 'n/a')}\n")
        f.write(f"Timestamp: {timestamp}\n")
        f.write("=" * 60 + "\n\n")
        f.write(_build_section_body(result))
        f.write("\n")

    return os.path.abspath(output_file)


# ========================================
# MAIN
# ========================================

def main():
    config = load_config()

    write_pid_file()
    if _IS_REANIMATED:
        logging.info(f"REANIMATED {CURRENT_DIR_NAME} (resuming from pause)")
        logging.info("=" * 60)

    try:
        start_url = config.get('start_url', '')
        browser = config.get('browser', 'chromium')
        headless = config.get('headless', True)
        output_file = config.get('output_file', 'playwrighter_results.txt')
        target_agents = config.get('target_agents', []) or []

        logging.info("PLAYWRIGHTER AGENT STARTED")
        logging.info(f"Start URL: {start_url}")
        logging.info(f"Browser: {browser} (headless={headless})")
        logging.info(f"Steps: {len(config.get('steps') or [])}")
        logging.info(f"Targets: {target_agents}")
        logging.info("=" * 60)

        result = run_browser_flow(config)

        saved_path = save_results(result, output_file)
        logging.info(f"Results saved to: {saved_path}")
        logging.info(
            f"Run finished: status={result.get('status')} "
            f"steps={result.get('steps_run')}/{result.get('steps_total')} "
            f"assert={result.get('assert_result')}"
        )

        # Emit a single atomic INI_SECTION block for Parametrizer + Exec Report.
        body = _build_section_body(result)
        logging.info(
            "INI_SECTION_PLAYWRIGHTER<<<\n"
            f"start_url: {result.get('start_url', '')}\n"
            f"final_url: {result.get('final_url', '')}\n"
            f"status: {result.get('status', '')}\n"
            f"steps_run: {result.get('steps_run', 0)}\n"
            f"assert_result: {result.get('assert_result', 'n/a')}\n"
            f"\n"
            f"{body}\n"
            ">>>END_SECTION_PLAYWRIGHTER"
        )

        # Always trigger downstream agents (success OR failure) so flows can
        # route on the section's status / assert_result via Parametrizer.
        total_triggered = 0
        if target_agents:
            wait_for_agents_to_stop(target_agents)
            logging.info(f"Triggering {len(target_agents)} downstream agents...")
            for target in target_agents:
                if start_agent(target):
                    total_triggered += 1

        logging.info(f"Playwrighter agent finished. Triggered {total_triggered}/{len(target_agents)} agents.")

    except Exception as e:
        logging.error(f"Playwrighter agent error: {e}")
    finally:
        time.sleep(0.4)
        remove_pid_file()

    sys.exit(0)


if __name__ == "__main__":
    main()
