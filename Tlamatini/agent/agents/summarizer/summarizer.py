# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
# Summarizer Agent - Log file monitoring and LLM-powered event detection
# Action: Started -> Continuously poll source agent logs -> Query LLM with system_prompt
#         -> Detect [EVENT_TRIGGERED] -> Start/restart target agents

import os
import sys

# FIX: Disable Intel Fortran runtime Ctrl+C handler
os.environ['FOR_DISABLE_CONSOLE_CTRL_HANDLER'] = '1'

import re
import time
import yaml
import json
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
import urllib.request
import urllib.error
from typing import Dict, List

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


def _load_config_file(path: str = "config.yaml") -> Dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        logging.error(f"Error: {path} not found.")
        sys.exit(1)
    except Exception as e:
        logging.error(f"Error parsing {path}: {e}")
        sys.exit(1)


def load_config(*args, **kwargs):
    """Apply Config -> Models choices while retaining explicit agent overrides."""
    import importlib.util as _model_import
    from pathlib import Path as _ModelPath
    config = _load_config_file(*args, **kwargs)
    here = _ModelPath(__file__).resolve()
    candidates = [here.parent / 'model_settings.py']
    candidates += [p / 'model_settings.py' for p in here.parents if p.name == 'agents']
    for shared in candidates:
        if shared.is_file():
            spec = _model_import.spec_from_file_location('tlamatini_model_settings', shared)
            module = _model_import.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module.resolve_agent_models('summarizer', config, agent_file=__file__)
    return config


def get_python_command() -> list:
    """
    Get the command to run a Python script.
    - In Dev: Use current sys.executable (handles venvs).
    - In Frozen (Windows): Check for bundled python.exe, else fallback to 'python'.
    - In Frozen (Unix): Fallback to 'python3'.
    """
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

    # Check if deployed in session: pools/<session_id>/<agent_dir>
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
# LLM Query
# ============================================================

