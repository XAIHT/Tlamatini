# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode runtime: starts and owns the carried-Python Ear worker.

The dictation pattern (``chat_voice_runtime.py``): Django never imports a speech
library; the worker runs under the source/carried Python with no shell and no
window, talks over a private loopback socket guarded by a one-time token, and its
output is relayed into the main Tlamatini log as ``[VoiceEar]``. One worker per web
process and one live session at a time; after a session the worker stays warm for
five minutes so the next session starts quickly, then it stops to free memory.

Every call that a consumer makes per audio frame is non-blocking: frames go into an
outbox that one writer thread sends, in order, together with the control messages.
"""
import atexit
import hmac
import logging
import os
import queue
import secrets
import socket
import subprocess
import sys
import threading
import time

from . import voice_mode_settings as vms
from .path_guard import get_app_temp_root
from .services.agent_paths import get_agents_root

log = logging.getLogger(__name__)
GRACE_SECONDS = 300
STARTUP_SECONDS = 90
MAX_AUDIO_BACKLOG = 500     # 10 s of frames waiting for the writer; more are dropped


def worker_launch():
    """The same source/carried interpreter boundary as wrapped agents and dictation."""
    from .chat_agent_runtime import _resolve_python_executable
    executable = _resolve_python_executable()
    if getattr(sys, "frozen", False) and not os.path.isfile(executable):
        raise RuntimeError("Tlamatini's carried Python is missing. Repair the installation.")
    script = get_agents_root() / "whisperer" / "voice_ear_worker.py"
    if not script.is_file():
        raise RuntimeError("The Voice Mode listening worker is missing from this installation.")
    return executable, script


class EarRuntime:
    def __init__(self):
        self._startup = threading.Lock()
        self._state = threading.Lock()
        self.connection = None
        self.process = None
        self.outbox = None
        self.session = None        # (session_id, emit)
        self.info = {}
        self._idle_timer = None

    # ------------------------------------------------------------ worker
    def ensure_ready(self):
        with self._startup:
            if self.connection is not None:
                return
            executable, script = worker_launch()
            token = secrets.token_hex(32)
            env = os.environ.copy()
            env["TLAMATINI_VOICE_TOKEN"] = token
            env["TLAMATINI_TEMP"] = get_app_temp_root()
            env["PYTHONUNBUFFERED"] = "1"
            env["PYTHONIOENCODING"] = "utf-8"
            if getattr(sys, "frozen", False):
                # The child must not inherit the frozen web process's DLL directory.
                bundle = os.path.normcase(str(getattr(sys, "_MEIPASS", "")))
                env["PATH"] = os.pathsep.join(p for p in env.get("PATH", "").split(os.pathsep)
                                            if os.path.normcase(p) != bundle)
                for key in ("PYTHONHOME", "PYTHONPATH"):
                    env.pop(key, None)
                if os.name == "nt":
                    import ctypes
                    ctypes.windll.kernel32.SetDllDirectoryW(None)
            with socket.socket() as listener:
                listener.bind(("127.0.0.1", 0))
                listener.listen(2)
                listener.settimeout(STARTUP_SECONDS)
                port = listener.getsockname()[1]
                # An internal product service: never a second console, never focus.
                flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                self.process = subprocess.Popen(
                    [executable, "-u", str(script), str(port)],
                    cwd=str(script.parent), env=env, creationflags=flags,
                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
                threading.Thread(target=self._relay_output, args=(self.process,),
                                 name="voice-ear-log", daemon=True).start()
                deadline = time.monotonic() + STARTUP_SECONDS
                candidate = reader = None
                try:
                    while time.monotonic() < deadline:
                        candidate, _ = listener.accept()
                        candidate.settimeout(STARTUP_SECONDS)
                        reader = candidate.makefile("rb")
                        hello = vms.read_wire(reader)
                        if not hello or not hmac.compare_digest(str(hello[1].get("token", "")), token):
                            reader.close()
                            candidate.close()
                            continue
                        ready = vms.read_wire(reader)
                        if not ready or ready[1].get("event") != "ready":
                            raise RuntimeError("The Voice Mode listening worker did not become ready.")
                        self.info = {k: v for k, v in ready[1].items() if k != "event"}
                        candidate.settimeout(None)
                        self.connection = candidate
                        self.outbox = queue.Queue()
                        threading.Thread(target=self._write_loop, args=(candidate, self.outbox),
                                         name="voice-ear-send", daemon=True).start()
                        threading.Thread(target=self._read_loop, args=(candidate, reader),
                                         name="voice-ear-events", daemon=True).start()
                        log.info("[VOICE-MODE] Ear worker ready (%s, %s on %s).", self.info.get("vad"),
                                 self.info.get("stt"), self.info.get("device"))
                        return
                    raise TimeoutError("The Voice Mode listening worker did not start in time.")
                except Exception:
                    if reader:
                        reader.close()
                    if candidate:
                        candidate.close()
                    process, self.process = self.process, None
                    self._stop_process(process)
                    raise

    @staticmethod
    def _relay_output(process):
        """Drain worker diagnostics into the application's existing console/log."""
        if process.stdout is None:
            return
        try:
            with process.stdout as output:
                for line in output:
                    message = line.rstrip()
                    if message:
                        log.info("[VoiceEar] %s", message)
        except (OSError, ValueError):
            log.exception("Could not read the Voice Mode Ear diagnostics.")

    @staticmethod
    def _stop_process(process):
        """Reap this runtime's child; never leave a worker behind."""
        if process is None:
            return
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=2)

    @staticmethod
    def _write_loop(connection, outbox):
        while True:
            data = outbox.get()
            if data is None:
                return
            try:
                connection.sendall(data)
            except OSError:
                return

    def _read_loop(self, connection, reader):
        try:
            while True:
                frame = vms.read_wire(reader)
                if frame is None:
                    break
                kind, event = frame
                if kind != vms.WIRE_JSON:
                    continue
                with self._state:
                    session = self.session
                if session and event.get("session_id") == session[0]:
                    session[1](event)
        except OSError as error:
            # The worker exited or this side closed the socket (idle stop, app exit): not a
            # crash here. A session it cuts short is reported below; the worker's own
            # [VoiceEar] lines say why it stopped.
            log.info("[VOICE-MODE] Ear connection closed (%s).", type(error).__name__)
        except Exception:
            log.exception("[VOICE-MODE] Ear connection failed.")
        finally:
            reader.close()
            connection.close()
            with self._state:
                session = None
                if self.connection is connection:
                    self.connection = None
                    outbox, self.outbox = self.outbox, None
                    if outbox is not None:
                        outbox.put(None)
                    session, self.session = self.session, None
            if session:
                log.warning("[VOICE-MODE] The listening worker stopped during session %s.", session[0][:8])
                session[1]({"event": "error", "session_id": session[0], "code": "ear_lost"})

    def _send(self, kind, payload):
        outbox = self.outbox
        if outbox is None:
            raise RuntimeError("The Voice Mode listening worker is not running.")
        if kind == vms.WIRE_PCM and outbox.qsize() > MAX_AUDIO_BACKLOG:
            return False
        outbox.put(vms.pack_wire(kind, payload))
        return True

    # ----------------------------------------------------------- sessions
    def begin(self, session_id, settings, hint, emit):
        """Start a session. The consumer decides who owns Voice Mode, so a newer
        session replaces an older one (that older tab is being closed with 4409)."""
        self.ensure_ready()
        with self._state:
            if self.session and self.session[0] != session_id:
                log.info("[VOICE-MODE] Session %s replaces %s.", session_id[:8], self.session[0][:8])
            self.session = (session_id, emit)
            if self._idle_timer:
                self._idle_timer.cancel()
                self._idle_timer = None
        self._send(vms.WIRE_JSON, {"action": "begin", "session_id": session_id,
                                    "settings": vms.validate_settings(settings), "hint": vms.clean_hint(hint)})

    def _owns(self, session_id):
        with self._state:
            return bool(self.session and self.session[0] == session_id)

    def listen(self, session_id, turn_id):
        if self._owns(session_id):
            self._send(vms.WIRE_JSON, {"action": "listen", "session_id": session_id, "turn_id": int(turn_id)})

    def pause(self, session_id):
        if self._owns(session_id):
            self._send(vms.WIRE_JSON, {"action": "pause", "session_id": session_id})

    def audio(self, session_id, payload):
        """Non-blocking: called for every 20 ms frame on the event loop."""
        if self._owns(session_id) and self.outbox is not None:
            self._send(vms.WIRE_PCM, payload)

    def end(self, session_id):
        with self._state:
            if not (self.session and self.session[0] == session_id):
                return
            self.session = None
            self._idle_timer = threading.Timer(GRACE_SECONDS, self._close_if_idle)
            self._idle_timer.daemon = True
            self._idle_timer.start()
        try:
            self._send(vms.WIRE_JSON, {"action": "end", "session_id": session_id})
        except RuntimeError:
            pass

    def _close_if_idle(self):
        with self._state:
            idle = self.session is None
        if idle:
            log.info("[VOICE-MODE] Ear idle for %s s; stopping it to free memory.", GRACE_SECONDS)
            self.close()

    def live_pids(self):
        process = self.process
        return {process.pid} if process is not None and process.poll() is None else set()

    def close(self):
        with self._startup:
            connection = self.connection
            if connection:
                try:
                    connection.sendall(vms.pack_wire(vms.WIRE_JSON, {"action": "shutdown"}))
                    connection.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                connection.close()
            process, self.process = self.process, None
            self._stop_process(process)


ear = EarRuntime()
atexit.register(ear.close)
