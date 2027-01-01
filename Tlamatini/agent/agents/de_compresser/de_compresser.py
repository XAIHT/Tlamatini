# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
# De-Compresser Agent - Deterministic compression / decompression
#
# DECOMPRESS: input=<archive .gz|.7z|.zip|.tar.gz|.gz.tar>, output=<dir>
# COMPRESS:   input=<file or directory>,                    output=<archive .gz|.7z|.zip|.tar.gz>
#
# Password handling:
#   passwordless=true  -> no password
#   passwordless=false -> read password from environment variable DE_COMPRESSER_PWD
#                         (fail fast to end-stage if the env var is undefined)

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

import gzip
import shutil
import tarfile
import tempfile
import time
import yaml
import zipfile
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
from typing import Dict, List, Optional, Tuple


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

# Set by main(): the agent's own value, else the general entry in config.json.
_TIMEOUT = 1800.0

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


# ---------------------------------------------------------------------------
# Standard pool helpers (copied verbatim from shoter.py — DO NOT MODIFY)
# ---------------------------------------------------------------------------

def load_config(path: str = "config.yaml") -> Dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except FileNotFoundError:
        logging.error(f"❌ Error: {path} not found.")
        sys.exit(1)
    except Exception as e:
        logging.error(f"❌ Error parsing {path}: {e}")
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
    """Build environment for child processes with PYTHON_HOME from USER env vars on PATH."""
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
                f"❌ WAITING FOR AGENTS TO STOP: {still_running} still running "
                f"after {int(waited)}s. Will keep waiting..."
            )
            waited = 0.0

        time.sleep(poll_interval)
        waited += poll_interval


def start_agent(agent_name: str) -> bool:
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


# PID Management
PID_FILE = "agent.pid"


def write_pid_file():
    try:
        with open(PID_FILE, "w") as f:
            f.write(str(os.getpid()))
    except Exception as e:
        logging.error(f"❌ Failed to write PID file: {e}")


def remove_pid_file():
    for _ in range(5):
        try:
            if os.path.exists(PID_FILE):
                os.remove(PID_FILE)
            return
        except PermissionError:
            time.sleep(0.1)
        except Exception as e:
            logging.error(f"❌ Failed to remove PID file: {e}")
            return


# ---------------------------------------------------------------------------
# DE-COMPRESSER CORE
# ---------------------------------------------------------------------------

SUPPORTED_DECOMPRESS_EXTS = ('.gz.tar', '.tar.gz', '.gz', '.7z', '.zip')
SUPPORTED_COMPRESS_EXTS = ('.gz.tar', '.tar.gz', '.gz', '.7z', '.zip')
PWD_ENV_VAR = 'DE_COMPRESSER_PWD'


def detect_extension(path: str) -> str:
    """Return the longest recognized extension for `path`.

    The order in SUPPORTED_DECOMPRESS_EXTS deliberately puts compound
    extensions (.gz.tar / .tar.gz) before the single .gz suffix so that
    'archive.tar.gz' resolves to '.tar.gz' and not '.gz'.
    """
    lower = path.lower()
    for ext in SUPPORTED_DECOMPRESS_EXTS:
        if lower.endswith(ext):
            return ext
    return ''


def resolve_password(passwordless: bool) -> Tuple[Optional[str], Optional[str]]:
    """Return (password, error_message).

    - If passwordless is True the password is None and there is no error.
    - If passwordless is False the password is read from DE_COMPRESSER_PWD.
      A missing env var produces (None, error_message).
    """
    if passwordless:
        return None, None
    password = os.environ.get(PWD_ENV_VAR)
    if not password:
        return None, (
            f"Environment variable '{PWD_ENV_VAR}' is not defined; cannot "
            f"obtain password (passwordless=false)."
        )
    return password, None


def ensure_writable_directory(path: str) -> Optional[str]:
    """Validate that `path` is a directory that exists and is writable."""
    if not path:
        return "'output' is empty; expected a directory path."
    if os.path.exists(path):
        if not os.path.isdir(path):
            return f"'output' exists but is not a directory: {path}"
    else:
        try:
            os.makedirs(path, exist_ok=True)
        except Exception as exc:
            return f"Failed to create output directory '{path}': {exc}"
    if not os.access(path, os.W_OK):
        return f"No write permission on output directory: {path}"
    return None


def ensure_input_exists(path: str) -> Optional[str]:
    if not path:
        return "'input' is empty; expected a file or directory path."
    if not os.path.exists(path):
        return f"'input' does not exist: {path}"
    return None


