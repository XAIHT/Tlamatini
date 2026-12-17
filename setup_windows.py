# Tlamatini Author Banner — Angela López Mendoza · @angelahack1
"""Small, explicitly scoped Windows setup primitives; no application imports."""
import base64
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import uuid

from setup_logging import outside_user_profiles


def file_lock_description(path):
    """Ask Restart Manager who holds this file; never close another program."""
    if sys.platform != "win32":
        return ""
    class UniqueProcess(ctypes.Structure):
        _fields_ = [("pid", wintypes.DWORD), ("started", wintypes.FILETIME)]
    class ProcessInfo(ctypes.Structure):
        _fields_ = [("process", UniqueProcess), ("name", wintypes.WCHAR * 256),
                    ("service", wintypes.WCHAR * 64), ("kind", wintypes.DWORD),
                    ("status", wintypes.ULONG), ("session", wintypes.DWORD),
                    ("restartable", wintypes.BOOL)]
    session = wintypes.DWORD()
    manager = ctypes.WinDLL("Rstrtmgr")
    if manager.RmStartSession(ctypes.byref(session), 0, ctypes.create_unicode_buffer(33)):
        return ""
    try:
        paths = (wintypes.LPCWSTR * 1)(os.fspath(path))
        if manager.RmRegisterResources(session, 1, paths, 0, None, 0, None):
            return ""
        needed, count, reason = wintypes.UINT(), wintypes.UINT(), wintypes.DWORD()
        for _ in range(3):
            rows = (ProcessInfo * count.value)() if count.value else None
            result = manager.RmGetList(session, ctypes.byref(needed), ctypes.byref(count), rows, ctypes.byref(reason))
            if result == 0:
                return ", ".join(f"{row.name or 'Process'} (PID {row.process.pid})" for row in (rows or ())[:count.value])
            if result != 234 or needed.value > 1024:
                break
            count.value = needed.value
        return ""
    except OSError:
        return ""
    finally:
        manager.RmEndSession(session)


class WindowsSnapshot:
    """Restore product keys and selected shared values, never UserChoice."""
    TREES = (
        r"Software\Classes\Tlamatini.FlowFile",
        r"Software\Classes\Tlamatini.PromptFlowFile",
        r"Software\Classes\SystemAgent.FlowFile",
        r"Software\Tlamatini\FlowCapabilities",
        r"Software\Tlamatini\FileTypes",
        r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Tlamatini",
    )
    VALUES = [(r"Software\RegisteredApplications", "TlamatiniFlows")] + [
        (r"Software\XAIHT\Tlamatini", name) for name in (
            "InstallLocation", "AgentsRoot", "SourceAgentsRoot", "AgentManifestPath", "Version", "AgentCatalogVersion")
    ] + [(rf"Software\Classes\{ext}", "") for ext in (".flw", ".fpmt")] + [
        (prefix+rf"\{ext}\OpenWithProgids", prog)
        for prefix in (r"Software\Classes", r"Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts")
        for ext, prog in ((".flw", "Tlamatini.FlowFile"), (".flw", "SystemAgent.FlowFile"), (".fpmt", "Tlamatini.PromptFlowFile"))
    ]

    def __init__(self, folder):
        self.folder = Path(folder)

    @staticmethod
    def desktop_shortcut():
        # CSIDL_DESKTOPDIRECTORY respects redirected / OneDrive desktops.
        buffer = ctypes.create_unicode_buffer(32768)
        result = ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buffer)
        if result != 0 or not buffer.value:
            raise RuntimeError("Windows could not resolve the Desktop folder")
        return Path(buffer.value) / "Tlamatini.lnk"

    @staticmethod
    def _encode(value, kind):
        return {"type": kind, "binary": isinstance(value, bytes),
                "value": base64.b64encode(value).decode("ascii") if isinstance(value, bytes) else value}

    @staticmethod
    def _read_value(path, name):
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
                return WindowsSnapshot._encode(*winreg.QueryValueEx(key, name))
        except FileNotFoundError:
            return None

    @staticmethod
    def _tree(path):
        import winreg
        result = {}
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
                subkeys, values, _ = winreg.QueryInfoKey(key)
                result[""] = {name: WindowsSnapshot._encode(value, kind)
                              for name, value, kind in (winreg.EnumValue(key, i) for i in range(values))}
                children = [winreg.EnumKey(key, i) for i in range(subkeys)]
            for child in children:
                for suffix, values in WindowsSnapshot._tree(path+"\\"+child).items():
                    result[child+("\\"+suffix if suffix else "")] = values
        except FileNotFoundError:
            pass
        return result

    def capture(self):
        from setup_recovery import atomic_json
        shortcut = self.desktop_shortcut()
        data = {"trees": {path: self._tree(path) for path in self.TREES},
                "values": [[path, name, self._read_value(path, name)] for path, name in self.VALUES],
                "shortcut": shortcut.is_file()}
        if data["shortcut"]:
            shutil.copy2(shortcut, self.folder / "desktop.lnk")
        atomic_json(self.folder / "windows.json", data)

    @staticmethod
    def _set(path, name, record):
        import winreg
        if record is None:
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as key:
                    winreg.DeleteValue(key, name)
            except FileNotFoundError:
                pass
            WindowsSnapshot._remove_empty(path)
        else:
            value = base64.b64decode(record["value"]) if record["binary"] else record["value"]
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as key:
                winreg.SetValueEx(key, name, 0, record["type"], value)

    @staticmethod
    def _remove_empty(path):
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
                children, values, _ = winreg.QueryInfoKey(key)
            if not children and not values:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path)
        except FileNotFoundError:
            pass

    def restore(self):
        data = json.loads((self.folder / "windows.json").read_text(encoding="utf-8"))
        if set(data["trees"]) != set(self.TREES):
            raise RuntimeError("Recovery registry scope differs from the product allowlist")
        if [(p, n) for p, n, _ in data["values"]] != self.VALUES:
            raise RuntimeError("Recovery registry values differ from the product allowlist")
        for path, before in data["trees"].items():
            current = self._tree(path)
            for suffix in set(before) | set(current):
                if any(part in (".", "..", "") for part in suffix.split("\\")) and suffix:
                    raise RuntimeError("Unsafe registry recovery suffix")
                full = path + ("\\"+suffix if suffix else "")
                wanted = before.get(suffix, {})
                for name in set(wanted) | set(current.get(suffix, {})):
                    self._set(full, name, wanted.get(name))
            for suffix in sorted(set(current)-set(before), key=len, reverse=True):
                self._remove_empty(path+("\\"+suffix if suffix else ""))
        for path, name, record in data["values"]:
            self._set(path, name, record)
        shortcut = self.desktop_shortcut()
        if data["shortcut"]:
            shutil.copy2(self.folder / "desktop.lnk", shortcut)
        elif shortcut.is_file():
            shortcut.unlink()
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)


