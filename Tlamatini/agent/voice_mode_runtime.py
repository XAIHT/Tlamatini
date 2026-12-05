# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode runtime: starts and owns the carried-Python workers, the Ear and the Mouth.

The dictation pattern (``chat_voice_runtime.py``): Django never imports a speech
library; each worker runs under the source/carried Python with no shell and no
window, talks over a private loopback socket guarded by a one-time token, and its
output is relayed into the main Tlamatini log as ``[VoiceEar]`` or ``[VoiceMouth]``.
One worker of each kind per web process and one live session at a time; after a
session the workers stay warm for five minutes so the next session starts quickly,
then they stop to free memory.

Every call that a consumer makes per audio frame or per sentence is non-blocking:
frames go into an outbox that one writer thread sends, in order, together with the
control messages.

The Mouth (Phase 2) speaks with the voice chosen in Config -> Voice Mode (Phase 3):
Kokoro on an NVIDIA graphics card (the default; without one the page speaks with the
browser voice), Supertonic on the processor, or Orpheus through Ollama (English only).
A different choice restarts the Mouth. Until the voice runtime is packaged (Voice Mode day 5), a source checkout
runs the Mouth with the Phase 0 voice environment when it exists (Angela's choice,
2026-12-01); otherwise it uses the Ear's interpreter, and without the voice libraries
there the Mouth says so and the page speaks with the browser voice.
"""
import atexit
import hmac
import logging
import os
from pathlib import Path
import queue
import secrets
import socket
import subprocess
import sys
import threading
import time

from . import voice_mode_settings as vms
from . import voice_packs
from .path_guard import get_app_temp_root
from .services.agent_paths import get_agents_root

log = logging.getLogger(__name__)
GRACE_SECONDS = 300
STARTUP_SECONDS = 90
MOUTH_STARTUP_SECONDS = 180    # loading the voice models (and CUDA) the first time is slow
MAX_AUDIO_BACKLOG = 500        # 10 s of frames waiting for the writer; more are dropped
VOICE_MODEL_FOLDERS = ("kokoro", "kokoro_gpu", "supertonic-3")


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


def _phase0_root():
    return Path(get_app_temp_root()) / "voice_mode_phase0"


CARRIED_PYTHON = "Tlamatini's Python"
PHASE0_ORIGIN = "the Phase 0 voice environment"


def voice_python():
    """The Mouth's interpreter and where it came from.

    1. TLAMATINI_VOICE_PYTHON (tests and developers);
    2. a source checkout: the Phase 0 voice environment, graphics card first;
    3. the Ear's interpreter (an installation's carried Python).
    """
    explicit = os.environ.get("TLAMATINI_VOICE_PYTHON", "").strip()
    if explicit and os.path.isfile(explicit):
        return explicit, "TLAMATINI_VOICE_PYTHON"
    if not getattr(sys, "frozen", False):
        for name in ("venv_gpu", "venv"):
            candidate = _phase0_root() / name / "Scripts" / "python.exe"
            if candidate.is_file():
                return str(candidate), "%s (%s)" % (PHASE0_ORIGIN, name)
    from .chat_agent_runtime import _resolve_python_executable
    return _resolve_python_executable(), CARRIED_PYTHON


def developer_voice():
    """True when the Mouth runs in a source checkout's Phase 0 voice environment, which
    already has every voice library: no voice files to offer. TLAMATINI_VOICE_PYTHON is
    not one: tests point it at a Python without them, so the voice files are offered there."""
    try:
        return voice_python()[1].startswith(PHASE0_ORIGIN)
    except Exception:  # noqa: BLE001 - an installation's own Python
        return False


def voice_models_dir():
    """The folder that holds the voice model files. This runtime never downloads them: the
    voice packs (voice_packs.py) put them in %LOCALAPPDATA%\\Tlamatini\\voice_models when a
    person asks for her voice."""
    candidates = []
    explicit = os.environ.get("TLAMATINI_VOICE_MODELS", "").strip()
    if explicit:
        candidates.append(Path(explicit))
    packs = voice_packs.models_dir()
    if packs is not None:
        candidates.append(packs)
    if not getattr(sys, "frozen", False):
        candidates.append(_phase0_root() / "models")
    for folder in candidates:
        if any((folder / name).is_dir() for name in VOICE_MODEL_FOLDERS):
            return folder
    return candidates[0] if candidates else None


SMART_TURN_FILE = Path("smart-turn") / "smart-turn-v3.2-cpu.onnx"


def smart_turn_model():
    """Smart Turn's model file for the Ear, or None (the pause and the words then decide the
    end of a turn, as in Phase 1). It is never downloaded here: an installation carries it
    beside Tlamatini.exe in voice_models\\smart-turn (8 MB, build.py)."""
    explicit = os.environ.get("TLAMATINI_SMART_TURN", "").strip()
    if explicit:
        return Path(explicit) if os.path.isfile(explicit) else None
    candidates = []
    models = os.environ.get("TLAMATINI_VOICE_MODELS", "").strip()
    if models:
        candidates.append(Path(models) / SMART_TURN_FILE)
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent / "voice_models" / SMART_TURN_FILE)
    packs = voice_packs.models_dir()
    if packs is not None:
        candidates.append(packs / SMART_TURN_FILE)
    if not getattr(sys, "frozen", False):
        candidates.append(_phase0_root() / "models" / SMART_TURN_FILE)
    for path in candidates:
        if path.is_file():
            return path
    return None


def orpheus_env(config=None):
    """What the Mouth needs for Orpheus (Config -> Voice Mode: Orpheus): the Ollama server, its
    token, and the Talker model and voice of Config -> Models. Given in the worker's
    environment, never logged."""
    if config is None:
        try:
            from .config_loader import load_config
            config = load_config()
        except Exception:  # noqa: BLE001 - Orpheus then says what is missing
            config = {}
    env = {
        "TLAMATINI_ORPHEUS_URL": str(config.get("ollama_base_url") or "http://127.0.0.1:11434").strip(),
        "TLAMATINI_ORPHEUS_MODEL": str(config.get("talker_model") or "legraphista/Orpheus:latest").strip(),
        "TLAMATINI_ORPHEUS_VOICE": str(config.get("talker_voice") or "tara").strip(),
    }
    token = str(config.get("ollama_token") or "").strip()
    if token:
        env["TLAMATINI_ORPHEUS_TOKEN"] = token
    return env


def mouth_launch(engine="kokoro"):
    """The Mouth's interpreter, script and environment. ``engine`` is her voice as chosen in
    Config -> Voice Mode (``vms.VOICE_ENGINES``); a TLAMATINI_VOICE_ENGINE already set for
    this process (tests, developers) wins."""
    executable, origin = voice_python()
    if getattr(sys, "frozen", False) and not os.path.isfile(executable):
        raise RuntimeError("Tlamatini's carried Python is missing. Repair the installation.")
    script = get_agents_root() / "talker" / "voice_mouth_worker.py"
    if not script.is_file():
        raise RuntimeError("The Voice Mode speaking worker is missing from this installation.")
    env = {}
    models = voice_models_dir()
    if models is not None:
        env["TLAMATINI_VOICE_MODELS"] = str(models)
    forced = os.environ.get("TLAMATINI_VOICE_ENGINE", "").strip().lower()
    env["TLAMATINI_VOICE_ENGINE"] = forced or str(engine or "kokoro")
    if env["TLAMATINI_VOICE_ENGINE"] == "orpheus":
        env.update(orpheus_env())
    packages = voice_packs.package_dirs()
    if packages:
        env["TLAMATINI_VOICE_PACKAGES"] = os.pathsep.join(packages)
    log.info("[VOICE-MODE] Mouth interpreter: %s (%s); voice models: %s; voice packs: %s; engine: %s%s.",
             executable, origin, models, ", ".join(Path(folder).name for folder in packages) or "none",
             env["TLAMATINI_VOICE_ENGINE"], " (TLAMATINI_VOICE_ENGINE)" if forced else "")
    return executable, script, env


class _Worker:
    """One resident worker: launch, token handshake, ordered sends, relayed diagnostics."""
    NAME = "Worker"           # in log lines: "[VOICE-MODE] Ear connection closed"
    ROLE = "voice"            # in messages: "the Voice Mode listening worker"
    LOG_NAME = "VoiceWorker"  # the relayed diagnostics: "[VoiceEar] ..."
    THREAD = "voice-worker"
    STARTUP = STARTUP_SECONDS

    def __init__(self):
        self._startup = threading.Lock()
        self._state = threading.Lock()
        self.connection = None
        self.process = None
        self.outbox = None
        self.session = None
        self.info = {}
        self._idle_timer = None

    def _launch(self):
        """(executable, script, extra environment)."""
        raise NotImplementedError

    def _ready(self, info):
        """Log the ready event: each worker names its own engines."""

    def _dispatch(self, kind, payload):
        raise NotImplementedError

    def _lost(self):
        """The worker went away while its connection was the current one."""

    def _restart(self):
        """The worker starts again with new settings or newly installed files. The old connection
        is forgotten first, so its closing is not reported as a loss."""
        self.close()
        with self._state:
            self.connection = None
            outbox, self.outbox = self.outbox, None
        if outbox is not None:
            outbox.put(None)

    # ------------------------------------------------------------ worker
    def ensure_ready(self):
        with self._startup:
            if self.connection is not None:
                return
            executable, script, extra_env = self._launch()
            token = secrets.token_hex(32)
            env = os.environ.copy()
            env.update(extra_env or {})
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
                listener.settimeout(self.STARTUP)
                port = listener.getsockname()[1]
                # An internal product service: never a second console, never focus.
                flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                self.process = subprocess.Popen(
                    [executable, "-u", str(script), str(port)],
                    cwd=str(script.parent), env=env, creationflags=flags,
                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
                threading.Thread(target=self._relay_output, args=(self.process,),
                                 name=self.THREAD + "-log", daemon=True).start()
                deadline = time.monotonic() + self.STARTUP
                candidate = reader = None
                try:
                    while time.monotonic() < deadline:
                        candidate, _ = listener.accept()
                        candidate.settimeout(self.STARTUP)
                        reader = candidate.makefile("rb")
                        hello = vms.read_wire(reader)
                        if not hello or not hmac.compare_digest(str(hello[1].get("token", "")), token):
                            reader.close()
                            candidate.close()
                            continue
                        ready = vms.read_wire(reader)
                        if not ready or ready[1].get("event") != "ready":
                            raise RuntimeError("The Voice Mode %s worker did not become ready." % self.ROLE)
                        self.info = {k: v for k, v in ready[1].items() if k != "event"}
                        candidate.settimeout(None)
                        self.connection = candidate
                        self.outbox = queue.Queue()
                        threading.Thread(target=self._write_loop, args=(candidate, self.outbox),
                                         name=self.THREAD + "-send", daemon=True).start()
                        threading.Thread(target=self._read_loop, args=(candidate, reader),
                                         name=self.THREAD + "-events", daemon=True).start()
                        self._ready(self.info)
                        return
                    raise TimeoutError("The Voice Mode %s worker did not start in time." % self.ROLE)
                except Exception:
                    if reader:
                        reader.close()
                    if candidate:
                        candidate.close()
                    process, self.process = self.process, None
                    self._stop_process(process)
                    raise

    def _relay_output(self, process):
        """Drain worker diagnostics into the application's existing console/log."""
        if process.stdout is None:
            return
        try:
            with process.stdout as output:
                for line in output:
                    message = line.rstrip().replace(chr(0), "")   # native libraries may write wide chars
                    if message:
                        log.info("[%s] %s", self.LOG_NAME, message)
        except (OSError, ValueError):
            log.exception("Could not read the Voice Mode %s diagnostics.", self.NAME)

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
                self._dispatch(*frame)
        except OSError as error:
            # The worker exited or this side closed the socket (idle stop, app exit): not a
            # crash here. A session it cuts short is reported below; the worker's own
            # diagnostics say why it stopped.
            log.info("[VOICE-MODE] %s connection closed (%s).", self.NAME, type(error).__name__)
        except Exception:
            log.exception("[VOICE-MODE] %s connection failed.", self.NAME)
        finally:
            reader.close()
            connection.close()
            current = False
            with self._state:
                if self.connection is connection:
                    current = True
                    self.connection = None
                    outbox, self.outbox = self.outbox, None
                    if outbox is not None:
                        outbox.put(None)
            if current:
                self._lost()

    def _send(self, kind, payload):
        outbox = self.outbox
        if outbox is None:
            raise RuntimeError("The Voice Mode %s worker is not running." % self.ROLE)
        if kind == vms.WIRE_PCM and outbox.qsize() > MAX_AUDIO_BACKLOG:
            return False
        outbox.put(vms.pack_wire(kind, payload))
        return True

    # ----------------------------------------------------------- sessions
    def _owns(self, session_id):
        with self._state:
            return bool(self.session and self.session[0] == session_id)

    def _take_session(self):
        with self._state:
            session, self.session = self.session, None
        return session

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

    def _keep_warm(self):
        """A new session arrived: the idle stop is cancelled. Call with ``_state`` held."""
        if self._idle_timer:
            self._idle_timer.cancel()
            self._idle_timer = None

    def _close_if_idle(self):
        with self._state:
            idle = self.session is None
        if idle:
            log.info("[VOICE-MODE] %s idle for %s s; stopping it to free memory.", self.NAME, GRACE_SECONDS)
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


