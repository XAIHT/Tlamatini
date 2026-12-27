# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
# Deleter Agent - Deterministic agent to delete files
# Triggers: Immediate or Event-based (Source Log)
# Action: Delete files based on patterns (supports wildcards)

import os
import sys

# FIX: Disable Intel Fortran runtime Ctrl+C handler
os.environ['FOR_DISABLE_CONSOLE_CTRL_HANDLER'] = '1'

import time
import yaml
import logging
import shutil
import glob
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
from typing import List, Dict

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

REANIM_FILE = "reanim.pos"

# Machine-noise directories, pruned unless the caller names one.
NOISE_DIRS = ('.git', '__pycache__', '.ruff_cache', '.mypy_cache',
              '.pytest_cache', 'node_modules', 'site-packages')


def _drop_noise(paths, pattern):
    asked = str(pattern).lower()
    active = [d for d in NOISE_DIRS if d.lower() not in asked]
    if not active:
        return paths
    kept = []
    for p in paths:
        try:
            parts = {seg.lower() for seg in os.path.normpath(p).split(os.sep)}
        except Exception:
            kept.append(p)
            continue
        if any(d in parts for d in active):
            continue
        kept.append(p)
    return kept


def _glob_all(pattern, recursive):
    """Glob including dot-directories, with machine noise pruned."""
    try:
        found = glob.glob(pattern, recursive=recursive, include_hidden=True)
    except TypeError:                      # Python < 3.11
        found = glob.glob(pattern, recursive=recursive)
    return _drop_noise(found, pattern)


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

def save_reanim_offsets(offsets: Dict[str, int]):
    try:
        with open(REANIM_FILE, "w", encoding="utf-8") as f:
            yaml.dump(offsets, f)
    except Exception as e:
        logging.warning(f"⚠️ Warning: Could not save reanimation offsets: {e}")

