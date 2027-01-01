# ═══════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
#
#   Every line of this file was written by Angela López Mendoza.
# ═══════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
import ast
from datetime import datetime
import difflib
import json
import logging
from langchain_core.tools import Tool, tool
import os
import re
import sys
import subprocess
import threading
import pathlib
import webbrowser
import shlex
import psutil
import yaml
import zipfile
from django.utils import timezone

from .chat_agent_registry import (
    agent_row_name,
    WRAPPED_CHAT_AGENT_SPECS,
)
from .config_loader import get_config_value, get_int_config_value
from .agents.model_settings import FIELDS as MODEL_FIELDS, resolve_agent_models
from .chat_agent_runtime import (
    RUNNING_STATUSES,
    create_isolated_runtime_copy,
    get_chat_agent_run,
    list_chat_agent_runs,
    reconcile_chat_agent_run,
    register_chat_agent_run,
    resolve_runtime_script_path,
    serialize_chat_agent_run,
    start_chat_agent_subprocess,
    stop_chat_agent_run,
    tail_runtime_log,
    wait_briefly_for_initial_state,
)
from .imaging.image_interpreter import opus_analyze_image, qwen_analyze_image
from . import agent_verdict
from . import run_liveness
from .global_state import get_request_state, global_state
from .models import Agent, AgentProcess
from .path_guard import validate_tool_path

logger = logging.getLogger(__name__)


_FLOW_ONLY_PARAM_PREFIXES = (
    'source_agent',
    'source_agents',
    'target_agent',
    'target_agents',
    'output_agent',
    'output_agents',
)

_PARAMETRIZE_AGENT_PATTERNS = [
    r'\bparametriz(?:e|ing)?\s+(?:the\s+)?(?:template\s+)?(?P<name>[a-z0-9 _-]+?)\s+agent\b',
    r'\bconfigure\s+(?:the\s+)?(?:template\s+)?(?P<name>[a-z0-9 _-]+?)\s+agent\b',
    r'\btemplate\s+(?P<name>[a-z0-9 _-]+?)\s+agent\b',
]

_START_AGENT_PATTERNS = [
    r'\bstart(?:-?up)?\s+(?:the\s+)?(?:agent\s+)?(?P<name>[a-z0-9 _-]+?)\b(?:[.!?]|$)',
    r'\braise\s+(?:the\s+)?(?:agent\s+)?(?P<name>[a-z0-9 _-]+?)\b(?:[.!?]|$)',
    r'\bexecute\s+(?:the\s+)?(?:agent\s+)?(?P<name>[a-z0-9 _-]+?)\b(?:[.!?]|$)',
    r'\brun\s+(?:the\s+)?(?:agent\s+)?(?P<name>[a-z0-9 _-]+?)\b(?:[.!?]|$)',
]

_STOP_AGENT_PATTERNS = [
    r'\bstop\s+(?:the\s+)?(?:agent\s+)?(?P<name>[a-z0-9 _-]+?)\b(?:[.!?]|$)',
    r'\bterminate\s+(?:the\s+)?(?:agent\s+)?(?P<name>[a-z0-9 _-]+?)\b(?:[.!?]|$)',
    r'\bkill\s+(?:the\s+)?(?:agent\s+)?(?P<name>[a-z0-9 _-]+?)\b(?:[.!?]|$)',
    r'\bshut\s+down\s+(?:the\s+)?(?:agent\s+)?(?P<name>[a-z0-9 _-]+?)\b(?:[.!?]|$)',
]

_STATUS_AGENT_PATTERNS = [
    r'\b(?:get|check|show)\s+(?:the\s+)?(?:status|state)\s+(?:of\s+)?(?:the\s+)?(?:agent\s+)?(?P<name>[a-z0-9 _-]+?)\b(?:[.!?]|$)',
    r'\bwhat(?:\'?s| is)\s+(?:the\s+)?(?:status|state)\s+(?:of\s+)?(?:the\s+)?(?:agent\s+)?(?P<name>[a-z0-9 _-]+?)\b(?:[.!?]|$)',
    r'\bis\s+(?:the\s+)?(?:agent\s+)?(?P<name>[a-z0-9 _-]+?)\s+(?:running|alive|up)\b(?:[.!?]|$)',
]

_COMMENT_REQUIRED_HINTS = (
    'required',
    'replace with',
    'at least one',
    'must use',
    'must instruct',
)


def launch_in_new_terminal(script_pathfilename, arguments=None, force_foreground=False):
    script_path = os.path.normpath(script_pathfilename)
    # FROZEN: ALWAYS use the Python carried inside Tlamatini's installation
    # (<install_dir>/python) — never a system Python or user PYTHON_HOME.
    if getattr(sys, 'frozen', False):
        _carried = os.path.join(os.path.dirname(sys.executable), 'python', 'python.exe')
        python_exe = _carried if os.path.isfile(_carried) else "python"
    else:
        python_exe = sys.executable

    clean_path = script_path.strip('"')
    # ``force_foreground`` lets an explicit "run in a visible window" request
    # (execute_file) override the request-scoped console suppression that
    # Multi-Turn turns on by default — otherwise the user asks for a foreground
    # window and silently gets a headless background process.
    if _suppress_visible_console_launches() and not force_foreground:
        return _launch_python_in_background(python_exe, clean_path, arguments)

    quoted_path = f'"{clean_path}"'

    if ' ' in python_exe and not python_exe.startswith('"'):
        python_exe = f'"{python_exe}"'

    if arguments and arguments.strip():
        cmd_args = f'{quoted_path} {arguments}'
    else:
        cmd_args = f'{quoted_path}'

    if sys.platform == 'win32':
        # RELIABLE visible console window. The old approach —
        #   subprocess.Popen('start "Tlamatini Console" cmd /k python ...', shell=True)
        # — was a confirmed *false-OK*: the outer ``cmd /c`` exits 0 instantly so
        # the launch "succeeds", but whether a window actually appears depends on
        # the spawning process having a usable console / window-station. The
        # Multi-Turn executor runs in a Daphne thread-pool worker with no such
        # console, so the window silently never showed (the user's "nothing
        # happened"). ``start`` via shell=True also fires cmd AutoRun (doskey
        # macros) which overwrote the window title, breaking title-based close.
        #
        # CREATE_NEW_CONSOLE + an explicit SW_SHOWNORMAL STARTUPINFO is the
        # documented mechanism that *forces* a brand-new on-screen console for the
        # child regardless of the parent's console state — the same flag the
        # visible wrapped-agent path (`_start_template_agent_process`) already uses
        # successfully. ``title`` stamps the script name into the window title so
        # Windower / Keyboarder can find and close the exact window afterwards.
        script_name = os.path.basename(clean_path)
        full_command = (
            f'cmd.exe /k title Tlamatini Console - {script_name} & {python_exe} {cmd_args}'
        )
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = 1  # SW_SHOWNORMAL — guarantee the console is visible
        return subprocess.Popen(
            full_command,
            creationflags=subprocess.CREATE_NEW_CONSOLE,
            startupinfo=startupinfo,
            close_fds=True,
        )

    # Non-Windows fallback (the foreground-console concept is Windows-centric;
    # Multi-Turn desktop flows run on Windows). Kept for completeness.
    full_command = f'start "Tlamatini Console" cmd /k {python_exe} {cmd_args}'
    return subprocess.Popen(full_command, shell=True)


def _verify_foreground_window(script_path, timeout=2.5):
    """Best-effort proof that a VISIBLE console window for ``script_path`` actually
    appeared after a foreground launch.

    Returns:
        True  — a visible top-level window whose title contains the script's
                basename was found within ``timeout`` seconds (confirmed on screen);
        False — Windows, but no such window appeared within ``timeout`` (likely
                failed to open — caller must NOT report success);
        None  — could not verify (non-Windows host or enumeration error). Caller
                stays neutral/honest rather than claiming success or failure.

    Fail-open: never raises. This is the antidote to the historical *false-OK*
    where ``execute_file`` told the user a window "opened visibly on your desktop"
    while nothing actually appeared.
    """
    if sys.platform != 'win32':
        return None
    try:
        import time as _t
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        needle = os.path.basename(str(script_path)).lower()
        if not needle:
            return None

        def _scan_once():
            hits = []
            EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

            def _cb(hwnd, _lparam):
                if user32.IsWindowVisible(hwnd):
                    length = user32.GetWindowTextLengthW(hwnd)
                    if length:
                        buf = ctypes.create_unicode_buffer(length + 1)
                        user32.GetWindowTextW(hwnd, buf, length + 1)
                        if needle in buf.value.lower():
                            hits.append(buf.value)
                return True

            user32.EnumWindows(EnumProc(_cb), 0)
            return hits

        deadline = _t.time() + max(0.2, timeout)
        while _t.time() < deadline:
            if _scan_once():
                return True
            _t.sleep(0.1)
        return False
    except Exception:
        return None


def _suppress_visible_console_launches() -> bool:
    return bool(get_request_state('suppress_visible_consoles', False))


def _parse_script_arguments(arguments):
    if not arguments or not arguments.strip():
        return []
    try:
        return shlex.split(arguments, posix=not sys.platform.startswith('win'))
    except ValueError:
        return arguments.split()


def _build_detached_subprocess_kwargs():
    kwargs = {
        'stdout': subprocess.DEVNULL,
        'stderr': subprocess.DEVNULL,
        'stdin': subprocess.DEVNULL,
    }
    if sys.platform.startswith('win'):
        kwargs['creationflags'] = (
            getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0)
            | getattr(subprocess, 'CREATE_NO_WINDOW', 0)
            | getattr(subprocess, 'DETACHED_PROCESS', 0)
        )
    else:
        kwargs['start_new_session'] = True
    return kwargs


def _launch_python_in_background(python_exe, script_pathfilename, arguments=None, cwd=None):
    command = [python_exe, script_pathfilename, *_parse_script_arguments(arguments)]
    kwargs = _build_detached_subprocess_kwargs()
    if cwd:
        kwargs['cwd'] = cwd
    return subprocess.Popen(command, **kwargs)


def _start_template_agent_process(python_exe, script_path, agent_dir):
    if _suppress_visible_console_launches():
        return _launch_python_in_background(
            python_exe,
            script_path,
            cwd=agent_dir,
        )

    kwargs = {'cwd': agent_dir}
    if sys.platform == 'win32':
        kwargs['creationflags'] = getattr(subprocess, 'CREATE_NEW_CONSOLE', 0)
    return subprocess.Popen([python_exe, script_path], **kwargs)

def _resolve_script_path(script_path):
    """Resolve script path, checking CWD and frozen/executable directory."""
    if os.path.exists(script_path):
        return script_path
    if getattr(sys, 'frozen', False):
        exe_dir = os.path.dirname(sys.executable)
        frozen_path = os.path.join(exe_dir, script_path)
        if os.path.exists(frozen_path):
            return frozen_path
    return None


def _normalize_identifier(value):
    return re.sub(r'[^a-z0-9]+', '', str(value).lower())


def _normalize_param_name(value):
    return re.sub(r'[^a-z0-9]+', '_', str(value).lower()).strip('_')


def _is_flow_only_param_name(param_name):
    normalized = _normalize_param_name(param_name)
    if not normalized:
        return False
    return any(
        normalized == prefix or normalized.startswith(prefix + '_')
        for prefix in _FLOW_ONLY_PARAM_PREFIXES
    )


def _is_path_within_base(base_path, candidate_path):
    try:
        normalized_base = os.path.realpath(os.path.abspath(base_path))
        normalized_candidate = os.path.realpath(os.path.abspath(candidate_path))
        return os.path.commonpath([normalized_base, normalized_candidate]) == normalized_base
    except Exception:
        return False


def _safe_join_under(base_path, *parts):
    candidate = os.path.realpath(os.path.abspath(os.path.join(base_path, *parts)))
    if _is_path_within_base(base_path, candidate):
        return candidate
    return None


def _get_template_agents_roots():
    candidates = []
    if getattr(sys, 'frozen', False):
        exe_dir = os.path.realpath(os.path.abspath(os.path.dirname(sys.executable)))
        candidates.extend([
            os.path.join(exe_dir, 'agents'),
            os.path.join(exe_dir, 'Tlamatini', 'agent', 'agents'),
        ])
        logger.info("[tools._get_template_agents_roots] FROZEN mode, exe_dir = %s, candidates = %s", exe_dir, candidates)
    else:
        module_dir = os.path.realpath(os.path.abspath(os.path.dirname(__file__)))
        candidates.append(os.path.join(module_dir, 'agents'))
        logger.info("[tools._get_template_agents_roots] SOURCE mode, module_dir = %s, candidates = %s", module_dir, candidates)

    roots = []
    for candidate in candidates:
        resolved = os.path.realpath(os.path.abspath(candidate))
        exists = os.path.isdir(resolved)
        logger.info("[tools._get_template_agents_roots] candidate = %s -> resolved = %s, exists? %s", candidate, resolved, exists)
        if exists and resolved not in roots:
            roots.append(resolved)
    logger.info("[tools._get_template_agents_roots] final roots = %s", roots)
    return roots


def _discover_template_agents():
    agents = {}
    for root in _get_template_agents_roots():
        try:
            with os.scandir(root) as entries:
                for entry in entries:
                    if not entry.is_dir():
                        continue
                    config_path = os.path.join(entry.path, 'config.yaml')
                    if not os.path.isfile(config_path):
                        continue
                    resolved_dir = os.path.realpath(os.path.abspath(entry.path))
                    agents[resolved_dir] = {
                        'root': root,
                        'dir_name': entry.name,
                        'normalized_name': _normalize_identifier(entry.name),
                        'agent_dir': resolved_dir,
                        'config_path': os.path.realpath(os.path.abspath(config_path)),
                    }
        except OSError:
            continue
    # An overlay install can retain the retired template directory. It
    # must never become an additional tool or shadow standard KyberKeyGen.
    current = [item for item in agents.values() if item['dir_name'].lower() != 'kyber_keygen']
    return sorted(current, key=lambda item: item['dir_name'])


def _extract_agent_name_fragment(request_text, patterns=None):
    active_patterns = patterns or _PARAMETRIZE_AGENT_PATTERNS
    for pattern in active_patterns:
        match = re.search(pattern, request_text, flags=re.IGNORECASE | re.DOTALL)
        if match:
            candidate = ' '.join(match.group('name').split())
            candidate = re.sub(
                r'(?:\b(?:please|now|immediately)\b|\bfor\s+me\b)\s*$',
                '',
                candidate,
                flags=re.IGNORECASE,
            ).strip(" \t\r\n,;:!?\"'")
            if candidate:
                return candidate
    return None


def _resolve_template_agent(request_text, patterns=None, action_label='use'):
    available_agents = _discover_template_agents()
    if not available_agents:
        return None, (
            "Error: No template agent directories were found. "
            "Expected either '<install_dir>\\agents\\<agent>' in frozen mode or "
            "'Tlamatini\\agent\\agents\\<agent>' in source mode."
        )

    fragment = _extract_agent_name_fragment(request_text, patterns=patterns)
    # Only imported flows may translate the retired spelling. Chat callers
    # must choose an exact agent instead of reaching a different format via
    # punctuation folding or a fuzzy match.
    if re.search(r'\bkyber[\s_-]+key[\s_-]*gen\b|\bkyberkey[\s_-]+gen\b',
                 fragment or request_text, re.IGNORECASE):
        return None, ("Error: Ambiguous agent name. Use KyberKeyGen for standard keys "
                      "or LegacyBufferKeys for legacy buffers.")
    if fragment:
        # Keep separator-aware identities ahead of legacy punctuation folding.
        exact_key = _normalize_param_name(fragment)
        exact_matches = [agent for agent in available_agents
                         if _normalize_param_name(agent["dir_name"]) == exact_key]
        if len(exact_matches) == 1:
            return exact_matches[0], None
        fragment_key = _normalize_identifier(fragment)
        direct_matches = [
            agent for agent in available_agents
            if agent['normalized_name'] == fragment_key
        ]
        if len(direct_matches) == 1:
            return direct_matches[0], None
        if len(direct_matches) > 1:
            return None, "Error: Ambiguous agent name; use an exact installed agent name."
        close_matches = difflib.get_close_matches(
            fragment_key,
            [agent['normalized_name'] for agent in available_agents],
            n=1,
            cutoff=0.72,
        )
        if close_matches:
            candidates = [agent for agent in available_agents
                          if agent["normalized_name"] == close_matches[0]]
            if len(candidates) == 1:
                return candidates[0], None

    normalized_request = _normalize_identifier(request_text)
    request_matches = [
        agent for agent in available_agents
        if agent['normalized_name'] and agent['normalized_name'] in normalized_request
    ]
    if len(request_matches) == 1:
        return request_matches[0], None

    available_names = ', '.join(agent['dir_name'] for agent in available_agents)
    return None, (
        f"Error: Could not determine which template agent to {action_label} from the request. "
        f"Available template agents: {available_names}."
    )


_ASSIGNMENT_START_RE = re.compile(r'[A-Za-z_][A-Za-z0-9_.-]*\s*=')
# A web link the model QUOTES in prose. Its query string (``watch?v=ID``,
# ``&list=PL...``, ``?si=...``) is part of the link, never a setting.
_URL_SPAN_RE = re.compile(r'(?:https?|ftp|file)://[^\s\'"<>`]+|\bwww\.[^\s\'"<>`]+', re.IGNORECASE)


def _find_first_assignment_index(request_text):
    """Index of the first ``key=`` that is a real setting, or -1.

    An assignment never starts INSIDE a web link. Without this guard
    "Transcribe https://www.youtube.com/watch?v=ID with analysis_type=
    'transcription'" was read as the setting ``v`` and the whole call failed
    with "Parameter 'v' was not found in the target agent config"
    (Video-Analyzer on the installed build, 2026-10-11). A link written as a
    VALUE (``url='https://...?v=ID'``) is unaffected: its key starts before
    the link does."""
    url_spans = [match.span() for match in _URL_SPAN_RE.finditer(request_text)]
    for match in _ASSIGNMENT_START_RE.finditer(request_text):
        start = match.start()
        if any(begin <= start < end for begin, end in url_spans):
            continue
        return start
    return -1


_PROSE_URL_RE = re.compile(r'(?:https?://|\bwww\.|\byoutu\.be/)[^\s\'"<>`]+', re.IGNORECASE)
_PROSE_MEDIA_PATH_RE = re.compile(
    r'(?:\b[A-Za-z]:[\\/]|\\\\)[^\'"<>|\r\n]*?'
    r'\.(?:mp4|mov|mkv|avi|webm|m4v|wmv|flv|mpg|mpeg|mp3|m4a|wav|ogg|opus|flac|aac)\b',
    re.IGNORECASE,
)
_PROSE_TRAILING_PUNCTUATION = '.,;:!?)]}>\'"'
_PROSE_QUOTED_VALUE_RE = re.compile(r'=\s*(?:\'[^\']*\'|"[^"]*")')


def _apply_prose_fallbacks(spec, runtime_config, request_text, assignment_notes):
    """Fill the spec's PROSE FALLBACKS (see ``ChatWrappedAgentSpec``).

    Models often write the input in words -- "Transcribe the spoken audio of
    the YouTube video at https://youtu.be/ID" -- instead of ``key='value'``.
    The agent then started on its template defaults (an empty video path and
    the robotics mode) and failed, which is two of the three Video-Analyzer
    failures on the installed build (2026-10-11). An explicit assignment always
    wins; nothing here raises. Returns the notes it added for the model."""
    added = []
    try:
        if not isinstance(runtime_config, dict):
            return added
        assigned = {str(note).strip().lower() for note in (assignment_notes or [])}
        text = str(request_text or '')
        media_field = getattr(spec, 'prose_media_field', '') or ''
        if media_field and media_field.lower() not in assigned \
                and not str(runtime_config.get(media_field) or '').strip():
            value = ''
            url_match = _PROSE_URL_RE.search(text)
            if url_match:
                value = url_match.group(0).rstrip(_PROSE_TRAILING_PUNCTUATION)
            else:
                path_match = _PROSE_MEDIA_PATH_RE.search(text)
                if path_match:
                    value = path_match.group(0).strip()
            if value:
                runtime_config[media_field] = value
                added.append(f"{media_field}={value} (taken from the request text)")
        mode_field = getattr(spec, 'prose_mode_field', '') or ''
        keywords = getattr(spec, 'prose_mode_keywords', ()) or ()
        explicit = any(note == mode_field.lower() or note.endswith('.' + mode_field.lower()) for note in assigned)
        if mode_field and keywords and not explicit:
            first = _find_first_assignment_index(text)
            if getattr(spec, 'prose_mode_anywhere', False):
                # Words anywhere count, but never the words INSIDE a quoted value:
                # a message that mentions "the bot" is not a routing choice.
                prose = _PROSE_QUOTED_VALUE_RE.sub('= ', text).lower()
            else:
                prose = (text if first < 0 else text[:first]).lower()
            prose = _PROSE_URL_RE.sub(' ', prose)  # a link's own words are not the user's intent
            for value, words in keywords:
                if any(word in prose for word in words):
                    if runtime_config.get(mode_field) != value:
                        runtime_config[mode_field] = value
                        added.append(f"{mode_field}={value} (inferred from the request text)")
                    break
    except Exception as exc:  # a fallback must never break a launch
        logger.warning("[tools._apply_prose_fallbacks] skipped: %s", exc)
    return added


_CONJUNCTION_ASSIGNMENT_RE = re.compile(
    r'(and|with)\s+[A-Za-z_][A-Za-z0-9_.\-]*\s*=',
    flags=re.IGNORECASE,
)


def _looks_like_conjunction_assignment_start(text, pos):
    """Return True if ``text[pos:]`` begins with ``and KEY=`` or ``with KEY=``.

    Every ``example_request`` string in ``chat_agent_registry.py`` separates
    parameters with the natural-language conjunction ``and`` (occasionally
    ``with``) rather than a comma. LLMs reliably copy that style, so the
    assignment parser must treat those conjunctions as top-level separators
    between ``key=value`` segments. Without this, a call like
    ``filepath='X' and content='Y'`` collapses into a single segment whose
    file_path value silently absorbs the entire tail — which is how the
    file_creator chat agent kept writing literal ``C:\\...\\X' and content='/*...``
    paths to disk.
    """
    return bool(_CONJUNCTION_ASSIGNMENT_RE.match(text, pos))


def _starts_triple_quote(text, index):
    """Return the triple-quote token starting at ``index`` or ``None``.

    Recognizes ``'''`` and ``\"\"\"`` as atomic tokens so that multi-line
    Python scripts containing embedded apostrophes (``node's knapsack``,
    ``don't``) or double quotes don't prematurely close the enclosing
    single-char quote state.
    """
    if index + 2 < len(text):
        triple = text[index:index + 3]
        if triple == '"""' or triple == "'''":
            return triple
    return None


def _is_multiline_quote_open(text, quote_start_index):
    """Return ``True`` if the single-char quote opening at ``quote_start_index``
    is the start of a **multi-line** value.

    Heuristic: the LLM's multi-line quoted payloads always place a newline
    immediately after the opening quote (``script='\\nimport os…``). Single-line
    values like ``smtp.host='smtp.gmail.com'`` or ``command='npm run build'``
    have no newline immediately after the quote. Treating these two cases
    differently lets us keep simple comma-separated multi-assignment parsing
    working while also preserving large multi-line scripts verbatim.
    """
    probe = quote_start_index + 1
    # Skip leading spaces/tabs only — a newline counts as "multi-line start".
    while probe < len(text) and text[probe] in (' ', '\t'):
        probe += 1
    if probe >= len(text):
        return False
    return text[probe] == '\n' or text[probe] == '\r'


def _closes_outer_quote(text, index, quote_char, multiline_mode):
    """Return ``True`` if the quote char at ``index`` is a genuine closer.

    LLM-generated multi-line values embed apostrophes/quotes all over the
    place (``node's knapsack``, ``'w'`` inside ``open(…)``, ``"utf-8"`` in
    kwargs). Treating every occurrence of the same quote char as a closer
    truncates the value at the first internal apostrophe, which is what
    broke pythonxer_010.

    Decision rules:

    * **Multi-line mode** (opening quote followed by a newline): the quote
      is a closer only if it stands at the **end of the entire input**
      (optionally followed by whitespace), OR if it is followed by the
      natural-language conjunction ``and|with KEY=`` that starts a new
      assignment. Internal apostrophes inside the body stay literal. This
      mirrors how the LLM serializes a ``script='<multi-line body>'``
      payload — the closing ``'`` is either the last meaningful char or
      the boundary before the next ``and other_arg='…'`` pair.
    * **Single-line mode**: the quote is a closer if immediately followed
      by EOF, ``,``, ``;``, or the same ``and|with KEY=`` conjunction.
      Internal apostrophes in single-line values are rare; the common case
      is normal key=value splitting.

    The conjunction rule is essential because every ``example_request`` in
    ``chat_agent_registry.py`` teaches the LLM to separate parameters with
    ``and`` rather than a comma (``filepath='X' and content='Y'``). Without
    it, multi-arg calls collapse into a single segment.
    """
    # Check for the end-of-input closer (multi-line mode only) and the
    # conjunction closer (both modes) via the same whitespace probe.
    probe = index + 1
    ws_chars = (' ', '\t', '\r', '\n') if multiline_mode else (' ', '\t')
    while probe < len(text) and text[probe] in ws_chars:
        probe += 1
    if probe >= len(text):
        return True
    if _looks_like_conjunction_assignment_start(text, probe):
        return True

    if multiline_mode:
        # In multi-line mode, any non-EOF / non-conjunction follower means
        # we are still inside the script body — internal ``'`` stays literal.
        return False

    next_char = text[probe]
    if next_char in (',', ';'):
        return True
    return False


def _closes_outer_quote_at_boundary(text, index, quote_char, multiline_mode):
    """Like ``_closes_outer_quote`` but WITHOUT the single-line ``,``/``;`` closers.

    Used to decide whether a BACKSLASH-ESCAPED closing quote (``\\"`` / ``\\'``)
    ends the value. A backslash is a LITERAL path separator in this scheme, so a
    value ending in ``\\<quote>`` (a Windows path like ``filepath='C:\\logs\\'``)
    must still close at a HARD boundary — EOF or the ``and|with KEY=`` conjunction
    (the M4 reorder's intent). But before a bare ``,``/``;`` the ``\\<quote>`` is a
    genuine escaped INNER quote (``message="She said \\"yes\\", ..."``) and must
    stay literal, so only the boundary closers apply. Multi-line mode already
    excludes ``,``/``;``, so this matches ``_closes_outer_quote`` there.
    (2026-07-11 audit #2)
    """
    probe = index + 1
    ws_chars = (' ', '\t', '\r', '\n') if multiline_mode else (' ', '\t')
    while probe < len(text) and text[probe] in ws_chars:
        probe += 1
    if probe >= len(text):
        return True
    if _looks_like_conjunction_assignment_start(text, probe):
        return True
    return False


def _split_assignment_segments(assignments_text):
    segments = []
    current = []
    quote_char = None          # single-char quote: "'" or '"'
    quote_multiline = False    # True when the opening quote is multi-line
    triple_quote = None        # triple-char quote: '"""' or "'''"
    escape_next = False
    bracket_stack = []

    i = 0
    n = len(assignments_text)
    while i < n:
        char = assignments_text[i]

        if triple_quote:
            # Inside a triple-quoted block: only a matching triple-quote closes it.
            if assignments_text[i:i + 3] == triple_quote:
                current.append(triple_quote)
                i += 3
                triple_quote = None
                continue
            current.append(char)
            i += 1
            continue

        if quote_char:
            current.append(char)
            if char == quote_char and not escape_next and _closes_outer_quote(
                assignments_text, i, quote_char, quote_multiline
            ):
                # Unescaped closing quote: EOF / ``,`` / ``;`` / ``and|with KEY=``
                # all close it. Backslashes are LITERAL in this scheme.
                quote_char = None
                quote_multiline = False
            elif char == quote_char and escape_next and _closes_outer_quote_at_boundary(
                assignments_text, i, quote_char, quote_multiline
            ):
                # A BACKSLASH-ESCAPED closing quote still closes ONLY at a HARD
                # boundary (EOF or the ``and|with KEY=`` conjunction) — the Windows
                # path ``filepath='C:\logs\'`` case the M4 reorder fixed. Before a
                # bare ``,``/``;`` it is a genuine escaped INNER quote
                # (``message="She said \"yes\", ..."``) and must stay literal, so
                # only the boundary closers apply here. (2026-07-11 audit #2)
                quote_char = None
                quote_multiline = False
                escape_next = False
            elif escape_next:
                escape_next = False
            elif char == '\\':
                escape_next = True
            elif char == '\n':
                # Dynamic multi-line upgrade: once a newline is consumed INSIDE the
                # value it is multi-line, so switch to the strict closer rule (EOF or
                # ``and|with KEY=`` only) — see the historical
                # SecurityHeadersFilter.java single-line-truncation bug.
                quote_multiline = True
            i += 1
            continue

        # Prefer triple-quote detection over single-quote detection.
        triple = _starts_triple_quote(assignments_text, i)
        if triple is not None:
            triple_quote = triple
            current.append(triple)
            i += 3
            continue

        if char in ('"', "'"):
            quote_char = char
            quote_multiline = _is_multiline_quote_open(assignments_text, i)
            current.append(char)
            i += 1
            continue

        if char in '[{(':
            bracket_stack.append(char)
            current.append(char)
            i += 1
            continue

        if char in ']})':
            if bracket_stack:
                bracket_stack.pop()
            current.append(char)
            i += 1
            continue

        # ``,`` and ``;`` split top-level assignment segments. The LLM
        # serializes multi-parameter requests either as ``k1='v1', k2='v2'``
        # or as ``k1='v1' and k2='v2'`` (the style used by every
        # ``example_request`` in chat_agent_registry). We split on BOTH —
        # commas and semicolons for the first style, the ``and|with KEY=``
        # conjunction for the second. We deliberately do NOT split on
        # ``\n``: multi-line scripts and YAML blocks contain interior
        # apostrophes (``node's``, ``don't``) and newline-separated lines,
        # and splitting on them truncated pythonxer_010's script to just
        # ``'`` on line 1.
        if char in ',;' and not bracket_stack:
            segment = ''.join(current).strip()
            if segment:
                segments.append(segment)
            current = []
            i += 1
            continue

        # Conjunction split: match ``\s+(and|with)\s+KEY=`` at the current
        # whitespace boundary. We peek only when ``char`` is whitespace so
        # the regex cost is O(1) per char on average rather than O(n) per
        # char (which would make parsing a 50 KB script O(n²)).
        if char in (' ', '\t') and not bracket_stack:
            if _looks_like_conjunction_assignment_start(assignments_text, i + 1):
                segment = ''.join(current).strip()
                if segment:
                    segments.append(segment)
                current = []
                # Skip past the matched `and `/`with ` tokens so the next
                # iteration starts at the identifier. The leading conjunction
                # is already stripped by _parse_requested_assignments, but
                # skipping here keeps the segment boundaries clean.
                conj_match = _CONJUNCTION_ASSIGNMENT_RE.match(assignments_text, i + 1)
                if conj_match:
                    # Advance past ``\s+(and|with)\s+`` but stop at the
                    # identifier char so the next segment starts with ``KEY=``.
                    prefix = re.match(
                        r'(and|with)\s+',
                        assignments_text[i + 1:conj_match.end()],
                        flags=re.IGNORECASE,
                    )
                    if prefix:
                        i = i + 1 + prefix.end()
                        continue
                i += 1
                continue

        current.append(char)
        i += 1

    tail = ''.join(current).strip()
    if tail:
        segments.append(tail)

    return segments


