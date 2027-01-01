# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""Transport for the installed Windows Jobs service. Never follows redirects or proxies."""

import base64
import http.client
import json
import os
import subprocess
import time
import uuid
from pathlib import Path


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

if __package__:
    from .contract import TorrentError
else:
    from contract import TorrentError


def compact(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=True)


# A copied pool agent runs under the carried Python. Its current directory and
# executable are not the application's output root. Carry the server's choice
# in the existing protected activation grant instead of accepting a browser path.
_pool_content_root = None


def content_root():
    if __package__:
        from ...rag.config import default_application_path

        return str(Path(default_application_path()) / "content_generated")
    return _pool_content_root


def issue(profile, **options):
    request_data = {"op": "issue", "profile": profile, **options}
    root = content_root()
    if root:
        request_data["application_content_root"] = root
    return native(request_data)


def private_directory(profile):
    """Edition-owned private data; no home-directory lookup or Windows temp fallback."""
    root = content_root()
    if not root:
        raise TorrentError("Reopen Torrenter from this edition to renew its activation.")
    base = Path(root).parent / "TorrenterData"
    account = base / str(uuid.UUID(profile))
    try:
        if account.resolve() != account:
            raise OSError("Redirected application data directory.")
        base.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            import pywintypes
            import win32api
            import win32file
            import win32security as sec

            token = sec.OpenProcessToken(win32api.GetCurrentProcess(), 8)
            sid = sec.ConvertSidToStringSid(sec.GetTokenInformation(token, sec.TokenUser)[0])
            attrs = pywintypes.SECURITY_ATTRIBUTES()
            attrs.SECURITY_DESCRIPTOR = sec.ConvertStringSecurityDescriptorToSecurityDescriptor(
                f"D:P(A;OICI;FA;;;{sid})(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)", 1)
            try:
                win32file.CreateDirectory(str(account), attrs)
            except pywintypes.error as exc:
                if exc.winerror != 183:
                    raise
            if not account.is_dir() or account.resolve(strict=True) != account:
                raise OSError("Invalid account data directory.")
            descriptor = sec.GetFileSecurity(str(account), sec.OWNER_SECURITY_INFORMATION | sec.DACL_SECURITY_INFORMATION)
            allowed = {sid, "S-1-5-18", "S-1-5-32-544"}
            acl = descriptor.GetSecurityDescriptorDacl()
            if (acl is None or not descriptor.GetSecurityDescriptorControl()[0] & 0x1000
                    or sec.ConvertSidToStringSid(descriptor.GetSecurityDescriptorOwner()) not in allowed
                    or any(sec.ConvertSidToStringSid(acl.GetAce(i)[-1]) not in allowed for i in range(acl.GetAceCount()))):
                raise OSError("The account data directory is not private.")
        else:
            account.mkdir(mode=0o700, exist_ok=True)
    except OSError as exc:
        raise TorrentError("Cannot access this edition’s TorrenterData directory: " + str(account)) from exc
    return account


def known_folder(folder_id):
    from win32com.shell import shell

    return Path(shell.SHGetFolderPath(0, folder_id, 0, 0))


def installation():
    try:
        ident = json.loads(
            (known_folder(35) / "XAIHT/Tlachihuani.Jobs/installation.json").read_text(
                encoding="utf-8-sig"
            )
        )
        return str(uuid.UUID(ident["installation_id"]))
    except (OSError, ValueError, KeyError) as exc:
        raise TorrentError(
            "Install Tlachihuani Jobs and start its Torrenter provider in XT."
        ) from exc


