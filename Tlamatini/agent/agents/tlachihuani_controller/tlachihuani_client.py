# ═══════════════════════════════════════════════════════════════════════════════
#   ✦  T L A M A T I N I  ✦   —   "one who knows"
#
#   Created by  Angela López Mendoza   ·   @angelahack1
#   Developer · Architect · Creator of Tlamatini
# ═══════════════════════════════════════════════════════════════════════════════
#   Tlamatini Author Banner — do not remove (releases scrub the name automatically)
"""How Tlachihuani-Controller reaches Tlachihuani on this computer.

Two ways in, always in this order:

* **The door**, ``Tlachihuani.Control.exe --api``: one JSON question, one JSON answer. It
  describes itself, so whatever it lists can be used here without changing this file.
* **What Tlachihuani 1.x already offers without the door**: its Windows services, HandGI's own
  pipe, the programs that open its windows, and files that are only ever read.

Only fixed programs of the installed Tlachihuani and System32's ``sc.exe`` are started. No caller
can name a program, a process or a service. Nothing here edits a file of Tlachihuani, and a
computer key is never read, only counted.
"""

import ctypes
import glob
import hashlib
import json
import os
import re
import struct
import subprocess
import time
import winreg
from ctypes import wintypes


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

SERVICES = {
    "tlachihuani": ("Tlachihuani", "Tlachihuani"),
    "jobs": ("Tlachihuani.Jobs", "Torrenter (Jobs)"),
    "remote-controller": ("Tlachihuani.RemoteController", "Remote-Controller"),
}
PROGRAMS = {
    "control": "Control/Tlachihuani.Control.exe", "xt": "Tray/Tlachihuani.Tray.exe",
    "handgi": "HandGI/Tlachihuani.HandGI.exe", "rc": "RCServer/Tlachihuani.RC.Server.exe",
}
CONTROL_NAME = "Tlachihuani.Control.exe"
ENV_CONTROL = "TLACHIHUANI_CONTROL_EXE"     # a development build of the door, for tests
ENV_XT = "TLACHIHUANI_TRAY_EXE"             # a development build of XT, for the same tests
MAX_BYTES = 65536
_KEY = re.compile(r"xrc_[A-Za-z0-9_\-]{4,}")
_MAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_SID = re.compile(r"\bS-1-5-21-[\d-]{10,}")


class ClientError(Exception):
    """A refusal with a code the flow can read, a sentence for the person and what to do next."""

    def __init__(self, code, message, next_step=""):
        super().__init__(message)
        self.code, self.next_step = code, next_step


def private(text):
    """The same text without computer keys, email addresses or account numbers of Windows."""
    return _SID.sub("<account>", _MAIL.sub("<email>", _KEY.sub("xrc_…", str(text))))


# ── the installation ───────────────────────────────────────────────────────────

def _registry(path, name):
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            return str(winreg.QueryValueEx(key, name)[0])
    except OSError:
        return ""


def installation():
    """{'folder', 'version'} of the installed Tlachihuani, or None."""
    root = _registry(r"SOFTWARE\Microsoft\Windows\CurrentVersion", "ProgramFilesDir") or r"C:\Program Files"
    folder = os.path.join(root, "XAIHT", "Tlachihuani")
    if not os.path.isfile(os.path.join(folder, *PROGRAMS["xt"].split("/"))):
        return None
    return {"folder": folder, "version": _registry(r"Software\XAIHT\Tlachihuani", "Version")}


