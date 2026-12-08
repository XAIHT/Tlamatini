# Tlamatini Author Banner — Angela López Mendoza · @angelahack1
"""Application-owned setup transcripts, including for windowed executables."""
from datetime import datetime
import os
from pathlib import Path
import re
import sys
import threading
import uuid

LOG_PATH = None
PRODUCT_NAME = "Tlamatini"


def outside_user_profiles(path):
    """Resolve links before accepting setup storage outside Windows profiles."""
    try:
        candidate = Path(path)
        if not candidate.is_absolute():
            return False
        candidate = candidate.resolve()
        roots = [Path.home(), Path(os.environ.get("SystemDrive", "C:") + "/Users")]
        if os.environ.get("USERPROFILE"):
            roots.append(Path(os.environ["USERPROFILE"]))
        if sys.platform == "win32":
            import winreg
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                    r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList") as key:
                    profile_root = winreg.QueryValueEx(key, "ProfilesDirectory")[0]
                    roots.append(Path(os.path.expandvars(profile_root)))
                    for index in range(winreg.QueryInfoKey(key)[0]):
                        try:
                            with winreg.OpenKey(key, winreg.EnumKey(key, index)) as profile:
                                image = winreg.QueryValueEx(profile, "ProfileImagePath")[0]
                                roots.append(Path(os.path.expandvars(image)))
                        except OSError:
                            continue
            except OSError:
                pass
        return not any(candidate.is_relative_to(root.resolve()) for root in roots
                       if root.is_absolute())
    except (OSError, RuntimeError, ValueError):
        return False


def _log_directories():
    common = Path(os.environ.get("PROGRAMDATA") or
                  os.environ.get("SystemDrive", "C:") + "/ProgramData")
    yield common / "XAIHT" / PRODUCT_NAME / "SetupLogs"
    if getattr(sys, "frozen", False):
        # Keep a removal log outside the installation tree being removed.
        yield Path(sys.executable).parent.parent / (PRODUCT_NAME + "-SetupLogs")
    else:
        yield Path(__file__).parent / "artifacts" / "setup-logs"


def _open_log(operation):
    label = re.sub(r"[^A-Za-z0-9_-]", "_", str(operation))[:48] or "setup"
    filename = (f"{datetime.now():%Y%m%d-%H%M%S-%f}-{label}-"
                f"{os.getpid()}-{uuid.uuid4().hex[:8]}.log")
    for folder in _log_directories():
        if not outside_user_profiles(folder):
            continue
        try:
            folder.mkdir(parents=True, exist_ok=True)
            if not outside_user_profiles(folder):
                continue
            path = folder / filename
            return path, path.open("x", encoding="utf-8", buffering=1)
        except OSError:
            continue
    return None, None  # Logging must never prevent recovery or removal.