# ---------- Decompression primitives ------------------------------------------------

def decompress_gz(src_file: str, dest_dir: str, password: Optional[str]) -> str:
    """Decompress a single .gz file into dest_dir. .gz has no native password.

    If a password is supplied (passwordless=false) we honor it by treating
    the .gz file as PASSWORD-WRAPPED: the agent expects the .gz body to be
    a gzip stream itself. Standard GNU Zip has no native encryption layer,
    so when a password is supplied we route through 7-Zip's `7z` CLI when
    available (it can handle gzip + password-wrapped archives). When 7z is
    not on PATH we fall back to the standard gzip module and log a warning
    so the operator knows the password was ignored.
    """
    base = os.path.basename(src_file)
    if base.lower().endswith('.gz'):
        target_name = base[:-3]
    else:
        target_name = base + '.out'
    dest_path = os.path.join(dest_dir, target_name)

    if password:
        if _seven_zip_available():
            _seven_zip_extract(src_file, dest_dir, password)
            return dest_path
        logging.warning(
            "⚠️ Password supplied for .gz but the GNU Zip format has no native "
            "encryption and the 7z CLI is unavailable; decompressing without a "
            "password using the gzip module."
        )

    with gzip.open(src_file, 'rb') as src, open(dest_path, 'wb') as dst:
        shutil.copyfileobj(src, dst)
    return dest_path


def _safe_tar_extractall(tar: tarfile.TarFile, dest_dir: str) -> None:
    """Extract tar members without path traversal (requires Python 3.12+)."""
    os.makedirs(dest_dir, exist_ok=True)
    for member in tar.getmembers():
        tar.extract(member, path=dest_dir, filter='data')


def _safe_zip_extractall(zf: zipfile.ZipFile, dest_dir: str,
                         pwd: Optional[bytes] = None) -> None:
    """Extract zip members, rejecting path-traversal entries."""
    dest = os.path.realpath(dest_dir)
    os.makedirs(dest, exist_ok=True)
    for info in zf.infolist():
        target = os.path.realpath(os.path.join(dest, info.filename))
        if not (target == dest or target.startswith(dest + os.sep)):
            raise zipfile.BadZipFile(
                f"Blocked path traversal in zip member: {info.filename}"
            )
        zf.extract(info, dest_dir, pwd=pwd)


def decompress_zip(src_file: str, dest_dir: str, password: Optional[str]) -> List[str]:
    """Universal ZIP decompression using the stdlib zipfile module."""
    pwd_bytes = password.encode('utf-8') if password else None
    with zipfile.ZipFile(src_file, 'r') as zf:
        _safe_zip_extractall(zf, dest_dir, pwd=pwd_bytes)
        return [os.path.join(dest_dir, info.filename) for info in zf.infolist()]


def decompress_seven_zip(src_file: str, dest_dir: str, password: Optional[str]) -> List[str]:
    """Decompress .7z using the 7z CLI (preferred) or py7zr (fallback)."""
    if _seven_zip_available():
        _seven_zip_extract(src_file, dest_dir, password)
        # Best-effort listing of what was emitted into dest_dir
        return [os.path.join(dest_dir, name) for name in os.listdir(dest_dir)]

    try:
        import py7zr  # type: ignore
    except ImportError:
        raise RuntimeError(
            "Neither the 7z CLI nor the 'py7zr' Python module is available; "
            "cannot decompress .7z archives."
        )
    with py7zr.SevenZipFile(src_file, mode='r', password=password) as archive:
        dest = os.path.realpath(dest_dir)
        os.makedirs(dest, exist_ok=True)
        for name in archive.getnames():
            target = os.path.realpath(os.path.join(dest, name))
            if not (target == dest or target.startswith(dest + os.sep)):
                raise RuntimeError(
                    f"Blocked path traversal in 7z member: {name}"
                )
        archive.extractall(path=dest_dir)  # nosec B202 — members validated above
        return [os.path.join(dest_dir, n) for n in archive.getnames()]


def decompress_tar_gz(src_file: str, dest_dir: str, password: Optional[str]) -> List[str]:
    """For .tar.gz / .gz.tar: first decompress the gz stream into a temp .tar,
    then untar into dest_dir. tar itself has no native password layer; a
    supplied password is honored by routing through 7z when available.
    """
    if password and _seven_zip_available():
        _seven_zip_extract(src_file, dest_dir, password)
        return [os.path.join(dest_dir, name) for name in os.listdir(dest_dir)]

    with tempfile.NamedTemporaryFile(suffix='.tar', delete=False) as tmp:
        tmp_path = tmp.name

    try:
        with gzip.open(src_file, 'rb') as src, open(tmp_path, 'wb') as dst:
            shutil.copyfileobj(src, dst)

        extracted: List[str] = []
        with tarfile.open(tmp_path, 'r:') as tar:
            _safe_tar_extractall(tar, dest_dir)
            extracted = [os.path.join(dest_dir, m.name) for m in tar.getmembers()]
        return extracted
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


