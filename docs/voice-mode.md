# Voice Mode — talk with Tlamatini hands-free

> Latest released version: **[v2.5.1](changes/2026-12-31-v2.5.1.md)**.

> **The Ear on the graphics card (2026-12-05), in v1.102.0-beta.1.** With
> an NVIDIA card and her voice files, the Ear writes your words down on the card: 78 ms
> instead of 782 ms for a 3-second sentence, 172 ms instead of 891 ms for a 10-second one (the
> Whisperer model "base" on an RTX 4070). Her voice files grow to about 2.1 GB; a computer
> without the card or without the files listens on the processor exactly as before.
> [Change record](changes/2026-12-05-voice-mode-ear-on-the-graphics-card.md).

> **Days 4 and 5 (2026-12-04), in v1.102.0-beta.1.** Spoken commands,
> Multi-Turn and Ask Execs by voice, **Config → Voice Mode**, and her voice files downloaded
> the first time you ask. Visible suites in each edition: 32 of 32 (spoken commands and her
> voices) and 17 of 17 (her voice files).
> [Change record](changes/2026-12-04-voice-mode-days-4-5.md).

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

**Long requests (the sound gate, 2026-12-08).** Talk as long as you need, up to **three
minutes**. A quick question still ends after a short pause. Once you have talked for about
5 seconds, a pause to think no longer ends your turn: she waits until you have been quiet for
**3.5 seconds** (2.5 s with Quick, 5 s with Patient), the same sound gate as Whisperer's.
Words you say while she works are kept for up to three minutes too (they were dropped after 30 s).

| Key / words | What happens |
|---|---|
| **Esc** | Ends Voice Mode at once |
| **M** | Mutes / unmutes the microphone |
| **Space** | Skips the rest of what she is saying |
| *Talking over her* | She pauses; keep talking and she stops, or a short "mm-hm" lets her go on |
| *"Stop"* / *"Cancel"* | She stops talking, and a request still running is cancelled, like **Cancel** |
| *"Be quiet"* / *"Wait"* | She stops talking and listens; a running request goes on |
| *"Repeat that"* | She says her last answer again |
| **Ctrl+Alt+V** | Starts or ends Voice Mode |
| *"Goodbye, Tlamatini"* / *"Adiós, Tlamatini"* | Ends Voice Mode with a goodbye |

It also ends by itself after **five quiet minutes** or **one hour**.

## How Tlamatini knows you spoke

**Mic** and **Talk** mark the message as voice input. Mic keeps that mark when
you edit a transcript before sending it. Clearing or replacing the whole draft,
recalling a message from history, or typing a new message starts a text prompt.
Windows dictation (**Win+H**) arrives in the browser as ordinary text.

Tlamatini receives the source with each prompt, including corrections you send
while she works. Asking for a spoken reply is a separate choice. The source
stays out of the saved conversation, document searches and web searches.

Chat sends `voice_input` for the source and `voice_mode` for playback. `agent/input_origin.py` builds the note the model receives.

## Ask her to work her own page by voice (v2.4.1)

With Multi-Turn off, Tlamatini can work her own chat page while you talk to her. Say "Tick Multi-Turn", "Open Models in
the Config menu" or "Hide your canvas". She uses Tlamatini-Controller, waits for the page to confirm the change and then
tells you the result. The [Tlamatini-Controller guide](tlamatini-controller.md) lists what she can do there.

- Since v2.5.0 you can also ask about [Tlachihuani](tlachihuani-controller.md) the same way, for example "Connect my phone"
  or "Turn on HandGI".
- For work outside her page, such as files, commands or other agents, she offers to turn Multi-Turn on. Then say your
  request again.
- The model you chose must be able to use tools. If it cannot, she tells you to choose another one in **Config → Models**.
- The Ear knows the names on the page, so words such as "Multi-Turn", "canvas" and "ACPX" are heard better. A name can
  still be misheard; if she heard the wrong one, say it again.

## Spoken answers, sentence by sentence (v1.100.0)

