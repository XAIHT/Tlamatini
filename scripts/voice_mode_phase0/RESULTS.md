<!-- Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1 -->
# Voice Mode · Phase 0 results (Tlamatini, English edition)

Measured on Angela's computer on 2026-11-27, with the Latin-American Spanish
update of 2026-11-28. The same Phase 0 was mirrored into Tlamatini-Spanish with
its own workspace; its results are in
`C:\Development\XAIHT\Tlamatini-Spanish\scripts\voice_mode_phase0\RESULTS.md`.
Nothing here is committed. Raw numbers: `Temp/voice_mode_phase0/results/*.json`.

## The machine

- 22-thread Intel laptop CPU (16 physical cores), 15.5 GB usable RAM, NVMe SSD.
- NVIDIA RTX 4070 Laptop GPU with **8 GB** (the design assumed 12 GB).
- Free memory was only 2.4 GB during this run, so every spike ran one at a time.
- **V3** = this computer. **V2** = CPU only, 8 threads. **V1** = an injected
  modest computer: 4 cores, 2 threads, Below Normal priority, GPU hidden.

## Exit criteria

| Criterion from the design | Status |
|---|---|
| Playback path chosen, with measured false interruptions | **Done** (section 9): Angela chose path B (Web Audio); with a valid control, A, B and C all gave 0 false interruptions |
| English and Spanish voices chosen by Angela | **Done** (section 8): Bella (English) and Dora (Spanish), both Kokoro; on the graphics card they speak without gaps, and without one Supertonic stays (section 9) |
| A measured latency budget replaces the illustrative one | **Done** (section 5); with Kokoro on the graphics card, about 1.5 s (section 9) |

## 1. Listening: Silero VAD v5 and Smart Turn v3.2

| Measure | Development Python | Tlamatini's carried Python | V1 |
|---|---|---|---|
| Silero per 32 ms window (median / p95) | 0.09 / 0.17 ms | 0.09 / 0.13 ms | 0.09 / 0.18 ms |
| Smart Turn decision (median / p95) | 29.8 / 35.0 ms (4 threads) | 25.5 / 31.1 ms | 46.7 / 63.1 ms (1 thread) |

- Silero streamed in 512-sample windows gives exactly the batch result
  (largest difference 0.0). Speech recall on the fixtures: 0.975 to 1.0.
- Both models run in the Python Tlamatini already ships; no new dependency.
- Smart Turn on the Windows-voice fixtures: complete sentences 10/12, cut in the
  middle of a word 10/12, complete with noise (SNR 15 dB) 11/12, **pause in the
  middle 0/12**. The synthetic voice says the fragment before the pause with a
  finished intonation (mean probability 0.97), so this needs real recordings
  (`/turns.html`), not a model change.
- Our feature extraction matches the reference (largest difference 7e-6) and
  gives the same decision on 48/48 fixtures.

## 2. Speech to text: faster-whisper

Twelve test sentences (eight English, four Latin-American Spanish), about six
seconds each. Time is per sentence.

| Profile | Model | Time (median) | Real-time factor | WER English | WER Spanish | Load |
|---|---|---|---|---|---|---|
| V2 (8 threads) | base | 0.56 s | 0.10 | 0.00 | 0.05 | 0.4 s |
| V2 | small | 1.77 s | 0.30 | 0.00 | 0.06 | 1.1 s |
| V2 | large-v3-turbo | 6.33 s | 1.06 | 0.00 | 0.02 | 3.3 s |
| V1 (2 threads) | base | 1.03 s | 0.17 | 0.00 | 0.05 | 0.4 s |
| V1 | small | 3.29 s | 0.56 | 0.00 | 0.04 | 1.1 s |
| V1 | large-v3-turbo | 14.16 s | 2.28 | 0.00 | not measured | 3.6 s |

- **The GPU path does not work today.** Both GPU profiles stop with
  `cublas64_12.dll is not found`: ctranslate2 4.8.0 needs the CUDA 12 runtime
  (cuBLAS, cuDNN 9) and this computer has CUDA 13.4. Tlamatini's Whisperer
  falls back to the CPU without saying so. Installing the CUDA 12 runtime
  libraries is a download and needs Angela's approval.
