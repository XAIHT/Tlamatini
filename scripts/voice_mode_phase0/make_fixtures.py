# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode Phase 0 - build repeatable test audio (16 kHz mono WAV).

Speech comes from the Windows voices already installed (System.Speech), so no
download is needed. The voices play the USER here, so any installed voice
may be used. Each sentence is spoken once with a 1.5 s pause in the middle
(SSML <break>), which gives three test cases:

  complete          the whole sentence plus 200 ms of silence
  pause_mid         everything up to 200 ms into the mid-sentence pause
  cut_mid_word      speech cut abruptly inside a word, plus 200 ms of silence

Noise files (silence, white, pink, clicks, hum) and one noisy-speech file are
synthesised with NumPy. A manifest.json describes every file.

Usage:  python make_fixtures.py
Writes: <repo>/Temp/voice_mode_phase0/fixtures/
"""

import json
import pathlib
import subprocess
import xml.sax.saxutils as saxutils

import numpy as np
import soundfile as sf

REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = REPO / "Temp" / "voice_mode_phase0" / "fixtures"
SR = 16000
BREAK = "<<BREAK>>"

SENTENCES = {
    "en": [
        ("en1", f"Is Ollama running right now, {BREAK} and how much memory does the graphics card have free?"),
        ("en2", f"Please open the report I saved yesterday {BREAK} and read me the summary of the second chapter."),
        ("en3", f"What time is it {BREAK} in Mexico City?"),
        ("en4", f"Can you check whether the two agents {BREAK} that I started this morning are still running?"),
    ],
    "es": [
        ("es1", f"¿Puedes decirme cuánta memoria libre {BREAK} tiene la tarjeta gráfica en este momento?"),
        ("es2", f"Abre el reporte que guardé ayer {BREAK} y léeme el resumen del segundo capítulo, por favor."),
        ("es3", f"¿Qué hora es {BREAK} en la Ciudad de México?"),
        ("es4", f"¿Puedes revisar si los dos agentes {BREAK} que inicié esta mañana siguen funcionando?"),
    ],
}

LIST_VOICES = (
    "Add-Type -AssemblyName System.Speech;"
    "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
    "$s.GetInstalledVoices() | Where-Object { $_.Enabled } | ForEach-Object { $_.VoiceInfo } |"
    " ForEach-Object { [pscustomobject]@{ Name = $_.Name; Culture = $_.Culture.Name; Gender = $_.Gender.ToString() } } |"
    " ConvertTo-Json -Compress"
)

SPEAK = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$jobs = Get-Content -Raw -Encoding UTF8 -LiteralPath '{jobs}' | ConvertFrom-Json
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
foreach ($j in $jobs) {
  $s.SelectVoice($j.voice)
  $s.SetOutputToWaveFile($j.out, $fmt)
  $s.SpeakSsml($j.ssml)
  $s.SetOutputToNull()
  Write-Output ("spoken " + $j.out)
}
$s.Dispose()
"""


def powershell(command):
    res = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    if res.returncode:
        raise RuntimeError(f"PowerShell failed ({res.returncode}): {res.stderr.strip()[:800]}")
    return res.stdout


def pick_voices(voices, lang):
    matching = [v for v in voices if v["Culture"].lower().startswith(lang)]
    picked, genders = [], set()
    for v in matching:
        if v["Gender"] not in genders:
            picked.append(v)
            genders.add(v["Gender"])
    return picked[:2]


def frame_energy_db(x, frame=320):
    n = len(x) // frame
    frames = x[: n * frame].reshape(n, frame)
    rms = np.sqrt(np.mean(frames ** 2, axis=1) + 1e-12)
    return 20 * np.log10(rms + 1e-12)


def speech_bounds(db, threshold):
    voiced = np.where(db > threshold)[0]
    return int(voiced[0]), int(voiced[-1])


def longest_inner_silence(db, threshold, start, end):
    best, run_start, best_start = 0, None, None
    for i in range(start, end + 1):
        if db[i] <= threshold:
            if run_start is None:
                run_start = i
            if i - run_start + 1 > best:
                best, best_start = i - run_start + 1, run_start
        else:
            run_start = None
    return best_start, best


def write(path, audio):
    sf.write(str(path), np.clip(audio, -1.0, 1.0).astype(np.float32), SR, subtype="PCM_16")


