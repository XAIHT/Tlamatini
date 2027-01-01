# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
# Apirer Agent - HTTP/REST API Agent
# Action: Triggered by upstream -> Make HTTP request -> Log response -> Trigger downstream (always)

import os
import sys

# FIX: Disable Intel Fortran runtime Ctrl+C handler
os.environ['FOR_DISABLE_CONSOLE_CTRL_HANDLER'] = '1'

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
import json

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


def load_config(path: str = "config.yaml") -> dict:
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


#: Without an own ``timeout``: seconds to reach the server, and seconds the server
#: may stay silent while it works on the answer (its work cannot be seen from here).
CONNECT_SECONDS = 30.0
SILENT_SECONDS = 86400.0


def _patient_opener(connect_seconds: float = CONNECT_SECONDS,
                    silent_seconds: float = SILENT_SECONDS):
    """An opener that gives up fast when nobody is there and waits for a slow answer.

    The connection is kept alive, so a server that goes away is noticed in a minute
    or two instead of after the whole wait."""
    import http.client
    import socket
    import urllib.request

    def patient(connection_class):
        class Patient(connection_class):
            def connect(self):
                super().connect()
                try:
                    self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
                    self.sock.ioctl(socket.SIO_KEEPALIVE_VALS, (1, 60000, 10000))
                except (AttributeError, OSError, ValueError):
                    pass
                self.sock.settimeout(silent_seconds)
        return Patient

    class PlainHandler(urllib.request.HTTPHandler):
        def http_open(self, req):
            req.timeout = connect_seconds
            return self.do_open(patient(http.client.HTTPConnection), req)

    class SecureHandler(urllib.request.HTTPSHandler):
        def https_open(self, req):
            req.timeout = connect_seconds
            return self.do_open(patient(http.client.HTTPSConnection), req,
                                context=self._context)

    return urllib.request.build_opener(PlainHandler, SecureHandler)


def _own_timeout(value):
    """The timeout somebody set, in seconds, or None."""
    try:
        seconds = float(value)
    except (TypeError, ValueError):
        return None
    return seconds if seconds > 0 else None