- large-v3-turbo is too slow on the CPU (2.3× slower than speech on V1). `base`
  is the right default for V1; `small` for V2.
- On V1, large-v3-turbo ran only the first three (English) sentences to save
  time, so it has no Spanish WER.

## 3. Voices (female only)

"First sentence" is the time to make the whole first test sentence. Orpheus
streams, so its first sound can start earlier (last column).

| Engine | V3 first sentence | V3 real-time factor | V1 first sentence | V1 real-time factor | First sound while streaming |
|---|---|---|---|---|---|
| Supertonic 3 (F1–F5) | 0.86 s | 0.22 | 2.13 s | 0.57 | — |
| Kokoro-82M int8 | 3.05 s | 0.96 | 5.60 s | 2.05 | — |
| Orpheus 3.8B Q4 (Ollama, GPU) | 4.99 s | 1.45 | not run | — | 0.55 s |
| Windows voices (Zira, Sabina) | 0.05 s | 0.005 | — | — | — |

- **Supertonic 3 is the only neural voice fast enough for everyone**: 4–5×
  faster than speech here and still 1.7× faster on a modest computer.
- Kokoro only just keeps up here and is twice too slow on a modest computer.
- Orpheus starts fast (0.55 s) but makes 68 audio tokens per second where real
  time needs about 84, so it falls behind during long sentences even on this GPU.
  It also speaks English only.
- **Latin-American Spanish:** Kokoro now uses espeak `es-419`, not Spain's `es`
  (which pronounces c/z with a "th" sound). Its Spanish clips were regenerated on
  2026-11-28; the speed numbers above are from the original run. Windows'
  Sabina voice is Mexican Spanish. Supertonic's Spanish accent still needs
  Angela's ears.
- Kokoro reaches espeak-ng (GPL) through phonemizer: check the licence before
  shipping it.

## 4. Chat: time to the first sentence she can speak

Ten short requests to `deepseek-v4.1-flash:cloud` with a lean voice prompt
(about 170 tokens). There is no local chat model in Ollama on this computer
(only cloud models, Orpheus and the embedder).

| Thinking | First token (median) | First sentence (median) | Thinking characters |
|---|---|---|---|
| model default | 0.67 s | 0.71 s | 385 |
| off (`think: false`) | 0.34 s | 0.37 s | 0 |
| low (`think: "low"`) | 0.38 s | 0.58 s | 191 |

The real Tlamatini system prompt is much larger, so these are the lower limit.

## 5. Measured latency budget

From the moment Angela stops talking to the first sound of the answer:

| Step | V3 today (CPU speech to text) | V1 modest computer |
|---|---|---|
| Silence before the Ear decides | 0.25 s | 0.25 s |
| Smart Turn | 0.03 s | 0.05 s |
| Speech to text (`base`, six-second sentence) | 0.56 s | 1.03 s |
| Chat first sentence (thinking off) | 0.37 s | 0.37 s |
| Supertonic first sentence | 0.86 s | 2.13 s |
| **Total** | **about 2.1 s** | **about 3.8 s** |

With thinking left on, add about 0.3 s. Speaking the first phrase instead of the
whole first sentence, and streaming partial transcripts, are the two biggest
remaining cuts. Working GPU speech to text would save about 0.35 s more on V3.

## 6. What changes in the design

1. The GPU has 8 GB, not 12 GB.
2. GPU speech to text needs the CUDA 12 runtime; until then the plan must assume
   CPU recognition and say so to the user instead of falling back silently.
3. Default voice engine: Supertonic 3. Kokoro and Orpheus become optional. Updated
   (section 9): Angela's voices are Kokoro, which runs on NVIDIA graphics cards;
   Supertonic stays for computers without one.
