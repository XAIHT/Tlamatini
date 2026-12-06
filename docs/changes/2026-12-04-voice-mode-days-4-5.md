# Voice Mode, days 4 and 5 · 4 December 2026

Released in [v1.102.0-beta.1](2026-12-05-v1.102.0-beta.1.md): this work follows v1.101.0 ([release record](2026-12-03-v1.101.0.md))
and was committed on 4 December 2026 (English `005d0bab`, Spanish `cbdbe95`).

On 4 December Angela asked to cover at least two days of the Voice Mode plan, in both
editions: day 4 (spoken commands, Multi-Turn and Ask Execs by voice, Config → Voice Mode,
the Orpheus option, the decision for computers without a graphics card) and day 5 (her
voice files on first use, the frozen release gate, both inclusion sweeps, a 30-minute
endurance run, the documentation). How to use it: [Voice Mode](../voice-mode.md).

## Decisions

* **A computer without an NVIDIA graphics card speaks with the browser voice.** On the
  modest-computer profile Supertonic was slower than speech (gaps between sentences) and
  slowed the listening, so her processor voice speaks only when it is chosen.
* **Her voice files are asked for, then downloaded.** Installed Tlamatini ships without them
  (the release must stay under 2 GB). The first Talk on a computer with a fitting NVIDIA
  card asks once; her processor voice is asked for only when it is chosen. Smart Turn
  (8 MB) goes inside the installer.
* **CUDA, not DirectML.** DirectML (230 MB, any DirectX 12 card) was measured first:
  Kokoro's ConvTranspose layers do not run on it, so her own voice uses NVIDIA's CUDA 13
  libraries (about 1.5 GB).

## What changed

* `agent/voice_mode_settings.py`: whole-utterance commands (*stop*, *hush*, *repeat*) and
  short yes/no answers, in both languages; the voice choice (`auto`, `processor`,
  `orpheus`, `browser`) and the engine each one asks for; a stricter "no words" test for
  short turns decoded with silence around them.
* `agent/voice_mode_consumer.py`: marks a command so it never reaches the chat; reads a
  spoken yes or no; lets her own voice say a text the page has (a Multi-Turn answer, a
  repeat, her question); keeps listening while a spoken request runs; passes the chosen
  voice to the speaking worker; offers her voice files when her voice could not start.
* `agent/voice_mode_runtime.py`: starts the speaking worker with the chosen engine and the
  downloaded voice files first on its path, and restarts it when they change; only a
  source checkout's Phase 0 environment counts as already having her voice.
* `agents/whisperer/voice_ear_worker.py`: a watch while she works (a stop, or words to steer
  her, never take the turn), an answer turn where one short word counts, and short turns
  decoded with silence around them.
* `agents/talker/voice_mouth_worker.py`: the engine Config → Voice Mode asks for; Orpheus
  through Ollama (decoded with SNAC, English only); the downloaded voice files first on its
  own path.
* `agent/voice_packs.py` and `agent/voice_packs_views.py` (new), `agent/urls.py`: her voice
  files. Pins (PyPI's SHA-256 for the wheels, the Phase 0 copies for Kokoro's model files,
  Hugging Face's for Supertonic's), the NVIDIA check (a driver for CUDA 13, a Turing card or
  newer), the free-space check, download with resume, atomic install and cancel;
  `GET /agent/voice_packs/`, `POST /agent/voice_packs/start/` and `cancel/`.
* Page: `voice_mode_config.js` (new: Config → Voice Mode and its voice files rows);
  `voice_mode.js` (commands, repeat, listening while she works, Ask Execs by voice, the
  first-Talk offer and its progress); `agent_page_dialogs.js` (the Proceed/Deny dialog tells
  Voice Mode when it opens and closes, and takes a spoken answer); `voice_mode.css`;
  `agent_page.html` (the menu item and the dialog).
* `tlamatini/settings.py`: the `agent.voice_packs` logger and the static version.
* `agent/management/commands/check_voice_mode.py` (new): the release gate. `build.py` names
  the new modules (required modules and hidden imports), bundles Smart Turn (SHA-256
  checked) and runs the gate inside the frozen app; `build_runtime_assets.py` and
  `copy_source_assets.py` carry the new files.