# ── Shortcuts written by Windows' own Shell Link object ─────────────────────
# The installer used to make its shortcuts with CreateShortcut.ps1, pointed at
# conhost.exe with Tlamatini.exe as the argument. Locked-down machines broke
# that twice: security tools stop conhost.exe from starting a program in a
# user folder (D:\devenv\...), and Constrained Language Mode stops the
# PowerShell, Script Host and COM calls the script needs. Explorer's "Create
# shortcut" kept working, because it simply points at the program. These
# functions do exactly that through IShellLinkW, so no PowerShell, no Script
# Host and no conhost.exe take part.
class _GUID(ctypes.Structure):
    _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]


def _guid(text):
    return _GUID.from_buffer_copy(uuid.UUID(text).bytes_le)


_CLSID_SHELL_LINK = "00021401-0000-0000-C000-000000000046"
_IID_SHELL_LINK_W = "000214F9-0000-0000-C000-000000000046"
_IID_PERSIST_FILE = "0000010B-0000-0000-C000-000000000046"
_RPC_E_CHANGED_MODE = -2147417850  # COM already set up differently on this thread


def _com_method(pointer, index, *argtypes, restype=ctypes.HRESULT):
    """Method number ``index`` of a COM object; a failing HRESULT raises OSError."""
    vtable = ctypes.cast(pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    function = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)(vtable[index])
    return lambda *args: function(pointer, *args)


def _shell_link(work):
    """Run ``work(shell_link, persist_file)`` on a fresh ShellLink object."""
    if sys.platform != "win32":
        raise OSError("Windows shortcuts can only be written on Windows")
    ole32 = ctypes.WinDLL("ole32")
    ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wintypes.DWORD]
    ole32.CoInitializeEx.restype = ctypes.c_long
    ole32.CoUninitialize.argtypes = []
    ole32.CoUninitialize.restype = None
    ole32.CoCreateInstance.argtypes = [ctypes.POINTER(_GUID), ctypes.c_void_p, wintypes.DWORD,
                                       ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p)]
    ole32.CoCreateInstance.restype = ctypes.HRESULT
    started = ole32.CoInitializeEx(None, 0x2)  # COINIT_APARTMENTTHREADED
    if started < 0 and started != _RPC_E_CHANGED_MODE:
        raise OSError(f"Windows could not start COM for the shortcut (HRESULT 0x{started & 0xFFFFFFFF:08X})")
    link, persist = ctypes.c_void_p(), ctypes.c_void_p()
    try:
        ole32.CoCreateInstance(ctypes.byref(_guid(_CLSID_SHELL_LINK)), None, 0x1,  # CLSCTX_INPROC_SERVER
                               ctypes.byref(_guid(_IID_SHELL_LINK_W)), ctypes.byref(link))
        _com_method(link, 0, ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p))(
            ctypes.byref(_guid(_IID_PERSIST_FILE)), ctypes.byref(persist))
        return work(link, persist)
    finally:
        for pointer in (persist, link):
            if pointer.value:
                _com_method(pointer, 2, restype=ctypes.c_ulong)()  # Release
        if started in (0, 1):  # S_OK / S_FALSE: this call owns one CoInitialize
            ole32.CoUninitialize()


