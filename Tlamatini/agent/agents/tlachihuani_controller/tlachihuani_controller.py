# ═══════════════════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
# Tlachihuani-Controller Agent - explains and controls Tlachihuani on this computer
# Action: read the steps -> do them one at a time -> read the real state back
#         -> emit INI_SECTION_TLACHIHUANI_CONTROLLER -> trigger downstream
#
# HOW IT WORKS: Tlachihuani describes itself through one small program (its "door"), so a new
# sign or function can be used here without changing this agent. With an older Tlachihuani the
# agent uses what that version already offers and says plainly what needs an update.
# It never sees keys or passwords, never gives itself access and never edits Tlachihuani's files.

import os
import sys

# FIX: Disable Intel Fortran runtime Ctrl+C handler
os.environ['FOR_DISABLE_CONSOLE_CTRL_HANDLER'] = '1'

import base64
import hashlib
import hmac
import json
import time
import yaml
import logging
import re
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

# The step language, shared with the chat tool, and the parts that do the work.
import tlachihuani_client as client  # noqa: E402
import tlachihuani_gestures as gestures  # noqa: E402
import tlachihuani_pills as pills  # noqa: E402
import tlachihuani_steps as steps_lang  # noqa: E402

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
# Tlachihuani-Controller proper
# ─────────────────────────────────────────────────────────────────────────────

# Lives only in the memory of the Tlamatini process and of the agents it starts, so a ticket
# (who asks, from where, and which steps were approved) cannot be written into a flow by hand.
ENV_TOKEN = "TLAMATINI_CONTROLLER_TOKEN"
EDITION_LANGUAGE = "en"
KNOWLEDGE = os.path.join(script_dir, "knowledge")

SECTION_FIELDS = (
    "action", "status", "success", "steps_total", "steps_done", "steps_skipped", "steps_failed",
    "ability", "value", "state", "changed", "next_step", "gesture_id", "gesture_name", "flow_path",
    "run_id", "tlachihuani_version", "catalog", "message",
)
STATUSES = ("not_installed", "not_running", "needs_newer", "person_needed", "denied", "refused", "timeout")
RELEASES = "https://github.com/XAIHT/Tlachihuani/releases"
GUIDE_PAGE = "https://xaiht.org/guide"

# Where the person finds the same thing in Tlachihuani's own windows.
BY_HAND = {
    "xt.open": "XT → Show panel",
    "services.stop_all": "XT → Stop Services", "services.start_all": "XT → Start Services",
    "phone.links": "XT → Show panel → Services… → xaiht.org",
    "phone.account.disconnect": "XT → Show panel → Services… → xaiht.org → Disconnect",
    "phone.device.remove": "XT → Remote-Controller… → Access",
    "phone.accounts.erase": "XT → Show panel → Services… → xaiht.org → Accounts… → Erase old accounts…",
    "handgi.signs.list": "HandGI → Gestures → Statics", "handgi.sign.set": "HandGI → Gestures → Statics, the list beside the sign",
    "handgi.sign.switch": "HandGI → Gestures → Statics, the switch of the sign",
    "handgi.sign.tune": "HandGI → Gestures → Statics, the settings button of the sign",
    "handgi.gestures.list": "HandGI → Gestures → Dynamics", "handgi.gesture.read": "HandGI → Gestures → Dynamics → Edit",
    "handgi.gesture.switch": "HandGI → Gestures → Dynamics, the switch of the gesture",
    "handgi.gesture.change": "HandGI → Gestures → Dynamics → Edit", "handgi.gesture.motion": "HandGI → Gestures → Dynamics → Edit, the movement settings of the sign",
    "handgi.gesture.rename": "HandGI → Gestures → Dynamics → Edit", "handgi.gesture.duplicate": "HandGI → Gestures → Dynamics → Duplicate",
    "handgi.gesture.preset": "HandGI → Gestures → Dynamics → ⋯ → Add preset", "handgi.gesture.import": "HandGI → Gestures → Dynamics → ⋯ → Import gesture…",
    "handgi.gesture.export": "HandGI → Gestures → Dynamics → ⋯ → Export selected gesture…",
    "handgi.gesture.delete": "HandGI → Gestures → Dynamics → Delete", "handgi.practice": "HandGI → Gestures → Dynamics → Practice",
    "handgi.last_signs": "HandGI → Try it → Last signs", "handgi.settings.list": "HandGI → Camera", "handgi.setting.set": "HandGI → Camera",
    "flows.list": "XT → Flow Pills…", "flows.run": "XT → Flow Pills…, choose the flow and press Run (F5)",
    "flows.run.pause": "Flow Pills → Pause", "flows.run.resume": "Flow Pills → Resume", "flows.run.stop": "Flow Pills → Stop (Shift+F5)",
    "flows.run.answer": "the Reply bar of Flow Pills", "flows.limit.set": "the file FlowPills\\settings.json, explained in the flows guide",
}
_XT_BUTTONS = {
    "services": "Services…", "xaiht.org": "Services… → xaiht.org", "connect": "Services… → xaiht.org → Connect…",
    "accounts": "Services… → xaiht.org → Accounts…", "log": "Services… → See log",
    "file erasure": "Services… → Access → File erasure → Review erasure",
}