4. Spanish speech and voices are Latin-American (`es-419`, es-MX), never Spain's.
5. Smart Turn's pause behaviour must be validated with real recordings.
6. Keep every model loaded once: free memory can be as low as 1 GB.

## 7. Still to do (with Angela)

Run the local pages and do the three tests: English edition
`http://127.0.0.1:8791/` (`phase0_server.py`), Spanish edition
`http://127.0.0.1:8792/` (its own copy in Tlamatini-Spanish).

1. Echo test: quiet room, control with echo cancellation off, paths A/B/C, and
   talking over her.
2. Choose the voices (blind listening, then save).
3. Record the eight sentences (four with a pause in the middle).

## 8. Hands-on tests with Angela (2026-11-28)

Angela ran the three tests on the Spanish edition's pages (`http://127.0.0.1:8792/`,
the same code as this edition), in Chrome 158 with her speakers and the laptop's
microphone array (Intel Smart Sound Technology). Recordings and raw results are in the
Spanish edition's own `Temp/voice_mode_phase0/` folder.

### Voices

Chosen blind: **Bella** for English and **Dora** for Spanish. Both are Kokoro, the slow
engine: about 3 s to the first sentence here (Supertonic: 0.86 s), and about twice too
slow on a modest computer. With Kokoro on the CPU, the section 5 budget rises from about
2.1 s to about 4.3 s on V3. To decide: Kokoro on the graphics card (a download to
measure first), or Kokoro where it keeps up and Supertonic on modest computers.

### Echo

| Test | Result |
|---|---|
| Quiet room | 0 false interruptions (the first try counted 1 in its first second) |
| Control, echo cancellation off | "Valid", barely: one 0.35 s piece in 35 s of speech (it did not really hear her: section 9) |
| Path A (audio element) | 0 false interruptions |
| Path B (Web Audio) | 0 false interruptions |
| Path C (WebRTC loopback) | 0 false interruptions |
| Talking over her (path C), 2 tries | Heard Angela both times, plus 7 and 2 other pieces counted as false |

- With echo cancellation off, the microphone barely heard the speakers (p95 level
  −47.5 dB against −55.9 dB for the quiet room). Either the speakers were quiet, or the
  microphone or Windows already cancels echo, so the 0 for A, B and C does not separate
  the paths yet. The control needs to be repeated with the speakers louder.
- In "talking over her", only the 8 s after the NOW cue count as Angela; everything else
  counts as Tlamatini's voice. One piece came before the cue (at 4.2 s). Transcribing them
  settled it (section 9): they were all Angela.
- Playback path: **not decided yet.**

### Pauses (Smart Turn on real recordings)

| Sentences | Tries judged | Correct |
|---|---|---|
| Complete (4) | 4 | 4 (0.94 to 0.99 sure) |
| Pause in the middle (4) | 15 | 3 |

- "Abre el archivo que se llama … reporte final" was judged "finished" in all 9 tries.
- The decision is made 0.25 s after she stops talking, with a 0.5 threshold: too early.
- The page turned down 4 tries ("I didn't hear a pause in the middle") because it found
  no silence of 0.6 s or more. That is only a rule of the test, not of the Ear.
- On these recordings, answering at once only when Smart Turn is very sure (0.93 or
  more) and otherwise listening longer keeps the 4 complete sentences fast and gets 12 of
  the 15 pauses right. That is few recordings: confirm the threshold with more complete
  sentences.

## 9. What the recordings say (analysis, 2026-11-28)

`analyze_handson.py` (the same in both editions) compares each recording with the exact
sound that was played (delay, coherence and echo level) and transcribes with
faster-whisper every piece the page counted as speech. The echo math is in
`echo_math.py`, which the page now uses too. Angela's recordings were made on the Spanish
edition's pages, so they and the results are in the Spanish edition's
`Temp/voice_mode_phase0/results/handson_analysis.json`; this edition has no recordings
yet.

### Echo: the microphone did not hear her voice in any test

