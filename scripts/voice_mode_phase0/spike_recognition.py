# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode Phase 0 - recognition spike: faster-whisper speed and accuracy per tier.

Profiles (each runs in its own process so CUDA visibility and CPU limits are clean):
  V3_gpu       CUDA float16, beam 2           (this laptop's RTX 4070, 8 GB)
  V3_gpu_int8  CUDA int8_float16, beam 2      (large-v3-turbo with less VRAM)
  V2_cpu       CPU int8, 8 threads, beam 1    (comfortable machine without GPU)
  V1_cpu       CPU int8, 2 threads, beam 1, 4 cores, Below Normal priority,
               CUDA hidden                    (injected modest machine)

Fixtures: the 12 clean 'complete' sentences (English and Spanish) from
make_fixtures.py. Reports load time, warm-up, decode time per utterance,
real-time factor, word error rate, RAM and VRAM.

Usage:  python spike_recognition.py            (runs every profile, then summarises)
        python spike_recognition.py --profile V1_cpu
Writes: <repo>/Temp/voice_mode_phase0/results/recognition_<profile>.json
        <repo>/Temp/voice_mode_phase0/results/recognition.json
"""

import argparse
import json
import os
import pathlib
import re
import statistics
import subprocess
import sys
import time
import unicodedata

REPO = pathlib.Path(__file__).resolve().parents[2]
BASE = REPO / "Temp" / "voice_mode_phase0"
FIXTURES = BASE / "fixtures"
RESULTS = BASE / "results"
TURBO = BASE / "models" / "faster-whisper-large-v3-turbo"

PROFILES = {
    "V3_gpu": {"device": "cuda", "compute": "float16", "threads": 4, "beam": 2,
               "models": ["base", "small", "large-v3-turbo"], "limit": {}},
    "V3_gpu_int8": {"device": "cuda", "compute": "int8_float16", "threads": 4, "beam": 2,
                    "models": ["large-v3-turbo"], "limit": {}},
    "V2_cpu": {"device": "cpu", "compute": "int8", "threads": 8, "beam": 1,
               "models": ["base", "small", "large-v3-turbo"], "limit": {}},
    "V1_cpu": {"device": "cpu", "compute": "int8", "threads": 2, "beam": 1, "modest": True,
               "models": ["base", "small", "large-v3-turbo"], "limit": {"large-v3-turbo": 3}},
}
PROMPT = "Tlamatini, Ollama."


def normalise(text):
    text = unicodedata.normalize("NFC", text.lower())
    return re.sub(r"[^\w\s']", " ", text).split()


def word_error_rate(reference, hypothesis):
    ref, hyp = normalise(reference), normalise(hypothesis)
    row = list(range(len(hyp) + 1))
    for i, rw in enumerate(ref, 1):
        prev, row[0] = row[0], i
        for j, hw in enumerate(hyp, 1):
            cur = min(row[j] + 1, row[j - 1] + 1, prev + (rw != hw))
            prev, row[j] = row[j], cur
    return row[len(hyp)] / max(len(ref), 1)


def vram_used_mb():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=10).stdout.strip().splitlines()
        return int(out[0])
    except Exception:
        return None


def rss_mb():
    try:
        import psutil
        return round(psutil.Process().memory_info().rss / 1e6, 1)
    except Exception:
        return None


def make_modest():
    import psutil
    proc = psutil.Process()
    proc.cpu_affinity([0, 1, 2, 3])
    proc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    return {"affinity": proc.cpu_affinity(), "priority": "below_normal",
            "cuda_visible_devices": os.environ.get("CUDA_VISIBLE_DEVICES")}


def run_profile(name):
    import numpy as np
    import soundfile as sf
    from faster_whisper import WhisperModel

    spec = PROFILES[name]
    report = {"profile": name, "spec": spec, "python": sys.executable}
    if spec.get("modest"):
        report["modest"] = make_modest()
    manifest = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
    clips = [m for m in manifest if m["kind"] == "complete"]
    report["models"] = {}
    for model_name in spec["models"]:
        source = str(TURBO) if model_name == "large-v3-turbo" else model_name
        vram_before = vram_used_mb()
        t0 = time.perf_counter()
        model = WhisperModel(source, device=spec["device"], compute_type=spec["compute"],
                             cpu_threads=spec["threads"], local_files_only=True)
        load_s = time.perf_counter() - t0
        t0 = time.perf_counter()
        list(model.transcribe(np.zeros(16000, dtype=np.float32), language="en", beam_size=1)[0])
        warmup_s = time.perf_counter() - t0
        rows = []
        limit = spec["limit"].get(model_name) or len(clips)
        for clip in clips[:limit]:
            audio, _ = sf.read(clip["path"], dtype="float32")
            t0 = time.perf_counter()
            segments, _info = model.transcribe(audio, language=clip["lang"], beam_size=spec["beam"],
                                               vad_filter=False, condition_on_previous_text=False,
                                               temperature=[0.0, 0.2, 0.4], initial_prompt=PROMPT)
            text = " ".join(s.text.strip() for s in segments)
            decode_s = time.perf_counter() - t0
            rows.append({"id": clip["id"], "lang": clip["lang"], "audio_s": clip["seconds"],
                         "decode_s": round(decode_s, 3), "rtf": round(decode_s / clip["seconds"], 3),
                         "wer": round(word_error_rate(clip["text"], text), 3),
                         "reference": clip["text"], "hypothesis": text})
            print(f"  {name} {model_name:15} {clip['id']:22} {decode_s:6.2f}s  WER {rows[-1]['wer']:.2f}  {text}",
                  flush=True)
        decodes = [r["decode_s"] for r in rows]
        report["models"][model_name] = {
            "load_s": round(load_s, 2), "warmup_s": round(warmup_s, 2),
            "decode_median_s": round(statistics.median(decodes), 3),
            "decode_max_s": round(max(decodes), 3),
            "rtf_median": round(statistics.median(r["rtf"] for r in rows), 3),
            "wer_en": round(statistics.mean([r["wer"] for r in rows if r["lang"] == "en"] or [0]), 3),
            "wer_es": round(statistics.mean([r["wer"] for r in rows if r["lang"] == "es"] or [0]), 3),
            "rss_mb": rss_mb(), "vram_delta_mb": (vram_used_mb() - vram_before) if vram_before is not None else None,
            "utterances": len(rows), "rows": rows}
        del model
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / f"recognition_{name}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")


def drive():
    summary = {}
    for name, spec in PROFILES.items():
        env = dict(os.environ)
        if spec["device"] == "cpu":
            env["CUDA_VISIBLE_DEVICES"] = "-1"
        print(f"=== profile {name}", flush=True)
        rc = subprocess.run([sys.executable, __file__, "--profile", name], env=env).returncode
        path = RESULTS / f"recognition_{name}.json"
        if rc or not path.is_file():
            summary[name] = {"error": f"exit code {rc}"}
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        summary[name] = {m: {k: v for k, v in d.items() if k != "rows"} for m, d in data["models"].items()}
    (RESULTS / "recognition.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print("\n=== summary (decode median s / real-time factor / WER en / WER es / load s / VRAM MB)")
    for name, models in summary.items():
        if "error" in models:
            print(f"{name}: {models['error']}")
            continue
        for model_name, d in models.items():
            print(f"{name:12} {model_name:15} {d['decode_median_s']:6.2f}s  rtf {d['rtf_median']:5.2f}  "
                  f"WER {d['wer_en']:.2f}/{d['wer_es']:.2f}  load {d['load_s']:5.1f}s  VRAM {d['vram_delta_mb']}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile")
    args = parser.parse_args()
    if args.profile:
        run_profile(args.profile)
    else:
        drive()


if __name__ == "__main__":
    main()