def load_reanim_offsets() -> Dict[str, int]:
    if not os.path.exists(REANIM_FILE):
        return {}
    try:
        with open(REANIM_FILE, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            return data if data else {}
    except Exception as e:
        logging.warning(f"⚠️ Warning: Could not load reanimation offsets: {e}")
        return {}

def resolve_log_paths(source_agents: List[str]) -> List[str]:
    """
    Resolves agent names to their log file paths in the pool directory.
    Assumes standard pool structure: .../pool/{agent_name}/{agent_name}.log
    """
    resolved_paths = []
    # Current dir is .../pool/{deleter_agent_name}/
    pool_dir = os.path.dirname(os.getcwd()) # Go up one level to pool dir
    
    for agent_name in source_agents:
        if not agent_name:
            continue
        
        # Agent folder name usually matches agent_name (e.g. monitor_log_1)
        # Log file is inside that folder with same name + .log
        log_path = os.path.join(pool_dir, agent_name, f"{agent_name}.log")
        
        if os.path.exists(log_path):
            resolved_paths.append(log_path)
            logging.info(f"🔗 Resolved log path for {agent_name}: {log_path}")
        else:
            logging.warning(f"⚠️ Could not find log file for agent: {agent_name} at {log_path}")
            
    return resolved_paths

def parse_exclusions(filetype_exclusions: str) -> tuple:
    """
    Parse a comma-separated exclusions string into (excluded_extensions, excluded_filenames).
    """
    excluded_extensions = set()
    excluded_filenames = set()
    if not filetype_exclusions or not filetype_exclusions.strip():
        return excluded_extensions, excluded_filenames
    for entry in filetype_exclusions.split(','):
        entry = entry.strip()
        if not entry:
            continue
        if '.' in entry and not entry.startswith('.'):
            excluded_filenames.add(entry.lower())
        elif entry.startswith('.') and len(entry) > 1 and '.' not in entry[1:]:
            excluded_filenames.add(entry.lower())
        else:
            ext = entry.lower() if entry.startswith('.') else f".{entry.lower()}"
            excluded_extensions.add(ext)
    return excluded_extensions, excluded_filenames


def is_excluded(file_path: str, excluded_extensions: set, excluded_filenames: set) -> bool:
    """Check if a file matches any exclusion rule."""
    if not excluded_extensions and not excluded_filenames:
        return False
    basename = os.path.basename(file_path).lower()
    ext = os.path.splitext(file_path)[1].lower()
    return ext in excluded_extensions or basename in excluded_filenames


# Directory basenames that must NEVER be deleted as a whole tree, no matter what.
# (Checked case-insensitively, and only when the path is an existing directory.)
_UNTOUCHABLE_DIRECTORIES = {
    'agent', 'agents', 'tlamatini', 'migrations', 'skills_pkg', 'static',
    'staticfiles', 'templates', 'security', 'security_logs', 'db', 'backups',
    'acpx', 'services', 'rag', 'windows', 'system32', 'users', 'python',
}


def refusal_reason(path: str, base_dir: str = '') -> str:
    """Return WHY ``path`` must NOT be deleted, or ``''`` when deletion is allowed.

    A reason STRING (not a bool) so the log can say *why* it refused.

    FAILS TOWARD SAFETY: when in doubt, REFUSE. Losing the user's work is worse
    than sparing something genuinely disposable -- the second is fixed by asking
    again; the first sometimes is not fixable at all. This guard exists because
    ``target_path=<a directory>`` once meant "delete that directory" and erased a
    whole agent/ tree (764 files).
    """
    try:
        real = os.path.realpath(path)
    except Exception:
        return 'the path could not be resolved'

    # 1. A drive root, or one level below it (C:\, C:\Windows, C:\Users, ...).
    _drive, rest = os.path.splitdrive(real)
    parts = [p for p in rest.replace('\\', '/').split('/') if p]
    if len(parts) < 2:
        return 'it is at (or one level below) the drive root'

    # 2. The working directory (target_path) itself, or an ANCESTOR of it.
    if base_dir:
        try:
            base_real = os.path.realpath(base_dir)
            if real == base_real:
                return 'it is the working directory (target_path), not a target'
            if base_real.lower().startswith(real.lower() + os.sep):
                return 'it is an ancestor of the working directory'
        except Exception:
            return 'it could not be compared against the working directory'

    # 3. An ancestor of this agent's own code: deleting it kills the Deleter.
    try:
        me = os.path.realpath(os.path.dirname(os.path.abspath(__file__)))
        if me == real or me.lower().startswith(real.lower() + os.sep):
            return 'it contains the Deleter itself'
    except Exception:
        pass

    # 4. The root of a git repository.
    if os.path.isdir(os.path.join(real, '.git')):
        return 'it is the root of a git repository'

    # 5. A protected application / user-state directory, by name.
    if os.path.isdir(real) and os.path.basename(real).lower() in _UNTOUCHABLE_DIRECTORIES:
        return 'it is a protected application directory (%s)' % os.path.basename(real)

    return ''


def perform_delete_operations(files_to_delete: List[str], recursive: bool = False, excluded_extensions: set = None, excluded_filenames: set = None, base_dir: str = '', allow_directory_delete: bool = False):
    """
    Executes the delete operation for the given list of file patterns.
    When recursive=True, injects **/ to scan subdirectories.

    SAFETY: every candidate path is judged by ``refusal_reason()`` first, and a
    whole DIRECTORY tree is deleted only when ``allow_directory_delete`` is True.
    Refusals are counted and logged with their reason (a silent refusal is a bug).
    """
    total_success = 0
    total_failed = 0
    total_refused = 0

    for original_pattern in files_to_delete:
        patterns_to_check = [original_pattern]
        # Enhancement: Treat *.* as * to include items without extensions (common Windows expectation)
        if original_pattern.endswith('*.*'):
             patterns_to_check.append(original_pattern[:-3] + '*')

        processed_paths = set()

        for pattern in patterns_to_check:
            # When recursive, inject **/ before the filename portion if not already present
            if recursive and '**' not in pattern and any(c in pattern for c in ['*', '?']):
                parent = os.path.dirname(pattern)
                filename_part = os.path.basename(pattern)
                pattern = os.path.join(parent, '**', filename_part) if parent else os.path.join('**', filename_part)
                logging.info(f"🔄 Recursive mode: expanded pattern to '{pattern}'")
            # Handle wildcards
            files_found = _glob_all(pattern, recursive)
            if not files_found:
                if pattern == original_pattern:  # report once per original pattern
                    if any(c in original_pattern for c in '*?['):
                        logging.warning(f"⚠️ No files matched pattern: {original_pattern}")
                    else:
                        logging.info(f"ℹ️ Not found (nothing to delete): {original_pattern}")
                continue
            
            for file_path in files_found:
                if file_path in processed_paths:
                    continue
                processed_paths.add(file_path)

                if is_excluded(file_path, excluded_extensions or set(), excluded_filenames or set()):
                    logging.info(f"🚫 Excluded: {file_path}")
                    continue

                filename = os.path.basename(file_path)

                # SAFETY GATE: never delete a protected / ancestor / working
                # directory. A silent refusal is its own bug, so the reason is logged.
                _why = refusal_reason(file_path, base_dir)
                if _why:
                    logging.warning(f"🛡️ REFUSED to delete {file_path}: {_why}")
                    total_refused += 1
                    continue

                try:
                    if os.path.isdir(file_path):
                        if not allow_directory_delete:
                            logging.warning(
                                f"🛡️ REFUSED to delete directory {file_path}: "
                                "allow_directory_delete is false "
                                "(set it true to delete a whole tree on purpose)"
                            )
                            total_refused += 1
                            continue
                        # Directory Deletion - force remove entire tree
                        shutil.rmtree(file_path)
                        logging.info(f"🗑️ Deleted Folder: {file_path}")
                        total_success += 1

                    elif os.path.isfile(file_path):
                        # File Deletion
                        os.remove(file_path)
                        logging.info(f"🗑️ Deleted File: {file_path}")
                        total_success += 1
                
                except Exception as e:
                    logging.error(f"❌ Failed to delete {filename}: {e}")
                    total_failed += 1

    logging.info(f"✅ Deletion Completed. Success: {total_success}, Failed: {total_failed}, Refused: {total_refused}")
    if not total_success:
        logging.warning(f"⚠️ NOTHING DONE: nothing was deleted ({total_failed} failed, {total_refused} refused, the rest not found or excluded).")


def check_log_for_event(log_path: str, offset: int, event_string: str) -> tuple:
    if not os.path.exists(log_path):
        return False, offset

    try:
        file_size = os.path.getsize(log_path)
        if file_size < offset:
             offset = 0 # Rotation detected
        
        with open(log_path, "r", encoding="utf-8", errors="replace") as f:
            f.seek(offset)
            new_content = f.read()
            new_offset = f.tell()

        if event_string in new_content:
            return True, new_offset
        
        return False, new_offset

    except Exception as e:
        logging.error(f"Error reading log {log_path}: {e}")
        return False, offset

def main():
    config = load_config()
    
    # Configuration
    trigger_mode = config.get('trigger_mode', 'immediate') # 'immediate' or 'event'

    # Build the delete list ROBUSTLY: honor files_to_delete (a list) PLUS the
    # intuitive single-target keys a caller or the LLM may use (target_path / path /
    # file / file_path / target / pattern / paths), so the Deleter deletes EXACTLY
    # what it is told no matter which key was used. Each value may be one path/glob
    # or a list. (Previously only files_to_delete was read, so a target_path was
    # silently dropped and the template default ran instead.)
    files_to_delete = config.get('files_to_delete', []) or []
    if isinstance(files_to_delete, str):
        files_to_delete = [files_to_delete]
    files_to_delete = [str(p).strip() for p in files_to_delete if str(p).strip()]
    # ⚠️ target_path is the WORKING DIRECTORY, not a delete target. Every other
    #    alias below names a THING to delete; target_path names WHERE to work.
    #    Lumping it in with the others once erased a whole agent/ tree (764 files)
    #    because target_path=<dir> silently meant "delete <dir>". It is now the
    #    base a relative target is resolved against -- never itself a target.
    base_dir = str(config.get('target_path') or '').strip()
    for _alias in ('path', 'file', 'file_path', 'target', 'pattern', 'paths'):   # target_path REMOVED
        _val = config.get(_alias)
        if isinstance(_val, str) and _val.strip():
            files_to_delete.append(_val.strip())
        elif isinstance(_val, (list, tuple)):
            files_to_delete.extend([str(v).strip() for v in _val if str(v).strip()])
    _seen = set()
    files_to_delete = [p for p in files_to_delete if not (p in _seen or _seen.add(p))]
    if files_to_delete and base_dir:
        # Explicit targets + a working directory: resolve relative targets against
        # it, leave absolute paths alone. "delete these files inside that folder"
        # now does exactly that -- and never deletes the folder itself.
        files_to_delete = [p if os.path.isabs(p) else os.path.join(base_dir, p)
                           for p in files_to_delete]
    elif not files_to_delete and base_dir:
        # Only target_path was given: act on it directly (backward compatible),
        # but do NOT also treat it as the working directory, so refusal_reason
        # judges it on its own (a lone target_path=<dir> is still refused unless
        # allow_directory_delete, and a lone target_path=<file/glob> still works).
        files_to_delete = [base_dir]
        base_dir = ''
    # Deleting a whole DIRECTORY tree must be a deliberate, stated act.
    allow_directory_delete = str(config.get('allow_directory_delete', False)).strip().lower() in ('true', '1', 'yes', 'on')

    source_agents = config.get('source_agents', []) # List of source agents for event triggering
    recursive = config.get('recursive', False)
    filetype_exclusions = config.get('filetype_exclusions', '')
    excl_exts, excl_names = parse_exclusions(filetype_exclusions)

    target_agents = config.get('target_agents', [])
    trigger_event_string = config.get('trigger_event_string', 'EVENT DETECTED')
    poll_interval = config.get('poll_interval', 5)

    if _IS_REANIMATED:
        logging.info(f"🔄 {CURRENT_DIR_NAME} REANIMATED (resuming from pause)")
        logging.info("=" * 60)
    logging.info("🔥 DELETER AGENT STARTED")
    logging.info(f"⚙️ Mode: {trigger_mode}")
    logging.info(f"🔄 Recursive: {recursive}")
    if filetype_exclusions:
        logging.info(f"🚫 Exclusions: {filetype_exclusions}")
    logging.info(f"📂 Files to delete: {files_to_delete}")
    logging.info(f"🛡️ Working dir (target_path): {base_dir or '(none)'} | allow_directory_delete: {allow_directory_delete}")
    logging.info(f"🎯 Targets: {target_agents}")

    # PID Management
    PID_FILE = "agent.pid"
    
    # Write PID file immediately
    try:
        with open(PID_FILE, "w") as f:
            f.write(str(os.getpid()))
    except Exception as e:
        logging.error(f"❌ Failed to write PID file: {e}")

    try:
        if not files_to_delete:
            logging.error("❌ No files to delete configured.")
            if target_agents:
                wait_for_agents_to_stop(target_agents)
                logging.info(f"🚀 Triggering {len(target_agents)} downstream agents...")
                for target in target_agents:
                    start_agent(target)
            return  # Will trigger finally block

        if trigger_mode.lower() == 'immediate':
            logging.info("🚀 Executing immediate deletion...")

            try:
                perform_delete_operations(files_to_delete, recursive=recursive, excluded_extensions=excl_exts, excluded_filenames=excl_names, base_dir=base_dir, allow_directory_delete=allow_directory_delete)
            except Exception as e:
                logging.error(f"❌ Operation terminated with error: {e}")
                logging.warning("⚠️ Proceeding to downstream agents despite errors...")

            # Trigger downstream agents
            if target_agents:
                wait_for_agents_to_stop(target_agents)
                logging.info(f"🚀 Triggering {len(target_agents)} downstream agents...")
                triggered_count = 0
                for target in target_agents:
                    logging.info(f"   ► Triggering: {target}")
                    if start_agent(target):
                        triggered_count += 1
                logging.info(f"✨ Triggered {triggered_count}/{len(target_agents)} agents.")
            else:
                logging.info("ℹ️ No downstream agents configured.")

            logging.info("🏁 Immediate task finished. Exiting.")

        elif trigger_mode.lower() == 'event':
            log_paths = resolve_log_paths(source_agents)
            
            if not log_paths:
                logging.error("❌ No valid source agent logs found for event mode.")
                if target_agents:
                    wait_for_agents_to_stop(target_agents)
                    logging.info(f"🚀 Triggering {len(target_agents)} downstream agents...")
                    for target in target_agents:
                        start_agent(target)
                return  # Will trigger finally block
                 
            logging.info(f"👀 Monitoring {len(log_paths)} log(s)")
            logging.info(f"WAITING FOR: '{trigger_event_string}'")

            offsets = load_reanim_offsets()
            
            # Initialize offsets for new logs
            for path in log_paths:
                if path not in offsets:
                    offsets[path] = 0

            while True:
                any_event_triggered = False
                
                for path in log_paths:
                    current_offset = offsets.get(path, 0)
                    event_found, new_offset = check_log_for_event(path, current_offset, trigger_event_string)
                    
                    offsets[path] = new_offset
                    
                    if event_found:
                        logging.info(f"🚨 EVENT DETECTED in {os.path.basename(path)}")
                        any_event_triggered = True

                save_reanim_offsets(offsets)

                if any_event_triggered:
                    logging.info("🚀 Executing deletion...")
                    perform_delete_operations(files_to_delete, recursive=recursive, excluded_extensions=excl_exts, excluded_filenames=excl_names, base_dir=base_dir, allow_directory_delete=allow_directory_delete)
                    
                    # Trigger downstream agents
                    if target_agents:
                        wait_for_agents_to_stop(target_agents)
                        logging.info(f"🚀 Triggering {len(target_agents)} downstream agents...")
                        for target in target_agents:
                            start_agent(target)

                    logging.info("💤 Waiting for next event...")

                time.sleep(poll_interval)

        else:
            logging.error(f"❌ Unknown trigger mode: {trigger_mode}")

    except KeyboardInterrupt:
        logging.info("\n⛔ Deleter agent stopped by user.")
    except Exception as e:
        logging.error(f"❌ Deleter agent error: {e}")
    finally:
        # Keep LED green for 400ms for visual feedback
        time.sleep(0.4)
        # Cleanup PID file
        try:
            if os.path.exists(PID_FILE):
                os.remove(PID_FILE)
        except Exception as e:
            logging.error(f"❌ Failed to remove PID file: {e}")


# Helper functions for Agent Triggering (Adapted from Mover)


def get_pool_path() -> str:
    """Get the pool directory path where deployed agents reside."""
    if getattr(sys, 'frozen', False):
        return os.path.join(os.path.dirname(sys.executable), 'agents', 'pools')
    else:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Check if deployed in session: pools/<session_id>/<agent_dir>
        parent = os.path.dirname(current_dir)
        grandparent = os.path.dirname(parent)
        if os.path.basename(grandparent) == 'pools':
            return parent
            
        # Fallback: agents/<agent_name> -> agents/pools
        return os.path.join(os.path.dirname(current_dir), 'pools')

def get_agent_directory(agent_name: str) -> str:
    # agents are in pool dir
    return os.path.join(get_pool_path(), agent_name)

def get_agent_script_path(agent_name: str) -> str:
    agent_dir = get_agent_directory(agent_name)
    
    if os.path.exists(os.path.join(agent_dir, f"{agent_name}.py")):
        return os.path.join(agent_dir, f"{agent_name}.py")
        
    # Try removing ID suffix
    parts = agent_name.rsplit('_', 1)
    if len(parts) == 2 and parts[1].isdigit():
        base = parts[0]
        if os.path.exists(os.path.join(agent_dir, f"{base}.py")):
             return os.path.join(agent_dir, f"{base}.py")
             
    # Fallback to finding any .py that matches?
    return os.path.join(agent_dir, f"{agent_name}.py")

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

        # Write PID file for fast status checking (reduces race condition)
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




if __name__ == "__main__":
    main()
