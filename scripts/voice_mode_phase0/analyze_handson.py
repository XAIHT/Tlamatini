# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode Phase 0 - analysis of Angela's hands-on recordings (echo and pauses).

Reads only this edition's own workspace, <repo>/Temp/voice_mode_phase0/:
  echo/      the echo-test recordings and echo_stimulus.wav (what she played)
  turns/     the pause-test recordings
  results/   echo_results.json and turn_results.json, written by the test pages
and answers what the pages' quick verdicts cannot:
  1. Echo: how much of Tlamatini's own voice reached the microphone in each test,
     measured against the sound she actually played (delay, coherence and echo
     level), so a quiet speaker can be told apart from good echo cancellation.
  2. Pieces of speech the pages counted: each one is transcribed with
     faster-whisper (small, already on disk) and compared with the sentence
     Tlamatini was saying at that moment: her own voice leaking through, Angela,
     or unclear.
  3. Pauses: how Smart Turn's answer changes as the silence grows, and which
     rule (how sure before answering, longest wait otherwise, re-check or not)
     would have kept Tlamatini from interrupting Angela on her real recordings,
     and how long each rule makes her wait after a finished sentence.
Nothing leaves this computer and nothing is downloaded.

Usage:  <phase0 venv python> -u analyze_handson.py
Writes: <repo>/Temp/voice_mode_phase0/results/handson_analysis.json
"""

import json
import pathlib
import re
import statistics
import sys
import time
import unicodedata

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import echo_math as em  # noqa: E402  - the same echo measurements the test pages use
import phase0_server as ps  # noqa: E402  - the same folders, Silero and Smart Turn the pages use
import spike_listening as sl  # noqa: E402
import spike_voices as sv  # noqa: E402

SR = sl.SR
OFFSETS = (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0)  # seconds of silence when Smart Turn is asked
THRESHOLDS = (0.5, 0.7, 0.8, 0.9, 0.93, 0.95)
LONGEST_WAITS = (1.0, 1.5, 2.0, 3.0)
STIM_GAP_S = 0.45               # phase0_server.echo_stimulus leaves this silence after each sentence
CUE_WINDOW_S = 8.0              # phase0_server.echo_verdict: what counts as Angela after the NOW cue
ANGELA_PHRASE = "Tlamatini, detente, por favor."
ASR_MODEL = "small"


# ------------------------------------------------------------- transcripts
def words(text):
    text = unicodedata.normalize("NFKD", (text or "").lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return [w for w in re.findall(r"[a-z0-9]+", text) if len(w) >= 3]


def overlap(heard, reference):
    heard_words, ref = words(heard), set(words(reference))
    return round(sum(w in ref for w in heard_words) / len(heard_words), 2) if heard_words else 0.0


def load_asr():
    from faster_whisper import WhisperModel
    try:
        return WhisperModel(ASR_MODEL, device="cpu", compute_type="int8", cpu_threads=4, local_files_only=True)
    except Exception as exc:  # not on disk: never download here, just skip the transcripts
        print(f"faster-whisper '{ASR_MODEL}' is not available offline ({type(exc).__name__}); "
              "the pieces will not be transcribed.", flush=True)
        return None


def transcribe(asr, audio):
    """Best of a Spanish and an English decode (by average log-probability)."""
    if asr is None or len(audio) < SR // 4:
        return None
    best = None
    for lang in ("es", "en"):
        segments, _info = asr.transcribe(audio, language=lang, beam_size=5, temperature=0.0,
                                         vad_filter=False, condition_on_previous_text=False)
        segs = list(segments)
        text = " ".join(s.text.strip() for s in segs).strip()
        logp = statistics.mean(s.avg_logprob for s in segs) if segs else -9.0
        no_speech = max((s.no_speech_prob for s in segs), default=1.0)
        cand = {"lang": lang, "text": text, "avg_logprob": round(logp, 3), "no_speech_prob": round(no_speech, 3)}
        if best is None or cand["avg_logprob"] > best["avg_logprob"]:
            best = cand
    return best


def classify(heard, playing_text):
    if not heard or not words(heard["text"]) or heard["no_speech_prob"] > 0.6:
        return "no words"
    by_echo = overlap(heard["text"], playing_text) if playing_text else 0.0
    by_angela = overlap(heard["text"], ANGELA_PHRASE)
    if by_angela >= 0.5 and by_angela >= by_echo:
        return "Angela"
    if by_echo >= 0.5:
        return "Tlamatini (echo)"
    return "unclear"


# --------------------------------------------------------------------- echo
def stimulus_clips(rate):
    clips = []
    for lang in ("es", "en"):
        for sid, text in sv.SENTENCES[lang]:
            path = ps.CLIPS / f"supertonic_F1_{lang}_{sid}.wav"
            if path.exists():
                pcm, clip_rate = em.read_mono(path)
                if clip_rate == rate:
                    clips.append({"lang": lang, "sid": sid, "text": text, "pcm": pcm})
    return clips


def echo_analysis(asr):
    entries = ps.read_json("echo_results.json", [])
    stim_path = ps.ECHO_DIR / "echo_stimulus.wav"
    if not entries or not stim_path.exists():
        return None
    stim_raw, rate = em.read_mono(stim_path)
    timeline = em.stimulus_timeline(stim_raw, rate, stimulus_clips(rate), STIM_GAP_S)
    stim = em.resample(stim_raw, rate)
    tests, pieces = [], []
    for e in entries:
        wav = ps.ECHO_DIR / e.get("file", "")
        if not e.get("file") or not wav.exists():
            continue
        mic, mic_rate = em.read_mono(wav)
        mic = em.resample(mic, mic_rate)
        played = e.get("path") != "none"
        m = em.measure(stim, mic, e.get("cue_s"))
        tests.append({"at": e.get("at"), "test": e.get("test"), "path": e.get("path"),
                      "echo_cancellation": e.get("ec_actual"), "played": played, **m,
                      "silero_pieces": e.get("speech_segments"), "page_verdict": e.get("verdict")})
        cue = e.get("cue_s")
        for b, en in e.get("segments_s") or []:
            t0, t1 = b - m["delay_s"], en - m["delay_s"]
            playing = [s for s in timeline if s["start_s"] < t1 and s["end_s"] > t0] if played else []
            playing_text = " / ".join(s["text"] for s in playing)
            piece = mic[int(max(0.0, b - 0.3) * SR): int((en + 0.3) * SR)]
            heard = transcribe(asr, piece)
            inside = bool(cue) and en >= cue and b <= cue + CUE_WINDOW_S
            pieces.append({"at": e.get("at"), "test": e.get("test"), "path": e.get("path"),
                           "start_s": b, "end_s": en,
                           "page_counted_it_as": "Angela (after the cue)" if inside else "false interruption",
                           "tlamatini_was_saying": playing_text, "heard": heard,
                           "coherence_with_her_voice": em.piece_coherence(stim, mic, m["delay_s"], b, en)
                           if played else None,
                           "verdict": classify(heard, playing_text)})
    return {"stimulus": {"file": stim_path.name, "seconds": round(len(stim) / SR, 2), "timeline": timeline},
            "tests": tests, "pieces": pieces}


def show_echo(echo):
    print("=== Echo: how much of Tlamatini's voice reached the microphone", flush=True)
    print(f"  {'when':15} {'test':13} {'path':4} {'echo canc.':10} {'delay':>6} {'peak':>6} {'coher.':>7} "
          f"{'echo share':>10} {'mic dB':>7} {'echo dB':>7}  page", flush=True)
    for r in echo["tests"]:
        coh = "-" if r["coherence"] is None else f"{r['coherence']:.3f}"
        share = "-" if r["echo_share_pct"] is None else f"{r['echo_share_pct']:.1f}%"
        print(f"  {str(r['at']):15} {str(r['test']):13} {str(r['path']):4} {str(r['echo_cancellation']):10} "
              f"{r['delay_s']:6.2f} {r['peak_clarity']:6.1f} {coh:>7} {share:>10} {str(r['mic_band_db']):>7} "
              f"{str(r['echo_band_db']):>7}  {r['page_verdict']} ({r['silero_pieces']} pieces)", flush=True)
    print("=== Pieces of speech the page counted (transcribed here)", flush=True)
    for p in echo["pieces"]:
        heard = p["heard"]["text"] if p["heard"] else "(not transcribed)"
        print(f"  {str(p['test']):12} {p['path']} {p['start_s']:6.2f}-{p['end_s']:6.2f} s  "
              f"{p['page_counted_it_as']:24} -> {p['verdict']:16} heard: {heard[:80]!r}", flush=True)
        if p["tlamatini_was_saying"]:
            print(f"      she was saying: {p['tlamatini_was_saying']!r}  (coherence {p['coherence_with_her_voice']})",
                  flush=True)


# ------------------------------------------------------------------- pauses
def smart_turn_trajectory(turn, audio, start, limit_s):
    out = {}
    for s in OFFSETS:
        if s > limit_s:
            break
        cut = start + int(round(s * SR))
        if cut > len(audio):
            break
        out[s] = round(turn.probability(turn.features(audio[:cut])), 3)
    return out


def answer_time(p_by_s, threshold, wait, recheck):
    """When the Ear would answer: as soon as Smart Turn is sure enough (at the first check, or at
    every check if recheck), otherwise when the silence reaches the longest wait."""
    for s in OFFSETS:
        if s > wait:
            break
        p = p_by_s.get(s)
        if p is None:
            break
        if (recheck or s == OFFSETS[0]) and p >= threshold:
            return s
    return wait


def median_curve(samples):
    curve = {}
    for s in OFFSETS:
        vals = [m["p"][s] for m in samples if s in m["p"]]
        if vals:
            curve[s] = {"median": round(statistics.median(vals), 3), "n": len(vals)}
    return curve


def turn_analysis():
    entries = [e for e in ps.read_json("turn_results.json", []) if e.get("file")]
    if not entries:
        return None
    turn = ps.model("smart_turn")
    mids, ends = [], []
    w = sl.WINDOW
    for e in entries:
        wav = ps.TURN_DIR / e["file"]
        item = ps.TURN_BY_ID.get(e.get("item"))
        if not wav.exists() or not item:
            continue
        audio, rate = em.read_mono(wav)
        audio = em.resample(audio, rate)
        _probs, segs = ps.vad(audio)
        if not segs:
            continue
        for (_b1, e1), (b2, _e2) in zip(segs, segs[1:]):
            gap = (b2 - e1) * w / SR
            if gap >= OFFSETS[0]:
                mids.append({"file": e["file"], "item": item["id"], "kind": item["kind"], "gap_s": round(gap, 2),
                             "p": smart_turn_trajectory(turn, audio, e1 * w, gap - 0.02)})
        end = segs[-1][1] * w
        trailing = (len(audio) - end) / SR
        ends.append({"file": e["file"], "item": item["id"], "kind": item["kind"], "trailing_s": round(trailing, 2),
                     "p": smart_turn_trajectory(turn, audio, end, trailing)})
    usable_ends = [en for en in ends if en["p"]]
    rules = []
    for threshold in THRESHOLDS:
        for wait in LONGEST_WAITS:
            for recheck in (False, True):
                cut = [answer_time(m["p"], threshold, wait, recheck) < m["gap_s"] for m in mids]
                cut_pause = [c for c, m in zip(cut, mids) if m["kind"] == "pause"]
                lat = [answer_time(en["p"], threshold, wait, recheck) for en in usable_ends]
                rules.append({"threshold": threshold, "longest_wait_s": wait, "recheck": recheck,
                              "interrupted": sum(cut), "mid_silences": len(mids),
                              "interrupted_in_pause_items": sum(cut_pause), "pause_item_silences": len(cut_pause),
                              "end_wait_median_s": round(statistics.median(lat), 2) if lat else None,
                              "end_wait_max_s": max(lat) if lat else None,
                              "ends_answered_at_once": sum(t == OFFSETS[0] for t in lat), "ends": len(lat)})
    first = OFFSETS[0]
    page_rule = {"pause_item_silences_judged_finished_at_0.25s": sum(
        m["p"].get(first, 0.0) >= 0.5 for m in mids if m["kind"] == "pause"),
        "pause_item_silences": sum(m["kind"] == "pause" for m in mids)}
    return {"mid_silences": mids, "ends": ends, "rules": rules, "page_rule": page_rule,
            "curves": {"pause_items_mid_silence": median_curve([m for m in mids if m["kind"] == "pause"]),
                       "complete_items_mid_silence": median_curve([m for m in mids if m["kind"] != "pause"]),
                       "sentence_ends": median_curve(usable_ends)}}


def show_pauses(pauses):
    print("=== Pauses: Smart Turn as the silence grows (median probability of 'finished')", flush=True)
    for name, curve in pauses["curves"].items():
        cells = "  ".join(f"{s:>4}s {v['median']:.2f} (n={v['n']})" for s, v in curve.items())
        print(f"  {name:28} {cells or '(no such silences)'}", flush=True)
    pr = pauses["page_rule"]
    print(f"  Today's rule (0.5 at 0.25 s) calls {pr['pause_item_silences_judged_finished_at_0.25s']} of "
          f"{pr['pause_item_silences']} mid-sentence pauses 'finished'.", flush=True)
    print("=== Rules, best first (fewest interruptions, then the shortest wait after finished sentences)", flush=True)
    ranked = sorted(pauses["rules"], key=lambda r: (r["interrupted"], r["end_wait_median_s"] or 9, r["threshold"]))
    for r in ranked[:12]:
        print(f"  sure >= {r['threshold']:.2f}  longest wait {r['longest_wait_s']:.1f} s  "
              f"re-check {'yes' if r['recheck'] else 'no ':3}  ->  interrupts {r['interrupted']}/{r['mid_silences']} "
              f"silences ({r['interrupted_in_pause_items']}/{r['pause_item_silences']} in pause sentences);  "
              f"after a finished sentence: median {r['end_wait_median_s']} s, max {r['end_wait_max_s']} s, "
              f"{r['ends_answered_at_once']}/{r['ends']} at once", flush=True)


# --------------------------------------------------------------------- main
def main():
    t0 = time.perf_counter()
    report = {"workspace": str(ps.BASE), "made": time.strftime("%Y-%m-%d %H:%M:%S")}
    have_echo = bool(ps.read_json("echo_results.json", []))
    have_turns = bool(ps.read_json("turn_results.json", []))
    if not (have_echo or have_turns):
        print("No hands-on recordings in this edition yet: run the tests on its own pages first.", flush=True)
        report["note"] = "no hands-on recordings in this edition yet"
    if have_echo:
        report["echo"] = echo_analysis(load_asr())
        if report["echo"]:
            show_echo(report["echo"])
    if have_turns:
        report["pauses"] = turn_analysis()
        if report["pauses"]:
            show_pauses(report["pauses"])
    ps.RESULTS.mkdir(parents=True, exist_ok=True)
    out = ps.RESULTS / "handson_analysis.json"
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Results written to {out}  ({time.perf_counter() - t0:.1f} s)", flush=True)


if __name__ == "__main__":
    main()
