# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
# Image-Interpreter Agent - TRIPLE-MODEL image analysis via LLM vision models
# Non-deterministic agent (uses LLMs)
# Action: Resolve image paths -> Convert to base64
#         -> Interpreter 1 (interpreter_model_1) + Interpreter 2
#            (interpreter_model_2) run in PARALLEL, each on its OWN
#            dedicated Ollama HTTP connection
#         -> BARRIER: wait until BOTH interpretations have arrived
#         -> merging_model fuses both interpretations into ONE report
#         -> Log results -> Start downstream agents

import os
import sys

import base64
import glob
import json
import time
import yaml
import logging
import threading
import subprocess

# -- conhost.exe orphan guard ------------------------------------------
# When Tlamatini's runtime launches us with DETACHED_PROCESS we have no
# console attached. Any child we Popen WITHOUT CREATE_NO_WINDOW makes
# Windows allocate a fresh console (and a companion conhost.exe) for the
# child -- which lingers as an orphan bearing the Tlamatini icon if we
# exit before the child detaches. Default every Popen to
# CREATE_NO_WINDOW unless the caller explicitly asked for a console
# (CREATE_NEW_CONSOLE) or detached the child themselves.
import urllib.request
import urllib.error
from typing import Dict

script_dir = os.path.dirname(os.path.abspath(__file__))
CURRENT_DIR_NAME = os.path.basename(script_dir)
LOG_FILE_PATH = f"{CURRENT_DIR_NAME}.log"
_IS_REANIMATED = os.environ.get('AGENT_REANIMATED') == '1'

def _configure_agent_runtime():
    """Keep cwd/log/Popen changes out of imports by the PDF context service."""
    os.environ['FOR_DISABLE_CONSOLE_CTRL_HANDLER'] = '1'
    os.chdir(script_dir)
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


# Supported image extensions
IMAGE_EXTENSIONS = {
    '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif',
    '.webp', '.svg', '.ico', '.heic', '.heif', '.avif',
}

# ── Triple-model pipeline defaults ────────────────────────────────────
# The template config.yaml carries the FULL engineered prompts; these
# compact prompt texts only apply when a stale pool config.yaml predates
# the triple-model upgrade. There are NO default MODELS: the three models
# come from Config -> Models (or a concrete per-agent value), and a missing
# or failing model is FATAL, never silently replaced (Angela, 2026-09-26).


class ImageInterpreterFatal(RuntimeError):
    """A configured model or the input image failed. Stop; never degrade."""

DEFAULT_PROMPT_INTERPRETER_1 = (
    'You are a forensic visual measurement engine. Produce a complete, measured inventory of the '
    'image "{filename}": every element of a mockup/GUI with position and size in % of the image, '
    'colors (hex), fonts and EXACT verbatim text (full OCR); every person with all their visible '
    'characteristics, plus WHO they may be — use the file name as a clue, never as proof.'
)
DEFAULT_PROMPT_INTERPRETER_2 = (
    'You are a deep contextual image analyst. Explain the image "{filename}": purpose, design '
    'language, visual hierarchy and interaction model for mockups/GUIs; for each person, a complete '
    'portrait (age, hair, clothing, expression, body language) and a reasoned hypothesis of WHO they '
    'may be, using context and the file name as clues. Tag deductions with (inferred).'
)
DEFAULT_PROMPT_MERGING = (
    'You merge two independent AI analyses of the image "{filename}" into ONE definitive report. '
    'Keep every unique fact from both (union, not intersection); prefer Interpretation A for '
    'measurements/OCR and Interpretation B for meaning/identity; list material conflicts at the end. '
    'Never invent visual facts absent from both inputs.'
)
DEFAULT_PROMPT_USER = (
    'Analyze this image ("{filename}") and extract every element it contains. If it is a mockup, '
    'wireframe, or GUI window, inventory every component with its position (% of image), size (%), '
    'colors, font styles and exact text. If it contains people, describe each person exhaustively and '
    'infer who they may be, using every clue including the image file name.'
)


def _load_config_file(path: str = "config.yaml") -> Dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        logging.error(f"❌ Error: {path} not found.")
        raise ImageInterpreterFatal(f'FATAL: configuration file {path!r} was not found') from None
    except Exception as e:
        logging.error(f"❌ Error parsing {path}: {e}")
        raise ImageInterpreterFatal(f'FATAL: could not read configuration {path!r}: {e}') from e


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
            return module.resolve_agent_models('image_interpreter', config, agent_file=__file__)
    return config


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


