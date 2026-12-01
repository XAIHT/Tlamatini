# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode Mouth: her voice, sentence by sentence (Phase 2).

An internal resident worker, launched by ``agent/voice_mode_runtime.py`` exactly like
the Ear: no shell, no window, a private loopback socket and a one-time token, frames
in the ``voice_mode_settings`` wire format. The web process sends one sentence at a
time; the Mouth answers with a JSON ``speech`` header (sample rate, length, loudness
envelope), the 16-bit PCM in pieces, and a ``speech_end`` trailer. Nothing is written
to disk. Diagnostics go to stdout, which the web process relays into the main
Tlamatini log as ``[VoiceMouth]`` - lengths and timings only, never the words.

Female voices only, like Talker: every voice id is checked against the female list and
a male id is refused (``MaleVoiceForbiddenError``), never replaced by another voice.

Engines (Phase 0, RESULTS.md section 9, Angela's choice):
  1. Kokoro on an NVIDIA graphics card (CUDA): Bella in English, Dora in Spanish.
  2. Supertonic 3 on the processor, for computers without one.
  If neither starts, the worker says so and the page speaks with the browser voice.
Model files are read from TLAMATINI_VOICE_MODELS; this worker never downloads.
"""
import json
import os
from pathlib import Path
import queue
import socket
import sys
import threading
import time
import traceback

# In source this is agent/; in a carried runtime it is the installation root.
_SETTINGS_ROOT = str(Path(__file__).resolve().parents[2])
if _SETTINGS_ROOT not in sys.path:
    sys.path.insert(0, _SETTINGS_ROOT)
import voice_mode_settings as vms  # noqa: E402

PCM_CHUNK_BYTES = 64 * 1024        # well under the wire limit
ENVELOPE_MS = 20                   # one loudness value per 20 ms, for lip-sync
TARGET_DB = -20.0                  # every engine speaks at the same loudness
PEAK = 0.95
MAX_TEXT = 1000
LANGUAGES = ("en", "es")
KOKORO_VOICES = {"en": "af_bella", "es": "ef_dora"}      # Angela's blind choice, 2026-11-28
KOKORO_LANG = {"en": "en-us", "es": "es-419"}           # Latin-American Spanish, never Spain's "es"
SUPERTONIC_VOICES = {"en": "F1", "es": "F1"}
KOKORO_FEMALE = ("af_", "bf_", "ef_", "ff_", "hf_", "if_", "jf_", "pf_", "zf_")
SUPERTONIC_FEMALE = frozenset({"F1", "F2", "F3", "F4", "F5"})
CUDA_DEFAULT = Path(r"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA")


class MaleVoiceForbiddenError(ValueError):
    """Tlamatini is female: a male voice is refused, never substituted (Talker's contract)."""


def female_voice(engine, voice):
    voice = str(voice or "")
    if engine == "kokoro" and voice.startswith(KOKORO_FEMALE):
        return voice
    if engine == "supertonic" and voice in SUPERTONIC_FEMALE:
        return voice
    raise MaleVoiceForbiddenError("'%s' is not a female %s voice: Tlamatini never speaks with a male "
                                  "voice." % (voice, engine))


def machine():
    """The machine to plan for: the injected test profile (TLAMATINI_VOICE_PROFILE), or this one."""
    injected = {}
    raw = os.environ.get("TLAMATINI_VOICE_PROFILE", "").strip()
    if raw:
        try:
            injected = json.loads(raw) if raw.startswith("{") else {}
        except ValueError:
            injected = {}
    try:
        cores = int(injected.get("cores") or os.cpu_count() or 2)
    except (TypeError, ValueError):
        cores = os.cpu_count() or 2
    return {"cores": max(1, cores), "gpu": injected.get("gpu"), "injected": bool(injected)}


def threads_for(cores):
    """Leave the interface its cores: two threads on a 4-core computer, at most four."""
    return max(1, min(4, cores // 2))


def _cuda_folders():
    folders = []
    try:
        import importlib.util
        spec = importlib.util.find_spec("nvidia.cudnn")
        if spec is not None and spec.submodule_search_locations:
            folders.append(Path(list(spec.submodule_search_locations)[0]) / "bin")
    except (ImportError, ValueError):
        pass
    cuda = os.environ.get("CUDA_PATH", "").strip()
    roots = [Path(cuda)] if cuda else sorted(CUDA_DEFAULT.glob("v*"), reverse=True)[:1]
    for root in roots:
        folders += [root / "bin" / "x64", root / "bin"]
    return [folder for folder in folders if folder.is_dir()]


def enable_cuda_libraries():
    """Let Windows find CUDA and cuDNN for onnxruntime (the Phase 0 recipe)."""
    added = []
    for folder in _cuda_folders():
        try:
            os.add_dll_directory(str(folder))
        except (OSError, AttributeError):
            continue
        os.environ["PATH"] = str(folder) + os.pathsep + os.environ.get("PATH", "")
        added.append(str(folder))
    return added


class KokoroEngine:
    name = "kokoro"

    def __init__(self, models, gpu, threads):
        import numpy as np
        import onnxruntime as rt
        from kokoro_onnx import Kokoro
        rt.set_default_logger_severity(3)   # errors only: its warnings are wide-character noise in the log
        voices = models / "kokoro" / "voices-v1.0.bin"
        if gpu:
            model = models / "kokoro_gpu" / "kokoro-v1.0.fp16-gpu.onnx"
            # HEURISTIC: an exhaustive cuDNN search would run again for every sentence length.
            providers = [("CUDAExecutionProvider", {"cudnn_conv_algo_search": "HEURISTIC"}), "CPUExecutionProvider"]
        else:
            model = models / "kokoro" / "kokoro-v1.0.int8.onnx"
            providers = ["CPUExecutionProvider"]
        for path in (model, voices):
            if not path.is_file():
                raise FileNotFoundError("missing voice model file %s" % path.name)
        options = rt.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        options.log_severity_level = 3
        session = rt.InferenceSession(str(model), sess_options=options, providers=providers)
        active = session.get_providers()[0]
        if gpu and active != "CUDAExecutionProvider":
            raise RuntimeError("CUDA did not start (onnxruntime chose %s)" % active)
        self.device = "cuda" if active == "CUDAExecutionProvider" else "cpu"
        self.kokoro = Kokoro.from_session(session, str(voices))
        self.np = np
        self.voices = dict(KOKORO_VOICES)

    def synthesize(self, text, language, voice, speed):
        samples, rate = self.kokoro.create(text, voice=voice, speed=speed, lang=KOKORO_LANG[language])
        return self.np.asarray(samples, dtype=self.np.float32).reshape(-1), int(rate)


class SupertonicEngine:
    name = "supertonic"

    def __init__(self, models, threads):
        import numpy as np
        from supertonic import TTS
        folder = models / "supertonic-3"
        if not (folder / "onnx" / "vocoder.onnx").is_file():
            raise FileNotFoundError("missing the Supertonic 3 model files")
        self.tts = TTS(model="supertonic-3", model_dir=str(folder), auto_download=False,
                       intra_op_num_threads=threads, inter_op_num_threads=1)
        self.styles = {}
        self.device = "cpu"
        self.np = np
        self.voices = dict(SUPERTONIC_VOICES)

    def synthesize(self, text, language, voice, speed):
        style = self.styles.get(voice)
        if style is None:
            style = self.styles[voice] = self.tts.get_voice_style(voice)
        samples, _durations = self.tts.synthesize(text, voice_style=style, speed=1.05 * speed, lang=language)
        return self.np.asarray(samples, dtype=self.np.float32).reshape(-1), int(self.tts.sample_rate)


def choose_engine(models, plan):
    """Kokoro on the graphics card, else Supertonic on the processor; the reasons when neither."""
    forced = os.environ.get("TLAMATINI_VOICE_ENGINE", "").strip().lower()
    threads = threads_for(plan["cores"])
    problems = []
    if forced == "none":
        return None, ["no neural voice was asked for (TLAMATINI_VOICE_ENGINE=none)"], threads
    if models is None or not Path(models).is_dir():
        return None, ["the voice model files are not on this computer"], threads
    models = Path(models)
    if forced in ("", "kokoro") and plan["gpu"] is not False:
        enable_cuda_libraries()
        try:
            return KokoroEngine(models, True, threads), problems, threads
        except Exception as exc:  # noqa: BLE001 - the next engine is the answer
            problems.append("Kokoro on the graphics card: %s" % (str(exc).splitlines() or ["?"])[0][:200])
    if forced == "kokoro-cpu":
        try:
            return KokoroEngine(models, False, threads), problems, threads
        except Exception as exc:  # noqa: BLE001
            problems.append("Kokoro on the processor: %s" % (str(exc).splitlines() or ["?"])[0][:200])
    if forced in ("", "supertonic"):
        try:
            return SupertonicEngine(models, threads), problems, threads
        except Exception as exc:  # noqa: BLE001
            problems.append("Supertonic: %s" % (str(exc).splitlines() or ["?"])[0][:200])
    return None, problems, threads


def prepare(np, samples, rate):
    """Same loudness for every engine; 16-bit PCM and a 20 ms loudness envelope (0..1)."""
    samples = np.asarray(samples, dtype=np.float32).reshape(-1)
    if samples.size == 0:
        return b"", []
    rms = float(np.sqrt(np.mean(samples ** 2)) + 1e-9)
    samples = samples * (10 ** (TARGET_DB / 20) / rms)
    peak = float(np.max(np.abs(samples)) + 1e-9)
    if peak > PEAK:
        samples = samples * (PEAK / peak)
    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype("<i2").tobytes()
    step = max(1, int(rate * ENVELOPE_MS / 1000))
    count = samples.size // step
    if count:
        frames = samples[:count * step].reshape(count, step)
        levels = np.sqrt(np.mean(frames ** 2, axis=1))
        top = float(np.max(levels)) or 1.0
        envelope = [round(float(level) / top, 2) for level in levels]
    else:
        envelope = []
    return pcm, envelope


class Mouth:
    """One synthesis thread: sentences in order; a cancelled turn's sentences are dropped."""

    def __init__(self, send, send_pcm, engine):
        self.send = send
        self.send_pcm = send_pcm
        self.engine = engine
        self.jobs = queue.Queue()
        self.lock = threading.Lock()
        self.cancelled = {}        # session -> the highest skipped turn (-1: none; her greeting is turn 0)
        self.ended = set()
        self.thread = threading.Thread(target=self._loop, name="voice-mouth-synth", daemon=True)
        self.thread.start()

    def control(self, message):
        action = message.get("action")
        session = str(message.get("session_id") or "")
        if action == "speak":
            with self.lock:
                self.ended.discard(session)
            self.jobs.put(message)
        elif action == "cancel":
            with self.lock:
                turn = int(message.get("turn_id") or 0)
                self.cancelled[session] = max(self.cancelled.get(session, -1), turn)
        elif action == "end":
            with self.lock:
                self.ended.add(session)

    def stop(self):
        self.jobs.put(None)

    def _dropped(self, session, turn):
        with self.lock:
            return session in self.ended or self.cancelled.get(session, -1) >= turn

    def _loop(self):
        while True:
            job = self.jobs.get()
            if job is None:
                return
            session = str(job.get("session_id") or "")
            turn = int(job.get("turn_id") or 0)
            sentence = int(job.get("sentence_id") or 0)
            base = {"session_id": session, "turn_id": turn, "sentence_id": sentence}
            if self._dropped(session, turn):
                continue
            try:
                self._speak(job, base, session, turn)
            except MaleVoiceForbiddenError as exc:
                print("VOICE-MOUTH refused: %s" % exc, flush=True)
                self.send({"event": "speech_error", **base, "code": "male_voice_forbidden"})
            except Exception as exc:  # noqa: BLE001 - one sentence fails, the session goes on
                traceback.print_exc()
                self.send({"event": "speech_error", **base, "code": "synthesis_failed",
                           "detail": type(exc).__name__})

    def _speak(self, job, base, session, turn):
        engine = self.engine
        language = "es" if job.get("language") == "es" else "en"
        voice = female_voice(engine.name, engine.voices[language])
        text = str(job.get("text") or "").strip()[:MAX_TEXT]
        if not text:
            self.send({"event": "speech_error", **base, "code": "empty"})
            return
        try:
            speed = min(1.3, max(0.8, float(job.get("speed") or 1.0)))
        except (TypeError, ValueError):
            speed = 1.0
        started = time.monotonic()
        samples, rate = engine.synthesize(text, language, voice, speed)
        synth_ms = round((time.monotonic() - started) * 1000)
        pcm, envelope = prepare(engine.np, samples, rate)
        if self._dropped(session, turn):
            return
        audio_ms = round(len(pcm) / 2 / rate * 1000) if rate else 0
        print("VOICE-MOUTH sentence %s.%s: %s characters -> %s ms of audio in %s ms (%s, %s)" % (
            turn, base["sentence_id"], len(text), audio_ms, synth_ms, engine.name, voice), flush=True)
        self.send({"event": "speech", **base, "rate": rate, "samples": len(pcm) // 2, "audio_ms": audio_ms,
                   "synth_ms": synth_ms, "engine": engine.name, "voice": voice,
                   "envelope_ms": ENVELOPE_MS, "envelope": envelope})
        complete = True
        for start in range(0, len(pcm), PCM_CHUNK_BYTES):
            if self._dropped(session, turn):
                complete = False
                break
            self.send_pcm(pcm[start:start + PCM_CHUNK_BYTES])
        self.send({"event": "speech_end", **base, "complete": complete})


def main():
    connection = socket.create_connection(("127.0.0.1", int(sys.argv[1])), timeout=15)
    connection.settimeout(None)
    lock = threading.Lock()

    def send(event):
        data = vms.pack_wire(vms.WIRE_JSON, event)
        with lock:
            connection.sendall(data)

    def send_pcm(chunk):
        data = vms.pack_wire(vms.WIRE_PCM, chunk)
        with lock:
            connection.sendall(data)

    send({"token": os.environ.pop("TLAMATINI_VOICE_TOKEN", "")})
    plan = machine()
    models = os.environ.get("TLAMATINI_VOICE_MODELS", "").strip() or None
    started = time.monotonic()
    engine, problems, threads = choose_engine(models, plan)
    for problem in problems:
        print("VOICE-MOUTH could not use %s" % problem, flush=True)
    ready = {"event": "ready", "threads": threads, "injected": plan["injected"],
             "problems": problems[:4]}
    if engine is None:
        ready.update({"engine": "none", "device": "", "voices": {}})
        print("READY: Voice Mode Mouth without a neural voice; the page will use the browser voice.",
              flush=True)
    else:
        for language in LANGUAGES:      # a cold engine is slow: warm both voices before the first answer
            engine.synthesize("Hola." if language == "es" else "Hello.", language,
                              female_voice(engine.name, engine.voices[language]), 1.0)
        ready.update({"engine": engine.name, "device": engine.device, "voices": engine.voices,
                      "load_ms": round((time.monotonic() - started) * 1000)})
        print("READY: Voice Mode Mouth: %s on %s (%s threads), voices %s, loaded in %.1fs." % (
            engine.name, engine.device, threads, engine.voices, time.monotonic() - started), flush=True)
    send(ready)
    mouth = Mouth(send, send_pcm, engine) if engine is not None else None
    reader = connection.makefile("rb")
    try:
        while True:
            frame = vms.read_wire(reader)
            if frame is None:
                break
            kind, payload = frame
            if kind != vms.WIRE_JSON:
                continue
            if payload.get("action") == "shutdown":
                break
            if mouth is not None:
                mouth.control(payload)
            elif payload.get("action") == "speak":
                send({"event": "speech_error", "session_id": payload.get("session_id"),
                      "turn_id": payload.get("turn_id"), "sentence_id": payload.get("sentence_id"),
                      "code": "no_voice"})
    finally:
        if mouth is not None:
            mouth.stop()
        reader.close()
        connection.close()
        print("Voice Mode Mouth stopped.", flush=True)


if __name__ == "__main__":
    main()