def read_shell_link(path):
    """Return (target, arguments, working_directory) of an existing .lnk file."""
    def work(link, persist):
        _com_method(persist, 5, ctypes.c_wchar_p, wintypes.DWORD)(os.fspath(path), 0)  # Load, STGM_READ
        values = []
        for index, extra in ((3, (ctypes.c_void_p, wintypes.DWORD)), (10, ()), (8, ())):
            buffer = ctypes.create_unicode_buffer(32768)
            types = (ctypes.c_wchar_p, ctypes.c_int) + tuple(t for t in extra)
            args = (buffer, len(buffer)) + ((None, 0) if extra else ())
            _com_method(link, index, *types)(*args)  # GetPath / GetArguments / GetWorkingDirectory
            values.append(buffer.value)
        return tuple(values)
    return _shell_link(work)


def create_shell_link(path, target, *, working_directory, icon=None, description=""):
    """Write a shortcut that starts ``target`` directly, then read it back to prove it."""
    path, target = Path(path), os.path.abspath(target)
    working_directory = os.path.abspath(working_directory)

    def work(link, persist):
        text = ctypes.c_wchar_p
        _com_method(link, 20, text)(target)                     # SetPath
        _com_method(link, 11, text)("")                         # SetArguments
        _com_method(link, 9, text)(working_directory)           # SetWorkingDirectory
        _com_method(link, 7, text)(description)                 # SetDescription
        _com_method(link, 15, ctypes.c_int)(1)                  # SetShowCmd: SW_SHOWNORMAL
        _com_method(link, 17, text, ctypes.c_int)(os.path.abspath(icon or target), 0)  # SetIconLocation
        _com_method(persist, 6, text, wintypes.BOOL)(os.fspath(path), True)            # Save
    _shell_link(work)
    saved_target, saved_arguments, saved_folder = read_shell_link(path)
    if (os.path.normcase(saved_target) != os.path.normcase(target) or saved_arguments
            or os.path.normcase(saved_folder) != os.path.normcase(working_directory)):
        raise OSError(f"Windows saved a different shortcut than requested: {path}")
    return path


def create_app_shortcuts(install_dir, exe_name, link_name, description):
    """Desktop and install-folder shortcuts that open the program like Explorer's own."""
    install_dir = os.path.abspath(install_dir)
    exe = os.path.join(install_dir, exe_name)
    if not os.path.isfile(exe):
        raise FileNotFoundError(f"{exe_name} not found at {exe}")
    icon = os.path.join(install_dir, "Tlamatini.ico")
    icon = icon if os.path.isfile(icon) else exe
    desktop = WindowsSnapshot.desktop_shortcut().parent / link_name
    made = [create_shell_link(link, exe, working_directory=install_dir, icon=icon, description=description)
            for link in (desktop, Path(install_dir) / link_name)]
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)  # SHCNE_ASSOCCHANGED: refresh icons
    return made


