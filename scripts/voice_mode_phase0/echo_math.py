# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Voice Mode Phase 0 - echo measurements shared by the test pages and the analysis.

They compare a microphone recording with the very sound Tlamatini played, so a
quiet speaker, or a microphone that removes the speaker sound by itself, can be
told apart from good echo cancellation, and each piece of "speech" can be
checked for being her own voice coming back. NumPy only; nothing is downloaded.
"""

import numpy as np
import soundfile as sf

SR = 16000
BAND = (300.0, 3400.0)          # where speech, and its echo, carry most of their energy
# Silence gave a coherence of 0.001-0.003 over a whole recording on 2026-11-28; ten times that
# means the microphone really hears her.
HEARS_HER_COHERENCE = 0.02
# Angela's own words gave 0.007-0.04 against Tlamatini's voice on 2026-11-28. Provisional until a
# loud control recording shows what real echo pieces give.
PIECE_IS_ECHO_COHERENCE = 0.1
CUE_AFTER_START_S = 6.0         # echo.html shows NOW six seconds after her voice starts


def read_mono(path):
    pcm, rate = sf.read(str(path), dtype="float32", always_2d=False)
    if pcm.ndim > 1:
        pcm = pcm.mean(axis=1)
    return pcm.astype(np.float32), rate


def resample(pcm, rate, sr=SR):
    """Band-limited (FFT) resampling, so nothing above the new Nyquist folds back into speech."""
    if rate == sr or not len(pcm):
        return pcm
    n_new = int(round(len(pcm) * sr / rate))
    spec = np.fft.rfft(pcm)
    keep = n_new // 2 + 1
    spec = spec[:keep] if len(spec) >= keep else np.pad(spec, (0, keep - len(spec)))
    return (np.fft.irfft(spec, n=n_new) * (n_new / len(pcm))).astype(np.float32)


def band_mask(freqs):
    return (freqs >= BAND[0]) & (freqs <= BAND[1])


def band_db(y):
    if not len(y):
        return None
    spec = np.fft.rfft(y)
    spec[~band_mask(np.fft.rfftfreq(len(y), 1.0 / SR))] = 0
    yb = np.fft.irfft(spec, len(y))
    return round(float(10 * np.log10(np.mean(yb ** 2) + 1e-12)), 1)


def gcc_delay(mic, ref, max_lag_s=3.0):
    """Delay of ref inside mic (GCC-PHAT in the speech band) and how clearly the peak stands out
    (peak over the median; unrelated signals give about 6 to 9)."""
    n = 1 << int(np.ceil(np.log2(len(mic) + len(ref))))
    cross = np.fft.rfft(mic, n) * np.conj(np.fft.rfft(ref, n))
    cross[~band_mask(np.fft.rfftfreq(n, 1.0 / SR))] = 0
    cross /= np.abs(cross) + 1e-12
    cc = np.fft.irfft(cross, n)[: int(max_lag_s * SR) + 1]
    k = int(np.argmax(cc))
    return k / SR, float(cc[k] / (np.median(np.abs(cc)) + 1e-12))


def aligned_pair(ref, mic, delay_s, start_s=0.0, end_s=None):
    """ref[t] next to mic[t + delay], optionally only for ref time [start_s, end_s)."""
    d = int(round(delay_s * SR))
    lo = max(0, int(max(0.0, start_s) * SR))
    hi = len(ref) if end_s is None else min(len(ref), int(end_s * SR))
    hi = min(hi, len(mic) - d)
    if hi <= lo:
        return np.zeros(0, np.float32), np.zeros(0, np.float32)
    return ref[lo:hi], mic[lo + d: hi + d]


def coherence(x, y, nper=1024):
    """Mean magnitude-squared coherence in the speech band, and the share of y's band energy that
    a linear filter of x explains (the echo share). Unrelated signals give about 1/segments."""
    n = min(len(x), len(y))
    if n < nper:
        return None, None, 0
    step = nper // 2
    win = np.hanning(nper).astype(np.float32)
    xs = np.lib.stride_tricks.sliding_window_view(x[:n], nper)[::step] * win
    ys = np.lib.stride_tricks.sliding_window_view(y[:n], nper)[::step] * win
    fx, fy = np.fft.rfft(xs, axis=1), np.fft.rfft(ys, axis=1)
    band = band_mask(np.fft.rfftfreq(nper, 1.0 / SR))
    sxx = np.sum(np.abs(fx) ** 2, axis=0)[band]
    syy = np.sum(np.abs(fy) ** 2, axis=0)[band]
    sxy = np.sum(fy * np.conj(fx), axis=0)[band]
    msc = np.abs(sxy) ** 2 / (sxx * syy + 1e-20)
    share = np.sum(np.abs(sxy) ** 2 / (sxx + 1e-20)) / (np.sum(syy) + 1e-20)
    return float(np.mean(msc)), float(share), int(xs.shape[0])


def measure(ref, mic, cue_s=None):
    """How much of ref (what she played, 16 kHz) is inside mic: delay, coherence, echo level."""
    delay, clarity = gcc_delay(mic, ref)
    source = "measured"
    if cue_s and clarity < 8.0:   # Angela's own voice can hide the echo peak; the cue fixes the start
        delay, source = max(0.0, float(cue_s) - CUE_AFTER_START_S), "from the NOW cue"
    x, y = aligned_pair(ref, mic, delay)
    coh, share, nseg = coherence(x, y)
    mic_db = band_db(y)
    echo_db = round(mic_db + 10 * np.log10(share + 1e-12), 1) if (mic_db is not None and share) else None
    return {"delay_s": round(delay, 3), "delay_source": source, "peak_clarity": round(clarity, 1),
            "coherence": None if coh is None else round(coh, 3),
            "echo_share_pct": None if share is None else round(100 * share, 1),
            "mic_band_db": mic_db, "echo_band_db": echo_db, "segments": nseg}


def piece_coherence(ref, mic, delay_s, start_s, end_s):
    """Coherence of the recording's piece [start_s, end_s) with what she was playing right then."""
    x, y = aligned_pair(ref, mic, delay_s, start_s - delay_s, end_s - delay_s)
    coh, _share, _n = coherence(x, y, nper=512)
    return None if coh is None else round(coh, 3)


def stimulus_timeline(stim, rate, clips, gap_s):
    """Which sentence the echo sound plays when. clips: dicts with lang, sid, text and pcm (at rate),
    found one after another, each followed by gap_s of silence."""
    clips = list(clips)

    def match(clip, pos):
        seg = stim[pos: pos + len(clip["pcm"])]
        n = min(len(seg), len(clip["pcm"]))
        if n < rate // 10:
            return -1.0
        a, b = seg[:n], clip["pcm"][:n]
        return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))

    timeline, pos, gap = [], 0, int(gap_s * rate)
    while clips and pos < len(stim):
        scores = [match(c, pos) for c in clips]
        i = int(np.argmax(scores))
        if scores[i] < 0.5:
            break
        best = clips.pop(i)
        timeline.append({"lang": best["lang"], "sid": best["sid"], "text": best["text"],
                         "start_s": round(pos / rate, 3), "end_s": round((pos + len(best["pcm"])) / rate, 3)})
        pos += len(best["pcm"]) + gap
    return timeline