def make_http_request(config: dict) -> dict:
    """Make an HTTP request using urllib (no external dependencies)."""
    import urllib.request
    import urllib.error
    import urllib.parse

    url = config.get('url', '')
    method = config.get('method', 'GET').upper()
    headers = config.get('headers', {})
    body = config.get('body', '')
    timeout = _own_timeout(config.get('timeout'))

    if not url:
        return {'success': False, 'error': 'No URL configured', 'status_code': 0, 'body': ''}

    logging.info(f"🌐 {method} {url}")

    # Prepare request body
    data = None
    if body and method in ('POST', 'PUT', 'PATCH', 'DELETE'):
        if isinstance(body, dict):
            data = json.dumps(body).encode('utf-8')
            if 'Content-Type' not in headers:
                headers['Content-Type'] = 'application/json'
        elif isinstance(body, str):
            data = body.encode('utf-8')

    # Log headers (mask Authorization for security)
    if headers:
        safe_headers = {k: ('***' if k.lower() == 'authorization' else v) for k, v in headers.items()}
        logging.info(f"📋 Headers: {safe_headers}")

    if data:
        logging.info(f"📦 Body size: {len(data)} bytes")

    try:
        start_time = time.time()
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        if timeout is None:
            response = _patient_opener().open(req)
        else:
            response = urllib.request.urlopen(req, timeout=timeout)
        elapsed = round((time.time() - start_time) * 1000, 2)

        response_body = response.read().decode('utf-8', errors='replace')
        status_code = response.getcode()

        logging.info(f"✅ Response: {status_code} ({elapsed}ms)")
        logging.info(f"📄 Body length: {len(response_body)} chars")

        # Print the complete response in structured format
        logging.info(
            f"INI_SECTION_APIRER<<<\n"
            f"url: {url}\n"
            f"\n"
            f"{response_body}\n"
            f">>>END_SECTION_APIRER"
        )

        return {
            'success': True,
            'status_code': status_code,
            'body': response_body,
            'elapsed_ms': elapsed,
            'error': None
        }

    except urllib.error.HTTPError as e:
        elapsed = round((time.time() - start_time) * 1000, 2)
        error_body = ''
        try:
            error_body = e.read().decode('utf-8', errors='replace')
        except Exception:
            pass

        logging.warning(f"⚠️ HTTP Error: {e.code} {e.reason} ({elapsed}ms)")

        # Print the complete error response in structured format
        _err_body = error_body if error_body else f"HTTP {e.code}: {e.reason}"
        logging.info(
            f"INI_SECTION_APIRER<<<\n"
            f"url: {url}\n"
            f"\n"
            f"{_err_body}\n"
            f">>>END_SECTION_APIRER"
        )

        return {
            'success': False,
            'status_code': e.code,
            'body': error_body,
            'elapsed_ms': elapsed,
            'error': f"HTTP {e.code}: {e.reason}"
        }

    except urllib.error.URLError as e:
        elapsed = round((time.time() - start_time) * 1000, 2)
        logging.error(f"❌ URL Error: {e.reason} ({elapsed}ms)")

        # Print the error in structured format
        logging.info(
            f"INI_SECTION_APIRER<<<\n"
            f"url: {url}\n"
            f"\n"
            f"URL Error: {e.reason}\n"
            f">>>END_SECTION_APIRER"
        )

        return {
            'success': False,
            'status_code': 0,
            'body': '',
            'elapsed_ms': elapsed,
            'error': f"URL Error: {e.reason}"
        }

    except Exception as e:
        elapsed = round((time.time() - start_time) * 1000, 2)
        logging.error(f"❌ Request failed: {e} ({elapsed}ms)")

        # Print the error in structured format
        logging.info(
            f"INI_SECTION_APIRER<<<\n"
            f"url: {url}\n"
            f"\n"
            f"{e}\n"
            f">>>END_SECTION_APIRER"
        )

        return {
            'success': False,
            'status_code': 0,
            'body': '',
            'elapsed_ms': elapsed,
            'error': str(e)
        }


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
    config = load_config()

    # Write PID file immediately
    write_pid_file()
    if _IS_REANIMATED:
        logging.info(f"🔄 {CURRENT_DIR_NAME} REANIMATED (resuming from pause)")
        logging.info("=" * 60)

    try:
        target_agents = config.get('target_agents', [])
        expected_status = config.get('expected_status', 200)

        logging.info("🌐 APIRER AGENT STARTED")
        logging.info(f"🔗 URL: {config.get('url', 'NOT SET')}")
        logging.info(f"📡 Method: {config.get('method', 'GET')}")
        logging.info(f"🎯 Expected status: {expected_status}")
        logging.info(f"🎯 Targets: {target_agents}")

        # Make the HTTP request
        result = make_http_request(config)

        # Check expected status
        if expected_status and result['status_code'] != expected_status:
            # 201 instead of 200 is still a good answer; 404 or 500 is not.
            log_mismatch = logging.warning if result['success'] else logging.error
            log_mismatch(f"{'⚠️' if result['success'] else '❌'} Status mismatch: expected {expected_status}, got {result['status_code']}")
        elif result['success']:
            logging.info(f"✅ Status matches expected: {expected_status}")

        # Always trigger downstream agents regardless of success or failure
        total_triggered = 0
        if target_agents:
            wait_for_agents_to_stop(target_agents)
            logging.info(f"🚀 Triggering {len(target_agents)} downstream agents (result: {'SUCCESS' if result['success'] else 'ERROR'})...")
            for target in target_agents:
                if start_agent(target):
                    total_triggered += 1

        logging.info(f"🏁 Apirer agent finished. Status: {result['status_code']}, Triggered {total_triggered}/{len(target_agents)} agents.")

    finally:
        # Keep LED green briefly for visual feedback
        time.sleep(0.4)
        remove_pid_file()

    sys.exit(0)


if __name__ == "__main__":
    main()