def registry_context(phase):
    """Log only setup ownership and hive identity, never user configuration."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        from ctypes import wintypes
        import json
        import winreg
        native = ctypes.WinDLL("ntdll")
        native.NtQueryKey.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
                                     wintypes.ULONG, ctypes.POINTER(wintypes.ULONG)]
        native.NtQueryKey.restype = wintypes.LONG
        def key_name(handle):
            size = wintypes.ULONG()
            native.NtQueryKey(wintypes.HANDLE(int(handle)), 3, None, 0, ctypes.byref(size))
            if not 4 <= size.value <= 65536:
                return "unavailable"
            buffer = ctypes.create_string_buffer(size.value)
            code = native.NtQueryKey(wintypes.HANDLE(int(handle)), 3, buffer, size.value, ctypes.byref(size))
            if code:
                return f"unavailable ({code})"
            length = int.from_bytes(buffer.raw[:4], "little")
            return buffer.raw[4:4+length].decode("utf-16le")
        data = {"phase": phase, "pid": os.getpid(), "thread": threading.get_native_id()}
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Software") as current:
            data["current_user_hive"] = key_name(current)
        path = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Tlamatini"
        data["registry_reads"] = []
        for selected in (path, path.rsplit("\\", 1)[0], r"Software\Classes\Tlamatini.FlowFile"):
            for view in (0, winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
                row = {"path": selected, "view": view}
                try:
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, selected, 0, winreg.KEY_READ | view) as key:
                        row["native_key"] = key_name(key)
                        if selected == path:
                            row["owner"] = winreg.QueryValueEx(key, "InstallLocation")[0]
                except OSError as exc:
                    row["error"] = {"type": type(exc).__name__, "winerror": exc.winerror, "message": str(exc)}
                data["registry_reads"].append(row)
        print("WINDOWS REGISTRY CONTEXT: " + json.dumps(data, ensure_ascii=True), flush=True)
    except Exception as exc:
        print(f"WINDOWS REGISTRY CONTEXT unavailable: {type(exc).__name__}: {exc}", flush=True)


def configure(operation):
    global LOG_PATH
    path, stream = _open_log(operation)
    LOG_PATH = path
    if stream is None:
        return
    lock = threading.RLock()

    class Transcript:
        encoding = "utf-8"
        def __init__(self, console):
            self.console = console
        def write(self, text):
            with lock:
                try:
                    stream.write(text)
                except OSError:
                    pass
                if self.console is not None:
                    self.console.write(text)
            return len(text)
        def flush(self):
            with lock:
                try:
                    stream.flush()
                except OSError:
                    pass
                if self.console is not None:
                    self.console.flush()
        def isatty(self):
            return bool(self.console is not None and self.console.isatty())

    sys.stdout = Transcript(sys.stdout)
    sys.stderr = Transcript(sys.stderr)
    LOG_PATH = path
    print(f"Tlamatini {operation} | {datetime.now().isoformat(timespec='seconds')} | PID {os.getpid()}", flush=True)
    registry_context("client startup")


def result_detail(detail):
    return detail + (f"\n\nSetup log:\n{LOG_PATH}" if LOG_PATH else "")


# ─── Plain-language causes: what a person reads, never a bare number ─────────
EXPLAIN_TEXT = {
    "nothing": "Setup stopped without reporting a reason.",
    "memory": "The computer ran out of memory while setup was working. Close other programs and try again.",
    "package": ("The installation package (pkg.zip) is damaged or incomplete. Extract the release again, "
                "completely, and keep pkg.zip next to the installer."),
    "timeout": "A Windows helper did not finish in time, so setup stopped it.",
    "unreadable": ("A file setup needed is damaged or is not valid text. Extract the release again; if it "
                   "happens again, the setup log has the details."),
    "internal": "Setup stopped because of an internal error. The setup log has the technical details.",
    "a_file": "a file setup needed",
    "busy": "{path} is open in another program{owners}. Close that program and try again.",
    "busy_owners": ": {owners}",
    "full": ("The disk is full: drive {drive} has only {free} free. Free some space or choose another "
             "drive, then try again."),
    "full_unknown": "The disk is full. Free some space or choose another drive, then try again.",
    "too_long": ("A path is too long for Windows ({length} characters; Windows’ limit is 260): {path}. "
                 "Choose a shorter installation folder."),
    "missing": "Windows could not find {path}. It may have been moved or deleted while setup was running.",
    "missing_folder": ("Windows could not find the folder of {path}. It may have been moved or deleted "
                       "while setup was running."),
    "denied": ("Windows refused access to {path}. This account may not be allowed to change it, or a program "
               "(antivirus, or Windows Security’s Controlled folder access) is blocking it."),
    "read_only": ("{path} is marked read-only, so Windows would not let setup change it. Clear the "
                  "“Read-only” box in the file’s Properties, then try again."),
    "denied_passed": ("Windows refused access to {path} for a moment, but the file can be changed again now: "
                      "another program, often an antivirus scan, was holding it briefly. Try again."),
    "no_drive": "The drive of {path} is not available.",
    "write_protected": "The drive of {path} is write-protected.",
    "not_ready": "The drive of {path} is not ready (it may have been removed or disconnected).",
    "disk_error": ("The disk reported an error while reading or writing {path}. The drive may be failing; "
                   "check it with Windows’ error checking (chkdsk), then try again."),
    "network": "The network location of {path} cannot be reached.",
    "exists": "{path} already exists and could not be replaced.",
    "invalid_name": "{path} is not a valid file or folder name on Windows.",
    "not_empty": "The folder {path} is not empty, so it could not be removed.",
    "threat": "Windows Security blocked {path} because it considers the file a possible threat.",
    "not_folder": "{path} is a file where setup expected a folder.",
    "is_folder": "{path} is a folder where setup expected a file.",
    "policy": "A Windows security policy (Smart App Control or Application Control) blocked {path}.",
    "resources": ("Windows ran out of memory or system resources while setup was working. Close other "
                  "programs and try again."),
    "windows_said": "Windows reported: {message}",
    "windows_said_path": "Windows reported: {message} ({path})",
    "windows_silent": "Windows stopped this step without saying why.",
    "windows_silent_path": "Windows stopped this step on {path} without saying why.",
    "plain_error": "{message}",
    "plain_error_path": "{message}: {path}",
}


def human_size(count):
    """1536 -> "1.5 KB": sizes people can compare at a glance."""
    value = float(max(count, 0))
    for unit in ("bytes", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{int(value):,} {unit}" if unit == "bytes" else f"{value:,.1f} {unit}"
        value /= 1024
    return f"{value:,.1f} GB"


def _free_bytes(path):
    import shutil
    try:
        probe = os.path.abspath(path)
        while not os.path.exists(probe):
            parent = os.path.dirname(probe)
            if parent == probe:
                return None
            probe = parent
        return shutil.disk_usage(probe).free
    except (OSError, ValueError):
        return None


def _windows_message(code):
    try:
        import ctypes
        message = " ".join(ctypes.FormatError(code).split())
    except Exception:
        return ""
    return "" if not message or message.startswith("<") else message


_INTERNAL_ERRORS = (AssertionError, AttributeError, ImportError, IndexError,
                    KeyError, NameError, TypeError, UnboundLocalError)
_WINDOWS_ERROR_KEYS = {
    2: "missing", 3: "missing_folder", 5: "denied", 15: "no_drive", 19: "write_protected",
    21: "not_ready", 23: "disk_error", 53: "network", 64: "network", 67: "network",
    80: "exists", 123: "invalid_name", 145: "not_empty", 161: "invalid_name", 183: "exists",
    225: "threat", 226: "threat", 267: "not_folder", 1117: "disk_error", 1260: "policy",
    1392: "disk_error", 1450: "resources", 1455: "resources", 4551: "policy",
}


def _access_problem(path):
    """Ask Windows why it refused an existing file: returns (text key, owners).

    Python reports a file that another program holds open with the same
    "Permission denied" as a real permission problem, so the window must not
    guess. Restart Manager names the program holding the file; an open probe
    for reading and writing (it reads and writes nothing) tells "in use" from
    "read-only". (None, "") means Windows gave no better answer, and the
    general sentence stays.
    """
    try:
        if sys.platform != "win32" or not os.path.isfile(path):
            return None, ""
    except (OSError, TypeError, ValueError):
        return None, ""
    try:
        from setup_windows import file_lock_description
        owners = file_lock_description(path)
    except Exception:
        owners = ""
    if owners:
        return "busy", owners
    try:
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                                         wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        kernel32.CreateFileW.restype = wintypes.HANDLE
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.GetFileAttributesW.argtypes = [wintypes.LPCWSTR]
        kernel32.GetFileAttributesW.restype = wintypes.DWORD
        # GENERIC_READ | GENERIC_WRITE, shared with everyone, OPEN_EXISTING:
        # the file is opened and closed again, nothing is read or written.
        handle = kernel32.CreateFileW(os.fspath(path), 0xC0000000, 0x7, None, 3, 0x80, None)
        if handle not in (None, wintypes.HANDLE(-1).value):
            kernel32.CloseHandle(handle)
            return "denied_passed", ""
        error = ctypes.get_last_error()
        attributes = kernel32.GetFileAttributesW(os.fspath(path))
    except Exception:
        return None, ""
    if error in (32, 33):
        return "busy", ""
    if error == 5 and attributes != 0xFFFFFFFF and attributes & 0x1:
        return "read_only", ""
    return None, ""


def explain(exc):
    """What went wrong, in words a person can act on: never a bare error number.

    The exception type, the Windows code and the traceback still go to the
    setup log; the window shows only this explanation.
    """
    if exc is None:
        return EXPLAIN_TEXT["nothing"]
    if isinstance(exc, MemoryError):
        return EXPLAIN_TEXT["memory"]
    kind = type(exc)
    if (kind.__name__ in ("BadZipFile", "BadZipfile", "LargeZipFile")
            or kind.__module__ == "zlib" or isinstance(exc, EOFError)):
        return EXPLAIN_TEXT["package"]
    if kind.__name__ == "TimeoutExpired":
        return EXPLAIN_TEXT["timeout"]
    if isinstance(exc, UnicodeError) or kind.__name__ == "JSONDecodeError":
        return EXPLAIN_TEXT["unreadable"]
    if isinstance(exc, OSError):
        return _explain_os_error(exc)
    if isinstance(exc, _INTERNAL_ERRORS):
        return EXPLAIN_TEXT["internal"]
    return str(exc).strip() or EXPLAIN_TEXT["internal"]


def _explain_os_error(exc):
    import errno
    winerror = getattr(exc, "winerror", None)
    code = exc.errno
    path = exc.filename
    if isinstance(path, bytes):
        path = os.fsdecode(path)
    path = str(path) if path else ""
    shown = f"“{path}”" if path else EXPLAIN_TEXT["a_file"]
    if winerror is None and code is None:
        # Setup's own sentence (for example from retry_file_access): already human.
        return str(exc).strip() or EXPLAIN_TEXT["internal"]
    if winerror in (32, 33):
        owners = ""
        if path:
            try:
                from setup_windows import file_lock_description
                owners = file_lock_description(path)
            except Exception:
                owners = ""
        tail = EXPLAIN_TEXT["busy_owners"].format(owners=owners) if owners else ""
        return EXPLAIN_TEXT["busy"].format(path=shown, owners=tail)
    if winerror in (39, 112) or code == errno.ENOSPC:
        free = _free_bytes(path) if path else None
        drive = os.path.splitdrive(os.path.abspath(path))[0] if path else ""
        if free is not None and drive:
            return EXPLAIN_TEXT["full"].format(drive=drive, free=human_size(free))
        return EXPLAIN_TEXT["full_unknown"]
    if winerror == 206 or code == errno.ENAMETOOLONG:
        return EXPLAIN_TEXT["too_long"].format(length=len(path), path=shown)
    if path and isinstance(exc, PermissionError) and winerror in (None, 5):
        # Python reports a file another program holds open with the same
        # "Permission denied" as a real permission problem: ask Windows which.
        problem, owners = _access_problem(path)
        if problem == "busy":
            tail = EXPLAIN_TEXT["busy_owners"].format(owners=owners) if owners else ""
            return EXPLAIN_TEXT["busy"].format(path=shown, owners=tail)
        if problem:
            return EXPLAIN_TEXT[problem].format(path=shown)
    if winerror in _WINDOWS_ERROR_KEYS:
        return EXPLAIN_TEXT[_WINDOWS_ERROR_KEYS[winerror]].format(path=shown)
    for kind, key in ((PermissionError, "denied"), (FileNotFoundError, "missing"),
                      (FileExistsError, "exists"), (NotADirectoryError, "not_folder"),
                      (IsADirectoryError, "is_folder")):
        if isinstance(exc, kind):
            return EXPLAIN_TEXT[key].format(path=shown)
    if winerror:
        message = _windows_message(winerror)
        if message:
            return EXPLAIN_TEXT["windows_said_path" if path else "windows_said"].format(
                message=message, path=shown)
        return EXPLAIN_TEXT["windows_silent_path" if path else "windows_silent"].format(path=shown)
    if code:
        return EXPLAIN_TEXT["plain_error_path" if path else "plain_error"].format(
            message=os.strerror(code), path=shown)
    return str(exc).strip() or EXPLAIN_TEXT["internal"]


def fatal_message(title, text, *, show=True):
    """Last resort when the setup window itself cannot open: a plain Windows dialog."""
    print(f"FATAL {title}: {text}", flush=True)
    if not show or sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, result_detail(text), title, 0x10 | 0x10000)
    except Exception:
        pass
