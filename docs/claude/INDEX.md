<!--
═══════════════════════════════════════════════════════════════════
  ✦  T L A M A T I N I  ✦   —   "one who knows"
  Created by  Angela López Mendoza   ·   @angelahack1
  Developer · Architect · Creator of Tlamatini
  Tlamatini Author Banner — do not remove (Angela's name is kept in every build)
═══════════════════════════════════════════════════════════════════
-->
# docs/claude/ — Tlamatini AI-Assistant Docs Index

> Latest released version: **[v2.5.3](../changes/2027-01-02-v2.5.3.md)**.

## v2.5.3 — Tlamatini knows Tlachihuani 1.15.1

Ask Tlamatini about Tlachihuani and she answers with the current steps: how to erase the files of a download after a review in XT, how to keep up to eight xaiht.org accounts connected on one PC, and how to update Tlachihuani. The guides travel inside Tlamatini, and the 2.5.3 download includes them. [Release notes](../changes/2027-01-02-v2.5.3.md)

## v2.5.2 — Work that is still going on is never cut

A copy, a build or a download can take hours or days. Tlamatini stops a program only when its limit has passed and it has done no work for three minutes. A limit that you name in the chat is exact. While she waits for an agent, a line at the bottom of the chat says who is working and for how long. An endless program, such as `ping -t`, stops only with Cancel or Stop. [Release notes](../changes/2027-01-01-v2.5.2.md)

## v2.5.1 — When the time is over, the program stops

When an agent runs a program and its time limit is reached, Tlamatini now stops that program and everything it started, also in its own window. Three general limits in `config.json` serve all the agents: `command_timeout_seconds` (24 hours), `quick_task_timeout_seconds` (5 minutes) and `long_task_timeout_seconds` (30 minutes). To use another limit once, name it in the chat or set it on the agent in your flow. [Release notes](../changes/2026-12-31-v2.5.1.md)

## Companion guides and file erasure

Keep both sets of controller guides and the bundled catalog aligned with [Tlachihuani 1.15.1](https://github.com/XAIHT/Tlachihuani/blob/v1.15.1/docs/releases/v1.15.1.md). **Remove record** keeps the files. For **Erase files…**, [review each copy in XT](../torrenter.md#file-erasure). Only the person at the PC can approve the list. Use the recorded delivery folder, including `content_generated`. A receipt ID alone does not confirm erasure.

## v2.5.0 — Tlachihuani-Controller knows and works Tlachihuani

Ask Tlamatini how to connect your phone, make a hand sign or write a flow pill. The new agent Tlachihuani-Controller answers from Tlachihuani's own guides, with the real button names, and does the steps that a program may do. It works in the chat, in Compact mode and in your flows. With Ask Execs off, she never asks for permission in the chat. [Release notes](../changes/2026-12-29-v2.5.0.md)

## v2.4.1 — She works her own page in every mode

Tlamatini can now work her own chat page with every checkbox off, also when you talk to her in Voice Mode. She no longer says that she needs Multi-Turn for it, and she corrects herself if she says that something is done before it is. [Release notes](../changes/2026-12-27-v2.4.1.md)

## v2.4.0 — Tlamatini-Controller works the chat page

Ask Tlamatini in your own words to tick a box, open a menu, read your Usage or choose a model. The new agent Tlamatini-Controller does it on the page and checks the result. It works with Multi-Turn on or off, in Compact mode and in your flows. [Release notes](../changes/2026-12-27-v2.4.0.md)

## v2.3.2 — She waits until the agent finishes

Tlamatini now waits for an agent until it finishes. If the agent shows no sign of life for three minutes, she stops waiting and tells you; you can change that limit in `config.json`. A green row in the Exec Report now means the work was done, and an agent that has not ended reads RUNNING or STOPPED. [Release notes](../changes/2026-12-27-v2.3.2.md)

## v2.3.1 — Compact mode uses the agents you ticked

In Compact mode, a small model could answer that it can't do something although you had ticked the right agent. Tlamatini now names each ticked agent to the model and, if it still refuses, asks it once more to use the right one. [Release notes](../changes/2026-12-27-v2.3.1.md)

## v2.3.0 — Each account keeps its own interface

Close Tlamatini and open it again: the chat, the Agentic Control Panel and the Prompt Flow Panel look the way each account left them, from the dividers and the avatar to the toolbar boxes and the Live Editor & Terminater settings. The Reset entries in each panel's view menu, or installing Tlamatini again, return them to the defaults. [Release notes](../changes/2026-12-22-v2.3.0.md)

## v2.2.2 — Console font zoom with Ctrl and the mouse wheel

Ctrl + mouse wheel, or Ctrl + two fingers on the touchpad, changes the font size of Tlamatini's console again, including in Windows Terminal. Clicking or selecting text there does not pause the log or the application. [Release notes](../changes/2026-12-19-v2.2.2.md)

## v2.2.1 — Desktop shortcuts that open Tlamatini directly

The installer's Desktop and install-folder shortcuts now open Tlamatini.exe directly instead of going through conhost.exe. They are also created on locked-down computers where PowerShell runs in Constrained Language Mode. Reinstall with the new Installer, or recreate the shortcuts, to get them. [Release notes](../changes/2026-12-17-v2.2.1.md)

## v2.2.0 — Board selection and firmware verification

Choose the board and framework before building. The four hardware agents report compilation, upload and device output separately. ESPHomer keeps credentials in a local secrets file by default. [Hardware guide](../firmware-development.md) · [Release notes](../changes/2026-12-14-v2.2.0.md)

## v2.1.1 — Updated assistant guide

The guide Tlamatini uses to describe her tools distinguishes **93 workflow agents** from **131 prompt cards**. It corrects menu and file paths, time limits and the explanation of Ask Execs approvals. [Release notes](../changes/2026-12-13-v2.1.1.md)

## v2.1.0 — How Tlamatini distinguishes voice from text

Tlamatini recognizes messages from **Mic** and **Talk** as voice input. Type the same question and she receives it as text. Each correction has its own source. Spoken replies are independent, and the source label stays out of history and searches. See the [Voice Mode guide](../voice-mode.md) and [release notes](../changes/2026-12-12-v2.1.0.md).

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
half-said. See [Voice Mode](../voice-mode.md) and the
[v1.105.1 release record](../changes/2026-12-09-v1.105.1.md).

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
folder. See [Voice Mode](../voice-mode.md), [Setup windows](../setup-wizards.md) and the
[v1.105.0 release record](../changes/2026-12-07-v1.105.0.md).

## Carried from v1.103.0 — The Steer button: steer her from the message box

While a chat request runs, the message box stays open and a **Steer** button (**Guiar** in
the Spanish edition) stands beside Cancel. It shows only while she works, is dimmed while the
box is empty (a click then shows a hint and sends nothing), and a click does exactly what
Enter does: `chat_steering.js` (`syncSteerButton()`, `steerFromButton()`) sends the words
through the same `sendFromInput()`, so a stop word still cancels and Cancel keeps its place,
label and confirmation. A lost connection hides it (`applyDisconnectedSocketUi()` closes the
composer). See [Steering](../steering.md) and the
[v1.103.0 release record](../changes/2026-12-06-v1.103.0.md).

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
[Voice Mode](../voice-mode.md) and the
[v1.102.0-beta.1 release record](../changes/2026-12-05-v1.102.0-beta.1.md).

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
See [Voice Mode](../voice-mode.md) and the
[v1.101.0 release record](../changes/2026-12-03-v1.101.0.md).

## Carried from v1.100.0 — Steering and Voice Mode answers sentence by sentence

While a chat request runs, the message box stays open: Enter queues a steer in
`agent/steering.py`, and the Multi-Turn executor reads it at its next step (see
[Steering](../steering.md)). In Voice Mode with Multi-Turn off, a spoken turn takes the
conversation lane (`agent/voice_brain.py`): the answer streams through
`agent/voice_speakable.py` (sentence chunker and speakable sanitizer) to the resident
Mouth (`agents/talker/voice_mouth_worker.py`), which speaks each sentence with Kokoro on
the graphics card, else Supertonic on the processor; otherwise the page uses the browser
voice. Speech frames reach the page over `/ws/voice-mode/` and play through Web Audio.
Installed builds speak with the browser voice until the voice files are packaged. With
Multi-Turn on, a spoken turn still runs the full chain. See [Voice Mode](../voice-mode.md)
and the [v1.100.0 release record](../changes/2026-12-01-v1.100.0.md).

## Carried from v1.99.0 — Voice Mode, hosted onboarding and canonical tool names

**Talk** (between Mic and Send, or Ctrl+Alt+V) runs a hands-free conversation over
`/ws/voice-mode/`: the browser streams 16 kHz frames only on the user's turn, the
resident carried-Python Ear (`agents/whisperer/voice_ear_worker.py`: Silero VAD and
faster-whisper) decides the end of the turn, and the words go through the ordinary
chat form, never a second send path. The web process imports no speech library and
audio is never written to disk. The local Remote-Controller page leads with the
xaiht.org phone setup. The Multi-Turn executor resolves a short or case-variant tool
name to the bound tool before Ask Execs, the live-tutorial block, dedup and quotas
judge it. See [Voice Mode](../voice-mode.md) and the
[v1.99.0 release record](../changes/2026-11-30-v1.99.0.md).

## Phone conversations · 23 November documentation review

**xaiht.org → Tlamatini-RC** sends prompts to an explicitly approved, ready local
account through XT and Remote-Controller, retaining requests and answers across
reloads. The website does not launch applications or capture the phone microphone.
**Ask Execs is selective**: Monitor Netstat does not ask for approval. HTTPS protects
transport, but the website handles content; this route is not end-to-end or
post-quantum encrypted. A physical English-account phone prompt, reload and approval
display were confirmed; denial and cancellation remain pending. See the
[usage, limits and evidence](../changes/2026-11-23-hosted-remote-prompts.md).

## Carried from v1.96.1 — Voice Commands leaves the Catalog of Prompts

- The **Voice Commands** section leaves the Catalog of Prompts: the microphone button beside Send replaces it. Migration 0226 hides its two cards (prompts 121 and 122) without renumbering, and the catalog now opens with Getting Started.
- It carries the Tlamatini-RC work released as v1.94.0, v1.95.0 and v1.96.0: hosted remote control, approval sync and hardening. [Remote-Controller](../remote-controller.md).
- Talker's default model is `legraphista/Orpheus:latest`. [Full changes](../changes/2026-11-21-v1.96.1.md).

## Carried from v1.93.5 — Canvas selection, continuous voice and correct execution

- **Explain selection** uses the selected unsaved text captured when you click, preserves the chat draft and works with every checkbox combination, including Live editor off. A small selection does not require sending the whole file. [Canvas](../canvas-editing.md).
- Voice can continue when the window is covered or minimized. Browser speech retries interrupted chunks and can hand remaining text to Windows host playback. Stop and mute remain under your control. [Voice](../voice-playback.md).
- Executer returns when the outer command finishes even if a separately launched application remains open. Directly executed programs still wait for completion. [Fix and evidence](../changes/2026-11-12-executer-output-capture.md).
- Torrenter adds clearer sorting and progress; account creation and [allowed-directory queries](../available-directories.md) have defined routes. [Full changes and tests](../changes/2026-11-12-v1.93.5.md).

## Carried from v1.92.4 — Matching builds, explicit release identity and readable Markdown

The combined builder predicts both editions’ actual emitted version before building, pins one matching number, runs Private/Public pairs in parallel with `--self-modify`, and archives verified ZIPs by edition, type and minute. The application log identifies its embedded release type. Dependency setup stays in isolated, application-owned caches and stops safely when no healthy environment exists. Readable Markdown with occasional control characters opens without losing its original bytes; binary content is still refused. See the [1.92.4 release notes](../changes/2026-11-08-v1.92.4.md).

## Carried from v1.92.3 — Downloads, updates and build isolation

Torrenter adds account-owned downloads to chat and the Agentic Control Panel. Live Editor and Terminater accept up to 250 WPM. The updater carries the uninstaller and preserves the vault. Release builds lease the Python environment for their requirements fingerprint. See the [v1.92.3 release record](../changes/2026-11-01-v1.92.3.md).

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

See the [v1.91.1 release record](../changes/2026-10-27-v1.91.1.md).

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
See the [release record](../changes/2026-10-23-v1.91.0.md) and
[settings guide](../interaction-settings.md).

## Carried from v1.90.0 — editable canvas and Interactor


The v1.90.0 source line had **86 workflow agents, 67 wrapped chat agents, 110 built-in tools (21 direct/module + 67 wrapped + 12 ACPX/Skills + 10 supervisors), and 219 migrations** after migration 0219. Interactor added a module/tool, not an Agent. The annotated tag resolves to `ebc5c3b4` and its GitHub release was published on 2026-10-22. Later commits in that line carried the account wizard’s local Notifier checkpoints. This section preserves v1.90.0 history; current configuration and counts are described above. Dated source and frozen runs remain separate.

- **Editor:** `agent_page_editing.js` owns the CodeMirror document, dirty baseline, encoding and save snapshot. `agent_page_canvas.js` owns load/refresh generation and cancellation. Markdown Preview and Source share the buffer; HTML/SVG remain inert source; PDF saving copies the original PDF. Never read a hidden compatibility element instead of the editor.
- **Native files:** `canvas_file_views.py` and `native_dialogs.py` provide local Save As/read/save. Authentication, CSRF, loopback-only host access, account/session-bound capabilities and full revision checks prevent a browser name from becoming an arbitrary host path. Existing Windows replacement preserves metadata; DB backup/restore mechanics are unchanged.
- **Interactor:** `agent/interactor/` connects the synchronous tool loop to the browser through session-authenticated `ws/interactor/`. Server-issued tab identity travels through ContextVar; bounded commands and receipts verify document/revision and full buffer. Browser messages acknowledge/access/stop; they cannot request arbitrary host-path commands.
- **Tutor:** read fresh unsaved text, type a small segment, guide the next field and end mutations for the turn. Continue begins a fresh chat/read. Prepared choices match locally, with no per-key model call. User input and Stop win; hidden tabs pause with bounded recovery rather than repeating edits.
- **Carriage:** migration 0218 seeds the Tool/catalog rows; `tool_gate_table()` supplies binding, Compact selection and cost labels. The offline editor bundle, Interactor browser files, frozen imports and source/static inventories must travel together.
- **Intent:** password input is not ownership of every command; a wizard email field or DONE reply is not notification consent. Preserve genuine user-runs tutorials. The catalog wizard uses createsuperuser and therefore creates an administrative account.

Contracts and evidence: [v1.90.0](../changes/2026-10-22-v1.90.0.md), [Canvas editing](../canvas-editing.md), [Interactor](../interactor.md), [Account wizard](../user-creation-wizard.md). Source/frozen rendering tests do not certify a rebuilt installed executable.


> **Carried from v1.88.0 (tagged 2026-10-20):** [Terminater](../terminater.md) (workflow agent #86 and the Terminals area) and a private release that carries the builder's own data. Counts: 86 workflow agents, 67 wrapped chat agents, 109 built-in tools, 217 migrations. See the [v1.88.0 release record](../changes/2026-10-20-v1.88.0.md) and the change records [Terminater](../changes/2026-10-19-terminater.md) and [private-release data](../changes/2026-10-19-private-release-data.md).


- **[v1.88.0 release record](../changes/2026-10-20-v1.88.0.md)** — Terminater, the Terminals area, the data-bearing private release, release facts (tag `83e0cbe6`, work in `6e129563`), counts and evidence.
- **[v1.87.0 release record](../changes/2026-10-18-v1.87.0.md)** — the 85-agent catalog, the recoverable Uninstaller, the smaller payload.
- **[v1.85.0 release record](../changes/2026-10-16-v1.85.0.md)** — Refresh, Views/Reset, centered avatar, implementation matrix, current counts and dated evidence.
- **[Canvas document tabs](../canvas-editing.md)** — 32 independent documents, save/close guards across all tabs, explicit multi-document context snapshots, stale/update/remove behavior and browser shortcut limits.
- **[21 November multi-document verification](../changes/2026-11-21-canvas-document-tabs.md)** — actual native saves, PDF rendering, authenticated Interactor operations and separately scoped backend/model-substitution evidence.
- **[Interactor live editor tutor](../interactor.md)** — live-buffer reads, document listing/activation with revision checks, visible typing, learner handoff, local field completions and native saving.
- **[Canvas Refresh](../canvas-refresh.md)** — reread the active tab's original source, preserve other documents and explicitly update stale context after review.
- **[Terminater](../terminater.md)** — visible, user-supervised terminals (workflow agent #86, `chat_agent_terminater`, the Terminals area on three pages, the 8th Prompt Flow Panel operation): typing rules, actions, hub/WebSocket/loopback API, verdict words, carriage, the `check_terminater` build gate. *New in v1.88.0.*
- **[2026-10-19 Terminater record](../changes/2026-10-19-terminater.md)** and **[private-release data record](../changes/2026-10-19-private-release-data.md)** — what changed, defects found while validating, dated evidence and its limits; the private (keyed) release now carries every External MCP server of the install and the whole `data.keys`.


> **HEADLESS IS FORBIDDEN. ALL EXECUTION MUST BE VISIBLE.** Every automated test, command, diagnostic, script, build, agent, prompt and browser must run in a visible, forked foreground window on Angela's real desktop. Use visible CMD/PowerShell consoles and headed browsers (`headless=False`); keep output on screen and monitor live. No hidden/background execution, including CI or quick checks. If visibility cannot be confirmed, do not run. Mandatory policy: [visible execution](../../TestsVisiblesAndVisibleExecutionFromClaude2Codex.md).

> **Developer/product boundary (Angela, 2026-09-27):** these visibility requirements govern development and verification. They must not create extra windows, steal focus or expose internal diagnostics in the shipped UX. Direct chat dictation keeps status in chat and uses only Tlamatini's main console/log.

This directory holds the specialized onboarding documents that back the root `CLAUDE.md`. The root file imports each of these via `@docs/claude/<name>.md` so that every assistant session loads the full set automatically.

- **[Usage dashboard](../usage-dashboard.md)** — About → Usage, actual credits/refill, plan-sensitive layouts, rolling cloud versus local recorded activity, unavailable fields, refresh/privacy, packaging and 2026-10-10 source verification.

One-line descriptions:

- **[Whole-site appearance and resize sweep](../changes/2026-10-11-ui-sweep.md)** — complete HTML/resize inventory, shared theme ownership, visible 25–400% zoom and pane/dialog/commentary checks, source validation and local evidence.

- **[Setup windows](../setup-wizards.md)** — the shared Installer/Uninstaller window (`setup_wizard.py`), its recovery transaction (`setup_recovery.py`), Windows-state scope (`setup_windows.py`), logs, preservation contract and the dated visible campaign (2026-10-11/12, shipped in `v1.82.0`); research and primary sources in [setup-lifecycle-research.md](../setup-lifecycle-research.md).

- **[Markdown canvas](../markdown-canvas.md)** — `.md` / `.markdown` Preview/Source in the chat canvas, vendored Marked + DOMPurify, source-preserving Copy / Use as context / Save, packaging and 30/30 visible verification (2026-10-11, shipped in `v1.82.0`).

- **[../build-root-assets-verification.md](../build-root-assets-verification.md)** — shared required-file build carrier, missing voice-helper repair, update/rebuild inclusion checks and dated verification limits.

- **[../dependency-coverage-audit.md](../dependency-coverage-audit.md)** - whole-repository Python dependency coverage, required manifests, private ESPHome runtime boundary and visible regression checks.

- **[../chat-microphone-design.md](../chat-microphone-design.md)** — direct Whisperer chat dictation: user steps, Config → Mic automatic Send/editable draft choices, capture preferences, host microphone, windowless worker/main logging, gate/ASR/configuration, authenticated protocol, packaging, troubleshooting and dated verification.

- **[../visual-analysis-errors.md](../visual-analysis-errors.md)** — strict configured image/video models, accumulated themed errors, preserved retries/recovery routes, PDF context behavior and visible verification.

- **[../model_configuration.md](../model_configuration.md)** — all 38 model/engine/voice settings, 21 agent mappings, defaults, inheritance, API, compatibility, frozen/source paths and release checks.
- **[../model-configuration-verification.md](../model-configuration-verification.md)** — dated source/frozen/installed execution evidence and its limits.

- **architecture.md** — Configuration, system prompt & identity, **Compact mode** (`context_fitter.py`: every request fitted to the model's REAL window, 2026-10-01, `v1.74.0`; since 2026-10-02 (`v1.75.0`) a real toolbar **switch** — `compact_mode.py` + `CompactState` — that rewrites the real Configure rows, locks ON for a model that cannot hold everything activated, prices every row, and reads ONE gate list, `tools.tool_gate_table()`; since 2026-10-08 a model's verdict (`compact_mode.VERDICT_KINDS`) only updates the box and never re-measures), **Self-Knowledge & Self-Modification** (`Tlamatini.md` → `{self_knowledge}` injection, optional `TlamatiniSourceCode/` self-modify tree — generated fresh by `copy_source_assets.py` on `build.py --self-modify`, loaded-context priority) and **The Self-modify switch** (2026-10-03: a toolbar box rendered only where self-modify exists — always in a source run, a frozen build only with `--self-modify` — ON by default, locked OFF when the model cannot hold the self-knowledge document), the Five Layers of the system, application log (`tlamatini.log`), doc generation pipeline, **`agent/services/` layer** (response post-processing + agent contracts + flow compiler), database models. Also the **Prompt Flow Panel runtime** (separate WebSocket, per-run isolation, version 2 static notes and legacy input migration). Also the **binary-content guard for context loading** (`agent/rag/binary_guard.py`) — byte-level binary detection that drops binary files from the embedding chain and logs every omission as `--- [BINARY-GUARD]` in `tlamatini.log`. And **the REAL context gauge** (2026-09-28, `v1.72.1`): Ollama's own `prompt_eval_count` on the ring, the at-rest probe of the next request, and exact byte accounting in one-shot and Multi-Turn. And **chat history and the Drop button** (2026-09-30): the history the model reads is the `AgentMessage` table, re-read on every request, so dropping a card's row makes her forget it with no reconnect. And **the Model Brain** (2026-10-08, `v1.76.0`): every model's sampling, thinking level and `num_ctx` from formal sources (`model_brain.py` + `model_profiles.json`), the learned-profile cache, `BrainChatOllama`, and the sampler triple kept as the legacy set used only with `model_brain: off`. And **console colours and the console TYPE** (2026-10-08): the window is painted by level while `tlamatini.log` stays plain text, and startup logs which program draws the window.
- **multi-turn.md** — Multi-Turn mode, **waiting for an agent until it finishes or shows no sign of life** (v2.3.2), the **line in the chat that names the agent she waits for** (2026-12-31), **full-surface tool binding** (every enabled tool/agent/skill is bound — the fix for the starved-operator loop — plus the system-prompt + `keep_alive` cost trims), **Step-by-Step mode** (`step_by_step_enabled`, one-action-at-a-time runtime modifier), short follow-up message scoring, "Create Flow" pipeline (now backend-normalized via `/agent/flow_from_tool_calls/`), what a dropped message means for Multi-Turn (2026-09-30), **Multi-Turn on a small model** (with the Compact mode box ON it binds exactly the rows the user ticked; the self-knowledge document rides only while the Self-modify switch is ON and the model can hold it), the **Model Brain in the tool loop** (2026-10-08: `BrainChatOllama` hands a thinking model its own reasoning back between the tool calls of one answer; the self-healing watchdog stays), unified section format used by Parametrizer.
- **exec-report.md** — The Exec Report feature end-to-end: scope map, capture/render pipeline, strict ordering contract, styling, how to add a new agent to the report (capture is automatic for EVERY Multi-Turn agent since 2026-06-07), and the **deterministic verdict engine** `agent_verdict.py` whose ordered rules classify a CLOSED five-set status vocabulary from the agent's own `INI_SECTION` self-report, which OUTRANKS the process exit code. Diagnostic/work-completed rows are green; degraded/not-done/error rows are red; `test_status_vocabulary.py` prevents invented tokens and numeric-status regressions. Since v2.3.2 it also covers rows that follow their run to the end (RUNNING / STOPPED) and errors an agent only logged.
- **agents.md** — Backend Agent Contract registry (`agent/services/agent_contracts.py`), 8-step guide for creating a new workflow agent, naming convention transforms, agent lifecycle, connection fields, catalog of all 95 agent types (including PPTXer, PDFer, LaTeXer, NetSpeed-Calculator, and Googler's structured dork/file-discovery surface), FlowCreator AI skill, FlowHypervisor monitoring.
- **[Post-quantum files](../post-quantum-agents.md)** — KyberKeyGen, KyberEncryptor, KyberDecryptor, KyberSigner, KyberVerifSign and KyberCertIssuer. See the [stdio and chat names](../../TLAMATINI_MCP.md), [Parametrizer contracts](multi-turn.md), [Exec Report](exec-report.md) and [verification evidence](../verification/2026-12-11-post-quantum-agents.md).
- **acpx.md** — ACPX (Agent Communication Protocol eXtension): authoritative definition, the 14-agent registry with transport profiles, all 12 LLM-facing tools, canonical flows (spawn-and-go, multi-CLI relay, harvest-transcript, skill-routing), runtime drain mechanics, permission model, the **ACPX toolbar toggle** (per-request enable/disable via `agent.acpx.filter_acpx_tools()`, defaults to OFF), and the "when the user says ACPX" decision matrix. (Note: the **External MCP** supervisor tools are a separate surface — NOT ACPX tools, NOT gated by the ACPX checkbox — documented in `mcp-tools.md`.)
- **mcp-tools.md** — How to add a new MCP-backed context provider, a unified-agent tool (registered in `tools.tool_gate_table()`, the ONE gate list binding, Compact mode and the Configure-dialog prices read; while Compact mode is ON a gate with no Tool row reads OFF), a wrapped chat-agent tool, **OR** a Skill (`agent/skills_pkg/<name>/SKILL.md` driven by `SkillHarness`); the **External MCPs** config-driven universal MCP client (`external_mcp_manager.py` + sanitized/preserved `external_mcps.json`, 4 transports, 10 supervisor tools, private runtime provisioner, inactive Memory/Sequential-Thinking defaults, the "External ▸ MCPs" dialog + 4 endpoints, the bulletproof contract, MCP Doctor, the `adding-external-mcp` lifecycle skill, and the contrast vs `Mcp`-model checkboxes / ACPX / inline per-agent clients); plus the hardcoded-assumption warnings around `factory.py` and the MCP UI; plus the **ACPX-Skills navbar dropdown** (Browse / Configure / Diagnostics / Reload — admin surface for the 29 SKILL.md packages).
- **[Catalog of Prompts](../prompt-catalog.md)** covers the 136 visible tasks, field notation, exact-match updates and Playwright checks in Chrome.
- **frontend.md** — the shared site theme and the five pane dividers (`ui_tokens.css` / `ui_shell.css` / `ui_splitters.css` / `ui_splitters.js`, 2026-10-11, shipped in `v1.80.0`); the Markdown canvas (`agent_page_markdown.js`, shipped in `v1.82.0`); the page-wide file-drop router (`file_drop_router.js`, 2026-10-14) and the docked avatar that follows both composer dividers (2026-10-13), both shipped in `v1.83.0`; **About ▸ Usage** (`usage_dashboard.js`) and the message box that shrinks when the avatar is undocked (both 2026-10-10, shipped in `v1.78.0`); direct microphone UI and avatar handoff; the Copy + **Drop** buttons on every chat card (2026-09-30); the toolbar's **Compact mode** box (`model_capacity.js`), the per-row prices in the Configure dialogs (`compact_costs.js`) and the **Self-modify** box (`self_modify_switch.js`, rendered only where self-modify exists); the Model Brain's **Auto-tuning** dialog after Config ▸ Models ▸ Save (`model_brain_tuning.js`, 2026-10-08) and the PDF progress dialog's **Failed** step; all 59 JavaScript modules (25 chat + 15 ACP + 1 ACP entry + 15 shared + 1 welcome + 2 Prompt Flow Panel); the **chat navbar layout** (since 2026-09-25: **Panels** = Agentic Control Panel / Prompt Flow Panel / Admin Panel, and **Configure MCPs / Configure Agents** live in **Config**; the old MCPs / Agents / Admin menus are gone) and the one menu re-arm path `restoreMenuControlsAfterOperation()`; the **ACP flow-editor toolbar** (`acp-editor-tools.js`: Undo/Redo, Configure, Duplicate, Delete, Starters, Flow settings, zoom/Fit, agent search) and the edit lock `ACP.canEdit()`; the **Prompt Flow Panel** page (`.fpmt`, User Input/static User Commentary split, mixed-style floating editor and 5–95% Run output divider); the centralized dialog theme + dismissal policy (**since 2026-08-16 Escape dismisses EVERY dialog and means exactly what the titlebar ✕ means, while an outside click still never dismisses**; the dispatcher activates each dialog's own dismiss control, so Deny / resolve-false / scroll-unlock / sealed-updater-refusal all survive; `closeOnEscape: false` is a forbidden pattern, and the themed `tlmAlert` / `tlmConfirm` popups replace the last native `alert()` / `confirm()` calls); long-operation navigation locks; safe update-note rendering; chat and ACP modules; the **ACP Canvas DOM Contract** (now zoom-aware: every pointer delta is divided by `ACP.zoom`); and the shared Flow Compiler pipeline.
- **[../prompting-flow-designer.md](../prompting-flow-designer.md)** — *(NOT in this directory; consult-on-demand; ships to users beside the executable)* The **Prompt Flow Panel** user and maintainer guide: eight executable operations (seven prompting plus Terminater, on `main`), static User Commentary (inline rich text, a floating selection toolbar, all-border resizing, no configuration dialog and automatic containment without internal scrollbars), version 2 `.fpmt` files and version 1 User Input migration (and why `.pmt` stays with the system prompts), the 5–95% Run output divider with independent scrolling, shortcuts, playback/pause/stop semantics, per-run isolation, tests and release/self-modify carriage. Its filename keeps the first draft's name because `build.py`, `build_runtime_assets.py` and `copy_source_assets.py` reference that exact path.
- **gotchas.md** — Claude API client, build/packaging/linting commands, versioning quick-map, known hardcoded assumptions (items 22-38: a small model gets a COMPACT request; Compact mode rewrites the REAL Configure rows and a new built-in tool goes into `tools.tool_gate_table()`; the self-knowledge is a switch and dev mode always has it; `build.py` erases `db.sqlite3` and wipes `dist/`; the sampler keys are the legacy set and the stall clocks are gone; two accounts in one browser share one session cookie; a model's verdict never re-measures; the `v1.76.0` tag sits one commit before the Model Brain commit; Claude Code sets `NO_COLOR` and Windows Terminal is the default console; fixed chat lines are recognised by their words; an in-app update keeps the old `Uninstaller.exe`; the `v1.78.0` tag sits one commit before the Usage commit and its GitHub title still says v1.77.0; `v1.83.0` carries `91ff8453`, `63a62cc1` and `a2914019`, and no `v1.81.0` tag exists; one listener claims every dropped file; a registry read from a development console can differ from what an Explorer-launched process sees), roadmap of recommended new agents, work-style preferences for AI assistants. (The dated fix log that used to live here was split out into `recent-fixes.md` — see below.)
- **recent-fixes.md** — *(NOT auto-imported; consult-on-demand)* The chronological "Recent Fixes / Gotchas" log: dated "do NOT revert this / keep these surfaces aligned" contracts for ACPX, the Flow Compiler, the planner, the Exec Report pipeline, the ACP canvas, wrapped chat-agent parsing, the desktop-UI agents, `prompt.pmt`, `regen_secrets.py`, the logging filters, and more — newest first: **2026-10-16** (v1.85.0, Views/Reset and centered avatar), **2026-10-15** (canvas Refresh), **2026-10-14** (v1.83.0 released; one smart listener recognises every file dropped on any page), **2026-10-13** (the composer divider shrinks the docked avatar), **2026-10-12** (v1.82.0 published; the setup windows recover; a wrongly worded image/video request no longer raises the fatal dialog), **2026-10-11** (Markdown files open as a page; Video-Analyzer transcribes web links; the whole-site theme and resize sweep), **2026-10-10** (About ▸ Usage reports real balances; v1.78.0 published, the message box shrinks when the avatar is undocked, Image-Interpreter takes a comma-separated list), **2026-10-09** (first-person chat lines, the uninstaller keeps `Templates/`, the full v1.77.0 sweep), **2026-10-08** (the Model Brain replaces the stall timers; the console is coloured by level and knows its host; two chat pages on two models no longer ping-pong and a refused PDF says why; LaTeXer's `.DEGRADED.pdf` naming and region repair), **2026-10-07** (Mover preserves destinations; LaTeXer verifies the delivered PDF and reports layout overflow; the Windows access scripts include the real agent interpreters), **2026-10-05** (the uninstaller no longer fails on its own `Uninstaller.exe`; a time limit on the context sidecars' own Ollama calls), **2026-10-04** (graphical rich-text commentary, Run output resizing and the full documentation/PDF/PPTX refresh) and **2026-10-03** (the static User Commentary/User Input split, automatic containment without internal scrollbars, the four-stop-sequence limit and the Self-modify switch) and **2026-10-02** (the Compact mode switch, shipped in `v1.75.0`). It was split off `gotchas.md` (and removed from the `@`-import set) so every session's auto-loaded context stays lean. **Read it before modifying or reverting code in any of those subsystems**, and prepend new fix entries there.
- **`docs/external_mcp_bulletproof_architecture.md`** — *(NOT in this directory; NOT auto-imported; consult-on-demand)* The original design contract for the **External MCPs** universal client: 4 transports, lazy background connect, negative cache, and "never crash / never hang the chat build" invariants. Read it with `mcp-tools.md` and the 2026-08-15 section of `recent-fixes.md`, which extend the design to 10 supervisors, private runtimes, default seeding/tombstones, and public/private catalog separation.

- **[PPTXer styles and visibility](../../Tlamatini/agent/agents/pptxer/STYLES.md)** — Canonical guide for 36 named treatments, the 12 explicit styles, 17 font pairings, complete-text pagination, native audit interpretation, dated verification scope, reproduction commands, and disposable output cleanup.

- **[PDFer signature collection](../../Tlamatini/agent/agents/pdfer/STYLES.md)** — Canonical guide to 24 explicit styles in five families, the separate 20-theme semantic classifier, catalog mode, configuration precedence, vector artwork, output/audit fields, long-text handling and reproducible validation. Preview assets are optional ignored outputs. Integration details: `agents.md`, `architecture.md`, `multi-turn.md`, `exec-report.md`; dated evidence: `recent-fixes.md`.

- **[LaTeXer signature collection](../../Tlamatini/agent/agents/latexer/STYLES.md)** — Canonical guide for all 30 styles, six families, eight independent structures, engine-free discovery, screen/print and cover controls, LaTeX body helpers, output contract and real-engine verification. Integration details are in `agents.md`, `architecture.md`, `multi-turn.md`, `frontend.md` and `exec-report.md`; the 2026-09-15 entry in `recent-fixes.md` records the validation snapshot.

Read order when joining the project cold: root `CLAUDE.md` → `architecture.md` → `multi-turn.md` → `exec-report.md` → `agents.md` → `acpx.md` → `mcp-tools.md` → `frontend.md` → `gotchas.md`. Then consult `recent-fixes.md` on demand whenever you touch one of the subsystems it covers.

## Desktop control and flow contracts — 2026-09-15

Mouser now resolves explicit physical, window and screenshot coordinates; Keyboarder binds Unicode/key delivery to a verified window; Shoter publishes capture geometry. `input_sent` is delivery evidence, not application success, and a failed or interrupted input segment must be observed before replay.

Parametrizer derives its parser registry from current contracts and validates complete typed mappings. FlowCreator selects from all 95 installed agents and validates the generated graph before publishing; FlowHypervisor separates execution, kill and observation relationships and uses current desktop receipts/timing. GUI-Manager remains design only.

See [configuration, examples and limitations](../desktop-input-and-flow-contracts.md), the [complete generated coverage inventory](../agent-coverage.md), and the [GUI-Manager design](../GUI-Manager-design.md).

- **[Windows flow files](../windows-flow-files.md)** — `.flw` / `.fpmt` registration, repair, ownership-aware removal, Default Apps, source/frozen startup, authenticated file handoff, chat routing and visible validation (2026-10-04, shipped in `v1.76.0`).

- **[October 4 release validation](../changes/2026-10-04-release-validation.md)** — installation repair, owned-worker cleanup, source/frozen panel and agent checks, real model execution, package evidence and explicitly blocked cases.