def _seven_zip_available() -> bool:
    return shutil.which('7z') is not None or shutil.which('7z.exe') is not None


def _seven_zip_extract(src_file: str, dest_dir: str, password: Optional[str]) -> None:
    cmd = ['7z', 'x', src_file, f'-o{dest_dir}', '-y']
    if password:
        cmd.append(f'-p{password}')
    try:
        result = _run_bounded(cmd, capture_output=True, text=True,
                                stdin=subprocess.DEVNULL, timeout=_TIMEOUT)
    except subprocess.TimeoutExpired as expired:
        partial = _partial_output(expired)
        if partial:
            logging.warning(f"Output before the limit:\n{partial}")
        # An encrypted archive prompts for a password on stdin; with no timeout the 7z
        # child blocks FOREVER, and because this runs before the end-stage the flow's
        # target_agents never fire (permanent stall). Bound it + feed EOF so it can't
        # wait on stdin, and convert to the SAME RuntimeError the caller already handles
        # so the end-stage still triggers downstream. (2026-07-11 re-audit, [9])
        raise RuntimeError(
            f"7z extraction timed out ({_TIMEOUT:g}s limit; likely an encrypted archive waiting "
            "on a password, or a corrupt / zip-bomb input)."
        ) from None
    if result.returncode != 0:
        err = result.stderr or result.stdout
        raise RuntimeError(f"7z extraction failed: {err.strip()}")


def _seven_zip_create(src_path: str, dest_file: str, password: Optional[str], archive_type: str) -> None:
    """Use the 7z CLI to CREATE an archive. archive_type ∈ {7z, zip, gzip, tar}."""
    cmd = ['7z', 'a', f'-t{archive_type}', dest_file, src_path, '-y']
    if password:
        cmd.append(f'-p{password}')
        if archive_type in ('7z', 'zip'):
            cmd.append('-mhe=on')
    try:
        result = _run_bounded(cmd, capture_output=True, text=True,
                                stdin=subprocess.DEVNULL, timeout=_TIMEOUT)
    except subprocess.TimeoutExpired as expired:
        partial = _partial_output(expired)
        if partial:
            logging.warning(f"Output before the limit:\n{partial}")
        # Bound + EOF-feed 7z so it can't block forever on a stdin prompt; convert to
        # the RuntimeError the caller handles so the end-stage still fires. (re-audit [9])
        raise RuntimeError(
            f"7z archive creation timed out ({_TIMEOUT:g}s limit; 7z waiting on stdin, or a "
            "pathological input)."
        ) from None
    if result.returncode != 0:
        err = result.stderr or result.stdout
        raise RuntimeError(f"7z archive creation failed: {err.strip()}")


# ---------- Compression primitives --------------------------------------------------

def compress_gz(src_path: str, dest_file: str, password: Optional[str]) -> None:
    """Compress a single FILE into a gzip stream. .gz has no native password.

    If a password is provided we route through 7z when available; otherwise
    we use the stdlib gzip module and log that the password was ignored.
    """
    if not os.path.isfile(src_path):
        raise RuntimeError(f".gz output requires `input` to be a FILE (got: {src_path})")

    if password:
        if _seven_zip_available():
            _seven_zip_create(src_path, dest_file, password, 'gzip')
            return
        logging.warning(
            "⚠️ Password supplied for .gz output but GNU Zip has no native "
            "encryption and the 7z CLI is unavailable; compressing without "
            "a password using the gzip module."
        )

    with open(src_path, 'rb') as src, gzip.open(dest_file, 'wb') as dst:
        shutil.copyfileobj(src, dst)


