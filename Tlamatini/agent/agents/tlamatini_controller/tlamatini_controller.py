# ═══════════════════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
# Tlamatini-Controller Agent - controls Tlamatini's own chat page
# Action: read the steps -> ask the page to do them, one at a time -> read the result back
#         -> emit INI_SECTION_TLAMATINI_CONTROLLER -> trigger downstream
#
# HOW IT WORKS: a small driver inside the chat page clicks the real checkboxes, menus and
# buttons and reports what it reads back. This agent sends it one step, waits for the answer,
# and only then sends the next one: one thread, blocking, no parallel work.
# It runs only inside a running Tlamatini; anywhere else it refuses.

import os
import sys

# FIX: Disable Intel Fortran runtime Ctrl+C handler
os.environ['FOR_DISABLE_CONSOLE_CTRL_HANDLER'] = '1'

import json
import time
import yaml
import logging
import re
import subprocess
import urllib.request
import urllib.error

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

from typing import Any, Dict, List, Optional

# Temp/Templates policy: transient files live under <app>/Temp, never %TEMP%.
if (os.environ.get('TLAMATINI_TEMP') or '').strip():
    import tempfile as _tlt_tempfile
    _tlt_tempfile.tempdir = os.environ['TLAMATINI_TEMP'].strip()

# Set working directory to script location
try:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
except Exception as e:
    sys.stderr.write(f"Critical Error: Failed to set working directory: {e}\n")
    script_dir = os.getcwd()

# Flat sibling modules travel with the pool copy of this template.
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

# The step language, shared with the chat tool.
import controller_steps as steps_lang  # noqa: E402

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
            return yaml.safe_load(f) or {}
    except FileNotFoundError:
        logging.error(f"❌ Error: {path} not found.")
        sys.exit(1)
    except Exception as e:
        logging.error(f"❌ Error parsing {path}: {e}")
        sys.exit(1)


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
    system Python or a user-set ``PYTHON_HOME``. Only when the carried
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


# ─────────────────────────────────────────────────────────────────────────────
# Tlamatini-Controller proper
# ─────────────────────────────────────────────────────────────────────────────

# Both live only in the memory of the Tlamatini process and of the agents it starts.
# They are never written to disk, so another program cannot use this agent.
ENV_TOKEN = "TLAMATINI_CONTROLLER_TOKEN"
ENV_URL = "TLAMATINI_CONTROLLER_URL"

SECTION_FIELDS = (
    "action", "status", "success", "steps_total", "steps_done", "steps_skipped", "steps_failed",
    "steps_scheduled", "value", "credits_available", "model", "checkbox", "user", "page", "message",
)

NOT_TLAMATINI = ("Tlamatini-Controller works only inside a running Tlamatini, because it controls "
                 "Tlamatini's own page. This process was not started by Tlamatini.")