| Test | Echo cancellation | Coherence with her voice | Share of the sound that is her voice |
|---|---|---|---|
| Quiet room (reference) | on | 0.001 to 0.002 | 0.0 to 0.2 % |
| Control | **off** | **0.002** | 0.2 % |
| Path A | on | 0.003 | 1.1 % |
| Path B | on | 0.001 | 0.1 % |
| Path C | on | 0.002 | 0.2 % |
| Talking over her (2 tries) | on | 0.001 | 0.0 to 0.1 % |

- Even with echo cancellation off, the microphone's coherence with her voice was the same
  as silence. Either the speakers were almost silent, or the laptop's microphone (Intel
  Smart Sound Technology) or Windows already removes the speakers' sound on its own. That
  is why paths A, B and C gave 0: there was no echo to cancel, so they cannot be compared
  yet.
- The page said "valid" because it counted any sound. Now, in both editions, it says
  "valid" only when the coherence reaches 0.02 (ten times that of silence). Checked with
  these same recordings: the control now comes out "invalid".

**Second try, speakers loud (20:56 to 21:03, new verdicts).** Angela heard Tlamatini
clearly from the laptop's own speakers, yet all five controls came out "invalid": at most
−52 dB and coherence 0.001 to 0.003 (quiet room −71 dB; her own voice −23 dB). Paths A, B
and C again gave 0 false interruptions, and "talking over her" heard her "detente"
("good"). **So this laptop's microphone (Intel Smart Sound Technology) removes the
speakers' sound by itself, before the browser gets it.** Here every path works; the paths
can only be told apart with a microphone that does not cancel echo on its own.

**Third try, microphone audio enhancements off (21:11 to 21:15).** With the Windows
setting "Audio enhancements" off, the laptop stops cancelling, and the test finally
measures Chrome:

| Test | Chrome echo cancellation | Coherence with her voice | What the Ear heard |
|---|---|---|---|
| Control | off | **0.62** | 25.1 s of her voice ("valid") |
| Path A (audio element) | on | 0.001 | nothing: 0 false interruptions |
| Path B (Web Audio) | on | 0.001 | nothing: 0 false interruptions |
| Path C (WebRTC loopback) | on | 0.001 | nothing: 0 false interruptions |
| Talking over her (path C) | on | 0.003 | 3.5 s, none of it her voice ("good") |

- **Chrome's echo cancellation removes her voice completely on all three paths**, and
  still lets Angela's own voice through. So the path can be chosen for other reasons.
- Measured once, on this laptop, in Chrome 158, on the Spanish edition's pages (same
  code as this edition). Firefox and Safari were not tested.
- **Decision (Angela, 2026-11-28): path B, Web Audio.** It plays the phrases back to back
  without gaps, which phrase-by-phrase speech needs, and stops at once when Angela talks
  over her.

### Talking over her: every "false interruption" was Angela

The 9 pieces the page counted as "false interruptions by her own voice" were transcribed
as "Detente, por favor", "Stop, please" and "Tlamatini": it was Angela repeating the
phrase (once even before the NOW cue). Their coherence with Tlamatini's voice was 0.007
to 0.04. **None was her own voice.** Now the page counts a piece as her voice only if it
is coherent with what she was saying at that moment (0.1 or more) and reports the others
separately; with these recordings, both tries come out "good".

### Pauses: waiting longer does not help, because Smart Turn grows surer

Median probability of "finished" by how long the silence has lasted (with more silence
there are fewer pauses left to measure: from 17 down to 7):

| Silence | 0.25 s | 0.5 s | 0.75 s | 1.0 s | 1.25 s | 1.5 s |
|---|---|---|---|---|---|---|
| Pause in the middle | 0.84 | 0.91 | 0.92 | 0.92 | 0.93 | 0.97 |
| End of the sentence | 0.94 | 0.96 | 0.98 | 0.98 | 0.98 | 0.96 |

- The longer the silence, the surer it is that she finished, even in a pause; asking it
  again during the wait makes things worse.