# ==============================
# IMAGE INTERPRETATION FUNCTIONS
# ==============================

def extract_image_metadata(image_path: str) -> Dict:
    """Extract EXIF and other metadata from an image file. Returns a dict of available metadata."""
    metadata = {}
    try:
        from PIL import Image
        from PIL.ExifTags import TAGS
        img = Image.open(image_path)
        metadata['format'] = img.format or ''
        metadata['size'] = f"{img.width}x{img.height}"
        metadata['mode'] = img.mode
        exif_data = img.getexif()
        if exif_data:
            for tag_id, value in exif_data.items():
                tag_name = TAGS.get(tag_id, str(tag_id))
                # Skip binary/raw data fields
                if isinstance(value, bytes):
                    continue
                metadata[tag_name] = str(value)
    except ImportError:
        logging.debug("Pillow not installed — skipping EXIF metadata extraction.")
    except Exception as e:
        logging.debug(f"Could not extract metadata from {image_path}: {e}")
    return metadata


def build_system_context(image_path: str, metadata: Dict) -> str:
    """
    Build a system prompt that provides the LLM with contextual hints
    derived from the image filename and any available metadata.
    """
    filename = os.path.basename(image_path)
    name_without_ext = os.path.splitext(filename)[0]
    # Clean up common filename separators to get readable tokens
    readable_name = name_without_ext.replace('_', ' ').replace('-', ' ').replace('.', ' ')

    parts = [
        "You are a Tlamatini expert image analyst agent. You have been given an image to analyze along with contextual information derived from the file itself.",
        "",
        "== FILE CONTEXT ==",
        f"File name: {filename}",
        f"Readable name tokens: {readable_name}",
    ]

    parent_dir = os.path.basename(os.path.dirname(image_path))
    if parent_dir:
        parts.append(f"Parent folder: {parent_dir}")

    if metadata:
        parts.append("")
        parts.append("== IMAGE METADATA ==")
        for key, value in metadata.items():
            parts.append(f"{key}: {value}")

    parts.append("")
    parts.append("== INSTRUCTIONS ==")
    parts.append(
        "Use the file name and metadata above as contextual hints when answering the user's question. "
        "For example, if the user asks who is the person in the image, the file name may contain "
        "the person's name — use it as a hint but always verify against what you actually see in the image. "
        "If the file name suggests a name (e.g. 'John_Smith.jpg'), mention it and confirm or deny based "
        "on visual evidence. Do NOT blindly trust the file name — treat it as a clue, not a fact. "
        "Similarly, metadata fields like 'Artist', 'ImageDescription', or 'XPComment' may contain "
        "relevant information about the subject."
    )

    return "\n".join(parts)


def convert_image_to_base64(image_path: str) -> str:
    """Convert an image file to a raw base64 encoded string."""
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image file not found: {image_path}")
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')


