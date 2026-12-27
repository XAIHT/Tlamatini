# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode Ear: voice detection, end of turn and recognition (Phase 1).

An internal resident worker under source/carried Python, launched by
``agent/voice_mode_runtime.py`` exactly like the dictation worker: no shell, no
window, a private loopback socket and a one-time token. Frames use the
``voice_mode_settings`` wire format (4-byte length, 1-byte kind). Microphone audio
arrives from the BROWSER as 16 kHz mono 16-bit PCM in 20 ms frames; it is processed
in memory and never written to disk. Diagnostics go to stdout, which the web process
relays into the main Tlamatini log with a ``[VoiceEar]`` prefix.

Listening: Silero VAD (the ONNX model faster-whisper already ships), one 512-sample
window at a time. End of turn: a pause, then the words so far are written down; if
they end like an unfinished sentence ("and", "the", "que", "se llama"...) the Ear
keeps listening until the preset's cap. A long request (the sound gate, 2026-12-08):
after GATE_AFTER_S of speech only the preset's gate of silence ends the turn, and a
turn lasts three minutes at most. Recognition: faster-whisper with the model
chosen in Config -> Models, on the graphics card when it works, else the processor.

Phase 2: Smart Turn v3.2 hears HOW the user spoke after a short pause; when it is
sure the sentence is finished, the words are written down at once. While she speaks
in her own voice the Ear also watches for the user talking over her (barge-in):
speech louder than her echo pauses her voice; speech that goes on interrupts her and
becomes the user's next turn (no word is lost); a short "mm-hm" lets her go on.
"""
from collections import deque
import json
import math
import os
from pathlib import Path
import queue
import socket
import sys
import threading
import time

# In source this is agent/; in a carried runtime it is the installation root.
_SETTINGS_ROOT = str(Path(__file__).resolve().parents[2])
if _SETTINGS_ROOT not in sys.path:
    sys.path.insert(0, _SETTINGS_ROOT)
import voice_mode_settings as vms  # noqa: E402

WINDOW = 512                      # 32 ms at 16 kHz: the size Silero is trained on
WINDOW_S = WINDOW / vms.SAMPLE_RATE
START_PROB, END_PROB = 0.50, 0.35  # hysteresis: no flicker on breathy endings
START_WINDOWS = 2                 # speech starts after two windows (64 ms)
MIN_SPEECH_S = 0.25               # shorter bursts are clicks, coughs and keys
ANSWER_MIN_SPEECH_S = 0.12        # ...except when her question waits for a quick "sí" or "no" (Phase 3)
PREROLL_WINDOWS = 10              # ~0.3 s kept so the first syllable is never cut
MAX_UTTERANCE_S = vms.MAX_TURN_S  # three minutes, then the words so far are written down
WHISPER_WINDOW_S = 30             # Whisper hears 30 s at a time
LEVEL_EVERY_S = 0.1               # at most ten level events a second
QUEUE_FRAMES = 3000               # 60 s of audio waiting while a decode runs
BARGE_END_S = 0.3                 # silence that ends a short sound made over her voice
BARGE_GAP_S = 0.064               # a break this short inside the words (the "p" of "Espera") is forgiven
ECHO_FLOOR_DB = -70.0             # what is left of her voice after the echo canceller...
ECHO_MARGIN_DB = 6.0              # ...and how much louder a person talking over her must be
BARGE_MIN_DB = -55.0              # quieter than this never interrupts her
# Phase 3, "hold" watch: a spoken request is running and she is silent. Words are written
# down when the user stops for HOLD_END_S (a breath inside a sentence does not split it),
# or, after GATE_AFTER_S of talk, for the preset's sound gate; nothing takes the turn, and
# longer than HOLD_MAX_S is let go. It was 30 s, and Angela's words were thrown away
# (2026-12-08: "30s of talk while she works; let go").
HOLD_END_S = 0.8
HOLD_MAX_S = vms.MAX_TURN_S
SMART_TURN_SECONDS = 8            # Smart Turn listens to the last 8 s of the turn
SMART_TURN_WINDOWS = math.ceil(SMART_TURN_SECONDS / WINDOW_S)
# Whisper writes down NOTHING for a lone short word heard near the start of the audio: a
# 0.38 s "Sí" in a 0.70 s turn came back empty with every setting, and as "Sí" with one
# second of silence before it (measured 2026-12-04, Whisper base; silence after the word
# alone did not help, both sides was best). A short turn is therefore written down with
# that silence around it: Whisper reads 30 s anyway, so it costs no time. A short sound over
# her answer keeps its own measured decoding ("okay" words, BACKCHANNEL_HINT).
SHORT_AUDIO_S = 2.0
PAD_SILENCE_S = 1.0
# ctranslate2 4.8 (faster-whisper) is built for CUDA 12 and finds cuBLAS 12 only on the DLL path.
# With an NVIDIA card AND her voice files, the runtime names their folder (TLAMATINI_EAR_DLL_DIRS,
# voice_packs.py); without them nothing is loaded and speech is recognized on the processor,
# exactly as on a computer without a graphics card (2026-12-05).
EAR_LIBRARIES = ("cublasLt64_12.dll", "cublas64_12.dll")      # cuBLAS needs cuBLASLt first
# Windows shows a "Bad Image" box for a library it cannot load, and the worker would wait on
# that box: Voice Mode would never start. These ask Windows to report the error instead.
SEM_FAILCRITICALERRORS = 0x0001
SEM_NOOPENFILEERRORBOX = 0x8000


def quiet_loader_errors():
    """Ask Windows to hand a library that cannot be loaded back to the worker as an error, never
    as a box: speech is then recognized on the processor. Flags already set stay set. Returns
    True when the mode was set; never raises."""
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.SetErrorMode(kernel32.GetErrorMode() | SEM_FAILCRITICALERRORS | SEM_NOOPENFILEERRORBOX)
        return True
    except (AttributeError, OSError):
        return False


def load_ear_libraries():
    """Load her voice files' cuBLAS 12 by full path before faster-whisper starts, so its later
    lookup by name finds them. Returns the names loaded; never raises."""
    loaded = []
    for folder in os.environ.get("TLAMATINI_EAR_DLL_DIRS", "").split(os.pathsep):
        folder = folder.strip()
        if not folder or not os.path.isdir(folder):
            continue
        try:
            os.add_dll_directory(folder)
        except (AttributeError, OSError):
            pass
        for name in EAR_LIBRARIES:
            path = os.path.join(folder, name)
            if not os.path.isfile(path):
                continue
            try:
                import ctypes
                ctypes.WinDLL(path)
                loaded.append(name)
            except (AttributeError, OSError) as exc:
                print(f"VOICE-EAR could not load {name} from her voice files ({exc}).", flush=True)
    return loaded


def with_silence(audio, np):
    """A turn shorter than SHORT_AUDIO_S with PAD_SILENCE_S of silence on each side."""
    if audio.size >= SHORT_AUDIO_S * vms.SAMPLE_RATE:
        return audio
    pad = np.zeros(int(PAD_SILENCE_S * vms.SAMPLE_RATE), dtype=np.float32)
    return np.concatenate([pad, audio, pad])


class Endpointer:
    """One user turn: waiting -> speech -> end of turn.

    Pure logic (no audio libraries) so it is tested with fake probabilities.
    ``feed`` returns None or one action: ("start",), ("trial", token, windows),
    ("decode", windows), ("dropped", reason) or ("final", result). A decoded
    result comes back through ``decoded``. The token is the number of speech
    windows when the words check started: new speech makes an old check stale.
    At the limit the words check of the same words is the final; one still being
    decoded is waited for, never decoded again ("decode": the three-minute limit, or
    the sound gate of a long request).

    Smart Turn (Phase 2): after ``turn_s`` of silence ``sure(windows)`` says whether
    the user has finished. When it is sure, the words check runs at once and a
    finished sentence ends the turn without waiting for ``check``.

    The sound gate (Angela, 2026-12-08): after ``gate_after_s`` of speech the turn is a
    long request. Neither Smart Turn nor finished-looking words end it and no words check
    runs on its pauses: only ``gate_s`` of silence closes it, and it is written down once.
    Without ``gate_s`` every turn ends as above.
    """

    def __init__(self, check_s, cap_s, unfinished, window_s=WINDOW_S, turn_s=None, sure=None,
                 min_speech_s=MIN_SPEECH_S, gate_s=None, gate_after_s=vms.GATE_AFTER_S):
        self.window_s = window_s
        self.check = max(1, math.ceil(check_s / window_s))
        self.cap = max(self.check + 1, math.ceil(cap_s / window_s))
        self.limit = math.ceil(MAX_UTTERANCE_S / window_s)
        self.min_speech = max(1, math.ceil(min_speech_s / window_s))
        self.unfinished = unfinished
        self.turn = max(1, math.ceil(turn_s / window_s)) if (turn_s and sure) else None
        self.sure_check = sure
        self.gate = max(self.check + 1, math.ceil(gate_s / window_s)) if gate_s else None
        self.gate_after = max(1, math.ceil(gate_after_s / window_s))
        self.reset()

    def reset(self):
        self.active = False
        self.closing = False
        self.preroll = deque(maxlen=PREROLL_WINDOWS)
        self.windows = []
        self.run = 0
        self.speech = 0
        self.silence = 0
        self.trial = None      # (token, result) of the last finished words check
        self.pending = None    # token of the words check being decoded
        self.awaiting = None   # the limit came first: this words check becomes the final
        self.sure = None       # token Smart Turn was sure about: its words may end the turn early

    def adopt(self, windows, speech, silence, trial=None):
        """Go on with a turn that began while she was speaking (barge-in): the user's first
        words are already here, and maybe already written down (``trial``)."""
        self.reset()
        self.active = True
        self.windows = list(windows)
        self.speech, self.silence = max(speech, self.min_speech), silence
        if trial is not None:
            self.trial = (self.speech, trial)
            self.pending = self.speech
            if self.silence >= self.check and self._finished(trial):
                return self._finish(trial)
        return None

    def _finished(self, result):
        text = result.get("text", "")
        return bool(text) and not self.unfinished(text, result.get("language"))

    def feed(self, window, prob):
        if self.closing:
            return None
        if not self.active:
            self.preroll.append(window)
            self.run = self.run + 1 if prob >= START_PROB else 0
            if self.run < START_WINDOWS:
                return None
            self.active = True
            self.windows = list(self.preroll)
            self.speech, self.silence = self.run, 0
            return ("start",)
        self.windows.append(window)
        if prob >= END_PROB:
            self.speech += 1
            self.silence = 0
        else:
            self.silence += 1
        if len(self.windows) >= self.limit:
            return self._close()
        if self.silence == 0:
            return None
        if self.speech < self.min_speech:
            if self.silence >= self.check:
                self.reset()
                return ("dropped", "too_short")
            return None
        if self.gated():
            # A long request: a pause to think is not its end. No words check on its pauses
            # either: on a computer without a graphics card each one would decode the whole
            # growing turn again. It is written down once, when the gate closes.
            return self._end() if self.silence >= self.gate else None
        if (self.turn and self.silence == self.turn and self.turn < self.check
                and self.pending != self.speech):
            if self.sure_check(self.windows):
                self.sure = self.pending = self.speech
                return ("trial", self.speech, list(self.windows))
        if self.silence == self.check:
            if self.trial and self.trial[0] == self.speech and self._finished(self.trial[1]):
                return self._finish(self.trial[1])   # these words are already written down
            if self.pending != self.speech:
                self.pending = self.speech
                return ("trial", self.speech, list(self.windows))
        if self.silence >= self.cap:
            return self._end()
        return None

    def gated(self):
        """A long request (the sound gate): only the gate's silence ends it."""
        return self.gate is not None and self.speech >= self.gate_after

    def _end(self):
        """The longest pause has come: the cap, or the sound gate of a long request."""
        if self.trial and self.trial[0] == self.speech:
            return self._finish(self.trial[1])
        if self.pending == self.speech:
            # A slow computer: the words check of exactly these words is still being
            # decoded. Wait for it - decoding the same words again only adds a decode.
            self.closing = True
            self.awaiting = self.speech
            return None
        return self._close()

    def _close(self):
        self.closing = True
        return ("decode", list(self.windows))

    def decoded(self, kind, token, result):
        if kind == "final":
            return self._finish(result) if self.closing else None
        if self.closing and self.awaiting is not None and token == self.awaiting:
            return self._finish(result)   # past the limit: these are the words, finished or not
        if not self.active or self.closing or token != self.speech:
            return None   # the user spoke again: this words check is stale
        self.trial = (token, result)
        if (not self.gated() and (self.silence >= self.check or self.sure == token)
                and self._finished(result)):
            return self._finish(result)
        return None

    def _finish(self, result):
        out = dict(result, speech_seconds=round(self.speech * self.window_s, 2))
        self.reset()
        return ("final", out)