# >>> SHARED MODEL WAIT HELPERS (keep byte-identical in every agent that asks a model) >>>
class _ModelAnswer:
    """What a model sends, read piece by piece.

    A slow model is never cut, not even after hours. Only silence counts: nothing received
    and, while Ollama runs on this computer, no work in Ollama either (loading a model or
    reading a long text is work). ``own`` is the silence somebody allowed, in seconds.
    Without it, the general entries of Tlamatini's config.json decide.
    """

    def __init__(self, request, own=None):
        import queue
        import threading
        self.status, self._request, self._response = 200, request, None
        try:
            own = float(own or 0)
        except (TypeError, ValueError):
            own = 0.0
        self._own = own if 0 < own < float('inf') else 0.0
        self._seen = self._ollama()
        self._quiet = self._own or self._entry('long_task_timeout_seconds', 1800.0)
        # Work on another computer cannot be seen from here.
        self._unseen = self._own or max(self._quiet, self._entry('command_timeout_seconds', 86400.0))
        self._step = min(15.0, max(0.25, self._quiet / 12.0))
        self.silence = self.passed = self._noted = 0.0
        self.received, self._closed, self._pieces = 0, False, queue.Queue()
        self._looked = self._clock()
        threading.Thread(target=self._read, name='model-answer', daemon=True).start()
        self._next('open')

    @staticmethod
    def _clock():
        import time
        return time.monotonic()

    @staticmethod
    def _entry(name, default):
        import json
        path = (os.environ.get('CONFIG_PATH') or '').strip()
        folder = os.path.dirname(os.path.abspath(__file__))
        try:
            while not path and os.path.dirname(folder) != folder:
                parent = os.path.dirname(folder)
                candidate = os.path.join(parent, 'config.json')
                if os.path.basename(folder).lower() == 'agents' and os.path.isfile(candidate):
                    path = candidate
                folder = parent
            with open(path, 'r', encoding='utf-8-sig') as stream:
                seconds = float(json.load(stream).get(name) or 0)
            return min(seconds, 604800.0) if seconds > 0 else default
        except Exception:
            return default

    def _ollama(self):
        """{process: (processor seconds, bytes)} of Ollama on this computer, or None."""
        try:
            import socket
            import urllib.parse
            import psutil
            host = (urllib.parse.urlsplit(self._request.full_url).hostname or '').lower()
            if host not in ('localhost', '127.0.0.1', '::1', '0.0.0.0', socket.gethostname().lower()):
                return None
            found = {}
            for program in psutil.process_iter(['name']):
                if 'llama' not in str(program.info.get('name') or '').lower():
                    continue
                try:
                    times = program.cpu_times()
                    moved = program.io_counters()
                    found[program.pid] = (times.user + times.system,
                                          moved.read_bytes + moved.write_bytes)
                except Exception:
                    continue
            return found or None
        except Exception:
            return None

    def _answers(self):
        """True while the computer of the model still accepts a connection."""
        try:
            import socket
            import urllib.parse
            place = urllib.parse.urlsplit(self._request.full_url)
            port = place.port or (443 if place.scheme == 'https' else 80)
            socket.create_connection((place.hostname, port), timeout=10).close()
            return True
        except Exception:
            return False

    def _read(self):
        import urllib.request
        try:
            with urllib.request.urlopen(self._request, timeout=None) as response:
                self._response = response
                self._pieces.put(('open', getattr(response, 'status', 200) or 200))
                lines = 0
                for line in (response if hasattr(response, '__iter__') else ()):
                    lines += 1
                    self._pieces.put(('piece', line))
                    if self._closed:
                        return
                if not lines:
                    for line in response.read().splitlines(True):
                        self._pieces.put(('piece', line))
            self._pieces.put(('end', None))
        except BaseException as problem:
            self._pieces.put(('problem', problem))

    def _next(self, wanted=None):
        import queue
        while True:
            try:
                kind, value = self._pieces.get(timeout=self._step)
            except queue.Empty:
                self._look()
                continue
            self.silence = 0.0
            if kind == 'problem':
                raise value
            if kind == 'open':
                self.status = value
                if wanted == 'open':
                    return None
                continue
            if kind == 'end':
                raise StopIteration
            self.received += len(value)
            self._look(piece=True)
            return value

    def _look(self, piece=False):
        """Count the silence, and end the wait only when there is too much of it."""
        now = self._clock()
        seconds, self.passed = now - self._looked, self.passed + now - self._looked
        if piece and self.passed - self._noted < 60:
            self._looked = now
            return
        before, self._seen, self._looked = self._seen, self._ollama(), now
        worked = piece
        if not piece and before and self._seen:
            part = max(seconds, 5.0) / 15.0
            worked = set(before) != set(self._seen) or any(
                sum(self._seen[pid][place] - before[pid][place] for pid in before) >= least * part
                for place, least in ((0, 0.10), (1, 65536)))
        if worked:
            self.silence = 0.0
            if self.passed - self._noted >= 60:
                self._noted = self.passed
                logging.info(f"⏳ The model is still working after {self.passed:.0f}s "
                             f"({self.received} bytes received).")
            return
        # After a longer gap the computer was asleep: that time counts for nothing.
        self.silence += min(seconds, 2 * self._step) if seconds <= 60 + 2 * self._step else 0.0
        limit = self._quiet
        if not self._seen and self.silence >= limit and self._answers():
            limit = self._unseen
        if self.silence >= limit:
            self.close()
            raise TimeoutError(f"the model sent nothing and did no work for {self.silence:.0f}s "
                               f"({limit:g}s limit)")

    def __iter__(self):
        return self

    def __next__(self):
        return self._next()

    def __enter__(self):
        return self

    def __exit__(self, *_problem):
        self.close()
        return False

    def read(self):
        return b''.join(self)

    def close(self):
        """Hang up: Ollama stops writing an answer that nobody reads."""
        self._closed = True
        try:
            import socket
            self._response.fp.raw._sock.shutdown(socket.SHUT_RDWR)
        except Exception:
            pass


def _model_record(request, own=None):
    """The last record of a ``"stream": true`` request, with the whole answer in it."""
    import json
    parts, record = [], None
    with _ModelAnswer(request, own) as answer:
        for line in answer:
            if not line.strip():
                continue
            record = json.loads(line.decode('utf-8', errors='replace'))
            if record.get('error'):
                raise RuntimeError(f"Ollama error: {record['error']}")
            message = record.get('message')
            text = message.get('content') if isinstance(message, dict) else record.get('response')
            parts.append(str(text or ''))
            if record.get('done'):
                break
    if record is None or not record.get('done', True):
        raise RuntimeError('The answer of the model ended too soon')
    return {**record, 'response': ''.join(parts)}


def _model_text(request, own=None):
    """The whole answer to a request that asks for ``"stream": true``."""
    return _model_record(request, own)['response']