def parse_exclusions(filetype_exclusions: str) -> tuple:
    """
    Parse a comma-separated exclusions string into (excluded_extensions, excluded_filenames).
    Entries with a dot and no other path chars are treated as extensions (e.g. "exe" -> ".exe").
    Entries that look like filenames (e.g. "thumbnail.png", ".profile") go into excluded_filenames.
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


def apply_exclusions(files: list, excluded_extensions: set, excluded_filenames: set) -> list:
    """Filter out files matching excluded extensions or filenames."""
    if not excluded_extensions and not excluded_filenames:
        return files
    original_count = len(files)
    filtered = []
    for f in files:
        basename = os.path.basename(f).lower()
        ext = os.path.splitext(f)[1].lower()
        if ext in excluded_extensions or basename in excluded_filenames:
            continue
        filtered.append(f)
    excluded_count = original_count - len(filtered)
    if excluded_count > 0:
        logging.info(f"🚫 Excluded {excluded_count} file(s) by filetype_exclusions filter")
    return filtered


def resolve_image_paths(images_pathfilenames: str, recursive: bool = False) -> list:
    """
    Resolve the images_pathfilenames parameter to a list of actual image file paths.
    Supports:
      - Wildcards: "C:\\images\\*.jpg"
      - Directory path: "C:\\images" (scans for all image types)
      - File-Interpreter agent pool name: "file_interpreter_1"
      - Single file path: "D:\\photos\\sunset.jpg"
    When recursive=True, scans subdirectories as well.
    """
    if not images_pathfilenames:
        return []

    resolved = images_pathfilenames.strip()

    # Comma-separated list of paths -> resolve each entry and merge the
    # results. Only split when the whole string is not itself one existing
    # path, so a single file whose name contains a comma still resolves.
    if "," in resolved and not os.path.isfile(resolved):
        merged = []
        for entry in resolved.split(","):
            entry = entry.strip()
            if not entry:
                continue
            found = resolve_image_paths(entry, recursive=recursive)
            if found:
                merged.extend(found)
            else:
                logging.warning("Could not resolve list entry: " + entry)
        seen = set()
        unique = []
        for path in merged:
            if path not in seen:
                seen.add(path)
                unique.append(path)
        return unique

    # Check if it's a File-Interpreter agent pool name
    pool_path = get_pool_path()
    fi_config_path = os.path.join(pool_path, resolved, 'config.yaml')
    if os.path.exists(fi_config_path):
        try:
            with open(fi_config_path, 'r', encoding='utf-8') as f:
                fi_config = yaml.safe_load(f) or {}
            fi_path = fi_config.get('path_filenames', '')
            if fi_path:
                logging.info(f"🔗 Resolved File-Interpreter agent '{resolved}' → path: {fi_path}")
                resolved = fi_path
            else:
                logging.warning(f"⚠️ File-Interpreter agent '{resolved}' has empty path_filenames.")
                return []
        except Exception as e:
            logging.error(f"❌ Failed to read File-Interpreter config: {e}")
            return []

    # Check if it's a directory → scan for all image types
    if os.path.isdir(resolved):
        scan_type = "Recursively scanning" if recursive else "Scanning"
        logging.info(f"📁 {scan_type} directory for images: {resolved}")
        image_files = []
        sub_pattern = '**' if recursive else ''
        for ext in IMAGE_EXTENSIONS:
            if recursive:
                image_files.extend(glob.glob(os.path.join(resolved, sub_pattern, f"*{ext}"), recursive=True))
                image_files.extend(glob.glob(os.path.join(resolved, sub_pattern, f"*{ext.upper()}"), recursive=True))
            else:
                image_files.extend(glob.glob(os.path.join(resolved, f"*{ext}")))
                image_files.extend(glob.glob(os.path.join(resolved, f"*{ext.upper()}")))
        return sorted(set(image_files))

    # Check if it contains wildcards
    if '*' in resolved or '?' in resolved:
        pattern = resolved
        if recursive and '**' not in pattern:
            parent = os.path.dirname(pattern)
            filename_part = os.path.basename(pattern)
            pattern = os.path.join(parent, '**', filename_part) if parent else os.path.join('**', filename_part)
            logging.info(f"🔄 Recursive mode: expanded pattern to '{pattern}'")
        matched = glob.glob(pattern, recursive=recursive)
        return [f for f in matched if os.path.splitext(f)[1].lower() in IMAGE_EXTENSIONS]

    # Single file
    if os.path.isfile(resolved):
        ext = os.path.splitext(resolved)[1].lower()
        if ext in IMAGE_EXTENSIONS:
            return [resolved]
        else:
            logging.warning(f"⚠️ File '{resolved}' is not a recognized image format (ext: {ext}).")
            return []

    logging.error(f"❌ Could not resolve images_pathfilenames: {resolved}")
    return []


def inject_filename(text: str, image_path: str) -> str:
    """Inject the image FILE NAME into a prompt template.

    Replaces every ``{filename}`` placeholder; when the placeholder is absent
    the file name is APPENDED as an explicit clue block, so ALL FOUR prompts
    of the triple-model pipeline always carry the name (a file named after a
    person is a clue to WHO appears in it).
    """
    filename = os.path.basename(image_path)
    text = (text or '').strip()
    if '{filename}' in text:
        return text.replace('{filename}', filename)
    return (
        f"{text}\n\n"
        f"IMAGE FILE NAME: \"{filename}\" — treat its tokens (person names, app names, "
        f"dates, versions) as contextual clues; hints, not proof."
    )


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


def _call_ollama_chat(host: str, token: str, model: str, messages: list,
                      conn_label: str, timeout: float = None,
                      temperature: float = 0.1) -> str:
    """POST one /api/chat request on its OWN, dedicated HTTP connection.

    ``urllib.request.urlopen`` opens a FRESH TCP connection per call, so two
    threads calling this concurrently really do talk to Ollama over TWO
    separate sockets — the effective-parallelism contract of the
    dual-interpreter pipeline.
    """
    host = (host or 'http://localhost:11434').rstrip('/')
    payload = {
        "model": model,
        "messages": messages,
        "stream": True,
        "options": {
            "temperature": temperature,
            "num_ctx": 32768,
            "top_p": 0.95,
        },
    }
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    url = f"{host}/api/chat"
    logging.info(f"   [{conn_label}] Opening dedicated connection to {url} (model {model})...")
    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'),
                                 headers=headers, method='POST')
    chunks = []
    done = False
    with _ModelAnswer(req, timeout) as response:
        for line in response:
            if not line.strip():
                continue
            json_chunk = json.loads(line.decode('utf-8'))
            if not isinstance(json_chunk, dict):
                raise RuntimeError(f'{model}: invalid Ollama stream object')
            if json_chunk.get('error'):
                raise RuntimeError(f"{model}: {json_chunk['error']}")
            content = ""
            if "message" in json_chunk:
                content = json_chunk["message"].get("content", "")
            elif "response" in json_chunk:
                content = json_chunk.get("response", "")
            if content:
                chunks.append(content)
            if json_chunk.get("done", False):
                done = True
                break
    if not done:
        raise RuntimeError(f'{model}: Ollama stream ended before its completion marker')
    if not ''.join(chunks).strip():
        raise RuntimeError(f'{model}: Ollama returned an empty response')
    return "".join(chunks).strip()


def _is_error_result(text: str) -> bool:
    return not isinstance(text, str) or not text.strip() or text.lstrip().startswith("Error")


def analyze_image_with_model(image_path: str, image_base64: str, host: str,
                             token: str, model: str, engineered_prompt: str,
                             user_prompt: str, conn_label: str) -> str:
    """Run ONE vision interpreter on its own dedicated connection. Never raises."""
    try:
        metadata = extract_image_metadata(image_path)
        system_context = (
            inject_filename(engineered_prompt, image_path)
            + "\n\n"
            + build_system_context(image_path, metadata)
        )
        messages = [
            {"role": "system", "content": system_context},
            {"role": "user", "content": inject_filename(user_prompt, image_path),
             "images": [image_base64]},
        ]
        return _call_ollama_chat(host, token, model, messages, conn_label)
    except urllib.error.URLError as e:
        return f"Error: Could not connect to LLM at {host} on {conn_label}. Check if the server is running. ({e})"
    except Exception as e:
        return f"Error analyzing image with {model}: {e}"


def merge_interpretations(host: str, token: str, model: str, merge_prompt: str,
                          user_prompt: str, model_1: str, interp_1: str,
                          model_2: str, interp_2: str, image_path: str) -> str:
    """The BARRIER is already past: both interpretations arrived. Fuse them.

    Text-only call (the merger never sees the pixels) on its OWN connection.
    Never raises.
    """
    try:
        user_block = (
            f"USER REQUEST:\n{inject_filename(user_prompt, image_path)}\n\n"
            f"=== INTERPRETATION A (from {model_1}) ===\n{interp_1}\n\n"
            f"=== INTERPRETATION B (from {model_2}) ===\n{interp_2}\n\n"
            f"Produce the definitive merged report now."
        )
        messages = [
            {"role": "system", "content": inject_filename(merge_prompt, image_path)},
            {"role": "user", "content": user_block},
        ]
        return _call_ollama_chat(host, token, model, messages, 'CONNECTION-MERGE',
                                 temperature=0.2)
    except urllib.error.URLError as e:
        return f"Error: Could not connect to merging model at {host}. ({e})"
    except Exception as e:
        return f"Error merging interpretations with {model}: {e}"


def interpret_image_dual(image_path: str, pipeline: dict) -> tuple:
    """The TRIPLE-MODEL pipeline for ONE image.

    1. Interpreter 1 and interpreter 2 run in PARALLEL — two threads, each
       opening its OWN dedicated HTTP connection to Ollama.
    2. BARRIER: join() both threads — nothing proceeds until BOTH
       interpretations have arrived.
    3. The merging model fuses both into one definitive report.

    NO FALLBACKS: if either interpreter or the merger fails, or the image
    cannot be read, raise ImageInterpreterFatal naming the model and its
    error. There is no partial merge and no raw-concatenation fallback.
    Returns ``(merged_report, "merged")``.
    """
    try:
        image_base64 = convert_image_to_base64(image_path)
    except Exception as e:
        raise ImageInterpreterFatal(f"FATAL: could not read image '{image_path}': {e}") from e
    if not image_base64:
        raise ImageInterpreterFatal(
            f"FATAL: could not read image '{image_path}': base64 conversion returned nothing")
    logging.info(f"   Image converted to base64, size: {len(image_base64)} chars.")

    host = pipeline['host']
    token = pipeline['token']
    results = {}

    def _run(slot, model, engineered_prompt, conn_label):
        started = time.time()
        logging.info(
            f"🔀 [{conn_label}] Interpreter {slot} STARTED — model '{model}' "
            f"on its own dedicated Ollama connection"
        )
        results[slot] = analyze_image_with_model(
            image_path, image_base64, host, token, model,
            engineered_prompt, pipeline['prompt_user'], conn_label,
        )
        verdict = 'FAILED' if _is_error_result(results[slot]) else 'OK'
        logging.info(
            f"🔀 [{conn_label}] Interpreter {slot} FINISHED ({verdict}) "
            f"in {time.time() - started:.1f}s"
        )

    thread_1 = threading.Thread(
        target=_run, args=(1, pipeline['model_1'], pipeline['prompt_1'], 'CONNECTION-A'),
        daemon=True,
    )
    thread_2 = threading.Thread(
        target=_run, args=(2, pipeline['model_2'], pipeline['prompt_2'], 'CONNECTION-B'),
        daemon=True,
    )
    thread_1.start()
    thread_2.start()
    logging.info("🧱 BARRIER: waiting for BOTH interpretations to arrive...")
    thread_1.join()
    thread_2.join()
    logging.info("🧱 BARRIER RELEASED: validating both interpreter responses.")

    interp_1 = results.get(1) or "Error: interpreter 1 produced no result"
    interp_2 = results.get(2) or "Error: interpreter 2 produced no result"
    failures = []
    if _is_error_result(interp_1):
        failures.append(f"interpreter 1 model '{pipeline['model_1']}' failed: {interp_1}")
    if _is_error_result(interp_2):
        failures.append(f"interpreter 2 model '{pipeline['model_2']}' failed: {interp_2}")
    if failures:
        message = "FATAL: " + " | ".join(failures)
        logging.critical(message)
        raise ImageInterpreterFatal(message)

    merge_started = time.time()
    merged = merge_interpretations(
        host, token, pipeline['merging_model'], pipeline['prompt_merge'],
        pipeline['prompt_user'], pipeline['model_1'], interp_1,
        pipeline['model_2'], interp_2, image_path,
    )
    if _is_error_result(merged):
        message = f"FATAL: merging model '{pipeline['merging_model']}' failed: {merged}"
        logging.critical(message)
        raise ImageInterpreterFatal(message)
    logging.info(
        f"[CONNECTION-MERGE] Merging model '{pipeline['merging_model']}' "
        f"finished in {time.time() - merge_started:.1f}s"
    )
    return merged, "merged"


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


def _required_model(config, key, role):
    """A model is REQUIRED: empty or unresolved "@config" is FATAL, never a default."""
    value = str(config.get(key) or '').strip()
    if not value or value == '@config':
        raise ImageInterpreterFatal(
            f"FATAL: {role} model is not configured ({key} = {value or 'empty'}). "
            "Set it in Config > Models.")
    return value


def build_pipeline(config):
    """Resolve the same configured vision models/prompts for agent and PDF use."""
    llm_config = config.get('llm', {}) or {}

    # Triple-model pipeline configuration. Template defaults act as the
    # fallback for stale pool configs. A llm.prompt is ALWAYS an explicit
    # legacy override (the template no longer ships it — only an old .flw
    # or an old-style chat call can set it), so it wins over prompt_user.
    legacy_prompt = str(llm_config.get('prompt') or '').strip()
    pipeline = {
        'host': str(llm_config.get('host') or 'http://localhost:11434'),
        'token': llm_config.get('token', ''),
        'model_1': _required_model(config, 'interpreter_model_1', 'interpreter 1'),
        'model_2': _required_model(config, 'interpreter_model_2', 'interpreter 2'),
        'merging_model': _required_model(config, 'merging_model', 'merging'),
        'prompt_1': str(config.get('prompt_interpreter_model_1') or '').strip() or DEFAULT_PROMPT_INTERPRETER_1,
        'prompt_2': str(config.get('prompt_interpreter_model_2') or '').strip() or DEFAULT_PROMPT_INTERPRETER_2,
        'prompt_merge': str(config.get('prompt_merging_model') or '').strip() or DEFAULT_PROMPT_MERGING,
        'prompt_user': str(config.get('prompt_user') or '').strip() or legacy_prompt or DEFAULT_PROMPT_USER,
    }

    return pipeline


def report_fatal_error(error, config):
    """Deliver a visible accumulated error; never change Tlamatini's retry state."""
    try:
        _publish_fatal_error(error, config)
    except Exception:
        # Delivery failures must not prevent the configured recovery route.
        logging.exception('Could not deliver fatal image analysis dialog: %s', error)