def program(name):
    """The full path of one of Tlachihuani's own programs. A link to somewhere else is refused."""
    custom = os.path.abspath((os.environ.get(ENV_XT) or "").strip() or ".") if name == "xt" else ""
    if os.path.basename(custom).lower() == "tlachihuani.tray.exe" and os.path.isfile(custom):
        return custom
    found = installation()
    if not found:
        raise ClientError("not_installed", "Tlachihuani is not installed on this computer.",
                          "Download Tlachihuani from github.com/XAIHT/Tlachihuani/releases and run Installer.exe.")
    path = os.path.join(found["folder"], *PROGRAMS[name].split("/"))
    if not os.path.isfile(path) or os.path.normcase(os.path.realpath(path)) != os.path.normcase(path):
        raise ClientError("not_installed", f"This Tlachihuani has no {os.path.basename(path)}.",
                          "Install the latest Tlachihuani again; it keeps your settings.")
    return path


def user_folder():
    custom = (os.environ.get("TLACHIHUANI_USER_DIR") or "").strip()
    return os.path.abspath(custom) if custom else os.path.join(os.environ.get("LOCALAPPDATA", ""), "XAIHT", "Tlachihuani")


def _scope():
    custom = (os.environ.get("TLACHIHUANI_USER_DIR") or "").strip()
    return "" if not custom else "." + hashlib.sha256(os.path.abspath(custom).upper().encode("utf-8")).digest()[:6].hex().upper()


def _quiet(command, text=None, timeout=15.0):
    """Run one fixed program without a window and return (exit code, output)."""
    try:
        done = _run_bounded(command, input=text, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=timeout, creationflags=subprocess.CREATE_NO_WINDOW, check=False)
    except subprocess.TimeoutExpired:
        raise ClientError("timeout", f"{os.path.basename(command[0])} did not answer within {timeout:.0f} seconds.") from None
    except OSError as exc:
        raise ClientError("failed", f"Windows could not run {os.path.basename(command[0])}: {exc}.") from None
    return done.returncode, done.stdout or ""


def _launch(command):
    """Open one of Tlachihuani's windows so that it goes on when this agent ends."""
    try:
        subprocess.Popen(command, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, cwd=os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32"),
                         creationflags=subprocess.CREATE_NO_WINDOW | 0x01000000)  # CREATE_BREAKAWAY_FROM_JOB
    except OSError as exc:
        if getattr(exc, "winerror", 0) == 5:
            raise ClientError("person_needed", "I am running inside a flow that ends every program it opened, so this window "
                              "would close with the flow.", "Open it yourself from XT.") from None
        raise ClientError("failed", f"Windows could not open {os.path.basename(command[0])}: {exc}.") from None


def _until(check, seconds, pause=0.3):
    """Wait for *check* to give a value, looking again every *pause* seconds."""
    limit = time.monotonic() + seconds
    while True:
        value = check()
        if value or time.monotonic() >= limit:
            return value
        time.sleep(pause)


# ── the door ───────────────────────────────────────────────────────────────────