class BargeWatch:
    """Her turn: is the user talking over her? (design 6.8, barge-in)

    Pure logic like ``Endpointer``. ``feed(window, prob, loud)`` returns None or one
    action: ("pause",) once speech louder than her echo has lasted the preset's barge
    time (a break of up to BARGE_GAP_S inside the words, such as the closed lips of the
    "p" in "Espera", is forgiven but not counted; measured 2026-12-02, one quiet 32 ms
    window restarted the count and cost Spanish 200 ms); then ("long", windows, speech,
    silence) when it goes on past
    BACKCHANNEL_MAX_S (a real interruption), or ("short", windows, speech, silence)
    when it stops before that (maybe only "mm-hm": the Ear writes it down and the
    session decides). After "short" the audio is still kept, in case the user goes on.
    With ``gate_s`` (while she works), talk longer than ``gate_after_s`` is "short" only
    after the sound gate's silence: one long message to steer her, not its pieces.
    """

    def __init__(self, barge_s, window_s=WINDOW_S, backchannel_s=vms.BACKCHANNEL_MAX_S, end_s=BARGE_END_S,
                 gap_s=BARGE_GAP_S, gate_s=None, gate_after_s=vms.GATE_AFTER_S):
        self.window_s = window_s
        self.confirm = max(1, math.ceil(barge_s / window_s))
        self.long = max(self.confirm + 1, math.ceil(backchannel_s / window_s))
        self.end = max(1, math.ceil(end_s / window_s))
        self.gap = max(0, round(gap_s / window_s))
        self.gate = max(self.end, math.ceil(gate_s / window_s)) if gate_s else None
        self.gate_after = max(1, math.ceil(gate_after_s / window_s))
        self.reset()

    def reset(self):
        self.state = "watch"
        # The speech, its short breaks and ~0.3 s before it.
        self.preroll = deque(maxlen=PREROLL_WINDOWS + self.confirm + 2 * self.gap)
        self.windows = []
        self.run = 0
        self.missed = 0            # quiet or unsure windows in a row since the count began
        self.speech = 0
        self.silence = 0
        self.short_speech = None   # the speech when the last short sound ended (sent to be written down)

    def feed(self, window, prob, loud=True):
        if self.state == "watch":
            self.preroll.append(window)
            if prob >= vms.BARGE_PROB and loud:
                self.run += 1
                self.missed = 0
            elif self.run:
                self.missed += 1
                if self.missed > self.gap:        # a real pause: start the count again
                    self.run = self.missed = 0
            if self.run < self.confirm:
                return None
            self.state = "talking"
            self.windows = list(self.preroll)
            self.speech, self.silence = self.run, 0
            return ("pause",)
        if self.state == "long":
            return None
        self.windows.append(window)
        if prob >= END_PROB:
            self.speech += 1
            self.silence = 0
            if self.state == "short" and prob >= vms.BARGE_PROB:
                self.state = "talking"   # the user went on: those words are written down again
        else:
            self.silence += 1
        if self.speech >= self.long:
            self.state = "long"
            return ("long", list(self.windows), self.speech, self.silence)
        end = self.gate if (self.gate is not None and self.speech >= self.gate_after) else self.end
        if self.state == "talking" and self.silence >= end:
            self.state = "short"
            self.short_speech = self.speech
            return ("short", list(self.windows), self.speech, self.silence)
        return None