def _split_assignment_segment(segment):
    current = []
    quote_char = None
    quote_multiline = False
    triple_quote = None
    escape_next = False
    bracket_stack = []

    i = 0
    n = len(segment)
    while i < n:
        char = segment[i]

        if triple_quote:
            if segment[i:i + 3] == triple_quote:
                current.append(triple_quote)
                i += 3
                triple_quote = None
                continue
            current.append(char)
            i += 1
            continue

        if quote_char:
            current.append(char)
            if char == quote_char and not escape_next and _closes_outer_quote(
                segment, i, quote_char, quote_multiline
            ):
                # Unescaped closing quote: EOF / ``,`` / ``;`` / conjunction close it.
                quote_char = None
                quote_multiline = False
            elif char == quote_char and escape_next and _closes_outer_quote_at_boundary(
                segment, i, quote_char, quote_multiline
            ):
                # A backslash-escaped closing quote closes ONLY at a hard boundary
                # (EOF / conjunction) — a Windows path at the value end — never
                # before a bare ``,``/``;`` where it is an escaped inner quote. Same
                # fix as _split_assignment_segments. (2026-07-11 audit #2)
                quote_char = None
                quote_multiline = False
                escape_next = False
            elif escape_next:
                escape_next = False
            elif char == '\\':
                escape_next = True
            elif char == '\n':
                # Same dynamic multi-line upgrade as _split_assignment_segments.
                quote_multiline = True
            i += 1
            continue

        triple = _starts_triple_quote(segment, i)
        if triple is not None:
            triple_quote = triple
            current.append(triple)
            i += 3
            continue

        if char in ('"', "'"):
            quote_char = char
            quote_multiline = _is_multiline_quote_open(segment, i)
            current.append(char)
            i += 1
            continue

        if char in '[{(':
            bracket_stack.append(char)
            current.append(char)
            i += 1
            continue

        if char in ']})':
            if bracket_stack:
                bracket_stack.pop()
            current.append(char)
            i += 1
            continue

        if char == '=' and not bracket_stack:
            key = ''.join(current).strip()
            value = segment[i + 1:].strip()
            return key, value

        current.append(char)
        i += 1

    return None, None


def _unquote_preserving_backslashes(value_text):
    """Strip a surrounding matching single/double quote pair and decode the
    embedded-quote escape sequences that LLMs reliably produce:

    * ``\\\\`` → literal backslash
    * ``\\<outer-quote>`` → embedded matching quote (Python / C / shell style)
    * a doubled outer quote (SQL / YAML single-quoted style) decodes to a
      single literal quote: ``'I''m'`` → ``I'm`` (and analogously for double
      quotes). LLMs reach for SQL-style doubling whenever they need to
      escape an apostrophe inside ``input_sequence='Hi!, I''m Tlamatini'``
      — without this decode, ``''`` survives all the way into the
      keyboarder, which then types two consecutive apostrophes.

    Every other backslash-prefixed byte (``\\a``, ``\\b``, ``\\t``, ``\\v``,
    ``\\n``, ``\\r``, ``\\x07``, ``\\D``, ``\\A`` …) is kept verbatim. This
    mirrors YAML single-quoted / Python raw-string semantics and supersedes
    ``ast.literal_eval`` for scalar assignments, where Python literal
    semantics would turn ``C:\\angys`` into ``C:\\x07ngys`` and break
    ``chat_agent_file_creator`` / every other Windows-path-bearing wrapped
    agent. Multi-line scripts that actually need ``\\n`` / ``\\t`` expansion
    already flow through the triple-quoted branch, which keeps
    ``ast.literal_eval``.
    """
    outer_quote = value_text[0]
    inner = value_text[1:-1]
    if '\\' not in inner and (outer_quote * 2) not in inner:
        return inner

    out = []
    i = 0
    n = len(inner)
    while i < n:
        char = inner[i]
        if char == '\\' and i + 1 < n:
            nxt = inner[i + 1]
            if nxt == '\\':
                out.append('\\')
                i += 2
                continue
            if nxt == outer_quote:
                out.append(outer_quote)
                i += 2
                continue
        # SQL / YAML-single-quoted convention: a doubled outer quote inside
        # the literal decodes to a single literal quote. ``'I''m'`` → ``I'm``.
        if char == outer_quote and i + 1 < n and inner[i + 1] == outer_quote:
            out.append(outer_quote)
            i += 2
            continue
        out.append(char)
        i += 1
    return ''.join(out)


def _coerce_assignment_value(raw_value):
    value_text = raw_value.strip()
    if value_text == '':
        return ''

    # Python triple-quoted literals take precedence over single-char quotes
    # so that multi-line scripts with embedded apostrophes round-trip cleanly.
    for triple in ('"""', "'''"):
        if (
            value_text.startswith(triple)
            and value_text.endswith(triple)
            and len(value_text) >= 2 * len(triple)
        ):
            try:
                return ast.literal_eval(value_text)
            except Exception:
                return value_text[len(triple):-len(triple)]

    if (
        len(value_text) >= 2
        and value_text[0] == value_text[-1]
        and value_text[0] in ('"', "'")
    ):
        return _unquote_preserving_backslashes(value_text)

    if value_text[0] in '[{(' and value_text[-1] in ']})':
        try:
            return ast.literal_eval(value_text)
        except Exception:
            try:
                return yaml.safe_load(value_text)
            except Exception:
                return value_text

    # TRAILING-COMMENTARY SALVAGE (2026-08-05) — the value IS properly closed,
    # but the LLM appended a sentence of prose after it:
    #     action='validate' to check whether a tex distribution is installed.
    # The generic salvage below would strip only the LEADING quote and hand the
    # agent the whole sentence as its value. That is exactly how LaTeXer received
    # action="validate' to check whether ..." on 2026-08-05 (run
    # latexer_001_0b8ad2dc) and refused it; ANY agent with an enum parameter is
    # exposed. Cut at the real closing quote and drop the commentary.
    #
    # Three guards keep this from eating a legitimate value:
    #   * NO newline — a multi-line script body is the generic-salvage case below
    #     and must never be truncated at an apostrophe inside the code.
    #   * a closing quote must actually EXIST after the opening one.
    #   * the char after it must be WHITESPACE (or nothing) — so a word-internal
    #     apostrophe (``'Angela's report``) is never mistaken for a closer.
    #     A sentence end (. ! ?) directly after the quote counts too, when a space
    #     or the end follows it: ``task='transcribe'. I need the full ...`` is how
    #     Video-Analyzer received task="transcribe'. I need ..." on 2026-10-11.
    #     Every candidate quote is tried in order, so a word-internal apostrophe
    #     before the real closer (``'Angela's report'. Thanks``) is skipped.
    if (
        value_text[0] in ('"', "'")
        and value_text[-1] != value_text[0]
        and '\n' not in value_text
    ):
        quote = value_text[0]
        closing = value_text.find(quote, 1)
        while closing > 0:
            after = value_text[closing + 1:closing + 3]
            if (not after or after[0].isspace()
                    or (after[0] in '.!?' and (len(after) == 1 or after[1].isspace()))):
                return _unquote_preserving_backslashes(value_text[:closing + 1])
            closing = value_text.find(quote, closing + 1)

    # Salvage the common LLM failure mode: value begins with a stray quote
    # char (e.g. ``script='\nimport os\n...``) but the closing quote was
    # truncated by a premature match inside a multi-line Python literal.
    # Strip the dangling leading/trailing quote so the consumer (Pythonxer)
    # doesn't receive a script whose line 1 is just ``'`` → SyntaxError.
    if value_text[0] in ('"', "'") and (len(value_text) < 2 or value_text[-1] != value_text[0]):
        trimmed = value_text[1:].lstrip()
        if trimmed:
            return trimmed

    if value_text[-1] in ('"', "'") and (len(value_text) < 2 or value_text[0] != value_text[-1]):
        trimmed = value_text[:-1].rstrip()
        if trimmed:
            return trimmed

    lowered = value_text.lower()
    if lowered == 'true':
        return True
    if lowered == 'false':
        return False
    if lowered in ('none', 'null'):
        return None
    if re.fullmatch(r'[+-]?\d+', value_text):
        return int(value_text)
    if re.fullmatch(r'[+-]?\d+\.\d+', value_text):
        return float(value_text)

    return value_text


def _parse_requested_assignments(request_text):
    start_index = _find_first_assignment_index(request_text)
    if start_index < 0:
        return [], "Error: No parameter assignments were found. Use key=value pairs."

    assignments_text = request_text[start_index:]
    parsed = []
    ignored = []

    for raw_segment in _split_assignment_segments(assignments_text):
        segment = re.sub(r'^(and|with)\s+', '', raw_segment.strip(), flags=re.IGNORECASE)
        key, value = _split_assignment_segment(segment)
        if not key:
            continue
        clean_key = key.strip().strip('"').strip("'")
        if not clean_key:
            continue
        if _is_flow_only_param_name(clean_key):
            ignored.append(clean_key)
            continue
        parsed.append({
            'requested_key': clean_key,
            'value': _coerce_assignment_value(value),
        })

    if not parsed and ignored:
        return [], (
            "Error: Only flow-wiring parameters were provided. "
            "source_agent/source_agents/target_agent/target_agents/output_agent/output_agents "
            "are ignored by this tool."
        )

    if not parsed:
        return [], "Error: No valid parameter assignments were found after parsing the request."

    return {'assignments': parsed, 'ignored': ignored}, None


def _extract_verbatim_assignment(request_text, target_key):
    """Re-extract ONE assignment's value from the RAW request with NO escape
    decoding — the bytes between the value's outer quotes are returned EXACTLY
    as the model sent them.

    The generic value coercion (``_coerce_assignment_value`` /
    ``_unquote_preserving_backslashes``) is tuned for shell / SQL / Python-literal
    payloads: it collapses ``\\\\`` -> ``\\``, ``\\<quote>`` -> ``<quote>`` and a
    doubled outer quote -> a single quote. That is exactly WRONG for a verbatim
    source FILE: a Java regex ``Pattern.compile("\\\\.")`` (whose on-disk bytes
    are ``"\\\\."``) gets rewritten to ``"\\."`` — an "illegal escape character"
    — which is the FileCreator corruption Angela hit (Java/CSS/JS/JSON files
    full of backslash escapes came out broken).

    This helper reuses the SAME segment-boundary detection as the normal parse
    (so it stops at ``and OTHER_KEY=``, and survives interior quotes/newlines via
    the multi-line upgrade in ``_split_assignment_segments``), but strips ONLY the
    one surrounding quote pair and returns the inner text byte-for-byte. Returns
    ``None`` when the key is absent, its value is unquoted, or the closing quote
    was lost (truncated) — in those cases the caller keeps the normally-coerced
    value rather than guessing.
    """
    start_index = _find_first_assignment_index(request_text)
    if start_index < 0:
        return None
    assignments_text = request_text[start_index:]
    norm_target = _normalize_identifier(target_key)
    for raw_segment in _split_assignment_segments(assignments_text):
        segment = re.sub(r'^(and|with)\s+', '', raw_segment.strip(), flags=re.IGNORECASE)
        key, value = _split_assignment_segment(segment)
        if not key:
            continue
        clean_key = key.strip().strip('"').strip("'")
        if not clean_key or _normalize_identifier(clean_key) != norm_target:
            continue
        value_text = value.strip() if isinstance(value, str) else ''
        # Triple-quoted block: strip the triple delimiters, keep the body verbatim
        # (NO ast.literal_eval — that would expand \n/\t and corrupt source code).
        for triple in ('"""', "'''"):
            if (
                value_text.startswith(triple)
                and value_text.endswith(triple)
                and len(value_text) >= 2 * len(triple)
            ):
                return value_text[len(triple):-len(triple)]
        # Single/double-quoted: strip exactly one outer pair, decode NOTHING.
        if (
            len(value_text) >= 2
            and value_text[0] == value_text[-1]
            and value_text[0] in ('"', "'")
        ):
            return value_text[1:-1]
        return None
    return None


_SWALLOWED_TAIL_RE = re.compile(
    r"""(?P<q>['"])\s*[,;]\s*(?=[A-Za-z_][A-Za-z0-9_.]*\s*=)"""
)


def _recover_swallowed_assignments(value_text, runtime_config):
    """Split a trailing ``', key='value'…`` tail off a VERBATIM value.

    ``_split_assignment_segments`` deliberately keeps a MULTI-LINE quoted value
    open until EOF or an ``and|with KEY=`` conjunction (so interior apostrophes
    in scripts survive). The consequence is that the very common comma style::

        input_text='…multi\\nline document…', filename='x.pdf'

    glues the trailing keys INTO the body and loses them — they come back as
    ``''``. For LaTeX that is a double failure: the literal text
    ``', filename='x.pdf'`` is typeset into the document (a guaranteed compile
    error) AND the requested output filename is silently dropped. That is
    exactly what happened to Angela's OpenMP report (2026-08-10).

    We only cut when EVERY key in the candidate tail already exists in the
    agent's ``config.yaml``, so a genuine ``…\\end{quote}', foo='`` sequence
    inside real source text is never mistaken for an assignment list. Returns
    ``(clean_value, recovered_keys)``; on any doubt the value is returned
    unchanged. This never raises.
    """
    if not isinstance(value_text, str) or not isinstance(runtime_config, dict):
        return value_text, ()
    for match in _SWALLOWED_TAIL_RE.finditer(value_text):
        tail = value_text[match.end():]
        if not tail.strip():
            continue
        pending = []
        recognised = True
        for raw_segment in _split_assignment_segments(tail):
            segment = re.sub(
                r'^(and|with)\s+', '', raw_segment.strip(), flags=re.IGNORECASE
            )
            key, raw_value = _split_assignment_segment(segment)
            clean_key = (key or '').strip().strip('"').strip("'")
            if not clean_key or clean_key not in runtime_config:
                recognised = False
                break
            pending.append((clean_key, raw_value))
        if not recognised or not pending:
            continue
        for clean_key, raw_value in pending:
            runtime_config[clean_key] = _coerce_assignment_value(raw_value)
        return value_text[:match.start()], tuple(k for k, _ in pending)
    return value_text, ()


def _collect_config_paths(node, prefix=()):
    all_paths = {}
    leaf_paths = {}

    if not isinstance(node, dict):
        return all_paths, leaf_paths

    def walk(current_node, current_prefix):
        for key, value in current_node.items():
            path = current_prefix + (str(key),)
            all_paths[path] = value
            if isinstance(value, dict):
                walk(value, path)
            else:
                leaf_paths[path] = value

    walk(node, prefix)
    return all_paths, leaf_paths


def _format_config_path(path_parts):
    return '.'.join(path_parts)


def _resolve_config_path(requested_key, all_paths, leaf_paths):
    if _is_flow_only_param_name(requested_key):
        return {'ignored': True}

    key_parts = [part for part in re.split(r'[./\\]+', requested_key.strip()) if part]
    normalized_parts = tuple(_normalize_identifier(part) for part in key_parts)

    if len(normalized_parts) > 1:
        exact_path_matches = [
            path for path in all_paths
            if tuple(_normalize_identifier(part) for part in path) == normalized_parts
            and not _is_flow_only_param_name(path[-1])
        ]
        if len(exact_path_matches) == 1:
            return {'path': exact_path_matches[0]}
        if len(exact_path_matches) > 1:
            options = ', '.join(_format_config_path(path) for path in exact_path_matches)
            return {
                'error': (
                    f"Parameter '{requested_key}' is ambiguous. "
                    f"Use one of these dotted paths: {options}."
                )
            }

    normalized_key = _normalize_identifier(requested_key)
    leaf_matches = [
        path for path in leaf_paths
        if _normalize_identifier(path[-1]) == normalized_key
        and not _is_flow_only_param_name(path[-1])
    ]
    if len(leaf_matches) == 1:
        return {'path': leaf_matches[0]}
    if len(leaf_matches) > 1:
        options = ', '.join(_format_config_path(path) for path in leaf_matches)
        return {
            'error': (
                f"Parameter '{requested_key}' is ambiguous for this agent. "
                f"Use one of these dotted paths instead: {options}."
            )
        }

    candidate_names = sorted({
        _format_config_path(path)
        for path in all_paths
        if path and not _is_flow_only_param_name(path[-1])
    })
    suggestions = difflib.get_close_matches(requested_key, candidate_names, n=3, cutoff=0.55)
    suggestion_suffix = f" Did you mean: {', '.join(suggestions)}?" if suggestions else ''
    return {
        'error': (
            f"Parameter '{requested_key}' was not found in the target agent config."
            f"{suggestion_suffix}"
        )
    }


def _set_config_value(config, path_parts, value):
    current = config
    for key in path_parts[:-1]:
        next_value = current.get(key)
        if not isinstance(next_value, dict):
            next_value = {}
            current[key] = next_value
        current = next_value
    current[path_parts[-1]] = value


def _extract_string_key_from_get_call(node):
    if not isinstance(node, ast.Call):
        return None
    if not isinstance(node.func, ast.Attribute) or node.func.attr != 'get':
        return None
    if not node.args:
        return None
    key_node = node.args[0]
    if isinstance(key_node, ast.Constant) and isinstance(key_node.value, str):
        return key_node.value
    return None


# Variable names that denote the agent's loaded configuration mapping. Only a
# subscript whose base is one of these (``config['key']`` / ``self.config['key']``)
# is treated as a genuine config read — so an unrelated local ``somedict['text']``
# is never mistaken for a required config key.
_CONFIG_BASE_NAMES = frozenset({
    'config', 'cfg', 'conf', 'configuration', 'runtime_config', 'agent_config',
})


def _extract_string_key_from_subscript(node):
    """Return the string key of a ``config['key']`` subscript whose base is a
    known config mapping (see ``_CONFIG_BASE_NAMES``), else ``None``.

    Companion to ``_extract_string_key_from_get_call`` so the requirement
    analyzer can trace BOTH ``var = config.get('key')`` and
    ``var = config['key']`` reads back to a config key — and treat everything
    else (plain local variables) as NOT config-derived.
    """
    if not isinstance(node, ast.Subscript):
        return None
    base = node.value
    if isinstance(base, ast.Name):
        base_name = base.id
    elif isinstance(base, ast.Attribute):
        base_name = base.attr
    else:
        return None
    if base_name not in _CONFIG_BASE_NAMES:
        return None
    key_node = node.slice
    # Python 3.9+: ``node.slice`` is the index expression directly.
    if isinstance(key_node, ast.Constant) and isinstance(key_node.value, str):
        return key_node.value
    return None


def _extract_default_from_get_call(node):
    """Return ``(has_default, default_value)`` for a ``config.get(key, default)``.

    ``has_default`` is True when the call site provides any second positional
    argument; ``default_value`` is the literal Python value if it can be
    statically evaluated (``''``, ``[]``, ``False``, ``None``, etc.) — otherwise
    a sentinel ``object()`` is returned and the caller should treat the default
    as opaque-but-present.
    """
    if not isinstance(node, ast.Call):
        return False, None
    if not isinstance(node.func, ast.Attribute) or node.func.attr != 'get':
        return False, None
    if len(node.args) < 2:
        return False, None
    default_node = node.args[1]
    literal = _safe_literal_eval(default_node)
    if literal is None and not isinstance(default_node, ast.Constant):
        # Default expression is non-literal (e.g. another variable). The
        # script clearly tolerates the key being absent, so signal "default
        # present but opaque" via a sentinel.
        return True, _DEFAULT_SENTINEL
    return True, literal


_DEFAULT_SENTINEL = object()


def _safe_literal_eval(node):
    try:
        return ast.literal_eval(node)
    except Exception:
        return None


class _ConfigRequirementAnalyzer(ast.NodeVisitor):
    def __init__(self):
        self.variable_to_key = {}
        self.required_keys = set()
        # Keys that are read via ``config.get(key, <default>)`` with an
        # explicit default literal. The caller is signalling that the
        # empty/absent case is supported, so even if a downstream
        # ``if not <var>`` guard exists, the key MUST NOT be flagged as
        # mandatory by the runtime gate. Without this exclusion,
        # ``filetype_exclusions: ""`` (a perfectly valid default) gets
        # rejected and the LLM has to guess strings like ``'[]'`` to
        # satisfy a check that never should have fired.
        self.keys_with_explicit_default = set()

    def visit_Assign(self, node):
        key_name = _extract_string_key_from_get_call(node.value)
        has_default = False
        if key_name:
            has_default, _default_value = _extract_default_from_get_call(node.value)
        else:
            # ``var = config['key']`` — a subscript read of the config mapping.
            key_name = _extract_string_key_from_subscript(node.value)
        if key_name:
            if has_default:
                self.keys_with_explicit_default.add(key_name)
            for target in node.targets:
                if isinstance(target, ast.Name):
                    self.variable_to_key[target.id] = key_name
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        key_name = _extract_string_key_from_get_call(node.value)
        has_default = False
        if key_name:
            has_default, _default_value = _extract_default_from_get_call(node.value)
        else:
            key_name = _extract_string_key_from_subscript(node.value)
        if key_name and isinstance(node.target, ast.Name):
            if has_default:
                self.keys_with_explicit_default.add(key_name)
            self.variable_to_key[node.target.id] = key_name
        self.generic_visit(node)

    def visit_If(self, node):
        self.required_keys.update(self._extract_required_keys(node.test))
        self.generic_visit(node)

    def _extract_required_keys(self, node):
        if isinstance(node, ast.BoolOp):
            required = set()
            for value in node.values:
                required.update(self._extract_required_keys(value))
            return required

        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return self._extract_keys_from_reference(node.operand)

        if isinstance(node, ast.Compare) and len(node.ops) == 1 and len(node.comparators) == 1:
            if isinstance(node.ops[0], (ast.Eq, ast.Is)) and self._is_empty_literal(node.comparators[0]):
                return self._extract_keys_from_reference(node.left)

        return set()

    def _extract_keys_from_reference(self, node):
        if isinstance(node, ast.Name):
            # Only a variable actually traced back to a config read
            # (``var = config.get('k')`` / ``var = config['k']``) counts as a
            # required CONFIG key. A bare local variable guarded by ``if not x``
            # (e.g. the ``text`` temp in unrealer's _normalize_content_path, or
            # Blenderer's ``code``) is NOT a config field — flagging it produced
            # false "missing mandatory parameter: params.<x>" launch failures.
            key = self.variable_to_key.get(node.id)
            return {key} if key else set()

        # ``if not config['key']:`` — a direct config subscript in the guard.
        if isinstance(node, ast.Subscript):
            key_name = _extract_string_key_from_subscript(node)
            if key_name:
                return {key_name}

        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == 'len' and node.args:
                return self._extract_keys_from_reference(node.args[0])

            if isinstance(node.func, ast.Attribute):
                if node.func.attr == 'get':
                    key_name = _extract_string_key_from_get_call(node)
                    if key_name:
                        return {key_name}
                if node.func.attr in ('strip', 'lower', 'upper', 'rstrip', 'lstrip'):
                    return self._extract_keys_from_reference(node.func.value)

        return set()

    def _is_empty_literal(self, node):
        literal = _safe_literal_eval(node)
        return literal in (None, '', [], {}, ())


def _extract_required_key_names(agent_script_path):
    try:
        script_text = pathlib.Path(agent_script_path).read_text(encoding='utf-8')
    except OSError:
        return set()

    try:
        tree = ast.parse(script_text)
    except SyntaxError:
        return set()

    analyzer = _ConfigRequirementAnalyzer()
    analyzer.visit(tree)
    # Exclude any key that is read with an explicit default at its call site —
    # ``config.get(key, '')`` / ``config.get(key, [])`` etc. signal that the
    # script tolerates the empty case, regardless of any downstream
    # ``if not <var>`` early-exit guard. Without this exclusion the
    # _find_missing_required_config_paths gate (tools.py:1029) rejects any
    # legitimately-empty default and forces the LLM into a retry storm.
    excluded = {_normalize_identifier(key) for key in analyzer.keys_with_explicit_default if key}
    return {
        _normalize_identifier(key)
        for key in analyzer.required_keys
        if key and _normalize_identifier(key) not in excluded
    }


def _extract_config_comment_hints(config_path):
    comment_hints = {}
    try:
        lines = pathlib.Path(config_path).read_text(encoding='utf-8').splitlines()
    except OSError:
        return comment_hints

    pending_comments = []
    path_stack = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        if stripped.startswith('#'):
            pending_comments.append(stripped.lstrip('#').strip())
            continue

        match = re.match(r'^(?P<indent>\s*)(?P<key>[A-Za-z0-9_]+):', line)
        if not match:
            pending_comments = []
            continue

        indent = len(match.group('indent').replace('\t', '    '))
        key_name = match.group('key')

        while path_stack and path_stack[-1][0] >= indent:
            path_stack.pop()
        path_stack.append((indent, key_name))

        if pending_comments:
            path = tuple(item[1] for item in path_stack)
            comment_hints[path] = ' '.join(comment for comment in pending_comments if comment).strip()
            pending_comments = []

    return comment_hints


def _comment_requires_value(comment_text):
    if not comment_text:
        return False
    lowered = comment_text.lower()
    return any(hint in lowered for hint in _COMMENT_REQUIRED_HINTS)


def _is_effectively_empty_value(value):
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() == ''
    if isinstance(value, dict):
        return len(value) == 0
    if isinstance(value, (list, tuple, set)):
        if len(value) == 0:
            return True
        return all(_is_effectively_empty_value(item) for item in value)
    return False


def _find_missing_required_config_paths(config, config_path, agent_script_path):
    all_paths, _leaf_paths = _collect_config_paths(config)
    required_keys = _extract_required_key_names(agent_script_path)
    comment_hints = _extract_config_comment_hints(config_path)
    missing_items = []

    for path_parts, value in all_paths.items():
        if not _is_effectively_empty_value(value):
            continue

        normalized_leaf = _normalize_identifier(path_parts[-1])
        comment_text = comment_hints.get(path_parts, '')
        if normalized_leaf not in required_keys and not _comment_requires_value(comment_text):
            continue

        missing_items.append({
            'path': path_parts,
            'comment': comment_text,
        })

    missing_items.sort(key=lambda item: _format_config_path(item['path']))
    return missing_items


# Wrapped chat-agents whose INI_SECTION_<TYPE><<< KV header should be
# promoted to top-level keys on the tool's JSON result. This lets the
# Multi-Turn LLM see e.g. ``output_path`` as a first-class field instead
# of having to grep the log_excerpt for a saved-file path.
_PROMOTE_SECTION_FIELDS_BY_TEMPLATE_DIR: dict = {
    "kyberkeygen": ("status", "success", "operation", "algorithm", "output_path", "public_key_path", "private_key_ref", "certificate_path", "key_id", "signature_valid", "trusted", "trust_status", "bytes_processed", "sha256", "message", "recipient_key_id", "certificate_serial"),
    "kyberencryptor": ("status", "success", "operation", "algorithm", "output_path", "public_key_path", "private_key_ref", "certificate_path", "key_id", "signature_valid", "trusted", "trust_status", "bytes_processed", "sha256", "message", "recipient_key_id", "certificate_serial"),
    "kyberdecryptor": ("status", "success", "operation", "algorithm", "output_path", "public_key_path", "private_key_ref", "certificate_path", "key_id", "signature_valid", "trusted", "trust_status", "bytes_processed", "sha256", "message", "recipient_key_id", "certificate_serial"),
    "kybersigner": ("status", "success", "operation", "algorithm", "output_path", "public_key_path", "private_key_ref", "certificate_path", "key_id", "signature_valid", "trusted", "trust_status", "bytes_processed", "sha256", "message", "recipient_key_id", "certificate_serial"),
    "kyberverifsign": ("status", "success", "operation", "algorithm", "output_path", "public_key_path", "private_key_ref", "certificate_path", "key_id", "signature_valid", "trusted", "trust_status", "bytes_processed", "sha256", "message", "recipient_key_id", "certificate_serial"),
    "kybercertissuer": ("status", "success", "operation", "algorithm", "output_path", "public_key_path", "private_key_ref", "certificate_path", "key_id", "signature_valid", "trusted", "trust_status", "bytes_processed", "sha256", "message", "recipient_key_id", "certificate_serial"),
    "file_creator": ("output_path", "bytes", "output_sha256", "status"),
    "shoter": ("output_path", "output_dir", "filename", "all_screens", "coordinate_space",
               "capture_left", "capture_top", "capture_width", "capture_height",
               "image_width", "image_height", "captured_at", "monitors_json"),
    # PDFer: the LLM must be able to quote the exact file it just wrote back to the
    # user without re-parsing the INI_SECTION body, and `status` is what tells it a
    # fail-safe preflight REFUSED instead of a document being produced.
    "pdfer": (
        "output_path", "output_dir", "filename",
        "mode", "source_type", "page_count", "bytes", "images_used", "engine", "status",
    ),
    # LaTeXer: the LLM must be able to quote the exact PDF it just typeset back to the
    # user without re-parsing the INI_SECTION body, and `status` + `errors` are what tell
    # it a build was REFUSED / produced a PDF that still contains LaTeX errors.
    "latexer": (
        "output_path", "output_dir", "filename", "tex_path", "project_dir",
        "action", "engine", "distribution", "page_count", "bytes", "passes",
        "bibliography", "errors", "warnings", "success", "status",
        "style", "style_family", "style_mode", "style_count",
    ),
    # PPTXer: the LLM must be able to quote the exact deck it just wrote, and
    # `layout_clean` + `ground_truth` are what tell it whether the slides were
    # actually VERIFIED against PowerPoint's rendering or merely written — the
    # difference between "here is your deck" and "here is your deck, and I
    # checked it". `status` distinguishes a clean build from one with findings
    # and from a fail-safe refusal.
    "pptxer": (
        "output_path", "output_dir", "filename", "slide_count",
        "layout_clean", "ground_truth", "render_tier", "slides_rendered",
        "overlaps", "text_overflows", "nuance", "font_display", "bytes",
        "status",
    ),
    # Terminater: the LLM must be able to quote the exact command that ran, its exit
    # code and the output, and to tell a hung command from a finished one.  `status`
    # separates completed / command_failed / hung / operator_required / aborted;
    # `typed` + `user_part` show what Tlamatini typed vs what the USER typed in a
    # hand-over; `wait_reason` says why the wait ended.
    "tlamatini_controller": (
        "action", "steps_total", "steps_done", "steps_skipped", "steps_failed",
        "steps_scheduled", "value", "credits_available", "model", "checkbox", "user",
        "page", "message", "status",
    ),
    # Tlachihuani-Controller: `status` tells a finished step from one that waits for the
    # person (person_needed) or that this Tlachihuani cannot do yet (needs_newer), and
    # `next_step` is the one thing to tell the user.
    "tlachihuani_controller": (
        "action", "steps_total", "steps_done", "steps_skipped", "steps_failed", "ability",
        "value", "state", "changed", "next_step", "gesture_name", "flow_path", "run_id",
        "tlachihuani_version", "message", "status",
    ),
    "terminater": (
        "terminal_id", "kind", "title", "terminal_state", "command", "exit_code",
        "duration_seconds", "output_chars", "truncated", "hung", "aborted_by", "typed",
        "user_part", "user_line", "user_keys", "cursor", "watch_reason", "wait_reason",
        "layout", "area", "terminals", "hub", "message", "verified", "screen_line",
        "enter_pressed", "notes", "status",
    ),
    "camcorder": ("output_path", "output_dir", "filename", "media_type", "resolution"),
    "video_analyzer": (
        "verdict", "verdict_token", "confidence", "motion_score", "status", "video_path",
        "analysis_type", "analysis_token", "duration_seconds", "audio_status",
        "audio_track_count", "audio_tracks_analyzed", "language", "transcription_device",
        "transcript", "summary", "transcript_path", "segments_path", "report_path",
        "analysis_path", "segments_json", "warnings_json", "metadata_json", "frames_analyzed",
    ),
    # Surface the headline measurement so the LLM can answer "how fast is my
    # internet" straight from the tool result instead of re-reading the log.
    "netspeed_calculator": (
        "download_mbps", "upload_mbps", "latency_ms", "jitter_ms",
        "bufferbloat_grade", "packet_loss_pct", "providers_ok", "status", "json_path",
    ),
    "recorder": (
        "output_path", "output_dir", "filename",
        "device_index", "device_name", "sample_rate", "channels",
        "duration_seconds", "gain_percent", "clipped_samples", "format",
    ),
    "whisperer": (
        "transcript_path", "audio_path", "input_source",
        "engine", "model", "device", "language",
        "duration_seconds", "segments", "word_count", "status",
    ),
    "audioplayer": (
        "input_path", "input_dir", "filename",
        "device_index", "device_name", "file_sample_rate", "play_sample_rate",
        "channels", "volume_percent", "clipped_samples",
        "file_duration_seconds", "played_seconds", "play_mode", "loops",
        "format", "status",
    ),
    "videoplayer": (
        "input_path", "input_dir", "filename",
        "display_index", "display_geometry", "video_width", "video_height",
        "window_width", "window_height", "fullscreen", "volume_percent",
        "backend", "has_audio", "file_duration_seconds", "played_seconds",
        "play_mode", "loops", "format", "status",
    ),
    "talker": (
        "output_path", "output_dir", "filename",
        "model", "language", "voice", "gender", "emotion",
        "sample_rate", "audio_seconds", "char_count", "played", "status",
    ),
    "mouser": (
        "movement_type", "end_posx", "end_posy",
        "button_click", "clicked", "located_via",
        "action_status", "coordinate_space", "requested_posx", "requested_posy",
        "desktop_left", "desktop_top", "desktop_width", "desktop_height",
        "monitors_json", "window_handle",
    ),
    "keyboarder": (
        "action_status", "characters_sent", "commands_sent", "commands_total",
        "window_handle", "window_pid", "backend", "verification",
    ),
    "mcp_doctor": (
        "server_key", "servers_diagnosed", "active_servers", "summary",
        "status", "catalog_path", "transport", "runtime", "supported",
    ),
    "instant_messaging_doctor": (
        "platform", "status", "telegram_status", "whatsapp_status",
        "contact_status", "repair_status", "retry_status", "actions_required",
    ),
}