# <<< SHARED MODEL WAIT HELPERS <<<


def query_ollama(host: str, model: str, system_prompt: str, context: str) -> str:
    """
    Send a prompt to an Ollama LLM with a system prompt and log content context,
    and return the full response text.
    """
    url = f"{host.rstrip('/')}/api/generate"
    full_prompt = f"{system_prompt}\n\n--- BEGIN LOG CONTENT ---\n{context}\n--- END LOG CONTENT ---"

    payload = json.dumps({
        "model": model,
        "prompt": full_prompt,
        "stream": True
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        return _model_text(req)
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8", errors="replace") if e.fp else ""
        raise RuntimeError(f"Ollama HTTP {e.code}: {error_body}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Cannot reach Ollama at {host}: {e.reason}") from e
    except TimeoutError as e:
        raise RuntimeError(f"Ollama gave up: {e}") from e


# ============================================================
# Log File Reading
# ============================================================

def get_source_log_path(source_agent: str) -> str:
    """Get the log file path for a source agent."""
    agent_dir = get_agent_directory(source_agent)
    # Log file name matches the directory name
    return os.path.join(agent_dir, f"{source_agent}.log")


def read_log_file(log_path: str) -> str:
    """Read the contents of a log file. Returns empty string if not found."""
    try:
        if os.path.exists(log_path):
            with open(log_path, "r", encoding="utf-8", errors="replace") as f:
                return f.read()
    except Exception as e:
        logging.error(f"Failed to read log file {log_path}: {e}")
    return ""


# ============================================================
# Event Detection
# ============================================================

EVENT_TRIGGERED_PATTERN = re.compile(r'\[EVENT_TRIGGERED\]', re.IGNORECASE)


def detect_event_triggered(llm_response: str) -> bool:
    """
    Check if the LLM response contains [EVENT_TRIGGERED].
    The system_prompt instructs the LLM to output outcome_word:[EVENT_TRIGGERED]
    when a positive event is detected, or outcome_word:[NONE] otherwise.
    We do NOT hardcode the outcome_word — only the bracket tag matters.
    """
    return bool(EVENT_TRIGGERED_PATTERN.search(llm_response))


# ============================================================
# Core Polling Logic
# ============================================================

def poll_source_agents(source_agents: List[str], system_prompt: str,
                       host: str, model: str, poll_interval: int) -> bool:
    """
    Continuously poll all source agent log files until at least one triggers
    a positive event via the LLM analysis.
    Returns True if any event was triggered.
    """
    # Track which source agents have already been fully checked with content
    checked_with_content = set()
    event_triggered = False

    logging.info(f"Polling {len(source_agents)} source agent(s) every {poll_interval}s...")

    while not event_triggered and len(checked_with_content) < len(source_agents):
        for source in source_agents:
            if source in checked_with_content:
                continue

            log_path = get_source_log_path(source)
            log_content = read_log_file(log_path)

            if not log_content.strip():
                logging.info(f"  [{source}] Log empty or not found, will retry...")
                continue

            logging.info(f"  [{source}] Log has {len(log_content)} chars, querying LLM...")

            try:
                llm_response = query_ollama(host, model, system_prompt, log_content)
            except RuntimeError as e:
                logging.error(f"  [{source}] LLM query failed: {e}")
                continue

            logging.info(
                f"INI_SECTION_SUMMARIZER<<<\n"
                f"model: {model}\n"
                f"source: {source}\n"
                f"\n"
                f"{llm_response}\n"
                f">>>END_SECTION_SUMMARIZER"
            )

            checked_with_content.add(source)

            if detect_event_triggered(llm_response):
                logging.info(f"  [{source}] [EVENT_TRIGGERED] detected!")
                event_triggered = True
                break
            else:
                logging.info(f"  [{source}] No event triggered ([NONE] or no match).")

        if not event_triggered and len(checked_with_content) < len(source_agents):
            logging.info(f"  Waiting {poll_interval}s before next poll cycle...")
            time.sleep(poll_interval)

    return event_triggered


def _build_default_oneshot_prompt(target_words: int) -> str:
    """Default summarization prompt used when the caller did not supply a
    `system_prompt` in one-shot mode. Tuned to be short, neutral, and to
    honor `target_words` when given without forcing it as a hard limit."""
    if target_words and target_words > 0:
        return (
            f"Summarize the following text in approximately {target_words} words. "
            "Preserve the central claim, named entities, and key technical details. "
            "Do not add facts that are not in the source. Output only the summary text."
        )
    return (
        "Summarize the following text concisely. Preserve the central claim, "
        "named entities, and key technical details. Do not add facts that are "
        "not in the source. Output only the summary text."
    )


def run_oneshot_summary(input_text: str, system_prompt: str, target_words: int,
                        host: str, model: str) -> str:
    """One-shot summarization path. Sends `input_text` directly to the LLM
    with the resolved system prompt and returns the summary string. Errors
    propagate as RuntimeError so the caller can decide how to surface them."""
    effective_prompt = (system_prompt or '').strip() or _build_default_oneshot_prompt(target_words)
    summary = query_ollama(host, model, effective_prompt, input_text)
    return summary


def main():
    config = load_config()

    # Write PID file immediately
    write_pid_file()
    if _IS_REANIMATED:
        logging.info(f"🔄 {CURRENT_DIR_NAME} REANIMATED (resuming from pause)")
        logging.info("=" * 60)

    try:
        source_agents = config.get('source_agents', []) or []
        system_prompt = config.get('system_prompt', '') or ''
        llm_config = config.get('llm', {}) or {}
        host = llm_config.get('host', 'http://localhost:11434')
        model = llm_config.get('model', 'llama3.1:8b')
        poll_interval = config.get('poll_interval', 5)
        target_agents = config.get('target_agents', []) or []
        input_text = (config.get('input_text', '') or '').strip()
        try:
            target_words = int(config.get('target_words', 0) or 0)
        except (TypeError, ValueError):
            target_words = 0

        logging.info("SUMMARIZER AGENT STARTED")
        logging.info(f"Source agents: {source_agents}")
        logging.info(f"Model: {model} @ {host}")
        logging.info(f"Poll interval: {poll_interval}s")
        logging.info(f"Targets: {target_agents}")
        logging.info(f"One-shot input_text length: {len(input_text)} chars; target_words={target_words}")
        logging.info("=" * 60)

        event_triggered = False

        # ── One-shot text mode ──────────────────────────────────────────
        # Triggered when the chat tool `chat_agent_summarize_text` (or any
        # caller) sets `input_text` and leaves `source_agents` empty. We
        # bypass the polling loop entirely and emit a single INI_SECTION
        # block so Parametrizer / Exec Report consume the result the same
        # way they consume a polling-mode summary.
        if input_text and not source_agents:
            try:
                summary = run_oneshot_summary(
                    input_text, system_prompt, target_words, host, model
                )
            except RuntimeError as exc:
                logging.error(f"One-shot summarization failed: {exc}")
                summary = ""

            logging.info(
                "INI_SECTION_SUMMARIZER<<<\n"
                f"model: {model}\n"
                "source: input_text\n"
                f"target_words: {target_words}\n"
                "\n"
                f"{summary}\n"
                ">>>END_SECTION_SUMMARIZER"
            )

            # In one-shot mode any non-empty summary counts as success and
            # downstream agents are triggered (mirrors the polling path's
            # behavior on [EVENT_TRIGGERED]).
            event_triggered = bool(summary.strip())
        elif not source_agents:
            logging.error(
                "No source_agents configured. Connect source agents on the canvas, "
                "or set `input_text` in config.yaml for one-shot mode."
            )
        elif not system_prompt.strip():
            logging.error("No system_prompt configured. Set the 'system_prompt' field in config.yaml.")
        else:
            # Poll source agent logs and detect events via LLM
            event_triggered = poll_source_agents(
                source_agents, system_prompt, host, model, poll_interval
            )

        if event_triggered:
            logging.info("[EVENT_TRIGGERED] detected — starting target agents...")
            total_triggered = 0
            if target_agents:
                wait_for_agents_to_stop(target_agents)
                logging.info(f"Triggering {len(target_agents)} downstream agents...")
                for target in target_agents:
                    if start_agent(target):
                        total_triggered += 1
            logging.info(f"Summarizer agent finished. Triggered {total_triggered}/{len(target_agents)} agents.")
        else:
            logging.info("All source agents checked. No events triggered.")
            logging.info("Summarizer agent finished. No downstream agents started.")

    except Exception as e:
        logging.error(f"Summarizer agent error: {e}")
    finally:
        # Keep LED green briefly for visual feedback
        time.sleep(0.4)
        remove_pid_file()

    sys.exit(0)


if __name__ == "__main__":
    main()