def noise_fixtures(manifest, rng):
    n = 10 * SR
    cases = {"silence": np.zeros(n)}
    cases["white_noise_-40dBFS"] = rng.standard_normal(n) * 10 ** (-40 / 20)
    spectrum = np.fft.rfft(rng.standard_normal(n))
    freqs = np.fft.rfftfreq(n, 1 / SR)
    spectrum[1:] /= np.sqrt(freqs[1:])
    spectrum[0] = 0
    pink = np.fft.irfft(spectrum, n)
    cases["pink_noise_-35dBFS"] = pink / np.sqrt(np.mean(pink ** 2)) * 10 ** (-35 / 20)
    clicks = np.zeros(n)
    for t in rng.uniform(0.2, 9.8, 60):
        i = int(t * SR)
        burst = rng.standard_normal(80) * np.exp(-np.arange(80) / 15) * 10 ** (-20 / 20)
        clicks[i:i + 80] += burst
    cases["keyboard_clicks_-20dBFS"] = clicks
    t = np.arange(n) / SR
    cases["hum_60Hz_-30dBFS"] = (np.sin(2 * np.pi * 60 * t) + 0.3 * np.sin(2 * np.pi * 180 * t)) * 10 ** (-30 / 20)
    for name, audio in cases.items():
        path = OUT / f"noise_{name}.wav"
        write(path, audio)
        manifest.append({"id": f"noise_{name}", "kind": "noise", "lang": None, "voice": None,
                         "text": "", "path": str(path), "seconds": round(len(audio) / SR, 2)})
    return pink / np.sqrt(np.mean(pink ** 2))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    voices = json.loads(powershell(LIST_VOICES))
    if isinstance(voices, dict):
        voices = [voices]
    (OUT / "voices.json").write_text(json.dumps(voices, indent=1), encoding="utf-8")
    print("Installed Windows voices:", ", ".join(f"{v['Name']} ({v['Culture']}, {v['Gender']})" for v in voices))

    jobs, meta = [], []
    for lang, sentences in SENTENCES.items():
        chosen = pick_voices(voices, lang)
        if not chosen:
            print(f"No installed voice for '{lang}' - skipping those sentences.")
            continue
        for voice in chosen:
            for sid, text in sentences:
                body = saxutils.escape(text).replace(saxutils.escape(BREAK), '<break time="1500ms"/>')
                ssml = (f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
                        f'xml:lang="{voice["Culture"]}">{body}</speak>')
                tag = voice["Name"].split()[1].lower() if len(voice["Name"].split()) > 1 else "voice"
                raw = OUT / f"raw_{sid}_{tag}.wav"
                jobs.append({"voice": voice["Name"], "ssml": ssml, "out": str(raw)})
                meta.append((sid, lang, voice, text.replace(BREAK + " ", "").replace(BREAK, ""), raw, tag))
    jobs_path = OUT / "jobs.json"
    jobs_path.write_text(json.dumps(jobs, ensure_ascii=False), encoding="utf-8")
    print(powershell(SPEAK.replace("{jobs}", str(jobs_path))))

    manifest = []
    rng = np.random.default_rng(20261127)
    pink_unit = noise_fixtures(manifest, rng)
    for sid, lang, voice, text, raw, tag in meta:
        audio, sr = sf.read(str(raw), dtype="float32")
        assert sr == SR, f"{raw} is {sr} Hz"
        db = frame_energy_db(audio)
        threshold = max(db.max() - 45.0, -60.0)
        first, last = speech_bounds(db, threshold)
        gap_start, gap_len = longest_inner_silence(db, threshold, first, last)
        if gap_start is None or gap_len < 40:
            print(f"warning: no mid-sentence pause found in {raw.name}; skipping")
            continue
        start = max(0, first * 320 - int(0.1 * SR))
        speech_end = (last + 1) * 320
        tail = np.zeros(int(0.2 * SR), dtype=np.float32)
        complete = np.concatenate([audio[start:speech_end], tail])
        pause_mid = audio[start: gap_start * 320 + int(0.2 * SR)]
        resume = (gap_start + gap_len) * 320
        cut_point = resume + int(0.6 * (speech_end - resume))
        cut = np.concatenate([audio[start:cut_point], tail])
        noisy = complete + pink_unit[: len(complete)] * np.sqrt(np.mean(complete ** 2)) * 10 ** (-15 / 20)
        for kind, clip in (("complete", complete), ("pause_mid", pause_mid),
                           ("cut_mid_word", cut), ("complete_noisy_snr15", noisy)):
            path = OUT / f"{sid}_{tag}_{kind}.wav"
            write(path, clip)
            manifest.append({"id": f"{sid}_{tag}_{kind}", "kind": kind, "lang": lang,
                             "voice": voice["Name"], "gender": voice["Gender"], "text": text,
                             "path": str(path), "seconds": round(len(clip) / SR, 2),
                             "speech_seconds": round((speech_end - first * 320) / SR, 2)})
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")
    kinds = {}
    for m in manifest:
        kinds[m["kind"]] = kinds.get(m["kind"], 0) + 1
    print(f"{len(manifest)} fixtures written to {OUT}: {kinds}")


if __name__ == "__main__":
    main()