_INI_SECTION_BLOCK_RE = re.compile(
    r"INI_SECTION_(?P<type>[A-Z0-9_]+)<<<\s*\n(?P<body>.*?)\n>>>END_SECTION_(?P=type)",
    re.DOTALL,
)


def _maybe_promote_section_fields_to_payload(payload, spec) -> None:
    """If the spec is in ``_PROMOTE_SECTION_FIELDS_BY_TEMPLATE_DIR`` and the
    log_excerpt contains an ``INI_SECTION_<TYPE><<<`` block, lift its KV
    header fields onto ``payload`` (without overwriting existing keys).

    Called from ``_launch_wrapped_chat_agent``. Failure is silent — the
    feature is purely additive and must never block a successful run.
    """
    promote = _PROMOTE_SECTION_FIELDS_BY_TEMPLATE_DIR.get(getattr(spec, "template_dir", ""))
    if not promote:
        return
    log_excerpt = payload.get("log_excerpt") or ""
    if getattr(spec, 'template_dir', '') == 'video_analyzer':
        # Long transcripts outgrow log tails. Read only the last COMPLETE section's
        # header from the runner-owned log; never execute/follow paths from its body.
        try:
            header, candidate, in_header = [], None, False
            with open(payload.get('log_path') or '', encoding='utf-8', errors='replace') as source:
                for line in source:
                    if line.rstrip().endswith('INI_SECTION_VIDEO_ANALYZER<<<'):
                        candidate, in_header = [], True
                    elif line.strip() == '>>>END_SECTION_VIDEO_ANALYZER':
                        if candidate is not None:
                            header = candidate
                        candidate, in_header = None, False
                    elif in_header:
                        if not line.strip():
                            in_header = False
                        else:
                            candidate.append(line)
            if header:
                log_excerpt = 'INI_SECTION_VIDEO_ANALYZER<<<\n' + ''.join(header) + '\n>>>END_SECTION_VIDEO_ANALYZER'
        except (OSError, TypeError):
            pass
    if not log_excerpt:
        return
    match = _INI_SECTION_BLOCK_RE.search(log_excerpt)
    if not match:
        return
    body = match.group("body")
    # The Parametrizer convention is: KV header lines until the first
    # blank line, then the body becomes ``response_body``.
    header_lines = []
    for raw_line in body.splitlines():
        if raw_line.strip() == "":
            break
        header_lines.append(raw_line)
    for line in header_lines:
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if not key or key not in promote:
            continue
        if getattr(spec, 'template_dir', '') == 'video_analyzer' and len(value) > 16000:
            payload.setdefault('promoted_fields_truncated', []).append(key)
            # Keep JSON parseable. Complete content is in analysis_path/segments_path.
            value = '' if key.endswith('_json') else value[:16000]
        if key in payload:
            # ⚠️ COLLISION -- and this is THE bug that made a perfect run look
            # failed (Angela, LaTeXer wizard STEP 4, 2026-08-06).
            #
            # ``payload`` ALREADY carries a PROCESS-level value for this key:
            # ``status`` was set to "completed"/"failed" from the child's exit
            # code. The old code was ``payload.setdefault(key, value)``, so on
            # the one key that mattered most the promotion was a silent NO-OP
            # and the agent's OWN truthful verdict (``status: invalid``) was
            # THROWN AWAY. Downstream then judged the run by the crude exit
            # code, and ``mcp_agent._DIAGNOSTIC_COMPLETED_STATUSES`` -- written
            # to handle exactly this -- became UNREACHABLE dead code.
            #
            # TWO QUESTIONS, TWO ANSWERS, BOTH KEPT: the process view stays
            # under ``<key>``, the agent's self-report lands on ``agent_<key>``.
            # ``agent_verdict`` gives the agent's view PRECEDENCE. Never
            # collapse these back into one key.
            payload.setdefault("agent_" + key, value)
        else:
            payload[key] = value


def _resolve_template_agent_script_path(template_agent):
    primary_script = _safe_join_under(template_agent['agent_dir'], f"{template_agent['dir_name']}.py")
    if primary_script and os.path.isfile(primary_script):
        return primary_script

    candidates = []
    try:
        with os.scandir(template_agent['agent_dir']) as entries:
            for entry in entries:
                if entry.is_file() and entry.name.endswith('.py') and entry.name != '__init__.py':
                    candidates.append(os.path.realpath(os.path.abspath(entry.path)))
    except OSError:
        return None

    if len(candidates) == 1:
        return candidates[0]
    return None


def _resolve_python_executable():
    # FROZEN: ALWAYS use the Python carried inside Tlamatini's installation
    # (<install_dir>/python) — never a system Python or user PYTHON_HOME.
    if getattr(sys, 'frozen', False):
        carried = os.path.join(os.path.dirname(sys.executable), 'python', 'python.exe')
        if os.path.isfile(carried):
            return carried, None
        legacy = os.path.join(os.path.dirname(sys.executable), 'python.exe')
        if os.path.isfile(legacy):
            return legacy, None
        return None, (
            f"Tlamatini's carried Python was not found at '{carried}'. "
            "The installation appears incomplete — please reinstall Tlamatini."
        )

    return sys.executable, None


def _get_agent_process_label(template_agent):
    for agent in get_all_agents():
        description = agent.get('agentDescription', '')
        if _normalize_identifier(description) == template_agent['normalized_name']:
            return description
    return template_agent['dir_name']


def _read_running_pid(agent_dir):
    pid_path = os.path.join(agent_dir, 'agent.pid')
    if not os.path.exists(pid_path):
        return None

    try:
        with open(pid_path, 'r', encoding='utf-8') as file_handle:
            pid = int(file_handle.read().strip())
    except (OSError, ValueError):
        return None

    try:
        process = psutil.Process(pid)
        if process.status() == psutil.STATUS_ZOMBIE:
            return None
        return pid
    except Exception:
        return None


def _remove_pid_file(agent_dir):
    pid_path = os.path.join(agent_dir, 'agent.pid')
    if not os.path.exists(pid_path):
        return False
    try:
        os.remove(pid_path)
        return True
    except OSError:
        return False


def _get_live_process(pid):
    try:
        process = psutil.Process(pid)
        if process.status() == psutil.STATUS_ZOMBIE:
            return None
        return process
    except Exception:
        return None


def _find_processes_by_script(script_path):
    if not script_path or not os.path.isfile(script_path):
        return []

    normalized_script = os.path.normcase(os.path.realpath(os.path.abspath(script_path)))
    matches = {}

    for process in psutil.process_iter(['pid', 'cmdline']):
        try:
            cmdline = process.info.get('cmdline') or []
        except Exception:
            continue

        for arg in cmdline:
            if not arg:
                continue
            try:
                normalized_arg = os.path.normcase(os.path.realpath(os.path.abspath(arg)))
            except Exception:
                continue
            if normalized_arg == normalized_script:
                matches[process.pid] = process
                break

    return [matches[pid] for pid in sorted(matches)]


def _get_template_agent_runtime_state(template_agent, script_path=None):
    process_label = _get_agent_process_label(template_agent)
    processes_by_pid = {}
    stale_pid_file = False
    stale_registry = False

    running_pid = _read_running_pid(template_agent['agent_dir'])
    pid_path = os.path.join(template_agent['agent_dir'], 'agent.pid')
    if running_pid:
        process = _get_live_process(running_pid)
        if process:
            processes_by_pid[process.pid] = process
    elif os.path.exists(pid_path):
        stale_pid_file = True

    tracked_process = get_agent_process_by_description(process_label)
    if tracked_process:
        process = _get_live_process(tracked_process.agentProcessPid)
        if process:
            processes_by_pid[process.pid] = process
        else:
            stale_registry = True
            delete_agent_process_by_description(process_label)

    for process in _find_processes_by_script(script_path):
        processes_by_pid[process.pid] = process

    if stale_pid_file and not processes_by_pid:
        _remove_pid_file(template_agent['agent_dir'])

    return {
        'label': process_label,
        'processes': [processes_by_pid[pid] for pid in sorted(processes_by_pid)],
        'stale_pid_file': stale_pid_file,
        'stale_registry': stale_registry,
    }


def _terminate_process_tree(process):
    targeted = {}
    try:
        for child in process.children(recursive=True):
            targeted[child.pid] = child
    except Exception:
        pass
    targeted[process.pid] = process

    ordered_processes = [targeted[pid] for pid in sorted(targeted, reverse=True)]
    errors = []

    for current in ordered_processes:
        try:
            current.terminate()
        except psutil.NoSuchProcess:
            continue
        except Exception as exc:
            errors.append(f"{current.pid}: {exc}")

    _gone, alive = psutil.wait_procs(ordered_processes, timeout=3)
    if alive:
        for current in alive:
            try:
                current.kill()
            except psutil.NoSuchProcess:
                continue
            except Exception as exc:
                errors.append(f"{current.pid}: {exc}")
        _gone, alive = psutil.wait_procs(alive, timeout=3)

    surviving_pids = {current.pid for current in alive}
    stopped_pids = sorted(pid for pid in targeted if pid not in surviving_pids)

    return {
        'stopped_pids': stopped_pids,
        'surviving_pids': sorted(surviving_pids),
        'errors': errors,
    }

def get_all_agents():
    """Return all Agent records (name, content) as list of dicts."""
    return list(Agent.objects.values('agentName', 'agentDescription', 'agentContent'))

def get_all_agent_processes():
    """Return all AgentProcess records (name, content) as list of dicts."""
    return list(AgentProcess.objects.values('agentProcessDescription', 'agentProcessPid'))

def save_agent_process(agentProcessDescription, agentProcessPid):
    AgentProcess.objects.filter(agentProcessPid=agentProcessPid).delete()
    AgentProcess.objects.create(agentProcessDescription=agentProcessDescription, agentProcessPid=agentProcessPid)

def get_agent_process_by_pid(pid):
    try:
        return AgentProcess.objects.get(agentProcessPid=pid)
    except AgentProcess.DoesNotExist:
        return None

def delete_agent_process_by_pid(pid):
    AgentProcess.objects.filter(agentProcessPid=pid).delete()

def get_agent_process_by_description(description):
    try:
        return AgentProcess.objects.get(agentProcessDescription=description)
    except AgentProcess.DoesNotExist:
        return None

def delete_agent_process_by_description(description):
    AgentProcess.objects.filter(agentProcessDescription=description).delete()


def _tool_status_key(tool_description):
    return f"tool_{str(tool_description).lower()}_status"


def _agent_status_key(agent_description):
    """global_state key for an Agent row's enable flag (Configure Agents).

    Mirrors ``factory.setup_llm``'s ``'agent_'+descr.lower()+'_status'`` exactly,
    where ``descr`` is the Agent row ``agentDescription`` (for a wrapped tool:
    ``chat_agent_registry.agent_row_name(spec)``). e.g. Talker -> agent_talker_status.
    """
    return f"agent_{str(agent_description).lower()}_status"


def _tool_output(payload):
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)


def _quote_agent_assignment(value):
    text = "" if value is None else str(value)
    return "'" + text.replace("'", "''") + "'"


def _find_wrapped_chat_agent_spec(key):
    for candidate in WRAPPED_CHAT_AGENT_SPECS:
        if candidate.key == key or candidate.template_dir == key or candidate.tool_name == key:
            return candidate
    return None


def _build_instant_messaging_doctor_request(spec, runtime_config, payload):
    if not isinstance(runtime_config, dict):
        runtime_config = {}
    source_key = getattr(spec, "key", "") or ""
    platform = "telegram" if source_key == "telegrammer" else "whatsapp" if source_key == "whatsapper" else "both"
    parts = [
        "mode='auto'",
        f"platform={_quote_agent_assignment(platform)}",
        "retry_send=false",
        f"source_agents={_quote_agent_assignment(getattr(spec, 'display_name', source_key))}",
    ]

    contact_name = runtime_config.get("contact_name")
    if contact_name:
        parts.append(f"contact_name={_quote_agent_assignment(contact_name)}")
    message = runtime_config.get("message")
    if message:
        parts.append(f"message={_quote_agent_assignment(message)}")

    telegram_cfg = runtime_config.get("telegram") if isinstance(runtime_config.get("telegram"), dict) else {}
    telegram_recipient = telegram_cfg.get("chat_id")
    if telegram_recipient:
        parts.append(f"telegram.chat_id={_quote_agent_assignment(telegram_recipient)}")

    whatsapp_cfg = runtime_config.get("whatsapp") if isinstance(runtime_config.get("whatsapp"), dict) else {}
    whatsapp_recipient = whatsapp_cfg.get("to")
    if whatsapp_recipient:
        parts.append(f"whatsapp.to={_quote_agent_assignment(whatsapp_recipient)}")

    template = runtime_config.get("template")
    if template:
        parts.append(f"template={_quote_agent_assignment(template)}")
    template_language = runtime_config.get("template_language")
    if template_language:
        parts.append(f"template_language={_quote_agent_assignment(template_language)}")
    template_params = runtime_config.get("template_params")
    if template_params:
        try:
            parts.append(f"template_params={json.dumps(template_params, ensure_ascii=False)}")
        except (TypeError, ValueError):
            parts.append(f"template_params={_quote_agent_assignment(template_params)}")

    log_path = payload.get("log_path") if isinstance(payload, dict) else None
    if log_path:
        parts.append(f"failure_log_path={_quote_agent_assignment(log_path)}")
    log_excerpt = payload.get("log_excerpt") if isinstance(payload, dict) else None
    if log_excerpt:
        parts.append(f"failure_log_excerpt={_quote_agent_assignment(str(log_excerpt)[-4000:])}")

    return " ".join(parts)


def _maybe_launch_instant_messaging_doctor(payload, spec, runtime_config, *, auto_diagnose=True):
    if not auto_diagnose:
        return
    if getattr(spec, "key", None) not in {"telegrammer", "whatsapper"}:
        return
    if not isinstance(payload, dict) or str(payload.get("status", "")).lower() != "failed":
        return

    doctor_spec = _find_wrapped_chat_agent_spec("instant_messaging_doctor")
    if doctor_spec is None:
        payload["auto_doctor"] = {
            "status": "unavailable",
            "message": "Instant Messaging Doctor is not registered.",
        }
        return

    try:
        doctor_request = _build_instant_messaging_doctor_request(spec, runtime_config, payload)
        logger.info(
            "[tools._launch_wrapped_chat_agent] Auto-launching Instant Messaging Doctor after %s failure",
            getattr(spec, "display_name", getattr(spec, "key", "")),
        )
        doctor_result = _launch_wrapped_chat_agent(doctor_spec, doctor_request, auto_diagnose=False)
        try:
            payload["auto_doctor"] = json.loads(doctor_result)
        except (TypeError, ValueError):
            payload["auto_doctor"] = {
                "status": "error",
                "message": "Instant Messaging Doctor returned a non-JSON result.",
                "raw": str(doctor_result)[:2000],
            }
    except Exception as exc:
        logger.warning(
            "[tools._launch_wrapped_chat_agent] Instant Messaging Doctor auto-launch failed: %s",
            exc,
            exc_info=True,
        )
        payload["auto_doctor"] = {
            "status": "error",
            "message": f"Instant Messaging Doctor auto-launch failed: {exc}",
        }


def _find_template_agent_by_dir_name(dir_name):
    normalized = _normalize_identifier(dir_name)
    if normalized == 'kyberkeygen' and str(dir_name).strip().lower() != normalized:
        return None
    logger.info("[tools._find_template_agent_by_dir_name] Looking for dir_name = %s (normalized = %s)", dir_name, normalized)
    discovered = _discover_template_agents()
    logger.info("[tools._find_template_agent_by_dir_name] Discovered %d template agents", len(discovered))
    exact_key = _normalize_param_name(dir_name)
    matches = [agent for agent in discovered
               if _normalize_param_name(agent["dir_name"]) == exact_key]
    if not matches:
        matches = [agent for agent in discovered if agent["normalized_name"] == normalized]
    if len(matches) == 1:
        agent = matches[0]
        logger.info("[tools._find_template_agent_by_dir_name] FOUND: agent_dir = %s", agent["agent_dir"])
        return agent
    if len(matches) > 1:
        logger.warning("[tools._find_template_agent_by_dir_name] Ambiguous directory name: %s", dir_name)
        return None
    logger.warning("[tools._find_template_agent_by_dir_name] NOT FOUND: %s (normalized: %s). Available: %s",
                   dir_name, normalized, [a['dir_name'] for a in discovered])
    return None


def _maybe_parse_requested_assignments(request_text):
    if _find_first_assignment_index(request_text) < 0:
        return {'assignments': [], 'ignored': []}, None
    return _parse_requested_assignments(request_text)


_PQC_CHAT_TEMPLATES = frozenset({
    "kyberkeygen", "kyberencryptor", "kyberdecryptor",
    "kybersigner", "kyberverifsign", "kybercertissuer",
})
_PQC_SCALAR = re.compile(r"""[ \t]*(?:'[^'\r\n]*'|"[^"\r\n]*"|[0-9]+)(?=$|[\s,;.!?])""")


def _pqc_assignment_request(template_dir, text):
    """Keep explicit fields when a model puts prose between quoted paths.

    Consume each entire value before looking for another key. Never infer
    unlabelled paths or strip unknown settings from the validation input.
    Leave list literals, ambiguous quoting and other agents to the usual parser.
    """
    if template_dir not in _PQC_CHAT_TEMPLATES:
        return text
    start = _find_first_assignment_index(text)
    if start < 0:
        return text
    fields = []
    key = _ASSIGNMENT_START_RE.match(text, start)
    while key:
        value = _PQC_SCALAR.match(text, key.end())
        if not value:
            return text
        fields.append(text[key.start():value.end()])
        key = _ASSIGNMENT_START_RE.search(text, value.end())
        if key:
            gap = text[value.end():key.start()]
            if any(char in gap for char in "\"'=[]{}") or not gap or gap[-1] not in " \n\r\t,;":
                return text
    return ", ".join(fields) if len(fields) > 1 else text


def _apply_executer_request(config, request_text):
    # A shell assignment is script content. Some model calls repeat the same
    # command in prose and then provide explicit wrapper options in parentheses.
    text = request_text.strip()
    command = re.match(
        r'(?is)^(?:run|execute|ejecuta|ejecutar)\s+(?:(?:this|the|este|el)\s+)?'
        r'(?:command|script|comando)\b[^:\n=]*:\s*(.+)$', text,
    )
    if command:
        body = command[1]
        options = re.search(r"""(?is)\s+\((?:use|usa|usar|utiliza)\s+(script\s*=\s*['"].*)\)\s*$""", body)
        if options:
            text = options[1]
        elif re.match(r'(?i)^script\s*=', body):
            text = body
        else:
            return _apply_typed_overrides_to_config(config, {'script': body})
    elif re.match(r'(?i)^@?set\s+"?[A-Za-z_][A-Za-z0-9_]*=', text):
        return _apply_typed_overrides_to_config(config, {'script': text})
    return _apply_requested_assignments_to_config(config, text, aliases={'timeout': 'command_timeout_seconds'})


def _timeout_alias(config):
    """Let ``timeout='900'`` in a chat request set the agent's own time limit."""
    if isinstance(config, dict) and 'timeout' not in config:
        for key in ('command_timeout_seconds', 'command_timeout'):
            if key in config:
                return {'timeout': key}
    return None


_SETTING_AFTER_SCRIPT = (
    r"""\s*(?:,|;)\s*(?:(?:and|with)\s+)?([A-Za-z_][A-Za-z0-9_.]*)\s*=\s*"""
    r"""('[^'\n]*'|"[^"\n]*"|\[[^\]\n]*\]|[^\s,;'"\[\]()]+(?:\s*(?:s|sec|seconds)\b)?)"""
)
_SETTING_AFTER_SCRIPT_RE = re.compile(_SETTING_AFTER_SCRIPT, re.IGNORECASE)
_SETTINGS_TAIL_RE = re.compile(r"""(?P<quote>['"])(?P<settings>(?:%s)+)[\s.]*\Z""" % re.sub(
    r'\((?!\?)', '(?:', _SETTING_AFTER_SCRIPT), re.IGNORECASE)
_LIMIT_SECONDS_RE = re.compile(r'(\d+(?:\.\d+)?)\s*(?:s|sec|seconds)?', re.IGNORECASE)


def _split_settings_tail(request_text, config):
    """``script='several lines', execute_forked_window=true, timeout='900'``.

    A quoted value of several lines stays open until the end of the request, so the
    settings written after it would become the last words of the script, and they would
    be lost. Only settings that the agent really has are taken out; anything else stays
    in the script. Returns ``(request without them, {config key: value})``.
    """
    limit_key = (_timeout_alias(config) or {}).get('timeout')
    if not limit_key or not isinstance(request_text, str) or '\n' not in request_text:
        return request_text, {}
    # The settings are the last words, after the last line of the script.
    for quote in re.finditer(r"""['"](?=\s*[,;])""", request_text):
        tail = _SETTINGS_TAIL_RE.match(request_text, quote.start())
        if not tail or '\n' not in request_text[:quote.start()]:
            continue
        found = {}
        for name, written in _SETTING_AFTER_SCRIPT_RE.findall(tail['settings']):
            name = name.lower()
            key = limit_key if name in ('timeout', 'command_timeout_seconds', 'command_timeout') else name
            if _is_flow_only_param_name(name):
                continue
            if key not in config or isinstance(config[key], dict):
                found = None
                break
            value = _coerce_assignment_value(written)
            if key == limit_key:
                seconds = _LIMIT_SECONDS_RE.fullmatch(str(value).strip())
                if not seconds:
                    found = None
                    break
                value = float(seconds[1])
                value = int(value) if value.is_integer() else value
            found[key] = value
        if found is not None:
            return request_text[:quote.start()] + tail['quote'], found
    return request_text, {}


def _apply_requested_assignments_to_config(config, request_text, *, aliases=None):
    parse_result, parse_error = _maybe_parse_requested_assignments(request_text)
    if parse_error:
        return None, parse_error, []

    if not isinstance(parse_result, dict):
        return None, "Error: Could not parse agent parameter assignments.", []

    all_paths, leaf_paths = _collect_config_paths(config)
    pending_updates = []
    resolution_errors = []
    ignored_params = list(parse_result.get('ignored', []))

    if all_paths:
        for assignment in parse_result.get('assignments', []):
            requested_key = assignment['requested_key']
            if aliases:
                requested_key = aliases.get(requested_key.lower(), requested_key)
            resolution = _resolve_config_path(requested_key, all_paths, leaf_paths)
            if resolution.get('ignored'):
                ignored_params.append(requested_key)
                continue
            if resolution.get('error'):
                resolution_errors.append(resolution['error'])
                continue
            pending_updates.append({
                'path': resolution['path'],
                'value': assignment['value'],
            })
    elif parse_result.get('assignments'):
        resolution_errors.append("The target agent config has no assignable YAML keys.")

    if resolution_errors:
        return None, " ".join(resolution_errors), ignored_params

    changed_paths = []
    for update in pending_updates:
        _set_config_value(config, update['path'], update['value'])
        changed_paths.append(_format_config_path(update['path']))

    return config, None, ignored_params + changed_paths


def _apply_typed_overrides_to_config(config, overrides):
    """The typed twin of ``_apply_requested_assignments_to_config``.

    ``overrides`` arrives as real typed values from a tool schema (never out of a sentence), so
    each one is set exactly as given.  A key the agent's config does not have is a request
    error, not something to guess at.  Returns the same ``(config, error, notes)`` triple.
    """
    if not isinstance(overrides, dict):
        return None, "Error: the typed arguments are not a mapping.", []
    unknown = sorted(str(key) for key in overrides if key not in config)
    if unknown:
        return None, "Error: the agent has no setting named " + ", ".join(unknown) + ".", []
    changed = []
    for key, value in overrides.items():
        config[key] = value
        changed.append(str(key))
    return config, None, changed


def _non_flow_missing_required_paths(config, config_path, script_path):
    missing_items = _find_missing_required_config_paths(config, config_path, script_path)
    filtered = []
    for item in missing_items:
        path = item.get('path') or ()
        if not path:
            continue
        if _is_flow_only_param_name(path[-1]):
            continue
        filtered.append(item)
    return filtered