With **Multi-Turn off**, a spoken question takes a short conversation lane: she starts
speaking as soon as her first sentence is written and keeps going sentence by sentence.
Her own neural voice (Bella in English, Dora in Spanish; Kokoro on the graphics card, or
Supertonic on the processor) speaks where it is installed. Otherwise the browser voice
reads each sentence, and the page switches to it by itself if her voice stops answering.
A source checkout takes her voice from the Phase 0 voice environment; an installed
Tlamatini uses the browser voice until her voice files are on the computer (see
[Her voice files](#her-voice-files-first-use)). With **Multi-Turn on**, the question runs
through the full chain and its tools, and she reads the whole answer when it is done, in
her own voice where it is installed.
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

## Spoken commands, Multi-Turn and Ask Execs by voice (Phase 3)

A sentence that is **only** a command is never sent to the chat. Words such as "please" or
"Tlamatini" around it change nothing, and a sentence that merely contains the word (*"Stop
the music in the next song"*) is an ordinary message. Both languages work in both editions.

| Say | What happens |
|---|---|
| *"Stop"*, *"Cancel"*, *"Never mind"* | She stops talking, and a request still running is cancelled, like **Cancel** |
| *"Be quiet"*, *"Wait"*, *"Hold on"* | She stops talking and listens; a running request goes on |
| *"Repeat that"*, *"Say that again"*, *"Pardon"* | She says her last answer again |

* **Multi-Turn by voice.** While a spoken Multi-Turn request runs, she keeps listening:
  *"Stop"* cancels it, and anything else you say steers her, as if you had typed it while
  she works (see [Steering](steering.md)). When she finishes, she reads the answer in her
  own voice.
* **Ask Execs by voice.** When a tool needs your approval she asks aloud, *"May I run …?
  Please say yes or no."* A short *"Yes"* or *"Go ahead"* runs it; *"No"* or *"Don't"*
  refuses it, and the Proceed/Deny dialog follows your answer. If she cannot tell after two
  tries, the dialog stays on the screen for the mouse.

## Voice Mode and the avatar take turns (v1.105.0)

Voice Mode and the avatar share the same speakers, and Voice Mode comes first:

- Click **Talk** while the avatar is speaking and the avatar stops at once, so you hear Voice
  Mode start.
- While Voice Mode is on, no other Tlamatini page speaks; the other pages may speak again when
  Voice Mode ends or its page closes.
- When you tick a toolbar checkbox, the avatar (with Voice Mode off) and Voice Mode say the
  same words about it, each in its own voice. Unticking a box says nothing in both.
- For **Compact mode** and **Self-modify**, the server's own "is ON" or "is OFF" line stays in
  the chat and is not read aloud.

How it works: `voice_runtime.js` gives the speakers an owner. `TLM_VOICE.claim('voice-mode')`
stops the avatar and tells her other pages through the `tlm-voice` BroadcastChannel, renewed
while Voice Mode runs; `release()` or closing the page frees them. `voice_mode.js` keeps one
source for the words of every checkbox, `boxText()`: Voice Mode speaks them and, with Voice
Mode off, `avatarSays()` hands the same words to `avatar.js` (`TlmAvatar.say()`). Compact mode
and Self-modify speak only after the server answers (`SERVER_BOXES`). Checks:
`agent/test_voice_mode_phase3.py` and the visible suites `voice_mode_same_words_visible.py`
and `voice_mode_avatar_yields_visible.py`.

## Config → Voice Mode

**Config → Voice Mode** saves three choices in this browser:

| Setting | Choices |
|---|---|
| When you stop talking | **Quick**, **Balanced** (recommended) or **Patient** (the presets below) |
| The language you speak | **English**, **Spanish**, or **Detect it** from your first words |
| Her voice | **Her own voice** (recommended): Kokoro on an NVIDIA graphics card, else the browser voice · **Her processor voice**: Supertonic, no graphics card needed, can be slow on a modest computer · **Orpheus**: through Ollama, English only, the speech model of Config → Models → Speech · **Browser voice**: the lightest, no voice model is loaded |

On a computer without an NVIDIA graphics card, *Her own voice* means the browser voice:
there Supertonic was slower than speech (gaps between sentences) and slowed the listening,
so it speaks only when you choose it (Angela's decision, 2026-12-04).

## Her voice files (first use)

An installed Tlamatini ships without her voice files (the release must stay under 2 GB) and
speaks with the browser voice until you ask for them. Smart Turn (8 MB) is inside the
installer.

| Files | Size | For |
|---|---|---|
| Her own voice | about 2.1 GB | an NVIDIA card of the Turing generation (GeForce 16 and 20) or newer, with a driver for CUDA 13 |
| Her processor voice | about 400 MB | any computer |

* **Asked once.** On a computer with such a card, the first **Talk** asks once whether to
  download her own voice; her processor voice is asked for only when you choose it in
  Config → Voice Mode and Save. **Download** starts it; **Not now** keeps the browser voice.
  **Her voice files** in Config → Voice Mode downloads either one any time, shows the
  progress, and can **Cancel**.
* **Checked.** Every file is pinned to its SHA-256; a file that does not match is deleted
  and the voice is not installed. A broken connection resumes where it stopped. The download
  needs about 3.5 times its size free on the disk. Windows' antivirus reads every new
  library for a moment; the install waits for it (at most 60 s) instead of failing.
* **Faster listening.** Her own voice also brings NVIDIA's cuBLAS 12 (553 MB of the
  download), so the Ear writes your words down on the graphics card: about 10 times faster
  for a short sentence (78 ms instead of 782 ms on an RTX 4070, model "base"). An earlier
  download of her voice (version 1) fetches only this file. Without an NVIDIA card or without
  her voice files the Ear listens on the processor, exactly as before: nothing has to be
  turned on or off.
* **Shared.** The files go to `%LOCALAPPDATA%\Tlamatini\voice_models` and
  `%LOCALAPPDATA%\Tlamatini\voice_packages`; both editions and every Tlamatini on the
  computer share them, so each voice downloads once.
* **Ready.** End Voice Mode and press **Talk** again to hear her new voice.
* The Tlamatini log follows every download in `[VOICE-PACK]` lines.
* A source checkout already speaks from its Phase 0 voice environment, so nothing is offered
  there.

DirectML (230 MB, any graphics card) was measured first and refused: Kokoro's layers do not
run on it.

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
   → faster-whisper (the Whisperer model of Config ▸ Models; on the graphics card with her
     voice files' cuBLAS 12 (TLAMATINI_EAR_DLL_DIRS), else the processor) → "final" words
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
| `agent/voice_packs.py` | Her voice files: pins, the NVIDIA check, the offer, download, check and install, and the Ear's cuBLAS 12 beside them (stdlib only) |
| `agent/voice_packs_views.py` | `/agent/voice_packs/` (status), `start/` and `cancel/` |
| `static/agent/js/voice_mode_config.js` | Config → Voice Mode and its **Her voice files** rows |
| `agent/management/commands/check_voice_mode.py` | Release gate: starts the listening and speaking workers and the socket |
| `agent/test_voice_mode_phase3.py` | Spoken commands, listening while she works, Ask Execs by voice, the chosen voice |
| `agent/test_voice_packs.py` | Her voice files: pins, the offer, download and install, the endpoints, the log |

**End of turn.** After a short pause the Ear writes down what was said and looks at the
last words. A sentence that ends like *"and"*, *"the"*, *"que"*, *"se llama"* waits for a
longer pause, so a breath in the middle of a sentence does not cut you off. On a slow
computer that written-down version can still be in progress when the longer pause ends:
the Ear then waits for it instead of writing the same words down a second time (on the V1
test machine a second decode added 3–4 s to every turn).

**The sound gate (2026-12-08).** After 5 s of speech (`GATE_AFTER_S`) the turn is a long
request: neither Smart Turn nor finished-looking words end it, and no words check runs on its
pauses. Only the preset's gate of silence ends it, and its words are written down once. A
turn lasts three minutes at most (`MAX_TURN_S`); then the words so far are written down. A
turn longer than one Whisper window (30 s) is written down with timestamps, so no word is lost
where Whisper cuts it. Angela's 34-second request had been sent after a 0.9 s pause because
its last words looked finished. The Ear, the page and the conversation lane keep up to 12,000
characters of one turn (`MAX_TURN_TEXT`, and `QUESTION_CHARS` in `voice_brain.py`); they were
cut at 4,000, and at 400 while she works.

| Preset | Words check after | Answers anyway after | A long request ends after |
|---|---|---|---|
| snappy | 0.6 s | 1.6 s | 2.5 s |
| **balanced** (default) | 0.9 s | 2.6 s | 3.5 s |
| patient | 1.4 s | 4.0 s | 5.0 s |

**Config → Voice Mode** saves the preset, the language (`auto`, `en`, `es`) and her voice
(`auto`, `processor`, `orpheus`, `browser`) in browser storage `tlm_voice_mode_v1`
(`{"preset": ..., "language": ..., "voice": ...}`); the server checks them again
(`voice_mode_settings.validate_settings`).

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
7. Listening downloads nothing: voice detection uses the Silero files faster-whisper already
   has, and recognition uses the same Whisper model as the Mic.
8. Her voice files download only when a person asks (**Download**), are checked against their
   pinned SHA-256 and installed whole or not at all, and only the speaking worker loads them:
   the web process never imports them. Their cuBLAS 12 is loaded only by the listening
   worker, by full path; a library that cannot be loaded is reported as an error, never as a
   Windows box the worker would wait on.
9. A long request ends only on its preset's sound gate, and a turn, like talk while she works
   (`HOLD_MAX_S`), may last `MAX_TURN_S` (three minutes). Never shorten either: a cut request
   is sent half-said, and words dropped while she works are lost.

## Limits

* With the browser voice you cannot interrupt her by talking: use **Space** or **Esc**.
* No live captions while you talk. With Multi-Turn on she starts reading only when the
  answer is complete.
* The **🎙 spoken** badge is not stored: after a reload the message looks like a typed one.

## Checks

* Unit tests (visible console): `python Tlamatini/manage.py test agent.test_voice_mode agent.test_voice_mode_barge agent.test_speech_model_offline agent.test_voice_mode_phase3 agent.test_voice_packs agent.test_input_origin agent.test_steering`
* Visible suite (headed Chrome, Shoter photos), checkpoints 1–4 and 9:
  `python .claude/skills/tlamatini-daily-chat-test/harness/voice_mode_visible.py` —
  28 of 28 passed on 29 November 2026.
* Talking over her (headed Chrome, Shoter photos):
  `python .claude/skills/tlamatini-daily-chat-test/harness/voice_mode_barge_visible.py` —
  16 of 16 passed on 2 December 2026; `voice_mode_soak_visible.py` runs the 10-minute echo
  soak and the 30 talk-overs.
* Spoken commands and her voices (headed Chrome, Shoter photos):
  `python .claude/skills/tlamatini-daily-chat-test/harness/voice_mode_phase3_visible.py` —
  32 of 32 passed in each edition on 4 December 2026.
* Her voice files (headed Chrome, Shoter photos):
  `python .claude/skills/tlamatini-daily-chat-test/harness/voice_packs_visible.py` copies
  her processor voice from a local copy into a test folder, so it downloads nothing; 17 of
  17 passed in each edition on 4 December 2026.
* The Ear on the graphics card (visible console, 5 December 2026): after the update
  downloaded cuBLAS 12 into her voice files (553 MB, version 1 to 2 in 37 s), the worker's own
  Recognizer took 78 ms (graphics card) against 782 ms (processor) for a 3.1-second sentence,
  and 172 ms against 891 ms for a 9.8-second one, with the same words both ways. A
  deliberately broken cuBLAS file was refused in 0.00 s with no Windows box, in both editions.
* Release gate: `python Tlamatini/manage.py check_voice_mode` starts the listening and
  speaking workers and the socket; `build.py` runs it inside the frozen app and refuses to
  package if it fails. From source it passed in each edition on 4 December 2026; no frozen
  build was made.
* Endurance (headed Chrome, Shoter photos): `voice_mode_soak_visible.py --minutes 30
  --interruptions 30` clears the chat history of the account it signs in with, plays 30
  minutes of her answers through the speakers, then talks over her 30 times. 4 December
  2026: English 9 of 9 (37 answers to 37 questions, no false pause, 15 of 15 short sounds
  and 15 of 15 interruptions); Spanish 9 of 9 on the second run (46 answers to 46
  questions, no false pause, 15 of 15 short sounds and 15 of 15 interruptions). In the
  first Spanish run one *"Ajá"* was written down as *"Ás"* and she stopped; *"as"* is now a
  Spanish short sound.
* A modest computer (V1): add `--profile V1`. The Ear is told it has 4 cores, 8 GB and no
  graphics card through `TLAMATINI_VOICE_PROFILE` (a JSON object such as
  `{"cores": 4, "ram_gb": 8, "gpu": false}`, for tests only; anything unreadable is ignored
  and the log says so), CUDA is hidden, and every process of the test is held to four
  logical processors. The Ear's log line then says `(INJECTED for a test)`. The run adds
  checks for the Ear's profile, the processors, smoothness (frame time p95 ≤ 50 ms) and one
  decode per turn (every decode is logged as `VOICE-EAR decode trial` or `final`), and
  reports when your words were written down and when her voice began, measured from the end
  of the recorded words. 35 of 35 passed on 29 November 2026, before the end-of-turn fix,
  and 37 of 37 with it, in both editions.