class SmartTurn:
    """Smart Turn v3.2 (Pipecat, BSD-2-Clause): from the last 8 s of the user's voice, the
    probability that the sentence is finished, judged from HOW it was said. Its input
    comes from faster-whisper's own NumPy feature extractor, which Phase 0 checked
    against the reference (no Torch, no transformers)."""
    name = "smart-turn"

    def __init__(self, path, threads=1):
        import numpy as np
        import onnxruntime as ort
        from faster_whisper.feature_extractor import FeatureExtractor
        self.np = np
        opts = ort.SessionOptions()
        opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        opts.inter_op_num_threads = 1
        opts.intra_op_num_threads = max(1, int(threads))
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        opts.enable_cpu_mem_arena = False
        opts.log_severity_level = 4
        self.session = ort.InferenceSession(str(path), sess_options=opts, providers=["CPUExecutionProvider"])
        self.input = self.session.get_inputs()[0].name
        self.features = FeatureExtractor(feature_size=80, chunk_length=SMART_TURN_SECONDS)

    def probability(self, audio):
        np = self.np
        size = SMART_TURN_SECONDS * vms.SAMPLE_RATE
        a = np.asarray(audio, dtype=np.float32)
        a = a[-size:] if a.size > size else np.pad(a, (size - a.size, 0))   # padded at the START
        a = ((a - a.mean()) / np.sqrt(a.var() + 1e-7)).astype(np.float32)
        feats = self.features(a, padding=0)
        out = self.session.run(None, {self.input: feats[np.newaxis].astype(np.float32)})
        return float(np.asarray(out[0]).reshape(-1)[0])

    @classmethod
    def load(cls, profile):
        """The model the runtime found (TLAMATINI_SMART_TURN), or None: the end of a turn is
        then decided by the pause and the words alone, as in Phase 1."""
        path = os.environ.get("TLAMATINI_SMART_TURN", "").strip()
        if not path or not os.path.isfile(path):
            print("VOICE-EAR Smart Turn model not found; the pause and the words decide the end of a turn.",
                  flush=True)
            return None
        try:
            started = time.monotonic()
            model = cls(path, threads=min(2, int(profile.get("threads") or 1)))
            model.probability(model.np.zeros(vms.SAMPLE_RATE, dtype=model.np.float32))   # warm it once
            print(f"VOICE-EAR Smart Turn ready in {time.monotonic() - started:.2f}s", flush=True)
            return model
        except Exception as exc:
            print(f"VOICE-EAR Smart Turn could not start ({type(exc).__name__}: {exc}); "
                  "the pause and the words decide the end of a turn.", flush=True)
            return None


