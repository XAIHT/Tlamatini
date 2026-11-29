# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode Phase 0 - listening spike: Silero VAD (streaming) and Smart Turn v3.2.

Measures on this machine, and on an injected modest machine (4 cores, one
thread, Below Normal priority):
  * Silero VAD v5 - the ONNX model faster-whisper already ships - run as a
    stream of 32 ms windows: time per window, speech recall, false triggers;
  * Smart Turn v3.2 (CPU, int8): time per decision, complete/incomplete accuracy;
  * feature parity: faster-whisper's NumPy log-mel versus replicas of the
    reference (transformers' Whisper feature extractor, NumPy and torch paths)
    and the effect on Smart Turn's probability.

Usage:  python spike_listening.py [--label dev|carried]
Writes: <repo>/Temp/voice_mode_phase0/results/listening_<label>.json
"""

import argparse
import json
import os
import pathlib
import statistics
import sys
import time

import numpy as np
import onnxruntime as ort
import soundfile as sf
from faster_whisper.feature_extractor import FeatureExtractor
from faster_whisper.utils import get_assets_path
from faster_whisper.vad import get_vad_model

REPO = pathlib.Path(__file__).resolve().parents[2]
BASE = REPO / "Temp" / "voice_mode_phase0"
FIXTURES = BASE / "fixtures"
SMART_TURN = BASE / "models" / "smart-turn" / "smart-turn-v3.2-cpu.onnx"
SR = 16000
WINDOW = 512


# ---------------------------------------------------------------- Silero VAD
class StreamingSilero:
    """Silero VAD v5 fed one 512-sample window at a time, as the Ear would."""

    def __init__(self, threads=1):
        opts = ort.SessionOptions()
        opts.inter_op_num_threads = 1
        opts.intra_op_num_threads = threads
        opts.enable_cpu_mem_arena = False
        opts.log_severity_level = 4
        assets = get_assets_path()
        self.enc = ort.InferenceSession(os.path.join(assets, "silero_encoder_v5.onnx"),
                                        providers=["CPUExecutionProvider"], sess_options=opts)
        self.dec = ort.InferenceSession(os.path.join(assets, "silero_decoder_v5.onnx"),
                                        providers=["CPUExecutionProvider"], sess_options=opts)
        self.reset()

    def reset(self):
        self.state = np.zeros((2, 1, 128), dtype=np.float32)
        self.context = np.zeros((1, 64), dtype=np.float32)

    def __call__(self, window):
        x = np.concatenate([self.context, window.reshape(1, -1)], axis=1).astype(np.float32)
        enc = self.enc.run(None, {"input": x})[0].reshape(1, 128)
        out, self.state = self.dec.run(None, {"input": enc, "state": self.state})
        self.context = window[-64:].reshape(1, -1).astype(np.float32)
        return float(np.asarray(out).reshape(-1)[0])


def windows_of(audio):
    n = len(audio) // WINDOW
    return audio[: n * WINDOW].reshape(n, WINDOW).astype(np.float32)


def hysteresis_segments(probs, start=0.5, end=0.35, min_windows=8):
    """Speech segments with the design's thresholds; min 8 windows = 256 ms."""
    segments, active, begin = [], False, 0
    for i, p in enumerate(probs):
        if not active and p >= start:
            active, begin = True, i
        elif active and p < end:
            active = False
            if i - begin >= min_windows:
                segments.append((begin, i))
    if active and len(probs) - begin >= min_windows:
        segments.append((begin, len(probs)))
    return segments


def energy_labels(audio):
    w = windows_of(audio)
    db = 20 * np.log10(np.sqrt(np.mean(w ** 2, axis=1) + 1e-12))
    return db > (db.max() - 35.0)


# ---------------------------------------------------------- Smart Turn input
def prepare_smart_turn(audio):
    """Reference preprocessing: keep the last 8 s, pad zeros at the START,
    then zero-mean/unit-variance normalise the whole 8 s array."""
    a = audio.astype(np.float32)
    n = 8 * SR
    a = a[-n:] if len(a) > n else np.pad(a, (n - len(a), 0))
    return ((a - a.mean()) / np.sqrt(a.var() + 1e-7)).astype(np.float32)


def slaney_mel_filters(n_fft=400, n_mels=80, sr=SR, fmin=0.0, fmax=8000.0):
    """Replica of transformers.audio_utils.mel_filter_bank(norm/mel_scale='slaney')."""
    def hz_to_mel(f):
        f = np.atleast_1d(np.asarray(f, dtype=np.float64))
        mels = 3.0 * f / 200.0
        log_region = f >= 1000.0
        mels[log_region] = 15.0 + np.log(f[log_region] / 1000.0) * (27.0 / np.log(6.4))
        return mels

    def mel_to_hz(m):
        m = np.asarray(m, dtype=np.float64)
        f = 200.0 * m / 3.0
        log_region = m >= 15.0
        f[log_region] = 1000.0 * np.exp(np.log(6.4) / 27.0 * (m[log_region] - 15.0))
        return f

    mel_freqs = np.linspace(hz_to_mel(fmin)[0], hz_to_mel(fmax)[0], n_mels + 2)
    filter_freqs = mel_to_hz(mel_freqs)
    fft_freqs = np.linspace(0, sr // 2, 1 + n_fft // 2)
    diff = np.diff(filter_freqs)
    slopes = np.expand_dims(filter_freqs, 0) - np.expand_dims(fft_freqs, 1)
    down = -slopes[:, :-2] / diff[:-1]
    up = slopes[:, 2:] / diff[1:]
    filters = np.maximum(np.zeros(1), np.minimum(down, up))
    enorm = 2.0 / (filter_freqs[2: n_mels + 2] - filter_freqs[:n_mels])
    return filters * np.expand_dims(enorm, 0)  # (201, 80)


MEL = slaney_mel_filters()


def features_numpy_reference(prepared):
    """Replica of WhisperFeatureExtractor._np_extract_fbank_features."""
    x = np.pad(prepared.astype(np.float64), (200, 200), mode="reflect")
    window = np.hanning(401)[:-1]
    n_frames = 1 + (len(x) - 400) // 160
    frames = np.lib.stride_tricks.sliding_window_view(x, 400)[::160][:n_frames] * window
    spec = np.fft.rfft(frames, n=400, axis=-1).astype(np.complex64)
    power = (np.abs(spec.astype(np.complex128)) ** 2).T
    mel = np.maximum(1e-10, MEL.T @ power)
    log_spec = np.log10(mel).astype(np.float32)[:, :-1]
    log_spec = np.maximum(log_spec, log_spec.max() - 8.0)
    return (log_spec + 4.0) / 4.0


def features_torch_reference(prepared):
    """Replica of WhisperFeatureExtractor._torch_extract_fbank_features (CPU)."""
    import torch
    wave = torch.from_numpy(prepared).to(torch.float32)
    stft = torch.stft(wave, 400, 160, window=torch.hann_window(400), return_complex=True)
    magnitudes = stft[..., :-1].abs() ** 2
    mel_spec = torch.from_numpy(MEL).to(torch.float32).T @ magnitudes
    log_spec = torch.clamp(mel_spec, min=1e-10).log10()
    log_spec = torch.maximum(log_spec, log_spec.max() - 8.0)
    return ((log_spec + 4.0) / 4.0).numpy()


class SmartTurn:
    def __init__(self, threads):
        so = ort.SessionOptions()
        so.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        so.inter_op_num_threads = 1
        so.intra_op_num_threads = threads
        so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        so.log_severity_level = 4
        self.sess = ort.InferenceSession(str(SMART_TURN), sess_options=so, providers=["CPUExecutionProvider"])
        self.input = self.sess.get_inputs()[0]
        self.fe = FeatureExtractor(feature_size=80, chunk_length=8)

    def features(self, audio):
        return self.fe(prepare_smart_turn(audio), padding=0)

    def probability(self, feats):
        out = self.sess.run(None, {self.input.name: feats[np.newaxis].astype(np.float32)})
        return float(np.asarray(out[0]).reshape(-1)[0])


# --------------------------------------------------------------- environment
def limit_to_modest_machine():
    """Inject the V1 profile: 4 logical cores, Below Normal priority."""
    try:
        import psutil
        proc = psutil.Process()
        proc.cpu_affinity([0, 1, 2, 3])
        if sys.platform == "win32":
            proc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
        return {"affinity": proc.cpu_affinity(), "priority": "below_normal"}
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}


def rss_mb():
    try:
        import psutil
        return round(psutil.Process().memory_info().rss / 1e6, 1)
    except Exception:
        return None


def ms_stats(values):
    values = sorted(values)
    return {"median_ms": round(statistics.median(values), 3),
            "p95_ms": round(values[int(0.95 * (len(values) - 1))], 3),
            "max_ms": round(values[-1], 3), "n": len(values)}


# ----------------------------------------------------------------- the runs
def silero_run(manifest, threads):
    vad = StreamingSilero(threads)
    timings, rows = [], []
    for item in manifest:
        audio, _ = sf.read(item["path"], dtype="float32")
        vad.reset()
        probs = []
        for w in windows_of(audio):
            t0 = time.perf_counter()
            probs.append(vad(w))
            timings.append((time.perf_counter() - t0) * 1000)
        probs = np.array(probs)
        row = {"id": item["id"], "kind": item["kind"],
               "segments_250ms": len(hysteresis_segments(probs)),
               "max_prob": round(float(probs.max()), 3)}
        if item["kind"] in ("complete", "complete_noisy_snr15"):
            clean = item["path"].replace("_complete_noisy_snr15.wav", "_complete.wav")
            labels = energy_labels(sf.read(clean, dtype="float32")[0])[: len(probs)]
            speech = probs[labels]
            silence = probs[~labels]
            row["speech_recall"] = round(float((speech >= 0.5).mean()), 3)
            row["silence_false_rate"] = round(float((silence >= 0.5).mean()), 3) if len(silence) else None
            first_speech = int(np.argmax(labels))
            above = np.where(probs[first_speech:] >= 0.5)[0]
            row["onset_ms"] = round(float(above[0]) * 32.0, 1) if len(above) else None
        rows.append(row)
    return {"threads": threads, "per_window": ms_stats(timings), "rows": rows}


def silero_batch_equivalence(manifest):
    """Check that the streaming wrapper reproduces faster-whisper's own batch VAD."""
    item = next(m for m in manifest if m["kind"] == "complete")
    audio, _ = sf.read(item["path"], dtype="float32")
    audio = audio[: (len(audio) // WINDOW) * WINDOW]
    batch = np.asarray(get_vad_model()(audio.reshape(1, -1))[0]).reshape(-1)
    vad = StreamingSilero(1)
    stream = np.array([vad(w) for w in windows_of(audio)])
    return {"fixture": item["id"], "windows": len(stream),
            "max_abs_difference": float(np.max(np.abs(batch - stream)))}


def smart_turn_run(manifest, threads, parity):
    st = SmartTurn(threads)
    rows, infer_ms, feature_ms = [], [], []
    parity_rows = []
    for item in manifest:
        if item["kind"] == "noise":
            continue
        audio, _ = sf.read(item["path"], dtype="float32")
        t0 = time.perf_counter()
        feats = st.features(audio)
        feature_ms.append((time.perf_counter() - t0) * 1000)
        st.probability(feats)
        runs = []
        for _ in range(5):
            t0 = time.perf_counter()
            p = st.probability(feats)
            runs.append((time.perf_counter() - t0) * 1000)
        infer_ms.extend(runs)
        expected = 1 if item["kind"] in ("complete", "complete_noisy_snr15") else 0
        rows.append({"id": item["id"], "kind": item["kind"], "lang": item["lang"],
                     "probability": round(p, 4), "expected_complete": expected,
                     "correct": (p > 0.5) == bool(expected)})
        if parity:
            prepared = prepare_smart_turn(audio)
            ref_np = features_numpy_reference(prepared)
            ref_torch = features_torch_reference(prepared)
            parity_rows.append({
                "id": item["id"], "shape": list(feats.shape),
                "max_abs_vs_numpy_reference": float(np.max(np.abs(feats - ref_np))),
                "max_abs_vs_torch_reference": float(np.max(np.abs(feats - ref_torch))),
                "prob_faster_whisper": round(p, 5),
                "prob_numpy_reference": round(st.probability(ref_np), 5),
                "prob_torch_reference": round(st.probability(ref_torch), 5)})
    by_kind = {}
    for r in rows:
        k = by_kind.setdefault(r["kind"], {"n": 0, "correct": 0, "probs": []})
        k["n"] += 1
        k["correct"] += int(r["correct"])
        k["probs"].append(r["probability"])
    summary = {k: {"accuracy": round(v["correct"] / v["n"], 3), "mean_probability": round(float(np.mean(v["probs"])), 3),
                   "n": v["n"]} for k, v in by_kind.items()}
    result = {"threads": threads, "inference": ms_stats(infer_ms), "features": ms_stats(feature_ms),
              "by_kind": summary, "rows": rows}
    if parity:
        result["parity"] = {
            "max_feature_diff_numpy": max(r["max_abs_vs_numpy_reference"] for r in parity_rows),
            "max_feature_diff_torch": max(r["max_abs_vs_torch_reference"] for r in parity_rows),
            "max_probability_diff": max(max(abs(r["prob_faster_whisper"] - r["prob_numpy_reference"]),
                                            abs(r["prob_faster_whisper"] - r["prob_torch_reference"]))
                                        for r in parity_rows),
            "same_decision_all_three": sum(
                (r["prob_faster_whisper"] > 0.5) == (r["prob_numpy_reference"] > 0.5) == (r["prob_torch_reference"] > 0.5)
                for r in parity_rows),
            "fixtures": len(parity_rows),
            "rows": parity_rows}
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", default="dev")
    args = parser.parse_args()
    manifest = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
    out_dir = BASE / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {"python": sys.executable, "onnxruntime": ort.__version__, "rss_start_mb": rss_mb()}
    report["silero_batch_equivalence"] = silero_batch_equivalence(manifest)
    print("Silero streaming vs batch:", report["silero_batch_equivalence"], flush=True)
    report["V3_silero"] = silero_run(manifest, threads=1)
    print("Silero per window (this machine):", report["V3_silero"]["per_window"], flush=True)
    report["V3_smart_turn"] = smart_turn_run(manifest, threads=4, parity=True)
    print("Smart Turn (4 threads):", report["V3_smart_turn"]["inference"], report["V3_smart_turn"]["by_kind"], flush=True)
    print("Feature parity:", {k: v for k, v in report["V3_smart_turn"]["parity"].items() if k != "rows"}, flush=True)
    report["rss_after_models_mb"] = rss_mb()
    report["V1_profile"] = limit_to_modest_machine()
    report["V1_silero"] = silero_run(manifest, threads=1)
    report["V1_smart_turn"] = smart_turn_run(manifest, threads=1, parity=False)
    print("V1 Silero per window:", report["V1_silero"]["per_window"], flush=True)
    print("V1 Smart Turn (1 thread):", report["V1_smart_turn"]["inference"], flush=True)
    path = out_dir / f"listening_{args.label}.json"
    path.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"Results written to {path}", flush=True)


if __name__ == "__main__":
    main()
