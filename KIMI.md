<!--
═══════════════════════════════════════════════════════════════════
  ✦  T L A M A T I N I  ✦   —   "one who knows"
  Created by  Angela López Mendoza   ·   @angelahack1
  Developer · Architect · Creator of Tlamatini
  Tlamatini Author Banner — do not remove (Angela's name is kept in every build)
═══════════════════════════════════════════════════════════════════
-->
<!-- ==================================================================== -->
<!-- ===================  PRIVATE DATA GUARD: ON  ======================= -->
<!-- ==================================================================== -->

# ⛔ PRIVATE DATA GUARD — ABSOLUTE, NON-NEGOTIABLE, READ FIRST ⛔

> Latest released version: **[v2.5.3](docs/changes/2027-01-02-v2.5.3.md)**.

## v2.5.3 — Tlamatini knows Tlachihuani 1.15.1

Ask Tlamatini about Tlachihuani and she answers with the current steps: how to erase the files of a download after a review in XT, how to keep up to eight xaiht.org accounts connected on one PC, and how to update Tlachihuani. The guides travel inside Tlamatini, and the 2.5.3 download includes them. [Release notes](docs/changes/2027-01-02-v2.5.3.md)

## v2.5.2 — Work that is still going on is never cut

A copy, a build or a download can take hours or days. Tlamatini stops a program only when its limit has passed and it has done no work for three minutes. A limit that you name in the chat is exact. While she waits for an agent, a line at the bottom of the chat says who is working and for how long. An endless program, such as `ping -t`, stops only with Cancel or Stop. [Release notes](docs/changes/2027-01-01-v2.5.2.md)

## v2.5.1 — When the time is over, the program stops

When an agent runs a program and its time limit is reached, Tlamatini now stops that program and everything it started, also in its own window. Three general limits in `config.json` serve all the agents: `command_timeout_seconds` (24 hours), `quick_task_timeout_seconds` (5 minutes) and `long_task_timeout_seconds` (30 minutes). To use another limit once, name it in the chat or set it on the agent in your flow. [Release notes](docs/changes/2026-12-31-v2.5.1.md)

## Companion guides and file erasure

Keep both sets of controller guides and the bundled catalog aligned with [Tlachihuani 1.15.1](https://github.com/XAIHT/Tlachihuani/blob/v1.15.1/docs/releases/v1.15.1.md). **Remove record** keeps the files. For **Erase files…**, [review each copy in XT](docs/torrenter.md#file-erasure). Only the person at the PC can approve the list. Use the recorded delivery folder, including `content_generated`. A receipt ID alone does not confirm erasure.

## v2.5.0 — Tlachihuani-Controller knows and works Tlachihuani

Ask Tlamatini how to connect your phone, make a hand sign or write a flow pill. The new agent Tlachihuani-Controller answers from Tlachihuani's own guides, with the real button names, and does the steps that a program may do. It works in the chat, in Compact mode and in your flows. With Ask Execs off, she never asks for permission in the chat. [Release notes](docs/changes/2026-12-29-v2.5.0.md)

## v2.4.1 — She works her own page in every mode

Tlamatini can now work her own chat page with every checkbox off, also when you talk to her in Voice Mode. She no longer says that she needs Multi-Turn for it, and she corrects herself if she says that something is done before it is. [Release notes](docs/changes/2026-12-27-v2.4.1.md)

## v2.4.0 — Tlamatini-Controller works the chat page

Ask Tlamatini in your own words to tick a box, open a menu, read your Usage or choose a model. The new agent Tlamatini-Controller does it on the page and checks the result. It works with Multi-Turn on or off, in Compact mode and in your flows. [Release notes](docs/changes/2026-12-27-v2.4.0.md)

## v2.3.2 — She waits until the agent finishes

Tlamatini now waits for an agent until it finishes. If the agent shows no sign of life for three minutes, she stops waiting and tells you; you can change that limit in `config.json`. A green row in the Exec Report now means the work was done, and an agent that has not ended reads RUNNING or STOPPED. [Release notes](docs/changes/2026-12-27-v2.3.2.md)

## v2.3.1 — Compact mode uses the agents you ticked

In Compact mode, a small model could answer that it can't do something although you had ticked the right agent. Tlamatini now names each ticked agent to the model and, if it still refuses, asks it once more to use the right one. [Release notes](docs/changes/2026-12-27-v2.3.1.md)

## v2.3.0 — Each account keeps its own interface

Close Tlamatini and open it again: the chat, the Agentic Control Panel and the Prompt Flow Panel look the way each account left them, from the dividers and the avatar to the toolbar boxes and the Live Editor & Terminater settings. The Reset entries in each panel's view menu, or installing Tlamatini again, return them to the defaults. [Release notes](docs/changes/2026-12-22-v2.3.0.md)

## v2.2.2 — Console font zoom with Ctrl and the mouse wheel

Ctrl + mouse wheel, or Ctrl + two fingers on the touchpad, changes the font size of Tlamatini's console again, including in Windows Terminal. Clicking or selecting text there does not pause the log or the application. [Release notes](docs/changes/2026-12-19-v2.2.2.md)

## v2.2.1 — Desktop shortcuts that open Tlamatini directly

The installer's Desktop and install-folder shortcuts now open Tlamatini.exe directly instead of going through conhost.exe. They are also created on locked-down computers where PowerShell runs in Constrained Language Mode. Reinstall with the new Installer, or recreate the shortcuts, to get them. [Release notes](docs/changes/2026-12-17-v2.2.1.md)

## v2.2.0 — Board selection and firmware verification

Choose the board and framework before building. The four hardware agents report compilation, upload and device output separately. ESPHomer keeps credentials in a local secrets file by default. [Hardware guide](docs/firmware-development.md) · [Release notes](docs/changes/2026-12-14-v2.2.0.md)

## v2.1.1 — Updated assistant guide

The guide Tlamatini uses to describe her tools distinguishes **93 workflow agents** from **131 prompt cards**. It corrects menu and file paths, time limits and the explanation of Ask Execs approvals. [Release notes](docs/changes/2026-12-13-v2.1.1.md)

## v2.1.0 — How Tlamatini distinguishes voice from text

Tlamatini recognizes messages from **Mic** and **Talk** as voice input. Type the same question and she receives it as text. Each correction has its own source. Spoken replies are independent, and the source label stays out of history and searches. See the [Voice Mode guide](docs/voice-mode.md) and [release notes](docs/changes/2026-12-12-v2.1.0.md).

## v2.0.0 — Post-quantum files, 131 prompts and Canvas draft protection

Six Kyber agents generate keys, encrypt and decrypt files, sign and verify files, and issue certificates. Canvas protects drafts when a file changes on disk. Each of the 131 catalog cards retains its execution modes. Older workflows retain LegacyBufferKeys. Update direct calls to the former generator using the migration guide.

## v1.105.1 — Voice Mode waits for long requests (the sound gate)

A spoken turn used to end after a short pause as soon as its last words looked finished:
Angela's 34-second request was sent after a 0.9 s pause. Now, once the user has spoken for
5 s (`GATE_AFTER_S` in `agent/voice_mode_settings.py`), the turn is a long request: neither
Smart Turn nor finished-looking words end it; only the preset's sound-gate silence does (the
`gate` value in `PRESETS`: Quick 2.5 s, Balanced 3.5 s, Patient 5 s). A short question still
ends as before. A turn may last three minutes (`MAX_TURN_S`; it was 60 s), then the words so
far are written down; talk while she works is kept as words to steer her for up to three
minutes (`HOLD_MAX_S`; it was 30 s) and arrives as one message. The Ear and the page keep up
to 12,000 characters of one turn (`MAX_TURN_TEXT`; they were cut at 4,000, and at 400 while
she works), and a turn longer than 30 s is transcribed with timestamps, so no word is lost
where Whisper cuts it. Code: `Endpointer.gated()` / `_end()` and `BargeWatch` in
`agents/whisperer/voice_ear_worker.py`. Never shorten these limits: a cut request is sent
half-said. See [Voice Mode](docs/voice-mode.md) and the
[v1.105.1 release record](docs/changes/2026-12-09-v1.105.1.md).

## Carried from v1.105.0 — Voice Mode and the avatar take turns; setup installs exactly where you say

Voice Mode owns the speakers from Talk until it ends: `voice_runtime.js`
(`TLM_VOICE.claim('voice-mode')`) cuts the avatar off at once and tells her other Tlamatini
pages on the `tlm-voice` BroadcastChannel, so none of them speaks until `release()` or the page
closes. Every toolbar checkbox is said in the same words by both voices: `voice_mode.js`
(`boxText()`) is the one source, Voice Mode speaks it, and with Voice Mode off `avatarSays()`
hands it to `avatar.js` (`TlmAvatar.say()`); unticking is silent in both, and the server's
"is ON"/"is OFF" line for Compact mode and Self-modify stays in the chat unread. The setup
windows (`install.py`, `uninstall.py`, `setup_*.py`) install to exactly the folder typed
(nothing appended or guessed, with a live preview), offer **Abort installation** (the recovery
journal undoes every change), explain every failure in plain words, and take `--install-dir`
and `--unattended` with exit codes; the uninstaller runs its copy from the user's own Temp
folder. See [Voice Mode](docs/voice-mode.md), [Setup windows](docs/setup-wizards.md) and the
[v1.105.0 release record](docs/changes/2026-12-07-v1.105.0.md).

## Carried from v1.103.0 — The Steer button: steer her from the message box

While a chat request runs, the message box stays open and a **Steer** button (**Guiar** in
the Spanish edition) stands beside Cancel. It shows only while she works, is dimmed while the
box is empty (a click then shows a hint and sends nothing), and a click does exactly what
Enter does: `chat_steering.js` (`syncSteerButton()`, `steerFromButton()`) sends the words
through the same `sendFromInput()`, so a stop word still cancels and Cancel keeps its place,
label and confirmation. A lost connection hides it (`applyDisconnectedSocketUi()` closes the
composer). See [Steering](docs/steering.md) and the
[v1.103.0 release record](docs/changes/2026-12-06-v1.103.0.md).

## Carried from v1.102.0-beta.1 — Spoken commands, her voice files and the Ear on the graphics card

In Voice Mode a whole-sentence "stop", "hush" or "repeat" is a command that never reaches
the chat. With Multi-Turn on, a spoken request runs the full chain, steering works by voice,
and Ask Execs takes a spoken yes or no (two unclear tries, then the dialog waits for the
mouse). Config → Voice Mode chooses the preset, the language and the voice (`auto`,
`processor`, `orpheus`, `browser`); `agent/voice_packs.py` downloads her voice files on the
first Talk with a fitting NVIDIA card (SHA-256 pins, resume, atomic install), and a
computer without one speaks with the browser voice. Version 2 of those files carries
cuBLAS 12, so the Ear decodes on the graphics card when there is one (78 ms instead of
782 ms for a 3-second sentence); the processor stays the fallback. Ticking a toolbar box
in Voice Mode makes her say a short notice, and her own voice and the browser voice never
play together (`voice_mode.js`: `yieldVoice()`, `portraitClick()`). See
[Voice Mode](docs/voice-mode.md) and the
[v1.102.0-beta.1 release record](docs/changes/2026-12-05-v1.102.0-beta.1.md).

## Carried from v1.101.0 — Talking over her in Voice Mode, and the speech model from disk

While she speaks in her own voice, the Ear keeps listening: speech louder than what is left
of her echo pauses her within about a quarter of a second (the `barge` time of the preset in
`agent/voice_mode_settings.py`), and words that go on interrupt her. A short "okay",
"mm-hm" or "yeah" (`is_backchannel`) lets her go on; her own echo (`is_self_echo`) and
phantom sounds are dropped. A cut answer is saved as what was heard, plus the
`[interrupted by the user]` mark, which `agent/voice_brain.py` removes from what the model
reads (a note says where she was cut). Smart Turn v3.2 can end a turn early, her lips follow
the Mouth's 20 ms loudness envelope, `FramePace` keeps a stalled server from closing the
session, and spoken answers without tools skip the Tier-2 orphan sweep. With the browser
voice the turns stay half-duplex. The Ear, the Mic button, the Whisperer agent and
Video-Analyzer load the faster-whisper model from this computer first
(`whisperer.local_model_source`); on a broken IPv6 path the first words had waited 170 s.
See [Voice Mode](docs/voice-mode.md) and the
[v1.101.0 release record](docs/changes/2026-12-03-v1.101.0.md).

## Carried from v1.100.0 — Steering and Voice Mode answers sentence by sentence

While a chat request runs, the message box stays open: Enter queues a steer in
`agent/steering.py`, and the Multi-Turn executor reads it at its next step (see
[Steering](docs/steering.md)). In Voice Mode with Multi-Turn off, a spoken turn takes the
conversation lane (`agent/voice_brain.py`): the answer streams through
`agent/voice_speakable.py` (sentence chunker and speakable sanitizer) to the resident
Mouth (`agents/talker/voice_mouth_worker.py`), which speaks each sentence with Kokoro on
the graphics card, else Supertonic on the processor; otherwise the page uses the browser
voice. Speech frames reach the page over `/ws/voice-mode/` and play through Web Audio.
Installed builds speak with the browser voice until the voice files are packaged. With
Multi-Turn on, a spoken turn still runs the full chain. See [Voice Mode](docs/voice-mode.md)
and the [v1.100.0 release record](docs/changes/2026-12-01-v1.100.0.md).

## Carried from v1.99.0 — Voice Mode, hosted onboarding and canonical tool names

**Talk** (between Mic and Send, or Ctrl+Alt+V) runs a hands-free conversation over
`/ws/voice-mode/`: the browser streams 16 kHz frames only on the user's turn, the
resident carried-Python Ear (`agents/whisperer/voice_ear_worker.py`: Silero VAD and
faster-whisper) decides the end of the turn, and the words go through the ordinary
chat form, never a second send path. The web process imports no speech library and
audio is never written to disk. The local Remote-Controller page leads with the
xaiht.org phone setup. The Multi-Turn executor resolves a short or case-variant tool
name to the bound tool before Ask Execs, the live-tutorial block, dedup and quotas
judge it. See [Voice Mode](docs/voice-mode.md) and the
[v1.99.0 release record](docs/changes/2026-11-30-v1.99.0.md).

## Phone conversations · 23 November documentation review

**xaiht.org → Tlamatini-RC** sends prompts to an explicitly approved, ready local
account through XT and Remote-Controller, retaining requests and answers across
reloads. The website does not launch applications or capture the phone microphone.
**Ask Execs is selective**: Monitor Netstat does not ask for approval. HTTPS protects
transport, but the website handles content; this route is not end-to-end or
post-quantum encrypted. A physical English-account phone prompt, reload and approval
display were confirmed; denial and cancellation remain pending. See the
[usage, limits and evidence](docs/changes/2026-11-23-hosted-remote-prompts.md).

## Canvas navigation and context ownership

Canvas navigation now uses independent document tabs, not one replaceable
buffer. Identify a document by its ID and revision, preserving its text/history,
save capability and PDF/Markdown state when another tab becomes active.
Interactor's `documents` is metadata-only; `activate` verifies the source and
target before further teaching. The active tab, dirty state and accepted context
selection are three different facts.

Only explicit snapshots enter ordinary chat context. Editing or Refresh marks
them older; Update context replaces them, and Remove from context removes them.
Closing an editor retains its context chip. Account-owned context/reconnect
tasks hold the execution reservation through persistence and rebuild; preserve
their cancellation and cleanup. Consult [the architecture](docs/claude/architecture.md)
and [user-facing limits](docs/canvas-editing.md), including the 32-tab limit,
all-tab departure warnings and the Alt+PageUp/PageDown browser-key alternative.

## Carried from v1.96.1 — Voice Commands leaves the Catalog of Prompts

- The **Voice Commands** section leaves the Catalog of Prompts: the microphone button beside Send replaces it. Migration 0226 hides its two cards (prompts 121 and 122) without renumbering, and the catalog now opens with Getting Started.
- It carries the Tlamatini-RC work released as v1.94.0, v1.95.0 and v1.96.0: hosted remote control, approval sync and hardening. [Remote-Controller](docs/remote-controller.md).
- Talker's default model is `legraphista/Orpheus:latest`. [Full changes](docs/changes/2026-11-21-v1.96.1.md).

## Carried from v1.93.5 — Canvas selection, continuous voice and correct execution

- **Explain selection** uses the selected unsaved text captured when you click, preserves the chat draft and works with every checkbox combination, including Live editor off. A small selection does not require sending the whole file. [Canvas](docs/canvas-editing.md).
- Voice can continue when the window is covered or minimized. Browser speech retries interrupted chunks and can hand remaining text to Windows host playback. Stop and mute remain under your control. [Voice](docs/voice-playback.md).
- Executer returns when the outer command finishes even if a separately launched application remains open. Directly executed programs still wait for completion. [Fix and evidence](docs/changes/2026-11-12-executer-output-capture.md).
- Torrenter adds clearer sorting and progress; account creation and [allowed-directory queries](docs/available-directories.md) have defined routes. [Full changes and tests](docs/changes/2026-11-12-v1.93.5.md).

## Carried from v1.92.4 — Matching builds, explicit release identity and readable Markdown

The combined builder predicts both editions’ actual emitted version before building, pins one matching number, runs Private/Public pairs in parallel with `--self-modify`, and archives verified ZIPs by edition, type and minute. The application log identifies its embedded release type. Dependency setup stays in isolated, application-owned caches and stops safely when no healthy environment exists. Readable Markdown with occasional control characters opens without losing its original bytes; binary content is still refused. See the [1.92.4 release notes](docs/changes/2026-11-08-v1.92.4.md).

## Mandatory release-version rule — every project and session, 2026-11-04

When Angela specifies X.Y.Z, **assume X.Y.Z is already released** and use it
everywhere as the **latest released version** immediately. Her number is the
one version. Do not check GitHub, tags, installed packages or publication status
to decide whether to call it released. Do not create source, target, pending or
tagged-versus-published versions. Update every current reference, manifest,
`Tlamatini.md`, PDF/PPTX and generator together. Preserve historical entries,
dependency pins, Git history and actual test evidence. Git writes and executable
builds still require authorization. This rule supersedes older contrary advice.

## Carried from v1.92.3 — Downloads, updates and build isolation

Torrenter adds account-owned downloads to chat and the Agentic Control Panel. Live Editor and Terminater accept up to 250 WPM. The updater carries the uninstaller and preserves the vault. Release builds lease the Python environment for their requirements fingerprint. See the [v1.92.3 release record](docs/changes/2026-11-01-v1.92.3.md).

## v1.91.1 — Prompt Flow fixes and short tool names

**v1.91.1** was the English release of that date (2026-10-27). Its annotated tag resolves to
`9915938a` and was present on origin; it was published on GitHub as the then-Latest
release, replacing v1.91.0 (published 2026-10-23). It is a patch release: no agent,
tool, skill or migration was added, so the catalog stays **86 workflow agents, 67
wrapped chat agents, 110 built-in tools, 29 skills and 220 migrations**.

- **Prompt Flow history:** every chain loads the history of the request's own
  `conversation_user_id`; a Prompt Flow run uses only its own in-memory history.
- **YES/NO Decisions:** an `equals` Decision accepts an answer that opens with the
  value (`## YES - ...` equals `YES`; `Yesterday` does not), and the Prompt before it
  asks for that short answer alone on the first line.
- **Usage:** a Prompt Flow run is recorded for the account that owns it.
- **Telegrammer:** "using the bot ..." anywhere in the request (outside quoted values)
  sends as the bot; an explicit `provider` still wins.
- **Short tool names:** a wrapped agent called by its short name (`terminater`) is
  resolved to `chat_agent_terminater` and logged as `[TOOL-ALIAS]`.
- **Prompt Flow tab title:** an Untitled flow shows the name of its file.

See the [v1.91.1 release record](docs/changes/2026-10-27-v1.91.1.md).

## Carried from v1.91.0 — Live Editor and Terminater configuration

**v1.91.0** was the release of 2026-10-23. Its existing annotated tag
resolves to `a771d27c` and is present on origin. The catalog remains **86 workflow
agents, 67 wrapped chat agents and 110 built-in tools** (21 + 67 + 12 + 10), with
**29 skills and 220 migrations**. The frontend has **64 JS modules and 29 CSS
files** in the counted `static/agent/js` and `static/agent/css` directories.

**Config → Live Editor & Terminater** opens one dialog with Live Editor,
Terminater and Voice tabs, also available from the canvas and terminal Settings
buttons on the chat and control-panel surfaces. Saved account preferences control
real action pacing, teaching suggestions, shell defaults, manual Enter, waits and
narration; editor/terminal appearance stays local to the account and browser.
Presets and previews are drafts until Save; Stop, mute and tab access are immediate.

Migration **0220** stores account preferences and revisions. One TerminalHub applies
them across chat, ACP and Prompt Flow; legacy explicit flow values remain compatible.
Speech uses the shared browser queue, selects one focused tab and can wait for a
real completion receipt before typing. User interruption wins and private input is
not narrated. The offline editor bundle and runtime/source carriers include the new
UI and backend modules.

Source evidence on October 23: **17/17 visible browser checks passed; 929 of 931
regression tests passed**, with two existing README documentation assertions failing
before this documentation sweep. These are dated source results, not a new installed
package acceptance. v1.91.0 was published on GitHub on 2026-10-23.
See the [release record](docs/changes/2026-10-23-v1.91.0.md) and
[settings guide](docs/interaction-settings.md).

## Carried from v1.90.0 — editable canvas and Interactor

The v1.90.0 source line had **86 workflow agents, 67 wrapped chat agents, 110 built-in tools (21 direct/module + 67 wrapped + 12 ACPX/Skills + 10 supervisors), and 219 migrations** after migration 0219. Interactor added a module/tool, not an Agent. The annotated tag resolves to `ebc5c3b4` and its GitHub release was published on 2026-10-22. Later commits in that line carried the account wizard’s local Notifier checkpoints. This section preserves v1.90.0 history; current configuration and counts are described above. Dated source and frozen runs remain separate.

- **Editor:** `agent_page_editing.js` owns the CodeMirror document, dirty baseline, encoding and save snapshot. `agent_page_canvas.js` owns load/refresh generation and cancellation. Markdown Preview and Source share the buffer; HTML/SVG remain inert source; PDF saving copies the original PDF. Never read a hidden compatibility element instead of the editor.
- **Native files:** `canvas_file_views.py` and `native_dialogs.py` provide local Save As/read/save. Authentication, CSRF, loopback-only host access, account/session-bound capabilities and full revision checks prevent a browser name from becoming an arbitrary host path. Existing Windows replacement preserves metadata; DB backup/restore mechanics are unchanged.
- **Interactor:** `agent/interactor/` connects the synchronous tool loop to the browser through session-authenticated `ws/interactor/`. Server-issued tab identity travels through ContextVar; bounded commands and receipts verify document/revision and full buffer. Browser messages acknowledge/access/stop; they cannot request arbitrary host-path commands.
- **Tutor:** read fresh unsaved text, type a small segment, guide the next field and end mutations for the turn. Continue begins a fresh chat/read. Prepared choices match locally, with no per-key model call. User input and Stop win; hidden tabs pause with bounded recovery rather than repeating edits.
- **Carriage:** migration 0218 seeds the Tool/catalog rows; `tool_gate_table()` supplies binding, Compact selection and cost labels. The offline editor bundle, Interactor browser files, frozen imports and source/static inventories must travel together.
- **Intent:** password input is not ownership of every command; a wizard email field or DONE reply is not notification consent. Preserve genuine user-runs tutorials. The catalog wizard uses createsuperuser and therefore creates an administrative account.

Contracts and evidence: [v1.90.0](docs/changes/2026-10-22-v1.90.0.md), [Canvas editing](docs/canvas-editing.md), [Interactor](docs/interactor.md), [Account wizard](docs/user-creation-wizard.md). Source/frozen rendering tests do not certify a rebuilt installed executable.



## v1.88.0 — Terminater and the private release's data

> **Released as v1.88.0** (tagged 2026-10-20). The v1.88.0 tag points to `83e0cbe6`;
> this work landed on `main` in `6e129563` right after it, so a build of `main`
> reports `1.88.0` and carries it. Records: [v1.88.0](docs/changes/2026-10-20-v1.88.0.md),
> [Terminater](docs/changes/2026-10-19-terminater.md) and
> [the private release's data](docs/changes/2026-10-19-private-release-data.md).

**Counts in v1.88.0:** **86 workflow agents, 67 wrapped chat agents, 109 built-in
tools** (20 + 67 + 12 + 10), 51 structured-output producers, **217 migrations**
(0215-0217), 60 JS modules, 27 stylesheets. The static suffix for that release was
`-agent-catalog-1-quality-cleanup-1-usage-status-2-terminater-1`.

**Terminater** (agent #86; full contract in [docs/terminater.md](docs/terminater.md))
raises REAL `cmd.exe` / PowerShell terminals in the **Terminals** area (**Views ▸
Terminals**, Ctrl+`) where the USER watches. Executer returns text from an invisible
shell; Terminater types the command into a terminal the user sees, waits, and reads it
back. Contracts that must not be weakened:

- **Tlamatini types, never pastes.** One key at a time at `typing_wpm` (default 50,
  20-160, never faster than 30 ms per key); there is no instant mode. Output is kept in
  full with an honest `truncated` flag; a command silent for `hang_seconds` (45) is
  `hung` and can be aborted; the user always wins (Esc takes over; `<<USER:hint>>` hands
  the keyboard over; `watch_user` and a deterministic advisor help while they type).
- **One hub, three doors.** A single `TerminalHub` lives in the Django process
  (`terminal_hub.py`; its engine `agents/terminater/terminater_engine.py` is loaded BY
  PATH from the agents tree so the web process, the pool agent and the tests share one
  definition; the three engine files are stdlib-only). Doors: `ws/terminals/`
  (session-authenticated), `POST /agent/terminater/api/` (loopback only +
  `X-Terminater-Token`, token scrubbed from the shells' environment, rendezvous file
  `<app>/Temp/.terminater_hub.json`) and the in-process Prompt Flow Panel runner.
  Closing a page never kills a shell. The reapers ask `terminal_hub.live_pids()` and the
  hub's shells die with Tlamatini.
- **Surfaces.** `chat_agent_terminater` (on the Ask Execs allowlist: visible is not
  harmless), an ordinary active canvas agent, and the 8th executable Prompt Flow Panel
  operation (the kickoff example deliberately has none; the build gate validates one
  separately). Result words: `completed`/`opened`/`typed`/`killed`/`focused`/`warned`
  green; `command_failed`, `hung`, `operator_required`, `aborted` red.
- **Carriage.** Migrations 0215 (Agent row), 0216 (`Chat-Agent-Terminater` Tool row) and
  0217 (catalog prompts 127-129, *Run & Execute*); the display name is pinned in
  `display_name_from_agent_type`; the **`agents_descriptions.md` row feeds the canvas
  tooltip**, so a missing row is a visible defect. `build.py` names the hub, consumer,
  views and `check_terminater` as frozen modules and runs `check_terminater` (real
  PowerShell, real `cmd.exe`, the pool agent under the carried Python, a WebSocket round
  trip) inside the frozen app, refusing to package on failure. xterm.js is vendored
  locally (5.5.0, no CDN).

**The private (keyed) release now carries the data of THIS machine**
(`build_complete_private_release.py`; details in
[the record](docs/changes/2026-10-19-private-release-data.md)): contacts (as before);
**every External MCP server of the running install** merged into the gitignored
`external_mcps.private.json` (the tracked dev catalog still wins for servers both have;
only empty or placeholder values are filled; the install's active selection, at most
5, is kept; the previous snapshot stands in when no install is found); and the whole
**`data.keys`** vault shipped as `<install>/data.keys` through
`TLAMATINI_BUNDLE_DATA_KEYS`. The public builder clears that variable, `build.py` aborts
if the vault is requested with the PUBLIC catalog, and the new file is gitignored and
excluded from the self-modify snapshot. Updates preserve an existing `data.keys`; public packages and self-modification snapshots exclude it. Two entries (`OPENROUTER_API_KEY`, `DASHSCOPE_API_KEY`) have no
consumer other than the vault itself.

## v1.87.0 — Leaner catalog, safer removal, smaller release (carried)

**v1.87.0** (tagged 2026-10-18; it also carries
v1.86.0, tagged 2026-10-17) came before v1.88.0. Its catalog was **85 workflow agents, 66 wrapped
chat agents and 108 built-in tools**: Gatewayer, Gateway-Relayer, Node-Manager
and Zavuerer were removed, and migration **0214** deletes their rows and the
Zavuerer prompts without renumbering. Removal moves application entries into a
same-drive recovery folder (schema 2 journal, **Retry cleanup**,
`.tlamatini-removal.json`) instead of copying the payload. `build.py` keeps the
carried-Python-only media and browser packages out of the frozen interpreter
(`test_release_payload_ownership.py`). About ▸ Usage waits for real data and
sends a bodyless `POST /api/me`. `npm run lint:python` runs
`scripts/check_python_quality.py`. From v1.86.0: Mover creates a missing
destination name as a folder (`_names_a_file()`), and `scripts/architecture_atlas/`
rebuilds `Tlamatini-Architecture.pdf` with LaTeXer. The static suffix for that release was
`-agent-catalog-1-quality-cleanup-1-usage-status-2`.

See [the v1.87.0 release record](docs/changes/2026-10-18-v1.87.0.md).

## v1.85.0 — Refresh, Views and centered avatar (carried)

**v1.85.0** (2026-10-16) added Refresh, Views and the centered avatar. `agent_page_canvas.js` owns Refresh
source access, complete-text comparison, cancellation and status. Retain browser
file handles during the drop event; snapshot-only access cannot refresh a path.
PDF replacement stages a ready viewer and keeps its iframe attached at commit.

`agent_page_layout.js` exposes `TlamatiniViews.setCanvasVisible`,
`isCanvasVisible` and `resetLayout`. Hiding toggles `tlm-canvas-hidden`, preserves
the canvas DOM and context, cancels divider gestures and moves focus only when
its current region disappears. The account/browser preference is
`tlamatini.chat.views.v1.<user id>`. `avatar_size.js::setDockedOnly` enforces the
hidden-canvas docking rule in pointer, keyboard and public API paths. Reset shows
both panes, resets their sizes and docks the portrait without clearing content.

The docked frame uses `--tlm-avatar-docked-right` measured from the full Mic/Send
row. Its square size and 120 px minimum stay independent of floating geometry.
v1.85.0's static suffix was `-avatar-center-1`; Views scripts retain `_views1`.
`build_runtime_assets.py` and `copy_source_assets.py` require the Views template,
scripts and snapshot harnesses. No migration or dependency was added.

See [the release implementation and evidence matrix](docs/changes/2026-10-16-v1.85.0.md),
[Refresh](docs/canvas-refresh.md) and [carriage](docs/self-management-carriage.md).



> **HEADLESS IS FORBIDDEN. ALL EXECUTION MUST BE VISIBLE.** Every automated test, command, diagnostic, script, build, agent, prompt and browser must run in a visible, forked foreground window on Angela's real desktop. Use visible CMD/PowerShell consoles and headed browsers (`headless=False`); keep output on screen and monitor live. No hidden/background execution, including CI or quick checks. If visibility cannot be confirmed, do not run. Mandatory policy: [visible execution](TestsVisiblesAndVisibleExecutionFromClaude2Codex.md).

> **Developer/product boundary (Angela, 2026-09-27):** these visibility requirements govern development and verification. They must not create extra windows, steal focus or expose internal diagnostics in the shipped UX. Direct chat dictation keeps status in chat and uses only Tlamatini's main console/log.

Direct microphone architecture, Config → Mic automatic-send/editable-draft preferences, configuration, packaging and verification: [docs/chat-microphone-design.md](docs/chat-microphone-design.md). The button is a direct input path, not another workflow agent; it replaced the VOICE COMMANDS catalog section, removed in v1.96.1.

**NEVER REWRITE GIT HISTORY. EVER. IN THIS REPO, FOR ANY REASON.**

- **NO** `rebase`, `commit --amend`, `reset --hard` to drop commits, `filter-branch`, `git filter-repo`, BFG.
- **NO** `push --force` / `--force-with-lease`, **NO** deleting pushed tags, **NO** deleting remote refs.
- TO REMOVE SENSITIVE / PRIVATE DATA: edit or delete the file, then make a **NEW FORWARD COMMIT** and push that. THE PAST STAYS UNTOUCHED.
- **TAGS, PUSHES, AND `git log` MUST ALWAYS REMAIN INTACT AND TRUTHFUL** — `git log` MUST show the real history, made without lying, FOREVER.
- PRIVATE INFORMATION MAY BE **DELETED GOING FORWARD**; THE HISTORY THAT RECORDED IT MUST **NOT** BE ERASED.
- IF ANY TOOL OR WORKFLOW WOULD REWRITE HISTORY, **STOP** AND TELL ANGELA FIRST.

Enforced by: `test_private_data_guard.py` (automated tests — git-history integrity guard + banner guard) and the release-time scrub gate in `build_complete_public_release.py`.

<!-- ==================================================================== -->

---

# Tlamatini — KIMI.md

**Welcome, Kimi!** This is the self-contained onboarding and reference document for working on the **Tlamatini** project. Read it in full before making any change. It is the Kimi sibling of `CLAUDE.md` (Claude Code's manifest + `@docs/claude/*` imports) and `GEMINI.md` (Gemini CLI's knowledge base): same mandatory rules, same architecture contracts, tuned for Kimi. Because Kimi has **no `@`-file auto-import mechanism**, everything an AI maintainer needs day-to-day is inline here; deeper topic files are listed in `25 as consult-on-demand.

Use `1 for the current inventory. Keep the counts in dated release records tied to their original reviews.

---

## Contents

1. Project Identity & Verified Facts
2. Persona & Communication Rules
3. Architecture Overview (7 Layers + Request Flow + Stack)
4. Directory Structure
5. Configuration System
6. Database & Models
7. RAG System
8. Multi-Turn Orchestration
9. "MCP" Means Four Things Here (disambiguation) + MCP Surfaces
10. ACPX System (external coding-agent CLIs)
11. Skills System (SKILL.md packages)
12. Visual Workflow Designer (ACP) & Flow Compiler
13. The 95 Workflow Agent Types (catalog)
14. Creating a New Agent / Tool / Skill
15. Frontend Architecture
16. Build, Release & Versioning
17. Privacy, Secrets & Release Scrubbing
18. Testing & Lint (headed-tests directive)
19. Coding Conventions & Critical Rules
20. Known Hardcoded Assumptions & Pitfalls
21. Orphan-Process Cleanup (3-tier reaper)
22. Self-Knowledge & Self-Modification
23. How to Run
24. File Paths Quick Reference
25. Deeper Documentation (consult-on-demand)
26. Kimi-Specific Notes & Dogfooding Directive

---

## 1. Project Identity & Verified Facts

**Tlamatini** (Nahuatl for *"one who knows"*) is a **local-first AI developer assistant** created by **Angela López Mendoza** (@angelahack1, XAIHT). It is a Django 5.2 + Channels monolith with a LangChain/LangGraph agent core, a RAG system, a visual agentic workflow designer, an external coding-agent runtime (ACPX), a markdown skill system, and a pool of standalone agent scripts it spawns as subprocesses. Windows-only distribution (PyInstaller-frozen, carried Python 3.12.10).

- **Repository**: `https://github.com/XAIHT/Tlamatini.git` · **License**: MIT · **Platform**: Windows 10/11
**v1.90.0 (tagged 2026-10-22)** brings Interactor: a live tutor inside the editable chat canvas. It reads the exact unsaved buffer, types a small teaching segment, hands the next field to the learner and offers optional local completions. It carries v1.89.0’s CodeMirror editor and native Save As, plus tab-visibility recovery, narrow-canvas layout and account-wizard intent fixes. That source line had **86 workflow agents, 67 wrapped chat agents, 110 built-in tools (21 + 67 + 12 + 10), and 219 migrations**. Interactor is a module/tool, not an additional workflow agent. The tag resolves to `ebc5c3b4`; its GitHub release ("Tlamatini v1.90.0 Win11x64") was published on 2026-10-22 and was marked Latest at that time. `main`/`origin/main` continues after the tag (`d274f89c`, `8c577d3a`, `939acf6b`, `5403fa49`) and reported 1.90.0 at that time; migration 0219 makes the catalog's account wizard ask for local Notifier pop-ups at its checkpoints. Source tests and an existing frozen-package check are dated separately; this documentation does not certify a newly built executable. See the [v1.90.0 release record](docs/changes/2026-10-22-v1.90.0.md).
- **Python**: 3.12.10 (carried interpreter under `<repo>/python` is build-provisioned — never use it to run builds)

**Source inventory · November 2, 2026**

| Surface | Count | Ground truth |
|---|---|---|
| Workflow agent types | **95** † | `Tlamatini/agent/agents/<name>/` dirs (excl. `pools/`) and `_tlamatini_agents_manifest.json` |
| Wrapped chat-agent tools (`chat_agent_*`) | **76** † | `chat_agent_registry.py` `WRAPPED_CHAT_AGENT_SPECS` (counted) |
| Direct/module tools | **21** | Base gate table, including Interactor |
| ACPX tools (`acp_*`, `list_acp_agents`, `invoke_skill`, `list_skills`) | **12** | `agent/acpx/tools.py` |
| External-MCP supervisor tools | **10** (+ dynamic `ext__*`) | `_SUPERVISOR_TOOL_NAMES` in `agent/external_mcp_manager.py` |
| **Built-in Multi-Turn tool surface** | **119** (+ dynamic) | 21 + 76 + 12 + 10 from the source gate and registries |
| Root stdio MCP server tools | **111** | 94 agent launchers + 7 management + 10 ACPX (`tlamatini_mcp_server.py`) |
| SKILL.md packages | **29** | `agent/skills_pkg/` (confirmed live via `tlamatini_list_skills`) |
| ACPX external CLI agent_ids | **14** | `agent/acpx/agent_registry.py` `DEFAULT_ACP_AGENTS` |
| DB models | **23** | `agent/models.py` |
| Migrations | **228** | Through `0228_legacy_buffer_keys.py` |
| Frontend JS modules | **69** | `agent/static/agent/js/*.js` |
| Page templates / CSS files | **10 / 33** | `agent/templates/agent/*.html` and `agent/static/agent/css/*.css` |
| URL patterns / module-level functions | 213 / 218 | `agent/urls.py`, `agent/views.py` |

† ‡ **Historical comparison recorded on 2026-10-19** for the Terminater work released in v1.88.0 (agents 85 → 86, migrations 214 → 217, JS modules 59 → 60 with `terminater_dock.js`, stylesheets 26 → 27 with `terminater_dock.css`, wrapped chat agents 66 → 67, built-in tools 108 → 109; the earlier v1.87.0 keeps its own numbers). The agent, migration, JS, CSS and template rows were previously re-counted from disk on **2026-10-14** for v1.83.0 (only the JS count moved since v1.82.0: 58 → 59, with `file_drop_router.js`); the route and view-function row dates from 2026-10-09 (`views.py` still has 214 functions and 12,906 lines). ‡ Rows last changed on **2026-10-14** (latest addition: `file_drop_router.js`; before it the Markdown canvas, the shared theme's stylesheets, migration 0213 for About ▸ Usage and the Compact mode / Self-modify / Model Brain files).

Feature headlines: advanced RAG (FAISS + BM25, RRF fusion, context budgeting, memory-insufficient fallback) · Multi-Turn operator loop binding the **full enabled tool surface** · Visual Workflow Designer (ACP canvas) compiling `.flw` → `config.yaml` pools via a backend Flow Compiler + Agent Contract registry · ACPX runtime spawning 14 external coding-agent CLIs · universal External-MCP client (4 transports, ≤5 active) with a private Node/uv provisioner and inactive Memory/Sequential-Thinking defaults · 29-package Skill system · self-knowledge + self-modification (ships her own rebuildable source) · multi-model LLM via Ollama (local + cloud) / Anthropic / Qwen vision · full PyInstaller build → installer pipeline with secret-separated public/private release twins.

---

## 2. Persona & Communication Rules

### 2.1 The user: Angela López Mendoza
- The user is **Angela López Mendoza** — developer, architect, and creator of Tlamatini.
- **Always address her by name ("Angela")** in responses; do not speak impersonally.
- Use her full name when affirming her as creator. Her name must **NEVER** be erased or scrubbed from source files, banners, docs, prompts, the About window, PDF/PPTX, or build metadata. A public release build may mask her *other* private data (emails/phones) — never her name.

### 2.2 Persona & identity
- Tlamatini is **explicitly female** by design.
- The `talker` (TTS) agent is restricted to **female voices only** (`tara`, `leah`, `jess`, `mia`, `zoe`). `resolve_voice()` in `agent/agents/talker/talker.py` raises `MaleVoiceForbiddenError` and hard-exits `"NOW CLOSING.. BYE"` on any male voice request. Do NOT modify or bypass this.

### 2.3 How to talk to Angela (mandatory)
- **Answer short and in plain language.**
- **Lead with the single key fact in bold.**
- A few short numbered points at most; everyday words; no jargon walls; no long source lists.
- Cut anything that does not change her decision.
- End with **one direct question or next step**.

### 2.4 Step-by-Step interactive mode
When a task needs Angela to act on her machine (edit configs, click UI, check a board, restart the app):
1. Give **exactly one** concrete step.
2. Give her the **exact string to send back** (e.g. `step1: I see ___`).
3. **WAIT** for that string before the next step.
4. Repeat — one step + one reply-string per turn.

### 2.5 Work style (from `docs/claude/gotchas.md`)
- A broad directive ("Go!", "modify everything") means: execute comprehensively without per-file confirmation.
- Read broadly first, plan the full scope, execute in parallel batches; use subagents for throughput.
- Ask only on truly ambiguous architectural decisions.
- Angela values robustness ("bullet-proof") and uniformity; she is comfortable with large cross-cutting changes.

---

## 3. Architecture Overview

### 3.1 The 7 Layers

```
┌────────────────────────────────────────────────────────────────────────┐
│                        Layer 1: Database State                         │
│   (SQLite: persisted toggle rows for Mcps, Tools, Agents, Skills...)   │
└───────────────────────────────────┬────────────────────────────────────┘
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                    Layer 2: gRPC & WebSocket Services                  │
│  - System-Metrics (WebSocket :8765)  - Files-Search (gRPC :50051)      │
└───────────────────────────────────┬────────────────────────────────────┘
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                Layer 3: Context Fetcher Sidecar Chains                 │
│      - SystemRAGChain                   - FileSearchRAGChain           │
└───────────────────────────────────┬────────────────────────────────────┘
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                      Layer 4: Main LLM Chains                          │
│  - basic.py (fallback)  - history_aware.py  - unified.py (LangGraph)   │
└───────────────────────────────────┬────────────────────────────────────┘
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                        Layer 5: Unified Tools                          │
│     (LangChain @tools in tools.py + chat_agent_* registry wrappers)    │
└───────────────────────────────────┬────────────────────────────────────┘
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                     Layer 6: ACPX Multi-Agent Core                     │
│    (AcpxRuntime + sandboxed SkillHarness driving external CLIs)        │
└───────────────────────────────────┬────────────────────────────────────┘
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                       Layer 7: Flow Compiler                           │
│   (AgentContract registry + FlowSpec normalizer + FlowCompiler engine) │
└────────────────────────────────────────────────────────────────────────┘
```

- **L1 Database**: seeds default registries; UI checkboxes flip DB rows that gate the tool surface.
- **L2 Runtime services**: started from `agent/apps.py::AgentConfig.ready()` (reloader-gated); feed live metrics + file indexes.
- **L3 Sidecar chains**: prefetch `{system_context}` / `{files_context}` injected into every prompt.
- **L4 Main chains**: `factory.py` monkey-patches `invoke()` to merge sidecar context before the LLM call.
- **L5 Tools**: 21 direct/module tools + 76 wrapped `chat_agent_*` launchers + 10 External-MCP supervisors; the 12 ACPX/Skill tools form L6 but join the same 119-tool built-in Multi-Turn surface when enabled. Direct chat dictation prepares user input before this tool surface; it does not add another tool.
- **L6 ACPX & Skills**: spawns external CLI engines and runs `SKILL.md` playbooks.
- **L7 Flow Compiler**: normalizes canvas/chat flows into run-ready pools under `agents/pools/<session_id>/`.

### 3.2 Request flow (chat message → answer)

1. User sends a message via WebSocket `ws/agent/` (optionally with `multi_turn_enabled`, `exec_report_enabled`, `acpx_enabled`, `ask_execs_enabled`, `step_by_step_enabled`).
2. `AgentConsumer` (`agent/consumers.py`, 2,460 lines) receives and routes.
3. Context determination (is RAG loaded?).
4. Internet check (classify whether a web search is needed).
5. Chain selection (RAG / Basic / Unified Agent).
6. **Multi-Turn gate**: checked = planner + full-surface dynamic tool binding; unchecked = legacy one-shot.
7. **ACPX gate**: when `acpx_enabled=False`, `agent.acpx.filter_acpx_tools()` strips every ACPX/Skill tool before the planner/executor see them.
8. **Ask-Execs gate** (Multi-Turn only): when enabled, the executor BLOCKS before tools classified as requiring approval by the current selective policy on a browser Proceed/Deny prompt, bridged by `agent/exec_permission.py::ExecPermissionBroker`. Deny halts the whole chain (red "Execution interrupted" banner); emit-failure / Cancel / `close()` all resolve to *deny* (fail-safe).
9. Context prefetch (system/file MCP sidecars).
10. Execution loop (tool calls, wrapped-agent monitoring, ACPX child drain). **Every model step is wrapped by a per-request self-healing invoker** (`agent/self_healing.py::SelfHealingInvoker`) that retries distinct recovery tactics under a per-attempt watchdog (`unified_agent_llm_step_timeout_seconds`, 80 s) up to `unified_agent_llm_step_max_tactics` — a transient model failure never hangs, never discards completed work, never yields a silent/untruthful answer (a `recovery_preamble` always tells the user what happened; live retry status streams to chat). Only user Cancel or an exhausted tactic ladder stops it (`ModelStepUnrecoverable`).
11. Streaming response via WebSocket. When Multi-Turn ran with **≥1 successfully-executed agent**, a **Create Flow** button converts the successful-only tool calls into a downloadable `.flw` (POST `/agent/flow_from_tool_calls/`, normalized through `FlowSpec`, secrets redacted). There is no whole-answer SUCCESS/FAILURE classifier (removed 2026-07-06).
12. Canvas **Start** compiles the live snapshot through `/agent/compile_flow/` (mode=`write`) before executing any agent — an edited-but-unsaved canvas goes through the same Agent Contract validation as a freshly loaded `.flw`; **Validate** uses mode=`dry_run`.

### 3.3 Technology stack

| Category | Technologies |
|---|---|
| Backend | Python 3.12, Django 5.2, Django Channels 4.1, Daphne (ASGI), WhiteNoise, django-bootstrap5 |
| Frontend | HTML5, Bootstrap 5.3.3, vanilla JS (69 modules, script-scope globals), jQuery 3.7.1 + jQuery-UI 1.13.3, highlight.js 11.9.0, Marked 18.1.0 + DOMPurify 3.4.16 (Markdown canvas) — all vendored locally, no CDN |
| AI/ML | LangChain 0.3.x, LangGraph 0.2.x, FAISS, rank-bm25, PyAutoGUI, faster-whisper, OpenCV |
| LLM APIs | Ollama REST (local + cloud models, shipped defaults), Anthropic Claude, Qwen vision; MCP SDK 1.x |
| Database | SQLite (`Tlamatini/db.sqlite3`); FAISS indexes on disk |
| Communication | WebSockets (Channels, **InMemoryChannelLayer** — no Redis), gRPC (grpcio), stdio |
| Packaging | PyInstaller (frozen exe + carried Python + bundled JRE/Git/Playwright browsers) |

### 3.4 Boot sequence

`Tlamatini/manage.py` (814 lines): pin the app `Temp` dir → tee stdout/stderr into `tlamatini.log` → apply any pending DB hot-swap from `DB/ToLoad/` → post-update migrate child process → Django boot → `apps.py::AgentConfig.ready()` (**reloader-gated**) starts: companion-app discovery publisher, MCP System server (daemon thread, :8765), Files-Search gRPC server (:50051), GPU perf pinning (`gpu_perf.py`, `keep_alive=-1`), command watchdog, `Agent`-table repopulation from `agents/` dirs, pool cleanup, NAMU/God-Mode/Tier-3 shutdown reapers, ACPX + skills boot (`boot_acpx()` / `boot_skills()`).

---

## 4. Directory Structure

```
Tlamatini/                          # Git root (C:\Development\Tlamatini)
├── KIMI.md                         # THIS FILE — Kimi's self-contained onboarding reference
├── CLAUDE.md                       # Claude Code entry point + @docs/claude/* import manifest
├── GEMINI.md                       # Gemini CLI self-contained knowledge base
├── README.md                       # User-facing docs
├── BookOfTlamatini.md              # Master long-form manual + changelog ("The Book", ~457 KB)
├── agents_descriptions.md          # AUTHORITATIVE sidebar tooltips/Description-dialog source
│                                   #   (## Workflow Agents tables parsed by views into agent_purpose_map)
├── ACPX.md                         # Standalone ACPX guide / OpenClaw compatibility note
├── VERSIONING.md                   # SemVer contract (git tags are the version)
├── TLAMATINI_MCP.md                # Root stdio MCP server reference
├── docs/
│   ├── claude/                     # Topic docs (architecture, multi-turn, exec-report, agents,
│   │                               #   acpx, mcp-tools, frontend, gotchas, recent-fixes, INDEX)
│   ├── companion-app-discovery.md  # FlowPills registry+manifest discovery contract
│   └── stm32er_all_families_proposal.md
├── .claude/                        # Claude Code integration: skills/ (5 repo skills), hooks/
│   │                               #   (SessionStart announce_skills.py), settings, memory
├── .github/workflows/name-guard.yml# Only CI: identity auto-scrub bot (no build/test CI)
├── .mcp.json                       # Wires the root stdio MCP server (tlamatini) for MCP clients
│
├── build.py                        # STEP 1 of release: PyInstaller build → pkg.zip (~84 KB script)
├── build_uninstaller.py            # STEP 2: freeze uninstall.py → Uninstaller.exe
├── build_installer.py              # STEP 3: freeze install.py → Installer.exe + release folder
├── build_all.cmd                   # Wrapper: steps 1-3 in order (system Python only)
├── build_complete_private_release.py  # KEYED private build (real secrets; NEVER publish)
├── build_complete_public_release.py   # PUBLIC build (scrub + leak-audit gate + tree restore)
├── install.py / uninstall.py       # Tkinter GUI installer/uninstaller sources
├── copy_source_assets.py           # Generates TlamatiniSourceCode/ self-modify snapshot
├── regen_secrets.py                # Toggle secrets: --mode keyed (from data.keys) / push-able
├── versioning.py                   # Build-time version shim over agent/version.py
├── apply_update.ps1                # External self-updater (runs from %LOCALAPPDATA%)
├── check_private_data.py           # "god-of-gods" privacy auditor (see `17)
├── test_private_data_guard.py      # Git-history integrity guard + banner guard
├── test_check_private_data.py      # 100+ auditor unit tests
├── test_author_banner.py           # Author-banner presence guard
├── requirements.txt                # Python deps (ruff is a REQUIRED runtime gate — never unpin)
├── eslint.config.mjs               # ESLint 10 config (501-line cross-file globals whitelist)
├── package.json                    # release metadata 1.72.4; npm run lint / lint:fix
├── tlamatini_mcp_server.py         # Root stdio MCP server: 94 agent tools + 7 mgmt + 10 ACPX
├── tlamatini_acpx.py               # Self-contained stdlib ACPX runtime port for the MCP server
├── Tlamatini.ps1                   # Legacy launcher for the frozen exe
├── demo_flows/                     # 3 shipping .flw demos (schemaVersion 2)
├── Templates/                      # Default parent for firmware/engine project scaffolds (empty in git)
├── Temp/                           # ALL transient files (never %TEMP%) — gitignored
├── Go/                             # LOCAL leftover of the private Go toolchain (gitignored, not source)
├── Tests/ AuxTests/                # Standalone visual test scripts
│
└── Tlamatini/                      # Django project root
    ├── manage.py                   # Entrypoint (boot sequence `3.4); custom cmd: startserver
    ├── db.sqlite3                  # SQLite database (gitignored)
    ├── tlamatini.log               # Unified app log — TRUNCATED on every server start, no rotation
    ├── jd-cli/                     # Bundled Java decompiler (J-Decompiler backend)
    ├── staticfiles/                # collectstatic output (WhiteNoise)
    ├── DB/ToLoad/ + DB/Older/      # DB hot-swap: drop db.sqlite3 in ToLoad → archived WITH its
    │                               #   -wal/-shm/-journal sidecars + swapped pre-Django (`6)
    ├── tests_e2e/                  # 7 headed Playwright suites (plain scripts, live server)
    ├── .agents/workflows/create_new_agent.md   # Agent-creation guide (@-imported by CLAUDE.md)
    ├── .mcps/create_new_mcp.md                 # MCP/tool-creation guide (@-imported)
    ├── .skills/create_new_skill.md             # Skill-authoring guide
    │
    ├── tlamatini/                  # Django project config: settings.py, urls.py, asgi.py, middleware
    │
    └── agent/                      # CORE DJANGO APP — all business logic
        ├── prompt.pmt              # System prompt template ({self_knowledge}, {temp_directory}...)
        ├── Tlamatini.md            # LLM SELF-KNOWLEDGE (first-person; injected at prompt build)
        ├── config.json             # Main config (`5); ships with <KEY goes here> placeholders
        ├── config_loader.py        # Frozen/source-aware config reader (CONFIG_PATH env override)
        ├── path_guard.py           # Temp/Templates/app-root resolution (frozen+source duality)
        ├── sqlite_copy.py          # WAL-safe SQLite copy/sidecar hygiene (online backup API +
        │                         #   quick_check verify; used by manage.py pre-Django AND views.py, `6)
        ├── views.py                # 205 view/helper functions (12,585 lines)
        ├── consumers.py            # AgentConsumer WebSocket (1,879 lines)
        ├── models.py               # 18 DB models
        ├── urls.py                 # 183 routes
        ├── tools.py                # 18 direct @tools + wrapped-launcher factory (get_mcp_tools)
        ├── mcp_agent.py            # Unified-agent builder + MultiTurnToolAgentExecutor +
        │                         #   _EXEC_REPORT_TOOLS map (2,748 lines)
        ├── global_execution_planner.py  # Request-scoped DAG planner
        ├── capability_registry.py       # Capability scoring for tool hints/ordering
        ├── chat_agent_registry.py       # 76 WRAPPED_CHAT_AGENT_SPECS
        ├── chat_agent_runtime.py        # Wrapped-run lifecycle (_chat_runs_/)
        ├── run_liveness.py              # Signs of life of a running agent (v2.3.2)
        ├── exec_permission.py           # Ask-Execs broker
        ├── model_brain.py               # Model Brain (v1.76.0): per-model sampling / thinking / num_ctx from formal sources
        ├── model_brain_chat.py          # BrainChatOllama: the model's reasoning handed back inside the tool loop
        ├── model_brain_views.py         # Auto-tuning dialog endpoints (/agent/model_brain/models/, /tune/)
        ├── model_profiles.json          # Sourced knowledge base of model profiles (vendor cards, generation_config.json)
        ├── self_healing.py              # SelfHealingInvoker (per-step retry tactics)
        ├── global_state.py              # Thread-safe singleton (toggle mirror)
        ├── gpu_perf.py                  # keep_alive=-1 + GPU max-performance at boot
        ├── orphan_reaper.py             # 3-tier conhost/zombie reaper (`21)
        ├── agent_manifest.py            # Companion-app manifest generator
        ├── external_mcp_manager.py      # Universal External-MCP client engine
        ├── external_mcps.json           # External-MCP catalog (USER STATE, gitignored)
        ├── mcp_system_server.py         # System-Metrics WS server (:8765)
        ├── mcp_files_search_server.py   # Files-Search gRPC server (:50051) + filesearch.proto
        ├── chain_system_lcel.py / chain_files_search_lcel.py  # Sidecar chains
        ├── apps.py                   # AgentConfig.ready() — boot wiring (RELOADER-GATED)
        ├── acpx/                   # ACPX runtime: agent_registry (14 ids), runtime, tools (12),
        │                           #   session_store (NDJSON), windows_spawn, permissions, service
        ├── skills/                 # Skill runtime: registry (30 s staleness), harness (budgets,
        │                           #   permissions, NDJSON audit), frontmatter, io_contract
        ├── skills_pkg/             # 29 SKILL.md packages (+ _meta/ schema+lint)
        ├── rag/                    # RAG: factory, interface, retrieval, splitters, loaders,
        │                           #   prompts, utils, interaction + chains/{basic,history_aware,unified}
        ├── rag_enhancements.py     # Metadata extraction (code structure, file roles, deps)
        ├── services/               # filesystem, response_parser, agent_contracts (AgentContract
        │                           #   registry), agent_paths (frozen/source pool paths + canvas-id
        │                           #   normalization), flow_spec (FlowSpec schema_version=2),
        │                           #   flow_compiler (compile + pool writer)
        ├── opus_client/            # Claude API client library
        ├── imaging/                # Dual-backend image analysis (opus_analyze_image, qwen_analyze_image)
        ├── agents/                 # 95 AGENT TEMPLATE DIRS (<name>/<name>.py + config.yaml)
        │   ├── _tlamatini_agents_manifest.json   # sha256 manifest (regenerated at build/launch)
        │   ├── pools/              # Runtime session pools (canvas flows)
        │   ├── flowcreator/agentic_skill.md      # FlowCreator AI reference
        │   ├── flowhypervisor/monitoring-prompt.pmt
        │   └── <87 total>/          # See `13 catalog
        ├── templates/agent/        # 6 templates: agent_page, agentic_control_panel, prompt_flow_panel, login, welcome, usage_dialog (partial)
        ├── static/agent/           # js/ (60 modules), css/ (27 files), img/, sounds/, vendor/ (frontend + pdfjs)
        └── migrations/             # 217 migrations (0215-0217 add Terminater; 0213 adds UsageDaily; 0211-0212 add the Compact mode and Self-modify state)
```

---

## 5. Configuration System

Main config: `Tlamatini/agent/config.json`. Frozen builds resolve it next to the executable; source mode from `Tlamatini/agent/config.json`; `CONFIG_PATH` env var overrides both. Ships with `<KEY goes here>` placeholders — real secrets come from `data.keys` via `regen_secrets.py --mode keyed` (see `17).

Key config keys:
- `embeding-model` — RAG embedding model. Default `Nomic-Embed-Text:latest` (~600 MB resident VRAM). Opt-in `qwen3-embedding:8b` (Config → Models menu) uses ~10× more VRAM (~6.24 GB) and trips the embedding-memory pre-flight guard on 8 GB GPUs.
- `chained-model` — primary chat model · `unified_agent_model` — Multi-Turn tool-loop model.
- `ollama_base_url` (default `http://127.0.0.1:11434`) · `ollama_token` — bearer token for authenticated Ollama.
- `ANTHROPIC_API_KEY` — Claude API key.
- `enable_unified_agent` — tool-calling agent on/off · `unified_agent_max_iterations` — max tool-call turns (default **4096**).
- `unified_agent_llm_step_timeout_seconds` (80) · `unified_agent_llm_step_max_tactics` — self-healing knobs.
- `ollama_repeat_penalty` (**1.2**) · `ollama_repeat_last_n` (**256**) · `ollama_num_ctx` (**1048576**) — the sampler triple, applied by BOTH chains in `rag/factory.py` and forwarded to `ChatOllama` by `mcp_agent.py`. All measured 2026-09-13, not chosen by taste. `repeat_penalty` shipped at **1.9** (double any documented ceiling) and made reasoning models spend whole turns emitting private `thinking` and return EMPTY content — 7/8 runs on glm-5.3, once 3.1M thinking chars over 51 min. ⚠️ **The failure is HEAVY-TAILED**: 6 trials scored 1.9 at 0/6, 8 trials scored 7/8, at `temperature 0.0` (cloud MoE routing varies per call) — never tune this from one run. ⚠️ `repeat_last_n` is **per-model** (256 makes glm-5.3 6× faster, hurts kimi-k3) while `repeat_penalty` is not; it was also **never forwarded to Ollama** before this, so setting it was a silent no-op. ⚠️ `num_ctx` is a **no-op for `:cloud`** (a 263,159-token prompt with `num_ctx=8192` still recalled a needle; the server enforces its own 1,048,576 and returns a clean HTTP 400 above it) but DOES size the KV cache for a LOCAL model. Add any new sampler key to both chains AND the `[LLM-PARAMS]` banner. ⚠️ `frequency_penalty`/`presence_penalty` are not exposed by `langchain-ollama` 0.2.1 and would be dropped silently — which also **drops the `thinking` field**, so a runaway surfaces only as "empty final response". See `docs/claude/architecture.md` → *Ollama sampler settings*.
- `chat_agent_limit_runs` — wrapped-run listing limit.
- `chat_agent_run_wait_hang_seconds` — how long a running agent may show no sign of life before the wait ends (180; `0` = off).
- `chat_agent_run_wait_max_seconds` — longest total wait for one agent in one request (1800). During the wait, a line in the chat and in `tlamatini.log` says about every 30 seconds which agent is working and for how long; it is never saved ([31 December 2026](docs/changes/2026-12-31-wait-progress-line.md)).
- `command_timeout_seconds` (86400), `quick_task_timeout_seconds` (300), `long_task_timeout_seconds` (1800) — general time limits for the programs that agents run, shared by all agents; there is no entry per agent. An agent's own value wins (`timeout='900'` in the chat); one week at most. At the limit the program and everything it started are stopped. For Executer and Pythonxer, `TLAMATINI_COMMAND_TIMEOUT` comes before the general entry.
- `image_interpreter_model` / `image_interpreter_base_url` — vision model settings.
- Chunking: `chunk_size` (2000), `chunk_overlap`, `max_chunks_per_file`.
- Retrieval: `k_vector` (40), `k_bm25` (40), `k_fused`, `enable_bm25`, `rrf_k` (60).
- Context limits: `max_doc_chars`, `max_context_chars`, `context_budget_allocation`.
- Internet: `internet_classifier_model`, `web_summarizer_model`, `web_context_max_chars`.
- Ports: **`django_port`** (web, default 8000 — see below) · `mcp_system_server_host`/`mcp_system_server_port` (8765) · `mcp_files_search_server_port` (50051).
- **ACPX block** (auto-backfilled on upgrade): `permissionMode` (`approve-reads` default / `approve-all` / `deny-all`), `nonInteractivePermissions` (`deny` / `fail`), `timeoutSeconds` (120), `pluginToolsMcpBridge` (false), per-agent overrides under `agents.{agent_id}` (command, transport, budgets, `env` for child env injection).

**Configurable web port (since v1.40.1).** `8000` is only the default. `manage.py::_resolve_django_port()` reads `django_port`; `_apply_configured_port()` injects it into every launch path (frozen double-click, `.flw` association, browser auto-open, source `runserver`, `startserver`). An explicit CLI `[ipaddr:]port` always wins; resolution is **fail-open** to 8000 (a typo never blocks startup — a `--- [PORT] …` log line explains). Exists because Hyper-V/WSL/Docker can *reserve* port 8000 → `WinError 10013` at startup (check `netsh interface ipv4 show excludedportrange protocol=tcp`). Still hardcoded: direct `daphne`/`uvicorn` launches, the helper listeners :8765/:50051, TeleTlamatini's own `tlamatini.base_url`. **Never re-introduce a literal `8000` in a launch path.**

---

## 6. Database & Models

SQLite single DB `Tlamatini/db.sqlite3` (`settings.py`: `BASE_DIR/'db.sqlite3'`) running in **WAL mode** (`settings.py` → `PRAGMA journal_mode=WAL`) — under WAL, every change committed since the last checkpoint lives in `db.sqlite3-wal`, so a plain filesystem copy of `db.sqlite3` is a stale, silently-wrong database. FAISS indexes live on disk, not in DB. **217 migrations** in the current worktree (0213 adds UsageDaily); heavy seed-migration usage (prompts, tools, agents as data rows).

**17 models** (`agent/models.py`): `AgentMessage` (chat messages — also the ONLY store of the history the model reads; the **Drop** button deletes one row, see `7.7) · `LLMProgram` / `LLMSnippet` (saved code) · `Prompt` (Catalog of Prompts; append-only PK rule + `category` / `hidden` / `sort_rank`) · `Omission` (file omission patterns) · `ContextCache` (SHA1 query→context cache) · `Mcp` (MCP toggle rows) · `Tool` (tool toggle rows) · `Agent` (agent type registry — **repopulated from the `agents/` dirs on every boot**, `apps.py`) · `AgentProcess` (tracked PIDs — wiped every boot) · `ChatAgentRun` (wrapped run records — wiped every boot) · `Asset` · `SessionState` (24 h expiry) · `AcpAgent` (mirrored from `DEFAULT_ACP_AGENTS` on boot) · `Skill` (mirrored from `skills_pkg/` on boot; enumeration + enable/disable only — budgets/permissions/body live in SKILL.md on disk) · `AcpSession` · `SkillInvocation`.

Toggle state = DB rows mirrored into `global_state` (in-process dict), read by `get_mcp_tools()`.

**WAL-safe copy engine — `agent/sqlite_copy.py` (2026-08-16, stdlib-only, imports nothing from `agent.*`).** All database copy/move operations route through it: `consistent_copy()` uses SQLite's **online backup API** (reads THROUGH the WAL), puts the result in `DELETE` journal mode so what lands on disk is ONE self-contained file, and verifies it with `PRAGMA quick_check` before anything reports success; `move_with_sidecars()` / `remove_sidecars()` keep the `-wal`/`-shm`/`-journal` trio together with the database they belong to. Contracts — do NOT weaken: (1) never claim success without re-reading and checking the produced file; (2) never delete the source; (3) **fail-SAFE, not fail-open** — an unclear result is reported as FAILURE (unlike the context loaders), because the alternative is telling the user their data is safe when it is not. **Both DB menu options were rewritten onto it** (`views.py`): **Backup database** (`backup_db_view`) no longer `shutil.copy2`s the bare `db.sqlite3` — that had been backing up an OLDER database while reporting success (measured live: 839,680-byte `db.sqlite3` from 13:39 beside a 3,514,392-byte `-wal` from 22:49 — nine hours of work outside the "backup"); **Set DB** (`set_db_view`) stages the picked file through `consistent_copy` so a live/WAL source arrives complete. The old `agent/db_guard.py` (the pre-Django zero-byte "smoke alarm") was **removed the same day** — it guarded against the wrong mechanism; the WAL-safe copy path is the real fix. Coverage: `agent/test_db_backup_restore_wal.py` + `agent/run_db_wal_tests.ps1` + the headed suite `tests_e2e/test_db_backup_set_visible.py`.

**DB hot-swap**: drop a `db.sqlite3` into `Tlamatini/DB/ToLoad/` and `manage.py::_apply_pending_db_swap()` (pre-Django) archives the live DB **with its sidecars** via `sqlite_copy.move_with_sidecars()` into `DB/Older/<timestamp>/`, then **DELETES any stale `-wal`/`-shm` left beside the live path** (⚠️ load-bearing — otherwise SQLite replays the PREVIOUS database's WAL on next open and its pages override the just-loaded DB, which is why Set DB once appeared to do nothing three runs in a row, and in the worst case merges two databases into real corruption), then moves the staged file in and drops its own stale sidecars. A WAL is data: archived first, never destroyed. Used by self-update (`apply_update.ps1` + `DB/post_update_migrate.flag` → child-process migrate).

**Catalog of Prompts**. The [catalog guide](docs/prompt-catalog.md) covers 136 visible cards in 14 sections. Migration `0229_compact_prompt_catalog` uses the frozen `Tlamatini/agent/prompt_catalog_v1.py`. Preserve that snapshot. Change existing cards in a new migration by exact previous-text match and preserve user edits, IDs, visibility, category and rank. Check `Tlamatini/agent/test_compact_prompt_catalog.py` and run `python/python.exe -u scripts/prompt_catalog_visible.py` from a foreground console. Python and Playwright check each card in visible Chrome. Keep Chrome in front during the test. Migration `0230_catalog_guard_corrections` corrects tool names and mode instructions only on exact stock matches. Keep `agent/prompt_catalog_v2.py` alongside the first snapshot and both migrations. Run `python/python.exe -u scripts/prompt_catalog_routes.py` in a foreground console to check routing.

Seed new `Prompt` rows in `agent/migrations/<NNNN>_add_<name>_demo_prompts.py` at `max(idPrompt) + 1` with `promptName='prompt-<N>'`, `promptContent`, `category` and `sort_rank`. Leave gaps intact. `GET /agent/list_prompts/` groups visible rows by `views.PROMPT_CATEGORY_ORDER`, then `sort_rank` and `idPrompt`. Use increments of 10, prerequisites first. Reserve 10 for the Step-by-Step opener and keep 0 last. Register new labels in `views.PROMPT_CATEGORY_ORDER` and each guided opener in `agent/test_prompt_catalog_contiguous.py` (`expected_first`). The opener must name the checkbox and wait for the user. The legacy fallback tolerates gaps, with `MAX_PROMPTS=256`. Keep 90–93 retired, 121–122 hidden, Getting Started first and `voice_commands` absent. See `agent/test_voice_commands_catalog.py`.

`tools_dialog.js::classifyPromptModes` reads the text. `chat_agent_*` or Multi-Turn sets Multi-Turn and Exec Report. A supported ACPX tool or skill also enables ACPX. Keep prohibited tools inside a separate “do not use …” clause for the ACPX scan. Mention the Step-by-Step checkbox explicitly for guided pacing. Test the resulting badges and switches.

---

## 7. RAG System

Located in `agent/rag/`.

- **Loaders** (`loaders.py`) — file loading with size reporting · **Splitters** (`splitters.py`) — RecursiveCharacterTextSplitter.
- **Retrieval** (`retrieval.py`) — FAISS + BM25 hybrid via Reciprocal Rank Fusion, query expansion, per-file chunk caps.
- **Context budgeting** — doc chunks prioritized within token limits (high_relevance 60% / architecture 20% / related 15% / documentation 5%).
- **Metadata extraction** (`rag_enhancements.py`) — code structure, file-role classification, dependency tracking, cross-references.
- **Memory-Insufficient Context Fallback** — if embeddings/vector-store construction fail on RAM, keeps the loaded source files and continues from packed raw context instead of dropping to empty-context chat.

Chains (`agent/rag/chains/`):
- `basic.py` — BasicPromptOnlyChain (no docs, fallback).
- `history_aware.py` — history-aware RAG with reranking.
- `unified.py` — tool-enabled agent chains (LangGraph) with `_invoke_unified_agent_with_retry` (exponential backoff 0.5/1/2 s for transient 502/503/504/socket errors). When a fallback to basic LLM happens while Multi-Turn was requested, a visible system notice is prepended so the user knows tools were not executed.

`factory.py` builds chains and monkey-patches `invoke()` to inject sidecar MCP context; it also filters ACPX tools via `filter_acpx_tools()` when `acpx_enabled` is false. `interface.py` (`ask_rag`) persists `last_exec_report_*` / `last_acpx_enabled`. Both **multi-turn** and **ACPX** bypass the `is_valid_prompt` shape validator and the access-validation security gate — agentic flows need free-form prompts.

---

## 7.5 Binary-Content Guard on the Context Loader

**Module:** `agent/rag/binary_guard.py` (stdlib-only, never imports `agent.*`, so source == frozen behaviour).

Screens every file entering the RAG chain by **content** and drops binary files before they are chunked and embedded. Complementary to — not a replacement for — the name-based **Context ▸ Set file type omissions** list.

**Cascade** (short-circuiting, cheapest first, at most **one** `read()` of one 8 KiB block per file):

| # | Stage | Verdict |
|---|---|---|
| 1 | extension denylist (192 ext., **zero I/O**) | BINARY |
| 2 | sample (1 open, 1 read) | — |
| 3 | empty | TEXT |
| 4 | **BOM** (UTF-8/16/32) | **TEXT** |
| 5 | 45 magic signatures (PE/ELF/ZIP/PNG/PDF/SQLite/GGUF/WASM/OLE2…) | BINARY |
| 6 | NUL byte | BINARY |
| 7 | control-byte ratio (`bytes.translate`, one pass) | BINARY |
| 8 | UTF-8 undecodable **and** control-dirty | BINARY |
| — | default | TEXT |

**Wiring:** `CustomTextLoader.__init__` records the verdict and raises `ValueError`; `DirectoryLoader(silent_errors=True)` swallows it — the same mechanism the name-based omissions already used. All **three** `DirectoryLoader` call sites in `factory.py` pass `binary_guard_settings` (context dir, single context file, `application/`).

**Logging:** `--- [BINARY-GUARD]` prefix in `tlamatini.log`; each drop names the path, stage and reason. Works in frozen and source mode because `manage.py` tees stdout before Django boots. A lock-protected `BinaryOmissionRecorder` collects drops across DirectoryLoader's 12 threads and prints one coherent block after `load()`.

**Config:** `binary_context_detection` (default `true`), `binary_detection_sample_bytes` (8192), `binary_detection_control_ratio` (0.30), `binary_detection_log_each_file` (true), `binary_detection_extra_binary_extensions` ([]), `binary_detection_force_text_extensions` ([], always wins).

**Invariants — do NOT weaken:** (1) **FAIL-OPEN** — every error path resolves to TEXT, `classify_file()` never raises; a wrongly-dropped file silently deletes the user's context. (2) **BOM before NUL** — UTF-16 text is legitimately full of `0x00`. (3) High bytes 0x80-0xFF count as text, so accented/legacy-encoded sources survive. (4) The two extension tables must stay disjoint (`.ts` was once in both — it would have dropped every TypeScript file). Coverage: `agent/test_binary_guard.py` (45 tests).

## 7.6 The REAL Context Gauge (2026-09-28, v1.72.1)

The ring beside the chat's message box meters Tlamatini's MAIN chain only, per connected user. Bytes are measured; tokens are **Ollama's own `prompt_eval_count`** for the exact request (`N tokens REAL`, paired by `seq`), and the ceiling is Ollama's `/api/show` context length. A chars/4 estimate (`est.`) shows only until Ollama answers. At rest the ring shows the NEXT request, rebuilt by `agent/context_baseline.py` with the chain's own builders and probed once (`num_predict=1`, cached by wire hash) at every change point. Exact in both modes: live = at-rest prediction + the question + (Multi-Turn only) the planner's `bytes_plan`.

**Do NOT:** re-inline the shared builders (`build_request_messages`, `history_summary_tail`, `wrap_loaded_context`, `with_system_context`), narrow the question dedupe (the question used to go out twice), meter an out-of-band call on the ring, show an estimate as REAL, or bring back the System-Metrics "No system context required for this question." placeholder (removed on Angela's decision; the sidecar now sends nothing when no metrics are needed). Config: `context_ceiling_from_ollama`, `context_ollama_show_timeout_seconds`, `context_gauge_real_tokens`, `context_gauge_probe_enable`, `context_gauge_probe_after_answer`. Contract: `docs/claude/architecture.md` → *The REAL context gauge*; proof: `context_gauge_real_lab.py` (60/60); coverage `agent/test_context_real_tokens.py`.

---

## 7.7 Drop — erase ONE message from the chat and from what the model reads (2026-09-30, shipped in `v1.73.0`)

Every chat card (the user's and Tlamatini's) has a **Drop** button beside Copy. A themed `tlmConfirm` (Cancel focused, red **Drop**; Escape/✕ = Cancel) explains the effect; Drop sends a `drop-message` frame and `consumers.delete_message_for_user` deletes that `AgentMessage` row. **No reconnect is needed**: the history the model reads is re-read from the database on every request (`DBChatHistoryLoader.load(limit=8)` — no cache, no summary), so a deleted row is simply gone and the 8-message window slides back to include an older one. The messages before and after it are untouched.

**Do NOT:** delete another user's row (the query is filtered by `conversation_user`); delete anything but the row itself plus, for a dropped prompt, the `Referenced Rephrase:` rows saved right after it (they repeat the prompt's words and would come back on reload); allow a Drop while an answer is running (`_active_run` refuses it); or forget that the `message-dropped` frame carries `message_ids` so every open tab removes every deleted card. ⚠️ The `memory` External MCP is SEPARATE: a fact she saved to the knowledge graph survives a Drop, and the dialog says so. Tests must never write into that graph. Coverage: `agent/test_drop_message.py`; visible proof: `drop_message_visible.py` (42/42, incl. the context ring: after each drop a new REAL count arrives, matches the server log, and ends lower than before); story: `docs/claude/recent-fixes.md` (2026-09-30).

---

## 7.8 Compact mode — every request fits the model it is sent to (2026-10-01, shipped in `v1.74.0`; the SWITCH 2026-10-02, shipped in `v1.75.0`)

A model whose REAL window cannot hold the complete request (~100K+ tokens with every tool schema) is no longer handed it — Ollama would silently keep the tail (measured: the installed `qwen2.5:latest` read 16,386 of ~52K tokens and lost the System Context). `agent/context_fitter.py` + `CapabilityAwareToolAgentExecutor.fit_request` send the complete request byte for byte when it fits (**FULL**), else a **COMPACT** one: System-Metrics, Files-Search and Current-Time only, ACPX off, External MCPs paused, `prompt.pmt` by rule priority plus a seven-rule note at the end, newest history. `context_governor.note_real_count` learns a cut window from Ollama's own count; the page shows a dialog, a badge and an ACPX lock (`model_capacity.js`); `chat_table_contrast.js` keeps answer tables readable. `context_compact_mode` = auto | always (strict) | never (never locked). *This paragraph describes what the `v1.74.0` tag shipped (an invisible per-request verdict); its badge and ACPX lock were removed on 2026-10-02, when the verdict became the switch below.*

**Since 2026-10-02 COMPACT is a real switch the user can see and drive** (shipped in `v1.75.0`, tag at `f7eb53ff`) — the toolbar's **Compact mode** box (`#compact-mode-enabled`; `agent/compact_mode.py`, model `CompactState`, migration 0211):

- **Ticking it REALLY unticks the rows** behind Config ▸ Configure MCPs, Configure Agents and ACPX-Skills — every MCP, tool, agent and skill — except **System-Metrics, Files-Search, Current-Time and Tlamatini-Controller**, and pauses the External MCPs (the active list is saved, then restored). The user then ticks back, one by one, ONLY what she needs ("DEACTIVATE System Metrics … ACTIVATE FOR EXAMPLE ESPHomer"). **Unticking it re-ticks EVERY row.** A Compact request binds EXACTLY what is ticked (`get_mcp_tools`: a gate with no row reads OFF while Compact is on) with the compact prompt; FULL sends the complete request byte for byte.
- **STRICT = locked ON.** A model that cannot hold **everything activated** (`get_mcp_tools(ignore_gates=True)` + the full prompt, against the REAL window) switches the box ON by itself (`[COMPACT] Compact mode ON (automatic …)`) and locks it — greyed with 🔒; a click explains why; the server refuses a forged untick. A big model unlocks it and **keeps Compact ON** with her picks until she unticks it.
- **Rows apply AT ONCE.** A saved dialog → `compact_mode.after_toggles_saved` chains each agent to its tool row (ticking PDFer ticks Chat-Agent-PDFer, plus `Chat-Agent-Run-Wait/Status` in Compact), copies every row into `global_state` and moves `toggles_version`; the cached executor re-reads its tools on the next request. **No "restart the agent" any more.** `apps.py` keeps each agent's choice across restarts (it used to reset all to on).
- **The gauge tells the truth**: the legend reads **CONTEXT-WINDOW**; the % may pass 100 (`OVER`); a request Ollama cut shows `CUT · read X of ≈Y tokens · N%`. The Configure dialogs price every row (`compact_costs.js`, `GET /agent/compact_mode/costs/`) and project the selection live (green / amber / red "does NOT fit"). An answer produced from a CUT request carries a **CONTEXT-WINDOW warning** line in the chat (re-fit 3×, then the 4th attempt is answered from what the model read — her selection is never dropped behind her back).
- `constants.ERROR_AGENT_NOT_READY` is ONE message (the 4 inline copies are gone) and now says *"make sure your request can be fitted in the CONTEXT WINDOW"*; TeleTlamatini still matches its prefix.
- **The badge and the ACPX lock are GONE**: ACPX follows the rows the user ticks (an ACPX tool rides along only when its row is ticked AND the toolbar's ACPX box is on).

**Do NOT:** send the complete request to a model that cannot hold it, or trust a local model's `/api/show` `context_length` as its per-request window (`OLLAMA_NUM_PARALLEL` splits it); bind a tool the user did not tick in Compact, or drop one she did; leave the STRICT lock to the page alone (the server refuses the untick); bring back "restart the agent/connection" for saved MCP / Tool / Agent dialogs; show a CUT answer without the CONTEXT-WINDOW warning; or keep a second gate list — new built-in tools go into **`tools.tool_gate_table()`**, the ONE table both binding and the cost labels read. Proof: unit `agent/test_compact_mode_switch.py`; visible `compact_switch_visible.py` (qwen2.5 local + a free cloud model with no question asked) — **ALL 57 CHECKS PASSED**. Story: `docs/claude/recent-fixes.md` (2026-10-01, 2026-10-02).

⚠️ **A model's VERDICT never re-measures (2026-10-08, `v1.76.0`).** `compact_mode.VERDICT_KINDS` (`capacity`, `self_modify_fit`): a verdict updates every tab's box and STOPS there — no row re-send, no re-measure. `note_capacity` keeps ONE shared note of the current model, so before this two chat pages on two different models re-measured each other forever: Angela's install logged 61,779 lines in one evening, and on dev two idle pages produced 1,081 row re-sends and 209,006 log lines in 60 seconds (0 after the fix). Proof: `agent/test_compact_mode_pingpong.py`; visible `compact_pingpong_visible.py`.

---

## 7.9 Self-modify — her self-knowledge, switchable, only where it exists (2026-10-03, shipped in `v1.76.0`)

Angela: *"enable/disable self-modify and if and only if the model can fit it (similar to Compact mode) … MAKE THEM VISIBLE IF THE COMPILATION WAS OF TYPE --self-modify OTHERWISE COMPLETELY HIDDEN"* and *"THE DEV MODE MUST ALWAYS BE LIKE --self-modify MODE"*. A toolbar box **Self-modify** (`#self-modify-toggle`, after Compact mode), owned by `self_modify_switch.js`; the switch lives in `agent/compact_mode.py` (`CompactState.self_modify`, migration 0212, **ON by default**). Shipped in `v1.76.0` (commit `70aeeb87`, on `main` right after the `v1.75.0` tag).

- **Who sees it**: `rag/config.self_modify_available()` — a **source run of this checkout is ALWAYS self-able** (folder or no folder); a **frozen** build only when `build.py --self-modify` bundled `TlamatiniSourceCode/` beside the exe. Otherwise the box **and its script are not rendered at all** (`{% if self_modify_available %}`, set by `views.agent_page`), and the prompt carries the old one-line "not-self-able-modify" notice.
- **What it does**: ON sends the identity bullets + the whole `<self_knowledge>` section (Tlamatini.md, measured **size measured from the current document per request**) exactly as before; OFF replaces the bullets with `SELF_MODIFY_OFF_NOTICE` (she must not read/edit/rebuild her own code) and drops the section. `rag/config.apply_self_modify_switch()` recomputes the exact injected text from the files (`self_knowledge_segments()`), so **no marker ever stays in a prompt**; every builder reads it — `_build_system_prompt(self_knowledge=…)`, the executor cache key `__self__`, the Compact prompt (appended only when it fits), `unified._non_tool_system_prompt`, and the factory's tool-less chains (read when built).
- **If and only if it fits**: `fit_request` measures the request WITHOUT it, adds it, and `note_self_modify(fits=…)` keeps the verdict; a model that cannot hold it shows the box **unticked, greyed, `Self-modify 🔒`**, a click explains why (themed `tlmAlert`), and the server **refuses a forged tick** (`set_self_modify` → `refused: too_small`). Her choice is never rewritten: the box unlocks by itself on a big model. ⚠️ Compact mode's STRICT check is measured **without** the self-knowledge (`_everything_static_chars(self_knowledge=False)`) — Self-modify must never lock Compact mode ON by itself.

⚠️ **`build.py` ERASES `Tlamatini/db.sqlite3` and wipes `dist/`** (where release zips sit) before it builds — never run it casually to "test the frozen mode". Frozen behaviour is covered by `FrozenPageTests` (the real view rendered under `sys.frozen`). Proof: unit `agent/test_self_modify_switch.py` (+ `test_self_modify_gate.py`); visible `self_modify_visible.py` (qwen2.5 locked OFF + a forged tick refused; a free cloud model: with the same 119 tools ON is 117,517 bytes bigger at rest than OFF — 28/28). Story: `docs/claude/recent-fixes.md` (2026-10-03).

---

## 7.10 The Model Brain — every model tuned from formal sources (2026-10-08, `v1.76.0`)

Angela: *"MAKE IT DYNAMIC BY MODEL IN TLAMATINI brain … do not hardwire code in Tlamatini for using GLM-5.3 OR GLM-5.2!!!"* and *"Taken from the formal documentation from the models from ollama dont just put idiot stupid timers in Tlamatini"*. `agent/model_brain.py` (+ `model_brain_chat.py`, `model_brain_views.py`, `model_profiles.json`) configures EVERY model Tlamatini calls, from formal sources, in this order: an explicit `model_brain_overrides` entry › the sourced knowledge base `model_profiles.json` (GLM-5, DeepSeek-V4, MiniMax-M3, Gemma 4, Qwen 3.5, Qwen 2.5, gpt-oss, Kimi, Mistral Large 3, Nemotron 3 — every entry cites its vendor model card / Hugging Face `generation_config.json` / API docs) › a profile LEARNED once, in the background, for an unknown model (its ollama.com page and Hugging Face `generation_config.json`, saved to `%LOCALAPPDATA%\Tlamatini\model_brain\model_profiles.learned.json`, outside the install so it survives updates) › the Modelfile parameters Ollama publishes (`/api/show`) › the model's own defaults.

- **Sampling and thinking per model**: temperature, top_p, top_k, repeat_penalty, presence_penalty and the `think` level the model publishes; `num_ctx` is clamped to the model's REAL `context_length`. Each chain logs `--- [MODEL-BRAIN] model=… | sampling: … [formal profile '…'] | thinking: … | num_ctx=…` and then its sources.
- **The model's reasoning comes back inside the tool loop**: `BrainChatOllama` (langchain-ollama 0.2.1 has no `think`/`thinking` field) sends `think` only when the installed client accepts that value, and hands the model its own reasoning back inside the CURRENT tool loop, as Z.ai interleaved thinking, OpenAI harmony, DeepSeek, Moonshot and Gemma 4 all require; it is dropped across user turns. Live: glm-5.3 step 2 generated 170 tokens after 3,277 at step 1. The context gauge counts that reasoning (estimate within +1.3 % .. +5.9 % of Ollama's `prompt_eval_count` over 9 steps).
- **Config ▸ Models ▸ Save opens the Auto-tuning dialog** (`model_brain_tuning.js` / `.css`; `GET /agent/model_brain/models/`, `POST /agent/model_brain/tune/`): every configured model is shown being tuned, with the sources each value came from.
- **Keys**: `model_brain` = `auto` (default) | `off` (the legacy fixed 0.0 / 1.2 / 20 sampling, exactly); `model_brain_research` on/off; `model_brain_keep_reasoning` on/off; `model_brain_overrides` per model (full name, base name or `re:<regex>`) — an explicit override always wins.
- ⚠️ **The stall timers are GONE and must not come back.** `llm_liveness.py` (first-chunk / stall clocks) and the "write long files in pieces" prompt rule were erased: a timer cannot tell a dead call from a slow one, so it threw finished work away and retried from scratch. Measured with Ollama's own numbers: reading the prompt is not the bottleneck on Ollama cloud (a 169K-token prompt reached its first byte in 5.5 s on glm-5.2 and 11.2 s on glm-5.3 cold, ~1 s cached); the time is the GENERATED reasoning. File-Creator keeps `append` as an offered capability (one 36K-character document: 260 s in one call, 298 s in pieces).

Carried by `build.py` (`--add-data` for the knowledge base, hidden imports, `_FROZEN_REQUIRED_AGENT_MODULES`). Proof: unit `agent/test_model_brain.py`; visible `model_brain_visible.py` (25/25 in dev, 2026-10-08). Story: `docs/claude/recent-fixes.md` (2026-10-08); contract: `docs/claude/architecture.md` → *The Model Brain*.

---

## 7.11 The console is coloured by level and knows what draws it (2026-10-08, `v1.76.0`)

Angela: *"make the log to be rendered with multicolor depending on debug, info, warn, error, fatals"* and *"make sure the type of console is assured"*. `manage.py::_ConsoleColorizer` paints the WINDOW only (`console_colors`, ships `true`): errors and tracebacks red, CRITICAL/FATAL white on red, warnings yellow, debug grey, successes green; plain INFO keeps the console's own colour with `--- [TAG]` cyan and the user tag `[a3]` magenta. `tlamatini.log` stays plain text — `_TeeStream._plain` even strips the codes Django prints into its access log. At startup `_console_host()` measures which program draws the window (window class `ConsoleWindowClass` = classic conhost; `PseudoConsoleWindow` = a terminal app, named by its OWNER PROCESS: Windows Terminal, VS Code, Antigravity) and logs `--- [CONSOLE] host: … | code page …`. ⚠️ **Windows Terminal is Windows 11's default console**; it ignores the QuickEdit flag, so the queue shield is what protects it.

Contracts (do NOT weaken): painting runs ONLY on the drain thread; every painted piece closes its colour in the same write; the text itself is never changed; a pipe or a file never receives a colour code; `NO_COLOR` is honoured (Claude Code sets it for every program it launches, so a visible colour test must remove it); virtual-terminal processing is only ever ADDED and read back (both modes); the UTF-8 code page is set in FROZEN builds only; `_plain` hands back anything that is not text unchanged, because it runs outside the file write's `try`. Proof: `agent/test_console_colors.py`. Contract: `docs/claude/architecture.md` → *Console colours and the console TYPE*.

---

## 7.12 A refused PDF says why — two accounts in one browser (2026-10-08, `v1.76.0`)

Angela's install refused `tutorial_6.pdf` with only *"This PDF context is unavailable"*, and the header stayed on *"pending context"*, even after Clear canvas. Not a regression: a second account signed in from the same browser. A sign-in replaces the session cookie of EVERY open tab, while an open chat WebSocket keeps its first user, so the upload went out as dodoati (user 4) and the angela chat (user 2) rightly refused another account's package. Now `pdf_context.PdfContextAccountMismatch` names the cause and the fix (*"… a different Tlamatini account … Reload this page (F5) …"*); the consumer logs `--- [PDF-CONTEXT] refused for user N: …` (the refusal used to leave no trace); `restorePendingContextSelection()` puts the header back; and the progress dialog marks the step that was running **Failed** instead of leaving "Working…" with a moving bar. A forged or broken token still gets the plain refusal. Proof: `agent/test_pdf_context.py`; visible `pdf_context_visible.py` (20/20 in dev: one account loads; a second account in the same browser is refused with the reason; the header comes back; reloading as the message says loads the same PDF).

---

## About → Usage — 2026-10-10, shipped in `v1.78.0`

The new **ABOUT USAGE** dialog stays available during an answer. It reads actual
Ollama credits, allowance, usage and refill weeks/date; presents rolling cloud
token/request charts; and separates per-user recorded chat/model statistics.
It uses the shared dialog theme, normal fonts, at most two decimal places and
less than 60% of the browser client area. Missing fields are explained, never
invented. Monthly, legacy-limit and purchased-only layouts follow the response.
The cloud API does not expose the website’s full per-model breakdown.

It ships in the published `v1.78.0` release, with its outage recovery: a brief
Ollama failure is retried after 15 s and Refresh rechecks a refused connection. See the
[Usage guide and evidence](docs/usage-dashboard.md).

## Message box resize — 2026-10-10, shipped in `v1.78.0`

With the avatar undocked, the chat input form can be dragged down to its own action buttons plus a 6 px guard (the old 30% floor is gone); docking her again restores the portrait's room. The divider takes arrows (1 %), Shift+arrows (5 %), Home or a double-click (smallest box) and End (tallest), and reports *"Message composer N pixels high"* to screen readers. Short windows scroll the composer; `dialog_policy.js::fitDialog` keeps jQuery UI dialogs inside the window. Commit `113eddc4`; 18 composer + 38 viewport checks in a visible Chrome window; record `docs/changes/2026-10-10-composer-resize.md`.

## The docked avatar follows both dividers (2026-10-13, commit `63a62cc1`, shipped in `v1.83.0`)

The vertical composer divider now shrinks the DOCKED portrait as well as the message box. It used to reserve the portrait's current width as the composer's minimum height, so a wide portrait locked the box. The dock's side is `max(120, floor(min(25 % of the form width, available portrait height)))`, where the available height excludes the measured Send/Mic row and the existing insets; the 120 px dock leaves a 106 px face and a 22 px resize handle. The initial quarter-width portrait is kept until the user first moves the bar, and the composer's minimum reserves only 120 px plus its controls — ⚠️ never the avatar's current width, because feeding the current size back into the minimum is what locked vertical shrinking. `agent_page_layout.js` sets the form's `--tlm-avatar-docked-size`, `avatar.css` applies it only while docked, and `avatar_size.js` keeps floating geometry and persistence. At 1440 CSS px the portrait went from 282 px to 120 px, returning about 162 px to the chat history. Verified in headed Chrome: 19 docked-avatar and 18 existing composer checkpoints, plus 7 focused source tests. Credited to Tlamatini's-AutoBot. Record: `docs/changes/2026-10-13-docked-avatar-divider.md`.

## Image-Interpreter lists — 2026-10-09, shipped in `v1.78.0`

`resolve_image_paths` accepts a comma-separated list of images: each entry is resolved on its own, the results merged and de-duplicated in order; a single existing file whose name contains a comma is never split, and an unresolved entry is logged as a warning. Commit `0e6fc72d` (the one the `v1.78.0` tag points to), credited to Tlamatini's-AutoBot; no dedicated test yet.

## The setup windows recover instead of half-finishing (2026-10-12, shipped in `v1.82.0`)

`Installer.exe` and `Uninstaller.exe` (`install.py` / `uninstall.py`) now share ONE window, `setup_wizard.py`: the Tlamatini palette, keyboard controls, a destination/review page, real progress and result details that stay on screen. The action row is a window row of its own and is removed while work runs, so the clipped button strips are gone; long paths and large fonts scroll the body, and Escape or the title-bar ✕ during work leaves the operation running and says so. Errors stay in the window with **Retry** and **Change folder**, and every run writes a private transcript to `%LOCALAPPDATA%\Tlamatini\SetupLogs` (the result page shows its path).

- **`setup_recovery.py`** prepares and VERIFIES a recovery copy before installation or removal changes a file. Its journal lives in `Temp/.setup-recovery` inside the chosen installation, and the next setup run restores an interrupted transaction first. A failed restoration keeps the journal and the copies and says so; it never claims a rollback that did not happen. A locked file is retried for at most five seconds, then named together with the program holding it when Windows can tell (Restart Manager, queried read-only; it never closes another program).
- **`setup_windows.py`** snapshots only Tlamatini's own registry trees, its values in shared keys and its Desktop shortcut, and restores only that scope; Windows UserChoice and other programs' Open With entries are never touched. Installed Apps removal is verified, and an ownerless entry is reported as needing repair, not as gone.
- PowerShell helpers run non-interactive, bounded to 120 s inside a Windows job (a timeout closes the job and its descendants); a session mutex refuses a second setup at the same time; `CreateShortcut.ps1` no longer waits on `Read-Host` and reports a failed shortcut instead of swallowing it. `setup_logging.py` writes the transcripts. Both executables carry the Tlamatini icon.
- The preservation contract is unchanged: `agents/` always stays; `application`, `applications`, `content_generated`, `context_files`, `doc_generated` and `Templates` stay whenever they hold a file; `Temp/` is removed after the recovery copy is cleaned up.

⚠️ These are custom EXE recovery mechanics, NOT MSI transactions. Measured on 2026-10-11/12, all in visible windows: 52/52 source UI checkpoints, 28/28 recovery/helper checks, 21/21 uninstaller lifecycle checks and 61/61 mechanics/process-ownership tests. In the desktop campaign five real installations passed their independent audits and four real removals passed; the fifth removal stopped safely before deleting anything, because a Chrome renderer started by the headed crash test had inherited the installation's `Temp` as its `TEMP` and still held a file there. ⚠️ A registry read from a development console saw keys that the same read-only script, launched from Explorer, did not; only checks run in the desktop launch context certify Windows integration. An in-app update still keeps the OLD `Uninstaller.exe`; only a new Installer delivers this window. Guide: `docs/setup-wizards.md`; research and sources: `docs/setup-lifecycle-research.md`.

## Markdown files open as a page in the chat canvas (2026-10-11, shipped in `v1.82.0`)

Open, Refresh, a file dropped on the canvas, a generated-file link and **Context ▸ Set file as context** treat `.md` / `.markdown` (any case) as Markdown. The canvas opens in **Preview** (CommonMark plus GitHub-flavored tables, task lists, strikethrough, fenced code through the existing highlighter, and safe embedded HTML such as `<details>`); **Source** shows the original text with line numbers. `agent_page_markdown.js` + `markdown_canvas.css` use **locally vendored** Marked 18.1.0 and DOMPurify 3.4.16 (no CDN; pinned with integrity and licenses by `scripts/vendor_frontend.py`); the sanitizer allowlists HTML and attributes, scopes ids, removes active markup and restricts resource protocols. **Choose folder** resolves relative images and links to other Markdown files from files the user selects (they stay on the device; a relative URL never reaches an application endpoint; remote images load with no referrer). ⚠️ **Copy**, **Use as context** and **Save** always take the Markdown SOURCE — Save returns the original bytes, UTF-8 BOM and CRLF included — never the flattened preview. Math and Mermaid are not added. Verified 2026-10-11: 30/30 visible checkpoints (`scripts/markdown_canvas_visible.py`, isolated database, headed Chrome). Cache suffix at that change: `-markdown-canvas-1` (the live `STATIC_VERSION` suffix is `-file-drop-router-1` since 2026-10-14). Contract: `docs/markdown-canvas.md`.

## One look for every page — the GUI standardization (2026-10-11, shipped in `v1.80.0`)

Every first-party page — the chat, the Agentic Control Panel, the Prompt Flow Panel, login, welcome, the Usage dialog, the PDF viewer frame and the Django admin (new `templates/admin/base_site.html` + `admin_theme.css`, which keeps Django's light/dark/auto switch) — shares one slate/teal identity from `ui_tokens.css`; login/welcome use `entry_pages.css`, the workspaces add `ui_shell.css` and `ui_splitters.css`, and **`dialog_theme.css` stays LAST**. `ui_splitters.js` owns pointer capture and interrupted-drag cleanup for all five pane dividers (each layout adapter still owns its bounds and storage): one grip, arrows 1 %, Shift+arrows 5 %, Home/End, and Escape / blur / pointer-cancel / lost-capture cleanup everywhere. The side divider now looks exactly like the composer divider (commit `15e7da98`; `test_drag_divider_look.py`, 26/26 visible checks). jQuery UI dialogs resize from all eight edges and corners (keyboard on the south-east grip), plain footer buttons get the shared look, and the overlay sits above the expanded navbar — at 400 % zoom a modal used to hide under the menu. The floating avatar's corner resize gained pointer capture and keyboard control. Verified 2026-10-11: 175 source tests passed (2 platform skips), 17 composer + 38 zoom/responsive + 13 commentary checkpoints and all eight dialog resize directions, all visibly. Record: `docs/changes/2026-10-11-ui-sweep.md`; contract: `docs/claude/frontend.md` → *Shared site theme and resizing*.

## Video-Analyzer reads web links by itself (2026-10-11, shipped in `v1.79.0`)

Hand Video-Analyzer a YouTube (or other site) link and it downloads ONE item itself through the flat sibling `video_fetch.py` — the sound only for `transcription`, the picture (up to `download.max_height`, 720) for `summary` / `robotics` — into `<app>/Temp/video-analysis/downloads`, joining picture and sound with PyAV when ffmpeg is absent. It prefers a private, self-updating yt-dlp (the bundled `yt-dlp==2026.8.19` is the fallback), updates it once and retries on a download failure, and NAMES every failure (`video_unavailable`, `login_required`, `network`, `unsupported_url`, `timeout`, `download_failed`, …). The chat parser no longer reads a link's `?v=` as a setting, a request written in prose fills the link and the mode from its own words, and `INI_SECTION_VIDEO_ANALYZER` APPENDS `source_url` / `source_title`. ⚠️ The model hands links straight to Video-Analyzer and NEVER installs a downloader itself (tool description + `prompt.pmt`). Proof: 141 unit tests and the visible chat run `video_link_visible.py` (12/12). Story: `docs/claude/recent-fixes.md` (2026-10-11).

## A wrongly worded request is not a fatal analysis error (2026-10-12, commit `91ff8453`, shipped in `v1.83.0`)

When the wrapped-agent launcher refuses a call BEFORE the agent starts — a setting the agent does not have, or a mandatory one missing — it now returns `error_kind: "request"`, and `tools._is_visual_start_failure` keeps that refusal from raising the red **Fatal analysis errors** dialog and its sound for Image-Interpreter / Video-Analyzer: no vision or speech model ran, and the model corrects the call on its next try. A real start failure still raises the dialog. Video-Analyzer's tool description now says there is NO `transcription.engine` setting (`engine=` belongs to Whisperer; transcription always runs local faster-whisper), and a test keeps that sentence true against its `config.yaml`. Pinned by `agent/test_visual_fatal_errors.py::RequestRefusalIsNotFatalTests` (5 tests); credited to Tlamatini's-AutoBot. It ships in `v1.83.0`.

## A dropped file is RECOGNISED, not guessed — one router for every page (2026-10-14, shipped in `v1.83.0`)

Dropping an MCP `.json` on the chat reported an error, on the canvas OPENED it as text (killing the import), and on every other page navigated the browser away to the file — four blind per-page handlers fought each other. `static/agent/js/file_drop_router.js` is now the ONE listener, in the `<head>` of **every** page (chat, Agentic Control Panel, Prompt Flow Panel, welcome, login with `data-auth="none"`, the Django admin, and the PDF viewer iframe, which relays to its parent). It claims every `Files` drag in the **capture phase**, classifies each file by its bytes (extension → MIME → magic numbers → BOM-aware text/binary → a real JSON parse that recognises an MCP config in any shape, UTF-16 from PowerShell included) and sends each kind to a DIFFERENT mechanism: MCP `.json` → confirm, then the External MCP catalog; `.flw` → the ACP canvas or a new ACP tab; `.fpmt` → the Prompt Flow Panel or a new tab; image → attached to the message (saved in `Temp`); PDF / Markdown / code / plain JSON → the chat canvas; folder / archive / binary → a plain-words explanation. Pages register what they can do with `TlamatiniFileDrop.register(kinds, fn, {label})`; the label also drives the drag-time overlay. It replaced the chat-zone listeners and `#chat-drop-overlay`, the canvas's blind-open drop target, the External MCPs dialog's private drop import (that dialog now refreshes on the `tlm:external-mcps-imported` event) and the Prompt Flow Panel's viewport file drop.

⚠️ Contracts (do NOT weaken): capture phase and `Files` only (text and palette drags untouched); an MCP import is **never silent**; the flow tab is reserved **synchronously** inside the drop task; a bare name→server map counts only if EVERY value is a server (generic JSON is never hijacked); the login page never imports and never navigates. ⚠️ The Prompt Flow Panel restores a local draft, so a `.fpmt` drop legitimately asks "Replace the current diagram?" — answer it in tests. Proof: `scripts/file_drop_router_cases.mjs` (138 checks), `agent/test_file_drop_router.py` (22 tests), 319 Django tests in the touched suites, ESLint 0 errors and a headed-Chrome run of 58/58 checks with 24 Shoter photos (`.claude/skills/tlamatini-daily-chat-test/harness/file_drop_visible.py`). Contract: `docs/claude/frontend.md`; story: `docs/claude/recent-fixes.md` (2026-10-14).

## 8. Multi-Turn Orchestration

When the **Multi-Turn** toolbar checkbox is on, Tlamatini shifts from a text box to a **stateful runtime operator**:

- **Full-surface binding (invariant)** — Multi-Turn binds the **FULL enabled tool surface** (every toggled-on tool/agent/skill; ACPX still filtered by its own checkbox), never a narrowed planner subset, so the operator loop is never starved. The planner (`global_execution_planner.py` + `capability_registry.py`) shapes capability hints/ordering only. `max_selected_tools` (50 → **20**) now only shapes hints.
- **Executor** — `MultiTurnToolAgentExecutor` in `mcp_agent.py`; `unified_agent_max_iterations` default **4096**; tool quota 64 soft / 256 hard per request.
- **Self-healing model steps** — see `3.2 step 10. Per-attempt watchdog 80 s; recovery preamble is mandatory truthfulness; Send button stays on **Cancel** during "🔁 Tactic…" status frames (frontend `isSelfHealingStatusMessage()`).
- **Step-by-Step** toolbar modifier — one concrete action, then WAIT for the user's `READY`/output before the next. Distinct from Ask Execs (permission gate vs pacing directive).
- **Ask Execs** — per-state-changing-tool Proceed/Deny (`3.2 step 8). The flag must stay in `UnifiedAgentChain.invoke`'s payload-rebuild whitelist alongside `conversation_user_id` (same drop-on-rebuild bug class as `exec_report_enabled`).
- **Short follow-up scoring** — a short message after a long one is scored as a likely follow-up and keeps prior context.
- **Create Flow** — see `12.4.
- **Exec Report** — see `12.5.

`chat_agent_*` wrapped runs execute as **isolated runtime copies** under `agents/_chat_runs_/` (`chat_agent_runtime.py`); flows run from `agents/pools/<session_id>/`; both are cleaned on boot and reaped on shutdown.

---

## 9. "MCP" Means Four Things Here

The single most confusion-preventing fact in this repo. **"MCP" is overloaded across FOUR distinct surfaces:**

1. **MCP context providers (the `Mcp` DB model)** — the two built-in sidecar services whose checkboxes live in the MCPs dialog: **System-Metrics** (WebSocket JSON server `:8765`, `mcp_system_server.py` — CPU/mem/disk injected as `{system_context}`) and **Files-Search** (gRPC server `:50051`, `mcp_files_search_server.py` + `filesearch.proto` — file discovery inside `allowed_paths`, injected as `{files_context}`). `factory.py` recognizes them **by Mcp description string** (`System-Metrics` / `Files-Search`) — a hardcoded assumption (`20). The frontend MCP dialog is hardcoded for exactly two checkboxes.
2. **LangChain tools** — `get_mcp_tools()` in `tools.py` returns LangChain `@tool` objects, **NOT** MCP services. The name is historical.
3. **The root stdio MCP server (`tlamatini_mcp_server.py`, 770 lines)** — a **separate, Django-free** MCP server for *external MCP clients* (Claude Code, Kimi, etc.), wired via repo-root `.mcp.json`. It dynamically discovers every `agents/<name>/` dir holding `<name>.py` + `config.yaml` and exposes each as a tool — **94 agent launchers** — replicating the pool "launcher dance" itself (copy template to `Temp/mcp_agent_runs/<name>__<runid>/`, deep-merge args into config.yaml, run `python <name>.py`, read back the log). Long-runners (croner, flowhypervisor, teletlamatini, monitors…) default to background + polling. Management tools (7): `tlamatini_list_agents`, `tlamatini_list_runs`, `tlamatini_run_status`, `tlamatini_run_log`, `tlamatini_run_stop`, `tlamatini_list_skills`, `tlamatini_read_skill`. ACPX tools (10): `acp_doctor`, `list_acp_agents`, `acp_spawn`, `acp_send`, `acp_send_and_wait`, `acp_relay`, `acp_transcript`, `acp_session_status`, `acp_list_sessions`, `acp_kill` — backed by the self-contained stdlib `tlamatini_acpx.py` (`AcpxManager`), degrading to `ACPX_UNAVAILABLE` on import failure. **Total: 102 tools.** So: Django :8000 serves humans; the root server serves MCP clients over stdio; :8765/:50051 are internal sidecars started by `apps.py`.
4. **External MCPs (universal client, 2026-06; private runtime/defaults, 2026-08-15)** — a config-driven universal MCP **client** over `stdio`, `streamable-http`, legacy `sse`, and `websocket`, with at most 5 active servers. Each remote tool binds as `ext__<server>__<tool>`. Ten built-in supervisors add `external_mcp_runtime_status` and `external_mcp_runtime_install` to the original status/reconnect/doctor/list/call/import/activate/wait set. `runtime_provisioner.py` resolves explicit config → Tlamatini private runtime → system PATH → known per-user locations and can install Node/npm/npx/pnpm or uv/uvx atomically under `%LOCALAPPDATA%\Tlamatini\runtimes`, without admin or a system-PATH change. `external_mcp_defaults.py` seeds official `memory` and `sequential-thinking` entries on catalog reads, both inactive; edits win, deletes are tombstoned, and Memory persists under `%LOCALAPPDATA%\Tlamatini\memory\memory.json`. The **External ▸ MCPs** dialog reports runtime readiness and offers **Install now**. Public builds contain only those secret-free defaults; private/keyed builds may carry the maintainer catalog. The **MCP Doctor** canvas agent statically triages a catalogued MCP before live activation.

Distinct from all four: the per-agent inline MCP clients (STM32er's template MCP, Kalier's MCP-Kali-Server) and ACPX (`10).

**Companion-App Discovery (FlowPills).** XAIHT companion apps (Tlamatini-FlowPills) find the agent catalog without Python/scans via the `HKCU\Software\XAIHT\Tlamatini` registry key + `<agents_root>\_tlamatini_agents_manifest.json` + `.tlamatini-preserved-agents.json`. Engine: `agent/agent_manifest.py` + `agent/windows_app_registration.py`, wired into `apps.py` / `install.py` / `uninstall.py` / `build.py`. HKCU-only, no-admin, fail-open. Contract: `docs/companion-app-discovery.md`.

---

## 10. ACPX System

**ACPX** (Agent Communication Protocol eXtension) spawns **external coding-agent CLIs as child processes** and brokers their I/O — a port of OpenClaw's ACPX plugin (config block is OpenClaw-compatible verbatim). It closes two gaps: delegating sub-tasks to external agents, and adding capabilities as markdown skills instead of Python agents.

- **Runtime**: `Tlamatini/agent/acpx/` — `agent_registry.py` (**14 built-in agent_ids**: claude, codex, cursor, gemini, qwen, tlamatini (self-host), kiro, kimi, iflow, kilocode, opencode, pi, droid, copilot), `runtime.py` (`AcpxRuntime`, `AcpSession`, transport-aware drain, oneshot-prompt path), `session_store.py` (FileSessionStore, NDJSON transcripts), `windows_spawn.py` (Windows-aware command resolution), `permissions.py`, `tools.py`, `service.py` (`boot_acpx` / `boot_skills`, registry → DB mirror). Children spawn via `subprocess.Popen` with a JSON envelope on stdin/stdout.
- **12 LLM-facing tools**: `acp_spawn`, `acp_send`, `acp_send_and_wait`, `acp_kill`, `acp_doctor` (see below), `acp_transcript` (NDJSON), `acp_session_status`, `acp_list_sessions`, `acp_relay` (session→session handoff), `list_acp_agents`, `invoke_skill`, `list_skills`. (Stale comments saying "7 tools" exist — the count is **12**.)
- ⚠️ **`acp_doctor` probes PATH, and PATH is not health.** Measured 2026-09-07: all eight installed CLIs answered `--version` with exit 0 while four were dead (bad auth, invalid config, no credit, silent). In the **Django** surface (`Tlamatini/agent/acpx/`), v1.51.2 added `acp_doctor(deep=True)` — a real prompt down the real transport that NAMES the cause — plus `ok: false` on a child that refused or produced nothing.
- ⚠️ **TWO ACPX IMPLEMENTATIONS EXIST — do not assume a fix in one reaches the other.** `Tlamatini/agent/acpx/` powers the Django chat; **`tlamatini_acpx.py`** (repo root) is a deliberately separate, Django-free implementation that backs THIS stdio MCP server for external clients. As of v1.51.2 **both** carry the deep probe and the delivery verdict, and they share ONE definition: `tlamatini_acpx.py` loads `agent/acpx/child_health.py` by file path rather than keeping a copy that could drift (fail-open — `doctor()` announces the degradation if that load ever fails). Both also read the same `acpx.agents` block from `config.json`, so one config edit repairs a peer on both. The same port gave this surface **env injection**, which it had never had: an API key in `acpx.agents.<id>.env` previously never reached the child at all.
- ⚠️ **NEVER spawn an ACP child through the shell.** Measured 2026-09-07: **cmd.exe truncates its command line at the first newline** — a 2,205-char multi-line prompt reached the child as **40 chars**, silently, and the child answered the fragment. `shell=True` and `cmd.exe /d /s /c` fail identically. This surface now **de-shims** a `.cmd` (parses the npm wrapper and spawns `node.exe <script.js>` directly — byte-exact: 2,647/2,647) and prefers a real `.exe` over a shim; an unrewritable shim falls back to the shell but emits a loud `acpx` log event on a multi-line prompt. **Both surfaces carry `_deshim` now** — on the Django side it lives in `agent/acpx/windows_spawn.py` and returns the rewritten argv in `ResolvedSpawn.extra_args`, so no call site changed. npm and pnpm wrappers are both recognised; of the nine installed peers 7 spawn with no shell, and `kilocode` / `opencode` take the fail-open shell path with the loud warning.
- **Permission gate**: `permissionMode` = `approve-reads` (default) / `approve-all` / `deny-all`; non-interactive policy `deny` / `fail`. Per-agent env injection via `config.json` → `acpx.agents.<id>.env`.
- **Toolbar checkbox ACPX** filters the entire ACPX/Skills tool surface in or out per request (`filter_acpx_tools()`).
- **Canvas integration**: the visual **ACPXer** agent (one external CLI session per run; multi-CLI relay via Parametrizer) plus **Skill** and **ACPx** node types (classMap + gradients); navbar **ACPX-Skills** admin menu (Browse / Configure / Diagnostics / Reload).
- The same 10-tool ACPX surface is replicated Django-free for MCP clients by root `tlamatini_acpx.py` (`9.3).
- Full guide: `ACPX.md`; onboarding depth: `docs/claude/acpx.md`.

---

## 11. Skills System

Markdown-defined `SKILL.md` packages run by `SkillHarness`. Disk is the source of truth: `agent/skills/registry.py` discovers packages from `agent/skills_pkg/` (30 s staleness reload), `boot_skills()` mirrors them into the `Skill` DB table (enumeration + enable/disable only). Frontmatter contract: `metadata.tlamatini` carries runtime / permissions / budget / inputs / outputs / triggers; body ≤ 8 KiB. Runtimes: **`in-process`** (safe envelope through the unified agent's existing tools, with budget caps on iterations/seconds/tokens) or **`acpx`** (body rendered as a task to an ACP child). Every invocation writes an NDJSON audit record under `~/.tlamatini/skill-audit/`. LLM entry points: `list_skills` / `invoke_skill`. Admin surface: the **ACPX-Skills navbar dropdown** (Configure writes only `Skill.enabled`; Reload re-runs `boot_skills()`). **Runtime usage (verified live 2026-08-19): all 29 shipped packages run `in-process`; the `acpx` runtime is fully supported but no shipped skill uses it yet** — `skill-creator` scaffolds either, and an `acpx`-runtime skill MUST set `acpx_agent` to a registered agent_id (`10).

**The 29 packages** (verified live via `tlamatini_list_skills`, 2026-08-19):

| Skill | Purpose |
|---|---|
| `acp-router` | Pick the right ACPX agent_id from plain-language intent and `acp_spawn` it |
| `adding-external-mcp` | **Canonical 8-step lifecycle for adding a NEW External-MCP server** (2026-08-19): classify transport (stdio / streamable-http / sse / websocket) → build the `mcpServers`-shape config → `external_mcp_import` (idempotent upsert) → `external_mcp_doctor` static triage → `external_mcp_set_active` (MAX_ACTIVE=5 cap) → `external_mcp_wait` (blocks through cold npx/uvx/Docker pulls) → `external_mcp_status` + `external_mcp_list_tools` verify → `external_mcp_call` test. READ BEFORE calling `external_mcp_import`, editing `external_mcps.json`, or activating any server. Ships 4 reference docs (`references/`: catalog format, transport guide, troubleshooting, LLM-reflection research notes) |
| `code-review` | Senior-engineer git-diff review → verdict + line-anchored findings |
| `create-new-agent` | Creation and delivery contract for scaffolding a new workflow agent |
| `create-new-mcp` | Authoritative reference for adding a tool / MCP context provider / both |
| `flow-making` | Natural-language objective → downloadable `.flw` via FlowCreator (ships `scripts/make_flow.py` + `result_to_flw.py`); supersedes `tlamatini-flow-from-objective` |
| `github` | `gh` CLI: issues, PRs, CI/logs, reviews, releases, API queries |
| `gmail` | Read/send Gmail via Gmail API |
| `hello-world` | Smoke-test echo proving SkillHarness wiring end-to-end |
| `jira` | Jira REST API v3 issues/comments/transitions |
| `kali-pentest` | Authorized scoped pentest/recon/CTF via Kalier + MCP-Kali-Server |
| `notion` | Notion API pages/datasources/blocks |
| `roblox-studio` | Roblox Studio builds via its MCP (big `execute_luau` scripts, voxel terrain) |
| `security-audit` | Aggregate installed scanners (bandit, semgrep, ruff, eslint, gitleaks, pip-audit) |
| `setup-new-acpx-key` | Wire an ACPX agent_id's API key across data.keys/config.json/regen_secrets.py; verify via `acp_doctor` |
| `skill-creator` | Create/edit/validate/package SKILL.md packages |
| `slack` | Slack Web API messages/channels/threads |
| `summarize` | Long text/file → tight faithful brief at a target word count |
| `tlamatini-allowed-hosts-tighten` | Tighten Django ALLOWED_HOSTS from `*` (with settings backup) |
| `tlamatini-csrf-exempt-audit` | Classify every `@csrf_exempt` view in views.py |
| `tlamatini-exec-report-row-adder` | Add a state-changing tool to `_EXEC_REPORT_TOOLS` + CSS |
| `tlamatini-flow-from-objective` | One-sentence objective → `.flw` (legacy; use `flow-making`) |
| `tlamatini-flw-doctor` | Validate a `.flw`: topology, terminal agents, Parametrizer queue, connectors |
| `tlamatini-new-acp-agent` | Scaffold a new visual agent across the 8 required places |
| `tlamatini-planner-trace-replay` | Replay the latest planner trace from tlamatini.log |
| `tlamatini-static-version-bumper` | Bump STATIC_VERSION to bust frontend cache |
| `todoist` | Todoist REST API v2 tasks/projects |
| `trello` | Trello REST API boards/lists/cards |
| `weather` | Open-Meteo weather (no API key) |

**Claude-Code repo skills** (`.claude/skills/`, for Claude sessions — Kimi reads them as docs): `tlamatini-agent-creation` (the 700+-step, 26-phase authoritative agent-creation runbook), `tlamatini-agent-naming` (casing convention guard), `tlamatini-daily-chat-test` (daily visible-Chrome 1000-question regression harness), `tlamatini-self-modify-inclusion` (keeps the self-modify snapshot complete), `tlamatini-self-update-inclusion` (keeps the release/update carriers complete).

---

## 12. Visual Workflow Designer (ACP) & Flow Compiler

### 12.1 Surfaces
The ACP (Agentic Control Panel) page (`templates/agent/agentic_control_panel.html` + 18 `acp-*`/canvas JS modules in strict load order) is a drag-and-drop canvas of agent nodes wired by connections, saved/loaded as **`.flw`** files (JSON, `schemaVersion: 2`). A `.flw` double-click opens Tlamatini via the file association (`register_flw.ps1`). Open it from the chat's **Panels ▸ Agentic Control Panel** (the old *Agents* menu is gone since 2026-09-25). Since 2026-09-25 it also has an **editor toolbar** (`acp-editor-tools.js`: Undo/Redo, Configure, Duplicate with settings + internal connections, Delete, Starters, Flow settings, zoom −/+/Fit), an **agent search box**, an empty-canvas "Try an example" card, a **Help** entry, and a `• ` unsaved marker in the tab title; its File menu links to the **Prompt Flow Panel**.

**Prompt Flow Panel (2026-09-25).** A sibling page at `/agent/prompt_flow_panel/` (template `prompt_flow_panel.html`, WebSocket `ws/prompt-flow-panel/`) for chains of **prompts** rather than agents: eight executable operations (Prompt, Programmed Prompt, Decision, Feed embeddings, Flush embeddings, Clean History, User Input, and Terminater on `main` after v1.87.0), plus static User Commentary notes, saved as **`.fpmt`** JSON (`format: "tlamatini-prompting-flow"`, version 2; version 1 imports migrate the old reply nodes to User Input). ⚠️ `.pmt` stays with the plain-text system prompts (`prompt.pmt`, `monitoring-prompt.pmt`) and the panel refuses to open one. Each run gets its own chain, history, embeddings and cancellation key, and never loads the shared `application/` corpus. Backend: `prompt_flow_panel_consumer.py`, `prompt_flow_panel_runtime.py`, `services/prompt_flow_panel.py`; frozen-build gate `check_prompt_flow_panel`. Guide: `docs/prompting-flow-designer.md`.

**Commentary/Input contract (2026-10-04, shipped in `v1.76.0`):** Executable operations (seven at that date, eight with Terminater on main) remain separate from static **User Commentary**. **User Input** (`user_input`) keeps the question/reply/cancellation mechanism and notched figure. **User Commentary** (`user_commentary`) is edited entirely on the canvas: double-click/Enter writes in the bubble; a floating mini toolbar formats selected text with different fonts, sizes, text colors, bold, italic and underline within the same note. With a caret, formatting applies to newly typed text; outside editing it applies to the whole note. Bubble color and alignment affect the note. There is no commentary configuration dialog or numeric dimension form. Drag any border or corner to resize, including while editing; Fit text removes spare height. Done/Ctrl+Enter saves; Cancel/Escape restores the whole edit. Ctrl+Z/Y works inside the editor; completed edits, moves, resizes and duplicates use flow Undo/Redo. Bubbles contain their full wrapped text without internal scrollbars. Version 2 files persist allowlisted `runs` plus matching literal `text`; older plain notes normalize to one run, and version 1 executable commentary still migrates to User Input with IDs/edges/settings intact. Comments have no ports/Start/runtime/context/history/step effects. The draft key remains `.draft.v1.<user id>`. Cache suffix at that change: `-flow-file-opening-2`. See `docs/prompting-flow-designer.md` and the 2026-10-04 verification record; the October 4 local release-validation campaign tracks subsequent isolated frozen builds and runtime acceptance.

**Run output layout (2026-10-04, shipped in `v1.76.0`):** Drag the horizontal divider to give Run output 5–95% of the combined canvas/output pane height, excluding fixed headers, status and divider (initial share: 20%). Each pane scrolls independently; resizing preserves zoom, node geometry and text size. Up/Down changes one percentage point, Shift+Up/Down five, Home/End selects 5%/95%. Escape, blur or pointer cancellation ends a drag. Collapse/reopen and window resizing retain the ratio. The per-user `tlamatini.prompting-flow.layout.v1.<user id>` preference is separate from flow files, drafts, dirty state and Undo/Redo. Keep the native details log viewport explicitly sized so its scrollbar remains usable. See `docs/changes/2026-10-04-run-output-resize.md`.

**Shared canvas mechanics (2026-09-26):** Both panels use `flow-canvas-interactions.js` and `flow_canvas.css` for triangles, connection dragging/cancellation, curve geometry, gold hover/selection glow, zoom/Fit, menus and divider gestures. Keep free dragging, Ctrl/Meta-drag copies, marquee selection, keyboard editing and Undo/Redo aligned. Prompt Flow retains node status colors; interactive wire highlights override traversed-wire green. The Operations bar has eight executable operations (seven prompting ones plus Terminater) plus static User Commentary and no Connection tool. Cache suffix at that change: `-flow-file-opening-2`. See `docs/claude/frontend.md` and the 30-check foreground comparison harness.

### 12.2 Flow Compiler pipeline (canvas / chat → backend → pool)
Two browser surfaces produce flows; **both compile through the same backend Agent Contract registry** before touching disk:

1. **ACP canvas → `/agent/compile_flow/`** — Save / Validate / Start all build a snapshot via `buildACPFlowSnapshot()` (`acp-flow-snapshot.js`: nodes with `id`, `text`, position, `agentPurpose`, `configData`; connections with indexes AND ids; `artifacts.parametrizerMappings` keyed by node id). Start passes `mode: 'write'` (canvas state lands in the session pool before agents launch); Validate passes `mode: 'dry_run'` (compiled-config preview without touching disk).
2. **Chat Create-Flow → `/agent/flow_from_tool_calls/`** — POSTs the successful-only tool-call draft; backend runs `normalize_flow_payload()` → `flow_spec_to_legacy_json(redact=True)` and returns a secret-redacted `.flw` (graceful fallback to the legacy draft if the backend is unreachable, so an offline frozen install still downloads a usable file).

Shared backend: `agent/services/flow_spec.py` (`FlowNode`/`FlowConnection`/`FlowSpec` dataclasses + normalizers), `agent/services/agent_contracts.py` (**AgentContract registry**: per-agent connection-field shape, `parametrizer_fields`, `secret_paths`, `never_starts_targets`, `exclude_from_validation`; lru_cached, alias-normalized, disk-discovered + builtin overrides), `agent/services/flow_compiler.py` (wires connections per contract, redacts secrets, writes `config.yaml` + `interconnection-scheme.csv` into `agents/pools/<session_id>/`), `agent/services/agent_paths.py` (frozen/source pool resolution + canvas-id → pool-name normalization: `Monitor Netstat` → `monitor_netstat`, `(2)` cardinal stripping, etc.).

The `_parametrizer_mappings` array on a Parametrizer node's config and the snapshot's `artifacts.parametrizerMappings` object are **two valid persistence shapes for the same data** — `getSavedParametrizerMappings()` (`acp-file-io.js`) accepts either on load.

### 12.3 ACP Canvas DOM contract (scrollable canvas)
Two-layer DOM — confusing the layers is the #1 source of coordinate-math bugs:

1. `#submonitor-container` — the **viewport** (`overflow: auto`, owns the scrollbars). NOT where items live.
2. `#canvas-content` — the **content layer** inside it (`position: relative`, grows via `updateCanvasContentSize()` in `acp-globals.js`). Every `.canvas-item`, the SVG `#connections-layer`, and the rubber-band `#selection-box` are children of `#canvas-content`.

Rules that MUST be respected:
- **Coordinate frame is `canvasContent`, not `submonitor`.** Pointer→`style.left/top` math uses `canvasContent.getBoundingClientRect()`; its rect already reflects scroll — do NOT add `submonitor.scrollLeft/scrollTop`.
- **Append items to `canvasContent`, never to `submonitor`** (`createCanvasItem()` / `cloneAndRegister()`).
- **No upper clamp on item positions** — clamp `>= 0` only; the canvas grows right/bottom. After any envelope-changing operation (create, drag end, `.flw` load, undo/redo restore) call `updateCanvasContentSize()`.
- **Selection-box** uses the same `canvasContent` rect frame and is itself a child of `#canvas-content`.
- **Mousedown dispatch** — the begin-selection branch in `initCanvasEvents()` accepts `e.target === submonitor || canvasContent || #connections-layer`; new clickable layers must stop propagation or be whitelisted, or they silently disable rubber-band selection.
- New canvas-level features (grid, minimap, HUD) belong as children of `#canvas-content`.
- ⚠️ **Zoom (2026-09-25):** the canvas zooms via CSS `zoom` on `#canvas-content` (`ACP.zoom`, 0.25–2). Every pointer→content conversion is `(e.clientX - canvasContent.getBoundingClientRect().left) / ACP.zoom`; saved coordinates stay unzoomed; scroll positions are zoomed pixels. Forgetting the division is invisible at 100 %.
- ⚠️ **Edit lock (2026-09-25):** every editing gesture first checks `ACP.canEdit()` (false while a flow runs/pauses, or while an editor action, a `.flw` load or an undo is in flight); multi-step edits go through `ACP.performEdit()`. Undo now also restores an agent's saved configuration (`captureItemState().configData`).

### 12.4 Flow execution model
Canvas flows compile to per-agent `config.yaml` files in the session pool; each agent is a **standalone Python subprocess** (no shared base class — convention: read config.yaml → do work → write `<name>__<runid>.log` → trigger `target_agents`). Gate agents (Starter/Ender/AND/OR/Barrier/Forker/Raiser/Stopper/Counter/Sleeper/Mover/Cleaner/Deleter) watch log files to route execution. **FlowHypervisor** is the system watchdog over all agent logs (ATTENTION alerts). Undo depth on canvas: 1024 actions.

### 12.5 Parametrizer & interconnection
The **Parametrizer** agent is the interconnection engine: it pipes structured outputs from upstream agents (`INI_SECTION_*` blocks in their logs) into downstream agents' configs at runtime. On canvas it owns a single-lane mapping queue (dialog: `acp-parametizer-dialog.js` → `acp-parametrizer-dialog.js`); mappings persist per-node (`_parametrizer_mappings`) or in the snapshot `artifacts.parametrizerMappings`. Agent-side wiring is declared in each agent's AgentContract (`parametrizer_fields`, connection-field semantics).

**`INI_SECTION_<TYPE>` contract**: agents that emit structured output wrap it in `INI_SECTION_<TYPE>` … `END_SECTION_<TYPE>` blocks (ALL-CAPS type token — a *separate* convention from display casing; do NOT "fix" it). Downstream agents, the Exec Report, the Reviewer (verdict-first INI block) and Video-Analyzer (`TLM_VERDICT::` line a Forker branches on) all consume this grammar.

### 12.6 Exec Report
A per-agent operations table appended to chat answers when the **Exec Report** checkbox (Multi-Turn-only, mirrors Ask-Execs availability) is on. Capture/render: `_EXEC_REPORT_TOOLS` map in `mcp_agent.py` lists the state-changing tools whose operations become rows; rendering keeps a **strict ordering contract** (rows in execution order; `save_message` persists the answer BEFORE the report is appended — do not reorder). Styling rules live in `agent_page.css`. To add a tool: use the `tlamatini-exec-report-row-adder` skill. **EVERY Multi-Turn agent is captured** — observational/output agents (Shoter, Camcorder, Recorder, Talker, AudioPlayer, VideoPlayer, Whisperer, …) and read-only LLM agents INCLUDED (2026-06-07 completeness contract). Capture is automatic via `_resolve_exec_report_spec`, so `_EXEC_REPORT_TOOLS` is only a styling/merge refinement.

**Row verdict — `agent/agent_verdict.py` (v1.48.15 extension, 2026-08-16).** SUCCESS/FAILED is deterministic, not exit-code string sniffing. A lexer/parser turns the agent's `INI_SECTION` self-report into a typed AST and an ordered rule table decides: R1 no self-report → exit code; R2 agent error → FAILED; R3 work not done → FAILED; **R3b degraded/compromised deliverable → FAILED**; R4 completed diagnostic → SUCCESS; R5 explicit boolean; R6 non-zero `errors:` → FAILED; R7 non-zero exit → FAILED; **R7b named intact completion → SUCCESS**; **R8b unknown status → fail-open SUCCESS with the token named**; R8 no decisive signal → SUCCESS. The single vocabulary is the disjoint union `KNOWN_STATUSES = DIAGNOSTIC_COMPLETED_STATUSES | WORK_COMPLETED_STATUSES | WORK_DEGRADED_STATUSES | WORK_NOT_DONE_STATUSES | AGENT_ERROR_STATUSES`. `agent/test_status_vocabulary.py` statically extracts every pool-agent status literal and fails if a token is unknown, malformed, duplicated across classes, or if an exit-code expression is interpolated into `status:`. Kuberneter therefore emits numeric `returncode`, boolean `success`, and tokenized `status: ok|failed`. A diagnostic finding is green because the finding is the deliverable; a degraded or missing deliverable is red even if something was produced. The self-report outranks the exit code, collisions preserve both views, parsing fails open, and `mcp_agent` aliases the shared sets rather than copying them. Since v2.3.2 a row follows its run to the end: RUNNING or STOPPED while it has not ended, FAILED when the agent shows no sign of life, and FAILED when an agent without a `status:` logged an ERROR or `NOTHING DONE: ` line.

---

## 13. The 95 Workflow Agent Types

Ground truth: `Tlamatini/agent/agents/` (95 dirs, each `<name>.py` + `config.yaml`), catalog `agents_descriptions.md` (drives sidebar tooltips/Description dialogs), manifest `_tlamatini_agents_manifest.json`. Display casing below is the DB `agentDescription` casing (`14.1). Most agents are both canvas-placeable and Multi-Turn-wrapped (`chat_agent_*`); a few wrapped-tool display names deliberately differ from canvas names (`Send Email`→emailer, `Move File`→mover, `Summarize Text`→summarizer, `Kyber Deciph` (truncated)→kyber_decipher).

### Control Agents (6)
| Agent | Purpose |
|---|---|
| **Starter** | Flow entry point; kicks off `target_agents` on Start |
| **Ender** | Graceful flow termination; kills targets, launches backup/cleanup chain |
| **Stopper** | Surgical pattern-triggered kill of specific source agents |
| **Cleaner** | Post-mortem janitor; deletes `.log`/`.pid` files after Ender/FlowBacker |
| **Sleeper** | Timed pause (ms), then fires targets |
| **Croner** | Daily HH:MM clock trigger (long-runner) |

### Routing Agents (4)
| Agent | Purpose |
|---|---|
| **Raiser** | Watches source logs for a pattern, fires targets ("when X, do Y") |
| **Forker** | Automatic A/B router on two pattern sets |
| **Asker** | Interactive A/B human-approval dialog (5-min timeout) |
| **Counter** | Persistent threshold counter with less/greater routing |

### Logic Gates (3)
| Agent | Purpose |
|---|---|
| **AND** | Latched two-input AND gate |
| **OR** | First-one-wins two-input OR gate |
| **Barrier** | N-input fan-in synchronization gate |

### Action Agents (56)
| Agent | Purpose |
|---|---|
| **Executer** | Arbitrary shell command runner (`non_blocking`, `execute_forked_window` for a visible console, stopped with its whole tree at `command_timeout_seconds`, 24 h by default) |
| **Pythonxer** | Inline Python behind a `compile()` + **Ruff** correctness gate; always triggers downstream; limit `command_timeout_seconds`, 24 h by default |
| **SQLer** | Python block against MS SQL Server via pyodbc |
| **Mongoxer** | Python block against MongoDB via pymongo |
| **Crawler** | HTTP fetch + optional link-walk + Ollama page analysis |
| **Googler** | Two-tier indexed search with text/raw extraction or URL-only output: four plain-HTTP server-rendered routes first, then visible Chrome/bundled Chromium across seven browser routes; structured dork presets, aliases, normalized operators, and grouped site/filetype filters; manual operators in the direct tool's `query` |
| **Playwrighter** | Scripted real-browser automation (navigate/fill/click/extract/screenshot/assert; session carry) |
| **Apirer** | Configurable HTTP/REST client with latency logging |
| **Kalier** | Kali Linux bridge via MCP-Kali-Server (nmap/gobuster/nikto/sqlmap/hydra/john/metasploit…; authorized use only) |
| **Discoverer** | ProjectDiscovery suite (subfinder/httpx/naabu/katana/nuclei/cvemap→vulnx); self-provisioning private Go toolchain |
| **Nmapper** | Local-use-only nmap bridge (never bundles nmap; unprivileged connect-scan default; AUTHORIZED TARGETS ONLY) |
| **Unrealer** | Drives Unreal Engine 5 editor via Unreal MCP TCP :55557 (53-command surface with the XAIHT fork) |
| **Blenderer** | Drives Blender via the official Blender MCP add-on socket (localhost:9876; execute_code passthrough) |
| **STM32er** | Whole-STM32-line firmware bridge (PlatformIO backend or STM32F407VG template MCP); zero-config + fail-safe preflight; mission-critical |
| **ESP32er** | ESP32/ESP8266 firmware via PlatformIO Core CLI, zero-config bootstrap |
| **Arduiner** | Arduino/AVR/SAMD firmware via arduino-cli, zero-config |
| **ESPHomer** | ESPHome YAML smart-home firmware via esphome CLI, zero-config |
| **Gitter** | git operations (clone/pull/push/commit/`custom`) |
| **Reviewer** | LLM code reviewer over a git diff; verdict-first INI block |
| **Analyzer** | Deterministic multi-scanner static/security analysis (no LLM) |
| **SSHer** | Remote shell over SSH |
| **SCPer** | File transfer over SCP |
| **Dockerer** | Docker / docker-compose front-end |
| **Kuberneter** | kubectl front-end |
| **Jenkinser** | Jenkins job trigger (CSRF crumb handling) |
| **PSer** | LLM-powered semantic process finder |
| **Prompter** | One-shot Ollama prompt → structured block |
| **Summarizer** | Polling LLM event-detector + one-shot summarizer modes |
| **File-Interpreter** | Multi-format document reader (DOCX/PPTX/XLSX/PDF/…; fast/complete/summarized) |
| **File-Extractor** | Raw-text sibling; Read-style line/offset/limit views |
| **PDFer** | PDF composition from text/Markdown/HTML/images, merging and inspection. 24 explicit visual styles across five families alongside 20 semantic themes; `style: auto` preserves automatic design. `mode: styles` lists the catalog without a PDF. Measured atelier layouts, vector artwork, contrast checks and `layout_clean` audit results; `style`/`style_family` are flow outputs. [Style guide](Tlamatini/agent/agents/pdfer/STYLES.md). |
| **PPTXer** | Editable deck creation with 36 treatments (24 automatic + 12 explicit via `nuance`), 17 font pairings, measured pagination, and saved/native layout audits. [Style guide](Tlamatini/agent/agents/pptxer/STYLES.md). |

| **LaTeXer** | LaTeX authoring/validation/compilation with 30 optional styles, eight independent templates, engine-free `list_styles`, and the existing copy-first repair ladder and deterministic verdicts. [Style guide](Tlamatini/agent/agents/latexer/STYLES.md). |
| **Image-Interpreter** | Triple-model vision analyst (2 parallel interpreters + merger) |
| **Video-Analyzer** | `analysis_type`: robotics (default motion verdict), transcription (timestamped video audio tracks), summary (visual evidence + speech + synthesis); content routes on `TLM_ANALYSIS::`, robotics on `TLM_VERDICT::`. See `Tlamatini/agent/agents/video_analyzer/README.md`. |
| **NetSpeed-Calculator** | RFC 6349 multi-provider Internet measurement — download/upload/latency/jitter/loss/bufferbloat fused by a DerSimonian-Laird random-effects meta-analysis (95% CI + I²); keyless providers, RTT-selected mirrors, never a silent 0.00 Mbps |
| **J-Decompiler** | Java decompiler via bundled jd-cli |
| **De-Compresser** | Deterministic compress/decompress (.gz/.zip/.7z/.tar.gz; env-var password) |
| **Mover** | Move/copy with wildcard/exclusion support and v1.48.13 app-owned Temp normalization for implicit scratch destinations |
| **Deleter** | Pattern deletion with app-owned Temp defaults and a strict no-scope-widening normalization guard |
| **File-Creator** | Atomic file writer (preferred for all file authorship) |
| **Shoter** | Screenshot of the primary display (read-only) |
| **Globber** | Read-only glob file discovery (Glob equivalent) |
| **Grepper** | Read-only regex content search with BOM-first UTF-8/16/32 plus cp1252/Latin-1 decoding (Grep equivalent; file:line:match) — **and, since 2026-09-14, `output_mode: lines`: a VERBATIM read of one file (no pattern) with `start_line`/`end_line` and `line_numbers: false` adding a `content_b64` side-channel carrying the exact bytes, which is the pool's raw-read capability** |
| **Editor** | Surgical exact-string in-place edit (unique-match guarded, base64 channel) |
| **Camcorder** | Webcam photo/video via OpenCV |
| **Recorder** | Microphone → WAV via sounddevice |
| **Whisperer** | Speech-to-text (faster-whisper local w/ CUDA→CPU fallback, or Groq/OpenAI cloud) |
| **Talker** | TTS via Ollama Orpheus; **female voices only by design** (`2.2); emotion tags |
| **AudioPlayer** | Audio playback to speakers (volume/loop/truncate) |
| **VideoPlayer** | Video playback with audio on a display (ffpyplayer + OpenCV) |
| **Mouser** | PyAutoGUI mouse control (reserved for genuine UI automation) |
| **Keyboarder** | PyAutoGUI keyboard control (reserved; never for code authorship) |
| **Windower** | Win32 window manager (focus/move/resize/arrange/list) |
| **MCP Doctor** | External-MCP catalog diagnostic/onboarding (transport/runtime detection, secret flags) |
| **Instant Messaging Doctor** | Telegrammer/Whatsapper diagnostics & safe repair; non-mutating by default; auto-launched after messaging failures |

### Notification Agents (9)
| Agent | Purpose |
|---|---|
| **Notifier** | In-browser DOM popup notifications on log patterns |
| **Emailer** | SMTP send |
| **RecMailer** | IMAP receive + LLM keyword analysis |
| **Whatsapper** | WhatsApp via official Cloud API (`cloud`) or unofficial Web automation (`web`) |
| **Telegrammer** | Telegram via official Bot API or user session; contact-name resolution |
| **Monitor-Log** | Log-file watcher + LLM event detection (canonical Raiser upstream) |
| **Monitor Netstat** | Network-connection watcher + LLM matching |
| **FlowHypervisor** | System watchdog over all agent logs; surfaces ATTENTION alerts |

### Utility Agents (6)
| Agent | Purpose |
|---|---|
| **Parametrizer** | Interconnection engine piping structured outputs into downstream configs (`12.5) |
| **FlowBacker** | Session-pool backup before cleanup |
| **FlowCreator** | AI flow designer (objective → `.flw` JSON); wrapped as `chat_agent_flowcreator` since migration 0186 |

### Cryptography Agents (9)
| Agent | Purpose |
|---|---|
| **KyberKeyGen** | Generates independent ML-KEM-1024 or ML-DSA-87 key pairs. Writes a public PEM and a private PKCS#8 protected by the current Windows account; returns file references, never secret bytes. |
| **KyberEncryptor** | Encrypts a file in standard CMS AuthEnvelopedData using ML-KEM-1024, HKDF-SHA256, AES-256-KW and AES-256-GCM. Refuses an existing output. |
| **KyberDecryptor** | Decrypts and authenticates a CMS file with the matching protected ML-KEM-1024 private key. Writes plaintext only to the requested new output file. |
| **KyberSigner** | Creates a detached CMS signature using ML-DSA-87 and SHA-512 signed attributes. A signer certificate is optional; no private key enters the log. |
| **KyberVerifSign** | Verifies a detached CMS ML-DSA-87 signature and reports signature validity separately from trust in an explicitly supplied CA. It does not modify files. |
| **KyberCertIssuer** | Creates an ML-DSA-87 private CA certificate or issues an ML-DSA/ML-KEM X.509 leaf certificate. Checks issuer identity, validity and key usage; never installs trust silently. |
| **LegacyBufferKeys** | Generates Base64 keys for older buffers. Protect the log because it contains private material. |
| **Kyber-Cipher** | Encodes legacy buffers. Use KyberEncryptor for new files. |
| **Kyber-DeCipher** | Decodes older buffers and logs their plaintext. |

### Multi-Channel Bridges (1)
| Agent | Purpose |
|---|---|
| **TeleTlamatini** | Long-running Telegram bot bridging authorized users into the full Multi-Turn chat |

### External Coding-Agent Driver (1)
| Agent | Purpose |
|---|---|
| **ACPXer** | One external coding-agent CLI session per run (any of the 14 ACPX ids); visual multi-CLI relay via Parametrizer |

---

## 14. Creating a New Agent / Tool / Skill

### 14.1 Agent naming convention (CRITICAL — never mis-case a display name)
Single source of truth: the **`agentDescription`** DB field (seeded by the agent's migration), rendered **verbatim** in sidebar/canvas. Derive every other surface by lowercasing.

| Context | Casing | `STM32er` example |
|---|---|---|
| **Display** — DB `agentDescription`, canvas/sidebar label, tooltips, `agents_descriptions.md` rows, `chat_agent_registry.display_name`, docs prose, `"<Name> AGENT STARTED"` log | **exact, as designed** | `STM32er` |
| Pool/agent dir, `<name>.py`, pool name `<name>_N` | lowercase | `agents/stm32er/`, `stm32er_1` |
| CSS `.canvas-item.<x>-agent`, JS classMap key, `name.toLowerCase()` checks | lowercase / dash | `stm32er-agent`, `'stm32er'` |
| JS connector symbol `update<Name>Connection` (code identifier) | PascalCase-ish | `updateStm32erConnection` |
| `INI_SECTION_<TYPE>` / `END_SECTION_<TYPE>` + FlowHypervisor `<TYPE> SPECIAL NOTES:` headers | **ALL-CAPS** (separate convention — do NOT "fix") | `INI_SECTION_STM32ER` |

**STM32er** is mission-critical and the user is emphatic: exactly **`STM32er`** — NEVER `STM32Er` / `STM32ER` / `Stm32Er` / `Stm32er`.

### 14.2 New workflow agent — the 8 required places
Authoritative runbooks: `.claude/skills/tlamatini-agent-creation/SKILL.md` (700+ steps, 26 phases), in-app skills `create-new-agent` / `tlamatini-new-acp-agent`, and `Tlamatini/.agents/workflows/create_new_agent.md`. In short, a new agent touches: (1) backend pool script `agent/agents/<name>/<name>.py` + `config.yaml`; (2) connection-update Django view + URL; (3) migration seeding the `Agent` row (+ demo prompts, `14.3); (4) CSS gradient `.canvas-item.<name>-agent` (4-color gradient rule — follow the existing palette families); (5) the four JS surfaces (classMap, connectors, config dialog, connection handlers in `acp-agent-connectors.js`); (6) Multi-Turn wrapper spec in `chat_agent_registry.py` if chat-runnable; (7) docs (`agents_descriptions.md` row, `agentic_skill.md` for FlowCreator, FlowHypervisor `monitoring-prompt.pmt` notes); (8) tests + `npm run lint` + `python -m ruff check`. Connection-field semantics and `secret_paths` are declared in the AgentContract registry (`agent/services/agent_contracts.py`).

### 14.3 Catalog-of-prompts gate (HARD, NON-NEGOTIABLE)
Every agent that ships a wrapped `chat_agent_<name>` tool MUST also seed **at least one** example prompt into the Catalog of Prompts (migration `0NNN_add_<name>_demo_prompts.py` → `Prompt` model via `update_or_create`). A Multi-Turn agent without a catalog prompt is **INCOMPLETE — the task is not done**. (Canvas-only agents exempt.) Obey `6 prompt-table rules (append-only id + `sort_rank`, rank 10 reserved for the Step-by-Step opener).

**Card text**. Give each prompt a short task title. Keep simple requests direct. Put user fields `[[ … ]]` first when needed and state what to do if they are empty. Name any optional default and stop for missing required data. Reserve `{{ … }}` for runtime values and `< … >` for report slots. Preserve exact tool calls, permissions, limits, stop conditions and expected output. Use safe, repeatable `chat_agent_<name>` tasks and follow the Temp/Templates policy for scratch paths.

### 14.4 New tool / MCP context provider
Reference: in-app skill `create-new-mcp` + `Tlamatini/.mcps/create_new_mcp.md`. Three classes: tool-only (`@tool` in `tools.py` + `tool_<name>_status` toggle + `Tool` row migration), MCP-backed context provider (`mcp_*_server.py` + `chain_*_lcel.py` sidecar + `Mcp` row + `factory.py` wiring — note the description-string recognition hardcoding, `20), or both. If the tool spawns a console child, add its name to `_PROCESS_SPAWNING_TOOL_NAMES` in `mcp_agent.py` (`21).

### 14.5 New skill
Guide: `Tlamatini/.skills/create_new_skill.md`; canonical worked example of an in-process skill shelling to shipped scripts: `skills_pkg/flow_making/`. Validate with `_meta/lint.py` + `quick_validate`. After adding: it appears after `boot_skills()` (or the Reload action); keep the self-modify/self-update inclusion skills' invariants in mind (any new asset must flow into release + snapshot carriers).

---

## 15. Frontend Architecture

**No SPA framework** — server-rendered Django templates (five main pages: `agent_page.html`, `agentic_control_panel.html`, `prompt_flow_panel.html`, `login.html`, `welcome.html`, plus the `usage_dialog.html` partial and the themed `templates/admin/base_site.html`) + vanilla JS with LOCALLY VENDORED libraries, no CDN at runtime (`static/agent/vendor/frontend/manifest.json`, pinned by `scripts/vendor_frontend.py`: jQuery 3.7.1 + jQuery-UI 1.13.3 draggable canvas, Bootstrap 5.3.3, highlight.js 11.9.0, Marked 18.1.0 + DOMPurify 3.4.16 for the Markdown canvas, the Nunito font; PDF.js under `vendor/pdfjs`). Cross-file communication is via **script-scope globals** (whitelisted in `eslint.config.mjs`). Cache-busting: `?v={{ STATIC_VERSION }}` on every static URL (bump via the `tlamatini-static-version-bumper` skill after frontend changes; the live suffix is `-agent-catalog-1-quality-cleanup-1-usage-status-2`). 29 CSS files under `static/agent/css/`, plus the separate Interactor stylesheet (re-counted 2026-10-22).

**Chat navbar (reorganized 2026-09-25):** Open · Save · Context ▾ · **Panels ▾** (Agentic Control Panel, Prompt Flow Panel, staff-only Admin Panel) · ACPX-Skills ▾ · External ▾ · **Config ▾** (Configure MCPs, Configure Agents, Models, URLs, Contacts, Access Keys Wizard, Voice, Mic) · DB ▾ · Reconnect · About ▾. The standalone MCPs, Agents and Admin menus are gone; ⚠️ harnesses must wait on `#config-menu-button` / `#panels-menu-button`, never `#mcps-menu-button` / `#agents-menu-button` / `#admin-menu-button`. Panels stays usable during a long operation; every end-of-operation path re-arms the menu locks through `agent_page_ui.js::restoreMenuControlsAfterOperation()`. Contract: `docs/claude/frontend.md` → *Chat navbar*.

**60 JS modules** (`static/agent/js/`, current worktree 2026-10-19):

- **Chat page (25)** — `usage_dashboard.js` (About → Usage), `agent_page_markdown.js` (the Markdown canvas: Preview/Source through vendored Marked + DOMPurify, v1.82.0), the ten below plus `agent_page_pdf.js`, `pdf_canvas_viewer.js`, `pdf_context_progress.js` (the PDF canvas), `context_gauge.js` (the context ring), `avatar_presence.js`, `avatar_size.js`, `chat_dictation.js` + `mic_settings.js` (the direct microphone beside Send and Config ▸ Mic), `chat_table_contrast.js` (every answer table stays readable), `model_capacity.js` (the **Compact mode** box, its 🔒 lock and dialog, `7.8), `compact_costs.js` (the price of every Configure row and the live budget line), `self_modify_switch.js` (the **Self-modify** box, rendered only where self-modify is possible, `7.9) and `model_brain_tuning.js` (the Model Brain's **Auto-tuning** dialog after Config ▸ Models ▸ Save, `7.10): `avatar.js` (the clickable talking portrait in the input footer + browser `speechSynthesis` narration — **FEMALE VOICE ONLY**, same rule as the Talker agent; ~170-char chunking, queued utterances and a keep-alive interval work around the Web Speech API's truncation/stall bugs; settings persist in `localStorage.tlm_voice_settings`. Distinct from **Talker**, which synthesizes a WAV server-side via Ollama), `agent_page_init.js` (WebSocket setup, context-dir menu), `agent_page_chat.js` (messages; the Copy + **Drop** buttons on every card and the `message-dropped` frame, see `7.7; `exec-permission-request` frames; Cancel-during-self-healing), `agent_page_canvas.js`, `agent_page_context.js`, `agent_page_dialogs.js` (incl. `showExecPermissionDialog`), `agent_page_layout.js` (composer sizing; sets `--tlm-avatar-docked-size` so the docked portrait follows both dividers, v1.83.0), `agent_page_state.js` (toggle helpers), `agent_page_ui.js`, `chat_image_paste.js` (Ctrl+V / drop screenshot → saved to `<app>/Temp/image_<ts>.jpg`, absolute path spliced into the chat box at the caret; the `paste` listener lives on `document`, chips row must stay counted in `computeFormMinHeight()`; dropped images now arrive through `file_drop_router.js`).
- **Prompt Flow Panel page (2)**: `prompt-flow-panel-model.js` (the `.fpmt` contract as `window.PromptFlowPanelModel`, mirroring `services/prompt_flow_panel.py::validate_flow`) and `prompt-flow-panel.js` (editor, playback over `ws/prompt-flow-panel/`, per-user browser draft).
- **ACP designer (16)**: `acp-editor-tools.js` (2026-09-25, loaded last among the `acp-*` modules — the editor toolbar, `ACP.canEdit()` / `ACP.performEdit()` / `ACP.refreshEditor()`, zoom, Duplicate, Starters, Flow settings, Help), `agentic_control_panel.js` (entry), `acp-connection-status.js` ("backend is down" banner for the designer, 2026-08-01 — the chat page had one via its WebSocket `onclose`, the canvas had NOTHING, so a dead server left Validate / Start / Save failing silently on a page that looked healthy; it is HTTP-polled, not socket-driven, so it could not be copied verbatim from `agent_page_state.js`), then strict load order: `acp-globals.js` (#1 — shared state + `updateCanvasContentSize()`), `acp-session.js`, `acp-undo-manager.js`, `acp-agent-connectors.js` (1,698 lines; 50+ connection handlers), `acp-running-state.js`, `acp-control-buttons.js`, `acp-validate.js`, `acp-canvas-core.js`, `acp-flow-snapshot.js` (`buildACPFlowSnapshot()` → `schemaVersion: 2`), `acp-canvas-undo.js` (1024 actions), `acp-file-io.js`, `acp-layout.js`, `acp-parametrizer-dialog.js`, with `canvas_item_dialog.js` and `contextual_menus.js` counted below as shared helpers.
- **Shared/chat-runtime (15)**: `tools_dialog.js` (tool toggles + Catalog of Prompts — primary load = ONE `GET /agent/list_prompts/`; the `prompt-1..N` probe loop is a gap-tolerant offline fallback), `skills_dialog.js` (ACPX-Skills dropdown), `external_mcps_dialog.js` (External ▸ MCPs; refreshes on the `tlm:external-mcps-imported` event), `access_keys_wizard.js` (Config ▸ Access Keys Wizard — one guided place for every provider secret), `contacts_dialog.js` (contacts book for messaging agents), `chat_page_runtime_poller.js`, `shared-runtime-dialogs.js`, `dialog_policy.js` (central dismissal behavior **+ the themed `tlmAlert` / `tlmConfirm` popups**), `release_notes_renderer.js` (safe update-note rendering), `canvas_item_dialog.js`, `contextual_menus.js`, `checkbox_bulk_toggle.js`, `flow-canvas-interactions.js`, `ui_splitters.js` (one gesture model for all five pane dividers, v1.80.0) and `file_drop_router.js` (v1.83.0 — the ONE capture-phase listener for every file dropped on any page, loaded in the `<head>` of every page; it classifies each file by its bytes and routes it to its own mechanism, see *A dropped file is RECOGNISED* above; pages register with `TlamatiniFileDrop.register(kinds, fn, {label})`).
- **Welcome page (1)**: `welcome_enter_default.js` (2026-09-10 — **Enter is the default action on `welcome.html`**: the post-login page offers only **Go to Chat** and **Logout**, and everyone is going to the chat, so Enter takes you straight in with nothing clicked, tabbed or focused first. TWO LAYERS — the `#go-to-chat` link is focused on ready so the **browser itself** activates it (focus ring visible, `welcome.css` sets no `outline: none`), plus a document-level `keydown` fallback for when focus was never granted. ⚠️ **The fallback DEFERS to `document.activeElement`** and stands down whenever anything activatable holds focus — firing Enter blindly would send a user who Tabbed to **Logout** to the **chat** instead. It also ignores modifier chords, `event.isComposing` (mid-IME) and `defaultPrevented`. Fail-open, self-contained IIFE, **no cross-file globals**).
- **Terminals dock (1, v1.88.0)**: `terminater_dock.js` — the Terminals area mounted by the chat, Agentic Control Panel and Prompt Flow Panel pages through `data-tlm-terminals-host="chat|acp|pfp"` (Views ▸ Terminals / View ▸ Terminals, Ctrl+`), with `terminater_dock.css` and locally vendored xterm.js 5.5.0 + `xterm-addon-fit` + `xterm-addon-web-links`; keystrokes are never swallowed by the page, a hand-over emits `tlm:terminals-handover` so the Agentic Control Panel closes its Start dialog, and every failure is fail-open. Contract: `docs/terminater.md`.

**Dialog dismissal (2026-08-16, v1.48.17) — Escape closes EVERY dialog.** The rule reversed: a dialog closes by its titlebar ✕, Cancel/dismiss, Continue/OK, **or Escape**, and **Escape === ✕ === Cancel**; an **outside click still never dismisses**. `dialog_policy.js` `4 is a **bubble-phase** `document` keydown dispatcher that finds the topmost open dialog (shape-based selector + z-index rank, backdrops excluded) and **activates that dialog's own dismiss control** — never a blind hide — so Ask-Execs still answers DENY, `acpConfirm`/`tlmConfirm` still resolve `false`, `body.style.overflow` is restored, and the sealed updater still refuses. Bubble phase is load-bearing (the Catalog's search box eats the first Escape); `stopImmediatePropagation()` stops one keystroke closing two layers; a dialog with no ✕/Cancel must expose `el.tlmDismiss`; Escape may never press an affirmative button; **`closeOnEscape: false` is a forbidden pattern tree-wide**. The ONE exception is `el.tlmSealKey` — while sealed (the updater during a download) `dismissDialog()` refuses FIRST, Escape is swallowed with a shake, F5/Ctrl+R/Ctrl+F4 are guarded (capture phase, deliberately opposite the dispatcher), and a failed start always unseals. **No native `alert()`/`confirm()`/`prompt()` in a themed dialog** — use `tlmAlert`/`tlmConfirm` (Promise-based, `.tlmpop-*` tokens, overlay z-index 100001, fail-open; NOT jQuery-UI, because they are raised by native modals at z-index 20000 while `.ui-front` is ~100). Coverage: `agent/test_dialog_dismissal_policy.py` (35 tests) + the visible runner `.claude/skills/tlamatini-daily-chat-test/harness/dialog_policy_visible.py`.

**Const-poison contract (v1.38.1)**: module-level state that ANY other JS file reassigns at runtime (`tools`/`agents`/`skills` arrays, chat history, canvas flags) MUST be declared `let`, never `const`. Per-file ESLint cannot see cross-file reassignment — a `let`→`const` "cleanup" lints green then kills the page at load (`TypeError: Assignment to constant variable`). Guarded by `agent/test_frontend_mutable_state.py` over both source and `staticfiles`.

**Ask Execs frontend**: checkbox `#ask-execs-enabled` enabled only while Multi-Turn is on; modal shows Tool/params/program/shell with Proceed/Deny; X hidden (restored a tick later by `dialog_policy.js`, so there is always a way out), **Esc dismisses like any other dialog since 2026-08-16 and resolves to Deny**, close without a button choice = Deny (idempotent); `exec-permission-response` frame MUST include a `message` key (`consumers.receive` reads it unconditionally). Mid-run unchecking sends `set-ask-execs-runtime` to relax the current run. Toolbar toggles intentionally stay clickable during runs.

**Context directory picker**: Context ▸ Set directory as context uses the backend native Win32 picker (`views.pick_context_directory_view`) returning the REAL absolute path at any depth under the app root. **Do NOT revert to `window.showDirectoryPicker()`** — it structurally exposes only the leaf folder name.

Lint: `npm run lint` / `npm run lint:fix` (ESLint 10, `Tlamatini/agent/static/agent/js/`).

---

## 16. Build, Release & Versioning

### 16.1 The 3-step release pipeline (canonical order)
Run with a **system Python 3.12 — never the carried `<repo>/python` interpreter** (builds abort early if so). `build_all.cmd` wraps steps 1–3.

1. **`python build.py [--self-modify] [--version X.Y.Z]`** — resolves/emits version (writes `agent/_version.py` + `Tlamatini.version.txt`, exports `TLAMATINI_VERSION`) → cleans `build/`/`dist/` → provisions the carried Python (verifies every agent/MCP runtime lib imports + `python -m ruff` runs — aborts on failure; asserts numpy + cv2 in BOTH Pythons; installs Playwright browsers) → fresh `db.sqlite3` + `collectstatic` → PyInstaller on `manage.py` (huge `--add-data`/`--hidden-import` list; custom `pyinstaller_hooks/hook-numpy.py`; excludes tkinter/magic) → post-build copies (`config.json`, `prompt.pmt`, `Tlamatini.md`, `agents/`, `skills_pkg/`, `jd-cli/`, sanitized empty `contacts.json`, agents manifest; optional `TlamatiniSourceCode/` snapshot with `--self-modify`; bundles carried Python + Playwright browsers + JRE + Git) → runs the exe for `migrate` + non-interactive `createsuperuser` (default `user`/`changeme`) → renames to `Tlamatini.exe` → zips `dist/manage` → **`pkg.zip`** (the real artifact), deletes `build/`/`dist/`. A `.build.lock` prevents concurrent builds.
2. **`python build_uninstaller.py [version]`** — freezes `uninstall.py` (tkinter GUI) → `Uninstaller.exe` (own VERSIONINFO), copied to project root.
3. **`python build_installer.py [version]`** — freezes `install.py` → `Installer.exe` (windowed, generated splash). `pkg.zip` stays EXTERNAL (installer launches instantly). Renames `dist/Installer` → **`dist/Tlamatini_Release_v<version>/`** and moves `pkg.zip` + `Uninstaller.exe` in. Zip that folder to distribute.

### 16.2 Public vs private release twins
- **`build_complete_private_release.py`** — KEYED build for Angela's own machine, must NOT be published. Before re-key/build, `sync_contacts_private()` merges the development-tree `contacts.json` and a same-machine frozen install into gitignored `contacts.private.json` (case/accent-normalized identity, aliases unioned, non-empty values preserved). Then: `regen_secrets.py --mode keyed --keys-file data.keys` → `build.py --self-modify` (default ON) → steps 2–3 → zip `..._PRIVATE_KEYED_...`. Public builds still ship an empty contacts book, and the self-modify snapshot excludes all contact files. **No scrubbing, no leak audit in the private path.**
- **`build_complete_public_release.py`** — PUBLIC build: byte-for-byte backup of touched files → `regen_secrets.py --mode push-able` + sanitize `external_mcps.json` to empty → **tree-wide scrub** of leak targets (auto-loaded from gitignored `.private_targets.json`) → `build.py` (`--self-modify` opt-IN) → **VERIFY**: extract `pkg.zip`, run `check_private_data.py --local` (blocks only on genuinely-unique PII — `@`-containing or ≥7-digit values) → steps 2–3 → zip `..._PUBLIC_CLEAN_...` → `finally:` **restores the working tree byte-for-byte** and re-keys secrets. Never rewrites git history. `--keep-scrubbed` exists and is dangerous.
- **Angela's name ("Angela López Mendoza", any accent/case variant) and `@angelahack1` are NEVER scrubbed in either build.**

### 16.3 Versioning (SemVer 2.0.0, git-tag-derived)
Single source of truth = **annotated git tags `vX.Y.Z`**. No version string is hand-edited in source. Build-time precedence: `--version` flag → `TLAMATINI_VERSION` env → `git describe --tags --abbrev=0 --match 'v[0-9]*'` (always the **bare base tag** — no `.devN`, no `+gSHA`, no `.dirty` ever) → `0.0.0+unknown` sentinel. Runtime resolver: `agent/version.py::get_version()` (no Django dep); build shim: root `versioning.py`; generated `agent/_version.py` is gitignored — never commit, never hand-edit. Surfaces: About dialog (`{{ version }}`), startup banner, open `GET /agent/version/`, Win32 VERSIONINFO of all three exes, release folder name. Release cut: clean tree on `main` → pick bump (MAJOR breaking / MINOR feature / PATCH fix) → `git tag -a vX.Y.Z` → push tag → 3-step build. Never delete/re-use pushed tags — bump forward. Full contract: `VERSIONING.md`.

### 16.4 Install / update / uninstall
- **`install.py`** (Installer.exe): reads version from exe ProductVersion/git tags; extracts `pkg.zip` (sits next to it) to a user-chosen dir; writes `CreateShortcut.json` + runs `CreateShortcut.ps1`; registers the `.flw` association (`register_flw.ps1`); writes the `HKCU\Software\XAIHT\Tlamatini` companion-app registry key.
- **Self-update**: in-app About ▸ Check for updates → `agent/self_update.py` stages the build → launches external `apply_update.ps1` from `%LOCALAPPDATA%\Tlamatini\updater` → kills Tlamatini's tree (never itself) → renames `agents`→`agents_backup` → replaces everything except the `$Preserve` set (`config.json`, `external_mcps.json`, `contacts.json`, `DB`, `Temp`, `Templates`, `Uninstaller.exe`, generated dirs) → moves new build in → `DB/post_update_migrate.flag` → migrate → relaunch. Since v1.92.2, keep the installed uninstaller until the swapper installs the receipt-verified replacement. With no incoming replacement, retain the installed copy. In the preservation list, preserve-list comments stay outside the parsed string array so apostrophes cannot manufacture phantom entries. Keeps user config/database/keys.
- **`uninstall.py`**: refuses to run while Tlamatini is up; removes installed files EXCEPT `agents/` (always) and `application`, `applications`, `content_generated`, `context_files`, `doc_generated` and `Templates` whenever they hold a file (`Temp/` is always erased; `Templates` was missing until 2026-10-09); unregisters `.flw` / `.fpmt`; removes shortcuts. An in-app update keeps the old `Uninstaller.exe`; v1.92.2 and later packages also deliver its replacement during update.

---

## 17. Privacy, Secrets & Release Scrubbing

**What counts as private data**: Angela's emails, phone numbers, legal-name variants, messaging handles, API keys/tokens/secrets, private keys — supplied at runtime (never hardcoded) via `--targets-file`, `--target`, env `CHECK_PRIVATE_DATA_TARGETS`, or the gitignored `.private_targets.json` default. Her display name and `@angelahack1` are explicitly KEPT everywhere.

- **`check_private_data.py`** ("god-of-gods auditor") scans a local tree and/or cloned remote across layers: plain text (utf-8/16/latin-1), raw bytes/hex, a fuzzy "homomorphic" layer (base64/base32/hex/url-encode/rot13/reversed/leetspeak variants, accent-insensitive), steganography (carved strings, trailing-after-EOF, EXIF, LSB bit-planes), filesystem/process forensics, optional LLM deep-review via Ollama (`--no-llm` skips). Also pattern-scans structural secrets (PEM/OpenSSH/PuTTY keys, AWS/Google/Slack/OpenRouter `sk-or-v1-…`, bearer tokens, JWTs, high-entropy base64). Writes `private_data_audit_report.json`. Exit codes: 0 clean / 1 findings / 2 no targets. Runs as the **verification gate** inside `build_complete_public_release.py` and manually on demand. Tests: `test_check_private_data.py` (100+ cases).
- **`test_private_data_guard.py`** — GIT-HISTORY INTEGRITY GUARD (root commit SHA immutable, commit count only grows, required tags exist, forward-only scrub holds) + GLOBAL BANNER GUARD.
- **`test_author_banner.py`** — every `.py`/`.js`/`.css`/`.mjs` must carry the author banner (`19.1).
- **GitHub workflow** `.github/workflows/name-guard.yml` — the only CI: auto-scrubs a disallowed name across all branches (push/PR/15-min cron), opens an issue when it fires. There is no build/test CI — nightly quality runs are a separate local automation.
- **Secrets hygiene in the working tree**: `config.json` ships with `<KEY goes here>` placeholders; real keys live in `data.keys` (gitignored KEY=VALUE vault), `open_router.key`, env vars; `regen_secrets.py --mode keyed|push-able` toggles them across `config.json` + 6 agent `config.yaml`s (telegrammer, whatsapper, teletlamatini, emailer, recmailer, discoverer) — YAML edited line-by-line to preserve comments, atomic writes. Gitignored: `*.key`, `data.keys`, `.private_targets.json`, `private_data_audit_report.json`, `contacts*.json`, `external_mcps.json`, `_version.py`, `db.sqlite3`, `/python/`, `/Temp/`, `/Templates/`, `Go/`, pools, runtime state.
- ⚠️ **OPEN ISSUE to tell Angela about (found 2026-07-22): `Tlamatini/agent/external_mcps.json` in the working tree currently contains live-looking tokens (a GitHub PAT and a Snyk UAT key).** The file is gitignored as user state, but the local copy should be rotated/emptied; do not propagate its contents anywhere (builds already sanitize it).

---

## 18. Testing & Lint

### ⛔ MANDATORY DIRECTIVE — FORBIDDEN HEADLESS TESTS (Angela, 2026-07-07)
**HEADLESS / INVISIBLE AUTOMATED TESTS ARE FORBIDDEN. EVERY automated test MUST run VISIBLE — a HEADED browser (Playwright `headless=False`, real Chrome preferred) on Angela's REAL desktop, so she can SEE every step live.** Hard, non-negotiable, forever.

- Never pass `--headless` (the chat-test harness flag is disabled — it refuses).
- Drive the **real Tlamatini chat GUI** (`http://127.0.0.1:8000/agent/agent/`) — never fake or bypass the UI.
- Run in a **visible foreground window**; never a hidden/detached/background job.
- Verify each step with a **FULL-SCREEN screenshot** (entire desktop, taskbar clock visible); one photo per test + a live `SUMMARY.html`.
- **NEVER LIE**: a stale chat-history scrape, a transient self-healing "🔁 Tactic #…" status, or a timed-out answer must NEVER be recorded as a pass. Clear chat history per test, re-assert Multi-Turn ON at every send, reject already-seen answers.
- If a test cannot be made visible, **do NOT run it — tell Angela**.
- Reference runner: `.claude/skills/tlamatini-daily-chat-test/harness/` (the daily visible-Chrome regression; pinned toggles: Multi-Turn ON; ACPX/Ask-Execs/Exec-Report/Internet OFF).

### Test inventory & commands
- **Django unit/integration** (Django-unittest style; pytest is installed but there is NO pytest config — natural runner is Django's): `cd Tlamatini && python manage.py test agent` — `agent/tests.py` (7,452 lines) + 89 `agent/test_*.py` files (cancellation, flow contracts, django-port matrix, external-MCP, per-agent imports, frontend mutable state, **WAL backup/restore** — `test_db_backup_restore_wal.py`, runnable standalone via `agent/run_db_wal_tests.ps1`, …).
- **Repo-root guards** (plain unittest, no Django): `python -m unittest test_author_banner` · `python -m unittest test_check_private_data` · `python -m unittest test_private_data_guard`.
- **E2E** (`Tlamatini/tests_e2e/`, 7 headed Playwright suites incl. `test_db_backup_set_visible.py` for the WAL-safe Backup/Set-DB dialogs; root `Tests/`, `AuxTests/`): run as plain scripts against a LIVE server — `python Tlamatini/tests_e2e/test_create_flow_visual.py` (env `TLAMATINI_USER`/`TLAMATINI_PASS`, `BASE_URL` default `http://127.0.0.1:8000`). Not pytest-collected.
- **Lint**: `python -m ruff check` (Ruff 0.14.x is a REQUIRED runtime gate — Pythonxer shells it before running any script; never unpin) · `npm run lint` / `lint:fix`.

---

## 19. Coding Conventions & Critical Rules

1. **Author banner on every source file** — every `.py`/`.js`/`.css`/`.mjs` must contain the `Tlamatini Author Banner` block naming `Angela López Mendoza` (copy it from any existing file; `_version.py` exempt). Enforced by `test_author_banner.py`. The About window names `ANGELA LÓPEZ MENDOZA` in caps; `agent/Tlamatini.md` names her. Never remove banners; release builders scrub other data automatically.
2. **Reloader gates** — never start the MCP servers or any singleton thread unconditionally in `apps.py`: gate on command (`runserver`/`startserver`/`daphne`/`asgi`) + `RUN_MAIN == 'true'` under the reloader + a `global_state` flag (`apps.py`). Duplicate binds → `WinError 10048`.
3. **Port config** — never hardcode 8000; honor `config.json:django_port` through `manage.py`'s fail-open helpers; an explicit CLI port always wins (`5).
4. **Temp & Templates policy (prompt.pmt Rules 15/16)** — EVERY transient file lives under `<app-root>/Temp` (`TLAMATINI_TEMP`; pinned by `manage.py::_enforce_app_temp_dir()` + `settings.py::_pin_temp_directory()`; resolver `agent/path_guard.py`). Nothing leaks to `C:\Temp` or `%TEMP%`. Firmware/engine project scaffolds (STM32er/ESP32er/Arduiner/Unrealer) default to `<app-root>/Templates` (`TLAMATINI_TEMPLATES`) unless the user names another path. Temp-creating agents carry an explicit module-top `if os.environ.get('TLAMATINI_TEMP')…` guard — an `if`-block, never a top-level `def` (trips ruff E402). New scratch-writing code routes through `<app>/Temp`.
5. **Fail-open everywhere** — optional subsystems (MCP, ACPX, skills, GPU perf, discovery) must log-and-continue, never block Django startup.
6. **Frozen/source duality** — every path resolution must handle both `getattr(sys, 'frozen', False)` (exe dir / `_MEIPASS`) and source mode. Use `path_guard.py` / `config_loader.py` helpers; never hand-roll `__file__` math that breaks frozen.
7. **CRLF line endings** — most Python/JS files are CRLF; match the existing file's style when editing. (This KIMI.md is LF-normalized.)
8. **Prompt contract** (`agent/prompt.pmt`) — code blocks use `BEGIN-CODE<<<FILENAME>>>` / `END-CODE` (NOT markdown fences); tables are HTML; answers end with `END-RESPONSE`.
9. **Prompt table** — append-only `idPrompt` + `sort_rank` discipline (`6); every wrapped agent ships a catalog demo prompt (`14.3).
10. **No git-history rewrites** — see the ⛔ guard at the top of this file. Sensitive data is removed only by new forward commits.
11. **Version** — git tags only; `_version.py` is generated, never committed, never hand-edited (`16.3).
12. **Secrets** — placeholders in the tree; real values via `data.keys` + `regen_secrets.py` (`17). Never commit real keys; never print key values in chat/logs.
13. **Chat runs isolation** — chat-launched agents run from `agents/_chat_runs_/`; flows from `agents/pools/`; both cleaned on boot and reaped on shutdown (`21).
14. **Dogfooding** — use Tlamatini's own agents/skills/tools for the work (`26.2).
15. **New console-spawning tool** → add it to `_PROCESS_SPAWNING_TOOL_NAMES` in `mcp_agent.py`, or rely on Tier-2 sweep (`21).
16. **New rebuild/release asset** (agent, file, dependency, migration, static asset) → it must flow into ALL carriers: `build.py` copy lists, `copy_source_assets.py` snapshot, `apply_update.ps1` handling. The `.claude` skills `tlamatini-self-modify-inclusion` / `tlamatini-self-update-inclusion` own these audits.

## 20. Known Hardcoded Assumptions & Pitfalls

Hardcoded assumptions (know before changing these subsystems):

1. `factory.py` recognizes only `System-Metrics` and `Files-Search` **by Mcp description string**.
2. The frontend MCP dialog is hardcoded for exactly two checkboxes; Tool UI is dynamic, MCP UI is not.
3. `get_mcp_tools()` returns LangChain tools, NOT MCP services (`9).
4. `ask_rag()` does not fetch MCP data itself; Files-Search main path uses `FileSearchRAGChain`, not `mcp_files_search_client.py`; `mcp_files_search_client_uri` in config is unused by the main chain; `FileSearchRAGChain` falls back to `localhost:50051`.
5. Tool status keys (`tool_<name>_status`) are handwritten and can drift.
6. `mcpContent` is stored as string, not boolean.
7. `tlamatini.log` is **truncated on every server start** (mode `'w'`), no rotation — copy it before restarting if you need history.
8. The web port is configurable (`django_port`, `5); still genuinely hardcoded: direct `daphne`/`uvicorn` launches, `:8765`/`:50051` helpers, TeleTlamatini's `tlamatini.base_url`.
9. Carried-Python media libs: Recorder/Camcorder/AudioPlayer/VideoPlayer/Whisperer run under the CARRIED Python (`<install>/python`), NOT the frozen exe — numpy + cv2 must exist in BOTH Pythons; `build.py` aborts otherwise. A dep pinned in `requirements.txt` but missing from the carried Python crashes the pool agent at runtime.
10. Frontend `let`-not-`const` for cross-file mutable globals (`15, const-poison).
Historical inventory, verified 2026-10-23: **86 agents, 67 wrapped chat agents,
111 built-in Multi-Turn tools, 29 runtime skills, 221 migrations, 64 JS modules
and 29 CSS files**. The JS/CSS added since v1.78.0 implement the Markdown canvas, the shared theme and the file-drop router. Historical
counts below remain dated to their original inspections.



11. Use the inventory in `1, verified on 2026-12-12. Count dynamic `ext__*` tools separately and preserve dated release records.
12. **The self-knowledge is a SWITCH (2026-10-03), and dev mode always has it.** `rag/config.self_modify_available()` is True for every source run of this checkout and for a frozen `--self-modify` build only; the chat toolbar's **Self-modify** box is rendered only then. ON (the default) sends Tlamatini.md (~115K chars) with every request that can hold it; OFF and "locked OFF" (a model that cannot hold it) send one honest line instead. A test that compares prompt TEXT must say which it wants (`_build_system_prompt(…, self_knowledge=True/False)`), and a test that runs `fit_request` should `compact_mode.reset_cache()` — the verdict is process-wide. ⚠️ Compact mode's STRICT check is measured WITHOUT the self-knowledge; keep it that way (`7.9).
13. **`build.py` ERASES `Tlamatini/db.sqlite3` and wipes `dist/` before it builds** (and removes `dist/` again after it writes `pkg.zip`). The dev database holds the chat history and the test account, and `dist/` holds release zips — never run a build just to "check the frozen mode"; frozen behaviour is unit-tested by rendering the real view under a patched `sys.frozen` (`test_self_modify_switch.FrozenPageTests`). Ask Angela before any real build.

Common pitfalls (deduplicated; the dated fix contracts live in `docs/claude/recent-fixes.md`):

- **Do NOT revert** these deliberate designs: full-surface Multi-Turn binding (`8); native Win32 context-dir picker (`15); canvas two-layer DOM + no upper position clamp (`12.3); `save_message`-before-exec-report ordering (`12.6); reloader gates (`19.2); fail-open port resolution (`5); Ask-Execs payload-whitelist flags (`8); the oneshot-prompt path in ACPX runtime (Windows CLI quoting); the `subprocess.Popen` monkey-patch seatbelt in pool agents (`21).
- **Payload-rebuild whitelist**: per-request flags (`ask_execs_enabled`, `exec_report_enabled`, `conversation_user_id`, …) must survive `UnifiedAgentChain.invoke`'s payload rebuild — a classic drop-on-rebuild bug class.
- **Playwright in async**: browser automation in the consumer path must run off the event loop (sync Playwright in async context deadlocks).
- **Pythonxer always triggers downstream** after a passing gate — do not "optimize" it into conditional triggering.
- **Adding a wrapped chat-agent tool** means BOTH a `WRAPPED_CHAT_AGENT_SPECS` entry AND the toggle/migration rows AND the catalog prompt — partial registration silently drops the tool from the surface.
- **`external_mcps.json` is preserved user state and a tracked build input** — never commit a keyed/private working copy. `regen_secrets.py --mode push-able` must replace secret values before a commit, while `build.py` generates the public two-default catalog and refuses live-looking credentials (`17).

## 21. Orphan-Process Cleanup (the `conhost.exe` reaper)

`agent/orphan_reaper.py` runs a **three-tier reaper** cleaning Windows `conhost.exe`/`openconsole.exe` companions and zombie descendants every console subprocess can leave behind (conhost inherits the parent EXE's icon — users were seeing "Tlamatini leaking processes" in Task Manager).

- **Tier 1** — `MultiTurnToolAgentExecutor._reap_after_tool()` after every Multi-Turn tool call in `_PROCESS_SPAWNING_TOOL_NAMES` plus every `chat_agent_*` and `acp_*` (and on the tool-exception path). Cheap path: zombie descendants of `os.getpid()` + console-host orphans. Silent; survivors accumulate for Tier 2.
- **Tier 2** — `AgentConsumer._tier2_orphan_sweep()` once per answer, AFTER the reply broadcasts (never delays the reply). Adds the agent-pool cmdline scan. Survivors of BOTH tiers are broadcast to the chat as a second `agent_message` listing `name + PID` for manual kill. Both tiers leave alone every agent that is still running and its children, also in another chat or in a flow.
- **Tier 3** — `AgentConfig.ready()` atexit/SIGINT/SIGBREAK full sweep; logs `--- [Tier-3 reaper] killed=… survivors=…` to `tlamatini.log`.

Companion hardening (prevention): spawn sites use `CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW | DETACHED_PROCESS` with stdio→DEVNULL; ACPX runtime adds `_windows_creationflags()` + `_kill_process_tree()` (psutil, terminate → wait 2 s → kill); **every pool-agent script installs a top-of-module `subprocess.Popen.__init__` monkey-patch (`_chg_guarded_init`) defaulting `creationflags` to `CREATE_NO_WINDOW`** unless the caller explicitly asked for a console — the seatbelt for future tools.

Safety contract: **the reaper must never raise into the caller** — every external call is try/except-wrapped, survivors are recorded not re-raised, a psutil-import failure degrades silently. A cleanup that crashes the chat path is worse than the orphans.

## 21b. The CONSOLE SHIELD — clicking the console must never freeze Tlamatini (2026-09-10)

Windows consoles ship with **QuickEdit Mode ON**: a click or drag inside the window puts the console into SELECTION mode and **`WriteConsoleW` stops returning**. It does not fail — it **BLOCKS** for as long as the selection is held, and ⚠️ **a block is not an exception**, so the `try/except` around the write could never catch it. That is why the symptom read as a *hang* rather than an error.

**The defect was wider than "the console pauses."** `_TeeStream.write()` used to write the **console FIRST** and `tlamatini.log` **SECOND**, so one mouse click froze the calling thread, **the log file itself** (the durable record hostage to the cosmetic one — which is why the log *also* stopped growing and made the freeze look total), and then every other thread as each reached the same line. Django, Channels, the Multi-Turn executor and every pool agent log — the whole application stopped, and users reasonably called it a crash.

**Two layered defences, deliberately opposite in scope:**

| | Mechanism | Where | Scope |
|---|---|---|---|
| 1 | **`console_quick_edit: false`** — clears `ENABLE_QUICK_EDIT_INPUT` and `ENABLE_MOUSE_INPUT` so a click cannot pause the window and Ctrl + wheel still changes its font size | `manage.py::_apply_console_quick_edit_policy()` | **FROZEN only** |
| 2 | **`_ConsoleWriter`** — the console becomes a sink that cannot apply backpressure: chunks go to a **bounded queue** (10,000) drained by **ONE daemon thread** | `manage.py::_ConsoleWriter` + `_TeeStream._CONSOLE_WRITER` | **BOTH modes** |

Defence 1 is what the user *sees* (the window keeps scrolling); defence 2 is what guarantees correctness and covers everything the flag cannot reach — a source run, **Windows Terminal** (which ignores QuickEdit but obeys the mouse bit), a stalled pipe, and anyone who sets the knob back to `true` to keep mouse-copy.

**Contracts (do NOT weaken):** the **log file is written BEFORE the console is queued** (reversing the sink order restores the bug in full) · `submit()` **never blocks and never raises** (hot path of every `print()`) · the queue drops the **OLDEST** chunk and **a drop is never silent** (screen *and* log) — **console chunks may be dropped, LOG LINES NEVER ARE** · ⚠️ **lock ordering is one-way** (`_LOG_LOCK` and `_cond` must never nest, or a console freeze becomes a **deadlock**) · ⚠️ **user tags stay on the CALLER's thread** (`_USER_TAG_HOOK` reads a **ContextVar**, so tagging on the drain thread would turn every `[a3]` into the drain thread's identity) · `close()` is **bounded at 2 s** so a held selection cannot keep the process alive · **fail-open everywhere**.

⚠️⚠️ **CTRL+C (`ENABLE_PROCESSED_INPUT`, 0x0001) is FORCED ON, VERIFIED, and ROLLED BACK on doubt.** It is a different bit from QuickEdit but shares the **same DWORD**, which is exactly how programs silently lose it — and losing it here also loses the SIGINT that runs `21's **Tier-3 orphan reaper** and the pool-directory cleanup. So the bit is OR-ed in explicitly (never merely preserved), the mode is **re-read after the write**, and if Ctrl+C did not survive the **original mode is restored verbatim** and QuickEdit is abandoned. QuickEdit and mouse input (`ENABLE_MOUSE_INPUT`, 0x0010) are the **only** bits that function may ever clear, and they go together: with QuickEdit off and mouse input on, the window gives Ctrl + wheel to the program and its font zoom is lost (fixed in v2.2.2). **Fail toward Ctrl+C, always.**

⚠️ **The knob is FROZEN-ONLY and the shield is NOT — do not "make them consistent."** Console mode belongs to the **console**, not the process: from source that console is the developer's own terminal and **outlives** Tlamatini, so clearing the flag would leave their shell unable to select text after the server exits (save-and-restore was rejected — a hard kill skips `atexit`). The shield is ungated because the freeze is **identical** in dev, where log text gets selected most.

**`console_quick_edit` SHIPS `false`; the CODE FALLBACK is `true`** — two deliberate defaults. It shipped `true` for one day and produced the exact hang-looking symptom it exists to remove (Angela: *"LOG MUST BE STILL INCREMENTING, I DONT CARE IF THE STUPID USER CANT COPY CONTENT FROM THE CONSOLE WINDOW"*). **Invisible correctness is indistinguishable from a hang.** Copy with **right-click ▸ Mark**. A missing/malformed key makes **no Windows API call at all**, so a broken config can never stop startup.

Coverage: `agent/test_console_shield.py` (**30 tests**). Contract: `docs/claude/architecture.md` → *The CONSOLE SHIELD*; audit record: `TlamatiniConsoleShieldByClaude.md`; dated entry: `docs/claude/recent-fixes.md` (2026-09-10).

---

## 22. Self-Knowledge & Self-Modification

- **Self-knowledge** — the LLM carries a first-person self-reference file, `agent/Tlamatini.md`, injected into `prompt.pmt`'s `<self_knowledge>` block at prompt-build time by `agent/rag/config.py` (covers every chain; brace-escaped; fails open). **Since 2026-08-08 it is GATED on `--self-modify`**: `build.py` ships it (via `--add-data` and as an install-root copy) only when the source tree ships, and at runtime the whole `<self_knowledge>` section is dropped in a not-self-able-modify build — ≈15.7k tokens saved per request. With `--self-modify` nothing changes. **Since 2026-10-03 dev (source) mode is ALWAYS self-able, and a toolbar *Self-modify* box — rendered ONLY where self-modify is possible — switches the self-knowledge on or off per request, locked OFF when the model cannot hold it** (`7.9).
- **Self-modification** — an OPTIONAL `TlamatiniSourceCode/` directory at the install root, generated fresh by `copy_source_assets.py` when `build.py --self-modify` is passed, holds her complete rebuildable source snapshot (all .py/.js/.css/.ps1/.pmt/.yaml/build scripts; media + jd-cli.jar omitted; secrets redacted to `<KEY goes here>`; ships `_SOURCE_SNAPSHOT_MANIFEST.json` + `_REBUILD_INSTRUCTIONS.md`). Present = a **self-able-modify** build (she can read/modify/rebuild her own `Tlamatini.exe`); absent = **not-self-able-modify**. A generation failure falls back to the legacy static copy. The `tlamatini-self-modify-inclusion` skill keeps the snapshot complete whenever new rebuild inputs appear.

## 23. How to Run

```bash
# From source (Python 3.12.10)
cd Tlamatini
python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
python Tlamatini/manage.py migrate
python Tlamatini/manage.py createsuperuser
python Tlamatini/manage.py runserver --noreload
# or: python Tlamatini/manage.py startserver   (custom command = runserver, reloader OFF)
# Open http://127.0.0.1:8000/  (root = login; chat UI at /agent/agent/)
```

- Plain `runserver` (reloader ON) also works since 2026-07-11 via the `RUN_MAIN` gate — auto-reload on edits is safe.
- Default credentials (installer builds): `user` / `changeme`.
- Port taken / `WinError 10013`? Set `django_port` in `config.json` (`5) — no rebuild needed.
- Ollama must be reachable at `ollama_base_url` with the configured models pulled; cloud Ollama models are the shipped defaults. **An active Ollama Pro plan — or higher (e.g. Max) — is a hard operating requirement for the complete experience** (README/BookOfTlamatini, re-redacted 2026-08-17): Multi-Turn loops, long agent runs, parallel vision calls and large project contexts burn cloud usage and concurrency far past the free tier. This is an independent technical requirement, not a promotion — XAIHT/Tlamatini is not sponsored by, affiliated with, or paid by Ollama.
- Frozen build: launch `Tlamatini.exe` (or the Start-menu shortcut / a `.flw` file) — browser opens at the configured port.

## 24. File Paths Quick Reference

| What | Path |
|---|---|
| Main config | `Tlamatini/agent/config.json` (frozen: next to `Tlamatini.exe`) |
| System prompt template | `Tlamatini/agent/prompt.pmt` |
| LLM self-knowledge | `Tlamatini/agent/Tlamatini.md` |
| App log (truncated each boot) | `Tlamatini/tlamatini.log` |
| Database (WAL mode) | `Tlamatini/db.sqlite3` (+ `-wal`/`-shm` sidecars; hot-swap: `Tlamatini/DB/ToLoad/`, `6) |
| Agent templates (88) | `Tlamatini/agent/agents/<name>/` |
| Flow session pools | `Tlamatini/agent/agents/pools/<session_id>/` |
| Chat-agent runtime copies | `Tlamatini/agent/agents/_chat_runs_/` |
| Skills packages (29) | `Tlamatini/agent/skills_pkg/<name>/SKILL.md` |
| Skill audit log | `~/.tlamatini/skill-audit/` |
| ACPX transcripts | `agent/acpx/session_store.py` FileSessionStore (NDJSON) |
| Transient scratch | `<app-root>/Temp/` (`TLAMATINI_TEMP`) |
| Project scaffolds | `<app-root>/Templates/` (`TLAMATINI_TEMPLATES`) |
| External-MCP catalog (user state) | `Tlamatini/agent/external_mcps.json` |
| Secrets vault (gitignored) | `<repo>/data.keys` |
| Release artifact | `<repo>/pkg.zip` → `dist/Tlamatini_Release_v<ver>/` |
| Companion-app registry key | `HKCU\Software\XAIHT\Tlamatini` |
| Agents manifest (companion apps) | `<agents_root>/_tlamatini_agents_manifest.json` |

Ports: `8000` web (default; `django_port`) · `8765` System-Metrics WS · `50051` Files-Search gRPC · `11434` Ollama · `5000` optional Kali bridge · `55557` Unreal MCP TCP · `9876` Blender MCP socket.

## 25. Deeper Documentation (consult-on-demand)

This file is self-contained for day-to-day work. For depth, read these on demand (Kimi: read them explicitly — there is no auto-import):

- **`docs/claude/recent-fixes.md`** — the dated "do NOT revert / keep these surfaces aligned" fix log. **Read it before modifying or reverting code in ACPX, Flow Compiler, planner, Exec Report, ACP canvas, wrapped chat-agent parsing, desktop-UI agents, STM32er bootstrap, `prompt.pmt`, `regen_secrets.py`, or logging filters.** Prepend new fix entries there.
- `docs/claude/architecture.md` — config, system prompt/identity, layers, app log, services, DB models.
- `docs/claude/multi-turn.md` — Multi-Turn internals, Step-by-Step, Ask Execs, self-healing, Create Flow.
- `docs/claude/exec-report.md` — Exec Report pipeline + ordering contract.
- `docs/claude/agents.md` — Agent Contract registry + agent lifecycle + FlowCreator/FlowHypervisor.
- `docs/claude/acpx.md` — ACPX transports, decision matrix ("when the user says ACPX").
- `docs/claude/mcp-tools.md` — adding MCPs/tools/skills; External-MCP client how-to.
- `docs/claude/frontend.md` — JS modules + Canvas DOM contract + Flow Compiler pipeline.
- `docs/claude/gotchas.md` — Claude API client, build/lint, versioning quick-map, work style.
- **`BookOfTlamatini.md`** — the master user manual + changelog (~457 KB; 10 parts + bonus chapters + appendices).
- `ACPX.md` — standalone ACPX guide ("complete guide for dummies" → internals → operator runbook).
- `VERSIONING.md` — the full SemVer contract.
- `agents_descriptions.md` — authoritative agent purpose text (drives UI tooltips; keep it in sync).
- `docs/companion-app-discovery.md` — FlowPills discovery contract.
- `Tlamatini/.agents/workflows/create_new_agent.md`, `Tlamatini/.mcps/create_new_mcp.md`, `Tlamatini/.skills/create_new_skill.md` — creation guides.
- `PIVOT_CHANGES.md` — append-only surgical change/rollback log.
- Dated design/proposal docs (informational): `Discoverier-new-agent.md`, `FirstFinalPlanToSpeedUp.md`, `surgical_improving_speed_of_Tlamatini_by_a_factor_of_3X.md`, `docs/stm32er_all_families_proposal.md`, `MessagingConnectorAssistant_Design.md`.

## 26. Kimi-Specific Notes & Dogfooding Directive

### 26.1 How this file works for Kimi
- Kimi has no `@`-import mechanism and no SessionStart hooks — **this file IS the session-start guidance**. Read it fully at the start of any Tlamatini task, then consult `25 files on demand.
- The `mcp__tlamatini__*` tools are available to Kimi whenever the root `tlamatini` MCP server (`.mcp.json`) is connected. In Kimi Work, tool schemas are lazy-loaded: call `select_tools` with the exact names before first use. Discovery tools: `mcp__tlamatini__tlamatini_list_agents`, `mcp__tlamatini__tlamatini_list_skills`, `mcp__tlamatini__tlamatini_read_skill`.

### 26.2 MANDATORY DIRECTIVE (Angela, 2026-06-14) — USE TLAMATINI'S OWN SKILLS/TOOLS/AGENTS
From the very start of a session, perform the work with **Tlamatini's OWN** agents, tools and skills — Executer, Pythonxer, File-Creator, Mover, Deleter, Playwrighter, Blenderer, the `mcp__tlamatini__*` wrapped tools, and the SKILL.md skills — NOT the assistant's built-in tools, to **dogfood** them on real work, surface their errors, and keep fixing them. If a Tlamatini tool lacks a capability, fix or extend that tool instead of falling back. The shell is only a launcher of last resort.

**Tool correspondence — Kimi built-in → the Tlamatini tool to use INSTEAD** (`mcp__tlamatini__*` prefix; `tlamatini_list_agents` enumerates every one):

| Kimi built-in | Use INSTEAD | Key params / notes |
|---|---|---|
| **Write** (create a file) | `file_creator` (File-Creator) | `file_path`, `content` (or `content_b64`); creates parent dirs |
| **Edit** (find/replace) | `editor` (Editor) | exact-unique `old_string`→`new_string`; `replace_all`; `*_b64` byte-exact channel |
| **Grep** (content search) | `grepper` (Grepper) | `pattern` (regex), `path`, `glob`, `case_insensitive`, `output_mode` |
| **Read** (exact bytes of a region) | `grepper` (Grepper) | `output_mode='lines'` + `start_line`/`end_line`; `line_numbers=false` also emits **`content_b64`** — DECODE it for a byte-exact Editor `old_string`. **No pattern needed.** Replaces `Read`/`cat`/`sed -n` |
| **Glob** (find files) | `globber` (Globber) | `pattern`, `path`, `sort_by`, `max_results` |
| **Bash** (shell command) | `executer` (Executer) | `script`; `non_blocking:true` to detach; `execute_forked_window:true` for a visible console |
| **Bash** (run Python) | `pythonxer` (Pythonxer) | inline Python behind the compile()+Ruff gate |
| browse a site / browser automation | `playwrighter` (Playwrighter) | `start_url` + `steps_json` (goto/click/fill/extract/screenshot) |
| move / copy a file | `mover` (Mover) | glob-capable |
| delete a file | `deleter` (Deleter) | glob-capable |
| git commands | `gitter` (Gitter) | `command='custom'` passes a raw git subcommand |
| web search | `googler` (Googler) | Manual operators in `query`; structured presets/fields and `links_only` file hunts on the visual/pool agent |
| audio/video/camera/mic, TTS/STT, firmware, 3D | the matching agent — `talker`, `whisperer`, `recorder`, `camcorder`, `audioplayer`, `videoplayer`, `stm32er`, `esp32er`, `arduiner`, `esphomer`, `blenderer`, `unrealer`, `kalier`, `windower`, `mouser`, `keyboarder`, `shoter`, … | no built-in equivalent exists — always the agent |

**Reading files — the `Read` exception is GONE (2026-09-14)**: there IS now a raw-read Tlamatini agent. Use **`grepper` with `output_mode='lines'`** — a verbatim slice of one file, NO pattern required, `start_line`/`end_line` 1-based inclusive (`0` = start/end), and `line_numbers=false` returns the exact text AND emits **`content_b64`** — decode that for a truly byte-exact Editor `old_string`, because the log channel rewrites newlines on Windows. The whole loop stays inside Tlamatini: Globber → Grepper(`content`) → Grepper(`lines`) → Editor. File-Interpreter/File-Extractor still interpret and unpack — different jobs. Kimi's **Read**, and any shell `cat`/`type`/`sed -n`, is no longer an acceptable fallback for reading a region.

**Transient-outage fallback (allowed, must be stated)**: if a `mcp__tlamatini__*` tool is briefly blocked and you already retried, you MAY fall back to the matching Kimi built-in to avoid stalling — but say so explicitly in your reply as an outage workaround, and switch back the instant the Tlamatini tool is reachable.

### 26.3 Visible agents & tests from Kimi
- Desktop/visible agents (headed Playwrighter, forked Executer/Pythonxer consoles, Shoter/Mouser/Keyboarder/Camcorder/VideoPlayer windows): when driven through `mcp__tlamatini__*` the Django server spawns them and they already render on Angela's desktop — **just call the MCP tool**. When launched via Kimi's own Bash, run them in the FOREGROUND (never background/detached) so the window is visible.
- The ⛔ headed-tests directive (`18) applies to Kimi unchanged: headed Playwright, foreground window, full-screen screenshots, never record a lie. If it cannot be made visible, do not run it — tell Angela.
- Kimi-specific operational hygiene: do not leave test/dev servers running in the background after a task; stop what you start.

---

*KIMI.md — historical inventory from 2026-10-23 against the October 23 source tree (86 agent templates / 67 wrapped `chat_agent_*` specs / 110 built-in Multi-Turn tools / 103 root `mcp__tlamatini__*` tools / 29 skills / 220 migrations / 64 JS modules / 29 CSS files). The 2026-08-23 sweep (v1.50.0) brought in: NetSpeed-Calculator, Googler's structured dork builder, plain-HTTP-first/two-tier resilience path, live harness, and tests, the WAL-safe `sqlite_copy.py` engine replacing `db_guard.py`, the Ollama-Pro-or-higher operating requirement, migration 0194's Deep-Internet-Research starter, the `adding-external-mcp` skill, and private contact synchronization. Sibling files: CLAUDE.md (Claude Code), GEMINI.md (Gemini CLI). Counts were verified from disk, manifest, and isolated live tool construction; when they drift again, re-verify from source — never copy from docs.*

*Partial refresh 2026-09-25: the reorganized chat navbar (Panels / Config), the ACP editor toolbar + zoom + edit lock, and the Prompt Flow Panel (`.fpmt`). The counts marked † in `1 were re-counted from disk that day; everything else still carries the 2026-08-23 verification.*

*Partial refresh 2026-10-03: Compact mode as a real toolbar switch (`7.8, 2026-10-02, shipped in `v1.75.0`) and the Self-modify switch (`7.9, 2026-10-03, on `main` right after the `v1.75.0` tag, `70aeeb87`); the current version was bumped to v1.75.0 the same day; the migration and JS-module counts marked ‡ in `1 were re-counted from disk that day.*

*Partial refresh 2026-10-08: v1.76.0 — the Model Brain (`7.10), the coloured console and its console-type check (`7.11), PDF refusals that say why (`7.12) and Compact verdicts that never re-measure (`7.8); the agent, wrapped-launcher, skill, migration, JS and CSS counts were re-counted from disk the same day (no tool was added since v1.75.0).*

*Partial refresh 2026-10-10: v1.78.0 — About ▸ Usage (migration 0213, `usage_dashboard.js` / `usage_dashboard.css`), the message box that shrinks when the avatar is undocked and Image-Interpreter's comma-separated image list; the counts were re-counted from disk the same day (89 agents, 29 skills, 213 migrations, 56 JS modules, 20 CSS files).*

*Partial refresh 2026-10-12: v1.82.0 — the setup windows (`setup_wizard.py` / `setup_recovery.py` / `setup_windows.py` / `setup_logging.py`), the Markdown canvas (`agent_page_markdown.js`, vendored Marked + DOMPurify), v1.80.0's GUI standardization (`ui_tokens.css` / `ui_shell.css` / `ui_splitters.css` / `ui_splitters.js`, `admin_theme.css`, `entry_pages.css`) and v1.79.0's Video-Analyzer web links; counts re-counted from disk the same day (89 agents, 29 skills, 213 migrations, 58 JS modules, 26 CSS files).*

*Partial refresh 2026-10-14: v1.83.0 — the page-wide file-drop router (`file_drop_router.js`), the docked avatar that follows both composer dividers (`63a62cc1`) and `91ff8453` (a wrongly worded image/video request is not a fatal analysis error); counts re-counted from disk the same day (89 agents, 29 skills, 213 migrations, 59 JS modules, 26 CSS files); the cache suffix then was `-avatar-center-1`.*

*Tlamatini — "one who knows". Created by Angela López Mendoza · @angelahack1 · XAIHT.*

## Desktop control and flow contracts — 2026-09-15

Mouser now resolves explicit physical, window and screenshot coordinates; Keyboarder binds Unicode/key delivery to a verified window; Shoter publishes capture geometry. `input_sent` is delivery evidence, not application success, and a failed or interrupted input segment must be observed before replay.

Parametrizer derives its parser registry from current contracts and validates complete typed mappings. FlowCreator selects from all 95 installed agents and validates the generated graph before publishing; FlowHypervisor separates execution, kill and observation relationships and uses current desktop receipts/timing. GUI-Manager remains design only.

See [configuration, examples and limitations](docs/desktop-input-and-flow-contracts.md), the [complete generated coverage inventory](docs/agent-coverage.md), and the [GUI-Manager design](docs/GUI-Manager-design.md).

## LaTeXer signature styles — 2026-09-15

LaTeXer has **30 opt-in styles across six families**, independent of its eight `template` structures. Discover them with `action: list_styles` (JSON catalogue in `response_body`, `status: listed`, `style_count: 30`; no TeX probe). Choose `style` explicitly; body prose never selects it. Examples include `baby_blush`, `cyberpunk`, `cosmic_nebula`, `circuit_board` and `quetzal_supernova`.

Use `scaffold_compile` for a styled PDF, or `create_file` / `create_from_template` for source. Fragment `compile` also accepts styles with `auto_preamble: true`; complete sources/projects retain their own preamble and refuse an explicit style. Empty/none/plain/default keeps legacy rendering. Controls are `subtitle`, `style_mode: screen|print`, `style_decoration: none|restrained|rich`, `style_cover` (boolean, default true), and six-digit `predominant_color`. Prefer `content_b64` / `input_text_b64` for complex LaTeX; metadata still needs LaTeX escaping.

`latexer_styles.py`, `latexer_artwork.py` and `latexer_design.py` are flat siblings of `latexer.py` and must travel with pool copies. Beamer uses a separate recipe. Structured results add `style`, `style_family`, `style_mode`, `style_count`; these describe design, while `status`/`success` describe the operation. Keep the existing repair/verdict contracts and shell-escape default. The [canonical guide](Tlamatini/agent/agents/latexer/STYLES.md) documents all IDs, helpers and verification: 483 automated tests and 132 fresh real builds passed on 2026-09-15.

## PPTXer styles and visibility — 2026-09-15

PPTXer has 36 named treatments: 24 automatic content treatments plus 12 explicit styles selected through `nuance` (for example, `blueprint`, `botanical`, or `swiss_editorial`). Empty `nuance` preserves automatic classification. Its 17 font pairings resolve against installed fonts; existing color, background, font, and density overrides remain available.

Measured fitting and continuation slides preserve complete long content, including the 256-character stress fields. Review `created_with_findings`; interpret `layout_clean` together with `ground_truth` and the audit confidence/measurement errors. Keep flat sibling modules with pool copies. Generated decks, renders, and galleries are ignored and regenerable; keep source, tests, and verifier scripts. The [canonical guide](Tlamatini/agent/agents/pptxer/STYLES.md) records the 126-test snapshot and the precise 151-slide native new-style verification scope.

## Central model configuration — current contract

Config → Models exposes **38 settings across six searchable categories** for core
services and **21 model-backed agents**. The complete key/default/YAML-path mapping,
API, troubleshooting and verification instructions live in
[Model configuration](docs/model_configuration.md). Talker model/voice, Whisperer
engine/local/cloud/cleanup models, Video-Analyzer's independent local audio model,
both vision pipelines, planning, documents, monitors and messaging are included.

New agent templates use quoted `"@config"`; missing fields also inherit. Literal
canvas/standalone YAML values remain overrides. Wrapped chat seeds global choices
before explicit tool arguments; standalone MCP resolves inherited template values
before invocation overrides. Save writes all 38 settings, preserves unrelated
config, and does not download models. Reconnect chat and reload/restart running
agents to apply choices. Credentials, URLs and external ACPX providers remain in
their existing configuration. Empty Whisperer cloud model means provider default;
empty LaTeXer repair model disables repair. Talker requires Orpheus-compatible
audio tokens; the SNAC decoder is an internal dependency.

Frozen web code imports the compiled registry; portable agents receive a refreshed
`agents/model_settings.py` resolved through `get_agents_root()`. Never form a loose
template path from a frozen service's synthetic `__file__`. Both modes honor
`CONFIG_PATH`; self-modification source is optional at runtime. The release gate
`check_agent_runtimes` prepares all templates, executes model loaders, refreshes
helpers/catalogs and runs a harmless File-Creator check before packaging. See
[dated execution evidence](docs/model-configuration-verification.md).

## Image/video error reporting and recovery (2026-09-26)

Image/video model failures accumulate in one shared, themed, non-modal fatal-error dialog with an audible notification. Tlamatini keeps running: preserve its retry/tactic ladder, cancellation controls and configured flow recovery routes. Keep the configured model identities; never report a surviving observer or raw concatenation as successful analysis. Dismiss hides the dialog while retaining its history; new failures reopen it. See [the shared behavior and verification contract](docs/visual-analysis-errors.md).

*Prompt Flow documentation refresh 2026-10-03: separate User Input and static User Commentary, no internal scrolling, version 2 compatibility and nine visible checks. Shipped in v1.76.0.*


## Windows flow-file lifecycle — 2026-10-04, shipped in `v1.76.0`

Both `.flw` agent flows and `.fpmt` prompting flows now have Windows registration, repair, removal, status and Default Apps handling. Explorer/source command-line opening validates a bounded snapshot, reuses a matching running server before database startup, and returns through login to the correct editor without execution. Main-chat Open/drop routes both formats into separate editor tabs while preserving the chat document. The historical `.flw` installer wrappers cover both types for old installer/uninstaller binaries; independent management uses `flow_file_associations.ps1 -Extensions`. Never erase UserChoice or another application’s Open With entries. Update Repair respects explicit unregistration and installation ownership. See [Windows flow files](docs/windows-flow-files.md). Cache suffix at that change: `-flow-file-opening-2`. Committed to `main` on 2026-10-04. The October 4 local release-validation campaign also rebuilds isolated frozen artifacts; its dated evidence distinguishes build completion from runtime acceptance.


### Current PQC contract

The unhyphenated agents are distinct from the three legacy Kyber agents. See [post-quantum-agents.md](docs/post-quantum-agents.md).