def _seconds(value: Any, default: float, low: float, high: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return min(max(number, low), high)


def _flag(value: Any, default: bool) -> bool:
    word = steps_lang.switch_word(value)
    return default if word is None else word == "on"


def read_ticket(config: Dict[str, Any], steps: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Who asks, from where, and whether these exact steps were approved. {} without a valid ticket."""
    body, _, seal = str(config.get("ticket") or "").strip().partition(".")
    token = os.environ.get(ENV_TOKEN, "").strip()
    if not (body and seal and token):
        return {}
    expected = hmac.new(token.encode("utf-8"), body.encode("ascii", "ignore"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(seal, expected):
        return {}
    try:
        ticket = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)).decode("utf-8"))
        if float(ticket.get("until", 0)) < time.time() or ticket.get("steps") != steps_lang.fingerprint(steps):
            return {}
    except (ValueError, TypeError, AttributeError):
        return {}
    return ticket


ASK_FIRST = "Nothing was saved. Tell the person why and ask what they want instead. Do not do it with another value, or without one, by yourself."


class Runner:
    """Runs the steps one after another, on this one thread, and remembers what was read."""

    def __init__(self, config: Dict[str, Any], ticket: Dict[str, Any]) -> None:
        self.ticket = ticket
        self.language = "es" if str(config.get("language") or EDITION_LANGUAGE).strip().lower().startswith(("es", "sp")) else "en"
        inside_flow_pills = f"{os.sep}flowpills{os.sep}pools{os.sep}" in script_dir.lower()
        self.origin = str(ticket.get("origin") or ("flow_pills" if inside_flow_pills else "flow"))
        self.step_timeout = _seconds(config.get("step_timeout_seconds"), 60.0, 5.0, 900.0)
        self.person_wait = _seconds(config.get("wait_for_person_seconds"), 300.0, 0.0, 3600.0)
        self.stop_on_error = _flag(config.get("stop_on_error"), True)
        self.door = client.Door(self.language, self.origin)
        self._catalog: Optional[Dict[str, Any]] = None
        self.variables: Dict[str, Any] = {}
        self.report: List[str] = []
        self.last: Dict[str, Any] = {}
        self.done = self.skipped = self.failed = 0
        self.error_code = ""

    # ── what this Tlachihuani can do ──────────────────────────────────────

    @property
    def catalog(self) -> Dict[str, Any]:
        """The ability list: asked to the installed Tlachihuani, or the copy that travels with this agent."""
        if self._catalog is None:
            bundled = client.read_json(os.path.join(KNOWLEDGE, "catalog.json"), 4 * 1024 * 1024) or {}
            self._catalog = self.door.describe(bundled) if self.door.ready() else bundled
        return self._catalog

    def entry(self, ability: str) -> Optional[Dict[str, Any]]:
        return next((item for item in self.catalog.get("abilities", []) if item.get("id") == ability), None)

    def in_door(self, ability: str) -> bool:
        """Tlachihuani does it. The rest this agent does by itself, unless a flow needs XT to ask the person."""
        if ability in _ALWAYS_HERE or not self.door.ready():
            return False
        entry = self.entry(ability)
        if entry is None:
            return False
        return bool(entry.get("door", True)) or (self.origin in ("flow", "flow_pills")
                                                 and steps_lang.protection(self.origin, ability, entry) == "A")

    # ── one step ──────────────────────────────────────────────────────────

    def allow(self, ability: str, args: Dict[str, Any], entry: Dict[str, Any]) -> None:
        """Refuse what this caller may not do, before anything is touched."""
        problem = steps_lang.refused_for(self.origin, ability, args, entry)
        if problem:
            raise client.ClientError("refused", problem)
        if steps_lang.protection(self.origin, ability, entry) != "A" or self.ticket.get("approved") is True:
            return
        if self.origin in ("flow", "flow_pills"):
            if self.door.ready():
                return      # nobody is in a chat, so XT asks in its own window
            raise client.ClientError("person_needed", "This step needs your permission, and a flow has no place to ask for it.",
                                     f"Do it yourself: {BY_HAND.get(ability, 'XT → Show panel → Services…')}.")
        raise client.ClientError("denied", "This step needs your permission, and nobody gave it.",
                                 "Ask me again in the chat; Tlamatini shows Proceed and Deny.")

    def call(self, ability: str, raw: Dict[str, Any]) -> Dict[str, Any]:
        if ability == "wait":
            time.sleep(_seconds(raw.get("seconds"), 0.0, 0.0, 3600.0))
            return {"message": f"Waited {raw.get('seconds')} s."}
        entry = self.entry(ability)
        if entry is None:
            near = [item["id"] for item in self.catalog.get("abilities", []) if set(ability.split(".")) & set(item["id"].split(".")[1:])]
            raise client.ClientError("refused", f"This Tlachihuani has no ability called '{ability}'."
                                     + (f" The nearest ones are: {', '.join(near[:6])}." if near else ""), "Say 'list abilities'.")
        args = tidy_args(entry, raw, self.catalog)
        self.allow(ability, args, entry)
        handler = getattr(Here, ability.replace(".", "_"), None)
        if self.in_door(ability):
            letter = steps_lang.protection(self.origin, ability, entry)
            if ability == "handgi.gesture.save":    # the same rules and names, whoever saves it
                args = dict(gestures.normalize(args, self.catalog), **({"replace": True} if args.get("replace") else {}))
            if ability == "flows.run" and not os.path.isabs(args["flow"]) and flows_named(args["flow"]):
                args = {**args, "flow": find_flow(args["flow"])}    # the door knows the names of open flows; a file needs its full path
            try:
                result = self.door.call(ability, args, self.step_timeout + (self.person_wait if letter in ("A", "X") else 0.0))
            except client.ClientError as exc:
                if exc.code != "not_running" or letter != "R" or handler is None:
                    raise
                result = handler(Here(self), **args)    # the window is closed, but its files can still be read
        else:
            if handler is None:
                raise client.ClientError(*self.not_yet(ability, entry))
            result = handler(Here(self), **args)
        self.remember(ability, args, result)
        return result

    def not_yet(self, ability: str, entry: Dict[str, Any]) -> tuple:
        by_hand = BY_HAND.get(ability)
        if not client.installation():
            return ("not_installed", "Tlachihuani is not installed on this computer.", f"Download it from {RELEASES} and run Installer.exe.")
        return ("needs_newer", f"I cannot do this by myself with Tlachihuani {client.installation()['version']}: {entry.get('title', ability)}.",
                f"You can do it here: {by_hand}." if by_hand else f"A newer Tlachihuani can do it: {RELEASES}")

    def remember(self, ability: str, args: Dict[str, Any], result: Dict[str, Any]) -> None:
        for key, value in (result.get("variables") or {}).items():
            self.variables[str(key).lower()] = value
        for key in ("value", "state", "changed", "gesture_id", "gesture_name", "flow_path", "run_id"):
            if result.get(key) not in (None, ""):
                self.last[key] = result[key]
                self.variables[f"last.{key}"] = result[key]
        self.last["ability"], self.last["next_step"] = ability, result.get("next_step", "")

    # ── the whole script ──────────────────────────────────────────────────

    def _condition(self, item: Dict[str, Any]) -> bool:
        for variable in steps_lang.variables_used(item["if"]):
            area = variable.partition(".")[0]
            if variable not in self.variables and area in steps_lang.AREAS and f"{area}." in variable:
                logging.info(f"📊 The condition needs {variable}, so I read it first.")
                self.call("tlachihuani.status", {"area": area})
        holds, why = steps_lang.evaluate(item["if"], self.variables)
        logging.info(f"❓ {why}")
        self.report.append(f"   · {why}")
        return holds

    def run(self, steps: List[Dict[str, Any]]) -> None:
        for number, item in enumerate(steps, 1):
            text = steps_lang.describe(item)
            logging.info(f"▶️ Step {number}/{len(steps)}: {text}")
            try:
                if item["if"] and not self._condition(item):
                    self.skipped += 1
                    self.report.append(f"{number}. SKIPPED - {text}")
                    logging.info(f"⏭️ Step {number} not needed: its condition is false.")
                    continue
                result = self.call(item["ability"], steps_lang.substitute(item["args"], self.variables))
            except (client.ClientError, steps_lang.ConditionError, steps_lang.StepError,
                    gestures.GestureError, pills.PillError) as exc:
                self._failed(number, len(steps), text, item, exc)
                if self.stop_on_error:
                    return
                continue
            message = steps_lang.mask(str(result.get("message") or "Done."))
            self.done += 1
            self.last["message"] = message
            self.report.append(f"{number}. DONE - {message}")
            detail = steps_lang.mask(str(result.get("detail") or "")).strip()
            if detail:
                self.report.append(detail)
            if result.get("next_step"):
                self.report.append(f"   NEXT: {result['next_step']}")
            logging.info(f"✅ Step {number}: {message}")

    def _failed(self, number: int, total: int, text: str, item: Dict[str, Any], exc: Exception) -> None:
        code = getattr(exc, "code", "refused")
        next_step = getattr(exc, "next_step", "")
        if code == "refused" and not next_step and (self.entry(item["ability"]) or {}).get("protection", "R") != "R":
            next_step = ASK_FIRST
        self.failed += 1
        self.error_code = self.error_code or code
        self.last.update(ability=item["ability"], message=steps_lang.mask(str(exc)), next_step=next_step)
        self.report.append(f"{number}. {'WAITING FOR THE PERSON' if code == 'person_needed' else 'FAILED'} - {text}: {self.last['message']}")
        if next_step:
            self.report.append(f"   NEXT: {next_step}")
        logging.warning(f"⚠️ Step {number}: {self.last['message']}")
        if self.stop_on_error and total > number:
            self.report.append(f"   · I stopped here; {total - number} later step(s) were not run.")


def tidy_args(entry: Dict[str, Any], raw: Dict[str, Any], catalog: Dict[str, Any]) -> Dict[str, Any]:
    """The settings of one ability with the exact names and types Tlachihuani uses."""
    known = entry.get("args") or {}
    unknown = [key for key in raw if key not in known]
    if unknown:
        raise client.ClientError("refused", f"{entry['id']} has no setting called {', '.join(unknown)}."
                                 + (f" It has: {', '.join(known)}." if known else " It needs none."))
    args: Dict[str, Any] = {}
    for key, rule in known.items():
        value = raw.get(key)
        if value in (None, ""):
            if rule.get("required"):
                example = json.dumps(entry.get("example") or {}, ensure_ascii=False)
                raise client.ClientError("refused", f"{entry['title']}: '{key}' is missing. Example: do {entry['id']} {example}")
            continue
        source = rule.get("from")
        if source == "signs":
            value = gestures.sign_name(value, catalog)
        elif source in ("static_actions", "gesture_actions"):
            value = gestures.action_name(value, catalog, source)
        elif rule.get("type") == "switch":
            word = steps_lang.switch_word(value)
            if word is None:
                raise client.ClientError("refused", f"'{key}' can be on or off.")
            value = word == "on"
        elif rule.get("type") == "number":
            try:
                value = float(str(value).strip().rstrip("%"))
            except ValueError:
                raise client.ClientError("refused", f"'{key}' must be a number.") from None
            low, high = rule.get("min"), rule.get("max")
            if (low is not None and value < low) or (high is not None and value > high):
                raise client.ClientError("refused", f"'{key}' must be {low if low is not None else '…'} to {high if high is not None else '…'}.")
            value = int(value) if value == int(value) else value
        elif rule.get("values"):
            word = steps_lang.clean(value).lower()
            value = next((option for option in rule["values"] if str(option).lower() == word), None)
            if value is None:
                raise client.ClientError("refused", f"'{key}' can be: {', '.join(map(str, rule['values']))}.")
        args[key] = value
    return args


# Abilities this agent always answers itself: they join several parts, or read what travels with it.
_ALWAYS_HERE = {"wait", "phone.connect", "guide.find", "guide.topics", "abilities.list", "flows.pill.save", "handgi.actions.list"}


class Here:
    """What this agent does by itself. Each method is one ability, with dots written as underscores."""

    def __init__(self, runner: Runner) -> None:
        self.runner = runner
        self.timeout = runner.step_timeout

    # ── knowledge ─────────────────────────────────────────────────────────

    def _guide(self, topic: str) -> str:
        for language in (self.runner.language, "en"):
            path = os.path.join(KNOWLEDGE, language, f"{topic}.md")
            if os.path.isfile(path):
                with open(path, "r", encoding="utf-8") as handle:
                    return handle.read().strip()
        raise client.ClientError("failed", f"The guide '{topic}' is missing.")

    def guide_read(self, topic: str) -> Dict[str, Any]:
        found = client.installation()
        note = ""
        if found and found["version"] and found["version"] != self.runner.catalog.get("tlachihuani"):
            note = f" It describes Tlachihuani {self.runner.catalog.get('tlachihuani')}; {found['version']} is installed."
        return {"message": f"Guide '{topic}'.{note} Answer only with what it says and use its button names as they are written.",
                "detail": self._guide(topic), "value": topic}

    def guide_topics(self) -> Dict[str, Any]:
        titles = [f"- {topic}: {self._guide(topic).splitlines()[0].lstrip('# ')}" for topic in steps_lang.TOPICS]
        return {"message": f"{len(titles)} guides. Read one with 'guide TOPIC'.", "detail": "\n".join(titles)}

    def guide_find(self, words: str) -> Dict[str, Any]:
        wanted = _search_words(words)
        if not wanted:
            raise client.ClientError("refused", "Say what to look for, for example: find turn a page")
        abilities = []
        for item in self.runner.catalog.get("abilities", []):
            score = len(wanted & _search_words(f"{item['id']} {item.get('title', '')}"))
            if score:
                abilities.append((-score, item["id"], f"- {item['id']}: {item.get('title', '')}  (guide {item.get('guide', 'start')})"))
        sections = []
        for topic in steps_lang.TOPICS:
            for part in re.split(r"\n(?=#)", self._guide(topic)):
                score = len(wanted & _search_words(part))
                if score:
                    sections.append((-score, topic, part.strip()))
        if not abilities and not sections:
            return {"message": f"I found nothing about '{words}'. Say 'list abilities' to see everything.", "value": 0}
        lines = [text for _score, _id, text in sorted(abilities)[:6]]
        for _score, topic, part in sorted(sections, key=lambda row: (row[0], len(row[2])))[:2]:
            lines.append(f"\nFrom the guide '{topic}':\n{part[:1500]}")
        return {"message": f"This is the nearest to '{words}'.", "detail": "\n".join(lines), "value": len(abilities)}

    def abilities_list(self, area: str = "") -> Dict[str, Any]:
        letters = {"R": "read", "C": "change", "A": "asks first", "X": "XT asks, cannot be undone", "U": "only the person"}
        lines, door = [], self.runner.door.ready()
        for item in self.runner.catalog.get("abilities", []):
            if area and item.get("area") != area:
                continue
            here = door or hasattr(Here, item["id"].replace(".", "_"))
            settings = ", ".join(f"{key}{'' if rule.get('required') else '?'}" for key, rule in (item.get("args") or {}).items())
            lines.append(f"- {item['id']}{f' ({settings})' if settings else ''}: {item.get('title', '')} "
                         f"[{letters.get(item.get('protection'), 'asks first')}{'' if here else '; needs a newer Tlachihuani'}]")
        return {"message": f"{len(lines)} abilities{f' for {area}' if area else ''}.", "detail": "\n".join(lines), "value": len(lines)}

    # ── state ─────────────────────────────────────────────────────────────

    def tlachihuani_status(self, area: str = "") -> Dict[str, Any]:
        found = client.installation()
        values: Dict[str, Any] = {"tlachihuani.installed": "yes" if found else "no",
                                  "tlachihuani.version": found["version"] if found else ""}
        if not found:
            for name in ("xt.state", "phone.state", "phone.service", "handgi.state", "flows.state", "downloads.state",
                         "services.state", *(f"services.{part.replace('-', '_')}" for part in client.SERVICES)):
                values[name] = "not_installed"
            values.update({"phone.missing": "installed", "handgi.hand_control": "off", "flows.active": 0})
            return {"message": "Tlachihuani is not installed on this computer.", "state": "not_installed", "variables": values,
                    "next_step": f"Download it from {RELEASES} and run Installer.exe."}
        lines = [f"Tlachihuani {found['version']} is installed."]
        state = ""
        if area in ("", "xt", "phone"):
            state = "open" if client.xt_running() else "closed"
            values["xt.state"] = state
            lines.append(f"XT: {state}.")
        if area in ("", "services", "phone", "downloads"):
            for part, (_name, label) in client.SERVICES.items():
                if (area == "phone" and part != "remote-controller") or (area == "downloads" and part != "jobs"):
                    continue
                state = client.service_state(part)
                values[f"services.{part.replace('-', '_')}"] = state
                values[{"jobs": "downloads.state", "remote-controller": "phone.service"}.get(part, "services.state")] = state
                lines.append(f"{label}: {state}.")
        if area in ("", "handgi"):
            text, more = self._handgi_now()
            state = more["handgi.state"]
            values.update(more)
            lines.append(text)
        if area in ("", "flows"):
            text, more = self._flows_now()
            state = more["flows.state"]
            values.update(more)
            lines.append(text)
        next_step = ""
        if area == "phone":
            checks = self.checks()
            missing = next((check for check in checks if check["ok"] is False), None)
            state = "ready" if missing is None else "missing"
            values.update({"phone.state": state, "phone.missing": missing["key"] if missing else "nothing"})
            lines.append(_check_lines(checks))
            next_step = missing["next_step"] if missing else ""
        return {"message": " ".join(lines[:2]) if area else "This is the state of Tlachihuani now.", "detail": "\n".join(lines),
                "state": state if area else "installed", "variables": values, "next_step": next_step}

    def _handgi_now(self) -> tuple:
        if not client.handgi_process():
            return "HandGI: stopped. The camera is off.", {"handgi.state": "stopped", "handgi.hand_control": "off"}
        try:
            now = client.ask_handgi("status")
        except client.ClientError as exc:
            return f"HandGI: {exc}", {"handgi.state": "problem", "handgi.hand_control": "unknown"}
        control = "on" if now.get("hand_control") == "on" else "off"
        signs = now.get("signs_in_use")
        signs = ", ".join(map(str, signs)) if isinstance(signs, list) else str(signs or "none")
        text = (f"HandGI: {str(now.get('state', '')).replace('_', ' ')}. {now.get('message', '')} Hand control: {'on' if control == 'on' else 'paused'}. "
                f"Camera: {now.get('camera') or 'none'}. Signs in use: {signs}. Gestures switched on: {now.get('gestures_enabled', 0)}.")
        return " ".join(text.split()), {"handgi.state": now.get("state", "unknown"), "handgi.hand_control": control,
                                        "handgi.camera": now.get("camera") or "none", "handgi.gestures_on": now.get("gestures_enabled", 0)}

    def _flows_now(self) -> tuple:
        if not client.flow_pills_running():
            return "Flow Pills: closed.", {"flows.state": "closed", "flows.active": 0}
        record = client.read_json(os.path.join(client.user_folder(), "FlowPills", "process.json"), 4096) or {}
        active = int(record["detail"]) if str(record.get("detail") or "").isdigit() else 0
        return f"Flow Pills: open, {active} flow(s) running or waiting.", {"flows.state": "open", "flows.active": active}

    # ── services and XT ───────────────────────────────────────────────────

    def _service(self, part: str, verb: str) -> Dict[str, Any]:
        state, changed = client.change_service(part, verb, self.timeout)
        label = client.SERVICES[part][1]
        return {"message": f"{label} is {state}." + ("" if changed else " It already was."), "state": state, "value": part, "changed": changed,
                "variables": {f"services.{part.replace('-', '_')}": state}}

    def services_start(self, part: str) -> Dict[str, Any]:
        return self._service(part, "start")

    def services_stop(self, part: str) -> Dict[str, Any]:
        return self._service(part, "stop")

    def services_restart(self, part: str) -> Dict[str, Any]:
        return self._service(part, "restart")

    def services_events(self) -> Dict[str, Any]:
        _code, output = client._quiet([client.program("control"), "events"], timeout=20.0)
        try:
            events = json.loads(output).get("events") or []
        except (ValueError, AttributeError):
            events = []
        lines = [f"{event.get('timestamp_utc', '')} {event.get('message', '')}" for event in events[-30:]]
        return {"message": f"The last {len(lines)} events of the Tlachihuani service.", "detail": client.private("\n".join(lines)), "value": len(lines)}

    def xt_open(self, page: str = "panel") -> Dict[str, Any]:
        if page == "flow pills":
            return self.flows_start()
        if page == "remote-controller":
            client.open_xt(["--remote-controller"], lambda: client._named("Mutex", r"Local\XAIHT.Tlachihuani.RC.Panel.v1"))
            return {"message": "I opened the Remote-Controller window.", "state": "open", "changed": True}
        client.open_xt(["--show"], client.xt_running)
        buttons = _XT_BUTTONS.get(page)
        return {"message": "I opened XT's panel.", "state": "open", "changed": True, "variables": {"xt.state": "open"},
                "next_step": f"In XT, press {buttons}." if buttons else ""}

    def xt_log(self, lines: int = 40, find: str = "") -> Dict[str, Any]:
        found = client.log_lines(find)[-lines:]
        text = "\n".join(f"{when} {level} {part}: {what}" for when, level, part, what in found)
        return {"message": f"The last {len(found)} readable lines of Tlachihuani's log" + (f" with '{find}'." if find else "."),
                "detail": text[-8000:], "value": len(found)}

    # ── phone ─────────────────────────────────────────────────────────────

    def checks(self) -> List[Dict[str, Any]]:
        """The phone connection, in the order in which it is made. ok is None when it cannot be known from here."""
        runner = self.runner
        if runner.in_door("phone.check"):
            asked = {key: runner.ticket[key] for key in ("account", "edition") if runner.ticket.get(key)}
            answer = runner.door.call("phone.check", asked, self.timeout)
            if isinstance(answer.get("checks"), list):
                return answer["checks"]
        rows: List[Dict[str, Any]] = []

        def row(key: str, ok: Optional[bool], text: str, next_step: str = "") -> bool:
            rows.append({"key": key, "ok": ok, "text": text, "next_step": next_step})
            return ok is not False

        found = client.installation()
        if not row("installed", bool(found), f"Tlachihuani {found['version']} is installed." if found else "Tlachihuani is not installed.",
                   f"Download it from {RELEASES} and run Installer.exe."):
            return rows
        row("xt", client.xt_running(), "XT is open." if client.xt_running() else "XT is closed.", "Open Tlachihuani from the Start menu.")
        service = client.service_state("remote-controller")
        row("service", service == "running", f"Remote-Controller is {service}.",
            "In XT, press Services… → Runtime → Remote-Controller → Start.")
        if service == "running":
            try:
                accounts = [item for item in client.ask_rc("accounts").get("accounts", []) if isinstance(item, dict)]
            except client.ClientError as exc:
                row("account", None, f"I could not read the accounts: {exc}")
            else:
                mine = [item for item in accounts if (not runner.ticket.get("account") or item.get("display_name") == runner.ticket["account"])
                        and (not runner.ticket.get("edition") or item.get("edition") == runner.ticket["edition"])]
                who = runner.ticket.get("account") or "a Tlamatini account"
                row("account", bool(mine), f"Remote access is {'on' if mine else 'off'} for {who}.",
                    "In Tlamatini, open Panels → Tlachihuani · Remote-Controller, write your Tlamatini password and press Enable this account.")
                if mine:
                    ready = any(item.get("application_state") == "ready" for item in mine)
                    row("tlamatini", ready, "Tlamatini is open and ready." if ready else "That Tlamatini is closed or still loading.",
                        "Open Tlamatini and wait until it finishes loading.")
        links = client.saved_links()
        row("key", links > 0, f"XT keeps the key of {links} xaiht.org account(s)." if links else "XT has no xaiht.org key.",
            f"Open {GUIDE_PAGE}, press Create key and copy it. Then in XT press Services… → xaiht.org → Connect… and paste it.")
        if links:
            state, said = _link_state()
            ok = {"online": True, "rejected": False, "offline": False}.get(state) if client.xt_running() else None
            row("website", ok, said or "I cannot see from here whether xaiht.org accepted the key.",
                "In XT, look at Services… → xaiht.org. The guide 'phone' explains each message.")
            row("access", None, "I cannot see from here which accounts have phone access.",
                "In XT, press Services… → xaiht.org → Accounts…, tick your account and press Save account access.")
            row("message", None, "The last check is a message from the phone.",
                "On the phone, open xaiht.org → Tlamatini-RC, choose this computer and your account, and send: hello")
        return rows

    def phone_check(self, **_unused: Any) -> Dict[str, Any]:
        checks = self.checks()
        missing = next((check for check in checks if check["ok"] is False), None)
        unknown = next((check for check in checks if check["ok"] is None and check.get("next_step")), None)
        shown = missing or unknown
        return {"message": missing["text"] if missing else "Everything I can see is ready.", "detail": _check_lines(checks),
                "state": "missing" if missing else "ready", "value": missing["key"] if missing else "nothing",
                "next_step": shown["next_step"] if shown else "",
                "variables": {"phone.state": "missing" if missing else "ready", "phone.missing": missing["key"] if missing else "nothing"}}

    def phone_connect(self) -> Dict[str, Any]:
        """Do what can be done, stop at what only the person can do, wait for it, and go on from there."""
        limit = time.monotonic() + self.runner.person_wait
        done: List[str] = []
        opened: set = set()
        while True:
            answer = self.phone_check()
            missing = answer["value"]
            if missing == "nothing":
                break
            if missing == "xt" and "xt" not in opened:
                opened.add("xt")
                self.xt_open()
                done.append("I opened XT.")
                continue
            if missing == "service" and "service" not in opened:
                opened.add("service")
                self._service("remote-controller", "start")
                done.append("I started Remote-Controller.")
                continue
            if missing not in opened and self.runner.origin != "phone":
                opened.add(missing)
                logging.info(f"👤 Waiting for the person: {answer['next_step']}")
                if missing == "key":
                    _open_web(GUIDE_PAGE)
                    self._show_xt("connect")
                elif missing == "website":
                    self._show_xt("xaiht.org")
                elif missing == "access":
                    self._show_xt("accounts")
            if missing == "installed" or time.monotonic() >= limit:
                raise client.ClientError("person_needed", " ".join([*done, answer["message"]]), answer["next_step"])
            time.sleep(3.0)
        if self.runner.origin != "phone" and "access" not in opened and any(c["key"] == "access" and c["ok"] is None for c in self.checks()):
            self._show_xt("accounts")
        return {**answer, "message": " ".join([*done, answer["message"]]), "changed": bool(done)}

    def _show_xt(self, page: str) -> None:
        if self.runner.in_door("xt.open"):
            self.runner.door.call("xt.open", {"page": page}, self.timeout)
        else:
            self.xt_open(page)

    def phone_accounts(self) -> Dict[str, Any]:
        accounts = client.ask_rc("accounts").get("accounts", [])
        lines = [f"- {item.get('display_name', '?')} · Tlamatini {item.get('edition', '')} · {item.get('application_state', 'offline')}" for item in accounts]
        return {"message": f"{len(lines)} Tlamatini account(s) with remote access on.", "detail": "\n".join(lines), "value": len(lines)}

    def phone_devices(self) -> Dict[str, Any]:
        devices = [item for item in client.ask_rc("devices").get("devices", []) if not item.get("revoked")]
        waiting = client.ask_rc("pending-enrollments").get("enrollments", [])
        lines = [f"- {item.get('name', '?')} · {item.get('account_name', '')} · since {str(item.get('enrolled_at', ''))[:10]}" for item in devices]
        lines += [f"- {item.get('name', '?')} · waiting for approval" for item in waiting]
        return {"message": f"{len(devices)} device(s) and {len(waiting)} waiting for approval.", "detail": "\n".join(lines), "value": len(devices),
                "next_step": "Approve or decline it in XT → Remote-Controller… → Access." if waiting else ""}

    def phone_network(self) -> Dict[str, Any]:
        settings = client.ask_rc("configuration")
        lines = [f"- {key.replace('_', ' ')}: {value}" for key, value in settings.items()
                 if isinstance(value, (str, int, float, bool)) and "thumbprint" not in key and "password" not in key]
        return {"message": "The network settings of Remote-Controller. The website connection does not need any change here.", "detail": "\n".join(lines)}

    def _person(self, text: str, next_step: str, page: str = "", web: str = "") -> Dict[str, Any]:
        """Only the person can do this. Open the right window, explain, and say so."""
        if self.runner.origin != "phone" and client.installation():
            if web:
                _open_web(web)
            if page:
                self._show_xt(page)
        raise client.ClientError("person_needed", text, next_step)

    def phone_key(self) -> Dict[str, Any]:
        return self._person("Only you can create the key and paste it, because it opens this computer.",
                            f"In {GUIDE_PAGE}, press Create key and copy it. Then in XT press Services… → xaiht.org → Connect… and paste it. "
                            "Never send the key in a chat.", "connect", GUIDE_PAGE)

    def phone_account_allow(self) -> Dict[str, Any]:
        return self._person("Only you can give an account phone access.",
                            "In XT, press Services… → xaiht.org → Accounts…, tick the account and press Save account access.", "accounts")

    def phone_device_approve(self) -> Dict[str, Any]:
        return self._person("Only you can approve or decline a device.",
                            "In XT → Remote-Controller… → Access, compare the whole fingerprint on both screens and choose.", "remote-controller")

    def phone_network_change(self) -> Dict[str, Any]:
        return self._person("Only you can change the network settings.",
                            "Look in XT → Remote-Controller…. For the phone through xaiht.org you do not need to change any of them.", "remote-controller")

    # ── HandGI ────────────────────────────────────────────────────────────

    def handgi_start(self) -> Dict[str, Any]:
        now, changed = client.start_handgi(seconds=max(self.timeout, 20.0))
        text, values = self._handgi_now()
        return {"message": ("I started HandGI. The camera is on. " if changed else "HandGI was already open. ") + str(now.get("message") or ""),
                "detail": text, "state": values["handgi.state"], "changed": changed, "variables": values}

    def handgi_stop(self) -> Dict[str, Any]:
        changed = client.stop_handgi(self.timeout)
        return {"message": "HandGI is closed and the camera is off.", "state": "stopped", "changed": changed,
                "variables": {"handgi.state": "stopped", "handgi.hand_control": "off"}}

    def handgi_restart(self) -> Dict[str, Any]:
        client.stop_handgi(self.timeout)
        return self.handgi_start()

    def handgi_control(self, on: bool) -> Dict[str, Any]:
        client.ask_handgi("arm" if on else "disarm")
        text, values = self._handgi_now()
        if (values["handgi.hand_control"] == "on") != on:
            raise client.ClientError("failed", f"I asked, but hand control is still {'on' if not on else 'paused'}. {text}")
        return {"message": "Hand control is on: your signs now act on Windows." if on else "Hand control is paused: your signs do nothing.",
                "state": "on" if on else "paused", "changed": True, "variables": values}

    def handgi_show(self, page: str = "signs") -> Dict[str, Any]:
        _now, started = client.start_handgi(page, max(self.timeout, 20.0))
        name = {"signs": "Gestures", "camera": "Camera", "try": "Try it", "expert": "Expert view"}[page]
        return {"message": f"I opened HandGI at {name}." + (" The camera is on." if started else ""), "value": page, "state": "open", "changed": True}

    def handgi_actions_list(self) -> Dict[str, Any]:
        catalog = self.runner.catalog
        lines = ["One sign (Statics) can do: " + ", ".join(item["label"] for item in catalog.get("static_actions", [])) + ".",
                 "A gesture (Dynamics) can do: " + ", ".join(item["label"] for item in catalog.get("gesture_actions", [])) + "."]
        return {"message": "These are the actions.", "detail": "\n".join(lines)}

    def handgi_signs_list(self) -> Dict[str, Any]:
        lines = [f"- {item['name']} ({item['hand'] if item['hand'] != 'both' else 'either'} hand): {item['how']}"
                 for item in self.runner.catalog.get("signs", [])]
        return {"message": f"HandGI's {len(lines)} built-in signs. I cannot read from here which ones you switched on.",
                "detail": "\n".join(lines), "value": len(lines), "next_step": f"See which ones are on in {BY_HAND['handgi.signs.list']}."}

    def handgi_sign_teach(self) -> Dict[str, Any]:
        if self.runner.origin != "phone" and client.installation():
            client.start_handgi("signs", max(self.timeout, 20.0))
        raise client.ClientError("person_needed", "Only you can show a new sign to the camera.",
                                 "In HandGI, press Teach a new gesture… and follow its steps. The guide 'teach' explains them.")

    def handgi_gesture_save(self, **args: Any) -> Dict[str, Any]:
        gesture = gestures.normalize(args, self.runner.catalog)
        path = gestures.write_new(_output_folder(), gesture["name"], ".handgi.json", gestures.document(gesture))
        return {"message": f"I wrote the gesture '{gesture['name']}' in a file. It is not in HandGI yet, and it will arrive switched off.",
                "detail": gestures.explain(gesture) + f"\nFile: {path}", "state": "file", "gesture_name": gesture["name"], "value": path, "changed": True,
                "next_step": f"In {BY_HAND['handgi.gesture.import']} choose {path}. Then press Practice, and switch it on when it works."}

    # ── Flow Pills ────────────────────────────────────────────────────────

    def flows_start(self) -> Dict[str, Any]:
        was_open = client.open_xt(["--flow-pills"], client.flow_pills_running)
        return {"message": "Flow Pills is open.", "state": "open", "changed": not was_open, "variables": {"flows.state": "open"}}

    def flows_close(self) -> Dict[str, Any]:
        client.close_flow_pills(self.timeout)
        return {"message": "Flow Pills stopped its flows and closed.", "state": "closed", "changed": True, "variables": {"flows.state": "closed", "flows.active": 0}}

    def flows_restart(self) -> Dict[str, Any]:
        if client.flow_pills_running():
            client.close_flow_pills(self.timeout)
        return self.flows_start()

    def flows_check(self, path: str) -> Dict[str, Any]:
        path = find_flow(path)
        problem, notes, kind = pills.check_file(path)
        what = {"pill": "flow pill", "agents": "agentic flow"}.get(kind, "file")
        return {"message": f"Flow Pills would refuse it: {problem}" if problem else f"This {what} can run in Flow Pills.",
                "detail": "\n".join(f"- {note}" for note in notes), "state": "refused" if problem else "ready", "flow_path": path}

    def flows_open(self, path: str) -> Dict[str, Any]:
        path = find_flow(path)
        problem, notes, _kind = pills.check_file(path)
        if problem:
            raise client.ClientError("refused", f"I did not open it. {problem}")
        client.open_xt(["--flow-pills", path], client.flow_pills_running)
        return {"message": f"I opened {os.path.basename(path)} in Flow Pills. It is not running.", "detail": "\n".join(f"- {note}" for note in notes),
                "state": "open", "flow_path": path, "changed": True, "next_step": "Press Run (F5) in Flow Pills when you want it to start."}

    def flows_pill_save(self, name: str, steps: Any, path: str = "") -> Dict[str, Any]:
        flow = pills.build({"name": name, "steps": steps})
        if path:
            path = os.path.abspath(os.path.expandvars(os.path.expanduser(path)))
            if not path.lower().endswith(".fpmt"):
                raise client.ClientError("refused", "A flow pill needs a file name that ends in .fpmt.")
            if os.path.exists(path):
                raise client.ClientError("refused", f"{path} already exists. I never replace a flow; choose another name.")
            folder, given = os.path.split(path)
            path = gestures.write_new(folder, given[:-5], ".fpmt", flow)
        else:
            path = gestures.write_new(_output_folder(), flow["name"], ".fpmt", flow)
        return {"message": f"I created the flow pill '{flow['name']}' with {len(flow['nodes'])} step(s).", "detail": f"File: {path}",
                "flow_path": path, "value": path, "state": "saved", "changed": True, "next_step": f"Open it with: open flow {path}"}

    def flows_runs_list(self) -> Dict[str, Any]:
        lines = [f"{number}. {os.path.basename(str(run.get('file', '')))} · {run.get('state', '?')} · {str(run.get('created', ''))[:16].replace('T', ' ')} · {run.get('id', '')}"
                 for number, run in enumerate(client.finished_runs(), 1)]
        return {"message": f"The last {len(lines)} run(s) of Flow Pills, newest first.", "detail": "\n".join(lines), "value": len(lines)}

    def flows_run_read(self, run: str, lines: int = 40) -> Dict[str, Any]:
        runs = client.finished_runs(200)
        run = str(run).strip().lower()
        index = 0 if run == "last" else int(run) - 1 if run.isdigit() and len(run) < 5 else -1
        chosen = runs[index] if 0 <= index < len(runs) else next((item for item in runs if str(item.get("id", "")).startswith(run)), None)
        if not chosen:
            raise client.ClientError("refused", f"There is no run '{run}'.", "Say 'list runs'.")
        try:
            with open(os.path.join(chosen["folder"], "events.log"), "r", encoding="utf-8", errors="replace") as handle:
                text = "".join(handle.readlines()[-lines:])
        except OSError:
            text = "This run has no readable log."
        return {"message": f"{os.path.basename(str(chosen.get('file', '')))}: {chosen.get('status') or chosen.get('state')}", "detail": client.private(text)[-8000:],
                "state": str(chosen.get("state", "")).lower(), "run_id": chosen.get("id", ""), "flow_path": chosen.get("file", "")}

    def flows_limits(self) -> Dict[str, Any]:
        settings = client.read_json(os.path.join(client.user_folder(), "FlowPills", "settings.json"), 65536) or {}
        most, reserve = settings.get("max_runs"), settings.get("reserve_mb")
        return {"message": f"Flow Pills runs up to {most or 256} flows at once" + (" (your setting)." if most else ", and fewer when this computer has little free memory."),
                "detail": f"- max_runs: {most or 'automatic, up to 256'}\n- reserve_mb: {reserve if reserve is not None else 'automatic'}", "value": most or 256}


def _open_web(address: str) -> None:
    try:
        os.startfile(address)  # noqa: S606 - one of the two fixed addresses above
    except OSError as exc:
        logging.warning(f"⚠️ The browser could not be opened: {exc}")


def _link_state() -> tuple:
    """What XT last wrote about xaiht.org: online, offline, rejected or unknown."""
    for when, level, _part, what in reversed(client.log_lines("[xaiht.org]", 16)):
        text = what.replace("[xaiht.org]", "").strip()
        if text.startswith("Connected to xaiht.org"):
            return "online", f"xaiht.org accepted the key ({when})."
        if text.startswith("Not connected"):
            return "off", text
        if text.startswith("Cannot reach"):
            return "offline", text
        if level == "ERROR":
            return "rejected", text
    return "unknown", ""


def _check_lines(checks: List[Dict[str, Any]]) -> str:
    marks = {True: "OK", False: "MISSING", None: "?"}
    return "\n".join(f"{number}. {marks.get(check.get('ok'), '?')} - {check.get('text', '')}" for number, check in enumerate(checks, 1))


_SMALL_WORDS = set("the and for with from that this how what can does did you your una uno los las del con para por que como una mis sus "
                   "want need make please tlachihuani tlamatini".split())
_SAME = {"cellphone": "phone", "telefono": "phone", "celular": "phone", "movil": "phone", "hand": "sign", "mano": "sign", "sena": "sign", "signo": "sign",
         "gesto": "gesture", "camara": "camera", "volumen": "volume", "sonido": "volume", "sound": "volume", "mudo": "mute", "silencio": "mute",
         "pagina": "page", "ventana": "window", "cerrar": "close", "mover": "move", "flujo": "flow", "pildora": "pill", "descarga": "download",
         "clave": "key", "llave": "key", "cuenta": "account", "servicio": "service", "iniciar": "start", "detener": "stop", "registro": "log",
         "practicar": "practice", "aprender": "teach", "ensenar": "teach", "learn": "teach", "delete": "erase", "borrar": "erase"}


def _search_words(text: str) -> set:
    words = set()
    for word in gestures.fold(text).split():
        if len(word) < 3 or word in _SMALL_WORDS:
            continue
        word = _SAME.get(word, word)
        for ending in ("ing", "es", "s", "ed"):
            if len(word) > len(ending) + 3 and word.endswith(ending):
                word = word[:-len(ending)]
                break
        words.add(_SAME.get(word, word).rstrip("e"))
    return words


def _output_folder() -> str:
    """Where new gestures and pills go: Tlamatini's Templates folder, or Documents without it."""
    root = (os.environ.get("TLAMATINI_TEMPLATES") or "").strip()
    if not root:
        root = os.path.join(os.path.expanduser("~"), "Documents")
    return os.path.join(root, "Tlachihuani")


def flows_named(text: str) -> list:
    """The files with this name in the usual folders, without a repeated one."""
    names = [text] if text.lower().endswith((".flw", ".fpmt")) else [text + ".flw", text + ".fpmt"]
    home = os.path.expanduser("~")
    folders = [_output_folder(), *(os.path.join(home, name) for name in ("Downloads", "Documents", "Desktop"))]
    app = (os.environ.get("TLAMATINI_TEMP") or "").strip()
    if app:
        folders.append(os.path.dirname(app.rstrip("\\/")))
    return sorted({os.path.abspath(os.path.join(folder, name)) for folder in folders for name in names
                   if os.path.isfile(os.path.join(folder, name))})


def find_flow(text: str) -> str:
    """A full path, or the name of one flow in the usual folders. It never guesses between two."""
    text = os.path.expandvars(os.path.expanduser(steps_lang.clean(text)))
    if os.path.isabs(text):
        if not os.path.isfile(text):
            raise client.ClientError("refused", f"There is no file {text}.")
        return os.path.abspath(text)
    if os.sep in text or "/" in text or ":" in text:
        raise client.ClientError("refused", "Give the full path of the flow, or only its name.")
    found = flows_named(text)
    if len(found) == 1:
        return found[0]
    if found:
        raise client.ClientError("refused", f"There are {len(found)} flows with that name: {'; '.join(found)}. Say which one.")
    raise client.ClientError("refused", f"I did not find the flow '{text}' in Downloads, Documents or on the Desktop.", "Give me its full path.")


def outcome(runner: Runner) -> str:
    """The one status word of the whole run."""
    if not runner.failed:
        return "completed"
    if runner.error_code in ("person_needed", "denied"):
        return runner.error_code
    if runner.done:
        return "partial"
    return runner.error_code if runner.error_code in STATUSES else "failed"


def _one_line(value: Any) -> str:
    return " ".join(str("" if value is None else value).split())


_SECTION_MARK = re.compile(r"(INI_SECTION_\w+)(<<<)|(>>>)(END_SECTION_\w+)")


def plain(text: str) -> str:
    """Text from a log, a guide or another agent must never look like a result section."""
    return _SECTION_MARK.sub(lambda m: " ".join(part for part in m.groups() if part), str(text))


class _OnlyMySections(logging.Filter):
    """Parametrizer reads this log: only emit_section() may write the section marks. No key is ever written."""

    def filter(self, record: logging.LogRecord) -> bool:
        if not getattr(record, "my_section", False):
            record.msg, record.args = plain(steps_lang.mask(record.getMessage())), None
        return True


logging.getLogger().addFilter(_OnlyMySections())


def emit_section(fields: Dict[str, Any], body: str) -> None:
    header = "\n".join(f"{key}: {plain(steps_lang.mask(_one_line(fields.get(key, ''))))}" for key in SECTION_FIELDS)
    logging.info(f"INI_SECTION_TLACHIHUANI_CONTROLLER<<<\n{header}\n\n{plain(steps_lang.mask(body))}\n"
                 ">>>END_SECTION_TLACHIHUANI_CONTROLLER", extra={"my_section": True})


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
        logging.info("🖐️ TLACHIHUANI-CONTROLLER AGENT STARTED")
        logging.info(f"🎯 Targets: {target_agents}")

        fields: Dict[str, Any] = {key: "" for key in SECTION_FIELDS}
        fields.update(action=action, success=False, changed=False, steps_total=0, steps_done=0, steps_skipped=0, steps_failed=0)
        body = ""
        try:
            steps = steps_lang.plan(config)
            fields["steps_total"] = len(steps)
            runner = Runner(config, read_ticket(config, steps))
            runner.run(steps)
            status = outcome(runner)
            fields.update({key: runner.last[key] for key in SECTION_FIELDS if key in runner.last})
            found = client.installation()
            fields.update(status=status, success=status == "completed", steps_done=runner.done, steps_skipped=runner.skipped,
                          steps_failed=runner.failed, tlachihuani_version=runner.door.version or (found or {}).get("version", ""),
                          catalog=runner.door.catalog or f"bundled {runner.catalog.get('tlachihuani', '')}")
            fields["message"] = runner.last.get("message") or f"{runner.done} step(s) done, {runner.skipped} not needed."
            body = "\n".join(runner.report)
        except (steps_lang.StepError, client.ClientError) as exc:
            code = getattr(exc, "code", "refused")
            fields.update(status=code if code in STATUSES else "failed", message=str(exc), next_step=getattr(exc, "next_step", ""))
            body = f"NOTHING WAS CHANGED. {exc}"

        emit_section(fields, body)
        if fields["success"]:
            logging.info(f"✅ Tlachihuani-Controller: {fields['message']}")
        elif not fields["steps_done"]:
            logging.error(f"❌ NOTHING DONE: {fields['message']}")
        else:
            logging.error(f"❌ Tlachihuani-Controller: {fields['message']}")

        total_triggered = 0
        if target_agents:
            wait_for_agents_to_stop(target_agents)
            logging.info(f"🚀 Triggering {len(target_agents)} downstream agents...")
            for target in target_agents:
                if start_agent(target):
                    total_triggered += 1
        logging.info(f"🏁 Tlachihuani-Controller agent finished. Triggered {total_triggered}/{len(target_agents)} agents.")
    except Exception as exc:  # noqa: BLE001
        exit_code = 1
        logging.exception(f"❌ Tlachihuani-Controller stopped by an unexpected error: {exc}")
    finally:
        time.sleep(0.4)  # Keep LED green briefly
        remove_pid_file()

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
