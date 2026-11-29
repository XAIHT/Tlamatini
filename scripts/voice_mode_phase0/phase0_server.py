# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode Phase 0 - local test pages for Angela: choose the voices, test echo, record pauses.

Loopback only - http://127.0.0.1:8791/
  /             the hub with the three tests
  /voices.html  blind listening of the female voices (loudness-matched clips)
  /echo.html    echo-cancellation test of playback paths A, B and C
  /turns.html   real recordings for Smart Turn (finished sentence vs. mid-sentence pause)

Results go to <repo>/Temp/voice_mode_phase0/results/ ; recordings to
<repo>/Temp/voice_mode_phase0/echo/ and .../turns/ . Nothing leaves this computer.

Usage:  <phase0 venv python> -u phase0_server.py [--port 8791]
A Phase 0 measuring tool: not part of Tlamatini and never committed.
"""

import argparse
import json
import os
import pathlib
import re
import statistics
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

import numpy as np
import soundfile as sf

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import spike_listening as sl  # noqa: E402  - the Silero and Smart Turn code the spikes measured
import spike_voices as sv  # noqa: E402  - the test sentences and the female allow-list
import echo_math as em  # noqa: E402  - echo coherence against the sound she played

REPO = HERE.parents[1]
BASE = REPO / "Temp" / "voice_mode_phase0"
WEB = HERE / "web"
CLIPS = BASE / "voices"
RESULTS = BASE / "results"
ECHO_DIR = BASE / "echo"
TURN_DIR = BASE / "turns"
SR = sl.SR
WIN_S = sl.WINDOW / SR
HTML = "text/html; charset=utf-8"
STATIC = {
    "index.html": HTML,
    "voices.html": HTML,
    "echo.html": HTML,
    "turns.html": HTML,
    "phase0.css": "text/css; charset=utf-8",
    "phase0.js": "text/javascript; charset=utf-8",
    "capture-worklet.js": "text/javascript; charset=utf-8",
}
CLIP_RE = re.compile(r"^(?P<engine>kokoro|supertonic|orpheus|windows)_(?P<voice>[A-Za-z0-9_]+)"
                     r"_(?P<lang>en|es)_(?P<sid>s\d+)\.wav$")
WINDOWS_FEMALE = {"zira", "sabina"}
MAX_UPLOAD = 24 * 1024 * 1024  # about 12 minutes of 16 kHz, 16-bit audio
ECHO_TESTS = {"quiet", "control_noec", "path_A", "path_B", "path_C", "bargein"}
TURN_ITEMS = [
    {"id": "en_c1", "lang": "en", "kind": "complete", "text": "Is Ollama running right now?"},
    {"id": "en_c2", "lang": "en", "kind": "complete", "text": "Please open the report I saved yesterday."},
    {"id": "en_p1", "lang": "en", "kind": "pause",
     "text": "Can you check whether ... (pause for two seconds) ... the two agents are still running?"},
    {"id": "en_p2", "lang": "en", "kind": "pause",
     "text": "Open the file called ... (pause for two seconds) ... final report."},
    {"id": "es_c1", "lang": "es", "kind": "complete", "text": "¿Qué hora es en la Ciudad de México?"},
    {"id": "es_c2", "lang": "es", "kind": "complete", "text": "Abre el reporte que guardé ayer, por favor."},
    {"id": "es_p1", "lang": "es", "kind": "pause",
     "text": "¿Puedes revisar si ... (pausa de dos segundos) ... los dos agentes siguen funcionando?"},
    {"id": "es_p2", "lang": "es", "kind": "pause",
     "text": "Abre el archivo que se llama ... (pausa de dos segundos) ... reporte final."},
]
TURN_BY_ID = {item["id"]: item for item in TURN_ITEMS}

_analysis_lock = threading.Lock()
_results_lock = threading.Lock()
_models = {}


# ------------------------------------------------------------------ storage
def read_json(name, default):
    path = RESULTS / name
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return default


def write_json(name, data):
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / name
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def append_result(name, entry):
    with _results_lock:
        data = read_json(name, [])
        data.append(entry)
        write_json(name, data)


def stamp():
    return time.strftime("%Y%m%d_%H%M%S")


# ------------------------------------------------------------------- audio
def model(name):
    """Silero or Smart Turn, loaded once. Callers hold _analysis_lock."""
    if name not in _models:
        _models[name] = sl.StreamingSilero(threads=1) if name == "silero" else sl.SmartTurn(threads=1)
    return _models[name]


def pcm16(body):
    if len(body) % 2:
        raise ValueError("the recording has an odd number of bytes")
    audio = np.frombuffer(body, dtype="<i2").astype(np.float32) / 32768.0
    if len(audio) < SR // 4:
        raise ValueError("the recording is shorter than a quarter of a second")
    return audio


def vad(audio):
    silero = model("silero")
    silero.reset()
    probs = [silero(w) for w in sl.windows_of(audio)]
    return probs, sl.hysteresis_segments(probs)


def seconds(segments):
    return [[round(b * WIN_S, 2), round(e * WIN_S, 2)] for b, e in segments]


def level(audio):
    w = sl.windows_of(audio)
    if not len(w):
        return {"median_db": None, "p95_db": None}
    db = 20 * np.log10(np.sqrt(np.mean(w ** 2, axis=1)) + 1e-9)
    return {"median_db": round(float(np.median(db)), 1), "p95_db": round(float(np.percentile(db, 95)), 1)}


def speech_report(audio):
    probs, segs = vad(audio)
    return {"seconds": round(len(audio) / SR, 2), "speech_segments": len(segs),
            "speech_s": round(sum(e - b for b, e in segs) * WIN_S, 2), "segments_s": seconds(segs),
            "max_prob": round(max(probs), 3) if probs else 0.0, "level": level(audio)}


# --------------------------------------------------------------- the tests
def echo_stimulus():
    """About 35 s of Tlamatini speaking: the same English and Spanish sentences."""
    out = ECHO_DIR / "echo_stimulus.wav"
    if out.exists():
        return out
    picks = [CLIPS / f"supertonic_F1_{lang}_{sid}.wav" for lang in ("en", "es") for sid in ("s1", "s2", "s3")]
    files = [f for f in picks if f.exists()] or sorted(CLIPS.glob("*.wav"))[:6]
    if not files:
        raise FileNotFoundError("no voice clips yet - run spike_voices.py --profile V3 first")
    parts, rate = [], None
    for f in files:
        pcm, sr = sf.read(str(f), dtype="float32", always_2d=False)
        if pcm.ndim > 1:
            pcm = pcm.mean(axis=1)
        rate = rate or sr
        if sr != rate:
            n = int(round(len(pcm) * rate / sr))
            pcm = np.interp(np.linspace(0, len(pcm) - 1, n), np.arange(len(pcm)), pcm).astype(np.float32)
        parts += [pcm, np.zeros(int(0.45 * rate), np.float32)]
    ECHO_DIR.mkdir(parents=True, exist_ok=True)
    sf.write(str(out), np.concatenate(parts), rate, subtype="PCM_16")
    return out


_stimulus = {}


def stimulus_16k():
    """The echo sound at 16 kHz, read once (None until it exists)."""
    if "pcm" not in _stimulus:
        path = ECHO_DIR / "echo_stimulus.wav"
        if not path.exists():
            return None
        pcm, rate = em.read_mono(path)
        _stimulus["pcm"] = em.resample(pcm, rate)
    return _stimulus["pcm"]


def in_cue_window(seg, cue_s):
    return seg[1] >= cue_s and seg[0] <= cue_s + 8.0


def echo_verdict(test, rep, cue_s):
    """The page's quick verdict. With the echo measured against the sound she played, a piece of
    'speech' only counts as her own voice coming back when it is coherent with that sound."""
    n = rep["speech_segments"]
    coh = (rep.get("echo") or {}).get("coherence")
    pieces = rep.get("pieces_echo") or [None] * n
    is_echo = [c is None or c >= em.PIECE_IS_ECHO_COHERENCE for c in pieces]
    if test == "control_noec":
        if coh is not None:
            if coh >= em.HEARS_HER_COHERENCE:
                return "valid", (f"The microphone does hear her voice from the speakers (coherence {coh:.3f}), "
                                 "so this test can see echo.")
            return "invalid", (f"The microphone barely heard her voice (coherence {coh:.3f}, the same as "
                               "silence). Turn the speakers up (no headphones) and run this test again.")
        if n:
            return "valid", "The microphone hears the speakers, so this test can see echo."
        return "invalid", ("The microphone did not hear the speakers. Turn the volume up "
                           "(or unplug headphones) and run it again.")
    if test == "bargein":
        if cue_s is None:
            return "bad", "The NOW cue never appeared; please run it again."
        segs = rep["segments_s"]
        inside = [s for s in segs if in_cue_window(s, cue_s)]
        outside = [ec for s, ec in zip(segs, is_echo) if not in_cue_window(s, cue_s)]
        echo_out = sum(outside)
        other_out = len(outside) - echo_out
        if not inside:
            return "bad", "It did not hear you over her voice."
        if echo_out:
            return "mixed", f"It heard you, but also {echo_out} false interruption(s) from her own voice."
        if other_out:
            return "ok", (f"It heard you over her voice. It also heard {other_out} piece(s) that are not her "
                          "voice (you repeating the phrase, or a noise).")
        return "ok", "It heard you over her voice, and nothing else."
    if n == 0:
        return "ok", "No false interruptions."
    if test == "quiet":
        return "bad", f"{n} false interruption(s): a sound in the room looked like speech."
    echo_n = sum(is_echo)
    if echo_n:
        return "bad", f"{echo_n} false interruption(s): the microphone took her voice for yours."
    return "mixed", (f"None from her voice, but the microphone heard {n} sound(s) that looked like speech "
                     "(you or a room noise).")


def post_echo(q, body, agent):
    test = q.get("test", "")
    if test not in ECHO_TESTS:
        raise ValueError(f"unknown test {test!r}")
    path = q.get("path", "none")
    if path not in ("A", "B", "C", "none"):
        raise ValueError(f"unknown playback path {path!r}")
    cue_s = float(q["cue_s"]) if q.get("cue_s") else None
    audio = pcm16(body)
    at = stamp()
    ECHO_DIR.mkdir(parents=True, exist_ok=True)
    wav = ECHO_DIR / f"{at}_{test}_{path}.wav"
    sf.write(str(wav), audio, SR, subtype="PCM_16")
    with _analysis_lock:
        rep = speech_report(audio)
        ref = stimulus_16k() if path != "none" else None
        if ref is not None:
            rep["echo"] = em.measure(ref, audio, cue_s)
            rep["pieces_echo"] = [em.piece_coherence(ref, audio, rep["echo"]["delay_s"], b, e)
                                  for b, e in rep["segments_s"]]
    verdict, message = echo_verdict(test, rep, cue_s)
    entry = {"at": at, "test": test, "path": path, "ec_requested": q.get("ec") == "1",
             "ec_actual": q.get("ec_actual"), "ns_actual": q.get("ns_actual"), "agc_actual": q.get("agc_actual"),
             "context_rate": q.get("rate"), "device": (q.get("device") or "")[:120], "cue_s": cue_s,
             "user_agent": agent[:200], "file": wav.name, "verdict": verdict, "message": message, **rep}
    append_result("echo_results.json", entry)
    print(f"  echo {test:13} path {path:4} segments {rep['speech_segments']:2}  speech {rep['speech_s']:5}s  "
          f"max p {rep['max_prob']:.2f}  p95 {rep['level']['p95_db']} dB  "
          f"coherence {(rep.get('echo') or {}).get('coherence')}  -> {verdict}", flush=True)
    return entry


def turn_report(audio, kind):
    probs, segs = vad(audio)
    if not segs:
        return {"error": "No speech was heard. Please say it again, a little closer to the microphone."}
    tail = int(0.25 * SR)  # the Ear asks Smart Turn after about a quarter second of silence
    end = min(len(audio), segs[-1][1] * sl.WINDOW + tail)
    if kind == "pause":
        gap_end = next(((e1 * sl.WINDOW) for (b1, e1), (b2, e2) in zip(segs, segs[1:])
                        if (b2 - e1) * WIN_S >= 0.6), None)
        if gap_end is None:
            return {"error": "I did not hear a pause in the middle. Please say it again and stop for "
                             "about two seconds where the dots are.", "segments_s": seconds(segs)}
        cut = min(len(audio), gap_end + tail)
    else:
        cut = end
    turn = model("smart_turn")
    p_cut = turn.probability(turn.features(audio[:cut]))
    p_end = turn.probability(turn.features(audio[:end]))
    decision = "finished" if p_cut >= 0.5 else "not finished"
    expected = "finished" if kind == "complete" else "not finished"
    return {"kind": kind, "cut_s": round(cut / SR, 2), "probability": round(p_cut, 3), "decision": decision,
            "expected": expected, "correct": decision == expected, "end_probability": round(p_end, 3),
            "segments_s": seconds(segs), "seconds": round(len(audio) / SR, 2)}


def post_turn(q, body):
    item = TURN_BY_ID.get(q.get("item", ""))
    if not item:
        raise ValueError("unknown sentence")
    audio = pcm16(body)
    at = stamp()
    TURN_DIR.mkdir(parents=True, exist_ok=True)
    wav = TURN_DIR / f"{at}_{item['id']}.wav"
    sf.write(str(wav), audio, SR, subtype="PCM_16")
    with _analysis_lock:
        rep = turn_report(audio, item["kind"])
    entry = {"at": at, "item": item["id"], "lang": item["lang"], "file": wav.name, **rep}
    append_result("turn_results.json", entry)
    if "error" in rep:
        print(f"  turn {item['id']}: {rep['error']}", flush=True)
    else:
        print(f"  turn {item['id']}: {rep['decision']:12} p={rep['probability']:.2f} "
              f"(expected {rep['expected']}) {'OK' if rep['correct'] else 'WRONG'}", flush=True)
    return entry


# ------------------------------------------------------------------ voices
def is_female(engine, voice):
    if engine == "windows":
        return voice in WINDOWS_FEMALE
    return bool(sv.FEMALE_ALLOW.match(voice))


def speed_table():
    table = {}
    for prof in ("V3", "V1"):
        data = read_json(f"voices_{prof}.json", {})
        for section in data.values():
            if not isinstance(section, dict):
                continue
            for row in section.get("rows") or []:
                key = (row["engine"], row["voice"], row["lang"])
                slot = table.setdefault(key, {}).setdefault(prof, {"rtf": [], "first": []})
                slot["rtf"].append(row["rtf"])
                if row.get("first_audio_s_streaming") is not None:
                    slot["first"].append(row["first_audio_s_streaming"])
                elif row.get("sentence") == "s1":
                    slot["first"].append(row["synth_s"])
    return table


def catalog():
    table = speed_table()
    same_model_v1 = {}
    for (engine, _voice, lang), profiles in table.items():
        if "V1" in profiles:
            same_model_v1.setdefault((engine, lang), profiles["V1"])
    voices = {}
    for f in sorted(CLIPS.glob("*.wav")):
        m = CLIP_RE.match(f.name)
        if not m or not is_female(m["engine"], m["voice"]):
            continue
        key = (m["engine"], m["voice"], m["lang"])
        entry = voices.setdefault(key, {"id": "_".join(key), "engine": key[0], "voice": key[1],
                                        "lang": key[2], "clips": {}})
        entry["clips"][m["sid"]] = f.name
    out = []
    for key, entry in voices.items():
        speed = {}
        for prof in ("V3", "V1"):
            slot = table.get(key, {}).get(prof)
            measured = slot is not None
            if slot is None and prof == "V1":
                slot = same_model_v1.get((key[0], key[2]))
            if slot and slot["rtf"]:
                speed[prof] = {"rtf": round(statistics.median(slot["rtf"]), 2),
                               "first_audio_s": round(statistics.median(slot["first"]), 2) if slot["first"] else None,
                               "measured_on_this_voice": measured}
        entry["speed"] = speed
        out.append(entry)
    sentences = {lang: [[sid, text] for sid, text in items] for lang, items in sv.SENTENCES.items()}
    return {"sentences": sentences, "voices": out, "choices": read_json("voice_choice.json", {})}


def post_choice(obj):
    lang = obj.get("lang")
    if lang not in ("en", "es"):
        raise ValueError("lang must be en or es")
    voices = {v["id"]: v for v in catalog()["voices"]}
    vid = obj.get("voice_id", "")
    if vid not in voices or voices[vid]["lang"] != lang:
        raise ValueError("unknown voice")
    ratings = {}
    for k, v in (obj.get("ratings") or {}).items():
        if k in voices and isinstance(v, int) and 1 <= v <= 5:
            ratings[k] = v
    with _results_lock:
        choices = read_json("voice_choice.json", {})
        choices[lang] = {"voice_id": vid, "engine": voices[vid]["engine"], "voice": voices[vid]["voice"],
                         "chosen_blind": bool(obj.get("blind")), "ratings": ratings,
                         "at": time.strftime("%Y-%m-%d %H:%M:%S")}
        write_json("voice_choice.json", choices)
    print(f"  voice choice {lang}: {vid} (blind={bool(obj.get('blind'))})", flush=True)
    return {"saved": True, "choices": choices}


# -------------------------------------------------------------------- http
class Handler(BaseHTTPRequestHandler):
    server_version = "Phase0/1"

    def log_message(self, fmt, *args):
        print(time.strftime("%H:%M:%S"), fmt % args, flush=True)

    def send_bytes(self, code, data, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, code, obj):
        self.send_bytes(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def send_file(self, path, ctype):
        if not path.is_file():
            return self.send_json(404, {"error": f"missing {path.name}"})
        return self.send_bytes(200, path.read_bytes(), ctype)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > MAX_UPLOAD:
            raise ValueError(f"upload size {n} is out of range")
        return self.rfile.read(n)

    def same_origin(self):
        port = self.server.server_address[1]
        return self.headers.get("Origin") in (None, f"http://127.0.0.1:{port}", f"http://localhost:{port}")

    def do_GET(self):
        p = unquote(urlparse(self.path).path)
        try:
            if p in ("/", "/index.html"):
                return self.send_file(WEB / "index.html", HTML)
            if p.lstrip("/") in STATIC:
                return self.send_file(WEB / p.lstrip("/"), STATIC[p.lstrip("/")])
            if p.startswith("/clips/"):
                name = p[len("/clips/"):]
                m = CLIP_RE.match(name)
                if not m or not is_female(m["engine"], m["voice"]):
                    return self.send_json(404, {"error": "unknown clip"})
                return self.send_file(CLIPS / name, "audio/wav")
            if p == "/api/voices":
                return self.send_json(200, catalog())
            if p == "/api/echo_stimulus.wav":
                return self.send_file(echo_stimulus(), "audio/wav")
            if p == "/api/echo_results":
                return self.send_json(200, read_json("echo_results.json", []))
            if p == "/api/turn_items":
                return self.send_json(200, TURN_ITEMS)
            if p == "/api/turn_results":
                return self.send_json(200, read_json("turn_results.json", []))
            if p == "/favicon.ico":
                return self.send_bytes(204, b"", "image/x-icon")
            return self.send_json(404, {"error": "not found"})
        except Exception as exc:  # report, never crash the server
            return self.send_json(500, {"error": f"{type(exc).__name__}: {exc}"})

    def do_POST(self):
        url = urlparse(self.path)
        q = {k: v[-1] for k, v in parse_qs(url.query).items()}
        if not self.same_origin():
            return self.send_json(403, {"error": "cross-origin request refused"})
        try:
            if url.path == "/api/echo":
                return self.send_json(200, post_echo(q, self.body(), self.headers.get("User-Agent", "")))
            if url.path == "/api/turn":
                return self.send_json(200, post_turn(q, self.body()))
            if url.path == "/api/choice":
                return self.send_json(200, post_choice(json.loads(self.body().decode("utf-8"))))
            return self.send_json(404, {"error": "not found"})
        except ValueError as exc:
            return self.send_json(400, {"error": str(exc)})
        except Exception as exc:
            return self.send_json(500, {"error": f"{type(exc).__name__}: {exc}"})


class Phase0Server(ThreadingHTTPServer):
    """One server per port. http.server turns SO_REUSEADDR on, and on Windows that lets a
    second copy bind a port another server is already answering on, so an old copy could
    keep answering with old code (2026-11-28). Without it, a second copy stops at once."""

    allow_reuse_address = False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8791)
    args = parser.parse_args()
    for d in (RESULTS, ECHO_DIR, TURN_DIR):
        d.mkdir(parents=True, exist_ok=True)
    try:  # take the port first, so a second copy stops before loading anything
        httpd = Phase0Server(("127.0.0.1", args.port), Handler)
    except OSError as exc:
        print(f"Port {args.port} is already in use, so this server did not start ({exc}).", flush=True)
        print("Another Phase 0 server is probably still running: run run_server.ps1 again "
              "(it stops the old one first) or close the old window.", flush=True)
        return 2
    try:
        stim = echo_stimulus()
        print(f"Echo sound: {stim.name}, {sf.info(str(stim)).duration:.1f} s", flush=True)
    except FileNotFoundError as exc:
        print(f"Echo sound not ready: {exc}", flush=True)
    with _analysis_lock:  # load both models now, so the first answer is quick
        model("silero")
        model("smart_turn")
    print(f"Voices on disk: {len(catalog()['voices'])} (female only)", flush=True)
    print(f"Phase 0 pages ready: http://127.0.0.1:{args.port}/   (close this window to stop)", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