class EarRuntime(_Worker):
    NAME = "Ear"
    ROLE = "listening"
    LOG_NAME = "VoiceEar"
    THREAD = "voice-ear"

    def __init__(self):
        super().__init__()
        self.ear_dirs = ()       # the graphics-card library folders the running worker started with

    def _launch(self):
        executable, script = worker_launch()
        env = {}
        model = smart_turn_model()
        if model is not None:
            env["TLAMATINI_SMART_TURN"] = str(model)
        log.info("[VOICE-MODE] Smart Turn model: %s.", model or "not found (the pause and the words decide)")
        # ctranslate2 4.8 (faster-whisper) is built for CUDA 12: with an NVIDIA card AND her voice
        # files, their cuBLAS 12 goes first on the worker's DLL path. Otherwise nothing changes and
        # speech is recognized on the processor, as on any computer without a card (2026-12-05).
        self.ear_dirs = tuple(voice_packs.ear_dll_dirs())
        if self.ear_dirs:
            env["TLAMATINI_EAR_DLL_DIRS"] = os.pathsep.join(self.ear_dirs)
            env["PATH"] = os.pathsep.join(self.ear_dirs + (os.environ.get("PATH", ""),))
        log.info("[VOICE-MODE] Ear graphics-card library (cuBLAS 12): %s.",
                 ", ".join(self.ear_dirs) or "not installed, so speech is recognized on the processor")
        return executable, script, env

    def _ready(self, info):
        log.info("[VOICE-MODE] Ear worker ready (%s, %s on %s).", info.get("vad"),
                 info.get("stt"), info.get("device"))

    def _dispatch(self, kind, event):
        if kind != vms.WIRE_JSON:
            return
        with self._state:
            session = self.session
        if session and event.get("session_id") == session[0]:
            session[1](event)

    def _lost(self):
        session = self._take_session()
        if session:
            log.warning("[VOICE-MODE] The listening worker stopped during session %s.", session[0][:8])
            session[1]({"event": "error", "session_id": session[0], "code": "ear_lost"})

    def begin(self, session_id, settings, hint, emit):
        """Start a session. The consumer decides who owns Voice Mode, so a newer
        session replaces an older one (that older tab is being closed with 4409)."""
        if self.connection is not None and tuple(voice_packs.ear_dll_dirs()) != self.ear_dirs:
            log.info("[VOICE-MODE] Her voice files' cuBLAS 12 was installed; the listening worker starts again.")
            self._restart()
        self.ensure_ready()
        with self._state:
            if self.session and self.session[0] != session_id:
                log.info("[VOICE-MODE] Session %s replaces %s.", session_id[:8], self.session[0][:8])
            self.session = (session_id, emit)
            self._keep_warm()
        self._send(vms.WIRE_JSON, {"action": "begin", "session_id": session_id,
                                    "settings": vms.validate_settings(settings), "hint": vms.clean_hint(hint)})

    def listen(self, session_id, turn_id, answer=False):
        """``answer`` (Phase 3): this turn answers her yes-or-no question; one short word counts."""
        if self._owns(session_id):
            self._send(vms.WIRE_JSON, {"action": "listen", "session_id": session_id, "turn_id": int(turn_id),
                                        "answer": bool(answer)})

    def pause(self, session_id):
        if self._owns(session_id):
            self._send(vms.WIRE_JSON, {"action": "pause", "session_id": session_id})

    def watch(self, session_id, turn_id, hold=False):
        """Her answer to ``turn_id`` is playing in her own voice: listen for talking over her.
        ``hold`` (Phase 3): she is working on a spoken request and silent; nothing heard takes
        the turn, every phrase is written down and the session decides (stop / steer)."""
        if self._owns(session_id):
            self._send(vms.WIRE_JSON, {"action": "watch", "session_id": session_id, "turn_id": int(turn_id),
                                        "hold": bool(hold)})

    def barge_resume(self, session_id, token):
        """That short sound was only "mm-hm" (or her own echo): she goes on."""
        if self._owns(session_id):
            self._send(vms.WIRE_JSON, {"action": "barge_resume", "session_id": session_id, "token": int(token)})

    def barge_take(self, session_id, token):
        """That short sound was a real interruption: it is the user's turn now."""
        if self._owns(session_id):
            self._send(vms.WIRE_JSON, {"action": "barge_take", "session_id": session_id, "token": int(token)})

    def audio(self, session_id, payload):
        """Non-blocking: called for every 20 ms frame on the event loop."""
        if self._owns(session_id) and self.outbox is not None:
            self._send(vms.WIRE_PCM, payload)