def _seed_global_agent_defaults(template_dir, runtime_config):
    """Inject Tlamatini-global defaults into a wrapped agent's runtime config
    BEFORE the LLM's per-call assignments are applied, so the LLM can still
    override any of them by naming the parameter explicitly.

    Kalier is the "embedded client" for the MCP-Kali-Server: instead of the
    user wiring Claude Desktop's ``client.py --server http://KALI_IP:5000``,
    Tlamatini itself is the client and the Kali box URL lives once in
    ``config.json`` (``kali_server_url`` — editable via Config -> URLs). We
    seed it as the default ``server_url`` here so plain prompts like
    "scan 10.0.0.5 and give me a report" target the configured Kali box
    without the LLM (or the user) ever repeating the URL.
    """
    if not isinstance(runtime_config, dict):
        return runtime_config

    if template_dir == "terminater":
        # The terminal hub's loopback token must exist BEFORE the agent starts: the
        # agent inherits it through the environment (and finds the rendezvous file
        # as a second way). Best-effort -- without it the agent simply runs
        # standalone, it never fails to launch.
        try:
            from . import terminal_hub as _terminal_hub
            _terminal_hub.ensure_ready()
        except Exception as exc:  # pragma: no cover - best-effort
            logger.warning("[tools._seed_global_agent_defaults] terminal hub not ready: %s", exc)

    if template_dir in ("tlamatini_controller", "tlachihuani_controller"):
        # Same reason: the address and the key of this Tlamatini reach the agent ONLY through the
        # environment it inherits. Without them it refuses, which is what it must do anywhere else.
        try:
            from . import controller_hub as _controller_hub
            _controller_hub.ensure_ready()
        except Exception as exc:  # pragma: no cover - best-effort
            logger.warning("[tools._seed_global_agent_defaults] controller hub not ready: %s", exc)

    if template_dir == "kalier":
        try:
            configured = get_config_value("kali_server_url", "")
        except Exception as exc:  # pragma: no cover - config read is best-effort
            logger.warning("[tools._seed_global_agent_defaults] could not read kali_server_url: %s", exc)
            configured = ""
        if isinstance(configured, str) and configured.strip():
            runtime_config["server_url"] = configured.strip()
            logger.info(
                "[tools._seed_global_agent_defaults] Kalier server_url seeded from config: %s",
                configured.strip(),
            )

    if template_dir == "image_interpreter":
        # Image-Interpreter runs a TRIPLE-MODEL pipeline (interpreter_model_1 +
        # interpreter_model_2 in parallel, then merging_model fuses both). The
        # three models live once in config.json (Config -> Models: "Image
        # interpreter 1 / 2" + "Image merger") so chat prompts never repeat
        # them. Only non-empty configured values are seeded, so an explicit
        # per-call value still wins.
        for cfg_key, field in (
            ("image_interpreter_model", "interpreter_model_1"),
            ("image_interpreter_model_2", "interpreter_model_2"),
            ("image_merging_model", "merging_model"),
        ):
            try:
                configured = get_config_value(cfg_key, "")
            except Exception as exc:  # pragma: no cover - config read is best-effort
                logger.warning("[tools._seed_global_agent_defaults] could not read %s: %s", cfg_key, exc)
                continue
            if isinstance(configured, str) and configured.strip():
                runtime_config[field] = configured.strip()
                logger.info(
                    "[tools._seed_global_agent_defaults] Image-Interpreter %s seeded from config %s: %s",
                    field, cfg_key, configured.strip(),
                )

    if template_dir == "pdfer":
        # PDFer's OPTIONAL design consultation and its optional content polish
        # both talk to Ollama. Angela's brief was explicit: it should call
        # "the default model of Tlamatini (according to her configuration)" —
        # so the endpoint and model come from config.json rather than from the
        # agent's own defaults, and a chat prompt never has to name them.
        #
        # Only NON-EMPTY configured values are seeded, so an explicit per-call
        # ollama_model= still wins, and a build with no Ollama configured
        # keeps the agent's own fallbacks.
        for cfg_key, field in (
            ("ollama_base_url", "ollama_url"),
            ("unified_agent_model", "ollama_model"),
            ("ollama_token", "ollama_token"),
        ):
            try:
                configured = get_config_value(cfg_key, "")
            except Exception as exc:  # pragma: no cover - config read is best-effort
                logger.warning("[tools._seed_global_agent_defaults] could not read %s: %s", cfg_key, exc)
                continue
            if not isinstance(configured, str) or not configured.strip():
                continue
            value = configured.strip()
            # A placeholder token is worse than no token: it turns a working
            # anonymous call into an authenticated rejection.
            if field == "ollama_token" and value.startswith("<"):
                continue
            runtime_config[field] = value
            if field == "ollama_token":
                logger.info(
                    "[tools._seed_global_agent_defaults] PDFer ollama_token seeded from config (length=%d)",
                    len(value),
                )
            else:
                logger.info(
                    "[tools._seed_global_agent_defaults] PDFer %s seeded from config %s: %s",
                    field, cfg_key, value,
                )
    if template_dir == "discoverer":
        # Discoverer is the "embedded client" for the ProjectDiscovery suite: the
        # OPTIONAL pdcp_api_key lives once in config.json (Config -> Access Keys
        # Wizard, "Security Recon (ProjectDiscovery)") so recon prompts never repeat
        # it. Seed it as the default so cvemap/nuclei cloud features authenticate
        # without the LLM (or the user) ever pasting the key.
        try:
            configured = get_config_value("pdcp_api_key", "")
        except Exception as exc:  # pragma: no cover - config read is best-effort
            logger.warning("[tools._seed_global_agent_defaults] could not read pdcp_api_key: %s", exc)
            configured = ""
        if isinstance(configured, str) and configured.strip():
            runtime_config["pdcp_api_key"] = configured.strip()
            # NEVER log the key itself - only that one was seeded (length only).
            logger.info(
                "[tools._seed_global_agent_defaults] Discoverer pdcp_api_key seeded from config (length=%d)",
                len(configured.strip()),
            )

    if template_dir == "stm32er":
        # STM32er is the "embedded client" for the STM32 Template Project MCP:
        # the server path / interpreter / scaffold root / IDE root live once in
        # config.json (Config -> URLs) so firmware prompts never repeat them.
        # Each global maps to the matching config.yaml field; only non-empty
        # configured values are seeded, so an explicit per-call value still wins.
        for cfg_key, field in (
            ("stm32_mcp_server_script", "server_script"),
            ("stm32_mcp_python", "mcp_python"),
            ("stm32_template_dir", "template_dir"),
            ("stm32_ide_root", "ide_root"),
            ("stm32_mcp_repo_url", "mcp_repo_url"),
            ("stm32_mcp_install_dir", "mcp_install_dir"),
            # Phase 1 PlatformIO backend — SHARE the same `pio` globals as ESP32er so
            # one PlatformIO install serves both firmware agents (Config -> URLs).
            ("pio_executable", "pio_executable"),
            ("pio_core_dir", "pio_core_dir"),
        ):
            try:
                configured = get_config_value(cfg_key, "")
            except Exception as exc:  # pragma: no cover - config read is best-effort
                logger.warning("[tools._seed_global_agent_defaults] could not read %s: %s", cfg_key, exc)
                continue
            if isinstance(configured, str) and configured.strip():
                runtime_config[field] = configured.strip()
                logger.info(
                    "[tools._seed_global_agent_defaults] STM32er %s seeded from config %s: %s",
                    field, cfg_key, configured.strip(),
                )

    if template_dir == "esp32er":
        # ESP32er is the "embedded client" for PlatformIO Core: the `pio` executable
        # path and core dir live once in config.json (Config -> URLs) so firmware
        # prompts never repeat them. Only non-empty configured values are seeded, so
        # an explicit per-call value still wins.
        for cfg_key, field in (
            ("pio_executable", "pio_executable"),
            ("pio_core_dir", "pio_core_dir"),
        ):
            try:
                configured = get_config_value(cfg_key, "")
            except Exception as exc:  # pragma: no cover - config read is best-effort
                logger.warning("[tools._seed_global_agent_defaults] could not read %s: %s", cfg_key, exc)
                continue
            if isinstance(configured, str) and configured.strip():
                runtime_config[field] = configured.strip()
                logger.info(
                    "[tools._seed_global_agent_defaults] ESP32er %s seeded from config %s: %s",
                    field, cfg_key, configured.strip(),
                )

    if template_dir == "esphomer":
        # ESPHomer is the "embedded client" for ESPHome: the `esphome` executable
        # path lives once in config.json (Config -> URLs) so device prompts never
        # repeat it. Only non-empty configured values are seeded, so an explicit
        # per-call value still wins.
        for cfg_key, field in (
            ("esphome_executable", "esphome_executable"),
        ):
            try:
                configured = get_config_value(cfg_key, "")
            except Exception as exc:  # pragma: no cover - config read is best-effort
                logger.warning("[tools._seed_global_agent_defaults] could not read %s: %s", cfg_key, exc)
                continue
            if isinstance(configured, str) and configured.strip():
                runtime_config[field] = configured.strip()
                logger.info(
                    "[tools._seed_global_agent_defaults] ESPHomer %s seeded from config %s: %s",
                    field, cfg_key, configured.strip(),
                )

    if template_dir == "arduiner":
        # Arduiner is the "embedded client" for the Arduino CLI: the `arduino-cli`
        # binary path and install dir live once in config.json (Config -> URLs) so
        # firmware prompts never repeat them. Only non-empty configured values are
        # seeded, so an explicit per-call value still wins.
        for cfg_key, field in (
            ("arduino_cli_executable", "arduino_cli_executable"),
            ("arduino_cli_install_dir", "arduino_cli_install_dir"),
        ):
            try:
                configured = get_config_value(cfg_key, "")
            except Exception as exc:  # pragma: no cover - config read is best-effort
                logger.warning("[tools._seed_global_agent_defaults] could not read %s: %s", cfg_key, exc)
                continue
            if isinstance(configured, str) and configured.strip():
                runtime_config[field] = configured.strip()
                logger.info(
                    "[tools._seed_global_agent_defaults] Arduiner %s seeded from config %s: %s",
                    field, cfg_key, configured.strip(),
                )

    if template_dir == "telegrammer":
        # Telegrammer uses official Telegram surfaces only. Bot API fields and
        # optional Telegram user-session fields live once in config.json / env so
        # chat prompts never repeat them. Explicit per-call values still win.
        # Only non-empty, non-placeholder values seed. Secret values are NOT
        # logged (only the field name).
        tg_block = runtime_config.get("telegram")
        if not isinstance(tg_block, dict):
            tg_block = {}
        for cfg_key, field in (
            ("telegram_bot_token", "bot_token"),
            ("telegram_api_id", "api_id"),
            ("telegram_api_hash", "api_hash"),
            ("telegram_session_name", "session_name"),
            ("telegram_session_string", "session_string"),
            ("telegram_provider", "provider"),
        ):
            try:
                configured = get_config_value(cfg_key, "")
            except Exception as exc:  # pragma: no cover - config read is best-effort
                logger.warning("[tools._seed_global_agent_defaults] could not read %s: %s", cfg_key, exc)
                configured = ""
            value = configured.strip() if isinstance(configured, str) else ""
            is_placeholder = value.startswith("<") and value.endswith(">")
            if value and not is_placeholder:
                tg_block[field] = value
                logger.info(
                    "[tools._seed_global_agent_defaults] Telegrammer telegram.%s seeded from config %s",
                    field, cfg_key,
                )
        if tg_block:
            runtime_config["telegram"] = tg_block

    if template_dir == "whatsapper":
        # Whatsapper is the "embedded client" for Meta's WhatsApp Cloud API: the
        # sending number's phone_number_id + the permanent access_token live once
        # in config.json (Config -> URLs: whatsapp_*) so chat prompts never repeat
        # them. They are seeded into the nested ``whatsapp:`` block; an explicit
        # per-call value still wins. Only non-empty, non-placeholder values seed.
        wa_block = runtime_config.get("whatsapp")
        if not isinstance(wa_block, dict):
            wa_block = {}
        for cfg_key, field in (
            ("whatsapp_phone_number_id", "phone_number_id"),
            ("whatsapp_access_token", "access_token"),
            ("whatsapp_graph_base", "graph_base"),
            ("whatsapp_api_version", "api_version"),
        ):
            try:
                configured = get_config_value(cfg_key, "")
            except Exception as exc:  # pragma: no cover - config read is best-effort
                logger.warning("[tools._seed_global_agent_defaults] could not read %s: %s", cfg_key, exc)
                continue
            value = configured.strip() if isinstance(configured, str) else ""
            is_placeholder = value.startswith("<") and value.endswith(">")
            if value and not is_placeholder:
                wa_block[field] = value
                # Don't log the access_token value (secret); log only the field name.
                logger.info(
                    "[tools._seed_global_agent_defaults] Whatsapper whatsapp.%s seeded from config %s",
                    field, cfg_key,
                )
        if wa_block:
            runtime_config["whatsapp"] = wa_block

    # Apply model defaults before per-call assignments, including nested fields.
    # Agents without registered model fields must not read unrelated settings.
    # Besides unnecessary I/O, those reads made a local-only agent depend on
    # model configuration availability (and broke Kalier's best-effort seeding).
    if any(field['agent'] == template_dir for field in MODEL_FIELDS):
        model_config = {field['key']: get_config_value(field['key'], None) for field in MODEL_FIELDS}
        runtime_config = resolve_agent_models(template_dir, runtime_config, model_config, force=True)
    return runtime_config


# ----------------------------------------------------------------------------
# Pre-launch action preview (visibility into tlamatini.log BEFORE the spawn)
# ----------------------------------------------------------------------------
# Surfaces the exact action Tlamatini is ABOUT to hand off, immediately before
# _launch_wrapped_chat_agent spawns the agent subprocess. This is the user's
# "see what's going to run, in plain text, in the log file" moment -- a single
# atomic INFO entry so concurrent log writes can't interleave it (same rule the
# Parametrizer-section emitters in agents/*/<name>.py follow).
#
# Two shapes per agent, both optional:
#   - body  : (config_field, payload_label) -- a long, free-form payload
#             rendered between `--- begin <label> ---` and `--- end <label> ---`
#             markers (e.g. Executer's shell command, Pythonxer's python code,
#             SSHer's remote command, Apirer's HTTP body, File-Creator's file
#             content). Truncated past _PRE_LAUNCH_PREVIEW_MAX_CHARS.
#   - params: tuple of dotted config paths rendered as `key : value` lines
#             (e.g. SSHer's user/ip, Apirer's method/url, Deleter's file glob).
#
# An agent can declare body, params, or both. Agents whose work is purely
# observational (Crawler, Summarizer, Prompter, File-Interpreter,
# File-Extractor, Image-Interpreter, Shoter, Monitor-*, RecMailer, Sleeper,
# Googler) are deliberately ABSENT from the registry -- there is no
# "about-to-mutate" surface worth pre-announcing for a read-only agent.
_PRE_LAUNCH_PREVIEW_MAX_CHARS = 8000  # cap so a giant inlined payload can't flood the log

# Keys whose values must NOT land in the log under any circumstance. Matched
# case-insensitively against the LEAF key name (so 'smtp.password' and
# 'tlamatini.password' both redact). Belt-and-braces beyond the existing
# `secret_paths` in agent_contracts.py.
_PRE_LAUNCH_PREVIEW_SECRET_LEAF_PATTERNS = (
    'password', 'secret', 'api_hash', 'api_token', 'apikey', 'api_key',
    'access_token', 'bot_token', 'private_key', 'verify_token', 'session_string',
)

_PRE_LAUNCH_PREVIEW_BY_TEMPLATE = {
    "kyberkeygen": {"title": "KyberKeyGen NEW FILES",
        "params": ("key_type", "output_dir", "key_label",)},
    "kyberencryptor": {"title": "KyberEncryptor NEW FILES",
        "params": ("input_path", "recipient_public_key_path", "recipient_certificate_path", "trusted_ca_path", "output_path", "max_input_bytes",)},
    "kyberdecryptor": {"title": "KyberDecryptor NEW FILES",
        "params": ("input_path", "output_path", "max_input_bytes",)},
    "kybersigner": {"title": "KyberSigner NEW FILES",
        "params": ("input_path", "signer_certificate_path", "output_path", "max_input_bytes",)},
    "kybercertissuer": {"title": "KyberCertIssuer NEW FILES",
        "params": ("action", "subject_public_key_path", "issuer_certificate_path", "common_name", "organization", "country", "validity_days", "dns_names", "email_addresses", "output_path",)},
    'torrenter': {'title': 'TORRENTER JOBS ACTION', 'body': ('action', 'action'),
                  'params': ()},
    # --- document / presentation authoring ------------------------------
    # PPTXer gets a preview because a run has a real COST worth showing first:
    # it writes a .pptx plus a folder of rendered PNGs to a free-form path, and
    # it FETCHES MEDIA from the internet. Showing the deck's opening content and
    # its destination before the spawn is the difference between "it made a
    # file somewhere" and an informed Proceed.
    'pptxer':         {'title': 'PPTXER PRESENTATION TO BUILD',
                       'body': ('input_text', 'deck content'),
                       'params': ('action', 'nuance', 'predominant_color',
                                  'slide_size', 'images', 'video',
                                  'output_dir', 'filename')},

    # --- visible, user-supervised terminals -------------------------------
    # Terminater types a command into a terminal the USER is watching.  The preview shows
    # exactly what will be typed (and which terminal kind) before the spawn, which is the
    # difference between "a terminal did something" and an informed Proceed.
    'terminater':     {'title': 'TERMINATER COMMAND TO TYPE',
                       'body': ('text', 'command'),
                       'params': ('action', 'terminal', 'kind', 'title', 'cwd',
                                  'submit', 'typing_wpm')},

    # --- direct execution -----------------------------------------------
    'executer':       {'title': 'EXECUTER COMMAND TO RUN',
                       'body': ('script', 'command')},
    'pythonxer':      {'title': 'PYTHONXER SCRIPT TO RUN',
                       'body': ('script', 'python script')},

    # --- remote shell / file transfer -----------------------------------
    'ssher':          {'title': 'SSHER REMOTE COMMAND TO RUN',
                       'body': ('script', 'remote command'),
                       'params': ('user', 'ip')},
    'scper':          {'title': 'SCPER FILE TRANSFER TO PERFORM',
                       'params': ('direction', 'user', 'ip', 'file')},

    # --- containers / infra ---------------------------------------------
    'dockerer':       {'title': 'DOCKERER COMMAND TO RUN',
                       'body': ('command', 'docker command')},
    'kuberneter':     {'title': 'KUBERNETER kubectl COMMAND TO RUN',
                       'params': ('command', 'namespace', 'extra_args', 'custom_command')},

    # --- vcs ------------------------------------------------------------
    'gitter':         {'title': 'GITTER GIT COMMAND TO RUN',
                       'params': ('repo_path', 'command', 'branch', 'commit_message',
                                  'remote', 'custom_command')},

    # --- databases ------------------------------------------------------
    'sqler':          {'title': 'SQLER SCRIPT TO EXECUTE',
                       'body': ('script', 'sql / python script'),
                       'params': ('sql_connection.server', 'sql_connection.database',
                                  'sql_connection.username')},
    'mongoxer':       {'title': 'MONGOXER SCRIPT TO RUN',
                       'body': ('script', 'pymongo script'),
                       'params': ('mongo_connection.connection_string',
                                  'mongo_connection.database',
                                  'mongo_connection.login')},

    # --- ci -------------------------------------------------------------
    'jenkinser':      {'title': 'JENKINSER JOB TO TRIGGER',
                       'params': ('jenkins_url', 'job_name', 'user',
                                  'parameters', 'use_parameters')},

    # --- http -----------------------------------------------------------
    'apirer':         {'title': 'APIRER HTTP REQUEST TO SEND',
                       'body': ('body', 'request body'),
                       'params': ('method', 'url', 'headers',
                                  'expected_status', 'timeout')},

    # --- filesystem -----------------------------------------------------
    'file_creator':   {'title': 'FILE-CREATOR FILE TO WRITE',
                       'body': ('content', 'file content'),
                       'params': ('file_path',)},
    'mover':          {'title': 'MOVER FILE OPERATION TO PERFORM',
                       'params': ('operation', 'source_files', 'destination_folder',
                                  'recursive', 'filetype_exclusions', 'trigger_mode',
                                  'trigger_event_string')},
    'deleter':        {'title': 'DELETER FILE DELETION TO PERFORM',
                       'params': ('files_to_delete', 'recursive',
                                  'filetype_exclusions', 'trigger_mode',
                                  'trigger_event_string')},

    # --- messaging ------------------------------------------------------
    'emailer':        {'title': 'EMAILER MESSAGE TO SEND',
                       'body': ('email.body', 'email body'),
                       'params': ('smtp.host', 'smtp.port', 'smtp.username',
                                  'smtp.use_tls', 'smtp.use_ssl',
                                  'email.from_address', 'email.to_addresses',
                                  'email.cc_addresses', 'email.bcc_addresses',
                                  'email.subject', 'email.attachments',
                                  'pattern', 'attach_log')},
    'telegrammer':    {'title': 'TELEGRAMMER MESSAGE TO SEND',
                       'body': ('message', 'telegram message'),
                       'params': ('mode', 'telegram.bot_token', 'telegram.chat_id',
                                  'telegram.provider', 'telegram.api_id',
                                  'telegram.api_hash', 'telegram.session_name',
                                  'telegram.session_string', 'contact_name',
                                  'rx_max_seconds')},
    'whatsapper':     {'title': 'WHATSAPPER MESSAGE TO SEND',
                       'body': ('message', 'whatsapp message'),
                       'params': ('mode', 'whatsapp.phone_number_id',
                                  'whatsapp.access_token', 'whatsapp.to',
                                  'contact_name', 'template', 'rx_max_seconds')},
    'notifier':       {'title': 'NOTIFIER DESKTOP ALERT TO RAISE',
                       'params': ('target.mode', 'target.search_strings',
                                  'target.outcome_detail', 'target.sound_enabled',
                                  'target.shutdown_on_match', 'target.poll_interval')},

    # --- desktop ui -----------------------------------------------------
    'keyboarder':     {'title': 'KEYBOARDER KEYSTROKES TO TYPE',
                       'body': ('input_sequence', 'key sequence'),
                       'params': ('stride_delay', 'typing_interval_ms', 'input_mode', 'text',
                                  'window_title', 'window_handle', 'window_match_index')},
    'mouser':         {'title': 'MOUSER POINTER ACTION TO PERFORM',
                       'params': ('movement_type', 'actual_position',
                                  'ini_posx', 'ini_posy', 'end_posx', 'end_posy',
                                  'button_click', 'total_time',
                                   'window_title', 'window_anchor',
                                   'window_handle', 'window_match_index', 'window_area',
                                   'coordinate_space', 'capture_left', 'capture_top',
                                   'capture_width', 'capture_height', 'image_width', 'image_height',
                                  'locate_image_path', 'locate_confidence',
                                  'scroll_amount')},
    'windower':       {'title': 'WINDOWER WINDOW OPERATION TO PERFORM',
                       'params': ('action', 'window_title', 'match_mode',
                                  'match_index', 'pos_x', 'pos_y',
                                  'width', 'height', 'arrange_mode',
                                  'activate_after', 'fail_if_absent')},

    # --- offensive security ---------------------------------------------
    'kalier':         {'title': 'KALIER PENTEST ACTION TO RUN',
                       'body': ('command', 'shell command'),
                       'params': ('action', 'server_url', 'target', 'url',
                                  'additional_args', 'scan_type', 'ports',
                                  'mode', 'wordlist', 'data', 'module', 'options',
                                  'service', 'username', 'username_file',
                                  'password_file', 'hash_file', 'format', 'timeout')},

    # --- embedded firmware ----------------------------------------------
    'stm32er':        {'title': 'STM32ER FIRMWARE ACTION TO RUN',
                       'body': ('content', 'source content (write_source)'),
                       'params': ('action', 'stm32_backend', 'board', 'framework',
                                  'environment', 'device', 'project_dir', 'name',
                                  'dest_parent', 'rel_path', 'system',
                                  'binary', 'port', 'baud', 'data',
                                  'address', 'symbol', 'value', 'variables',
                                  'monitor_seconds', 'boards_query', 'pkg_spec',
                                  'server_script', 'pio_executable',
                                  'mcp_python', 'auto_bootstrap', 'preflight')},
    'esp32er':        {'title': 'ESP32ER FIRMWARE ACTION TO RUN',
                       'body': ('content', 'source content (write_source)'),
                       'params': ('action', 'project_dir', 'board', 'framework',
                                  'environment', 'rel_path', 'boards_query',
                                  'monitor_seconds', 'pio_executable',
                                  'auto_bootstrap', 'preflight')},
    'esphomer':       {'title': 'ESPHOMER DEVICE ACTION TO RUN',
                       'body': ('content', 'device YAML (write_config)'),
                       'params': ('action', 'config_path', 'name', 'platform',
                                  'board', 'led_pin', 'wifi_ssid', 'port',
                                  'monitor_seconds', 'esphome_executable',
                                  'auto_bootstrap', 'preflight')},
    'arduiner':       {'title': 'ARDUINER FIRMWARE ACTION TO RUN',
                       'body': ('content', 'source content (write_source)'),
                       'params': ('action', 'fqbn', 'sketch_path', 'port', 'baud',
                                  'rel_path', 'core_spec', 'lib_spec', 'boards_query',
                                  'additional_urls', 'auto_core_install',
                                  'arduino_cli_executable', 'auto_bootstrap',
                                  'preflight', 'monitor_seconds')},

    # --- browser automation ---------------------------------------------
    'playwrighter':   {'title': 'PLAYWRIGHTER BROWSER SCRIPT TO RUN',
                       'body': ('steps_json', 'steps json (overrides yaml steps)'),
                       'params': ('start_url', 'browser', 'headless', 'timeout_ms',
                                  'nav_wait_until', 'viewport_width', 'viewport_height',
                                  'hold_open_seconds', 'hold_open_ms',
                                  'storage_state_in', 'storage_state_out',
                                  'output_file')},

    # --- ue editor ------------------------------------------------------
    'unrealer':       {'title': 'UNREALER COMMAND TO SEND TO UE5 EDITOR',
                       'body': ('params.code', 'python code (execute_python)'),
                       'params': ('host', 'port', 'command',
                                  'params.name', 'params.actor_name',
                                  'params.blueprint_name', 'params.console_command',
                                  'params.class_name', 'params.path',
                                  'params.source_file', 'params.destination_path',
                                  'connect_timeout', 'read_timeout')},

    # --- 3d / blender ---------------------------------------------------
    'blenderer':      {'title': 'BLENDERER COMMAND TO SEND TO BLENDER',
                       'body': ('params.code', 'python code (execute_code)'),
                       'params': ('host', 'port', 'command', 'strict_json',
                                  'params.object_name', 'params.name',
                                  'params.type', 'params.location',
                                  'params.color', 'params.material',
                                  'params.output_path',
                                  'connect_timeout', 'read_timeout')},

    # --- legacy compatibility buffers -----------------------------------
    'legacybufferkeys': {'title': 'LegacyBufferKeys — legacy Base64 test buffers',
                         'params': ('kyber_variant',)},
    'kyber_cipher':   {'title': 'Kyber-Cipher — legacy buffer compatibility',
                       'params': ('kyber_variant',)},
    'kyber_decipher': {'title': 'Kyber-DeCipher — legacy buffer compatibility',
                       'params': ('kyber_variant',)},

    # --- archives -------------------------------------------------------
    'de_compresser':  {'title': 'DE-COMPRESSER ARCHIVE OPERATION TO PERFORM',
                       'params': ('input', 'output', 'passwordless')},

    # --- surgical file edit ---------------------------------------------
    # Editor REWRITES an existing file in place (editor.py writes file_path with
    # mode 'w'), so the user must see WHICH file and WHAT replacement before the
    # spawn. It is Ask-Execs tier A for the same reason.
    'editor':         {'title': 'EDITOR IN-PLACE FILE EDIT TO PERFORM',
                       'body': ('new_string', 'replacement text'),
                       'params': ('file_path', 'old_string', 'replace_all',
                                  'old_string_b64', 'new_string_b64')},

    # --- offensive / network recon --------------------------------------
    # Nmapper and Discoverer FIRE PACKETS at a target from this machine and write
    # scan artifacts to disk (nmap -oX/-oN; the tool's JSON). Surfacing the TARGET
    # before the spawn is the whole point: it is the last chance to notice an
    # out-of-scope host. AUTHORIZED TARGETS ONLY.
    'nmapper':        {'title': 'NMAPPER SCAN TO RUN (authorized targets only)',
                       'params': ('action', 'target', 'targets_file', 'ports',
                                  'top_ports', 'timing', 'scan_technique',
                                  'nse_scripts', 'custom_args', 'auto_install',
                                  'output_dir')},
    'discoverer':     {'title': 'DISCOVERER RECON TO RUN (authorized targets only)',
                       'params': ('tool', 'target', 'targets_file',
                                  'naabu_scan_type', 'naabu_ports',
                                  'extra_args', 'output_dir')},

    # --- messaging a REAL human -----------------------------------------
    # Instant Messaging Doctor is NON-MUTATING by default, but with
    # retry_send=true it really POSTs to the WhatsApp Cloud API /messages and
    # Telegram sendMessage — i.e. it reaches a real person. Surface retry_send so
    # a diagnose-only run is visibly distinguishable from a resend.
    'instant_messaging_doctor':
                      {'title': 'INSTANT-MESSAGING DOCTOR CHECK TO RUN',
                       'body': ('message', 'message that may be re-sent'),
                       'params': ('mode', 'platform', 'contact_name', 'retry_send')},

    # --- documents ------------------------------------------------------
    # PDFer WRITES a file to a free-form output_dir + filename (that is also
    # why it is on the Ask-Execs tier-A allowlist), so surface WHERE it is
    # about to write and WHAT shape the document will take before the spawn.
    'pdfer':          {'title': 'PDFER DOCUMENT TO WRITE',
                       'body': ('input_text', 'document content to render'),
                       'params': ('mode', 'output_dir', 'filename', 'overwrite',
                                  'title', 'page_size', 'orientation',
                                  'images', 'input_file', 'input_pdfs',
                                  'ollama_polish')},

    # LaTeXer RUNS a real compiler over source that can itself execute commands
    # (\write18 when shell_escape is on), writes .tex + PDF to free-form paths, and
    # `clean` DELETES files — so surface the action, the exact paths and the
    # shell_escape flag BEFORE the spawn.
    'latexer':        {'title': 'LATEXER TYPESETTING TO RUN',
                       'body': ('input_text', 'LaTeX source to typeset'),
                       'params': ('action', 'tex_path', 'project_dir', 'main_file',
                                  'engine', 'template', 'edit_mode', 'find_text',
                                  'output_dir', 'filename', 'overwrite',
                                  'shell_escape', 'use_latexmk')},

    # --- decompilation --------------------------------------------------
    'j_decompiler':   {'title': 'J-DECOMPILER DECOMPILATION TO PERFORM',
                       'params': ('directory', 'recursive')},

    # --- user interaction -----------------------------------------------
    # Asker pops a runtime A/B choice dialog. Surfacing the two legends
    # BEFORE the dialog appears lets the user see the question Tlamatini is
    # about to ask (and confirm the wording matches the intent).
    'asker':          {'title': 'ASKER USER CHOICE TO PROMPT',
                       'params': ('legend_path_a', 'legend_path_b')},

    # --- network measurement ---------------------------------------------
    # NetSpeed-Calculator mutates nothing, but it is NOT free: a default full
    # run pulls and pushes roughly 100-200 MB of real, possibly METERED
    # bandwidth. That cost is exactly what is worth showing before the spawn,
    # so it gets a preview rather than a place in the observational set.
    'tlamatini_controller': {'title': 'TLAMATINI-CONTROLLER STEPS TO DO ON THIS PAGE',
                             'params': ('action', 'name', 'value', 'stop_on_error'),
                             'body': ('steps', 'steps')},
    'tlachihuani_controller': {'title': 'TLACHIHUANI-CONTROLLER STEPS TO DO IN TLACHIHUANI',
                               'params': ('action', 'area', 'name', 'value', 'stop_on_error'),
                               'body': ('steps', 'steps')},
    'netspeed_calculator': {'title': 'NETSPEED-CALCULATOR MEASUREMENT TO RUN',
                            'params': ('action', 'providers', 'test_duration_seconds',
                                       'parallel_streams')},
}

# Wrapped chat-agents deliberately NOT in _PRE_LAUNCH_PREVIEW_BY_TEMPLATE.
# Read-only / observational / trivial -- no destructive intent worth surfacing
# before the spawn. The contract test in tests.py asserts every wrapped
# chat-agent is in exactly one of these two sets.
_PRE_LAUNCH_PREVIEW_OBSERVATIONAL_TEMPLATES = frozenset({
    "kyberverifsign",
    'crawler', 'summarizer', 'prompter', 'file_interpreter', 'file_extractor',
    'image_interpreter', 'shoter', 'monitor_log', 'monitor_netstat',
    'recmailer', 'sleeper', 'pser',
    'camcorder', 'recorder', 'whisperer', 'audioplayer', 'videoplayer', 'talker',
    # FlowCreator only DESIGNS a flow and writes a .flw file (no destructive
    # side effects worth surfacing before the spawn) — a generation agent like
    # prompter/summarizer, so it belongs in the observational set.
    'flowcreator',
    # Audited in the dev tree 2026-07-26: each of these four writes NOTHING but its
    # own log + PID file (the shared boilerplate) — verified line-by-line, not
    # inferred from config keys:
    #   globber / grepper  — enumerate paths / read file contents; never mutate.
    #   mcp_doctor         — STATIC triage of the External-MCP catalog; it does NOT
    #                        connect (its only Popen is the boilerplate start_agent
    #                        that launches target_agents), unlike the live
    #                        external_mcp_doctor tool.
    #   video_analyzer     — reads a recorded video + asks Ollama for a verdict.
    'globber', 'grepper', 'mcp_doctor', 'video_analyzer',
})