def _publish_fatal_error(error, config):
    import importlib.util
    from pathlib import Path
    here = Path(__file__).resolve()
    shared = next((p / 'visual_errors.py' for p in here.parents
                   if (p / 'visual_errors.py').is_file()), None)
    if shared is None:
        raise RuntimeError('Visual error dialog support is missing from this runtime')
    spec = importlib.util.spec_from_file_location('tlamatini_visual_errors', shared)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.publish_visual_error(here.parent, CURRENT_DIR_NAME, error,
                                secrets=((config.get('llm') or {}).get('token'),))


def main():
    _configure_agent_runtime()
    try:
        config = load_config()
    except Exception as error:
        report_fatal_error(error, {})
        sys.exit(1)

    # Write PID file immediately
    write_pid_file()
    if _IS_REANIMATED:
        logging.info(f"🔄 {CURRENT_DIR_NAME} REANIMATED (resuming from pause)")
        logging.info("=" * 60)

    exit_code = 0
    current_image = ''
    target_agents = config.get('target_agents', []) or []
    try:
        images_pathfilenames = config.get('images_pathfilenames', '')
        recursive = config.get('recursive', False)
        filetype_exclusions = config.get('filetype_exclusions', '')
        pipeline = build_pipeline(config)

        logging.info("🖼️ IMAGE-INTERPRETER AGENT STARTED")
        logging.info(f"📁 images_pathfilenames: {images_pathfilenames}")
        logging.info(f"🔄 Recursive: {recursive}")
        if filetype_exclusions:
            logging.info(f"🚫 Exclusions: {filetype_exclusions}")
        logging.info(
            f"🤖 Triple-model pipeline @ {pipeline['host']}: "
            f"interpreter 1 '{pipeline['model_1']}' + interpreter 2 '{pipeline['model_2']}' "
            f"in PARALLEL (two connections) -> BARRIER -> merger '{pipeline['merging_model']}'"
        )
        logging.info(f"🎯 Targets: {target_agents}")

        # Resolve image paths
        image_files = resolve_image_paths(images_pathfilenames, recursive=recursive)
        excl_exts, excl_names = parse_exclusions(filetype_exclusions)
        image_files = apply_exclusions(image_files, excl_exts, excl_names)

        if not image_files:
            raise ImageInterpreterFatal('No image files found to process.')
        else:
            logging.info(f"📷 Found {len(image_files)} image(s) to process.")

            # Process each image through the triple-model pipeline
            for idx, image_path in enumerate(image_files, 1):
                logging.info(f"--- Processing image {idx}/{len(image_files)}: {image_path}")

                current_image = image_path
                description, status = interpret_image_dual(image_path, pipeline)

                # Log in structured format (single atomic call — Parametrizer contract)
                logging.info(
                    f"INI_SECTION_IMAGE_INTERPRETER<<<\n"
                    f"file_path: {image_path}\n"
                    f"interpreter_model_1: {pipeline['model_1']}\n"
                    f"interpreter_model_2: {pipeline['model_2']}\n"
                    f"merging_model: {pipeline['merging_model']}\n"
                    f"status: {status}\n"
                    f"\n"
                    f"{description}\n"
                    f">>>END_SECTION_IMAGE_INTERPRETER"
                )

            logging.info(f"✅ All {len(image_files)} image(s) processed successfully.")

    except Exception as fatal_error:
        # Reject this attempt; keep Tlamatini and its recovery routes running.
        report_fatal_error(fatal_error, config)
        logging.critical(str(fatal_error))
        logging.info(
            f"INI_SECTION_IMAGE_INTERPRETER<<<\n"
            f"file_path: {current_image}\n"
            f"status: error\n"
            f"\n"
            f"{fatal_error}\n"
            f">>>END_SECTION_IMAGE_INTERPRETER"
        )
        logging.critical(
            "Image-Interpreter attempt failed: no fallback was used. "
            "Configured downstream error/recovery routes remain active.")
        exit_code = 1
    finally:
        try:
            # Keep normal routing alive: Forker/Raiser/recovery agents receive
            # the explicit error section instead of a fabricated interpretation.
            if target_agents:
                wait_for_agents_to_stop(target_agents)
                for target in target_agents:
                    start_agent(target)
        finally:
            time.sleep(0.4)
            remove_pid_file()

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