class SileroVAD:
    """Silero VAD v5 fed one 512-sample window at a time (validated in Phase 0)."""
    name = "silero"

    def __init__(self):
        import numpy as np
        import onnxruntime as ort
        from faster_whisper.utils import get_assets_path
        self.np = np
        opts = ort.SessionOptions()
        opts.inter_op_num_threads = 1
        opts.intra_op_num_threads = 1
        opts.enable_cpu_mem_arena = False
        opts.log_severity_level = 4
        assets = get_assets_path()
        self.enc = ort.InferenceSession(os.path.join(assets, "silero_encoder_v5.onnx"),
                                        providers=["CPUExecutionProvider"], sess_options=opts)
        self.dec = ort.InferenceSession(os.path.join(assets, "silero_decoder_v5.onnx"),
                                        providers=["CPUExecutionProvider"], sess_options=opts)
        self.reset()

    def reset(self):
        np = self.np
        self.state = np.zeros((2, 1, 128), dtype=np.float32)
        self.context = np.zeros((1, 64), dtype=np.float32)

    def __call__(self, window):
        np = self.np
        x = np.concatenate([self.context, window.reshape(1, -1)], axis=1).astype(np.float32)
        enc = self.enc.run(None, {"input": x})[0].reshape(1, 128)
        out, self.state = self.dec.run(None, {"input": enc, "state": self.state})
        self.context = window[-64:].reshape(1, -1).astype(np.float32)
        return float(np.asarray(out).reshape(-1)[0])


class EnergyVAD:
    """The visible downgrade when Silero cannot start: loudness over a moving floor."""
    name = "gate"

    def __init__(self):
        self.floor = -60.0

    def reset(self):
        pass

    def __call__(self, window):
        rms = float((window * window).mean()) ** 0.5
        db = 20 * math.log10(max(rms, 1e-6))
        if db < self.floor:
            self.floor = db
        else:
            self.floor += 0.005 * (db - self.floor)
        return 1.0 if db > max(self.floor + 12.0, -50.0) else 0.0


PROFILE_ENV = "TLAMATINI_VOICE_PROFILE"


def injected_profile():
    """A machine we do not have, for tests: TLAMATINI_VOICE_PROFILE as a JSON object with
    any of "cores", "ram_gb" and "gpu" (Angela's low-end rule: inject the hardware you
    lack). Anything unreadable is ignored, and said so."""
    raw = os.environ.get(PROFILE_ENV, "").strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("not a JSON object")
        clean = {}
        if "cores" in data:
            clean["cores"] = max(1, int(data["cores"]))
        if "ram_gb" in data:
            clean["ram_gb"] = float(data["ram_gb"])
        if "gpu" in data:
            clean["gpu"] = bool(data["gpu"])
        return clean
    except (TypeError, ValueError):
        print(f"VOICE-EAR ignored an unreadable {PROFILE_ENV}.", flush=True)
        return {}


def plan_profile(cores, ram_gb, gpu):
    """A small machine keeps its workers modest."""
    small = cores <= 4 or (ram_gb is not None and ram_gb <= 8.5)
    # os.cpu_count() is a ceiling, not a plan: one core always stays with the user.
    threads = max(1, min(4, cores - 1))
    return {"cores": cores, "ram_gb": ram_gb, "gpu": gpu, "small": small, "threads": threads}


