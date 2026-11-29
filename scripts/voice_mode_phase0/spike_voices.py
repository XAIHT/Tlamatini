# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode Phase 0 - voices spike: Kokoro, Supertonic, Orpheus and Windows voices.

FEMALE VOICES ONLY - Tlamatini never speaks with a male voice; every voice
name below is checked against a female allow-list before it is used.

For each engine, voice and sentence it measures the synthesis time, the audio
length, the real-time factor and the time to the first sentence (what the
user waits for before Tlamatini starts speaking). Profiles:
  V3  this laptop (ONNX engines on 4 threads; Orpheus on the RTX 4070 via Ollama)
  V1  injected modest machine: 4 cores, 2 threads, Below Normal priority
      (Orpheus is skipped here: it needs a fast GPU)
The V3 run also saves every clip, loudness-matched, for the voice-choice page.

Run with the Phase 0 venv Python (it has kokoro-onnx and supertonic):
  Temp\\voice_mode_phase0\\venv\\Scripts\\python.exe spike_voices.py --profile V3
  ... --profile V1
  ... --profile V3 --only orpheus        (after Ollama has been started)
Writes: <repo>/Temp/voice_mode_phase0/results/voices_<profile>[_<only>].json
        <repo>/Temp/voice_mode_phase0/voices/*.wav  (V3 only)
"""

import argparse
import json
import pathlib
import re
import statistics
import subprocess
import sys
import time
import urllib.request

import numpy as np
import onnxruntime as rt
import soundfile as sf

REPO = pathlib.Path(__file__).resolve().parents[2]
BASE = REPO / "Temp" / "voice_mode_phase0"
MODELS = BASE / "models"
RESULTS = BASE / "results"
VOICES_OUT = BASE / "voices"

SENTENCES = {
    "en": [
        ("s1", "Yes, Angela, Ollama is running right now."),
        ("s2", "The graphics card has about six gigabytes free, and two models are loaded."),
        ("s3", "I've put the full table on screen; the largest folder is your downloads folder, "
               "at almost forty gigabytes."),
    ],
    "es": [
        ("s1", "Sí, Angela, Ollama está funcionando ahora mismo."),
        ("s2", "La tarjeta gráfica tiene unos seis gigabytes libres y hay dos modelos cargados."),
        ("s3", "Puse la tabla completa en la pantalla; la carpeta más grande es la de descargas, "
               "con casi cuarenta gigabytes."),
    ],
}

KOKORO_VOICES = {"en": ["af_heart", "af_bella", "af_nicole", "bf_emma"], "es": ["ef_dora"]}
SUPERTONIC_VOICES = ["F1", "F2", "F3", "F4", "F5"]
ORPHEUS_VOICES = ["tara", "leah", "jess", "mia", "zoe"]
SAPI_VOICES = {"en": "Microsoft Zira Desktop", "es": "Microsoft Sabina Desktop"}
FEMALE_ALLOW = re.compile(r"^(af_|bf_|ef_|F\d$|tara$|leah$|jess$|mia$|zoe$|Microsoft (Zira|Sabina) Desktop$)")

OLLAMA = "http://127.0.0.1:11434"
ORPHEUS_MODEL = "legraphista/Orpheus:latest"
CUSTOM_TOKEN = re.compile(r"<custom_token_(\d+)>")


def female_only(voice):
    if not FEMALE_ALLOW.match(voice):
        raise SystemExit(f"REFUSED: '{voice}' is not on the female allow-list. Tlamatini never speaks with a male voice.")
    return voice


def loudness_match(pcm, target_db=-20.0):
    pcm = np.asarray(pcm, dtype=np.float32).reshape(-1)
    rms = float(np.sqrt(np.mean(pcm ** 2)) + 1e-9)
    out = pcm * (10 ** (target_db / 20) / rms)
    peak = float(np.max(np.abs(out)) + 1e-9)
    return out * (0.95 / peak) if peak > 0.95 else out


def make_modest():
    import psutil
    proc = psutil.Process()
    proc.cpu_affinity([0, 1, 2, 3])
    proc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    return {"affinity": proc.cpu_affinity(), "priority": "below_normal"}


def rss_mb():
    try:
        import psutil
        return round(psutil.Process().memory_info().rss / 1e6, 1)
    except Exception:
        return None


def record(rows, engine, voice, lang, sid, text, synth_s, pcm, sr, save, extra=None):
    audio_s = len(np.asarray(pcm).reshape(-1)) / sr
    row = {"engine": engine, "voice": voice, "lang": lang, "sentence": sid, "chars": len(text),
           "synth_s": round(synth_s, 3), "audio_s": round(audio_s, 2),
           "rtf": round(synth_s / max(audio_s, 1e-6), 3), "sample_rate": sr}
    if extra:
        row.update(extra)
    if save:
        VOICES_OUT.mkdir(parents=True, exist_ok=True)
        path = VOICES_OUT / f"{engine}_{voice}_{lang}_{sid}.wav"
        sf.write(str(path), loudness_match(pcm), sr, subtype="PCM_16")
        row["file"] = path.name
    rows.append(row)
    print(f"  {engine:10} {voice:22} {lang} {sid}: {synth_s:6.2f}s for {audio_s:5.2f}s of audio "
          f"(rtf {row['rtf']:.2f})", flush=True)


# ------------------------------------------------------------------ engines
def run_kokoro(threads, save, voices_by_lang):
    from kokoro_onnx import Kokoro
    opts = rt.SessionOptions()
    opts.intra_op_num_threads = threads
    opts.inter_op_num_threads = 1
    t0 = time.perf_counter()
    session = rt.InferenceSession(str(MODELS / "kokoro" / "kokoro-v1.0.int8.onnx"), sess_options=opts,
                                  providers=["CPUExecutionProvider"])
    kokoro = Kokoro.from_session(session, str(MODELS / "kokoro" / "voices-v1.0.bin"))
    kokoro.create("Hello.", voice="af_heart", speed=1.0, lang="en-us")
    load_s = time.perf_counter() - t0
    rows = []
    for lang, voices in voices_by_lang.items():
        for voice in voices:
            female_only(voice)
            # Latin-American Spanish (es-419), never Spain's "es": Tlamatini speaks Latin-American Spanish.
            code = "es-419" if lang == "es" else ("en-gb" if voice.startswith("bf_") else "en-us")
            for sid, text in SENTENCES[lang]:
                t0 = time.perf_counter()
                pcm, sr = kokoro.create(text, voice=voice, speed=1.0, lang=code)
                record(rows, "kokoro", voice, lang, sid, text, time.perf_counter() - t0, pcm, sr, save)
    return {"load_and_warmup_s": round(load_s, 2), "rss_mb": rss_mb(), "rows": rows}


def run_supertonic(threads, save, voices, langs):
    from supertonic import TTS
    t0 = time.perf_counter()
    tts = TTS(model="supertonic-3", model_dir=str(MODELS / "supertonic-3"), auto_download=False,
              intra_op_num_threads=threads, inter_op_num_threads=1)
    style = tts.get_voice_style("F1")
    tts.synthesize("Hello.", voice_style=style, lang="en")
    load_s = time.perf_counter() - t0
    rows = []
    for voice in voices:
        female_only(voice)
        style = tts.get_voice_style(voice)
        for lang in langs:
            for sid, text in SENTENCES[lang]:
                t0 = time.perf_counter()
                wav, _dur = tts.synthesize(text, voice_style=style, lang=lang)
                record(rows, "supertonic", voice, lang, sid, text, time.perf_counter() - t0, wav,
                       tts.sample_rate, save)
    return {"load_and_warmup_s": round(load_s, 2), "rss_mb": rss_mb(), "sample_rate": tts.sample_rate,
            "rows": rows}


def ollama_up():
    try:
        with urllib.request.urlopen(f"{OLLAMA}/api/version", timeout=3) as resp:
            return json.loads(resp.read().decode("utf-8")).get("version")
    except Exception:
        return None


def orpheus_stream(voice, text):
    """Same prompt and options as Talker; records when each audio token arrives."""
    payload = json.dumps({
        "model": ORPHEUS_MODEL, "prompt": f"<|begin_of_text|>{voice}: {text}<|eot_id|>", "raw": True,
        "stream": True, "keep_alive": "10m",
        "options": {"temperature": 0.6, "top_p": 0.9, "repeat_penalty": 1.1, "num_predict": 4096, "top_k": 40},
    }).encode("utf-8")
    req = urllib.request.Request(f"{OLLAMA}/api/generate", data=payload,
                                 headers={"Content-Type": "application/json"}, method="POST")
    t0 = time.perf_counter()
    parts, token_times, final = [], [], {}
    with urllib.request.urlopen(req, timeout=600) as resp:
        for raw_line in resp:
            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            obj = json.loads(line)
            piece = obj.get("response") or ""
            if piece:
                parts.append(piece)
                token_times.extend([time.perf_counter() - t0] * len(CUSTOM_TOKEN.findall(piece)))
            if obj.get("error"):
                raise RuntimeError(obj["error"])
            if obj.get("done"):
                final = obj
                break
    return "".join(parts), token_times, time.perf_counter() - t0, final


def orpheus_codes(raw):
    codes, index = [], 0
    for match in CUSTOM_TOKEN.finditer(raw):
        code = int(match.group(1)) - 10 - ((index % 7) * 4096)
        if 0 <= code < 4096:
            codes.append(code)
            index += 1
    return codes


def snac_decode(snac_model, codes):
    import torch
    frames = len(codes) // 7
    codes = codes[: frames * 7]
    l1, l2, l3 = [], [], []
    for j in range(frames):
        b = codes[7 * j: 7 * j + 7]
        l1.append(b[0])
        l2 += [b[1], b[4]]
        l3 += [b[2], b[3], b[5], b[6]]
    tensors = [torch.tensor(x, dtype=torch.long).unsqueeze(0) for x in (l1, l2, l3)]
    with torch.inference_mode():
        audio = snac_model.decode(tensors)
    return np.clip(audio.squeeze().cpu().numpy().astype(np.float32), -1.0, 1.0)


def run_orpheus(save, voices):
    version = ollama_up()
    if not version:
        return {"skipped": "Ollama is not running (Angela starts it herself)."}
    from snac import SNAC
    snac_model = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval()
    t0 = time.perf_counter()
    orpheus_stream("tara", "Hello.")
    cold_s = time.perf_counter() - t0
    rows = []
    for voice in voices:
        female_only(voice)
        for sid, text in SENTENCES["en"]:
            raw, token_times, gen_s, final = orpheus_stream(voice, text)
            codes = orpheus_codes(raw)
            t1 = time.perf_counter()
            pcm = snac_decode(snac_model, codes)
            decode_s = time.perf_counter() - t1
            first_window = snac_decode(snac_model, codes[:28]) if len(codes) >= 28 else None
            t2 = time.perf_counter()
            if first_window is not None:
                snac_decode(snac_model, codes[:28])
            first_decode_s = time.perf_counter() - t2
            tokens_per_s = (final.get("eval_count", 0) / (final.get("eval_duration", 0) / 1e9)
                            if final.get("eval_duration") else None)
            first_audio_s = (token_times[min(29, len(token_times) - 1)] + first_decode_s) if token_times else None
            extra = {"generation_s": round(gen_s, 3), "snac_decode_s": round(decode_s, 3),
                     "tokens_per_s": round(tokens_per_s, 1) if tokens_per_s else None,
                     "first_token_s": round(token_times[0], 3) if token_times else None,
                     "first_audio_s_streaming": round(first_audio_s, 3) if first_audio_s else None,
                     "audio_codes": len(codes)}
            record(rows, "orpheus", voice, "en", sid, text, gen_s + decode_s, pcm, 24000, save, extra)
    return {"ollama": version, "cold_first_call_s": round(cold_s, 2), "rss_mb": rss_mb(), "rows": rows}


SAPI_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$jobs = Get-Content -Raw -Encoding UTF8 -LiteralPath '{jobs}' | ConvertFrom-Json
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(24000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
$out = @()
foreach ($j in $jobs) {
  $s.SelectVoice($j.voice)
  $sw = [System.Diagnostics.Stopwatch]::StartNew()
  $s.SetOutputToWaveFile($j.out, $fmt)
  $s.Speak($j.text)
  $s.SetOutputToNull()
  $sw.Stop()
  $out += [pscustomobject]@{ out = $j.out; ms = $sw.Elapsed.TotalMilliseconds }
}
$out | ConvertTo-Json -Compress
"""


def run_sapi(save):
    VOICES_OUT.mkdir(parents=True, exist_ok=True)
    jobs = []
    for lang, voice in SAPI_VOICES.items():
        female_only(voice)
        for sid, text in SENTENCES[lang]:
            jobs.append({"voice": voice, "text": text, "lang": lang, "sid": sid,
                         "out": str(VOICES_OUT / f"_sapi_raw_{lang}_{sid}.wav")})
    jobs_path = VOICES_OUT / "_sapi_jobs.json"
    jobs_path.write_text(json.dumps(jobs, ensure_ascii=False), encoding="utf-8")
    res = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                          SAPI_SCRIPT.replace("{jobs}", str(jobs_path))],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    timings = {d["out"]: d["ms"] for d in json.loads(res.stdout)}
    rows = []
    for job in jobs:
        pcm, sr = sf.read(job["out"], dtype="float32")
        name = job["voice"].split()[1].lower()
        record(rows, "windows", name, job["lang"], job["sid"], job["text"], timings[job["out"]] / 1000,
               pcm, sr, save)
        pathlib.Path(job["out"]).unlink()
    jobs_path.unlink()
    return {"rows": rows}


def summarise(section):
    rows = section.get("rows") or []
    if not rows:
        return section
    first = [r["synth_s"] for r in rows if r["sentence"] == "s1"]
    section["summary"] = {"first_sentence_median_s": round(statistics.median(first), 3),
                          "rtf_median": round(statistics.median(r["rtf"] for r in rows), 3),
                          "rtf_max": round(max(r["rtf"] for r in rows), 3), "clips": len(rows)}
    return section


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=["V3", "V1"], default="V3")
    parser.add_argument("--only", choices=["kokoro", "supertonic", "orpheus", "windows"])
    args = parser.parse_args()
    report = {"profile": args.profile, "python": sys.executable, "onnxruntime": rt.__version__}
    save = args.profile == "V3"
    threads = 4
    if args.profile == "V1":
        report["modest"] = make_modest()
        threads = 2
    def want(name):
        return args.only in (None, name)

    if want("kokoro"):
        voices = KOKORO_VOICES if save else {"en": ["af_heart"], "es": ["ef_dora"]}
        print("=== Kokoro-82M int8", flush=True)
        report["kokoro"] = summarise(run_kokoro(threads, save, voices))
    if want("supertonic"):
        print("=== Supertonic 3", flush=True)
        report["supertonic"] = summarise(run_supertonic(threads, save, SUPERTONIC_VOICES if save else ["F1"],
                                                        ["en", "es"]))
    if want("orpheus"):
        print("=== Orpheus (Ollama)", flush=True)
        report["orpheus"] = (summarise(run_orpheus(save, ORPHEUS_VOICES)) if args.profile == "V3"
                             else {"skipped": "needs a fast GPU; not part of the modest tier"})
    if want("windows") and save:
        print("=== Windows voices (System.Speech)", flush=True)
        report["windows"] = summarise(run_sapi(save))
    RESULTS.mkdir(parents=True, exist_ok=True)
    name = f"voices_{args.profile}" + (f"_{args.only}" if args.only else "")
    (RESULTS / f"{name}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    for engine in ("kokoro", "supertonic", "orpheus", "windows"):
        if engine in report:
            print(engine, report[engine].get("summary") or report[engine].get("skipped"), flush=True)
    print(f"Results written to {RESULTS / (name + '.json')}", flush=True)


if __name__ == "__main__":
    main()
