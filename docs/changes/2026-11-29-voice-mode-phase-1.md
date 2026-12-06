# 2026-11-29 · Voice Mode phase 1 — Talk & Listen

> Latest released version: **[v1.102.0-beta.1](2026-12-05-v1.102.0-beta.1.md)**.

**What changes for the user:** a new **Talk** button between **Mic** and **Send** starts a
hands-free conversation. She greets you, listens until you finish your sentence, sends
your words as an ordinary chat message, reads her whole answer aloud and listens again.
Esc ends it, M mutes, Space skips, *"Goodbye, Tlamatini"* says goodbye.
Guide: [Voice Mode](../voice-mode.md).

## New files

* `Tlamatini/agent/voice_mode_settings.py` — frames, wire format, settings, word rules.
* `Tlamatini/agent/voice_mode_runtime.py` — the resident Ear worker launcher.
* `Tlamatini/agent/voice_mode_consumer.py` — `/ws/voice-mode/`.
* `Tlamatini/agent/agents/whisperer/voice_ear_worker.py` — Silero VAD, end of turn, faster-whisper.
* `Tlamatini/agent/static/agent/js/voice_mode.js`, `voice_mode_capture_worklet.js`,
  `static/agent/css/voice_mode.css`.
* `Tlamatini/agent/test_voice_mode.py`, `docs/voice-mode.md`.

## Changed files

* `agent_page.html` — the Talk button, the Voice Mode stage, the stylesheet (before
  `dialog_theme.css`) and the script (after `chat_dictation.js`).
* `agent_page_layout.js` — the stage counts in the composer height.
* `chat_dictation.js` — the Mic waits while Voice Mode is on.
* `avatar.js` — the avatar stays quiet while Voice Mode speaks for itself.
* `constants.py` — `VOICE_MODE_GREETING`, `VOICE_MODE_FAREWELL` (first person, by name).
* `routing.py` — the new socket. `settings.py` — its loggers; static suffix `-voice-mode-1`.
* `build.py` — the three modules are required in the frozen archive; `onnxruntime` is
  verified in the carried Python. `build_runtime_assets.py` — the static files, the
  settings copy at the install root and the Ear worker are mandatory.
* `test_build_scripts.py` — `voice_mode_settings` is a local helper, not a pip package.

No migration and no new dependency. Silero's model files already ship with faster-whisper;
the Whisper model is the one the Mic already uses (downloaded once, the first time either
is used).

## Evidence

Angela's own check (29 November): `test_voice_mode` and `npm run lint` pass in both
editions. Visible suite (headed Chrome, Shoter photos, source server on :8001):

* English 14:53–14:57 and Spanish 14:59–15:02: 28 of 28 each.
* Modest computer V1 (`--profile V1`: 4 cores, 8 GB, no graphics card, CUDA hidden, every
  process held to four logical processors), English 16:56–17:01 and Spanish 17:01–17:05:
  35 of 35 each. Frame time p95 4.3–12.4 ms; cold Ear 28–37 s, warm about 5 s; decodes
  3.2–4.0 s on the processor.

**Fixed after the V1 run.** On V1 the words check outlasted its window (0.9 s to 2.6 s), so
every turn decoded the same words twice — three times with a pause — and the words were
written down about 8 s after the speaker stopped. The Ear now waits for that check instead
(`Endpointer`, two new unit tests), logs each decode as `VOICE-EAR decode trial|final`, and
the V1 suite checks for a single decode and measures from the real end of the recorded
words. Angela's check of this fix and its visible V1 run are pending.

Findings left for later: the system Python lacks `cublas64_12.dll`, so recognition falls
back to the processor and the `ready` event still says `cuda`; she reads Markdown marks and
emoji aloud (the Phase 2 sanitizer).