class Door:
    """Tlachihuani.Control.exe --api. ``ready()`` is False for a Tlachihuani that has no door yet."""

    def __init__(self, language="en", origin="flow"):
        self.language, self.origin, self._ready = language, origin, None
        self.version = self.catalog = ""

    def _path(self):
        custom = (os.environ.get(ENV_CONTROL) or "").strip()
        if custom:
            if os.path.basename(custom).lower() != CONTROL_NAME.lower() or not os.path.isfile(custom):
                raise ClientError("not_installed", f"{ENV_CONTROL} does not name {CONTROL_NAME}.")
            return os.path.abspath(custom)
        return program("control")

    def _ask(self, ability, args, timeout, check_only=False):
        request_id = os.urandom(8).hex()
        text = json.dumps({"api": 1, "request_id": request_id, "ability": ability, "args": args, "origin": self.origin,
                           "language": self.language, "check_only": bool(check_only)}, ensure_ascii=True)
        if len(text) > MAX_BYTES:
            raise ClientError("refused", "This request is larger than Tlachihuani accepts (64 KB).")
        _code, output = _quiet([self._path(), "--api"], text + "\n", timeout)
        try:
            reply = json.loads(output) if len(output.encode("utf-8")) <= 4 * MAX_BYTES else None
        except ValueError:
            reply = None
        return reply if isinstance(reply, dict) and reply.get("api") == 1 and reply.get("request_id") == request_id else None

    def ready(self):
        if self._ready is None:
            try:
                reply = self._ask("describe", {"part": "about"}, 15.0)
            except ClientError as exc:
                if exc.code != "not_installed":
                    raise
                reply = None
            self._ready = bool(reply and reply.get("ok"))
            if self._ready:
                self.version, self.catalog = str(reply.get("tlachihuani") or ""), str(reply.get("catalog") or "")
        return self._ready

    def call(self, ability, args, timeout=60.0, check_only=False):
        reply = self._ask(ability, args, timeout, check_only)
        if reply is None:
            raise ClientError("failed", "Tlachihuani gave an answer I cannot read.")
        if not reply.get("ok"):
            error = reply.get("error") if isinstance(reply.get("error"), dict) else {}
            raise ClientError(str(error.get("code") or "failed"), private(error.get("message") or "Tlachihuani refused this step."),
                              private(error.get("next_step") or ""))
        result = reply.get("result")
        result = result if isinstance(result, dict) else {"value": result}
        result["changed"] = bool(reply.get("changed", result.get("changed")))
        return result

    def describe(self, bundled):
        """The ability list of the Tlachihuani that is installed now, page by page."""
        described = dict(bundled)
        for part in ("abilities", "lists"):
            page, items = 0, {}
            while True:
                answer = self.call("describe", {"part": part, "page": page}, 30.0)
                for key, value in answer.items():
                    if isinstance(value, list):
                        items.setdefault(key, []).extend(value)
                    elif isinstance(value, dict):
                        items[key] = value
                page = answer.get("next_page")
                if not isinstance(page, int) or page <= 0 or page > 50:
                    break
            described.update(items)
        described["tlachihuani"], described["fingerprint"] = self.version, self.catalog
        return described


# ── Windows: services and windows ──────────────────────────────────────────────

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)


def service_state(part):
    """running, stopped, starting, stopping, or missing."""
    import psutil
    try:
        state = psutil.win_service_get(SERVICES[part][0]).status()
    except psutil.NoSuchProcess:
        return "missing"
    except (psutil.AccessDenied, OSError):
        return "unknown"
    return {"start_pending": "starting", "stop_pending": "stopping", "continue_pending": "starting"}.get(state, state)


def change_service(part, verb, timeout):
    """Start, stop or restart one service and return the state Windows reports afterwards."""
    before = service_state(part)
    label = SERVICES[part][1]
    if before == "missing":
        program("control")      # says plainly that Tlachihuani is not installed, when that is why
        raise ClientError("not_installed", f"{label} is not installed as a Windows service.",
                          "Install the latest Tlachihuani again; it keeps your settings.")
    if before == {"start": "running", "stop": "stopped"}.get(verb):
        return before, False
    wanted = "stopped" if verb == "stop" else "running"
    if part == "tlachihuani":
        code, output = _quiet([program("control"), verb], timeout=max(timeout, 40.0))
        if code:
            try:
                error = json.loads(output).get("error") or {}
            except (ValueError, AttributeError):
                error = {}
            raise ClientError("refused" if error.get("code") == "access_denied" else "failed",
                              str(error.get("message") or f"{label} did not {verb}."), _NOT_OPERATOR if code == 4 else "")
    else:
        sc = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "sc.exe")
        for one in (("stop", "start") if verb == "restart" else (verb,)):
            goal = "stopped" if one == "stop" else "running"
            if service_state(part) == goal:
                continue
            code, output = _quiet([sc, one, SERVICES[part][0]], timeout=30.0)
            if code == 5:
                raise ClientError("refused", f"This Windows account cannot {one} {label}.", _NOT_OPERATOR)
            if code not in (0, 1056, 1062):
                raise ClientError("failed", f"Windows did not {one} {label} (code {code}).", "Read the log: read log 40")
            if not _until(lambda goal=goal: service_state(part) == goal, timeout):
                raise ClientError("timeout", f"{label} is still {service_state(part)} after {timeout:.0f} seconds.", "Read the log: read log 40")
    after = _until(lambda: service_state(part) == wanted and wanted, 5.0) or service_state(part)
    if after != wanted:
        raise ClientError("failed", f"{label} is {after}, not {wanted}.", "Read the log: read log 40")
    return after, True