def machine_profile(whisperer):
    """Ask the machine, once: cores, memory, a usable graphics card (Angela's low-end rule)."""
    cores = os.cpu_count() or 2
    ram_gb = None
    try:
        import psutil
        ram_gb = round(psutil.virtual_memory().total / 2 ** 30, 1)
    except Exception:
        pass
    try:
        gpu = bool(whisperer.detect_cuda())
    except Exception:
        gpu = False
    injected = injected_profile()
    profile = plan_profile(injected.get("cores", cores), injected.get("ram_gb", ram_gb),
                           injected.get("gpu", gpu))
    profile["injected"] = bool(injected)
    profile["priority"] = "normal"
    if profile["small"]:
        try:
            import psutil
            process = psutil.Process()
            if os.name == "nt":
                process.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
            else:
                process.nice(5)
            profile["priority"] = "below-normal"
        except Exception:
            profile["priority"] = "normal (could not lower)"
    return profile


class Recognizer:
    """faster-whisper with the configured model; the processor when the card fails."""

    def __init__(self, whisperer, profile, notify):
        self.w = whisperer
        self.profile = profile
        self.notify = notify
        self.model = None
        self.key = None
        self.cuda_failed = False

    def config(self):
        return self.w.load_config(str(Path(self.w.__file__).with_name("config.yaml")))

    def describe(self):
        try:
            config = self.config()
            name = str(config.get("model", "base") or "base").strip()
            device, compute = self.w.resolve_local_device(config)
        except (Exception, SystemExit):
            name, device, compute = "base", "cpu", "int8"
        if self.profile.get("injected") and not self.profile.get("gpu"):
            device, compute = "cpu", "int8"     # a test machine without a graphics card
        return name, device, compute

    def _load(self):
        name, device, compute = self.describe()
        if self.cuda_failed:
            device, compute = "cpu", "int8"
        key = (name, device, compute)
        if self.key != key:
            from faster_whisper import WhisperModel
            options = {"device": device, "compute_type": compute}
            if device == "cpu":
                options.update(cpu_threads=self.profile["threads"], num_workers=1)
            started = time.monotonic()
            source = self.w.local_model_source(name)     # the copy on the disk: no network wait
            self.model = WhisperModel(source, **options)
            self.key = key
            where = "from this computer" if source != name else "by name (may download)"
            print(f"VOICE-EAR model {name} loaded on {device} ({compute}) "
                  f"in {time.monotonic() - started:.2f}s, {where}", flush=True)
        return self.model, name, device

    def transcribe(self, audio, language=None, hint=""):
        while True:
            model, name, device = self._load()
            try:
                # One Whisper window (30 s) is written down without timestamps, as before. A
                # longer turn needs them: without, faster-whisper cuts it blindly every 30 s
                # and a word on the cut can be lost (a long request may last three minutes).
                segments, info = model.transcribe(
                    audio, language=language or None, task="transcribe",
                    beam_size=2 if device == "cuda" else 1, vad_filter=False,
                    condition_on_previous_text=False, initial_prompt=hint or None,
                    without_timestamps=len(audio) <= WHISPER_WINDOW_S * vms.SAMPLE_RATE)
                pieces = list(segments)
            except Exception as exc:
                if device == "cuda" and not self.cuda_failed:
                    self.cuda_failed = True
                    self.key = None
                    print(f"VOICE-EAR graphics-card recognition failed ({type(exc).__name__}: {exc}); "
                          "using the processor from now on.", flush=True)
                    self.notify("stt_cpu")
                    continue
                raise
            return {
                "text": "".join(p.text for p in pieces).strip(),
                "language": getattr(info, "language", None) or language or "",
                "stats": [{"no_speech_prob": float(getattr(p, "no_speech_prob", 0) or 0),
                           "avg_logprob": float(getattr(p, "avg_logprob", 0) or 0),
                           "compression_ratio": float(getattr(p, "compression_ratio", 0) or 0)}
                          for p in pieces],
                "model": name, "device": device,
            }