def compress_zip(src_path: str, dest_file: str, password: Optional[str]) -> None:
    """Universal ZIP creation. Password-protected ZIP is delegated to 7z so
    we get AES-encrypted entries; without 7z we fall back to a plain
    (unencrypted) ZIP via the stdlib zipfile module.
    """
    if password and _seven_zip_available():
        _seven_zip_create(src_path, dest_file, password, 'zip')
        return

    if password:
        logging.warning(
            "⚠️ Password supplied for .zip output but the 7z CLI is unavailable; "
            "the stdlib zipfile module cannot write encrypted entries. Creating "
            "an UNENCRYPTED zip."
        )

    with zipfile.ZipFile(dest_file, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        if os.path.isfile(src_path):
            zf.write(src_path, arcname=os.path.basename(src_path))
        else:
            base = os.path.basename(os.path.normpath(src_path))
            for root, _dirs, files in os.walk(src_path):
                for name in files:
                    abs_path = os.path.join(root, name)
                    rel_path = os.path.relpath(abs_path, src_path)
                    zf.write(abs_path, arcname=os.path.join(base, rel_path))


def compress_seven_zip(src_path: str, dest_file: str, password: Optional[str]) -> None:
    """Create a .7z archive. Prefer the 7z CLI; fall back to py7zr."""
    if _seven_zip_available():
        _seven_zip_create(src_path, dest_file, password, '7z')
        return

    try:
        import py7zr  # type: ignore
    except ImportError:
        raise RuntimeError(
            "Neither the 7z CLI nor the 'py7zr' Python module is available; "
            "cannot create .7z archives."
        )
    with py7zr.SevenZipFile(dest_file, mode='w', password=password) as archive:
        if os.path.isfile(src_path):
            archive.write(src_path, arcname=os.path.basename(src_path))
        else:
            archive.writeall(src_path, arcname=os.path.basename(os.path.normpath(src_path)))


def compress_tar_gz(src_path: str, dest_file: str, password: Optional[str]) -> None:
    """Create a .tar.gz (or .gz.tar) archive. Password handling via 7z when
    available; otherwise an unencrypted .tar.gz via the stdlib tarfile.
    """
    if password and _seven_zip_available():
        # 7z does not write .tar.gz in a single shot — we build the .tar
        # first and let 7z gzip it with the password.
        with tempfile.NamedTemporaryFile(suffix='.tar', delete=False) as tmp:
            tmp_tar = tmp.name
        try:
            with tarfile.open(tmp_tar, 'w:') as tar:
                arcname = os.path.basename(os.path.normpath(src_path))
                tar.add(src_path, arcname=arcname)
            _seven_zip_create(tmp_tar, dest_file, password, 'gzip')
        finally:
            try:
                os.remove(tmp_tar)
            except OSError:
                pass
        return

    if password:
        logging.warning(
            "⚠️ Password supplied for .tar.gz output but the 7z CLI is "
            "unavailable; tar/gz has no native encryption layer in the "
            "stdlib. Creating an UNENCRYPTED .tar.gz."
        )

    with tarfile.open(dest_file, 'w:gz') as tar:
        arcname = os.path.basename(os.path.normpath(src_path))
        tar.add(src_path, arcname=arcname)


# ---------- Stage dispatcher --------------------------------------------------------

def run_decompression(input_path: str, output_dir: str, ext: str, password: Optional[str]) -> Tuple[bool, str]:
    try:
        if ext == '.gz':
            dest_path = decompress_gz(input_path, output_dir, password)
            return True, f"Decompressed (.gz) to {dest_path}"
        if ext == '.7z':
            files = decompress_seven_zip(input_path, output_dir, password)
            return True, f"Decompressed (.7z) {len(files)} entries to {output_dir}"
        if ext == '.zip':
            files = decompress_zip(input_path, output_dir, password)
            return True, f"Decompressed (.zip) {len(files)} entries to {output_dir}"
        if ext in ('.tar.gz', '.gz.tar'):
            files = decompress_tar_gz(input_path, output_dir, password)
            return True, f"Decompressed ({ext}) {len(files)} entries to {output_dir}"
    except Exception as exc:
        return False, f"Decompression failure ({ext}): {exc}"
    return False, f"Unsupported decompression extension: {ext}"


def run_compression(input_path: str, output_file: str, ext: str, password: Optional[str]) -> Tuple[bool, str]:
    try:
        if ext == '.gz':
            compress_gz(input_path, output_file, password)
            return True, f"Compressed (.gz) to {output_file}"
        if ext == '.7z':
            compress_seven_zip(input_path, output_file, password)
            return True, f"Compressed (.7z) to {output_file}"
        if ext == '.zip':
            compress_zip(input_path, output_file, password)
            return True, f"Compressed (.zip) to {output_file}"
        if ext in ('.tar.gz', '.gz.tar'):
            compress_tar_gz(input_path, output_file, password)
            return True, f"Compressed ({ext}) to {output_file}"
    except Exception as exc:
        return False, f"Compression failure ({ext}): {exc}"
    return False, f"Unsupported compression extension: {ext}"


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    config = load_config()
    global _TIMEOUT
    _TIMEOUT = _shared_limit(config.get('command_timeout_seconds'), 'long_task_timeout_seconds', 1800)

    # Write PID file immediately
    write_pid_file()
    if _IS_REANIMATED:
        logging.info(f"🔄 {CURRENT_DIR_NAME} REANIMATED (resuming from pause)")
        logging.info("=" * 60)

    try:
        input_path = str(config.get('input') or '').strip()
        output_path = str(config.get('output') or '').strip()
        passwordless = bool(config.get('passwordless', True))
        target_agents = config.get('target_agents', []) or []

        logging.info("📦 DE-COMPRESSER AGENT STARTED")
        logging.info(f"📥 Input:        {input_path or '<empty>'}")
        logging.info(f"📤 Output:       {output_path or '<empty>'}")
        logging.info(f"🔑 Passwordless: {passwordless}")
        logging.info(f"🎯 Targets:      {target_agents}")

        operation = ''
        ext = ''
        success = False
        message = ''

        # ── Stage A: classify input + extension ─────────────────────────────
        input_err = ensure_input_exists(input_path)
        if input_err:
            logging.error(f"❌ {input_err}")
        else:
            input_ext = detect_extension(input_path)
            output_ext = detect_extension(output_path)

            if os.path.isfile(input_path) and input_ext in SUPPORTED_DECOMPRESS_EXTS:
                operation = 'decompress'
                ext = input_ext
            elif output_ext in SUPPORTED_COMPRESS_EXTS:
                operation = 'compress'
                ext = output_ext
            else:
                logging.error(
                    "❌ Cannot determine operation: input extension "
                    f"'{input_ext or '<none>'}' is not a recognized archive type "
                    f"and output extension '{output_ext or '<none>'}' is not "
                    "either. Supported: .gz, .7z, .zip, .tar.gz, .gz.tar."
                )

            if operation:
                # ── Stage B: password resolution ────────────────────────────
                password, pw_err = resolve_password(passwordless)
                if pw_err:
                    logging.error(f"❌ {pw_err}")
                else:
                    # ── Stage C: output validation ──────────────────────────
                    if operation == 'decompress':
                        output_err = ensure_writable_directory(output_path)
                        if output_err:
                            logging.error(f"❌ {output_err}")
                        else:
                            logging.info(
                                f"➡️  Decompressing '{input_path}' ({ext}) into "
                                f"'{output_path}'..."
                            )
                            success, message = run_decompression(
                                input_path, output_path, ext, password
                            )
                    else:  # compress
                        # The output is a FILE; the PARENT directory must be writable.
                        parent_dir = os.path.dirname(os.path.abspath(output_path))
                        output_err = ensure_writable_directory(parent_dir)
                        if output_err:
                            logging.error(f"❌ {output_err}")
                        else:
                            logging.info(
                                f"➡️  Compressing '{input_path}' into "
                                f"'{output_path}' ({ext})..."
                            )
                            success, message = run_compression(
                                input_path, output_path, ext, password
                            )

                    if success:
                        logging.info(f"✅ {message}")
                    else:
                        logging.error(f"❌ {message}")

        # Emit one Parametrizer-compatible block so downstream agents and the
        # Multi-Turn LLM can consume the outcome verbatim. Single atomic
        # logging.info() call — never split.
        logging.info(
            "INI_SECTION_DE_COMPRESSER<<<\n"
            f"operation: {operation or 'none'}\n"
            f"extension: {ext or 'none'}\n"
            f"input: {input_path}\n"
            f"output: {output_path}\n"
            f"passwordless: {str(passwordless).lower()}\n"
            f"success: {str(success).lower()}\n\n"
            f"{message or 'No operation performed.'}\n"
            ">>>END_SECTION_DE_COMPRESSER"
        )

        # ── End stage: always trigger target_agents ─────────────────────────
        total_triggered = 0
        if target_agents:
            wait_for_agents_to_stop(target_agents)
            logging.info(f"🚀 Triggering {len(target_agents)} downstream agents...")
            for target in target_agents:
                if start_agent(target):
                    total_triggered += 1

        logging.info(
            f"🏁 De-Compresser agent finished. Triggered "
            f"{total_triggered}/{len(target_agents)} agents."
        )

    finally:
        time.sleep(0.4)
        remove_pid_file()

    sys.exit(0)


if __name__ == "__main__":
    main()