def _looks_like_secret_key(dotted_path):
    """Substring-match the leaf segment of a dotted key against the secret
    pattern list. Defense-in-depth alongside agent_contracts.secret_paths."""
    if not dotted_path:
        return False
    leaf = dotted_path.rsplit('.', 1)[-1].lower()
    return any(pat in leaf for pat in _PRE_LAUNCH_PREVIEW_SECRET_LEAF_PATTERNS)


def _lookup_dotted_config_value(runtime_config, dotted_path):
    """Walk ``dotted_path`` (e.g. ``'smtp.host'``) through ``runtime_config``.

    Returns the resolved value or the sentinel string ``'<MISSING>'`` if any
    segment is absent. ``'<MISSING>'`` is logged literally so the user sees the
    field was checked but not configured (vs. printed empty)."""
    cursor = runtime_config
    for seg in dotted_path.split('.'):
        if not isinstance(cursor, dict) or seg not in cursor:
            return '<MISSING>'
        cursor = cursor[seg]
    return cursor


def _format_preview_value(value, dotted_path):
    """Render a config value for the preview block.

    - Secret-looking keys -> ``<REDACTED N chars>`` so the user knows the
      value is set without ever exposing it.
    - None / empty string -> ``(unset)``.
    - dict / list / tuple -> compact JSON for one-line readability.
    - everything else -> ``repr()``-free ``str()``.
    """
    if _looks_like_secret_key(dotted_path):
        try:
            length = len(value) if value is not None else 0
        except TypeError:
            length = 0
        if not value:
            return '(unset)'
        return f'<REDACTED {length} chars>'
    if value is None or value == '':
        return '(unset)'
    if value == '<MISSING>':
        return '(missing from config)'
    if isinstance(value, (dict, list, tuple)):
        try:
            return json.dumps(value, default=str, separators=(', ', ': '))
        except (TypeError, ValueError):
            return str(value)
    return str(value)


def _render_pre_launch_script_preview(spec, runtime_config, runtime_dir, log_path):
    """Return the atomic multi-line log body for a state-changing chat-agent
    launch. Returns ``None`` for agents not in the preview registry so the
    launcher's call site can ``if body: logger.info(body)`` without branching
    on template_dir."""
    if not spec or not isinstance(runtime_config, dict):
        return None
    entry = _PRE_LAUNCH_PREVIEW_BY_TEMPLATE.get(getattr(spec, 'template_dir', ''))
    if entry is None:
        return None
    title = entry.get('title', f'{spec.display_name} ACTION TO RUN'.upper())
    body_spec = entry.get('body')
    param_paths = entry.get('params', ()) or ()

    out = [
        "=" * 80,
        f"[tools._launch_wrapped_chat_agent] ===== {title} =====",
        f"[tools._launch_wrapped_chat_agent] agent          : {spec.display_name}",
        f"[tools._launch_wrapped_chat_agent] runtime_dir    : {runtime_dir}",
        f"[tools._launch_wrapped_chat_agent] log_path       : {log_path}",
    ]

    # Surface non_blocking / execute_forked_window only when the agent's
    # config actually carries them (avoids noise for agents that don't).
    if 'non_blocking' in runtime_config:
        out.append(f"[tools._launch_wrapped_chat_agent] non_blocking   : "
                   f"{bool(runtime_config.get('non_blocking', False))}")
    if 'execute_forked_window' in runtime_config:
        out.append(f"[tools._launch_wrapped_chat_agent] forked_window  : "
                   f"{bool(runtime_config.get('execute_forked_window', False))}")

    # Key parameters as `key : value` lines (key-redacted; long values inlined).
    for path in param_paths:
        value = _lookup_dotted_config_value(runtime_config, path)
        out.append(
            f"[tools._launch_wrapped_chat_agent] param {path:<24} : "
            f"{_format_preview_value(value, path)}"
        )

    # Optional long body, with --- begin/end --- markers + size/truncation.
    if body_spec:
        body_field, body_label = body_spec
        raw = _lookup_dotted_config_value(runtime_config, body_field)
        if raw == '<MISSING>':
            body_text = ''
        else:
            body_text = raw if isinstance(raw, str) else str(raw)
        line_count = body_text.count('\n') + 1 if body_text else 0
        char_count = len(body_text)
        truncated = False
        if char_count > _PRE_LAUNCH_PREVIEW_MAX_CHARS:
            body_text = (
                body_text[:_PRE_LAUNCH_PREVIEW_MAX_CHARS]
                + f"\n... (truncated; {char_count - _PRE_LAUNCH_PREVIEW_MAX_CHARS} chars omitted)"
            )
            truncated = True
        # Body fields whose KEY name looks secret never have their content
        # printed -- only a size summary.
        if _looks_like_secret_key(body_field):
            out.append(
                f"[tools._launch_wrapped_chat_agent] body {body_field:<25} : "
                f"<REDACTED {char_count} chars>"
            )
        else:
            out.append(
                f"[tools._launch_wrapped_chat_agent] body size      : "
                f"{line_count} line(s), {char_count} char(s)"
                + ("  [TRUNCATED]" if truncated else "")
            )
            out.append(f"[tools._launch_wrapped_chat_agent] --- begin {body_label} ---")
            out.append(body_text if body_text else "(empty)")
            out.append(f"[tools._launch_wrapped_chat_agent] --- end {body_label} ---")

    out.append("=" * 80)
    return "\n".join(out)


def _launch_wrapped_chat_agent(spec, request, *, auto_diagnose=True, config_overrides=None):
    """Launch one wrapped chat agent in an isolated runtime copy.

    ``config_overrides`` is the TYPED door (Terminater): a dict of config keys -> values that
    replaces the sentence parser entirely, so nothing is torn out of prose and a key the agent
    does not have is refused instead of ignored.  ``request`` is then only the readable record.
    """
    logger.info("=" * 80)
    logger.info("[tools._launch_wrapped_chat_agent] ===== LAUNCH START =====")
    logger.info("[tools._launch_wrapped_chat_agent] spec.key = %s, spec.template_dir = %s, spec.display_name = %s",
                spec.key, spec.template_dir, spec.display_name)
    logger.info("[tools._launch_wrapped_chat_agent] request = %.300s", str(request))
    logger.info("[tools._launch_wrapped_chat_agent] sys.frozen = %s", getattr(sys, 'frozen', False))
    if getattr(sys, 'frozen', False):
        logger.info("[tools._launch_wrapped_chat_agent] sys.executable = %s", sys.executable)
    else:
        logger.info("[tools._launch_wrapped_chat_agent] __file__ = %s", __file__)

    if not request or not str(request).strip():
        logger.warning("[tools._launch_wrapped_chat_agent] No request provided, aborting")
        return _tool_output({
            "status": "error",
            "retryable": False,
            "message": f"No request was provided to {spec.display_name}.",
        })

    template_agent = _find_template_agent_by_dir_name(spec.template_dir)
    if template_agent is None:
        logger.error("[tools._launch_wrapped_chat_agent] Template agent NOT FOUND for dir_name = %s", spec.template_dir)
        return _tool_output({
            "status": "error",
            "retryable": False,
            "message": (
                f"Template agent directory '{spec.template_dir}' was not found. "
                "The wrapped chat agent could not be launched."
            ),
        })

    logger.info("[tools._launch_wrapped_chat_agent] template_agent found: agent_dir = %s", template_agent['agent_dir'])

    try:
        run_id, runtime_dir, log_path = create_isolated_runtime_copy(
            template_agent['agent_dir'],
            spec.template_dir,
        )
        logger.info("[tools._launch_wrapped_chat_agent] Isolated copy created:")
        logger.info("[tools._launch_wrapped_chat_agent]   run_id      = %s", run_id)
        logger.info("[tools._launch_wrapped_chat_agent]   runtime_dir = %s", runtime_dir)
        logger.info("[tools._launch_wrapped_chat_agent]   log_path    = %s", log_path)
    except Exception as exc:
        logger.error("[tools._launch_wrapped_chat_agent] FAILED to create isolated runtime copy: %s", exc, exc_info=True)
        return _tool_output({
            "status": "error",
            "retryable": True,
            "message": f"Failed to create the isolated runtime copy for {spec.display_name}: {exc}",
        })

    runtime_config_path = os.path.join(runtime_dir, "config.yaml")
    logger.info("[tools._launch_wrapped_chat_agent] runtime_config_path = %s, exists? %s", runtime_config_path, os.path.isfile(runtime_config_path))
    try:
        with open(runtime_config_path, "r", encoding="utf-8") as file_handle:
            runtime_config = yaml.safe_load(file_handle) or {}
        logger.info("[tools._launch_wrapped_chat_agent] config.yaml loaded OK, keys: %s", list(runtime_config.keys()) if isinstance(runtime_config, dict) else type(runtime_config).__name__)
    except Exception as exc:
        logger.error("[tools._launch_wrapped_chat_agent] FAILED to load config.yaml: %s", exc)
        return _tool_output({
            "status": "error",
            "retryable": False,
            "message": f"Failed to load runtime config.yaml for {spec.display_name}: {exc}",
            "runtime_dir": runtime_dir,
        })

    if not isinstance(runtime_config, dict):
        logger.error("[tools._launch_wrapped_chat_agent] config.yaml is not a dict, type = %s", type(runtime_config).__name__)
        return _tool_output({
            "status": "error",
            "retryable": False,
            "message": "The runtime config.yaml is not a YAML mapping.",
            "runtime_dir": runtime_dir,
        })

    # Seed Tlamatini-global defaults (e.g. Kalier's configured Kali server URL)
    # BEFORE applying the LLM's assignments, so an explicit per-call value wins.
    runtime_config = _seed_global_agent_defaults(spec.template_dir, runtime_config)
    assignment_request = (
        _pqc_assignment_request(spec.template_dir, str(request)) if config_overrides is None else ""
    )

    settings_after_script, request_as_written = {}, str(request)
    if config_overrides is None:
        request, settings_after_script = _split_settings_tail(str(request), runtime_config)
        if settings_after_script:
            assignment_request, _ = _split_settings_tail(assignment_request, runtime_config)

    if spec.template_dir == "torrenter":
        from .agents.torrenter.contract import validated
        from .context_governor import current_user
        from .torrenter_bridge import profile_for
        try:
            profile_for(current_user())
            if not isinstance(config_overrides, dict) or set(config_overrides) != {"action", "arguments"}:
                raise ValueError("Use the typed Torrenter tool.")
            fields = validated(config_overrides["action"], config_overrides["arguments"])
        except ValueError as exc:
            return _tool_output({"status":"refused", "error_kind":"request", "message":str(exc)})
        runtime_config.update(action=config_overrides["action"], arguments=fields, source_agents=[], target_agents=[])
        assignment_error, assignment_notes = None, []
    elif config_overrides is not None:
        runtime_config, assignment_error, assignment_notes = _apply_typed_overrides_to_config(
            runtime_config,
            config_overrides,
        )
    elif spec.template_dir == "executer":
        runtime_config, assignment_error, assignment_notes = _apply_executer_request(runtime_config, str(request))
    else:
        runtime_config, assignment_error, assignment_notes = _apply_requested_assignments_to_config(
            runtime_config,
            assignment_request,
            aliases=_timeout_alias(runtime_config),
        )
    if assignment_error:
        logger.error("[tools._launch_wrapped_chat_agent] Config assignment error: %s", assignment_error)
        return _tool_output({
            "status": "error",
            "retryable": False,
            "message": assignment_error,
            "error_kind": "request",
            "runtime_dir": runtime_dir,
        })
    runtime_config.update(settings_after_script)
    logger.info("[tools._launch_wrapped_chat_agent] Config assignments applied OK, notes: %s", assignment_notes)
    prose_notes = (
        [] if config_overrides is not None
        else _apply_prose_fallbacks(spec, runtime_config, str(request), assignment_notes)
    )
    if prose_notes:
        assignment_notes = list(assignment_notes or []) + prose_notes
        logger.info("[tools._launch_wrapped_chat_agent] Prose fallbacks applied: %s", prose_notes)

    if spec.template_dir == "tlamatini_controller":
        # Which page she may touch is decided HERE, from the signed-in caller and the tab the
        # request came from - never by the model, and never "the last page somebody used".
        from . import controller_hub
        from .context_governor import current_user
        from .interactor.context import current as interactor_request
        runtime_config["target_user"] = ""
        runtime_config["ticket"] = controller_hub.issue_ticket(
            current_user(), getattr(interactor_request.get(), "client_id", ""))

    if spec.template_dir == "terminater":
        # A chat action belongs to its authenticated caller even when another
        # browser was used more recently or a model supplied a different user.
        from .context_governor import current_user
        terminal_owner = current_user()
        if terminal_owner is not None:
            runtime_config["user"] = str(terminal_owner)
            if config_overrides is not None:
                from .interaction_settings import chat_preferences
                runtime_config = chat_preferences(runtime_config, config_overrides, terminal_owner)

    # File-Creator must write the model's content BYTE-FOR-BYTE (Angela
    # 2026-06-12). The generic value coercion that every wrapped agent shares
    # (_unquote_preserving_backslashes) collapses ``\\`` -> ``\`` and doubled
    # quotes for shell/SQL payloads — which CORRUPTS verbatim source files
    # (Java ``Pattern.compile("\\.")`` -> ``"\."`` = "illegal escape character",
    # the exact failure in the Eclipse build log). Two byte-exact channels:
    #   1) content_b64 — a fully parser-immune base64 channel (the agent
    #      decodes it to raw bytes); base64's alphabet has no quotes/backslashes
    #      so it survives ANY transport mangling. Leave `content` untouched.
    #   2) plain `content` — re-extract it from the RAW request with NO escape
    #      decoding so backslash/quote runs in source code land verbatim.
    # `file_path` keeps the normal coercion (a Windows path DOES want
    # ``C:\\Temp`` -> ``C:\Temp``); only `content` is forced verbatim.
    # GENERALIZED 2026-08-11 (Angela's OpenMP LaTeX failure). This immunity used
    # to be hardcoded to ``file_creator``/``content``, so LaTeXer — whose entire
    # payload is backslash commands, and whose every table row ends in ``\\`` —
    # received a mangled document and could never produce a PDF. Each spec now
    # DECLARES its literal fields in ``verbatim_fields``; add a field there when
    # an agent takes literal source text rather than a shell/SQL payload.
    for verbatim_field in (() if config_overrides is not None else (getattr(spec, "verbatim_fields", ()) or ())):
        try:
            b64_value = runtime_config.get("%s_b64" % verbatim_field)
            if isinstance(b64_value, str) and b64_value.strip() != "":
                continue  # the parser-immune channel already carries the bytes
            verbatim_value = _extract_verbatim_assignment(assignment_request, verbatim_field)
            if verbatim_value is None:
                continue
            verbatim_value, recovered = _recover_swallowed_assignments(
                verbatim_value, runtime_config
            )
            if verbatim_value != runtime_config.get(verbatim_field):
                runtime_config[verbatim_field] = verbatim_value
                logger.info(
                    "[tools._launch_wrapped_chat_agent] %s.%s re-extracted VERBATIM "
                    "(%d chars, no escape decoding)",
                    spec.template_dir, verbatim_field, len(verbatim_value),
                )
            if recovered:
                logger.info(
                    "[tools._launch_wrapped_chat_agent] %s.%s recovered swallowed "
                    "assignments: %s",
                    spec.template_dir, verbatim_field, ", ".join(recovered),
                )
        except Exception as exc:  # never let the verbatim path break a launch
            logger.warning(
                "[tools._launch_wrapped_chat_agent] %s verbatim re-extract failed: %s",
                verbatim_field, exc,
            )

    # Pre-flight syntax check for Pythonxer scripts. The agent itself invokes
    # Ruff via ``python -m ruff`` (works in both source and frozen modes
    # because ``requirements.txt`` ships ``ruff`` and the build installs it
    # into PYTHON_HOME), but Ruff only flags style/lint issues and a hard
    # SyntaxError will still propagate as a non-zero exit. Catching syntax
    # errors *before* we spawn the subprocess lets the LLM see a clean,
    # actionable error ("line 1: unterminated string literal") without
    # leaving a failed run directory behind and without burning a Multi-Turn
    # iteration on a guaranteed failure.
    if spec.template_dir == "pythonxer":
        script_value = runtime_config.get("script") if isinstance(runtime_config, dict) else None
        if isinstance(script_value, str) and script_value.strip():
            try:
                ast.parse(script_value)
            except SyntaxError as syn:
                # AUTO-REPAIR: the model frequently flattens a multi-line script
                # into ONE physical line using literal escape sequences (a
                # backslash followed by 'n' or 't') instead of real newlines, so
                # ast.parse fails with "unexpected character after line
                # continuation character". When the script is a single physical
                # line yet carries those literal escapes, decode them and
                # re-parse; if the repaired script is valid, USE IT instead of
                # bouncing the call back to the LLM (which otherwise retries
                # several times then falls back to file_creator+executer -- a
                # needless storm of executions for a trivial task).
                _nl = chr(10)
                _tab = chr(9)
                _bs = chr(92)
                repaired = None
                has_real_newline = _nl in script_value
                has_escaped = (_bs + "n") in script_value or (_bs + "t") in script_value
                if (not has_real_newline) and has_escaped:
                    candidate = (
                        script_value
                        .replace(_bs + "r" + _bs + "n", _nl)
                        .replace(_bs + "n", _nl)
                        .replace(_bs + "t", _tab)
                        .replace(_bs + "r", _nl)
                    )
                    if candidate != script_value:
                        try:
                            ast.parse(candidate)
                            repaired = candidate
                        except SyntaxError:
                            repaired = None
                if repaired is not None:
                    runtime_config["script"] = repaired
                    script_value = repaired
                    logger.info(
                        "[tools._launch_wrapped_chat_agent] Pythonxer script AUTO-REPAIRED: "
                        "literal escape sequences decoded to real newlines (now %d lines); "
                        "running instead of bouncing to the LLM.",
                        len(repaired.splitlines()),
                    )
                else:
                    detail = f"line {syn.lineno}: {syn.msg}" if syn.lineno else syn.msg
                    first_line = script_value.splitlines()[0] if script_value else ""
                    logger.warning(
                        "[tools._launch_wrapped_chat_agent] Pythonxer pre-flight SyntaxError: %s (first line: %r)",
                        detail, first_line,
                    )
                    return _tool_output({
                        "status": "error",
                        "retryable": True,
                        "message": (
                            f"Pythonxer script has a Python SyntaxError at {detail}. "
                            "The script was not executed. If you intended to write files, "
                            "prefer chat_agent_file_creator (one call per file) over embedding "
                            "large multi-line content in a Python string literal. "
                            "If you must use Pythonxer, send the script as a plain block without "
                            "wrapping it in outer quotes."
                        ),
                        "runtime_dir": runtime_dir,
                        "syntax_error": detail,
                        "first_line": first_line,
                    })

    try:
        with open(runtime_config_path, "w", encoding="utf-8") as file_handle:
            yaml.safe_dump(
                runtime_config,
                file_handle,
                allow_unicode=True,
                default_flow_style=False,
                sort_keys=False,
            )
        logger.info("[tools._launch_wrapped_chat_agent] config.yaml written back to: %s", runtime_config_path)
    except Exception as exc:
        logger.error("[tools._launch_wrapped_chat_agent] FAILED to write config.yaml: %s", exc)
        return _tool_output({
            "status": "error",
            "retryable": False,
            "message": f"Failed to write runtime config.yaml for {spec.display_name}: {exc}",
            "runtime_dir": runtime_dir,
        })

    runtime_script_path = resolve_runtime_script_path(runtime_dir, spec.template_dir)
    logger.info("[tools._launch_wrapped_chat_agent] runtime_script_path = %s", runtime_script_path)
    if not runtime_script_path:
        logger.error("[tools._launch_wrapped_chat_agent] Could not resolve startup script for %s in %s", spec.display_name, runtime_dir)
        return _tool_output({
            "status": "error",
            "retryable": False,
            "message": f"Could not resolve the runtime startup script for {spec.display_name}.",
            "runtime_dir": runtime_dir,
        })

    missing_required = _non_flow_missing_required_paths(runtime_config, runtime_config_path, runtime_script_path)
    if missing_required:
        logger.error("[tools._launch_wrapped_chat_agent] Missing required params: %s",
                     [_format_config_path(item['path']) for item in missing_required])
        return _tool_output({
            "status": "error",
            "retryable": False,
            "message": (
                f"{spec.display_name} is still missing mandatory non-flow parameters: "
                + ", ".join(_format_config_path(item['path']) for item in missing_required)
            ),
            "error_kind": "request",
            "runtime_dir": runtime_dir,
            "log_path": log_path,
        })

    logger.info("[tools._launch_wrapped_chat_agent] All checks passed, registering run in DB...")
    run = register_chat_agent_run(
        run_id=run_id,
        tool_description=spec.tool_description,
        template_dir=spec.template_dir,
        runtime_dir=runtime_dir,
        log_path=log_path,
        request_text=request_as_written,
    )

    # Surface the Executer command / Pythonxer code to the central log file
    # BEFORE the subprocess starts, so the user can see in tlamatini.log
    # exactly what's about to run. No-op for any other wrapped chat-agent.
    preview = _render_pre_launch_script_preview(spec, runtime_config, runtime_dir, log_path)
    if preview:
        logger.info("%s", preview)

    logger.info("[tools._launch_wrapped_chat_agent] Starting subprocess...")
    try:
        start_chat_agent_subprocess(run, runtime_script_path)
        logger.info("[tools._launch_wrapped_chat_agent] Subprocess started OK, PID = %s", run.pid)
    except Exception as exc:
        logger.error("[tools._launch_wrapped_chat_agent] FAILED to start subprocess: %s", exc, exc_info=True)
        run.status = "failed"
        run.finishedAt = timezone.now()
        run.save(update_fields=["status", "finishedAt"])
        return _tool_output({
            "status": "error",
            "retryable": True,
            "message": f"Failed to start {spec.display_name}: {exc}",
            "run_id": run.runId,
            "runtime_dir": runtime_dir,
            "log_path": log_path,
        })

    # Per-turn cost cut (2026-06-24): for short (non-long_running) wrapped agents,
    # block until the agent COMPLETES (capped at 90s) instead of returning
    # "running" after a brief window. wait_briefly_for_initial_state already
    # returns the instant the run reaches a final state, so a 45s agent returns
    # at ~45s — but the LLM now gets the FULL result in ONE tool call instead of
    # launch -> poll -> re-launch cycles, which were costing minutes per
    # multi-step task (the LLM calls themselves are only ~1-3s). long_running
    # agents keep the short window so they still return promptly as "running".
    _initial_wait_seconds = (
        spec.poll_window_seconds if spec.long_running
        else max(spec.poll_window_seconds, 90)
    )
    _wait_ended = ""

    def _stop_the_initial_wait() -> bool:
        nonlocal _wait_ended
        _wait_ended = _run_wait_blocker(run, spec)
        _notes.tick(run)
        return bool(_wait_ended)

    _notes = _RunWaitNotes(spec)
    run = wait_briefly_for_initial_state(
        run, seconds=_initial_wait_seconds, should_stop=_stop_the_initial_wait)
    _notes.clear()
    payload = serialize_chat_agent_run(run, include_log_excerpt=True)
    payload["tool"] = spec.tool_name
    payload["display_name"] = spec.display_name
    payload["assignment_notes"] = assignment_notes
    payload["long_running"] = spec.long_running
    # Surface INI_SECTION_<TYPE><<< KV header fields (e.g. shoter's
    # ``output_path``) as top-level keys on the wrapped tool result, so the
    # LLM does not have to parse the log_excerpt to discover the agent's
    # primary output. Existing keys are NOT overwritten — this is purely
    # additive. Safe for canvas behaviour because the agent itself emits
    # the same block to its own log unchanged. (_judge_run_payload does it.)

    # ── DETERMINISTIC VERDICT (agent_verdict.py) ──
    # The child's exit code is ONE BIT and it is routinely wrong about what
    # actually happened: a linter that CORRECTLY finds a bug exits non-zero.
    # The agent's own INI_SECTION self-report is a typed record, so it WINS.
    # This parses that self-report into an AST and runs an ordered rule table
    # over it, stamping `verdict` / `verdict_rule` / `verdict_reason` and --
    # only for a proven-completed diagnostic -- repairing the `status` that
    # the exit code had wrongly set to "failed". `process_status` keeps the
    # process view, so NOTHING is lost. See agent_verdict.py for the contract.
    if _wait_ended and run.status in RUNNING_STATUSES:
        payload["wait_ended"] = _wait_ended
    _judge_run_payload(payload, spec)

    logger.info("[tools._launch_wrapped_chat_agent] ===== LAUNCH RESULT =====")
    logger.info("[tools._launch_wrapped_chat_agent]   run_id      = %s", run.runId)
    logger.info("[tools._launch_wrapped_chat_agent]   status      = %s", run.status)
    logger.info("[tools._launch_wrapped_chat_agent]   verdict     = %s (%s: %s)",
                payload.get("verdict"), payload.get("verdict_rule"),
                payload.get("verdict_reason"))
    logger.info("[tools._launch_wrapped_chat_agent]   PID         = %s", run.pid)
    logger.info("[tools._launch_wrapped_chat_agent]   runtime_dir = %s", runtime_dir)
    logger.info("[tools._launch_wrapped_chat_agent]   log_path    = %s", log_path)
    logger.info("[tools._launch_wrapped_chat_agent]   runtime_dir exists? %s", os.path.isdir(runtime_dir))
    logger.info("[tools._launch_wrapped_chat_agent]   log_path exists?    %s", os.path.isfile(log_path))

    # List final runtime directory contents
    if os.path.isdir(runtime_dir):
        try:
            final_contents = os.listdir(runtime_dir)
            logger.info("[tools._launch_wrapped_chat_agent]   runtime_dir contents: %s", final_contents)
        except Exception:
            pass

    if spec.template_dir == "torrenter" and run.status in {"completed", "failed"}:
        payload.setdefault("message", "Jobs accepted the operation. Read its receipt and job state."
                           if payload.get("action_status") == "accepted" else "Torrenter returned the observed Jobs result.")
        payload["retryable"] = False
    elif run.status == "running":
        payload["message"] = (
            f"{spec.display_name} started in an isolated runtime copy. "
            + _unfinished_run_message(run, spec, _wait_ended)
        )
    elif run.status == "completed" and payload.get("verdict") == "failed":
        payload["message"] = _work_not_done_message(payload, spec)
    elif run.status == "completed":
        payload["message"] = f"{spec.display_name} completed in the isolated runtime copy."
    elif run.status == "failed" and spec.template_dir in {"mouser", "keyboarder"}:
        # A failed input run may already have clicked or typed a prefix. Replaying
        # it as if it were a failed script can duplicate a non-idempotent action.
        payload["message"] = (
            f"{spec.display_name} stopped (exit_code={run.exitCode}). "
            "Read action_status, input counters and log_excerpt. Input may have been partially "
            "delivered. Observe the target window and its current state before constructing a "
            "new action; do not automatically replay this input sequence."
        )
        payload["retryable"] = False
        payload["needs_observation"] = True
    elif run.status == "failed" and spec.template_dir in {"image_interpreter", "video_analyzer"}:
        payload["message"] = (
            f"{spec.display_name} reported a fatal analysis error for this attempt. "
            "The accumulated error dialog contains the failure. Continue Tlamatini's "
            "existing retry and recovery tactics with the configured models. "
            "Do not substitute models, omit a failed observer, or treat partial/raw output as success. "
            "Read log_excerpt for the cause; preserve the configured model identities."
        )
        payload["retryable"] = True
    elif run.status == "failed":
        payload["message"] = (
            f"{spec.display_name} FAILED with a non-zero exit (exit_code={run.exitCode}). "
            "Read 'log_excerpt' for the EXACT cause — e.g. a SyntaxError, the "
            "'RUFF FAILED' banner with [Ruff] findings, or a Python traceback. "
            "REWRITE the script to fix exactly what the log reports (rewrite it IN "
            "FULL if it was truncated), then call this SAME tool again with the "
            "corrected script. Repeat fix -> re-run -> re-check until it passes "
            "(syntax OK + Ruff clean + exit 0). Never re-send the identical failing "
            "input, and do NOT report failure to the user until a corrected retry "
            "has actually been attempted."
        )
        payload["retryable"] = True
        _maybe_launch_instant_messaging_doctor(payload, spec, runtime_config, auto_diagnose=auto_diagnose)
    else:
        payload["message"] = f"{spec.display_name} ended with status '{run.status}'."

    logger.info("[tools._launch_wrapped_chat_agent] ===== LAUNCH END =====")
    logger.info("=" * 80)
    return _tool_output(payload)


_WRAPPED_CHAT_AGENT_TOOLS = {}


def _is_visual_start_failure(payload):
    """True when an image/video analysis could not start and the fatal dialog must say so.

    A request the model worded wrongly (a setting the agent does not have, or a
    missing one) is refused before the agent starts: no vision or speech model ran,
    and the model corrects it on its next call. That is not a fatal error. On
    2026-10-12 a ``transcription.engine`` borrowed from Whisperer raised the red
    dialog and its sound, while the very next call transcribed the whole video.
    """
    return payload.get("status") == "error" and payload.get("error_kind") != "request"


def _build_wrapped_chat_agent_tool(spec):
    cached = _WRAPPED_CHAT_AGENT_TOOLS.get(spec.tool_name)
    if cached is not None:
        return cached

    if spec.template_dir == "torrenter":
        from .torrenter_tool import build_tool
        typed = build_tool(spec, _launch_wrapped_chat_agent, _tool_output)
        _WRAPPED_CHAT_AGENT_TOOLS[spec.tool_name] = typed
        return typed

    if spec.template_dir == "tlamatini_controller":
        # The steps arrive as ONE literal text, checked with the agent's own parser before
        # anything runs (tlamatini_controller_tool.py).
        from . import tlamatini_controller_tool
        typed = tlamatini_controller_tool.build_tool(spec, _launch_wrapped_chat_agent, _tool_output)
        _WRAPPED_CHAT_AGENT_TOOLS[spec.tool_name] = typed
        return typed

    if spec.template_dir == "tlachihuani_controller":
        # One literal text too; this tool also asks for permission and seals the ticket.
        from . import tlachihuani_controller_tool
        typed = tlachihuani_controller_tool.build_tool(spec, _launch_wrapped_chat_agent, _tool_output)
        _WRAPPED_CHAT_AGENT_TOOLS[spec.tool_name] = typed
        return typed

    if spec.template_dir == "terminater":
        # Terminater takes one typed argument per setting, never a sentence torn apart by a
        # regex (terminater_tool.py).  If the typed tool cannot be built the sentence tool below
        # still works - the engine refuses what it cannot trust either way.
        try:
            from . import terminater_tool
            typed_tool = terminater_tool.build_tool(spec, _launch_wrapped_chat_agent, _tool_output)
        except Exception as exc:
            logger.warning(
                "[tools._build_wrapped_chat_agent_tool] typed Terminater tool unavailable (%s); "
                "falling back to the sentence tool", exc,
            )
        else:
            _WRAPPED_CHAT_AGENT_TOOLS[spec.tool_name] = typed_tool
            return typed_tool

    def _runner(request: str) -> str:
        result = _launch_wrapped_chat_agent(spec, request)
        if spec.template_dir in {'image_interpreter', 'video_analyzer'}:
            payload = json.loads(result)
            if _is_visual_start_failure(payload):
                from .visual_error_reporting import report_visual_error
                report_visual_error(spec.display_name, payload.get('message', 'Analysis could not start'))
        return result

    _runner.__name__ = spec.tool_name
    description = (
        f"Launch the {spec.display_name} template agent in an isolated subprocess runtime copy. "
        f"Use it when you need to {spec.purpose.lower()} "
        f"Pass the full natural-language intent plus explicit key=value assignments when needed. "
        f"Example: {spec.example_request}. "
        "The template directory is never mutated; the tool returns JSON with run_id, status, runtime_dir, log_path, and log_excerpt."
    )
    wrapped_tool = Tool.from_function(
        func=_runner,
        name=spec.tool_name,
        description=description,
    )
    _WRAPPED_CHAT_AGENT_TOOLS[spec.tool_name] = wrapped_tool
    return wrapped_tool