_NOT_OPERATOR = ("Only the Windows account that installed Tlachihuani can start and stop its services. "
                 "Sign in with that account, or use XT there.")


def _named(kind, name):
    """True while the named mutex or event of an open Tlachihuani window exists."""
    opener = getattr(_kernel32, f"Open{kind}W")
    opener.restype = wintypes.HANDLE
    handle = opener(0x00100000, False, name + _scope())
    if handle:
        _kernel32.CloseHandle(wintypes.HANDLE(handle))
    return bool(handle)


def xt_running():
    return _named("Mutex", r"Local\XAIHT.Tlachihuani.Tray.v1")


def flow_pills_running():
    return _named("Mutex", r"Local\XAIHT.Tlachihuani.FlowPills.v1")


def open_xt(arguments, running, seconds=20.0):
    """Open one of XT's own windows, or bring it forward."""
    was_open = running()
    _launch([program("xt"), *arguments])
    if not _until(running, seconds):
        raise ClientError("timeout", "XT did not open in time.", "Open it from the Start menu: Tlachihuani.")
    return was_open


def close_flow_pills(seconds):
    """Ask Flow Pills to stop its flows and close, as XT's Stop button does."""
    _kernel32.OpenEventW.restype = wintypes.HANDLE
    handle = _kernel32.OpenEventW(0x0002, False, r"Local\XAIHT.Tlachihuani.FlowPills.Stop.v1" + _scope())
    if not handle:
        raise ClientError("not_running", "Flow Pills is not open.")
    _kernel32.SetEvent(wintypes.HANDLE(handle))
    _kernel32.CloseHandle(wintypes.HANDLE(handle))
    if not _until(lambda: not flow_pills_running(), max(seconds, 45.0), 0.5):
        raise ClientError("timeout", "Flow Pills is still closing its flows.")


# ── HandGI's own pipe ──────────────────────────────────────────────────────────

def _record(path, name):
    """The live process that a Tlachihuani record names, or None. A stale record is ignored."""
    import psutil
    try:
        if not 0 < os.path.getsize(path) <= 4096:
            return None
        with open(path, "r", encoding="utf-8") as handle:
            record = json.load(handle)
        process = psutil.Process(int(record["pid"]))
        image = process.exe()
        created = int(record["created"]) / 10_000_000 - 11644473600
        same = (os.path.normcase(image) == os.path.normcase(str(record["image"]))
                and os.path.basename(image).lower() == name.lower() and abs(process.create_time() - created) < 2)
    except (OSError, ValueError, KeyError, TypeError, psutil.Error):
        return None
    found = installation()
    trusted = bool(os.environ.get(ENV_CONTROL)) or bool(
        found and os.path.normcase(image).startswith(os.path.normcase(found["folder"]) + os.sep))
    return record if same and trusted else None


def handgi_process():
    return _record(os.path.join(user_folder(), "HandGI", "service.json"), "Tlachihuani.HandGI.exe")