- Today's rule (0.5 at 0.25 s) would have cut in on 14 of her 17 pauses.
- The best rule measured: answer at once only if Smart Turn gives 0.93 or more at 0.25 s;
  otherwise wait until the silence reaches 2 s, without asking it again. On her
  recordings it cuts in on 5 of 17 pauses, and 14 of the 23 finished sentences are
  answered at once (the other 9 wait the 2 s). With a 3 s wait: 4 of 17.
- What is left are pauses where Smart Turn was already very sure at 0.25 s, or pauses
  longer than 2 s. Sound alone cannot fix that. For Phase 1: also check the text before
  answering (a sentence ending in "que se llama" is not complete).

### Kokoro phrase by phrase (Bella and Dora)

Saying the first phrase (up to the first comma) while the rest is made
(`spike_kokoro_phrases.py`, run in this edition):

| | Whole first sentence | First phrase | Silences between phrases (3 sentences) |
|---|---|---|---|
| Bella, V3 | 3.08 s | **1.61 s** | 2.78 s |
| Dora, V3 | 2.74 s | **1.09 s** | 1.40 s |
| Bella, V1 | 5.06 s | 2.74 s | 6.42 s |
| Dora, V1 | 3.65 s | 1.43 s | 5.18 s |

- The first phrase arrives fast: with Bella, the section 5 budget is about 2.8 s on V3
  (2.3 s with Dora) instead of 4.3 s. But Kokoro on the CPU only just keeps up with
  speech, so it leaves silences between phrases: up to 1.9 s in one sentence on this
  computer, and up to 3.5 s on a modest one. It would sound choppy.
- The Spanish edition's run gave similar numbers (first phrase on V3: Dora 1.01 s, Bella
  1.51 s).
- For Bella and Dora to speak without gaps they need the graphics card (for example
  onnxruntime with CUDA 12 or DirectML: a download that must be measured first and needs
  Angela's approval). On modest computers, Supertonic has to be the fallback voice.
- The joined phrases can be heard in `Temp/voice_mode_phase0/phrases/`.

### Kokoro on the graphics card (CUDA 13, RTX 4070)

Angela chose to try CUDA. Downloaded once (about 742 MB: onnxruntime-gpu 1.32.0, cuDNN 9
for CUDA 13, and the fp16 graphics-card model), checked against PyPI's checksums, and
installed only in a separate `venv_gpu` in each edition (`setup_gpu.ps1`); the CUDA 13.4
already installed here provides the rest. The same sentences, after one warm-up pass:

| | Whole first sentence | First phrase | Silences between phrases | Speed |
|---|---|---|---|---|
| Bella, graphics card | **0.30 s** | 0.18 s | 0 s | 12× faster than speech |
| Dora, graphics card | **0.25 s** | 0.14 s | 0 s | 13× faster than speech |
| Bella, processor (V3) | 3.08 s | 1.61 s | 2.78 s | about as fast as speech |
| Dora, processor (V3) | 2.74 s | 1.09 s | 1.40 s | about as fast as speech |

- **On the graphics card Bella and Dora are about 10 times faster and never leave a gap.**
  They no longer need to speak phrase by phrase.
- The section 5 budget drops to about **1.5 s** (1.4 s with the first phrase), from 2.1 s
  with Supertonic.
- The Spanish edition measured the same (Dora 0.28 s, Bella 0.29 s).
- Loading the model takes about 3 s once, at start-up; the numbers above are after one
  warm-up pass (5.5 s), as a server would do when it starts.
- NVIDIA cards only. Computers without one keep Supertonic (section 3), which needs nothing
  extra.
- The graphics-card phrases can be heard in `Temp/voice_mode_phase0/phrases_gpu/`.
- Angela listened to them (2026-11-28): Bella and Dora sound the same as on the processor.

### What is left to finish Phase 0

1. Done: Angela chose path B (Web Audio). With the microphone's audio enhancements off the
   control was "valid", and A, B and C all gave 0 false interruptions.
2. Done: on the graphics card Bella and Dora speak without gaps (above); computers without
   an NVIDIA card keep Supertonic.

With this, Phase 0 is finished.
