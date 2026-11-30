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
keeps listening until the preset's cap. Recognition: faster-whisper with the model
chosen in Config -> Models, on the graphics card when it works, else the processor.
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
PREROLL_WINDOWS = 10              # ~0.3 s kept so the first syllable is never cut
MAX_UTTERANCE_S = 60.0            # then she takes the turn
LEVEL_EVERY_S = 0.1               # at most ten level events a second
QUEUE_FRAMES = 3000               # 60 s of audio waiting while a decode runs


class Endpointer:
    """One user turn: waiting -> speech -> end of turn.

    Pure logic (no audio libraries) so it is tested with fake probabilities.
    ``feed`` returns None or one action: ("start",), ("trial", token, windows),
    ("decode", windows), ("dropped", reason) or ("final", result). A decoded
    result comes back through ``decoded``. The token is the number of speech
    windows when the words check started: new speech makes an old check stale.
    At the limit the words check of the same words is the final; one still being
    decoded is waited for, never decoded again ("decode" is the one-minute limit).
    """

    def __init__(self, check_s, cap_s, unfinished, window_s=WINDOW_S):
        self.window_s = window_s
        self.check = max(1, math.ceil(check_s / window_s))
        self.cap = max(self.check + 1, math.ceil(cap_s / window_s))
        self.limit = math.ceil(MAX_UTTERANCE_S / window_s)
        self.min_speech = max(1, math.ceil(MIN_SPEECH_S / window_s))
        self.unfinished = unfinished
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
        if self.silence == self.check and self.pending != self.speech:
            self.pending = self.speech
            return ("trial", self.speech, list(self.windows))
        if self.silence >= self.cap:
            if self.trial and self.trial[0] == self.speech:
                return self._finish(self.trial[1])
            if self.pending == self.speech:
                # A slow computer: the words check of exactly these words is still being
                # decoded. Wait for it - decoding the same words again only adds a decode.
                self.closing = True
                self.awaiting = self.speech
                return None
            return self._close()
        return None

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
        text = result.get("text", "")
        if self.silence >= self.check and text and not self.unfinished(text, result.get("language")):
            return self._finish(result)
        return None

    def _finish(self, result):
        out = dict(result, speech_seconds=round(self.speech * self.window_s, 2))
        self.reset()
        return ("final", out)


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
            self.model = WhisperModel(name, **options)
            self.key = key
            print(f"VOICE-EAR model {name} loaded on {device} ({compute}) "
                  f"in {time.monotonic() - started:.2f}s", flush=True)
        return self.model, name, device

    def transcribe(self, audio, language=None, hint=""):
        while True:
            model, name, device = self._load()
            try:
                segments, info = model.transcribe(
                    audio, language=language or None, task="transcribe",
                    beam_size=2 if device == "cuda" else 1, vad_filter=False,
                    condition_on_previous_text=False, initial_prompt=hint or None,
                    without_timestamps=True)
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
        self.work = queue.Queue(maxsize=QUEUE_FRAMES)
        self.decodes = queue.Queue()
        self.session = None
        self.settings = vms.validate_settings({})
        self.language = None
        self.hint = ""
        self.turn_id = 0
        self.turn_seq = 0
        self.listening = False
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
              f"-> vad={self.vad.name} stt={name} on {device} ({compute}), cpu_threads={p['threads']}, "
              f"priority={p['priority']}", flush=True)

    def _endpointer(self):
        preset = vms.PRESETS[self.settings["preset"]]
        return Endpointer(preset["check"], preset["cap"], vms.looks_unfinished)

    def describe(self):
        name, device, compute = self.recognizer.describe()
        return {"vad": self.vad.name, "turn": "classic+words", "stt": f"faster-whisper:{name}",
                "device": device, "profile": self.profile}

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
            self.turn_id = int(message.get("turn_id") or 0)
            self.turn_seq += 1
            self.listening = True
            self.endpointer = self._endpointer()
            self.vad.reset()
            self.buffer = self.np.zeros(0, dtype=self.np.float32)
        elif action == "pause":
            self.listening = False
            self.turn_seq += 1
        elif action == "end":
            print(f"VOICE-EAR session {self.session} ended; dropped frames={self.dropped_frames}", flush=True)
            self.session = None
            self.listening = False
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
            self._act(self.endpointer.feed(window, self.vad(window)))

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
            self.decodes.put(("final", self.turn_seq, None, action[1]))
        elif kind == "final":
            self._final(action[1])

    def _decoded(self, kind, seq, token, result):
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
                   "text": result["text"][:4000], "language": result.get("language") or "",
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
                                               self.language or vms.EDITION_LANGUAGE, self.hint)
                    print(f"VOICE-EAR warm in {time.monotonic() - started:.2f}s", flush=True)
                    continue
                if seq != self.turn_seq:
                    continue
                audio = np.concatenate(windows).astype(np.float32)
                result = self.recognizer.transcribe(audio, self.language, self.hint)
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