def _user_sid():
    token, size, text = wintypes.HANDLE(), wintypes.DWORD(), wintypes.LPWSTR()
    _kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    if not _advapi32.OpenProcessToken(wintypes.HANDLE(_kernel32.GetCurrentProcess()), 0x0008, ctypes.byref(token)):
        raise ClientError("failed", "Windows did not say which account this is.")
    try:
        _advapi32.GetTokenInformation(token, 1, None, 0, ctypes.byref(size))
        buffer = ctypes.create_string_buffer(size.value)
        if not _advapi32.GetTokenInformation(token, 1, buffer, size, ctypes.byref(size)):
            raise ClientError("failed", "Windows did not say which account this is.")
        _advapi32.ConvertSidToStringSidW.argtypes = (ctypes.c_void_p, ctypes.POINTER(wintypes.LPWSTR))
        _advapi32.ConvertSidToStringSidW(ctypes.cast(buffer, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.byref(text))
        sid = text.value
        _kernel32.LocalFree(ctypes.cast(text, ctypes.c_void_p))
        return sid
    finally:
        _kernel32.CloseHandle(token)


def ask_handgi(op, page=None, seconds=8.0):
    """One question to the running HandGI: status, arm, disarm, show or stop."""
    record = handgi_process()
    if not record:
        raise ClientError("not_running", "HandGI is not running.", "Say 'start handgi'. It turns the camera on.")
    session = wintypes.DWORD()
    _kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(session))
    name = rf"\\.\pipe\XAIHT.Tlachihuani.HandGI.v1{_scope()}.{_user_sid()}.{session.value}"
    limit = time.monotonic() + seconds
    _kernel32.CreateFileW.restype = wintypes.HANDLE
    invalid = wintypes.HANDLE(-1).value
    while True:
        # Identification only: not even the server of this pipe may act with this account.
        handle = _kernel32.CreateFileW(name, 0x12019B, 0, None, 3, 0x00100000 | 0x00010000, None)
        if handle not in (None, invalid):
            break
        if time.monotonic() >= limit:
            raise ClientError("timeout", "HandGI did not answer.", "If it stays like this, say 'restart handgi'.")
        time.sleep(0.05)
    handle = wintypes.HANDLE(handle)
    try:
        server = wintypes.ULONG()
        if not _kernel32.GetNamedPipeServerProcessId(handle, ctypes.byref(server)) or server.value != record["pid"]:
            raise ClientError("refused", "Another program is answering in HandGI's place, so I asked nothing.")
        body = json.dumps({"op": op, **({"page": page} if page else {})}).encode("utf-8")
        _write(handle, struct.pack("<i", len(body)) + body)
        length = struct.unpack("<i", _read(handle, 4, limit))[0]
        if not 0 < length <= MAX_BYTES:
            raise ClientError("failed", "HandGI gave an answer I cannot read.")
        reply = json.loads(_read(handle, length, limit).decode("utf-8"))
        _write(handle, b"\x06")
    except ValueError:
        raise ClientError("failed", "HandGI gave an answer I cannot read.") from None
    finally:
        _kernel32.CloseHandle(handle)
    if not isinstance(reply, dict) or reply.get("ok") is False:
        raise ClientError("refused", str((reply or {}).get("message") or "HandGI refused this step."))
    return reply


def _write(handle, data):
    done = wintypes.DWORD()
    if not _kernel32.WriteFile(handle, data, len(data), ctypes.byref(done), None) or done.value != len(data):
        raise ClientError("failed", "HandGI closed the connection.")


def _read(handle, count, limit):
    data = b""
    while len(data) < count:
        waiting = wintypes.DWORD()
        if not _kernel32.PeekNamedPipe(handle, None, 0, None, ctypes.byref(waiting), None):
            raise ClientError("failed", "HandGI closed the connection.")
        if not waiting.value:
            if time.monotonic() >= limit:
                raise ClientError("timeout", "HandGI did not answer in time.")
            time.sleep(0.02)
            continue
        buffer, done = ctypes.create_string_buffer(min(count - len(data), waiting.value)), wintypes.DWORD()
        if not _kernel32.ReadFile(handle, buffer, len(buffer), ctypes.byref(done), None):
            raise ClientError("failed", "HandGI closed the connection.")
        data += buffer.raw[:done.value]
    return data