class PanelError(Exception):
    """A step the page or the hub refused, with a code the flow can read."""

    def __init__(self, code: str, message: str, data: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.code, self.data = code, data or {}


class PanelClient:
    """One blocking request at a time to the page hub of the Tlamatini that started us."""

    def __init__(self, config: Dict[str, Any]) -> None:
        self.token = os.environ.get(ENV_TOKEN, "").strip()
        self.url = os.environ.get(ENV_URL, "").strip().rstrip("/")
        self.ticket = str(config.get("ticket") or "").strip()
        self.target_user = str(config.get("target_user") or "").strip()
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def ready(self) -> bool:
        return bool(self.token and self.url)

    def ask(self, op: str, wait_seconds: float, **fields: Any) -> Dict[str, Any]:
        body = {"op": op, "ticket": self.ticket, "target_user": self.target_user, **fields}
        request = urllib.request.Request(
            self.url + "/agent/tlamatini_controller/api/", data=json.dumps(body).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json", "X-Tlamatini-Controller-Token": self.token})
        try:
            with self._opener.open(request, timeout=wait_seconds) as response:
                result = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            try:
                result = json.loads(exc.read().decode("utf-8"))
            except Exception:  # noqa: BLE001
                raise PanelError(f"http_{exc.code}", f"Tlamatini answered HTTP {exc.code}.") from None
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise PanelError("unreachable", f"Tlamatini did not answer: {exc}.") from None
        if not isinstance(result, dict):
            raise PanelError("bad_answer", "Tlamatini gave an answer I cannot read.")
        if not result.get("ok"):
            raise PanelError(str(result.get("code") or "failed"),
                             str(result.get("message") or "The page refused this step."), result)
        return result


def wait_for_page(client: PanelClient, config: Dict[str, Any]) -> Dict[str, Any]:
    """Block until the chat page of the right account is open, or give up with the reason."""
    limit = _seconds(config.get("page_wait_seconds"), 30.0, 0.0, 600.0)
    started, opened = time.time(), False
    while True:
        try:
            return client.ask("page", 15.0)
        except PanelError as exc:
            if exc.code != "no_page":
                raise
            if not opened and not client.ticket and _flag(config.get("open_page"), True):
                opened = True
                try:
                    client.ask("open_page", 15.0)
                    logging.info("🌐 No chat page was open, so I asked Tlamatini to open one.")
                except PanelError as nope:
                    logging.warning(f"⚠️ The chat page could not be opened: {nope}")
            if time.time() - started >= limit:
                raise
        time.sleep(0.5)


def _seconds(value: Any, default: float, low: float, high: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return min(max(number, low), high)


def _flag(value: Any, default: bool) -> bool:
    word = steps_lang.switch_word(value)
    return default if word not in ("on", "off") else word == "on"


# A condition may name something no step has read yet; the agent reads it first.
_READ_FIRST = {"usage": "read_usage", "checkbox": "get_checkbox", "model": "get_model"}


class Runner:
    """Runs the steps one after another, on this one thread, and remembers what was read."""

    def __init__(self, client: PanelClient, config: Dict[str, Any]) -> None:
        self.client = client
        self.step_timeout = _seconds(config.get("step_timeout_seconds"), 60.0, 5.0, 900.0)
        self.stop_on_error = _flag(config.get("stop_on_error"), True)
        self.variables: Dict[str, Any] = {}
        self.report: List[str] = []
        self.done = self.skipped = self.failed = self.scheduled = 0
        self.error_code = ""
        self.last: Dict[str, Any] = {}

    def _remember(self, verb: str, name: str, data: Dict[str, Any]) -> None:
        for key, value in (data.get("variables") or {}).items():
            self.variables[str(key).lower()] = value
        if data.get("value") not in (None, ""):
            self.variables["last.value"] = data["value"]
        if verb in ("set_checkbox", "get_checkbox"):
            self.last["checkbox"] = data.get("value")
        if verb in ("set_model", "get_model"):
            self.last["model"] = data.get("value")
        if data.get("value") not in (None, ""):
            self.last["value"] = data["value"]

    def _call(self, verb: str, name: str, value: Any) -> Dict[str, Any]:
        if verb == "wait":
            time.sleep(float(value))
            return {"message": f"Waited {value} s."}
        timeout = self.step_timeout
        if verb == "wait_idle" and value not in ("", None):
            timeout = max(timeout, float(value))
        result = self.client.ask("call", timeout + 15.0, action=verb, name=name, value=value, timeout=timeout)
        self._remember(verb, name, result)
        return result

    def _condition(self, step: Dict[str, Any]) -> bool:
        for variable in steps_lang.variables_used(step["if"]):
            kind, _, rest = variable.partition(".")
            if variable in self.variables or kind not in _READ_FIRST or not rest:
                continue
            logging.info(f"📊 The condition needs {variable}, so I read it first.")
            result = self._call(_READ_FIRST[kind], "" if kind == "usage" else rest.replace("_", " "), "")
            self.report.append(f"   · {result.get('message', '')}")
        holds, why = steps_lang.evaluate(step["if"], self.variables)
        logging.info(f"❓ {why}")
        self.report.append(f"   · {why}")
        return holds

    def run(self, steps: List[Dict[str, Any]]) -> None:
        for number, step in enumerate(steps, 1):
            text = steps_lang.describe(step)
            logging.info(f"▶️ Step {number}/{len(steps)}: {text}")
            try:
                if step["if"] and not self._condition(step):
                    self.skipped += 1
                    self.report.append(f"{number}. SKIPPED - {text}")
                    logging.info(f"⏭️ Step {number} not needed: its condition is false.")
                    continue
                name = steps_lang.substitute(step["name"], self.variables)
                value = steps_lang.substitute(step["value"], self.variables) \
                    if isinstance(step["value"], str) else step["value"]
                result = self._call(step["do"], name, value)
            except (PanelError, steps_lang.ConditionError) as exc:
                self.failed += 1
                self.error_code = self.error_code or getattr(exc, "code", "condition")
                self.report.append(f"{number}. FAILED - {text}: {exc}")
                self.last["message"] = str(exc)
                logging.warning(f"⚠️ Step {number} failed: {exc}")
                if self.stop_on_error:
                    left = len(steps) - number
                    if left:
                        self.report.append(f"   · I stopped here; {left} later step(s) were not run.")
                    return
                continue
            message = str(result.get("message") or "Done.")
            if result.get("scheduled"):
                self.scheduled += 1
                self.report.append(f"{number}. SCHEDULED - {message}")
            else:
                self.report.append(f"{number}. DONE - {message}")
            self.done += 1
            detail = str(result.get("detail") or "").strip()
            if detail:
                self.report.append("\n".join("   " + line for line in detail.splitlines()))
            logging.info(f"✅ Step {number}: {message}")


def outcome(runner: Runner) -> str:
    """The one status word of the whole run."""
    if not runner.failed:
        return "completed"
    if runner.done:
        return "partial"
    if runner.error_code == "operator_required":
        return "operator_required"
    if runner.error_code == "timeout":
        return "timeout"
    if runner.error_code in ("no_page", "ambiguous_user", "unknown_user", "bad_ticket", "refused"):
        return "refused"
    return "failed"


def _one_line(value: Any) -> str:
    return " ".join(str("" if value is None else value).split())


_SECTION_MARK = re.compile(r"(INI_SECTION_\w+)(<<<)|(>>>)(END_SECTION_\w+)")


def plain(text: str) -> str:
    """Text from the page or from another agent must never look like a result section."""
    return _SECTION_MARK.sub(lambda m: " ".join(part for part in m.groups() if part), str(text))


class _OnlyMySections(logging.Filter):
    """Parametrizer reads this log: only emit_section() may write the section marks."""

    def filter(self, record: logging.LogRecord) -> bool:
        if not getattr(record, "my_section", False):
            record.msg, record.args = plain(record.getMessage()), None
        return True


logging.getLogger().addFilter(_OnlyMySections())


def emit_section(fields: Dict[str, Any], body: str) -> None:
    header = "\n".join(f"{key}: {plain(_one_line(fields.get(key, '')))}" for key in SECTION_FIELDS)
    logging.info(f"INI_SECTION_TLAMATINI_CONTROLLER<<<\n{header}\n\n{plain(body)}\n"
                 ">>>END_SECTION_TLAMATINI_CONTROLLER", extra={"my_section": True})


def main():
    config = load_config()
    write_pid_file()
    if _IS_REANIMATED:
        logging.info(f"🔄 {CURRENT_DIR_NAME} REANIMATED (resuming from pause)")
        logging.info("=" * 60)
    exit_code = 0
    try:
        target_agents = config.get('target_agents', []) or []
        action = str(config.get('action') or 'run').strip() or 'run'
        logging.info("🎛️ TLAMATINI-CONTROLLER AGENT STARTED")
        logging.info(f"🎯 Targets: {target_agents}")

        fields: Dict[str, Any] = {key: "" for key in SECTION_FIELDS}
        fields.update(action=action, success=False, steps_total=0, steps_done=0, steps_skipped=0,
                      steps_failed=0, steps_scheduled=0)
        body = ""
        try:
            steps = steps_lang.plan(config)
            fields["steps_total"] = len(steps)
            client = PanelClient(config)
            if not client.ready():
                raise PanelError("refused", NOT_TLAMATINI)
            page = wait_for_page(client, config)
            fields["user"], fields["page"] = page.get("user", ""), page.get("page", "")
            logging.info(f"🪟 Controlling the chat page of {page.get('user', 'the signed-in user')}.")
            runner = Runner(client, config)
            runner.run(steps)
            status = outcome(runner)
            fields.update(status=status, success=status == "completed", steps_done=runner.done,
                          steps_skipped=runner.skipped, steps_failed=runner.failed,
                          steps_scheduled=runner.scheduled, value=runner.last.get("value", ""),
                          model=runner.last.get("model", ""), checkbox=runner.last.get("checkbox", ""),
                          credits_available=runner.variables.get("usage.credits_available", ""))
            fields["message"] = runner.last.get("message") or (
                f"{runner.done} step(s) done, {runner.skipped} not needed"
                + (f", {runner.scheduled} of them will run when this answer ends" if runner.scheduled else "") + ".")
            body = "\n".join(runner.report)
        except steps_lang.StepError as exc:
            fields.update(status="refused", message=str(exc))
            body = f"NOTHING WAS CHANGED. {exc}"
        except PanelError as exc:
            fields.update(status="refused", message=str(exc))
            body = f"NOTHING WAS CHANGED. {exc}"

        emit_section(fields, body)
        if fields["success"]:
            logging.info(f"✅ Tlamatini-Controller: {fields['message']}")
        elif not fields["steps_done"]:
            logging.error(f"❌ NOTHING DONE: {fields['message']}")
        else:
            logging.error(f"❌ Tlamatini-Controller: {fields['message']}")

        total_triggered = 0
        if target_agents:
            wait_for_agents_to_stop(target_agents)
            logging.info(f"🚀 Triggering {len(target_agents)} downstream agents...")
            for target in target_agents:
                if start_agent(target):
                    total_triggered += 1
        logging.info(f"🏁 Tlamatini-Controller agent finished. Triggered {total_triggered}/{len(target_agents)} agents.")
    except Exception as exc:  # noqa: BLE001
        exit_code = 1
        logging.exception(f"❌ Tlamatini-Controller stopped by an unexpected error: {exc}")
    finally:
        time.sleep(0.4)  # Keep LED green briefly
        remove_pid_file()

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
