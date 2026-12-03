# Voice Mode — talk with Tlamatini hands-free

> Latest released version: **[v1.101.0](changes/2026-12-03-v1.101.0.md)**.

> **Phase 1 (Talk & Listen), 2026-11-29.** The visible suite (checkpoints 1–4 and 9 of the
> design) passed 28 of 28 in both editions, and 35 of 35 on an injected modest computer
> (V1). The end-of-turn fix that the V1 run showed passed its visible rerun, 37 of 37 in both editions.

## Using it

1. Click **Talk** — the pearl button between **Mic** and **Send** — or press **Ctrl+Alt+V**.
   Allow the microphone when the browser asks.
2. She greets you. When the stage says **Listening…**, just talk, and pause when you are done.
3. Your words are sent as an ordinary chat message: they are saved in the history and use
   the toolbar choices you already have (Multi-Turn, ACPX, Ask Execs, Step-by-Step...).
   While the page is open, your bubble shows a small **🎙 spoken** badge.
4. She reads her answer aloud, sentence by sentence with Multi-Turn off (see below). Code and
   tables stay on the screen and are not read. Then she listens again.

| Key / words | What happens |
|---|---|
| **Esc** | Ends Voice Mode at once |
| **M** | Mutes / unmutes the microphone |
| **Space** | Skips the rest of what she is saying |
| *Talking over her* | She pauses; keep talking and she stops, or a short "mm-hm" lets her go on |
| **Ctrl+Alt+V** | Starts or ends Voice Mode |
| *"Goodbye, Tlamatini"* / *"Adiós, Tlamatini"* | Ends Voice Mode with a goodbye |

It also ends by itself after **five quiet minutes** or **one hour**.

## Spoken answers, sentence by sentence (v1.100.0)

With **Multi-Turn off**, a spoken question takes a short conversation lane: she starts
speaking as soon as her first sentence is written and keeps going sentence by sentence.
Her own neural voice (Bella in English, Dora in Spanish; Kokoro on the graphics card, or
Supertonic on the processor) speaks where it is installed. Otherwise the browser voice
reads each sentence, and the page switches to it by itself if her voice stops answering.
A source checkout takes her voice from the Phase 0 voice environment; installed builds use
the browser voice until the voice files are packaged. With **Multi-Turn on**, the question
runs through the full chain and its tools, and she reads the whole answer when it is done.
Visible suite, 2026-12-01: 36 of 36 in each edition; her voice began about 3.6 s after a
question ended.

## Talking over her (v1.101.0)

While she answers in her own voice, the microphone stays open (the browser's echo canceller
removes her voice) and the Ear keeps listening:

* Start talking and she pauses within about a quarter of a second.
* Keep talking and she stops and listens. The chat keeps only what you heard of her answer,
  followed by *[interrupted by the user]*; the model never reads that mark.
* A short "okay", "mm-hm" or "yeah" lets her go on where she paused. Her own echo and stray
  sounds are ignored.

With the browser voice the turns do not overlap, and **Space** still skips. Smart Turn v3.2
can end your turn early when it is sure you have finished, and her lips follow her real
voice. The speech model loads from this computer, so the first words no longer wait for an
internet lookup (on a broken IPv6 path they had waited 170 s). Visible suites, 2026-12-02:
talking over her passed 16 of 16 in each edition (she paused about 230 ms after the first
word); 15 short sounds and 15 interruptions passed in each edition, and a 10-minute echo
soak had no false pauses.

## Where it works

* On the page opened **on the Tlamatini computer** (`http://localhost:...`) or over
  **HTTPS**. Browsers refuse the microphone to plain `http://` pages from another computer.
* It uses the microphone of **the device showing the page**. The **Mic** button is
  different: it records the microphone of the Tlamatini computer.
* One live session per Tlamatini. Starting Voice Mode in a second tab moves it there,
  and the first tab says so.

## How it works (maintainers)

```text
browser: voice_mode.js + voice_mode_capture_worklet.js (AudioWorklet, 16 kHz mono)
   │  20 ms frames, 16-byte "TV" header (magic · version · kind · seq · media ms · turn id)
   ▼
/ws/voice-mode/  →  agent/voice_mode_consumer.py (one live session per web process)
   │
   ▼
agent/voice_mode_runtime.py  →  resident carried-Python worker, loopback + one-time token
   │
   ▼
agents/whisperer/voice_ear_worker.py
   Silero VAD (faster-whisper's own ONNX files) → Endpointer (pause → words check → cap)
   → faster-whisper (the Whisperer model of Config ▸ Models; graphics card when it works,
     else the processor) → "final" words
   │
   ▼
browser → the ordinary chat form → the normal answer → TLM_VOICE.speak → listen again
```

