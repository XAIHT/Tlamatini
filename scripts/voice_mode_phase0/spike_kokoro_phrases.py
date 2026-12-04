# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode Phase 0 - Kokoro by phrases: how soon can Angela's chosen voices start talking?

Angela chose two Kokoro voices blind on 2026-11-28: Dora for Latin-American
Spanish and Bella for English. Kokoro is slower than Supertonic, so this
measures the cut the design already names: say the first PHRASE (up to the
first comma, joined with the next one when it is very short) as soon as it is
ready, while the rest is made in the background.

For each chosen voice and test sentence:
  whole_s   time to make the whole sentence at once (what the voices spike measured)
  first_s   time to make only the first phrase = when she can start talking
  stall_s   silence she would leave between phrases because the next one was late
FEMALE VOICES ONLY. Profiles: V3 (4 threads) and V1 (4 cores, 2 threads, Below Normal).
--gpu (V3 only) runs the fp16 GPU model on the graphics card with CUDA 13. It needs the
separate venv_gpu (onnxruntime-gpu + cuDNN 9, see setup_gpu.ps1) and stops, instead of
reporting, if CUDA is not really the one doing the work.
--dml (V3 only, day 5, 2026-12-04) runs the same fp16 model through DirectML, which works on
any DirectX 12 graphics card. It needs the separate venv_dml (onnxruntime-directml, see
setup_dml.ps1) and stops the same way if DirectML is not the one doing the work.

Usage:  <phase0 venv python> -u spike_kokoro_phrases.py --profile V3|V1
        <phase0 venv_gpu python> -u spike_kokoro_phrases.py --profile V3 --gpu
        <phase0 venv_dml python> -u spike_kokoro_phrases.py --profile V3 --dml