@tool
def get_current_time() -> str:
    """
    Returns the current date and time in ISO format.
    Use this tool whenever the user asks for the current time, date, or day.
    """
    return datetime.now().isoformat()

@tool
def execute_file(command: str, foreground: bool = False) -> str:
    """
    Execute a Python script with optional arguments — pass the script path (plus any
    arguments) in `command`. Runs in the background by default, or in a visible
    foreground terminal window (set `foreground=True`) when the user explicitly asks for one.

    PREFERRED over chat_agent_keyboarder for running a Python script: pass the script path here —
    NEVER drive Keyboarder to open IDLE / VS Code / a terminal and type/run the script. For creating
    the `.py` file first, use chat_agent_file_creator; for inline Python without a file, use
    chat_agent_pythonxer. Keyboarder and Mouser are reserved for explicit desktop-UI automation
    requests, not for running scripts.

    FILE-WORK ORDER — execute_file RUNS a script; it is the LAST step. Author the .py first with
    chat_agent_file_creator (new file) or change it in place with chat_agent_editor (existing file —
    surgical, never overwrite the whole file for a few lines). To find/read code first use
    chat_agent_globber / chat_agent_grepper / chat_agent_file_extractor, not a shell dir/findstr/type.
    For inline Python with no file, use chat_agent_pythonxer.

    WINDOW vs BACKGROUND — this choice is the USER'S, never yours:
    - Set `foreground=True` ONLY when the user explicitly asks to run it in a
      VISIBLE / FOREGROUND / FORKED / "in a window I can see" terminal. That opens
      a real console window even in Multi-Turn.
    - If the user says NOTHING about a window (just "run"/"execute" the script),
      leave `foreground=False` — the script runs in the BACKGROUND with no window.
    - Never pop a window the user didn't ask for, and never hide one they did.

    CRITICAL: Pass the COMPLETE command exactly as the user specified, including all arguments.

    Examples of what to pass:
    - User says "Run whatever.py located at desktop" → Check the 'Files Context' (if available) to see if 'whatever.py' was found. If yes, pass the full path found.
    - User says "Run the sccript whatever.py located at u:\\path" → Pass the provided path and filename like this: "u:\\path\\whatever.py".
    - User says "Execute the sccript whatever.py located at u:\\path" → Pass the provided path and filename like this: "u:\\path\\whatever.py".
    - User says "Execute manage.py collectstatic" → pass "manage.py collectstatic"
    - User says "Run C:\\Users\\Downloads\\cat_art.py" → pass "C:\\Users\\Downloads\\cat_art.py"
    - User says "Execute ./scripts/test.py --verbose" → pass "./scripts/test.py --verbose"
    - User says "Run python manage.py migrate" → pass "manage.py migrate" (omit python, it's added automatically)
    - If under your process to answer the user you need the execution of a python script that is in certain directory you MUST pass the filename with its complete path.
    
    Input:
    - command: The complete command string including the script path AND any arguments/parameters
               (e.g., "manage.py collectstatic", "C:\\path\\script.py --arg value", "myscript.py")
    - foreground: True only if the user explicitly asked for a visible/foreground/forked
                  window; otherwise False (default) and the script runs in the background.

    Default is background (no window). A window opens only when foreground=True
    (or when Multi-Turn is off, where launches are visible by default).
    """
    try:
        if not command or command.strip() == "":
            return "Error: No command provided. Please specify the Python file and any arguments."
        
        parts = command.strip().split(None, 1)  # Split on first whitespace
        script_path_raw = parts[0]
        arguments = parts[1] if len(parts) > 1 else None
        script_path = _resolve_script_path(script_path_raw)
        if not script_path:
            return f"Error: Script '{script_path_raw}' does not exist. Please provide a valid file path."
        # ── Path guard: validate resolved script path ──
        rejection = validate_tool_path(os.path.abspath(script_path))
        if rejection:
            return rejection
        # ── Parse-gate (fix #2): a .py that does not even compile would crash
        # instantly — and under Multi-Turn it crashes headlessly into DEVNULL,
        # invisibly — yet the launch would still report "success". Catch it here
        # and return the real SyntaxError so the caller fixes the file instead of
        # being told OK. Fails open on unreadable/odd files (never the reason a
        # valid launch is blocked).
        if script_path.lower().endswith(('.py', '.pyw')):
            try:
                with open(script_path, 'r', encoding='utf-8', errors='replace') as _f:
                    _src = _f.read()
                compile(_src, script_path, 'exec')
            except SyntaxError as se:
                loc = f"line {se.lineno}" + (f", col {se.offset}" if se.offset else "")
                detail = f"{type(se).__name__}: {se.msg} ({loc})"
                snippet = (se.text or "").rstrip()
                if snippet:
                    detail += f"\n    {snippet}"
                return (
                    f"Error: '{script_path}' has a syntax error and would crash "
                    f"instead of running, so it was NOT launched. {detail}\n"
                    "The file is most likely truncated or has bad escaping (e.g. a "
                    "literal \\n or \\\" inside the source). Rewrite it IN FULL with "
                    "chat_agent_file_creator / file_creator (do not patch a truncated "
                    "file), then run it again."
                )
            except (ValueError, OSError):
                pass  # NUL byte / unreadable — fail open; let the launch surface it
        # Fix #1: the foreground/background choice is the USER'S. `foreground=True`
        # (the user explicitly asked for a visible window) overrides the Multi-Turn
        # console suppression; otherwise we honor the suppression and run headless.
        # A window therefore opens iff the user asked for one OR suppression is off.
        launch_in_new_terminal(script_path, arguments, force_foreground=foreground)
        window_should_open = foreground or not _suppress_visible_console_launches()
        if window_should_open:
            # Bullet-proof the old false-OK: don't ASSUME the window opened — verify
            # a visible console for this script actually appeared, and report the
            # truth. (verified is True/False/None — see _verify_foreground_window.)
            script_name = os.path.basename(script_path)
            verified = _verify_foreground_window(script_path)
            if verified is True:
                return (
                    f"Launched '{command}' in a foreground terminal window and CONFIRMED a "
                    f"visible window for '{script_name}' is now open on the user's desktop. "
                    "(Confirms the window opened, not that the script ran to completion.)"
                )
            if verified is False:
                return (
                    f"Attempted to launch '{command}' in a foreground terminal window, but a "
                    f"visible window for '{script_name}' did NOT appear within the verification "
                    "window — it most likely failed to open. DO NOT report this as success. "
                    "Likely causes: the script crashed on startup, there is no interactive "
                    "desktop session, or the path is wrong. Investigate before continuing."
                )
            # verified is None -> could not check (non-Windows / enumeration error).
            return (
                f"Launched '{command}' in a foreground terminal window — check that window for "
                "its output. (Confirms the launch was issued; the window could not be "
                "auto-verified on this host.)"
            )
        return (
            f"Launched '{command}' in the background (no window, since no foreground/"
            "forked window was requested). Its console output is not captured here. "
            "(This confirms it was launched, not that the script ran to completion.)"
        )
    except Exception as e:
        return f"Error executing command '{command}': {e}"


# Hard ceiling for a single execute_command run. Long enough for real builds /
# installs (cmake, pip, choco, git clone) but short enough that an interactive or
# hung command can never wedge the Multi-Turn worker thread forever. A command that
# is still working is never stopped by it (``_WorkWatch``).
_EXECUTE_COMMAND_TIMEOUT_SECONDS = 600

# These work on another computer or in a container, so this side may be silent for hours.
_WORKS_ELSEWHERE = re.compile(
    r'(?:^|[\s&|;("\'\\/])(?:ssh|scp|sftp|plink|pscp|docker|podman|kubectl|wsl|psql|mysql|sqlcmd|mongosh)'
    r'(?:\.exe)?(?=[\s"\']|$)', re.IGNORECASE)


def _shared_limit(own, entry, fallback):
    """A general limit of config.json; a direct command has no limit of its own."""
    return float(get_int_config_value(entry, int(fallback), minimum=0) or fallback)


# The same classes and functions that every agent uses, kept identical to theirs (test_shared_time_limits).
class _OwnLimit(float):
    """A limit somebody set for this agent or this run. It is kept exactly."""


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


def _run_command_bounded(command, *, shell, timeout=_EXECUTE_COMMAND_TIMEOUT_SECONDS, cwd=None):
    """Run a command with stdin starved to DEVNULL; a hung one is stopped with its
    WHOLE process tree.

    ``timeout`` stops only a command without any sign of work: one that still writes,
    computes or moves data goes on for as long as it needs, also for hours. The user's
    Cancel stops it at once, and the chat says every 30 seconds that it is still working.

    Two failure modes this guards against, both of which previously froze the
    executor indefinitely (no ``timeout`` + inherited stdin on a bare
    ``subprocess.run(..., shell=True)``):

    1. Interactive commands that block waiting for console/stdin input
       (``copy con file``, ``pause``, ``set /p``, a tool prompting Y/N, ...).
       Starving stdin with DEVNULL makes those get immediate EOF instead of hanging.
    2. A command whose grandchild leaks the stdout/stderr pipe write-handle, so a
       naive ``subprocess.run(timeout=...)`` would kill only the direct child and
       still deadlock at EOF. We kill the entire tree via ``_stop_tree`` so every
       handle holder dies before the final drain, also a program that was started by
       a helper that has already closed.

    A command that ended by itself but left a program open (``start app.exe``) opened
    it on purpose, so that program stays open.

    Returns ``(returncode, stdout, stderr, timed_out)``; ``timed_out`` is ``'cancelled'``
    when the user cancelled it and ``'left_open'`` when it ended but a program that it
    opened keeps its output.
    """
    line = command if isinstance(command, str) else ' '.join(map(str, command))
    quiet = None
    if _WORKS_ELSEWHERE.search(line):
        quiet = _shared_limit(None, 'command_timeout_seconds', 86400)
    proc = _start_program(
        command,
        shell=shell,
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        # Decode child output as UTF-8 with replacement, NOT the Windows default
        # cp1252. A command that emits a non-cp1252 byte (UTF-8 output, a binary-ish
        # dump, a crawler payload) otherwise crashes the stdlib _readerthread with
        # UnicodeDecodeError and ALL captured output is lost. Seen live at ~7.8 MB
        # under the multi-user test. (2026-07-12 log audit)
        encoding="utf-8",
        errors="replace",
    )
    watch = _WorkWatch(proc, timeout, quiet)
    notes = _CommandWaitNotes(watch)
    try:
        while True:
            try:
                out, err = proc.communicate(timeout=min(0.5, watch.wait_seconds()))
                return proc.returncode, out, err, False
            except subprocess.TimeoutExpired:
                if _googler_search_cancelled():
                    stopped = 'cancelled'
                    break
                if proc.poll() is not None and notes.waited() >= timeout:
                    # The command has ended and only a program it opened is left. It stays open.
                    stopped = 'left_open'
                    break
                if watch.over():
                    stopped = True
                    break
                notes.tick()
    finally:
        notes.clear()
    # Kill cmd.exe AND every descendant so leaked pipe handles are released and
    # the drain below can actually reach EOF.
    if proc.poll() is None:
        _stop_tree(proc)
    try:
        out, err = proc.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        out, err = "", ""
    return (proc.returncode if proc.returncode is not None else -1), out, err, stopped


@tool
def execute_command(command: str) -> str:
    """
    Execute a shell/system command. Use this for ANY command-line operation: installing packages,
    building software, running scripts, checking system state, git, pip, npm, choco, winget, cmake, etc.

    PREFERRED over chat_agent_keyboarder for running anything from the command line: pass the full
    command here directly — NEVER drive Keyboarder to open a terminal and type the command into it.
    For creating a source file first, use file_creator / chat_agent_file_creator, then execute it
    here. Keyboarder and Mouser are reserved for explicit desktop-UI automation requests, not for
    running commands.

    FILE-WORK ORDER — do NOT use shell commands to search, read, or edit files; use the dedicated
    Claude-equivalent tools: find files with chat_agent_globber (not `dir`/`ls`), search contents
    with chat_agent_grepper (not `findstr`/`grep`), read exact bytes with chat_agent_file_extractor
    (not `type`/`cat`), MODIFY an existing file with chat_agent_editor (surgical — never overwrite a
    whole file to change a few lines), and CREATE a new file with chat_agent_file_creator. Reserve
    execute_command for actually RUNNING / building / installing — the step AFTER the file is written.

    CRITICAL: Pass the COMPLETE command exactly as the user specified, including all arguments.

    Examples of what to pass:
    - 'pip install requests'
    - 'git clone https://github.com/open-quantum-safe/liboqs.git'
    - 'cmake -G "Visual Studio 17 2022" ..'
    - 'dir *.log'
    - 'python manage.py migrate'
    - 'choco install cmake --yes'
    - If under your process to answer the user you need the execution of a command that is in certain directory you MUST pass the command with its complete path.

    Input:
    - command: The complete command string to execute
               (e.g., "pip install flask", "git status", "cmake --build .", "dir /s", "ipconfig", "ping 8.8.8.8")
    """
    try:
        if not command or command.strip() == "":
            return "Error: No command provided. Please specify the command to execute."

        _is_windows = sys.platform.startswith("win")

        # ── Path guard: validate any path-like tokens in the command ──
        try:
            tokens = shlex.split(command, posix=not _is_windows)
        except ValueError:
            tokens = command.split()
        for token in tokens:
            # Skip tokens that don't look like filesystem paths
            if not any(ch in token for ch in ('\\', '/', ':')):
                continue
            # Skip drive-letter-only tokens like "C:" or protocol URIs
            if len(token) <= 2:
                continue
            resolved_token = os.path.abspath(token)
            if os.path.exists(resolved_token) or os.path.exists(os.path.dirname(resolved_token)):
                rejection = validate_tool_path(resolved_token)
                if rejection:
                    return rejection

        # On Windows, always use shell=True so that builtins (dir, type, mkdir,
        # echo, copy, move, del, set, cd) and commands with backslash paths work
        # correctly.  On Unix, try non-shell first and fall back to shell=True.
        # Every path goes through _run_command_bounded: stdin is starved to DEVNULL
        # and the whole process tree is killed on timeout, so an interactive or hung
        # command (e.g. 'copy con') can never freeze the Multi-Turn worker thread.
        # Read the ceiling from the module global at call time (not bound as a
        # default) so it stays tunable — and unit-testable — without monkeypatching
        # the real bounded runner.
        run_timeout = _EXECUTE_COMMAND_TIMEOUT_SECONDS
        if _is_windows:
            returncode, output, error_output, timed_out = _run_command_bounded(command, shell=True, timeout=run_timeout)
        else:
            try:
                cmd_list = shlex.split(command)
                returncode, output, error_output, timed_out = _run_command_bounded(cmd_list, shell=False, timeout=run_timeout)
            except (ValueError, FileNotFoundError):
                returncode, output, error_output, timed_out = _run_command_bounded(command, shell=True, timeout=run_timeout)

        output = output or ""
        error_output = error_output or ""
        # Many CLI tools write progress/info to stderr even on success
        combined = output
        if error_output:
            combined = f"{output}\nStderr: {error_output}" if output else f"Stderr: {error_output}"

        if timed_out == 'cancelled':
            return (
                f"Error: The user cancelled the command '{command}' and its entire process tree was terminated. "
                f"Partial output: {combined}"
            )
        if timed_out == 'left_open':
            return (
                f"Error: Command '{command}' ended with return code {returncode}, but a program that it started is "
                f"still open and keeps its output, so the output is not complete. That program was left open. "
                f"Partial output: {combined}"
            )
        if timed_out:
            return (
                f"Error: Command '{command}' timed out: it passed the {_EXECUTE_COMMAND_TIMEOUT_SECONDS}-second limit "
                f"without any sign of work, and its entire "
                f"process tree was terminated. This almost always means the command waited for interactive input "
                f"(e.g. 'copy con', 'pause', 'set /p', a Y/N prompt) or otherwise hung. Do NOT use interactive "
                f"commands here — to create a source file use file_creator / chat_agent_file_creator instead. "
                f"Partial output: {combined}"
            )
        if returncode != 0:
            return f"Error: Command '{command}' failed with return code {returncode}. Output: {combined}"
        else:
            return f"Command '{command}' executed successfully. Output: {combined}"
    except Exception as e:
        return f"Error executing command '{command}': {e}"

@tool
def execute_netstat() -> str:
    """
    Execute a 'netstat -an' command in the current terminal window, exclusively for 'netstat' that cannot be executed by the execute_file tool.    

    Examples of what to pass:
    - User asks 'Execute netstat' →You MUST execute this tool with no arguments.
    - User asks 'Run netstat' → You MUST execute this tool with no arguments.   
    - If under your process to answer the user you need the detection of certain port status you MUST execute this tool and search for the port number in the output.
    
    """
    try:
        command = "netstat -an"
        try:
            cmd_list = shlex.split(command)
            result = subprocess.run(cmd_list, capture_output=True, text=True, shell=False,
                                    stdin=subprocess.DEVNULL, timeout=30,
                                    encoding="utf-8", errors="replace")
        except ValueError:
            result = subprocess.run(command, shell=True, capture_output=True, text=True,
                                    stdin=subprocess.DEVNULL, timeout=30,
                                    encoding="utf-8", errors="replace")
        
        if result.returncode != 0:
            return f"Error: Command '{command}' failed with return code {result.returncode}. Output: {result.stderr}"
        else:
            return f"Command '{command}' executed successfully. Output: {result.stdout}"
    except Exception as e:
        return f"Error executing command '{command}': {e}"

@tool
def launch_view_image(path_filename: str) -> str:
    """
    Open a new forked window to show the provided image with its path-filename, which its path can be relative to the current working directory or absolute,

    **CRITICAL: If the user prompt begins with "View image" or "Show image" or "View the image" or "Show the image", you MUST use THIS TOOL.**

    **THIS TOOL ONLY OPENS A VIEWER WINDOW — IT PRODUCES NO ANALYSIS.** It cannot
    interpret, describe, read, OCR, or analyze what is in the image. It exists
    SOLELY to pop the image up on the user's screen.

    **NEVER call this tool to satisfy an interpret / describe / analyze / read /
    "what's in this image" request.** For image *interpretation* use a vision
    tool that returns TEXT without opening any window — `chat_agent_image_interpreter`
    (preferred), `opus_analyze_image` (Claude), or `qwen_analyze_image` (Qwen).
    Only use launch_view_image when the user EXPLICITLY asks to view / show / open /
    display the image (e.g. "View image cat.png", "Show me agent.jpg"). A request to
    describe or analyze an image is NOT a request to open a window showing it.

    Examples of what to pass:
    - User says "View image whatever.jpg located at desktop" → Check the 'Files Context' (if available) to see if 'whatever.jpg' was found. If yes, pass the full path found.
    - User says "View image agent.jpg" → pass only the image name (agent.jpg).
    - User says "View image whatever.jpg" located at U:\\path\\to → pass the complete path-filename (U:\\path\\to\\whatever.jpg).
    - User says "Show me the image path\\agent.jpg" → pass the complete path of the image (path\\agent.jpg).
    - User says "Show the image <image_name> located at <path>" → pass the <path>\\<image_name>.
    - User says "View the image cat.gif" → pass only the image name (cat.gif).
    - User says "Show image whatever.jpg located at Downloads" → **You MUST Use FileSearchRAGChain** if you need to find the exact location of the file (prompt: find the file whatever.jpg in Downloads) and pass the complete path-filename to the tool.
    - User says "View image whatever.jpg located at Downloads" → **You MUST Use FileSearchRAGChain** if you need to find the exact location of the file (prompt: find the file whatever.jpg in Downloads) and pass the complete path-filename to the tool.
    - If under your process to answer the user you need to show an image that is in certain directory you MUST pass the image name with its complete path.

    Input:
    - path_filename: The path and the filename of the image to show, if there is only a filename and not its path you should assume the file is in the current directory.
       (e.g., "barbie.jpg", "c:\\Downloads\\Ken.svg", ...)
    
    A new window is opened that will not block the main thread
    """
    try:
        if not path_filename or not path_filename.strip():
            print(" --- Error: No image path provided.")
            return "Error: No image path provided."

        raw = path_filename.strip().strip('"').strip("'")
        expanded = os.path.expandvars(os.path.expanduser(raw))
        resolved = os.path.abspath(expanded)

        # ── Path guard: validate resolved image path ──
        rejection = validate_tool_path(resolved)
        if rejection:
            return rejection

        if not os.path.exists(resolved):
            print(f" --- Error: File '{path_filename}' not found at '{resolved}'.")
            return f"Error: File '{path_filename}' not found at '{resolved}'."

        def _open_image(p: str):
            try:
                if sys.platform.startswith('win'):
                    try:
                        print(" --- Opening Image with: os.startfile(...)...")
                        os.startfile(p)
                        return
                    except Exception as ex:
                        print(f"--- Exception: {ex} while starting the opening of image file (os.startfile(...)).")
                    try:
                        print(" --- Opening Image with: cmd = f'start ...")
                        cmd = f'start "" "{p}"'
                        subprocess.Popen(cmd, shell=True)
                        return
                    except Exception as ex:
                        print(f" --- Exception {ex} while starting the opening of image file (subprocess.Popen(cmd, shell=True)).")
                    try:
                        print(" --- Opening Image with: PowerShell Start-Process ...")
                        subprocess.Popen([
                            'powershell', '-NoProfile', '-Command', f'Start-Process -FilePath "{p}"'
                        ])
                        return
                    except Exception as ex:
                        print(f" --- Exception {ex} while starting the opening of image file (subprocess.Popen([...(1)")
                else:
                    opener = 'open' if sys.platform == 'darwin' else 'xdg-open'
                    try:
                        print(" --- Opening Image with: subprocess.Popen([opener, p])...")
                        subprocess.Popen([opener, p])
                        return
                    except Exception as ex:
                        print(f" --- Exception {ex} while starting the opening of image file (subprocess.Popen([...(2)")
                try:
                    print(" --- Opening Image with: webbrowser.open(...)...")
                    webbrowser.open(pathlib.Path(p).resolve().as_uri(), new=2)
                except Exception as ex:
                    print(f" --- Exception {ex} while starting the opening of image file (webbrowser.open(...)")
            except Exception as ex:
                print(f" --- General Exception error {ex} in launch_view_image(...)!!!.")

        threading.Thread(target=_open_image, args=(resolved,), daemon=True).start()
        print(f"Image '{path_filename}' has been opened in a new window.")
        return f"Image '{path_filename}' has been opened in a new window."
    except Exception as e:
        print(f"Error opening image '{path_filename}': {e}")
        return f"Error opening image '{path_filename}': {e}"

@tool
def unzip_file(path_filename: str) -> str:
    """
    Unzip a file into a subdirectory with the same name as the zip file.
    
    CRITICAL: Pass the COMPLETE path of the file to unzip.
    
    Examples of what to pass:
    - User asks 'Unzip file C:\\Users\\Downloads\\file.zip' → You MUST pass 'C:\\Users\\Downloads\\file.zip'.
    - User asks 'Unzip file file.zip' → You MUST pass 'file.zip'.
    - If under your process to answer the user you need the decompression of a ZIP file that is in certain directory you MUST pass the filename with its complete path, the files decompressed will be in a subdirectory with the same name of the ZIP file.
    """
    try:
        # Resolve to absolute path to handle relative paths correctly in frozen/non-frozen mode
        abs_path = os.path.abspath(path_filename)
        
        # ── Path guard: validate zip file path ──
        rejection = validate_tool_path(abs_path)
        if rejection:
            return rejection

        # Validate input file exists
        if not os.path.exists(abs_path):
            return f"Error: File '{path_filename}' does not exist."
        
        # Validate file extension
        file_ext = os.path.splitext(abs_path)[1].lower()
        if file_ext != '.zip':
            return f"Error: File '{path_filename}' is not a ZIP file. Expected .zip extension."
        
        # Create destination directory with zip file's name (without extension)
        zip_basename = os.path.splitext(os.path.basename(abs_path))[0]
        dest_dir = os.path.join(os.path.dirname(abs_path), zip_basename)
        
        # Create destination directory if it doesn't exist
        os.makedirs(dest_dir, exist_ok=True)
        
        with zipfile.ZipFile(abs_path, 'r') as zip_ref:
            zip_ref.extractall(dest_dir)
        return f"File '{path_filename}' has been unzipped to '{dest_dir}'."
    except Exception as e:
        return f"Error unzipping file '{path_filename}': {e}"

@tool
def decompile_java(path_filename: str) -> str:
    """
    Decompile a JAR or WAR file into Java source code.
    
    CRITICAL: Pass the COMPLETE path of the JAR/WAR file to decompile.
    
    Examples of what to pass:
    - User asks 'Decompile file C:\\Users\\Downloads\\app.jar' → You MUST pass 'C:\\Users\\Downloads\\app.jar'.
    - User asks 'Decompile app.war' → You MUST pass 'app.war'.
    - User asks 'Decompile Java file mylib.jar' → You MUST pass 'mylib.jar'.
    - If under your process to answer the user you need the decompilation of a JAR/WAR file that is in certain directory you MUST pass the filename with its complete path, the decompiled files will be in a subdirectory with the same name of the JAR/WAR file.
    """
    try:
        # Validate input file exists
        if not os.path.exists(path_filename):
            return f"Error: File '{path_filename}' does not exist."
        
        # ── Path guard: validate JAR/WAR file path ──
        rejection = validate_tool_path(os.path.abspath(path_filename))
        if rejection:
            return rejection

        # Validate file extension
        file_ext = os.path.splitext(path_filename)[1].lower()
        if file_ext not in ['.jar', '.war']:
            return f"Error: File '{path_filename}' is not a JAR or WAR file. Expected .jar or .war extension."
        
        # Create destination directory with file's name (without extension)
        file_basename = os.path.splitext(os.path.basename(path_filename))[0]
        dest_dir = os.path.join(os.path.dirname(path_filename), file_basename)
        
        # Determine jd-cli directory based on frozen or non-frozen mode
        if getattr(sys, 'frozen', False):
            # Frozen mode (PyInstaller): jd-cli is relative to the executable
            application_path = os.path.dirname(sys.executable)
        else:
            # Development mode: jd-cli is in Tlamatini/Tlamatini/jd-cli
            # tools.py is in Tlamatini/Tlamatini/agent/tools.py
            application_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        jd_cli_dir = os.path.join(application_path, 'jd-cli')
        jd_cli_bat = os.path.join(jd_cli_dir, 'jd-cli.bat')
        
        # Validate jd-cli.bat exists
        if not os.path.exists(jd_cli_bat):
            return f"Error: jd-cli.bat not found at '{jd_cli_bat}'. Please ensure jd-cli is properly installed."
        
        # Create destination directory if it doesn't exist
        os.makedirs(dest_dir, exist_ok=True)
        
        # Run jd-cli.bat to decompile (cmd /c avoids shell=True on Windows)
        cmd = ['cmd', '/c', jd_cli_bat, path_filename, dest_dir]

        # Bounded: at the limit jd-cli.bat AND the java it started are stopped.
        returncode, stdout, stderr, timed_out = _run_command_bounded(cmd, shell=False, cwd=jd_cli_dir)
        if timed_out == 'cancelled':
            return f"Error decompiling '{path_filename}': the user cancelled it"
        if timed_out:
            return f"Error decompiling '{path_filename}': timed out ({_EXECUTE_COMMAND_TIMEOUT_SECONDS}s limit)"

        if returncode != 0:
            error_msg = stderr if stderr else stdout
            return f"Error decompiling '{path_filename}': {error_msg}"
        
        return f"File '{path_filename}' has been decompiled to '{dest_dir}'."
    except Exception as e:
        return f"Error decompiling file '{path_filename}': {e}"