| File | Role |
|---|---|
| `agent/voice_mode_settings.py` | Frames, wire format, settings, word rules (stdlib only; also copied to the install root) |
| `agent/voice_mode_runtime.py` | Starts/stops the Ear worker, routes its events to the owning session |
| `agent/voice_mode_consumer.py` | The WebSocket: hello, listen, pause, end, audio frames |
| `agents/whisperer/voice_ear_worker.py` | Voice detection, end of turn, recognition |
| `static/agent/js/voice_mode.js` | Button, stage, turns, sending, speaking |
| `static/agent/js/voice_mode_capture_worklet.js` | Microphone → 16 kHz 16-bit frames |
| `static/agent/css/voice_mode.css` | Button and stage look |
| `agent/test_voice_mode.py` | Settings, frames, end of turn, socket, runtime, carriage |
| `agent/test_voice_mode_barge.py` | Talking over her, short sounds, echo, truncation, Smart Turn, pace |
| `agent/test_speech_model_offline.py` | The speech model loaded from disk first |

**End of turn.** After a short pause the Ear writes down what was said and looks at the
last words. A sentence that ends like *"and"*, *"the"*, *"que"*, *"se llama"* waits for a
longer pause, so a breath in the middle of a sentence does not cut you off. On a slow
computer that written-down version can still be in progress when the longer pause ends:
the Ear then waits for it instead of writing the same words down a second time (on the V1
test machine a second decode added 3–4 s to every turn).

| Preset | Words check after | Answers anyway after |
|---|---|---|
| snappy | 0.6 s | 1.6 s |
| **balanced** (default) | 0.9 s | 2.6 s |
| patient | 1.4 s | 4.0 s |

The preset and the language (`auto`, `en`, `es`) are read from browser storage
`tlm_voice_mode_v1` (`{"preset": ..., "language": ...}`); there is no settings screen yet.

**Close codes:** 4401 not signed in · 4403 another site · 4409 another tab took Voice Mode
· 4413 frame too large · 4429 too many frames.

## Contracts — do not weaken

1. The web process never imports a speech library. The Ear has no window and no shell;
   its output goes to the main Tlamatini log as `[VoiceEar]`.
2. Audio stays in memory and is never written to disk. The log records lengths and
   timings, never your words (the chat history stores them, as for typed messages).
3. With the browser voice, frames go to the server only on your turn; while she speaks
   the microphone stays open but its frames are thrown away (half-duplex). While she
   speaks in her own voice, frames also reach the Ear so you can talk over her; the
   browser's echo canceller removes her voice, and the Ear drops what is left of her echo.
4. Your words are sent **only** through the ordinary chat form. There is no second
   send path.
5. Whisper's inventions from silence (*"Thank you for watching"*) are dropped; a real
   *"Gracias"* is kept.
6. Small computers: the Ear uses at most four threads, leaves one core free, and runs
   below normal priority there.
7. No new download: voice detection uses the Silero files faster-whisper already has, and
   recognition uses the same Whisper model as the Mic.

## Phase 1 limits

* With the browser voice you cannot interrupt her by talking: use **Space** or **Esc**.
* No settings screen; no live captions while you talk; she starts reading only when the
  answer is complete.
* The **🎙 spoken** badge is not stored: after a reload the message looks like a typed one.

## Checks

* Unit tests (visible console): `python Tlamatini/manage.py test agent.test_voice_mode agent.test_voice_mode_barge agent.test_speech_model_offline`
* Visible suite (headed Chrome, Shoter photos), checkpoints 1–4 and 9:
  `python .claude/skills/tlamatini-daily-chat-test/harness/voice_mode_visible.py` —
  28 of 28 passed on 29 November 2026.
* Talking over her (headed Chrome, Shoter photos):
  `python .claude/skills/tlamatini-daily-chat-test/harness/voice_mode_barge_visible.py` —
  16 of 16 passed on 2 December 2026; `voice_mode_soak_visible.py` runs the 10-minute echo
  soak and the 30 talk-overs.
* A modest computer (V1): add `--profile V1`. The Ear is told it has 4 cores, 8 GB and no
  graphics card through `TLAMATINI_VOICE_PROFILE` (a JSON object such as
  `{"cores": 4, "ram_gb": 8, "gpu": false}`, for tests only; anything unreadable is ignored
  and the log says so), CUDA is hidden, and every process of the test is held to four
  logical processors. The Ear's log line then says `(INJECTED for a test)`. The run adds
  checks for the Ear's profile, the processors, smoothness (frame time p95 ≤ 50 ms) and one
  decode per turn (every decode is logged as `VOICE-EAR decode trial` or `final`), and
  reports when your words were written down and when her voice began, measured from the end
  of the recorded words. 35 of 35 passed on 29 November 2026, before the end-of-turn fix;
  the run with the fix is **pending**.