class Ear:
    def __init__(self, send, whisperer):
        import numpy as np
        self.np = np
        self.send = send
        self.profile = machine_profile(whisperer)
        try:
            self.vad = SileroVAD()
        except Exception as exc:
            print(f"VOICE-EAR Silero could not start ({type(exc).__name__}: {exc}); "
                  "using simple voice detection.", flush=True)
            self.vad = EnergyVAD()
        self.recognizer = Recognizer(whisperer, self.profile, self.notice)
        self.smart = SmartTurn.load(self.profile)
        self.work = queue.Queue(maxsize=QUEUE_FRAMES)
        self.decodes = queue.Queue()
        self.session = None
        self.settings = vms.validate_settings({})
        self.language = None
        self.hint = ""
        self.turn_id = 0
        self.turn_seq = 0
        self.listening = False
        self.mode = "listen"          # "listen": the user's turn · "watch": hers (talking over her)
        self.barge = None
        self.hold = False             # Phase 3: watching while a spoken request runs; nothing takes the turn
        self.watch_turn = 0
        self.barge_token = 0
        self.barge_result = None
        self.echo_floor = ECHO_FLOOR_DB
        self.endpointer = self._endpointer()
        self.buffer = np.zeros(0, dtype=np.float32)
        self.last_level = 0.0
        self.dropped_frames = 0
        self.stopped = threading.Event()
        threading.Thread(target=self._process, name="voice-ear-listen", daemon=True).start()
        threading.Thread(target=self._decode_loop, name="voice-ear-decode", daemon=True).start()
        name, device, compute = self.recognizer.describe()
        p = self.profile
        print(f"VOICE-EAR profile{' (INJECTED for a test)' if p.get('injected') else ''}: "
              f"cores={p['cores']} ram={p['ram_gb']}GB gpu={'yes' if p['gpu'] else 'no'} "
              f"-> vad={self.vad.name} turn={'smart-turn' if self.smart else 'classic'} stt={name} on {device} "
              f"({compute}), cpu_threads={p['threads']}, priority={p['priority']}", flush=True)

    def _endpointer(self, answer=False):
        """``answer``: this turn answers her yes-or-no question, so one short word counts."""
        preset = vms.PRESETS[self.settings["preset"]]
        return Endpointer(preset["check"], preset["cap"], vms.looks_unfinished,
                          turn_s=preset["turn"] if self.smart else None,
                          sure=self._smart_sure if self.smart else None,
                          min_speech_s=ANSWER_MIN_SPEECH_S if answer else MIN_SPEECH_S,
                          gate_s=preset["gate"])

    def _barge(self):
        preset = vms.PRESETS[self.settings["preset"]]
        if self.hold:
            return BargeWatch(preset["barge"], backchannel_s=HOLD_MAX_S, end_s=HOLD_END_S,
                              gate_s=preset["gate"])
        return BargeWatch(preset["barge"])

    def describe(self):
        name, device, compute = self.recognizer.describe()
        return {"vad": self.vad.name, "turn": "smart-turn+words" if self.smart else "classic+words",
                "stt": f"faster-whisper:{name}", "device": device, "profile": self.profile}

    def _smart_sure(self, windows):
        """Smart Turn on the last 8 s of this turn: is the user finished? (listen thread, ~50 ms)"""
        np = self.np
        started = time.monotonic()
        try:
            prob = self.smart.probability(np.concatenate(windows[-SMART_TURN_WINDOWS:]).astype(np.float32))
        except Exception as exc:
            print(f"VOICE-EAR Smart Turn failed ({type(exc).__name__}); the words decide.", flush=True)
            return False
        sure = prob >= vms.SMART_TURN_SURE
        print(f"VOICE-EAR turn {self.turn_id}: Smart Turn {prob:.2f} in {(time.monotonic() - started) * 1000:.0f}ms"
              f" -> {'finished: writing it down now' if sure else 'maybe a pause: waiting'}", flush=True)
        return sure

    def _louder_than_echo(self, window, prob):
        """Whatever of her voice the echo canceller lets through is quieter than a person
        talking next to the microphone: follow that rest, and ask for 6 dB more."""
        rms = float(self.np.sqrt(self.np.mean(window * window)))
        db = 20 * math.log10(max(rms, 1e-6))
        if prob < 0.3:
            # Falls at once, rises slowly: one loud moment never raises the bar much.
            self.echo_floor = db if db < self.echo_floor else self.echo_floor + 0.05 * (db - self.echo_floor)
        return db >= max(self.echo_floor + ECHO_MARGIN_DB, BARGE_MIN_DB)

    def notice(self, code):
        self.send({"event": "notice", "session_id": self.session, "code": code})

    # ------------------------------------------------------------ inputs
    def audio(self, payload):
        try:
            self.work.put_nowait(("pcm", payload))
        except queue.Full:
            self.dropped_frames += 1

    def control(self, message):
        self.work.put(("control", message))

    def stop(self):
        self.stopped.set()
        self.work.put(("stop", None))
        self.decodes.put(None)

    # ---------------------------------------------------------- listening
    def _process(self):
        while not self.stopped.is_set():
            item, value = self.work.get()
            try:
                if item == "stop":
                    return
                if item == "control":
                    self._control(value)
                elif item == "pcm":
                    self._pcm(value)
                elif item == "decoded":
                    self._decoded(*value)
            except Exception as exc:
                import traceback
                traceback.print_exc()
                self.send({"event": "error", "session_id": self.session, "turn_id": self.turn_id,
                           "code": "ear_failed", "detail": type(exc).__name__})

    def _control(self, message):
        action = message.get("action")
        if action == "begin":
            self.session = str(message.get("session_id") or "")
            self.settings = vms.validate_settings(message.get("settings") or {})
            self.hint = vms.clean_hint(message.get("hint", ""))
            fixed = self.settings["language"]
            self.language = None if fixed == "auto" else fixed
            self.listening = False
            self.turn_seq += 1
            self.endpointer = self._endpointer()
            self.decodes.put(("warm", self.turn_seq, None, None))
            self.send({"event": "begun", "session_id": self.session, **self.describe()})
            print(f"VOICE-EAR session {self.session}: preset={self.settings['preset']} "
                  f"language={self.settings['language']}", flush=True)
        elif action == "listen":
            if message.get("session_id") != self.session:
                return
            barge = self.barge if self.mode == "watch" and not self.hold else None
            self.turn_id = int(message.get("turn_id") or 0)
            self.turn_seq += 1
            self.listening = True
            self.mode, self.barge, self.barge_result, self.hold = "listen", None, None, False
            self.endpointer = self._endpointer(message.get("answer") is True)
            self.buffer = self.np.zeros(0, dtype=self.np.float32)
            if barge is not None and barge.state == "talking":
                # She finished while the user was already talking: their first words stay.
                print(f"VOICE-EAR turn {self.turn_id}: begun while she finished "
                      f"({barge.speech * WINDOW_S:.2f}s of speech so far)", flush=True)
                self._act(self.endpointer.adopt(barge.windows, barge.speech, barge.silence))
            else:
                self.vad.reset()
        elif action == "watch":
            # Her answer is playing in her own voice: listen for the user talking over her.
            if message.get("session_id") != self.session:
                return
            self.watch_turn = self.turn_id = int(message.get("turn_id") or 0)
            self.turn_seq += 1
            self.listening = True
            self.hold = message.get("hold") is True   # she is working, not speaking (Phase 3)
            self.mode, self.barge, self.barge_result = "watch", self._barge(), None
            self.echo_floor = ECHO_FLOOR_DB
            self.vad.reset()
            self.buffer = self.np.zeros(0, dtype=self.np.float32)
        elif action in ("barge_resume", "barge_take"):
            if (message.get("session_id") != self.session or self.mode != "watch" or self.barge is None
                    or message.get("token") != self.barge_token):
                return     # stale: she finished, or the user went on talking
            if action == "barge_resume":
                self.barge.reset()                       # only "mm-hm" (or her own echo): she goes on
                self.barge_result = None
            else:
                self._take_turn(self.barge_result)       # a short real interruption: "stop", "wait"
        elif action == "pause":
            self.listening = False
            self.mode, self.barge, self.hold = "listen", None, False
            self.turn_seq += 1
        elif action == "end":
            print(f"VOICE-EAR session {self.session} ended; dropped frames={self.dropped_frames}", flush=True)
            self.session = None
            self.listening = False
            self.mode, self.barge, self.hold = "listen", None, False
            self.turn_seq += 1

    def _pcm(self, payload):
        if not self.listening or not self.session:
            return
        np = self.np
        samples = np.frombuffer(payload, dtype="<i2").astype(np.float32) / 32768.0
        if samples.size:
            rms = float(np.sqrt(np.mean(samples * samples)))
            level = min(1.0, max(0.0, (20 * math.log10(max(rms, 1e-6)) + 60.0) / 50.0))
            now = time.monotonic()
            if now - self.last_level >= LEVEL_EVERY_S:
                self.last_level = now
                self.send({"event": "level", "session_id": self.session, "turn_id": self.turn_id,
                           "level": round(level, 3), "speaking": bool(self.endpointer.active)})
        self.buffer = np.concatenate([self.buffer, samples])
        while self.listening and self.buffer.size >= WINDOW:
            window, self.buffer = self.buffer[:WINDOW].copy(), self.buffer[WINDOW:]
            prob = self.vad(window)
            if self.mode == "watch":
                self._barge_act(self.barge.feed(window, prob, self._louder_than_echo(window, prob)))
            else:
                self._act(self.endpointer.feed(window, prob))

    def _act(self, action):
        if not action:
            return
        kind = action[0]
        if kind == "start":
            self.send({"event": "speech_start", "session_id": self.session, "turn_id": self.turn_id})
        elif kind == "dropped":
            self.send({"event": "dropped", "session_id": self.session, "turn_id": self.turn_id,
                       "reason": action[1]})
        elif kind == "trial":
            self.decodes.put(("trial", self.turn_seq, action[1], action[2]))
        elif kind == "decode":
            ep = self.endpointer
            if len(ep.windows) >= ep.limit:
                print(f"VOICE-EAR turn {self.turn_id}: {MAX_UTTERANCE_S:.0f}s reached; "
                      "writing down what was said", flush=True)
            elif ep.gated():
                print(f"VOICE-EAR turn {self.turn_id}: a long request ({ep.speech * WINDOW_S:.1f}s of speech) "
                      f"ended after {ep.silence * WINDOW_S:.1f}s of silence (the sound gate)", flush=True)
            self.decodes.put(("final", self.turn_seq, None, action[1]))
        elif kind == "final":
            self._final(action[1])

    # ------------------------------------------------------ talking over her
    def _barge_act(self, action):
        if not action:
            return
        kind = action[0]
        if kind == "pause":
            if self.hold:
                print(f"VOICE-EAR turn {self.watch_turn}: the user is talking while she works", flush=True)
            else:
                print(f"VOICE-EAR turn {self.watch_turn}: the user is talking over her; her voice pauses", flush=True)
            self.send({"event": "barge_start", "session_id": self.session, "turn_id": self.watch_turn})
        elif kind == "long" and self.hold:
            # Talking for more than HOLD_MAX_S while she works: let it go and keep watching.
            print(f"VOICE-EAR turn {self.watch_turn}: {HOLD_MAX_S:.0f}s of talk while she works; let go", flush=True)
            self.send({"event": "hold_long", "session_id": self.session, "turn_id": self.watch_turn})
            self.barge.reset()
        elif kind == "long":
            # Too long for "mm-hm": a real interruption. The words go on as the next turn.
            self.send({"event": "barge_in", "session_id": self.session, "turn_id": self.watch_turn,
                       "reason": "long"})
            self._take_turn()
        elif kind == "short":
            # Short: maybe only "mm-hm". Write it down; the session decides. While she works
            # ("hold") it is a whole phrase ("stop", or words to steer her): no "mm-hm" hint.
            self.barge_token += 1
            self.decodes.put(("hold" if self.hold else "barge", self.turn_seq, self.barge_token, action[1]))

    def _take_turn(self, trial=None):
        """The user talked over her: what they are saying becomes their next turn, from its
        first word (the audio heard while she spoke is kept)."""
        barge = self.barge
        if trial is not None and barge.short_speech != barge.speech:
            trial = None   # the user said more after those words: write the whole turn down again
        self.mode, self.barge, self.barge_result = "listen", None, None
        self.turn_id = self.watch_turn + 1
        self.turn_seq += 1
        self.endpointer = self._endpointer()
        print(f"VOICE-EAR turn {self.turn_id}: begun over her answer "
              f"({barge.speech * WINDOW_S:.2f}s of speech so far)", flush=True)
        self._act(self.endpointer.adopt(barge.windows, barge.speech, barge.silence, trial))

    def _barge_decoded(self, seq, token, result):
        barge = self.barge
        if seq != self.turn_seq or self.mode != "watch" or barge is None or token != self.barge_token:
            return    # she finished, or the user went on talking: this short sound is stale
        if barge.state != "short":
            return
        if result.get("error"):
            result = {"text": "", "stats": [], "language": ""}
        self.barge_result = result
        self.send({"event": "barge_short", "session_id": self.session, "turn_id": self.watch_turn,
                   "token": token, "text": result.get("text", "")[:vms.MAX_TURN_TEXT],
                   "language": result.get("language") or "",
                   "stats": result.get("stats") or [], "decode_ms": result.get("decode_ms")})

    def _decoded(self, kind, seq, token, result):
        if kind in ("barge", "hold"):
            self._barge_decoded(seq, token, result)
            return
        if seq != self.turn_seq or not self.listening:
            return    # an old turn, or the session moved on
        if result.get("error"):
            self.endpointer.reset()
            self.send({"event": "error", "session_id": self.session, "turn_id": self.turn_id,
                       "code": "stt_failed", "detail": result["error"]})
            return
        self._act(self.endpointer.decoded(kind, token, result))

    def _final(self, result):
        reason = vms.phantom_reason(result.get("text", ""), result.get("stats"))
        if reason:
            print(f"VOICE-EAR turn {self.turn_id}: dropped ({reason})", flush=True)
            self.send({"event": "dropped", "session_id": self.session, "turn_id": self.turn_id,
                       "reason": reason})
            return
        if self.language is None and result.get("language") in ("en", "es"):
            self.language = result["language"]   # fixed after the first turn
        self.listening = False                     # half-duplex: she answers next
        self.turn_seq += 1
        print(f"VOICE-EAR turn {self.turn_id}: {len(result['text'])} characters, "
              f"speech={result.get('speech_seconds')}s, decode={result.get('decode_ms')}ms "
              f"on {result.get('device')}", flush=True)
        self.send({"event": "final", "session_id": self.session, "turn_id": self.turn_id,
                   "text": result["text"][:vms.MAX_TURN_TEXT], "language": result.get("language") or "",
                   "speech_seconds": result.get("speech_seconds"), "decode_ms": result.get("decode_ms")})

    # ---------------------------------------------------------- recognition
    def _decode_loop(self):
        np = self.np
        while True:
            job = self.decodes.get()
            if job is None:
                return
            kind, seq, token, windows = job
            started = time.monotonic()
            try:
                if kind == "warm":
                    # A cold model is many times slower: decode one second of silence first.
                    self.recognizer.transcribe(np.zeros(vms.SAMPLE_RATE, dtype=np.float32),
                                               self.language or vms.EDITION_LANGUAGE,
                                               vms.turn_hint(self.language, self.hint))
                    print(f"VOICE-EAR warm in {time.monotonic() - started:.2f}s", flush=True)
                    continue
                if seq != self.turn_seq:
                    continue
                audio = np.concatenate(windows).astype(np.float32)
                hint = vms.turn_hint(self.language, self.hint)
                heard = audio
                if kind == "barge":    # a short sound over her answer: most often "okay" or "yeah"
                    hint = vms.BACKCHANNEL_HINT.get(self.language) or vms.BACKCHANNEL_HINT[vms.EDITION_LANGUAGE]
                else:                  # the user's own words: a short turn gets silence around it
                    heard = with_silence(audio, np)
                result = self.recognizer.transcribe(heard, self.language, hint)
                if heard is not audio:     # the stricter "no words" test (vms.PADDED_NO_SPEECH)
                    for stat in result.get("stats") or ():
                        stat["padded"] = True
                result["decode_ms"] = round((time.monotonic() - started) * 1000)
                print(f"VOICE-EAR decode {kind}: {audio.size / vms.SAMPLE_RATE:.2f}s of audio "
                      f"in {result['decode_ms']}ms", flush=True)
            except Exception as exc:
                import traceback
                traceback.print_exc()
                if kind == "warm":
                    continue
                result = {"error": type(exc).__name__}
            self.work.put(("decoded", (kind, seq, token, result)))