class HelperJob:
    """Kill only this helper's process tree when its bounded lifetime ends."""
    def __init__(self):
        class IO(ctypes.Structure):
            _fields_ = [(name, ctypes.c_ulonglong) for name in (
                "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]
        class Basic(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
                        ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                        ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                        ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]
        class Extended(ctypes.Structure):
            _fields_ = [("BasicLimitInformation", Basic), ("IoInfo", IO),
                        ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                        ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
        self.kernel.CreateJobObjectW.restype = ctypes.c_void_p
        self.kernel.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        self.kernel.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        self.kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        self.handle = self.kernel.CreateJobObjectW(None, None)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())
        limits = Extended()
        limits.BasicLimitInformation.LimitFlags = 0x2000  # KILL_ON_JOB_CLOSE, no breakaway
        if not self.kernel.SetInformationJobObject(self.handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
            self.close()
            raise ctypes.WinError(ctypes.get_last_error())

    def assign(self, process):
        if not self.kernel.AssignProcessToJobObject(self.handle, int(process._handle)):
            raise ctypes.WinError(ctypes.get_last_error())

    def close(self):
        if self.handle:
            self.kernel.CloseHandle(self.handle)
            self.handle = None


def run_powershell(script, *, env=None, timeout=120):
    """No interactive prompts, bounded child-process job, no product console flash.

    The visible product wizard owns helper status. Only frozen windowed clients
    suppress an extra helper console; source development calls inherit their
    verified visible console. Neither branch targets unrelated processes.
    """
    script = Path(script).resolve(strict=True)
    executable = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    scratch_root = (script.parent / "Temp" / ".setup-helpers").resolve()
    if not outside_user_profiles(scratch_root):
        raise RuntimeError("Setup helper scratch must be outside Windows user profiles: " + str(scratch_root))
    scratch_root.mkdir(parents=True, exist_ok=True)
    scratch = tempfile.TemporaryDirectory(prefix="helper-", dir=scratch_root)
    child_env = dict(os.environ if env is None else env)
    for name in ("TEMP", "TMP", "TMPDIR", "TLAMATINI_TEMP"):
        child_env[name] = scratch.name
    child_env["PSModuleAnalysisCachePath"] = str(Path(scratch.name) / "ModuleAnalysisCache")
    job = None
    process = None
    try:
        job = HelperJob()
        # The helper cannot start its script (or spawn descendants) before it
        # belongs to the job. Quoting is PowerShell literal-string quoting.
        quoted = str(script).replace("'", "''")
        # Constrained Language Mode (AppLocker / WDAC computers) forbids the
        # [Console] calls, so the gate reads the token from $input (stdin, in
        # every language mode; it blocks until the installer writes it) and in
        # CLM reports a failure on stdout, which run_powershell also shows.
        # Never mix in [Console]::ReadLine(): once a -File script mentions
        # $input, PowerShell hands stdin to $input and ReadLine gets nothing.
        gate = ("$tlmFull = $ExecutionContext.SessionState.LanguageMode -eq 'FullLanguage'; "
                "$tlmReady = @($input)[0]; "
                "if ($tlmReady -ne 'TLAMATINI_SETUP_READY') { exit 125 }; "
                "$ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'; "
                "if ($tlmFull) { [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false) }; "
                "$global:LASTEXITCODE = 0; try { & '" + quoted + "'; "
                "if (-not $?) { exit 1 }; exit $LASTEXITCODE } catch { "
                "if ($tlmFull) { [Console]::Error.WriteLine($_.Exception.Message) } "
                "else { Write-Output $_.Exception.Message }; exit 1 }")
        # -EncodedCommand serializes Write-Host records as CLIXML on stderr
        # even with -OutputFormat Text. A private -File launcher uses plain text.
        launcher = Path(scratch.name) / "invoke.ps1"
        launcher.write_text(gate, encoding="utf-8-sig")
        process = subprocess.Popen(
            [str(executable), "-NoLogo", "-NoProfile", "-NonInteractive",
             "-ExecutionPolicy", "Bypass", "-InputFormat", "Text", "-OutputFormat", "Text",
             "-File", str(launcher)],
            cwd=script.parent, env=child_env, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
            close_fds=True,
            creationflags=(subprocess.CREATE_NO_WINDOW
                           if getattr(sys, "frozen", False) and not ctypes.windll.kernel32.GetConsoleWindow()
                           else 0),
        )
        try:
            job.assign(process)
        except Exception:
            process.kill()
            process.wait(timeout=5)
            raise RuntimeError("Windows could not contain the setup helper. No helper was allowed to continue.")
        try:
            output, error = process.communicate(input="TLAMATINI_SETUP_READY\n", timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            job.close()  # Close inherited writers too, before draining their pipes.
            try:
                process.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
            raise RuntimeError(f"{script.name} exceeded {timeout} seconds. Its helper processes were stopped; retry after checking Windows permissions.") from exc
        if process.returncode:
            print(f"Setup helper {script.name} exit code {process.returncode}", flush=True)
            raise RuntimeError(f"The Windows helper {script.name} could not finish:\n{(error.strip() or output.strip())[-4000:] or 'it gave no reason.'}")
        if output.strip():
            print(output.strip(), flush=True)
        return output
    finally:
        if job is not None:
            job.close()
        if process is not None:
            for stream in (process.stdin, process.stdout, process.stderr):
                if stream is not None:
                    stream.close()
        try:
            scratch.cleanup()
            try:
                scratch_root.rmdir()  # Do not leave a new empty directory after removal.
            except OSError:
                pass  # Another owned helper may still be using the parent.
        except OSError as exc:
            # Preserve the original helper result; retained scratch is app-owned.
            print(f"Setup helper scratch cleanup deferred: {scratch.name}: {exc}", flush=True)