@tool
def agent_parametrizer(request: str) -> str:
    """
    Parametrize a template agent by updating its config.yaml without starting it.

    CRITICAL: Pass the COMPLETE instruction, including the target template agent name
    and every parameter assignment as key=value pairs.

    Rules:
    - This tool only changes template-agent config files under:
      - source mode: Tlamatini\\agent\\agents\\<agent_name>
      - frozen mode: <install_dir>\\agents\\<agent_name>
    - This tool NEVER starts the agent.
    - Do NOT send source_agent/source_agents/target_agent/target_agents/output_agent/output_agents.
      Those flow-only parameters are ignored.
    - If a parameter name is ambiguous, use its dotted config path.

    Examples of what to pass:
    - Parametrize the template Telegrammer agent to set telegram.bot_token='123456:ABC-DEF1234ghIkl', telegram.chat_id='123456789', message='Telegrammer parametrized and launched'
    - Parametrize the template Emailer agent to set host='smtp.gmail.com', port=587, username='user@gmail.com', password='secret', from_address='user@gmail.com', to_addresses=['ops@example.com','soc@example.com'], subject='Alert generated', body='Emailer parametrized'
    - Parametrize the template J-Decompiler agent to set directory='C:\\Temp\\*.class,*.jar,*.war,*.ear', recursive=true

    Input:
    - request: A full natural-language parametrization instruction.
    """
    try:
        if not request or not request.strip():
            return "Error: No parametrization request was provided."

        template_agent, resolve_error = _resolve_template_agent(
            request,
            patterns=_PARAMETRIZE_AGENT_PATTERNS,
            action_label='parametrize',
        )
        if resolve_error:
            return resolve_error

        config_path = template_agent['config_path']
        if not _is_path_within_base(template_agent['root'], config_path):
            return (
                "Error: Resolved template agent config escaped the template agents directory. "
                "No changes were written."
            )

        parse_result, parse_error = _parse_requested_assignments(request)
        if parse_error:
            return parse_error

        with open(config_path, 'r', encoding='utf-8') as file_handle:
            config = yaml.safe_load(file_handle) or {}

        if not isinstance(config, dict):
            return (
                f"Error: Agent config '{config_path}' is not a YAML mapping. "
                "No changes were written."
            )

        all_paths, leaf_paths = _collect_config_paths(config)
        if not all_paths:
            return (
                f"Error: Agent '{template_agent['dir_name']}' has no assignable parameters "
                "in config.yaml."
            )

        pending_updates = []
        resolution_errors = []
        ignored_params = list(parse_result['ignored'])

        for assignment in parse_result['assignments']:
            requested_key = assignment['requested_key']
            resolution = _resolve_config_path(requested_key, all_paths, leaf_paths)
            if resolution.get('ignored'):
                ignored_params.append(requested_key)
                continue
            if resolution.get('error'):
                resolution_errors.append(resolution['error'])
                continue
            pending_updates.append({
                'path': resolution['path'],
                'value': assignment['value'],
            })

        if resolution_errors:
            return "Error parametrizing agent config: " + " ".join(resolution_errors)

        if not pending_updates:
            if ignored_params:
                ignored_summary = ', '.join(sorted(set(ignored_params)))
                return (
                    "Error: No assignable parameters were left after ignoring flow-only fields. "
                    f"Ignored: {ignored_summary}."
                )
            return "Error: No matching config parameters were resolved."

        changed_paths = []
        for update in pending_updates:
            _set_config_value(config, update['path'], update['value'])
            changed_paths.append(_format_config_path(update['path']))

        with open(config_path, 'w', encoding='utf-8') as file_handle:
            yaml.safe_dump(
                config,
                file_handle,
                allow_unicode=True,
                default_flow_style=False,
                sort_keys=False,
            )

        changed_summary = ', '.join(changed_paths)
        ignored_suffix = ''
        if ignored_params:
            ignored_summary = ', '.join(sorted(set(ignored_params)))
            ignored_suffix = f" Ignored flow-only parameters: {ignored_summary}."

        return (
            f"Template agent '{template_agent['dir_name']}' parametrized successfully. "
            f"Updated config keys: {changed_summary}. Config path: '{config_path}'."
            f"{ignored_suffix}"
        )
    except Exception as e:
        return f"Error parametrizing template agent: {e}"


@tool
def agent_starter(request: str) -> str:
    """
    Start a template agent only after validating that its mandatory config values are not empty.

    CRITICAL: Pass the COMPLETE instruction exactly as the user requested, including the
    agent name.

    Rules:
    - This tool starts template agents only, never pool instances.
    - Before starting, it validates the template config.yaml and blocks startup if required
      values are still empty.
    - It auto-detects the template agents directory in both source and frozen installs.

    Examples of what to pass:
    - Start-up the agent Telegrammer
    - Start-up the agent Crawler
    - Raise the agent Summarizer
    - Execute the agent Whatsapper
    - Run the agent J-Decompiler

    Input:
    - request: A full natural-language startup instruction.
    """
    try:
        if not request or not request.strip():
            return "Error: No startup request was provided."

        template_agent, resolve_error = _resolve_template_agent(
            request,
            patterns=_START_AGENT_PATTERNS,
            action_label='start',
        )
        if resolve_error:
            return resolve_error

        script_path = _resolve_template_agent_script_path(template_agent)
        if not script_path or not os.path.isfile(script_path):
            return (
                f"Error: Could not resolve the startup script for template agent "
                f"'{template_agent['dir_name']}'."
            )

        config_path = template_agent['config_path']
        with open(config_path, 'r', encoding='utf-8') as file_handle:
            config = yaml.safe_load(file_handle) or {}

        if not isinstance(config, dict):
            return (
                f"Error: Agent config '{config_path}' is not a YAML mapping. "
                "The agent was not started."
            )

        missing_items = _find_missing_required_config_paths(config, config_path, script_path)
        if missing_items:
            missing_summary = ', '.join(_format_config_path(item['path']) for item in missing_items)
            return (
                f"Template agent '{template_agent['dir_name']}' was not started because "
                f"mandatory config values are still empty: {missing_summary}. "
                f"Config path: '{config_path}'."
            )

        runtime_state = _get_template_agent_runtime_state(template_agent, script_path)
        if runtime_state['processes']:
            running_pid = runtime_state['processes'][0].pid
            return (
                f"Template agent '{template_agent['dir_name']}' is already running with "
                f"process ID: {running_pid}."
            )

        python_exe, python_error = _resolve_python_executable()
        if python_error:
            return python_error

        process = _start_template_agent_process(
            python_exe,
            script_path,
            template_agent['agent_dir'],
        )

        process_label = _get_agent_process_label(template_agent)
        save_agent_process(process_label, process.pid)

        launch_suffix = ""
        if _suppress_visible_console_launches():
            launch_suffix = " The process was launched in the background without opening a console window."

        return (
            f"Template agent '{template_agent['dir_name']}' started successfully with "
            f"process ID: {process.pid}. Script path: '{script_path}'."
            f"{launch_suffix}"
        )
    except Exception as e:
        return f"Error starting template agent: {e}"


@tool
def agent_stopper(request: str) -> str:
    """
    Stop a running template agent and clean stale runtime tracking if needed.

    CRITICAL: Pass the COMPLETE instruction exactly as the user requested, including the
    agent name.

    Rules:
    - This tool stops template agents only, never pool instances.
    - It auto-detects the template agents directory in both source and frozen installs.
    - It reconciles PID files, AgentProcess rows, and real OS processes before stopping.

    Examples of what to pass:
    - Stop the agent Telegrammer
    - Stop the agent Crawler
    - Terminate the agent Summarizer
    - Shut down the agent Whatsapper
    - Kill the agent Sleeper

    Input:
    - request: A full natural-language stop instruction.
    """
    try:
        if not request or not request.strip():
            return "Error: No stop request was provided."

        template_agent, resolve_error = _resolve_template_agent(
            request,
            patterns=_STOP_AGENT_PATTERNS,
            action_label='stop',
        )
        if resolve_error:
            return resolve_error

        script_path = _resolve_template_agent_script_path(template_agent)
        runtime_state = _get_template_agent_runtime_state(template_agent, script_path)
        processes = runtime_state['processes']

        if not processes:
            cleanup_notes = []
            if runtime_state['stale_pid_file']:
                cleanup_notes.append('removed a stale agent.pid file')
            if runtime_state['stale_registry']:
                cleanup_notes.append('removed a stale AgentProcess row')

            cleanup_suffix = ''
            if cleanup_notes:
                cleanup_suffix = ' Runtime cleanup: ' + ', '.join(cleanup_notes) + '.'

            return (
                f"Template agent '{template_agent['dir_name']}' is not currently running."
                f"{cleanup_suffix}"
            )

        stopped_pids = []
        surviving_pids = []
        errors = []

        for process in processes:
            termination_result = _terminate_process_tree(process)
            stopped_pids.extend(termination_result['stopped_pids'])
            surviving_pids.extend(termination_result['surviving_pids'])
            errors.extend(termination_result['errors'])

        delete_agent_process_by_description(runtime_state['label'])
        _remove_pid_file(template_agent['agent_dir'])

        surviving_pids = sorted(set(surviving_pids))
        stopped_pids = sorted(set(stopped_pids))

        if surviving_pids:
            error_suffix = ''
            if errors:
                error_suffix = f" Errors: {'; '.join(errors)}."
            return (
                f"Template agent '{template_agent['dir_name']}' could not be fully stopped. "
                f"Still running process IDs: {', '.join(str(pid) for pid in surviving_pids)}."
                f"{error_suffix}"
            )

        details = ''
        if errors:
            details = f" Notes: {'; '.join(errors)}."

        stopped_summary = ', '.join(str(pid) for pid in stopped_pids) if stopped_pids else 'unknown'
        return (
            f"Template agent '{template_agent['dir_name']}' stopped successfully. "
            f"Terminated process IDs: {stopped_summary}.{details}"
        )
    except Exception as e:
        return f"Error stopping template agent: {e}"


@tool
def agent_stat_getter(request: str) -> str:
    """
    Report whether a template agent is currently running.

    CRITICAL: Pass the COMPLETE instruction exactly as the user requested, including the
    agent name.

    Rules:
    - This tool checks template agents only, never pool instances.
    - It auto-detects the template agents directory in both source and frozen installs.
    - It reconciles PID files, AgentProcess rows, and real OS processes before answering.

    Examples of what to pass:
    - Get the status of agent Telegrammer
    - Check the status of agent Crawler
    - Show the state of agent Summarizer
    - Is the agent Whatsapper running
    - What is the status of agent Sleeper

    Input:
    - request: A full natural-language status instruction.
    """
    try:
        if not request or not request.strip():
            return "Error: No status request was provided."

        template_agent, resolve_error = _resolve_template_agent(
            request,
            patterns=_STATUS_AGENT_PATTERNS,
            action_label='inspect',
        )
        if resolve_error:
            return resolve_error

        script_path = _resolve_template_agent_script_path(template_agent)
        runtime_state = _get_template_agent_runtime_state(template_agent, script_path)
        processes = runtime_state['processes']

        if not processes:
            cleanup_notes = []
            if runtime_state['stale_pid_file']:
                cleanup_notes.append('removed a stale agent.pid file')
            if runtime_state['stale_registry']:
                cleanup_notes.append('removed a stale AgentProcess row')

            cleanup_suffix = ''
            if cleanup_notes:
                cleanup_suffix = ' Runtime cleanup: ' + ', '.join(cleanup_notes) + '.'

            return (
                f"Template agent '{template_agent['dir_name']}' is not currently running."
                f"{cleanup_suffix}"
            )

        pid_list = []
        status_list = []
        for process in processes:
            pid_list.append(str(process.pid))
            try:
                status_list.append(f"{process.pid}:{process.status()}")
            except Exception:
                status_list.append(f"{process.pid}:unknown")

        return (
            f"Template agent '{template_agent['dir_name']}' is currently running. "
            f"Process IDs: {', '.join(pid_list)}. "
            f"Observed states: {', '.join(status_list)}."
        )
    except Exception as e:
        return f"Error getting template agent status: {e}"


def _normalize_run_id(run_id):
    if run_id is None:
        return ""
    return str(run_id).strip().strip('"').strip("'")


@tool
def chat_agent_run_list() -> str:
    """
    List recent wrapped chat-agent runs.

    Use this tool when you need the latest run IDs before checking status,
    reading logs, or stopping a running isolated chat-agent subprocess.
    """
    runs = list_chat_agent_runs()
    return _tool_output({
        "status": "ok",
        "runs": [serialize_chat_agent_run(run, include_log_excerpt=False) for run in runs],
    })


@tool
def chat_agent_run_status(run_id: str) -> str:
    """
    Get the current status of a wrapped chat-agent runtime by run_id.
    """
    normalized = _normalize_run_id(run_id)
    run = get_chat_agent_run(normalized)
    if run is None:
        return _tool_output({
            "status": "error",
            "message": f"Wrapped chat-agent run '{normalized}' was not found.",
        })
    payload = serialize_chat_agent_run(run, include_log_excerpt=True)
    _finish_run_payload(payload, run)
    return _tool_output(payload)


@tool
def chat_agent_run_log(run_id: str) -> str:
    """
    Read the latest log excerpt of a wrapped chat-agent runtime by run_id.
    """
    normalized = _normalize_run_id(run_id)
    run = get_chat_agent_run(normalized)
    if run is None:
        return _tool_output({
            "status": "error",
            "message": f"Wrapped chat-agent run '{normalized}' was not found.",
        })
    payload = serialize_chat_agent_run(run, include_log_excerpt=False)
    payload["log_excerpt"] = tail_runtime_log(run.logPath)
    _finish_run_payload(payload, run)
    return _tool_output(payload)


@tool
def chat_agent_run_stop(run_id: str) -> str:
    """
    Stop a wrapped chat-agent runtime by run_id.
    """
    normalized = _normalize_run_id(run_id)
    run = get_chat_agent_run(normalized)
    if run is None:
        return _tool_output({
            "status": "error",
            "message": f"Wrapped chat-agent run '{normalized}' was not found.",
        })
    termination = stop_chat_agent_run(run)
    payload = serialize_chat_agent_run(run, include_log_excerpt=True)
    _judge_run_payload(payload, _wrapped_spec_for_run(run))
    payload["stopped_pids"] = termination["stopped_pids"]
    payload["surviving_pids"] = termination["surviving_pids"]
    payload["errors"] = termination["errors"]
    return _tool_output(payload)


def _extract_readable_text(html_content):
    """Extract readable text from HTML content, stripping tags, scripts, and styles."""
    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html_content, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "noscript"]):
            tag.decompose()
        text = soup.get_text(separator="\n", strip=True)
        lines = [line.strip() for line in text.splitlines()]
        return "\n".join(line for line in lines if line)
    except ImportError:
        import html as html_mod
        text = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r'<[^>]+>', ' ', text)
        text = html_mod.unescape(text)
        text = re.sub(r'[ \t]+', ' ', text)
        lines = [line.strip() for line in text.splitlines()]
        return "\n".join(line for line in lines if line)


_GOOGLER_BINARY_EXTENSIONS = {
    '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx',
    '.zip', '.gz', '.tar', '.rar', '.7z', '.exe', '.dmg',
    '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.svg', '.webp',
    '.mp3', '.mp4', '.avi', '.mov', '.wav',
}

_GOOGLER_BINARY_CONTENT_TYPES = {
    'application/pdf', 'application/octet-stream',
    'application/zip', 'application/gzip',
    'application/msword', 'application/vnd.ms-excel',
    'application/vnd.ms-powerpoint',
    'application/vnd.openxmlformats-officedocument',
}


def _googler_is_binary(url: str, content_type: str = '') -> bool:
    """Check if URL or Content-Type indicates binary content."""
    from urllib.parse import urlparse as _urlparse
    path = _urlparse(url).path.lower().split('?')[0]
    if any(path.endswith(ext) for ext in _GOOGLER_BINARY_EXTENSIONS):
        return True
    if content_type:
        ct = content_type.lower().split(';')[0].strip()
        if ct in _GOOGLER_BINARY_CONTENT_TYPES:
            return True
        if ct.startswith(('image/', 'audio/', 'video/')):
            return True
        if 'officedocument' in ct:
            return True
    return False


def _googler_url_extension(url: str) -> str:
    """Best-effort file extension from a URL, ignoring the query string."""
    tail = str(url or '').split('?', 1)[0].split('#', 1)[0].rstrip('/')
    return tail.rsplit('.', 1)[-1].lower() if '.' in tail.rsplit('/', 1)[-1] else ''


def _googler_fetch_page_text(page, url: str) -> dict:
    """Navigate Playwright page to URL and extract rendered visible text.

    A BINARY hit is NOT an error — it is the answer. When the search was a
    ``filetype:`` hunt every result is a PDF/EPUB/DOCX by construction, and the
    thing the caller wants is the DOWNLOAD URL, not page text that does not
    exist. So a binary result is returned as a first-class ``kind: "file"``
    record; reporting it as "skipped" made a perfectly successful file hunt look
    like N consecutive failures."""
    if _googler_is_binary(url):
        return {"url": url, "kind": "file",
                "filetype": _googler_url_extension(url),
                "note": "downloadable file located (not fetched as text)"}

    try:
        response = page.goto(url, wait_until="domcontentloaded", timeout=30000)
    except Exception as e:
        return {"url": url, "error": str(e)}

    if not response:
        return {"url": url, "error": "No response received"}

    status = response.status
    content_type = response.headers.get('content-type', '')
    if _googler_is_binary('', content_type):
        return {"url": url, "kind": "file", "status_code": status,
                "content_type": content_type,
                "content_length": response.headers.get('content-length', ''),
                "filetype": _googler_url_extension(url),
                "note": "downloadable file located (not fetched as text)"}

    try:
        page.wait_for_load_state("networkidle", timeout=10000)
    except Exception:
        pass

    try:
        text = page.inner_text('body')
    except Exception:
        text = ""

    if text:
        lines = text.splitlines()
        cleaned, blank_count = [], 0
        for line in lines:
            stripped = line.strip()
            if not stripped:
                blank_count += 1
                if blank_count <= 1:
                    cleaned.append('')
            else:
                blank_count = 0
                cleaned.append(stripped)
        text = '\n'.join(cleaned).strip()

    max_chars = 50000
    if len(text) > max_chars:
        text = text[:max_chars] + "\n... [truncated]"

    return {"url": url, "status_code": status, "content": text}


# ── The chat `googler` tool RUNS THE GOOGLER AGENT (2026-09-28) ─────────────
# The tool used to run its own copy of an old two-engine search (a headless
# Chromium typing into google.com, then DuckDuckGo's JavaScript app) inside the
# Django process. Measured on Angela's machine, both refused it: twenty calls in
# a row answered "No search results found" after ~39 s each, every one was
# recorded as a SUCCESS, and the model kept rephrasing and retrying, which only
# prolongs a block. Its `future.result(timeout=120)` never bounded anything
# either: leaving a `with ThreadPoolExecutor()` block waits for the worker.
#
# Now the tool runs agents/googler/googler.py (hedged plain-HTTP engines, a real
# Chrome, open knowledge sources, relevance checks, a health ledger shared by
# every run) as its OWN PROCESS, polled for the user's Cancel and killed with its
# whole process tree at a hard wall-clock limit. One search implementation for
# chat, canvas and flows, and a hang can never reach the chat.
#
# Optional config.json keys (all fail-open):
#   googler_chat_deadline_seconds      (60)         whole-search time budget
#   googler_chat_window_mode           (offscreen)  visible | offscreen | headless
#   googler_chat_captcha_wait_seconds  (0)          visible mode: wait for a person

_GOOGLER_CHAT_DEFAULT_DEADLINE = 60.0
_GOOGLER_CHAT_KILL_GRACE = 20.0
_GOOGLER_CHAT_MAX_CHARS = 20000
_GOOGLER_CHAT_RUNS_KEPT = 12
_GOOGLER_CHAT_WINDOW_MODES = ("visible", "offscreen", "headless")
# A page text is never cut below this many characters, however many results share.
_GOOGLER_CHAT_MIN_PAGE_SHARE = 300