* `scripts/voice_mode_phase0/spike_kokoro_phrases.py`: `--dml`, the DirectML measurement.
* Tests: `agent/test_voice_mode_phase3.py` and `agent/test_voice_packs.py` (new);
  `test_voice_mode.py`, `test_voice_mode_barge.py` and `test_voice_brain.py` updated.
  Visible suites `voice_mode_phase3_visible.py` and `voice_packs_visible.py` (new).

No migration. No new dependency in `requirements.txt`: her voice files are downloaded on
first use.

## Evidence

All on 4 December 2026, in visible consoles and headed Chrome with Shoter photos:

* Unit tests: 234 OK in each edition (`agent.test_voice_mode`, `test_voice_brain`,
  `test_voice_speakable`, `test_voice_mode_barge`, `test_voice_mode_phase3`,
  `test_voice_packs`, `test_dialog_dismissal_policy`); ruff and ESLint clean (13:21, after
  the *"as"* fix; 233 OK at 12:03, before it).
* Spoken commands and her voices (`voice_mode_phase3_visible.py`): 32 of 32 in Spanish
  (11:03) and in English (11:14).
* Her voice files (`voice_packs_visible.py`): 17 of 17 in English (11:59) and in Spanish
  (12:01). The processor voice was copied from this computer into a test folder: nothing
  was downloaded.
* One real test download of her own voice into a test folder, with Angela's permission
  (11:07–11:10): 1,501 MB in all, with the files Phase 0 already had taken from this
  computer. It installed, and her voice then ran on the graphics card from the downloaded
  files alone (11:11).
* Release gate from source (`python Tlamatini/manage.py check_voice_mode`): passed in each
  edition.
* Both inclusion sweeps (self-update and self-modify): clean in each edition.
* Endurance (`voice_mode_soak_visible.py --minutes 30 --interruptions 30`): English 9 of 9
  (12:07–12:40): 30 minutes, 37 answers to 37 questions, no false pause, then 15 of 15 short
  sounds and 15 of 15 interruptions (median pause 270 ms). Spanish, first run 8 of 9
  (12:41–13:16): 30 minutes, 48 answers to 48 questions, no false pause, 15 of 15
  interruptions (median 274 ms), but 14 of 15 short sounds: one *"Ajá"* was written down as
  *"Ás"*, which was not on the list of short sounds, so she stopped instead of going on.
  Spanish, second run 9 of 9 (15:51–16:25), with the fix and the chat history cleared: 30
  minutes, 46 answers to 46 questions, no false pause, then 15 of 15 short sounds (three of
  them *"Ajá"*) and 15 of 15 interruptions (median pause 278 ms). Two Spanish attempts in
  between did not finish: the 13:21 one ended when the Internet went down, and the 15:33 one
  was stopped because the local Ollama was not running. The app's log had no errors in any
  of the three full runs.

Seen along the way:

* The `[VOICE-PACK]` lines never reached `tlamatini.log`: `agent.voice_packs` had no logger
  entry, and the root level is WARNING. Fixed, with a test.
* A Python named by `TLAMATINI_VOICE_PYTHON` counted as the developer's voice environment,
  so her voice files were never offered there. Now only the Phase 0 environment counts.
* The first-Talk offer and its ready line always said "her own voice", even for her
  processor voice. Each voice now has its own title and lines.
* In the first Spanish endurance run a quick *"Ajá"* over her answer was written down as
  *"Ás"*, and she stopped. *"as"* is now one of the Spanish short sounds, with a test.
* The endurance test kept the chat history of the run before it. The model read that run's
  cut-off stories and answered in two short sentences, so her voice filled less than half
  the time (the 13:21 attempt). The test now clears the chat history before it starts.

## Not covered

* No frozen build was made; the gate ran from source.
* Orpheus was not heard in a visible run; its choice and its engine are covered by unit
  tests.
* The noise and headset tests, and the live talk-over test at the speakers, need a person
  at the computer (day 6).