Writes: <repo>/Temp/voice_mode_phase0/results/kokoro_phrases_<profile>[_gpu|_dml].json
        <repo>/Temp/voice_mode_phase0/phrases[_gpu|_dml]/*.wav  (V3 only: the phrases joined, to listen to)
"""

import argparse
import json
import os
import pathlib
import re
import statistics
import sys
import time

import numpy as np
import onnxruntime as rt
import soundfile as sf

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import spike_voices as sv  # noqa: E402  - the same sentences, model files and female allow-list

CHOSEN = {"es": "ef_dora", "en": "af_bella"}   # Angela's blind choice (results/voice_choice.json)
LANG_CODE = {"es": "es-419", "en": "en-us"}    # Latin-American Spanish, never Spain's "es"
MIN_PHRASE_CHARS = 8                           # "Sí," alone is too short to say on its own
JOIN_GAP_S = 0.05
PHRASES_OUT = sv.BASE / "phrases"
SPLIT = re.compile(r"(?<=[,;:])\s+")
GPU_MODEL = sv.MODELS / "kokoro_gpu" / "kokoro-v1.0.fp16-gpu.onnx"
CUDA_BIN = pathlib.Path(os.environ.get("CUDA_PATH", r"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v13.4")) / "bin" / "x64"


def phrases_of(text):
    parts, carry = [], ""
    for part in SPLIT.split(text.strip()):
        carry = f"{carry} {part}".strip() if carry else part
        if len(carry) >= MIN_PHRASE_CHARS:
            parts.append(carry)
            carry = ""
    if carry:
        if parts:
            parts[-1] = f"{parts[-1]} {carry}"
        else:
            parts.append(carry)
    return parts


def use_graphics_card():
    """Let Windows find CUDA 13 (the installed toolkit) and cuDNN 9 (the wheel in venv_gpu)."""
    import importlib.util
    spec = importlib.util.find_spec("nvidia.cudnn")
    if spec is None or not spec.submodule_search_locations:
        sys.exit("cuDNN is not installed in this Python: run this with venv_gpu (setup_gpu.ps1).")
    folders = [CUDA_BIN, pathlib.Path(list(spec.submodule_search_locations)[0]) / "bin"]
    for folder in folders:
        if not folder.is_dir():
            sys.exit(f"Missing folder the graphics card needs: {folder}")
        os.add_dll_directory(str(folder))
        os.environ["PATH"] = f"{folder}{os.pathsep}{os.environ.get('PATH', '')}"
    return [str(f) for f in folders]


def load_kokoro(threads, gpu=False, dml=False):
    from kokoro_onnx import Kokoro
    opts = rt.SessionOptions()
    opts.intra_op_num_threads = threads
    opts.inter_op_num_threads = 1
    if gpu:
        model = GPU_MODEL
        # HEURISTIC: an exhaustive cuDNN search would run again for every new sentence length.
        providers = [("CUDAExecutionProvider", {"cudnn_conv_algo_search": "HEURISTIC"}), "CPUExecutionProvider"]
    elif dml:
        model = GPU_MODEL
        # DirectML needs these two: no memory pattern, one operator at a time.
        opts.enable_mem_pattern = False
        opts.execution_mode = rt.ExecutionMode.ORT_SEQUENTIAL
        providers = ["DmlExecutionProvider", "CPUExecutionProvider"]
    else:
        model = sv.MODELS / "kokoro" / "kokoro-v1.0.int8.onnx"
        providers = ["CPUExecutionProvider"]
    session = rt.InferenceSession(str(model), sess_options=opts, providers=providers)
    if gpu and session.get_providers()[0] != "CUDAExecutionProvider":
        sys.exit(f"CUDA did not start, so this would only measure the processor again: {session.get_providers()}")
    if dml and session.get_providers()[0] != "DmlExecutionProvider":
        sys.exit(f"DirectML did not start, so this would only measure the processor again: {session.get_providers()}")
    kokoro = Kokoro.from_session(session, str(sv.MODELS / "kokoro" / "voices-v1.0.bin"))
    kokoro.create("Hola.", voice=sv.female_only(CHOSEN["es"]), speed=1.0, lang=LANG_CODE["es"])
    return kokoro, session.get_providers()


def timed(kokoro, text, voice, lang):
    t0 = time.perf_counter()
    pcm, sr = kokoro.create(text, voice=voice, speed=1.0, lang=LANG_CODE[lang])
    return time.perf_counter() - t0, np.asarray(pcm, dtype=np.float32).reshape(-1), sr


def playback(ready, durations):
    """Each phrase plays once it is made and the one before it has finished: first sound and stalls."""
    stall, end = 0.0, ready[0] + durations[0]
    for r, d in zip(ready[1:], durations[1:]):
        if r > end:
            stall += r - end
            end = r
        end += d
    return ready[0], stall


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=["V3", "V1"], default="V3")
    parser.add_argument("--gpu", action="store_true", help="V3 only: the graphics card, CUDA 13")
    parser.add_argument("--dml", action="store_true", help="V3 only: the graphics card, DirectML")
    args = parser.parse_args()
    if (args.gpu or args.dml) and args.profile != "V3":
        sys.exit("--gpu and --dml are for V3 only: the modest-computer profile has no graphics card.")
    if args.gpu and args.dml:
        sys.exit("Choose one: --gpu (CUDA) or --dml (DirectML).")
    report = {"profile": args.profile, "python": sys.executable, "onnxruntime": rt.__version__,
              "voices": CHOSEN, "min_phrase_chars": MIN_PHRASE_CHARS, "gpu": args.gpu, "dml": args.dml}
    threads = 4
    if args.profile == "V1":
        report["modest"] = sv.make_modest()
        threads = 2
    if args.gpu:
        report["dll_folders"] = use_graphics_card()
    save = args.profile == "V3"
    card = "_gpu" if args.gpu else "_dml" if args.dml else ""
    phrases_out = PHRASES_OUT.with_name(PHRASES_OUT.name + card)
    t0 = time.perf_counter()
    kokoro, report["providers"] = load_kokoro(threads, args.gpu, args.dml)
    report["load_and_warmup_s"] = round(time.perf_counter() - t0, 2)
    if card:  # the first run of each new length sets the card up: once, untimed, as a server would
        t1 = time.perf_counter()
        for lang, voice in CHOSEN.items():
            for _sid, text in sv.SENTENCES[lang]:
                for part in [text, *phrases_of(text)]:
                    kokoro.create(part, voice=voice, speed=1.0, lang=LANG_CODE[lang])
        report["warmup_pass_s"] = round(time.perf_counter() - t1, 2)
    rows = []
    for lang, voice in CHOSEN.items():
        sv.female_only(voice)
        for sid, text in sv.SENTENCES[lang]:
            whole_s, whole, sr = timed(kokoro, text, voice, lang)
            parts = phrases_of(text)
            ready, durations, pieces, clock = [], [], [], 0.0
            for part in parts:
                synth_s, pcm, _ = timed(kokoro, part, voice, lang)
                clock += synth_s
                ready.append(clock)
                durations.append(len(pcm) / sr)
                pieces.append(pcm)
            first_s, stall_s = playback(ready, durations)
            row = {"voice": voice, "lang": lang, "sentence": sid, "phrases": parts,
                   "whole_s": round(whole_s, 3), "whole_audio_s": round(len(whole) / sr, 2),
                   "whole_rtf": round(whole_s / max(len(whole) / sr, 1e-6), 3),
                   "first_s": round(first_s, 3), "stall_s": round(stall_s, 3),
                   "phrases_audio_s": round(sum(durations), 2)}
            if save:
                phrases_out.mkdir(parents=True, exist_ok=True)
                gap = np.zeros(int(JOIN_GAP_S * sr), np.float32)
                joined = np.concatenate([x for p in pieces for x in (p, gap)][:-1])
                path = phrases_out / f"kokoro_{voice}_{lang}_{sid}.wav"
                sf.write(str(path), sv.loudness_match(joined), sr, subtype="PCM_16")
                row["file"] = path.name
            rows.append(row)
            print(f"  {voice:8} {lang} {sid}: whole sentence {whole_s:5.2f}s  first phrase {first_s:5.2f}s  "
                  f"stalls {stall_s:4.2f}s  ({len(parts)} phrase(s))", flush=True)
    report["rows"] = rows
    report["summary"] = {}
    for lang in CHOSEN:
        mine = [r for r in rows if r["lang"] == lang]
        report["summary"][lang] = {
            "whole_first_sentence_s": next(r["whole_s"] for r in mine if r["sentence"] == "s1"),
            "first_phrase_of_first_sentence_s": next(r["first_s"] for r in mine if r["sentence"] == "s1"),
            "first_phrase_median_s": round(statistics.median(r["first_s"] for r in mine), 3),
            "stalls_total_s": round(sum(r["stall_s"] for r in mine), 3),
            "whole_rtf_median": round(statistics.median(r["whole_rtf"] for r in mine), 3)}
        print(f"{lang}: {report['summary'][lang]}", flush=True)
    sv.RESULTS.mkdir(parents=True, exist_ok=True)
    out = sv.RESULTS / f"kokoro_phrases_{args.profile}{card}.json"
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Results written to {out}", flush=True)


if __name__ == "__main__":
    main()