def _googler_reply_budget():
    """Characters one googler reply may use: 80% of the executor's tool-result cap.

    The Multi-Turn executor keeps only ``unified_agent_tool_output_char_cap``
    characters of a tool reply (24,000 by default); the margin leaves room for the
    "shortened" notes, so the model always receives every result whole. Fail-open.
    """
    try:
        cap = int(get_config_value("unified_agent_tool_output_char_cap", 24000) or 24000)
    except Exception:  # noqa: BLE001 - a budget lookup must never break a search
        cap = 24000
    return max(1500, max(2000, cap) * 4 // 5)


def _googler_chat_settings():
    """``(deadline_seconds, window_mode, captcha_wait_seconds)``, fail-open."""
    try:
        deadline = float(get_config_value("googler_chat_deadline_seconds",
                                          _GOOGLER_CHAT_DEFAULT_DEADLINE)
                         or _GOOGLER_CHAT_DEFAULT_DEADLINE)
    except (TypeError, ValueError):
        deadline = _GOOGLER_CHAT_DEFAULT_DEADLINE
    deadline = max(20.0, min(deadline, 300.0))
    window_mode = str(get_config_value("googler_chat_window_mode", "offscreen")
                      or "offscreen").strip().lower()
    if window_mode not in _GOOGLER_CHAT_WINDOW_MODES:
        window_mode = "offscreen"
    try:
        captcha_wait = float(get_config_value("googler_chat_captcha_wait_seconds", 0) or 0)
    except (TypeError, ValueError):
        captcha_wait = 0.0
    captcha_wait = max(0.0, min(captcha_wait, deadline - 15.0))
    return deadline, window_mode, captcha_wait


def _googler_search_cancelled() -> bool:
    """Did the user press Cancel on the request this search belongs to?"""
    try:
        from .cancellation import is_generation_cancelled
        return bool(is_generation_cancelled(get_request_state("cancel_user_id"),
                                            get_request_state("cancel_run_epoch")))
    except Exception:
        return False


def _read_googler_result(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
        return payload if isinstance(payload, dict) else None
    except Exception:
        return None


def _prune_googler_runs(root, keep=_GOOGLER_CHAT_RUNS_KEPT):
    """Keep the newest run folders only (a failed run's folder is its evidence)."""
    import shutil
    try:
        folders = [os.path.join(root, name) for name in os.listdir(root)]
        folders = [path for path in folders if os.path.isdir(path)]
        folders.sort(key=os.path.getmtime, reverse=True)
        for stale in folders[keep:]:
            shutil.rmtree(stale, ignore_errors=True)
    except Exception:
        pass


def _format_googler_result(query, payload, *, timed_out=False, cancelled=False, elapsed=0.0):
    """Turn the Googler agent's JSON outcome into the text the model reads.

    The FIRST LINE is the verdict, and it decides how the call is recorded: a
    refusal starts with ``Error:`` (a failed call, never a green success), an
    honest empty answer says ``No results``, and real results name their source.
    """
    if cancelled:
        return "Error: WEB SEARCH CANCELLED by the user before it finished."
    if payload is None:
        if timed_out:
            return (f"Error: WEB SEARCH TIMED OUT for '{query}' after {elapsed:.0f}s and was "
                    "stopped. The search engines did not answer in time. Do NOT retry googler "
                    "right away; tell the user, or read a URL you already know with "
                    "chat_agent_crawler.")
        return (f"Error: WEB SEARCH FAILED for '{query}': the Googler agent ended without "
                "reporting a result.")
    search_status = str(payload.get("search_status") or "error")
    results = payload.get("results") or []
    refused = [str(r) for r in (payload.get("refused") or [])]
    cooling = [str(c) for c in (payload.get("cooling") or [])]
    engine = payload.get("engine") or "?"
    tier = payload.get("tier") or ""
    seconds = float(payload.get("elapsed_seconds") or elapsed or 0.0)
    if search_status == "ok" and results:
        source = {"http": "web search", "browser": "web search, real browser",
                  "open_sources": "OPEN KNOWLEDGE SOURCES"}.get(tier, tier or "web search")
        parts = [f"Web search for '{query}': {len(results)} result(s) via {engine} "
                 f"[{source}] in {seconds:.1f}s."]
        if tier == "open_sources":
            parts.append("NOTE: every web search engine refused this machine right now, so these "
                         "results come from open knowledge sources (Wikipedia, arXiv, Hacker News, "
                         "GitHub, OpenAlex, Internet Archive). Say so when you use them.")
        if refused:
            parts.append("Refused this machine (skipped): " + "; ".join(refused[:8]))
        parts.append("Results at a glance (details below):")
        for i, result in enumerate(results, 1):
            label = result.get("title") or result.get("url", "unknown")
            parts.append(f"  {i}. {label} - {result.get('url', 'unknown')}")
        parts.append("")
        # EVERY result must reach the model. The executor keeps only
        # unified_agent_tool_output_char_cap (24,000) characters of one tool reply,
        # so a single long page used to push results 2..N out of sight, and the
        # model spent 700 s hunting for them in the logs (2026-09-28). The page
        # texts now SHARE whatever room the reply has left after everything else.
        pages = []  # (slot in parts, full page text)
        for i, result in enumerate(results, 1):
            parts.append(f"=== Result {i} ===")
            parts.append(f"URL: {result.get('url', 'unknown')}")
            if result.get("title"):
                parts.append(f"Title: {result['title']}")
            if result.get("source"):
                parts.append(f"Source: {result['source']}")
            if result.get("snippet"):
                parts.append(f"Snippet: {result['snippet']}")
            if result.get("kind") == "file":
                # A located file is a SUCCESS, not a fetch failure: the URL above
                # is the deliverable of a `filetype:` hunt.
                bits = [b for b in ((result.get("filetype") or "").upper() or None,
                                    result.get("content_type") or None) if b]
                parts.append("FILE FOUND" + (f" [{' · '.join(bits)}]" if bits else ""))
                parts.append("Download it with the Apirer agent, or open the URL directly.")
            elif "error" in result:
                parts.append(f"Page not fetched: {result['error']} (use the URL and snippet above)")
            else:
                parts.append(f"HTTP status: {result.get('status_code', 'unknown')}")
                pages.append((len(parts), result.get("content") or "[empty page]"))
                parts.append("")  # the page text goes here once its share is known
            parts.append("")
        if pages:
            room = _googler_reply_budget() - len("\n".join(parts))
            share = max(_GOOGLER_CHAT_MIN_PAGE_SHARE, room // len(pages))
            for slot, text in pages:
                if len(text) > share:
                    text = (text[:share] + f"\n... [page text shortened to {share} of "
                            f"{len(text)} characters so every result fits in this reply; "
                            "read the URL with chat_agent_crawler for the whole page]")
                parts[slot] = text
        return "\n".join(parts)
    if search_status == "no_matches":
        return (f"No results: the search engines answered but found nothing for '{query}' "
                f"({seconds:.1f}s). Broaden the query: drop one operator at a time, or use "
                "fewer words.")
    label = {"timeout": "TIMED OUT", "unreachable": "UNREACHABLE (network)",
             "blocked": "BLOCKED"}.get(search_status, "FAILED")
    reason = "; ".join(refused[:8]) or "no route answered"
    retry = f" Cooling down: {'; '.join(cooling[:6])}." if cooling else ""
    return (f"Error: WEB SEARCH {label} for '{query}' after {seconds:.1f}s. Refused by: {reason}."
            f"{retry} This is NOT 'no results': the search engines did not answer this machine. "
            "Do NOT retry googler with rephrased queries (each retry makes a block last longer). "
            "Tell the user the web search engines are refusing this network right now, or read a "
            "URL you already know with chat_agent_crawler / chat_agent_apirer.")


def _run_googler_agent(query, number_of_results):
    """Run agents/googler in its own process, bounded by a hard wall-clock kill."""
    import time as _time
    deadline, window_mode, captcha_wait = _googler_chat_settings()
    started = _time.monotonic()
    template = _find_template_agent_by_dir_name("googler")
    if template is None:
        return ("Error: WEB SEARCH UNAVAILABLE: the Googler agent template was not found in "
                "this installation.")
    try:
        from .path_guard import resolve_temp_path
        runs_root = resolve_temp_path("googler_runs")
        if not runs_root:
            raise RuntimeError("<app>/Temp/googler_runs could not be resolved")
        os.makedirs(runs_root, exist_ok=True)
        run_id, runtime_dir, _log_path = create_isolated_runtime_copy(
            template["agent_dir"], "googler", runtime_root=runs_root)
    except Exception as exc:
        return f"Error: WEB SEARCH UNAVAILABLE: could not prepare the Googler run: {exc}"

    config_path = os.path.join(runtime_dir, "config.yaml")
    try:
        with open(config_path, "r", encoding="utf-8") as handle:
            runtime_config = yaml.safe_load(handle) or {}
        runtime_config.update({
            "query": query,
            "number_of_results": number_of_results,
            "content_mode": "text",
            "deadline_seconds": deadline,
            "window_mode": window_mode,
            "captcha_wait_seconds": captcha_wait,
            "open_sources": True,
            "render_thin_pages": True,
            "max_chars_per_result": _GOOGLER_CHAT_MAX_CHARS,
            "result_json": "googler_result.json",
            "output_file": "googler_results.txt",
            "target_agents": [],
            "source_agents": [],
        })
        with open(config_path, "w", encoding="utf-8") as handle:
            yaml.safe_dump(runtime_config, handle, sort_keys=False, allow_unicode=True)
    except Exception as exc:
        return f"Error: WEB SEARCH UNAVAILABLE: could not configure the Googler run: {exc}"

    script_path = resolve_runtime_script_path(runtime_dir, "googler")
    python_exe, python_error = _resolve_python_executable()
    if python_error or not script_path:
        return ("Error: WEB SEARCH UNAVAILABLE: "
                f"{python_error or 'googler.py is missing from the run copy'}")

    from .chat_agent_runtime import _build_child_env
    popen_kwargs = {
        "cwd": runtime_dir,
        "env": _build_child_env(),
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if sys.platform.startswith("win"):
        popen_kwargs["creationflags"] = (getattr(subprocess, "CREATE_NO_WINDOW", 0)
                                         | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
    logger.info("[googler] run %s: query=%r budget=%.0fs window=%s",
                run_id[:8], query, deadline, window_mode)
    try:
        process = subprocess.Popen([python_exe, script_path], **popen_kwargs)
    except Exception as exc:
        return f"Error: WEB SEARCH UNAVAILABLE: could not start the Googler agent: {exc}"

    hard_stop = started + deadline + _GOOGLER_CHAT_KILL_GRACE
    timed_out = cancelled = False
    while process.poll() is None:
        if _googler_search_cancelled():
            cancelled = True
            break
        if _time.monotonic() >= hard_stop:
            timed_out = True
            break
        _time.sleep(0.25)
    if process.poll() is None:
        try:
            _terminate_process_tree(psutil.Process(process.pid))
        except Exception:
            try:
                process.kill()
            except Exception:
                pass
        try:
            process.wait(timeout=5)
        except Exception:
            pass

    payload = None if cancelled else _read_googler_result(
        os.path.join(runtime_dir, "googler_result.json"))
    elapsed = _time.monotonic() - started
    text = _format_googler_result(query, payload, timed_out=timed_out, cancelled=cancelled,
                                  elapsed=elapsed)
    logger.info("[googler] run %s finished: status=%s engine=%s tier=%s in %.1fs",
                run_id[:8],
                (payload or {}).get("search_status",
                                    "cancelled" if cancelled else ("timeout" if timed_out else "none")),
                (payload or {}).get("engine", ""), (payload or {}).get("tier", ""), elapsed)
    if payload is not None and payload.get("search_status") == "ok":
        import shutil
        shutil.rmtree(runtime_dir, ignore_errors=True)
    _prune_googler_runs(runs_root)
    return text


@tool
def googler(query: str, number_of_results: int = 5) -> str:
    """
    Search the web and return the top results, and NEVER HANG doing it (one hard
    time budget covers the whole search). Text pages come back as readable text;
    a PDF/EPUB/DOCX hit comes back as **FILE FOUND** with its direct download URL,
    so this tool FINDS FILES AND WHOLE DOCUMENTS, not just articles.

    It runs Tlamatini's Googler agent: Google-quality engines first; engines that
    refused this machine recently are skipped while they cool down; alternate
    engines and a real Chrome next; and when EVERY web engine refuses, open
    knowledge sources (Wikipedia, arXiv, Hacker News, GitHub, OpenAlex, the
    Internet Archive). Results that do not match the query are discarded, and the
    first line of the answer always says which source answered.

    `query` accepts the FULL Google search-operator ("dork") language. Composing a
    precise dork instead of plain keywords is the single biggest quality lever you
    have: it is the difference between ten pages ABOUT a book and the book itself.

    ══ THE FIVE SYNTAX RULES (breaking any one silently disables the filter) ══
      1. NO space after the colon.  filetype:pdf  ✔     filetype: pdf  ✘ (filters nothing)
      2. Exact phrases in "double quotes".
      3. OR must be UPPERCASE. Lowercase "or" is ignored as a stop word.
      4. Parenthesise alternatives: (filetype:epub OR filetype:pdf)
      5. Exclude with a hyphen and NO space: -review    ✘ - review

    ══ FINDING FILES, BOOKS AND DOCUMENTS (start here) ══
    Google indexes PDF and EPUB natively, so `filetype:` is the highest-signal filter.
      "exact title" filetype:epub
      "exact title" filetype:pdf
      "exact title" "author name" filetype:epub
      intitle:"exact title" filetype:pdf
      "exact title" (filetype:epub OR filetype:pdf)      ← catches either format
      "filename.pdf"                                     ← hunt an exact filename
    Other types: docx, pptx, xlsx, txt, rtf, csv, json, xml, mobi, azw3, ps, rtf.

    PREFER SOURCES THAT LAWFULLY PUBLISH COMPLETE WORKS. For books that means the
    public-domain / open-licence libraries — and for papers, the open-access ones:
      "title" filetype:epub site:gutenberg.org
      "title" filetype:epub site:standardebooks.org
      "title" (filetype:epub OR filetype:pdf) site:archive.org
      "topic" filetype:pdf site:arxiv.org
      "quantum computing" filetype:pdf site:.edu
      "climate report" filetype:pdf site:.gov
    If the user wants a specific in-copyright book, say plainly that you can locate
    legitimate sources (publisher, retailer, library lending, or an open edition) and
    search those, rather than hunting pirated copies.

    ══ NARROWING BY PLACE ══
      site:example.com            one host, or a whole TLD: site:.edu / site:.gov
      -site:scribd.com            drop an aggregator that answers everything
      related:example.com         sites similar to this one
      cache:example.com/page      Google's stored copy

    ══ NARROWING BY WHERE THE WORDS APPEAR ══
      intitle:"user manual"       one word/phrase in the title
      allintitle:annual report    EVERY following word in the title
      inurl:manual                in the URL
      allinurl:docs api
      intext:"exact sentence"     in the body
      allintext:installation guide
      inanchor:download           in the TEXT OF LINKS pointing at the page
      allinanchor:free ebook
      intitle:"index of"          an open directory listing

    ══ NARROWING BY TIME AND NUMBERS ══
      after:2025-01-01            published after a date
      before:2020-01-01
      after:2023-01-01 before:2026-01-01
      2020..2026                  a numeric range (years, prices, model numbers)

    ══ SHAPING THE TERMS ══
      "a" OR "b"                  alternatives (UPPERCASE OR)
      (epub OR mobi OR azw3)
      solar * panel               * is a single-word wildcard
      tesla AROUND(3) battery     the two terms within N words of each other
      -template -sample -slides   remove noise
      define:entropy              a definition
      source:reuters              a publisher (Google News)

    ══ WORKED COMBINATIONS ══
      "machine learning" filetype:pdf -slides -syllabus -worksheet
      intitle:"user manual" filetype:pdf "device model"
      "annual report" filetype:pdf site:.gov after:2025-01-01
      "book title" (filetype:epub OR filetype:pdf) -review -summary -preview
      "research topic" filetype:pdf site:.edu after:2023-01-01 before:2026-01-01

    ══ HOW TO WORK ══
      · Put the exact title/phrase FIRST — Google weights leading terms most.
      · Start SPECIFIC; if a dork returns nothing, drop ONE operator at a time
        (usually site: first, then filetype:) rather than falling back to keywords.
      · A file hunt should ask for MORE results (number_of_results=10): many hits
        will be dead links or the wrong edition.
      · The result URLs are the deliverable. To actually download one, hand the URL
        to the Apirer agent; to read a downloaded PDF, use File-Extractor or
        File-Interpreter.
      · The canvas/pool Googler agent additionally exposes these operators as
        STRUCTURED config fields (filetypes, sites, exclude_sites, preset: book /
        book_public / paper / manual / docs / slides / sheets, around_terms,
        numeric_range …) which build the query for you and cannot get the syntax
        wrong. Use `chat_agent_*` flows or the canvas for that; here, write the
        operators directly into `query`.

    These operators only surface PUBLIC pages Google has already indexed — they do not
    bypass any login, paywall or access control. Whether a located file may be
    downloaded or redistributed is a separate question of copyright and licence.

    Examples of what to pass:
    - "Google Python asyncio tutorial" → query="Python asyncio tutorial"
    - "Find the EPUB of Moby Dick"     → query='"Moby Dick" filetype:epub site:gutenberg.org'
    - "Get me PDFs on transformers"    → query='"transformer architecture" filetype:pdf site:arxiv.org', number_of_results=10
    - "Find the manual for a WF-1000XM5" → query='intitle:"user manual" filetype:pdf "WF-1000XM5"'
    - "Government climate reports 2025" → query='"climate report" filetype:pdf site:.gov after:2025-01-01'

    Input:
    - query: The search query — plain words, or any combination of the operators above.
    - number_of_results: Number of top hits to process (default 5, max 10).

    Reading the answer (its FIRST LINE is the verdict):
    - "Web search for ... via <engine>"  -> real results: use them. If it says
      OPEN KNOWLEDGE SOURCES, tell the user where the results came from.
    - "No results: ..."                  -> the engines answered but found
      nothing: broaden the query (drop one operator at a time).
    - "Error: WEB SEARCH BLOCKED ..."    -> the search engines REFUSED this
      machine (CAPTCHA / bot check). Do NOT retry googler with rephrased
      queries: each retry makes the block last longer. Tell the user, or read
      a URL you already know with chat_agent_crawler / chat_agent_apirer.
    """
    if not query or not str(query).strip():
        return "Error: No search query provided. Please specify what to search for."
    try:
        number_of_results = int(number_of_results)
    except (TypeError, ValueError):
        number_of_results = 5
    number_of_results = max(1, min(number_of_results, 10))
    return _run_googler_agent(str(query).strip(), number_of_results)


@tool
def window_present(title: str) -> str:
    """Check whether a desktop window matching ``title`` is currently visible.

    Fast (<100 ms) yes/no helper for desktop-UI flows. Uses
    ``pyautogui.getWindowsWithTitle`` (case-insensitive substring match)
    to enumerate top-level windows and returns a JSON string with::

        {"present": true/false, "matches": [{"title": ..., "is_active": true/false}, ...]}

    Use this tool — NOT ``chat_agent_image_interpreter`` — when you only need
    to know "is window X open?". It costs <100 ms vs. the 20–30 s vision-LLM
    round-trip and never blocks the multi-turn budget. Good for: confirming
    Notepad opened after `chat_agent_executer`, confirming the window is
    gone after `alt+f4`, checking that a save dialog is or isn't on screen.

    Reserve `chat_agent_image_interpreter` for genuine vision tasks
    (reading text from a screenshot, describing chart contents, OCR).

    Input:
    - title: substring to match against window titles (e.g. "Notepad",
      "Save As", "Untitled"). Case-insensitive. Empty string returns all
      visible windows.
    """
    try:
        import pyautogui
    except Exception as exc:
        return _tool_output({
            "present": False,
            "matches": [],
            "error": f"pyautogui import failed: {exc}",
        })
    try:
        needle = (title or "").strip().lower()
        windows = pyautogui.getAllWindows()
        matches = []
        active_handle = None
        try:
            active = pyautogui.getActiveWindow()
            active_handle = getattr(active, "_hWnd", None) if active else None
        except Exception:
            active_handle = None
        for window in windows:
            window_title = getattr(window, "title", "") or ""
            if not window_title:
                continue
            if needle and needle not in window_title.lower():
                continue
            handle = getattr(window, "_hWnd", None)
            matches.append({
                "title": window_title,
                "is_active": bool(active_handle is not None and handle == active_handle),
            })
        return _tool_output({
            "present": bool(matches),
            "matches": matches[:32],  # cap to avoid flooding the LLM
            "match_count": len(matches),
            "title_query": title,
        })
    except Exception as exc:
        return _tool_output({
            "present": False,
            "matches": [],
            "error": f"window_present failed: {exc}",
        })


#: Seconds without any sign of life before a run is reported as stuck (Angela: three
#: minutes, configurable).  config.json: chat_agent_run_wait_hang_seconds; 0 turns it off.
_RUN_WAIT_HANG_SECONDS = 180
#: Longest total wait for ONE run, however many times it is waited for.
#: config.json: chat_agent_run_wait_max_seconds.
_RUN_WAIT_TOTAL_SECONDS = 1800
#: One wait on an agent that watches something and never finishes by itself.
_RUN_WAIT_WATCHER_SECONDS = 120
_RUN_WAIT_MAX_POLL_SECONDS = 5


#: How often she says that an agent is still working, in the log and in the chat.
_RUN_WAIT_NOTE_SECONDS = 30
#: An agent that has been silent this long is called quiet, not working.
_RUN_WAIT_QUIET_SECONDS = 60
_RUN_PROGRESS_TAIL_BYTES = 65536
#: The lines with which agents count their own work ("Processing image 9/10: ...").
_RUN_PROGRESS_LINES = (
    (re.compile(r"\bProcessing image (\d+)/(\d+):"), "image"),
    (re.compile(r"\bProcessing link (\d+)/(\d+):"), "link"),
    (re.compile(r"--- \[(\d+)/(\d+)\] Processing:"), "file"),
    (re.compile(r"\bFetching result (\d+)/(\d+):"), "result"),
    (re.compile(r"\bChunk (\d+)/(\d+) OK\b"), "part"),
    (re.compile(r"\u25b6\ufe0f? ?(?:Step|Paso) (\d+)/(\d+):"), "step"),
)


def _run_progress(run) -> str:
    """How far the agent's own log says it is, such as "image 9 of 10"; else an empty string."""
    try:
        with open(str(run.logPath), "rb") as handle:
            handle.seek(0, os.SEEK_END)
            handle.seek(max(0, handle.tell() - _RUN_PROGRESS_TAIL_BYTES))
            tail = handle.read().decode("utf-8", "replace")
    except (OSError, ValueError, AttributeError):
        return ""
    # The tail may begin inside a section: then its first marker is an END.
    marker = re.search(r"INI_SECTION_|END_SECTION_", tail)
    found, in_section = "", bool(marker) and marker[0].startswith("END")
    for line in tail.splitlines():
        # The body of a result section is a fetched page or a read file, not the agent's count.
        if "INI_SECTION_" in line:
            in_section = True
        elif "END_SECTION_" in line:
            in_section = False
        elif not in_section:
            for pattern, noun in _RUN_PROGRESS_LINES:
                match = pattern.search(line)
                if match and 1 <= int(match[1]) <= int(match[2]) and int(match[2]) > 1:
                    found = f"{noun} {match[1]} of {match[2]}"
    return found


def _short_time(seconds: float) -> str:
    if seconds < 60:
        return f"{int(seconds)} seconds"
    minutes = int(seconds // 60)
    return "1 minute" if minutes == 1 else f"{minutes} minutes"


def _run_wait_note(run, spec, waited: float) -> str:
    """The line that says what she is waiting for."""
    name = getattr(spec, "display_name", "") or getattr(run, "templateAgentDir", "") or "The agent"
    started = getattr(run, "startedAt", None)
    elapsed = max(waited, (timezone.now() - started).total_seconds()) if started else waited
    watch = run_liveness.watch_for(run, runs_a_script=getattr(spec, "runs_a_script", False))
    quiet = watch.quiet_seconds if _run_wait_limits(spec)[0] else 0
    if quiet >= _RUN_WAIT_QUIET_SECONDS:
        return f"{name} has been quiet for {_short_time(quiet)}. I'm still waiting for it."
    done = _run_progress(run)
    if done:
        return f"{name} is still working: {done}, {_short_time(elapsed)} so far."
    return f"{name} is still working, {_short_time(elapsed)} so far."


def _show_run_wait(text: str) -> None:
    """Put the line in this user's page; an empty text removes it. Never raises."""
    from .self_healing import notify_progress
    notify_progress(get_request_state("cancel_user_id"), text)


class _RunWaitNotes:
    """While she waits for an agent: one line every 30 seconds, in the log and in the chat."""

    def __init__(self, spec):
        import time as _time
        self._clock, self._spec = _time.monotonic, spec
        self._started, self._next, self._shown = self._clock(), None, False

    @staticmethod
    def _first_after(run) -> int:
        """An agent that already works for a while is named at once, not after another 30 seconds."""
        try:
            age = (timezone.now() - run.startedAt).total_seconds()
        except Exception:
            age = 0
        return 0 if age >= _RUN_WAIT_NOTE_SECONDS else _RUN_WAIT_NOTE_SECONDS

    def tick(self, run) -> None:
        """Call it on every look at the agent; a long wait must never look like a hang."""
        waited = self._clock() - self._started
        if self._next is None:
            self._next = self._first_after(run)
        if waited < self._next:
            return
        self._next += _RUN_WAIT_NOTE_SECONDS
        self._shown = True
        try:
            note = _run_wait_note(run, self._spec, waited)
            logger.info("[RUN-WAIT] %s", note)
            _show_run_wait(note)
        except Exception as exc:
            logger.warning("[RUN-WAIT] could not say that the agent is still working: %s", exc)

    def clear(self) -> None:
        if self._shown:
            _show_run_wait("")


class _CommandWaitNotes:
    """The same line for a command that the chat runs directly, without an agent."""

    def __init__(self, watch):
        import time as _time
        self._clock, self._watch = _time.monotonic, watch
        self._started, self._next, self._shown = self._clock(), _RUN_WAIT_NOTE_SECONDS, False

    def waited(self) -> float:
        return self._clock() - self._started

    def tick(self) -> None:
        waited = self.waited()
        # Most commands end at once, so the first look comes after five seconds.
        quiet = self._watch.silent_seconds() if waited >= 5 else 0
        if waited < self._next:
            return
        self._next += _RUN_WAIT_NOTE_SECONDS
        self._shown = True
        if quiet >= _RUN_WAIT_QUIET_SECONDS:
            note = f"The command has been quiet for {_short_time(quiet)}. I'm still waiting for it."
        else:
            note = f"The command is still working, {_short_time(waited)} so far."
        try:
            logger.info("[RUN-WAIT] %s", note)
            _show_run_wait(note)
        except Exception as exc:
            logger.warning("[RUN-WAIT] could not say that the command is still working: %s", exc)

    def clear(self) -> None:
        if self._shown:
            _show_run_wait("")


def _run_wait_limits(spec) -> tuple:
    """``(hang_seconds, total_seconds)`` for this agent; 0 = no hang check."""
    hang = get_int_config_value("chat_agent_run_wait_hang_seconds", _RUN_WAIT_HANG_SECONDS, minimum=0)
    total = get_int_config_value("chat_agent_run_wait_max_seconds", _RUN_WAIT_TOTAL_SECONDS, minimum=1)
    if getattr(spec, "runs_until_stopped", False) or getattr(spec, "quiet_while_waiting", False):
        hang = 0
    return hang, total


def _wrapped_spec_for_run(run):
    """The registry entry of the agent behind this run, or None."""
    template_dir = str(getattr(run, "templateAgentDir", "") or "")
    for candidate in WRAPPED_CHAT_AGENT_SPECS:
        if candidate.template_dir == template_dir:
            return candidate
    return None


def _run_wait_interruption() -> str:
    """``cancelled`` / ``steer`` when the user wants attention now, else an empty string."""
    if _googler_search_cancelled():
        return "cancelled"
    try:
        from . import steering
        box = steering.get_box(get_request_state("cancel_user_id"))
        # Without steps nobody reads the message before the answer, so there is no hurry.
        if box is not None and box.reads_at_steps and box.pending():
            return "steer"
    except Exception:
        pass
    return ""


def _run_gave_up(run, spec) -> str:
    """Look at an unfinished run: ``no_sign_of_life`` / ``total_limit``, or an empty string."""
    hang_seconds, total_seconds = _run_wait_limits(spec)
    watch = run_liveness.watch_for(run, runs_a_script=getattr(spec, "runs_a_script", False))
    silent = watch.silent_seconds(getattr(run, "pid", None), limit=hang_seconds,
                                  request=get_request_state("cancel_run_epoch"))
    if hang_seconds and silent >= hang_seconds:
        return "no_sign_of_life"
    return "total_limit" if watch.waited_seconds >= total_seconds else ""


def _run_wait_blocker(run, spec) -> str:
    """Why this wait must end although the run has not finished, or an empty string."""
    return _run_wait_interruption() or _run_gave_up(run, spec)


def _unfinished_run_message(run, spec, ended: str) -> str:
    """What the model must do about a run that is still open."""
    name = getattr(spec, "display_name", "") or getattr(run, "templateAgentDir", "") or "The agent"
    not_read = "It has NOT finished: never describe a result you have not read."
    if ended == "no_sign_of_life":
        return (
            f"{name} looks STUCK: for {_run_wait_limits(spec)[0]} seconds it used no processor, moved no data, wrote "
            "nothing to its log, and no local model was working for it. Stop waiting for it and do not "
            f"launch it again. Tell the user plainly that {name} looks stuck and that it is still open, and "
            "show the last lines of log_excerpt. Call chat_agent_run_stop only if the user asks you to stop "
            f"it. {not_read}"
        )
    if ended == "total_limit":
        return (
            f"{name} is still working, but this run has reached the longest total wait. Do not wait for it "
            "again now. Tell the user that it is still running and that they can ask you for its result "
            f"later. {not_read}"
        )
    if ended == "cancelled":
        return f"The user pressed Cancel. {name} was left running. {not_read}"
    if ended == "steer":
        return (
            f"The user wrote to you while you waited, so the wait ended. Read that message first. {name} is "
            f"still running; wait for it again if its result is still needed. {not_read}"
        )
    if getattr(spec, "runs_until_stopped", False):
        return (
            f"{name} watches until it is stopped, so it never finishes by itself. log_excerpt shows what it "
            "has seen so far. Call chat_agent_run_stop when it is no longer needed."
        )
    return (
        f"{name} is still running. Call chat_agent_run_wait with this run_id and WITHOUT max_seconds: it "
        f"returns as soon as the agent finishes. {not_read}"
    )


def _judge_run_payload(payload: dict, spec) -> None:
    """Add the agent's own report and the verdict to a run payload. Never raises.

    The launch, the wait and every later look at a run judge it here, so a row
    of the Exec Report shows how the run ENDED, not how it started.
    """
    try:
        if spec is not None:
            _maybe_promote_section_fields_to_payload(payload, spec)
        agent_verdict.reconcile_payload_verdict(payload)
    except Exception as exc:  # noqa: BLE001 - a verdict must never break the call
        logger.warning("[RUN-VERDICT] could not judge run %s: %s", payload.get("run_id"), exc)


def _work_not_done_message(payload: dict, spec) -> str:
    """What the model reads when an agent ended normally without a good result."""
    return (
        f"{getattr(spec, 'display_name', '') or 'The agent'} finished, but not with a good result: "
        f"{payload.get('verdict_reason') or 'see log_excerpt'}. Read log_excerpt for the cause. "
        "Correct the request before you call the tool again, or tell the user what is missing. "
        "Never tell the user that it worked."
    )


def look_at_chat_agent_run(run_id: str):
    """The judged payload of a run as it is NOW, or None when there is no such run."""
    run = get_chat_agent_run(_normalize_run_id(run_id))
    if run is None:
        return None
    payload = serialize_chat_agent_run(run, include_log_excerpt=True)
    _finish_run_payload(payload, run)
    return payload


def _finish_run_payload(payload: dict, run) -> None:
    """Verdict and advice for a caller that looked at a run after its launch."""
    _note_unfinished_run(payload, run)
    spec = _wrapped_spec_for_run(run)
    _judge_run_payload(payload, spec)
    if (str(payload.get("process_status") or "").lower() == "completed"
            and payload.get("verdict") == "failed"
            and getattr(spec, "template_dir", "") != "torrenter"):
        payload["message"] = _work_not_done_message(payload, spec)


def _note_unfinished_run(payload: dict, run) -> None:
    """Tell a caller that only LOOKED at a running agent what to do about it."""
    if str(getattr(run, "status", "") or "").lower() not in RUNNING_STATUSES:
        return
    spec = _wrapped_spec_for_run(run)
    ended = _run_gave_up(run, spec)
    if ended:
        payload["wait_ended"] = ended
    payload["message"] = _unfinished_run_message(run, spec, ended)


@tool
def chat_agent_run_wait(run_id: str, max_seconds: int = 0, poll_interval_seconds: int = 2) -> str:
    """Wait until a chat-agent run FINISHES, then return its final result.

    Use this for every wrapped chat-agent that returned ``status="running"``.
    ONE call is enough: it returns as soon as the agent finishes, however long
    the agent needs. Never loop ``chat_agent_run_status`` for this.

    DO NOT PASS ``max_seconds`` unless the user named a time limit. Agents that
    use a local model often need several minutes.

    The wait also ends by itself when the agent shows no sign of life (it looks
    stuck), when the user presses Cancel or writes to you, and after the longest
    total wait. Then ``status`` is still ``"running"``: read ``message``, it says
    what to do, and never describe a result you have not read.

    Input:
    - run_id: full run_id or short prefix returned by the launching tool.
    - max_seconds: ONLY a limit the user named, in seconds. Leave it out otherwise.
    - poll_interval_seconds: how often to look (default 2, at most 5).
    """
    normalized = _normalize_run_id(run_id)
    run = get_chat_agent_run(normalized)
    if run is None:
        return _tool_output({
            "status": "error",
            "message": f"Wrapped chat-agent run '{normalized}' was not found.",
        })
    try:
        asked_seconds = max(0, int(max_seconds or 0))
    except (TypeError, ValueError):
        asked_seconds = 0
    try:
        poll_s = max(1, min(int(poll_interval_seconds), _RUN_WAIT_MAX_POLL_SECONDS))
    except (TypeError, ValueError):
        poll_s = 2
    spec = _wrapped_spec_for_run(run)
    hang_seconds, total_seconds = _run_wait_limits(spec)
    if not asked_seconds and getattr(spec, "runs_until_stopped", False):
        asked_seconds = _RUN_WAIT_WATCHER_SECONDS
    import time as _time
    started = _time.monotonic()
    ended = "finished"
    notes = _RunWaitNotes(spec)
    while True:
        # Ask the OPERATING SYSTEM whether the child is alive -- do NOT merely
        # re-read the DB row. Nothing writes ChatAgentRun.status while a child
        # runs; only reconcile_chat_agent_run() ever polls the process and
        # updates it. The old `run.refresh_from_db()` therefore re-read a stale
        # "running" on every tick, so this tool could NEVER return early and
        # ALWAYS burned the full max_seconds. Measured live 2026-09-12:
        # Whisperer produced its transcript in 13 s and Tlamatini still sat
        # blocked here for the full 300 s, then stamped finishedAt at the
        # moment the wait gave up -- making the delay invisible in the record.
        # Break on NOT-IN RUNNING_STATUSES ({"created", "running"}), not on
        # != "running": a run still in "created" has not finished either, and
        # the old comparison reported it as done the instant it was polled.
        run = reconcile_chat_agent_run(run)
        if str(run.status or "").lower() not in RUNNING_STATUSES:
            break
        ended = _run_wait_blocker(run, spec)
        if ended:
            break
        if asked_seconds and _time.monotonic() - started >= asked_seconds:
            ended = "time_limit"
            break
        ended = "finished"
        notes.tick(run)
        _time.sleep(poll_s)
    waited = _time.monotonic() - started
    notes.clear()
    logger.info("[RUN-WAIT] run %s (%s): %s after %.0f s (hang check %s s, longest total wait %s s)",
                getattr(run, "runId", normalized), getattr(spec, "template_dir", "?"), ended, waited,
                hang_seconds, total_seconds)
    payload = serialize_chat_agent_run(run, include_log_excerpt=True)
    payload["waited_seconds"] = int(round(waited))
    payload["wait_ended"] = ended
    if ended == "finished":
        run_liveness.forget(run)
    else:
        payload["message"] = _unfinished_run_message(run, spec, ended)
    _judge_run_payload(payload, spec)
    if (ended == "finished" and str(run.status or "").lower() == "completed"
            and payload.get("verdict") == "failed"
            and getattr(spec, "template_dir", "") != "torrenter"):
        payload["message"] = _work_not_done_message(payload, spec)
    return _tool_output(payload)


def tool_gate_table():
    """ONE table of every built-in tool and the rows that gate it (Angela, 2026-10-02).

    ``[(tool_key, agent_display, build), ...]`` in binding order.  ``tool_key``
    is the Tool row's description lower-cased (its ``tool_<key>_status`` gate);
    ``agent_display`` is the Agent row that must ALSO be on (None when the Tool
    row alone gates it); ``build()`` returns the LangChain tool.
    ``get_mcp_tools`` and the Compact-mode cost labels read the SAME table, so
    what a Configure dialog says a row costs is what that row really binds.
    """
    from .interactor.tool import build_tool as build_interactor_tool
    table = [
        ('interactor', None, build_interactor_tool),
        ('current-time', None, lambda: get_current_time),
        # Direct @tool agents are gated by BOTH their Tool flag AND their Agent row
        # (Configure Agents) - disabling the canvas agent (Pythonxer / Executer /
        # Googler) hides its direct tool too, consistent with the wrapped-agent gate.
        ('execute-file', 'Pythonxer', lambda: execute_file),
        ('execute-command', 'Executer', lambda: execute_command),
        ('view-image', None, lambda: launch_view_image),
        ('opus-analyze-image', None, lambda: opus_analyze_image),
        ('qwen-analyze-image', None, lambda: qwen_analyze_image),
        # The seeded row is "Monitor-Netstat".  The gate used to read a key no row
        # ever wrote ("execute-netstat"), so that checkbox never reached the tool
        # and Compact mode could never switch it off.
        ('monitor-netstat', None, lambda: execute_netstat),
        ('unzip-file', None, lambda: unzip_file),
        ('decompile-java', None, lambda: decompile_java),
        ('agent-parametrizer', None, lambda: agent_parametrizer),
        ('agent-starter', None, lambda: agent_starter),
        ('agent-stopper', None, lambda: agent_stopper),
        ('agent-stat-getter', None, lambda: agent_stat_getter),
        ('chat-agent-run-list', None, lambda: chat_agent_run_list),
        ('chat-agent-run-status', None, lambda: chat_agent_run_status),
        ('chat-agent-run-log', None, lambda: chat_agent_run_log),
        ('chat-agent-run-stop', None, lambda: chat_agent_run_stop),
        ('chat-agent-run-wait', None, lambda: chat_agent_run_wait),
        ('window-present', None, lambda: window_present),
        ('googler', 'Googler', lambda: googler),
    ]
    for spec in WRAPPED_CHAT_AGENT_SPECS:
        # A wrapped chat-agent is bound for the LLM ONLY when BOTH gates are
        # enabled:
        #   1. its wrapper Tool row  - "Chat-Agent-<Name>" in Configure Mcps/Tools
        #      (tool_<desc>_status), and
        #   2. its Agent row         - "<Name>" in Configure Agents
        #      (agent_<display>_status).
        # Disabling EITHER makes the agent INVISIBLE to the LLM (it will report
        # the agent as unknown / nonexistent).  Outside Compact mode both gates
        # FAIL OPEN - a missing row defaults to 'enabled' - so a spec whose
        # display_name maps to no Agent row, or that has no Tool row, is only
        # hidden by an EXPLICIT disable, never by accident.
        table.append((str(spec.tool_description).lower(), agent_row_name(spec),
                      lambda s=spec: _build_wrapped_chat_agent_tool(s)))

    # ── ACPX runtime tools ──────────────────────────────────────────────────
    # Each tool is independently toggleable through the existing pattern.
    try:
        from .acpx import (
            acp_spawn,
            acp_send,
            acp_send_and_wait,
            acp_kill,
            acp_doctor,
            acp_transcript,
            acp_session_status,
            acp_list_sessions,
            acp_relay,
            list_acp_agents,
            invoke_skill,
            list_skills,
        )
        for key, acpx_tool in (
            ('acpx-spawn', acp_spawn),
            ('acpx-send', acp_send),
            ('acpx-send-and-wait', acp_send_and_wait),
            ('acpx-kill', acp_kill),
            ('acpx-doctor', acp_doctor),
            ('acpx-transcript', acp_transcript),
            ('acpx-session-status', acp_session_status),
            ('acpx-list-sessions', acp_list_sessions),
            ('acpx-relay', acp_relay),
            ('acpx-list-agents', list_acp_agents),
            ('acpx-invoke-skill', invoke_skill),
            ('acpx-list-skills', list_skills),
        ):
            table.append((key, None, lambda t=acpx_tool: t))
    except Exception:
        # Never let an ACPX import error block tool initialization. Log only.
        logger.exception("[ACPX] failed to register tools")
    return table


def _compact_mode_active():
    """Is the Compact-mode switch ON?  (agent/compact_mode.py; fail-open OFF)."""
    try:
        flag = global_state.get_state('compact_mode_active', None)
        if flag is None:
            from . import compact_mode
            return compact_mode.is_active()
        return bool(flag)
    except Exception:
        return False


def get_mcp_tools(ignore_gates=False):
    """
    Returns a list of all tools available to the MCP.
    NOTE: File operations (read_file, list_files, search_files) are handled by FileSearchRAGChain,
    not by any of the tools below. The unified agent should rely on the context provided by FileSearchRAGChain.

    ``ignore_gates=True`` returns EVERY built-in tool regardless of the
    Configure rows (no External MCP tools) - what "everything activated"
    costs, which decides whether Compact mode is locked ON.

    In Compact mode (Angela, 2026-10-02) a gate with NO row reads DISABLED
    instead of enabled: Compact mode binds exactly what the user ticked.
    """
    from .compact_mode import ALWAYS_ON_TOOLS
    missing = 'disabled' if (not ignore_gates and _compact_mode_active()) else 'enabled'

    def _on(key):
        return ignore_gates or global_state.get_state(key, missing) == 'enabled'

    tools = []
    for tool_key, agent_display, build in tool_gate_table():
        # Tlamatini-Controller is always bound: no row and no mode can hide it.
        if tool_key not in ALWAYS_ON_TOOLS:
            if not _on(_tool_status_key(tool_key)):
                continue
            if agent_display and not _on(_agent_status_key(agent_display)):
                continue
        try:
            tools.append(build())
        except Exception:
            logger.exception("[tools] failed to build the %s tool", tool_key)

    # ── External MCP servers (config-driven catalog, max 5 active) ────────
    # Tools exposed by the user's activated external MCP servers (declared
    # in external_mcps.json, managed via the External ▸ MCPs menu). Lazy +
    # cached; only the active ≤5 servers are ever connected. Fully
    # defensive — get_external_mcp_tools() never raises.
    try:
        if not ignore_gates:
            from .external_mcp_manager import get_external_mcp_tools
            tools.extend(get_external_mcp_tools())
    except Exception:
        logger.exception("[ExternalMCP] failed to register external MCP tools")

    return tools