class MouthRuntime(_Worker):
    NAME = "Mouth"
    ROLE = "speaking"
    LOG_NAME = "VoiceMouth"
    THREAD = "voice-mouth"
    STARTUP = MOUTH_STARTUP_SECONDS

    def __init__(self):
        super().__init__()
        self._header = None      # the sentence whose audio is arriving
        self.engine = "kokoro"   # her voice the running worker was started with
        self.packs = ()          # ...and the voice packs installed when it started

    def _launch(self):
        self.packs = tuple(voice_packs.package_dirs())
        return mouth_launch(self.engine)

    def _ready(self, info):
        if info.get("engine") in (None, "", "none"):
            log.warning("[VOICE-MODE] Mouth worker ready without a neural voice (%s); the page uses the "
                        "browser voice.", "; ".join(info.get("problems") or []) or "no reason given")
        else:
            log.info("[VOICE-MODE] Mouth worker ready (%s on %s, voices %s, loaded in %s ms).",
                     info.get("engine"), info.get("device"), info.get("voices"), info.get("load_ms"))

    @property
    def neural(self):
        return self.info.get("engine") not in (None, "", "none")

    def begin(self, session_id, emit, emit_audio, engine="kokoro"):
        """Start speaking for a session with her voice ``engine`` (``vms.VOICE_ENGINES``);
        returns what the worker can do (engine, device, voices)."""
        if os.environ.get("TLAMATINI_NO_AUDIO") == "1":
            raise RuntimeError("Audio is off (TLAMATINI_NO_AUDIO): the page uses the browser voice.")
        engine = str(engine or "kokoro")
        installed = engine == self.engine and tuple(voice_packs.package_dirs()) != self.packs
        if engine != self.engine or installed:
            if self.connection is not None:
                if installed:
                    log.info("[VOICE-MODE] Her voice files were installed; the speaking worker starts again.")
                else:
                    log.info("[VOICE-MODE] Her voice changed (%s -> %s); the speaking worker starts again.",
                             self.engine, engine)
                self._restart()
            self.engine = engine
        self.ensure_ready()
        with self._state:
            self.session = (session_id, emit, emit_audio)
            self._keep_warm()
        return dict(self.info)

    def speak(self, session_id, turn_id, sentence_id, text, language, speed=1.0):
        """Non-blocking: queue one sentence for synthesis."""
        if self._owns(session_id):
            self._send(vms.WIRE_JSON, {"action": "speak", "session_id": session_id, "turn_id": int(turn_id),
                                        "sentence_id": int(sentence_id), "text": str(text or "")[:1000],
                                        "language": "es" if language == "es" else "en",
                                        "speed": float(speed or 1.0)})
            return True
        return False

    def cancel(self, session_id, turn_id):
        """Drop what is still queued for this turn and stop sending its audio."""
        if self._owns(session_id):
            self._send(vms.WIRE_JSON, {"action": "cancel", "session_id": session_id, "turn_id": int(turn_id)})

    def _dispatch(self, kind, payload):
        with self._state:
            session = self.session
        if kind == vms.WIRE_JSON:
            event = payload.get("event")
            if event == "speech":
                self._header = payload
            if session and payload.get("session_id") == session[0]:
                session[1](payload)
            if event in ("speech_end", "speech_error"):
                self._header = None
        elif kind == vms.WIRE_PCM:
            header = self._header
            if session and header and header.get("session_id") == session[0]:
                session[2](header, payload)

    def _lost(self):
        self._header = None
        session = self._take_session()
        if session:
            log.warning("[VOICE-MODE] The speaking worker stopped during session %s.", session[0][:8])
            session[1]({"event": "error", "session_id": session[0], "code": "mouth_lost"})


ear = EarRuntime()
mouth = MouthRuntime()
atexit.register(ear.close)
atexit.register(mouth.close)
