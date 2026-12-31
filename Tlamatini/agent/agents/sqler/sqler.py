# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)

import os
import sys
import logging
import yaml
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
import traceback
import time
import pyodbc


# >>> SHARED TIME LIMIT HELPERS (keep byte-identical in every agent that runs programs) >>>
def _shared_limit(own_value, entry, default):
    """Seconds a program may run.

    The agent's own setting wins. Without one, the general entry in Tlamatini's
    main config.json decides. ``default`` is used when neither holds a number.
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
    for value in values:
        if value is None or isinstance(value, bool):
            continue
        try:
            seconds = float(value)
        except (TypeError, ValueError):
            continue
        if math.isfinite(seconds) and seconds > 0:
            return min(seconds, 604800.0)
    return float(default)


def _stop_tree(process):
    """Stop a program and every program it started. Never raises."""
    import time
    known = {}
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
            children = {}
            for pid, parent in parents().items():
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
            if attempt and not found:
                break
            # Parents first: a stopped script must not leave its wrapper running.
            for victim in ([] if attempt else [process]) + found:
                try:
                    victim.kill()
                except Exception:
                    pass
            time.sleep(0.02)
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


def _run_bounded(cmd, timeout=None, input=None, capture_output=False, check=False, **options):
    """``subprocess.run`` that really stops the whole program at the time limit."""
    if input is not None:
        options['stdin'] = subprocess.PIPE
    if capture_output:
        options['stdout'] = subprocess.PIPE
        options['stderr'] = subprocess.PIPE
    started = __import__('time').time()
    process = subprocess.Popen(cmd, **options)
    process._tlm_started = started
    try:
        output, errors = process.communicate(input, timeout=timeout)
    except subprocess.TimeoutExpired as expired:
        _stop_tree(process)
        output, errors = expired.output, expired.stderr
        try:
            output, errors = process.communicate(timeout=5)
        except Exception:
            pass
        raise subprocess.TimeoutExpired(cmd, timeout, output=output, stderr=errors) from None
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


def _call_with_limit(function, seconds):
    """Run ``function``; False when it is still working at the limit.

    What the function raises is raised here. A Python call cannot be stopped
    from outside, so after False the caller must end the process.
    """
    import threading
    outcome = {}

    def work():
        try:
            function()
        except BaseException as error:
            outcome['error'] = error

    worker = threading.Thread(target=work, daemon=True)
    worker.start()
    worker.join(seconds)
    if worker.is_alive():
        return False
    if 'error' in outcome:
        raise outcome['error']
    return True

def get_agent_env(agent_name, pool_dir_name):
    agent_dir = os.path.dirname(os.path.realpath(__file__))
    
    new_env = os.environ.copy()
    new_env['PYTHON_HOME'] = f"{agent_dir};{os.path.join(agent_dir, '..')}"
    new_env['POOL_DIR_NAME'] = pool_dir_name
    return new_env

def start_agent(agent_name, pool_dir_name):
    agent_dir = os.path.dirname(os.path.realpath(__file__))
    agent_script_path = os.path.join(agent_dir, '..', agent_name, f'{agent_name}.py')
    # In a flow the folder has a number (sleeper_3) and the script does not (sleeper.py).
    base, _, number = agent_name.rpartition('_')
    if number.isdigit() and not os.path.exists(agent_script_path):
        agent_script_path = os.path.join(agent_dir, '..', agent_name, f'{base}.py')
    
    py_executable = sys.executable
    
    new_env = get_agent_env(agent_name, pool_dir_name)

    # Use CREATE_NEW_CONSOLE for Windows to run the agent in a new console window
    creationflags = subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0
    
    subprocess.Popen([py_executable, agent_script_path], env=new_env, creationflags=creationflags)


def is_agent_running(agent_name: str) -> bool:
    """Check if an agent is currently running by verifying its PID file and process."""
    agent_dir = os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', agent_name)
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


def main():
    os.environ['FOR_DISABLE_CONSOLE_CTRL_HANDLER'] = '1'
    
    agent_dir = os.path.dirname(os.path.realpath(__file__))
    os.chdir(agent_dir)
    
    # Use directory name for log file (e.g., sqler_1 -> sqler_1.log)
    CURRENT_DIR_NAME = os.path.basename(agent_dir)
    LOG_FILE_PATH = f"{CURRENT_DIR_NAME}.log"

    # Reanimation detection: AGENT_REANIMATED=1 means resume from pause
    _is_reanimated = os.environ.get('AGENT_REANIMATED') == '1'
    if not _is_reanimated:
        open(LOG_FILE_PATH, 'w').close()

    logging.basicConfig(level=logging.INFO,
                        format='%(asctime)s - %(levelname)s - %(message)s',
                        filename=LOG_FILE_PATH,
                        filemode='a',
                        encoding='utf-8')

    # Also log to console
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
    logging.getLogger().addHandler(console_handler)

    pid = os.getpid()
    with open('agent.pid', 'w') as f:
        f.write(str(pid))

    if _is_reanimated:
        logging.info(f"🔄 {CURRENT_DIR_NAME} REANIMATED (resuming from pause)")
        logging.info("=" * 60)
    logging.info(f"🚀 SQLer Agent started with PID: {pid}")

    timed_out = False
    try:
        config = yaml.safe_load(open("config.yaml"))
        
        sql_config = config.get('sql_connection', {})
        driver = sql_config.get('driver', '{ODBC Driver 17 for SQL Server}')
        server = sql_config.get('server', 'localhost')
        database = sql_config.get('database', '')
        username = sql_config.get('username', '')
        password = sql_config.get('password', '')

        logging.info(f"Loaded config. Server: '{server}', Database: '{database}', Driver: '{driver}'")

        conn_str = f"DRIVER={driver};SERVER={server};DATABASE={database};"
        if username and password:
            conn_str += f"UID={username};PWD={password};"
        else:
            conn_str += "Trusted_Connection=yes;"

        logging.info("Connecting to SQL Server...")
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        logging.info("Connected to SQL Server successfully.")
        
        script_to_execute = config.get('script')
        
        if script_to_execute:
            logging.info("Executing custom script...")
            try:
                # The script is executed in an environment that has 'cursor' and 'logging' available.
                exec_globals = {'cursor': cursor, 'logging': logging, 'conn': conn}
                limit = _shared_limit(config.get('command_timeout_seconds'), 'command_timeout_seconds', 86400)
                if _call_with_limit(lambda: exec(script_to_execute, exec_globals), limit):
                    conn.commit()
                    logging.info("✅ Script executed successfully.")
                else:
                    timed_out = True
                    logging.error(f"❌ Script execution timed out ({limit:g}s limit)")
                    try:
                        cursor.cancel()
                    except Exception:
                        pass
            except Exception as e:
                logging.error(f"❌ Error executing script: {e}")
                logging.error(traceback.format_exc())
                conn.rollback()
        else:
            logging.warning("⚠️ NOTHING DONE: no 'script' configured, so no SQL was run.")
        
        # At the limit the script may still hold the connection. Ending the
        # process below closes it, and the server undoes the open transaction.
        if not timed_out:
            cursor.close()
            conn.close()

        target_agents = config.get('target_agents', [])
        if target_agents:
            wait_for_agents_to_stop(target_agents)
            logging.info(f"Starting {len(target_agents)} dependent target agent(s)...")
        for target_agent_name in target_agents:
            logging.info(f"--> Starting target agent: {target_agent_name}")
            start_agent(target_agent_name, target_agent_name)
            
    except Exception as e:
        logging.error(f"❌ An error occurred: {e}")
        logging.error(traceback.format_exc())
    finally:
        if os.path.exists('agent.pid'):
            os.remove('agent.pid')
        logging.info("🛑 SQLer Agent stopped.")
    if timed_out:
        logging.shutdown()
        os._exit(1)

if __name__ == "__main__":
    main()