def main():
    connection = socket.create_connection(("127.0.0.1", int(sys.argv[1])), timeout=15)
    connection.settimeout(None)
    lock = threading.Lock()

    def send(event):
        data = vms.pack_wire(vms.WIRE_JSON, event)
        with lock:
            connection.sendall(data)

    send({"token": os.environ.pop("TLAMATINI_VOICE_TOKEN", "")})
    quiet_loader_errors()          # before any library loads: a damaged one is reported, not a box
    loaded = load_ear_libraries()
    print("VOICE-EAR graphics-card library from her voice files: %s." % (
        ", ".join(loaded) or "none (speech is recognized on the processor)"), flush=True)
    import whisperer
    ear = Ear(send, whisperer)
    send({"event": "ready", **ear.describe()})
    print("READY: Voice Mode Ear. No microphone of this computer is opened.", flush=True)
    reader = connection.makefile("rb")
    try:
        while True:
            frame = vms.read_wire(reader)
            if frame is None:
                break
            kind, payload = frame
            if kind == vms.WIRE_PCM:
                ear.audio(payload)
            elif payload.get("action") == "shutdown":
                break
            else:
                ear.control(payload)
    finally:
        ear.stop()
        reader.close()
        connection.close()
        print("Voice Mode Ear stopped.", flush=True)


if __name__ == "__main__":
    main()