def start_handgi(page=None, seconds=20.0):
    """Start HandGI, which turns the camera on, and wait until it answers."""
    if not handgi_process():
        _launch([program("handgi"), "--service", *(["--show", page] if page else [])])
        if not _until(handgi_process, seconds):
            raise ClientError("timeout", "HandGI did not start in time.", "Look in XT → Services… → See log.")
        return _until(_answering, seconds) or {}, True
    return ask_handgi("show", page) if page else ask_handgi("status"), False


def _answering():
    try:
        return ask_handgi("status", seconds=2.0)
    except ClientError:
        return None


def stop_handgi(seconds):
    if not handgi_process():
        return False
    ask_handgi("stop")
    if not _until(lambda: not handgi_process(), max(seconds, 10.0)):
        raise ClientError("timeout", "HandGI is still closing.", "If it stays open, use Services… → Runtime → HandGI → Stop in XT.")
    return True


# ── Remote-Controller, only questions ──────────────────────────────────────────

_RC_QUESTIONS = ("status", "accounts", "devices", "pending-enrollments", "configuration")


def ask_rc(op):
    """One of the questions above to the Remote-Controller service. It is never asked to change anything."""
    if op not in _RC_QUESTIONS:
        raise ClientError("refused", "Remote-Controller cannot be changed from here.")
    if service_state("remote-controller") != "running":
        program("rc")
        raise ClientError("not_running", "Remote-Controller is stopped.", "Say 'start remote-controller'.")
    _code, output = _quiet([program("rc"), "--control"], json.dumps({"op": op}) + "\n", 15.0)
    try:
        reply = json.loads(output)
    except ValueError:
        reply = None
    if not isinstance(reply, dict):
        raise ClientError("failed", "Remote-Controller gave an answer I cannot read.")
    error = reply.get("error")
    if isinstance(error, dict):
        raise ClientError("refused" if error.get("code") == "forbidden" else "failed", str(error.get("message") or "Remote-Controller refused."))
    return reply


# ── files that are only read ───────────────────────────────────────────────────

def read_json(path, limit=1024 * 1024):
    try:
        if os.path.getsize(path) > limit:
            return None
        with open(path, "r", encoding="utf-8-sig") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def saved_links():
    """How many xaiht.org accounts XT keeps. The keys are encrypted and are not looked at."""
    link = read_json(os.path.join(user_folder(), "xaiht-link.json"))
    if not isinstance(link, dict):
        return 0
    others = link.get("others")
    return (1 if link.get("key") else 0) + (len(others) if isinstance(others, list) else 0)


_LOG_LINE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\S*\s+\S+\s+(TRACE|INFO|WARN|ERROR)\s+(\S+)\s+\[[^\]]*\]\s+(.*)$")


def log_lines(words="", megabytes=8):
    """The readable lines at the end of Tlachihuani's log: when, how serious, which part and what."""
    path = os.path.join(user_folder(), "Tlachihuani.log")
    try:
        with open(path, "rb") as handle:
            handle.seek(0, os.SEEK_END)
            handle.seek(max(0, handle.tell() - megabytes * 1024 * 1024))
            text = handle.read().decode("utf-8", errors="replace")
    except OSError:
        return []
    found = []
    for line in text.splitlines():
        match = _LOG_LINE.match(line)
        if match and match[2] != "TRACE" and (not words or words.lower() in line.lower()):
            found.append((match[1], match[2], match[3], private(match[4])))
    return found


def finished_runs(count=20):
    """The latest flow runs as Flow Pills wrote them, newest first."""
    folders = sorted(glob.glob(os.path.join(glob.escape(os.path.join(user_folder(), "FlowPills", "runs")), "*-*-*")), reverse=True)
    runs = []
    for folder in folders[:count]:
        summary = read_json(os.path.join(folder, "run.json"))
        if isinstance(summary, dict):
            runs.append({**summary, "folder": folder})
    return runs