def native(request):
    binary = known_folder(38) / "XAIHT/Tlachihuani/Jobs/Tlachihuani.Jobs.exe"
    try:
        result = _run_bounded(
            [str(binary), "--control"],
            input=compact(request),
            text=True,
            capture_output=True,
            timeout=12,
            check=True,
            # Internal IPC helper: a windowless agent must never allocate a console
            # for each credential refresh. Developer test consoles stay visible.
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        return json.loads(result.stdout)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        raise TorrentError(
            "Cannot reach the installed Jobs control pipe. Check Services in XT and the Windows operator."
        ) from exc


def scope_grant(profile, directory):
    import win32crypt

    claim = [
        profile,
        installation(),
        str(Path(directory).resolve()),
        int(time.time()) + 8 * 3600,
        content_root(),
    ]
    raw = win32crypt.CryptProtectData(
        compact(claim).encode(), "Torrenter activation", None, None, None, 1
    )
    return base64.urlsafe_b64encode(raw).decode("ascii")


def read_grant(directory):
    import win32crypt
    global _pool_content_root
    _pool_content_root = None

    try:
        envelope = base64.urlsafe_b64decode(os.environ["TLAMATINI_TORRENTER_GRANT"])
        _, data = win32crypt.CryptUnprotectData(envelope, None, None, None, 1)
        profile, host, bound, expires, *roots = json.loads(data)
        pool = Path(directory).resolve()
        if (
            host == installation()
            and expires >= time.time()
            and (
                Path(bound) == pool
                or (Path(bound) == pool.parent and pool.name.startswith("torrenter_"))
            )
        ):
            if roots and roots[0] and Path(roots[0]).is_absolute() and Path(roots[0]).name == "content_generated":
                _pool_content_root = roots[0]
            elif not roots:
                # Already installed controllers can issue an older four-field
                # grant. Follow its authenticated pool to the real install,
                # never the Windows owner's home or the process working directory.
                for parent in pool.parents:
                    if ((parent / "runtime-assets.json").is_file()
                            and (parent / "config.json").is_file()
                            and pool.is_relative_to(parent / "agents")):
                        _pool_content_root = str(parent / "content_generated")
                        break
            return str(uuid.UUID(profile))
    except Exception:
        pass
    raise TorrentError(
        "This activation needs a signed-in Tlamatini account. Start it from chat or the Agentic Control Panel."
    )


class JobsHttpError(TorrentError):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


def publication_status(data):
    """An older service's verified private copy is not a delivered Downloads file."""
    if "job_id" in data and "selected_bytes" in data and "phase" in data:
        data = dict(data)
        complete = bool(data.get("completed_at"))
        data["download_complete"] = complete
        if complete and data["phase"] in ("completed", "stopped", "paused"):
            # Older Jobs snapshots retained a cleared verification error and
            # displayed the stopped peer session as an unfinished download.
            if data["phase"] != "completed":
                data["transfer_state"] = data["phase"]
            data["phase"] = "completed"
            if data.get("error"):
                data["previous_error"] = data.pop("error")
        phase = data["phase"]
        data["restart_action"] = "recheck" if phase == "failed" else None if complete else {
            "stopped": "start", "paused": "resume", "failed": "recheck",
        }.get(phase)
        data["recovery_note"] = (
            "Recheck validates retained pieces and retries. Read the current error first."
            if phase == "failed" else
            "Download finished; restarting is unnecessary. Check the manifest for saved files."
            if complete else
            "Automatically queued for another attempt after yielding its stalled slot."
            if data.get("queue_reason") == "stalled_retry" else
            "No connected peers right now. Reported seeds are not connected seeds; restarting cannot guarantee availability."
            if phase == "waiting_for_peers" else
            "Start resumes retained partial files; it does not download a new copy."
            if phase == "stopped" else
            "Resume continues this paused download."
            if phase == "paused" else ""
        )
    if isinstance(data.get("items"), list):
        data = {**data, "items": [publication_status(item) if isinstance(item, dict) else item
                                  for item in data["items"]]}
    if "output_root" in data and data.get("delivery_state") in (None, "service_store"):
        data = {**data, "download_verified": data.get("verified", False),
                "verified": False, "delivery_state": "unavailable",
                "delivery_error": "Update Tlachihuani Jobs to save verified files in Windows Downloads."}
    if isinstance(data.get("publication"), dict):
        data = {**data, "publication": publication_status(data["publication"])}
    return data


def request(method, path, body=None, *, bearer=None, key=None, revision=None):
    headers = {"Accept": "application/json", "Content-Type": "application/json"}
    if bearer:
        headers["Authorization"] = "Bearer " + bearer
    if key:
        headers["Idempotency-Key"] = key
    if revision is not None:
        headers["If-Match"] = '"' + str(revision) + '"'
    conn = http.client.HTTPConnection("127.0.0.1", 12064, timeout=10)
    try:
        conn.request(
            method,
            "/api/v1/" + path,
            compact(body).encode() if body is not None else None,
            headers,
        )
        res = conn.getresponse()
        raw = res.read(4 * 1024 * 1024 + 1)
        if len(raw) > 4 * 1024 * 1024:
            raise TorrentError(
                "The Jobs response exceeds the limit. Request a smaller page."
            )
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise TorrentError("Unexpected Jobs response.")
        if not 200 <= res.status < 300:
            if (res.status == 409 and method == "POST" and path == "torrents"
                    and data.get("error") == "Wait for reviewed metadata."):
                raise JobsHttpError(409,
                    "Jobs HTTP 409. No download was submitted. Check list for an existing job first. "
                    "Poll inspection with the same inspection_id until it is ready and lists files. "
                    "If it expired, inspect the original full magnet as source_ref to retain its trackers. "
                    "Do not guess file IDs or retry download while metadata is unresolved."
                )
            advice = {
                401: "Open the workspace from your signed-in Tlamatini account.",
                403: "Check access scopes or the exact-file approval in XT.",
                404: "Check the owned ID.",
                409: "Read the current job or operation before retrying.",
                412: "Read the latest revision before changing this job.",
            }
            raise JobsHttpError(res.status,
                f"Jobs HTTP {res.status}. {str(data.get('error', 'Request refused.'))[:250]} {advice.get(res.status, '')}".strip()
            )
        return res.status, publication_status(data)
    except (OSError, http.client.HTTPException, json.JSONDecodeError) as exc:
        raise TorrentError(
            "Cannot read the Jobs API. Check Services in XT. Reuse the same operation key after an uncertain write."
        ) from exc
    finally:
        conn.close()


def session(profile):
    """Only the authenticated Windows operator pipe can mint this account-scoped token."""
    account = "tlm-" + str(uuid.UUID(profile))
    response = issue(account, scope="read submit control remove erase")
    token = response.get("body", {}).get("access_token")
    if not token:
        raise TorrentError("Start Jobs and the Torrenter provider in XT.")
    return token
