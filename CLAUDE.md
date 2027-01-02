<!--
═══════════════════════════════════════════════════════════════════
  ✦  T L A M A T I N I  ✦   —   "one who knows"
  Created by  Angela López Mendoza   ·   @angelahack1
  Developer · Architect · Creator of Tlamatini
  Tlamatini Author Banner — do not remove (Angela's name is kept in every build)
═══════════════════════════════════════════════════════════════════
-->
<!-- ==================================================================== -->
<!-- ===================  PRIVATE DATA GUARD: ON  ======================== -->
<!-- ==================================================================== -->

# ⛔ PRIVATE DATA GUARD — ABSOLUTE, NON-NEGOTIABLE, READ FIRST ⛔

> Latest released version: **[v2.5.3](docs/changes/2027-01-02-v2.5.3.md)**.

## Tlachihuani-Controller knows and works Tlachihuani

**Tlachihuani-Controller** (`agents/tlachihuani_controller/`, `chat_agent_tlachihuani_controller`) explains and controls Tlachihuani: XT, HandGI, Flow Pills, the phone connection and the services. Read the [guide](docs/tlachihuani-controller.md) before you change it.

- **One definition of the topic.** `tlachihuani_controller_tool.py` decides which messages are about Tlachihuani, for the chat, the voice lane, the one-shot check and Compact mode, where the tool appears only in those messages. It reads the user's own words, never a loaded document. Do not add a second word list.
- **Ask Execs decides.** With Ask Execs on, steps with protection `A` show Proceed and Deny (`exec_permission.ask_if_enabled`). With it off, nothing is asked. The tool asks by itself, only for those steps, so it is not in the Ask Execs allowlist. A sealed ticket carries the answer for those exact steps; a caller can never declare an approval.
- **Guides are code.** `knowledge/en` and `knowledge/es` name real buttons. When Tlachihuani changes, change the guides and `knowledge/catalog.json` in both editions.
- **It never handles a computer key or a password**, never gives herself access and never cuts the phone connection it is answering.
- Flow Pills may run it, so it is not in `TLAMATINI_ONLY_AGENTS`. Check it with `python manage.py check_tlachihuani_controller` and `scripts/tlachihuani_controller_visible.py`.

## Tlamatini-Controller works the chat page (2026-12-27)

**Tlamatini-Controller** (`agents/tlamatini_controller/`, `chat_agent_tlamatini_controller`) sets the toolbar checkboxes, opens the menus, reads Usage, chooses models and presses buttons in the real chat page. It works with Multi-Turn on or off, on the canvas, and in Compact mode. Read the [guide](docs/tlamatini-controller.md) before you change it.

- **One path for every step.** The agent sends a step to `controller_hub.py` over loopback HTTP; the hub passes it to the open page over `ws/tlamatini-controller/`; `tlamatini_controller.js` clicks the control and answers with what the page shows afterwards. A step without that answer is never reported as done.
- **Always available.** `compact_mode.ALWAYS_ON_TOOLS` / `ALWAYS_ON_AGENTS` and `get_mcp_tools` keep it bound whatever the Configure dialogs say.
- **In every mode, spoken or typed (v2.4.1).** The Voice Mode conversation lane (`voice_brain.py`) binds this ONE tool, and a page request reaches it with every checkbox off. `tlamatini_controller_tool.py` is the only place that decides what a page request is; do not copy its word lists. An answer that says "I can't" or "Done" when no step ran is sent back to the model (`_controller_nudge`, at most twice).
- **Only with Tlamatini.** The hub token lives in her process. An agent started without it answers `refused`. It is left out of the FlowPills manifest and of the stdio connector on purpose.
- **One thread, blocking.** The pool agent starts no threads and waits for each answer.
- **Adding a checkbox, menu entry or model slot:** the driver finds controls in the page, so a new one normally needs no code. Run `python manage.py check_tlamatini_controller` and `scripts/tlamatini_controller_visible.py` to confirm it.
- It never answers an Ask Execs prompt and never reads or writes a password or key field.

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

## Steering — type while she works (v1.100.0)

While a chat request runs, the message box stays open. Enter queues a message in the
account's `agent/steering.py` box: with Multi-Turn, `_read_steers()` hands it to the model at
the next step (and once more before the final answer); without Multi-Turn it runs as the next
request. A bare "stop" works like Cancel, and Cancel gives waiting words back. Phone requests
keep steering off (`RemoteConsumer.STEERING = False`). Keep the read card render-only, so
Cancel never turns into Send early, and run `collectstatic` after chat-script edits. See
[Steering](docs/steering.md) and the [change record](docs/changes/2026-12-01-steering.md).

Since v1.103.0 a **Steer** button (**Guiar** in Spanish) beside Cancel does exactly what Enter
does; it shows only while she works and is dimmed while the box is empty
(`chat_steering.js`: `syncSteerButton()`, `steerFromButton()`).

## Phone conversations · 23 November documentation review

**xaiht.org → Tlamatini-RC** sends prompts to an explicitly approved, ready local
account through XT and Remote-Controller, retaining requests and answers across
reloads. The website does not launch applications or capture the phone microphone.
**Ask Execs is selective**: Monitor Netstat does not ask for approval. HTTPS protects
transport, but the website handles content; this route is not end-to-end or
post-quantum encrypted. A physical English-account phone prompt, reload and approval
display were confirmed; denial and cancellation remain pending. See the
[usage, limits and evidence](docs/changes/2026-11-23-hosted-remote-prompts.md).

## Maintaining Canvas document tabs

Start with [the Canvas guide](docs/canvas-editing.md) and
[frontend architecture](docs/claude/frontend.md) before changing document loads,
context or tutoring. `agent_page_canvas_tabs.js` owns document identity and
explicit multi-document selection; the editor and PDF adapters retain each
tab's state. `canvas_documents_context.py` validates/commits the selected set
and serializes legacy context/reconnect work through the existing account lane.

Never turn all open tabs into RAG input, treat Save as a context update, or let
closing a tab silently remove a selected snapshot. Preserve the full receive
entry regression for control frames without a chat message; a helper-only test
would miss that failure. Carry the browser module/style and Python module through
runtime and source snapshots together. See [the exact evidence limits](docs/changes/2026-11-21-canvas-document-tabs.md).

## Remote-Controller integration · 13 November 2026

Angela explicitly authorized both main applications. Preserve English/Spanish
behavioral parity, immutable edition/account identities and Torrenter independence.
The local account page requires authentication, loopback, same-origin POST, CSRF
and the current password to enable access. Remote chat reuses AgentConsumer with
owned cancellation and exact-request execution consent; it must not borrow another
tab's broker or permit overlapping desktop/remote runs for one account. Keep the
internal native helper noninteractive and the ordinary main console intact.

Read [Remote-Controller](docs/remote-controller.md) for the source implementation,
module/migration carriage and dated test limits. Network transport, independently
trusted delivery, voice and installed end-to-end acceptance remain gates. Do not
run the destructive main build or change database backup/restore mechanics.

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

Enforced by: `test_private_data_guard.py` (automated tests) + a global CAPS SessionStart banner (`~/.claude/hooks/private_data_guard_banner.py`) shown in every Claude Code session on this machine.

<!-- ==================================================================== -->

---

# ⛔ DO NOT TOUCH THE DB MECHANICS. EVER. (Angela, 2026-08-17, REAFFIRMED 2026-08-19) ⛔

**THE DATABASE BACKUP / SET-DB CODE IS OFF LIMITS. DO NOT MODIFY IT, DO NOT "PROTECT" IT, DO NOT ADD A CHECK TO IT.**

Angela's words, verbatim: *"DON'T EVEN TRY TO TOUCH THE CODE ESPECIALLY ON THE DB MECHANICS."*

**WHAT HAPPENED.** Claude added `agent/db_guard.py` — a "startup smoke alarm for the database"
(commit `906b5906`, 2026-08-03) — because DB data *appeared* to vanish or revert. **It never
did.** The database was **not erasing, not lost, not corrupted; it was manipulated correctly.**
The guard was built on a **false premise born of ignorance of Tlamatini's own mechanism**, it
quarantined a perfectly healthy live database **11 times in 40 minutes**, it **overrode the
existing Backup/Set-DB functionality**, and it **hid the real bug for two weeks**. Codex deleted
the whole thing in commit **`a506373e` (2026-08-16)** — *"Getting rid of the stupid db guard tha
was just Claude ignorance of our mechanism"*: `db_guard.py` (−486) and `test_db_guard.py` (−527)
**erased**, along with its `recent-fixes.md` entry.

**THE ACTUAL ROOT CAUSE — `PRAGMA journal_mode=WAL`.** `tlamatini/settings.py` puts SQLite in
**WAL mode** and says so in a comment right there: *"Under WAL, back up with sqlite3's online
backup API, never a plain file copy."* Both DB menu options were written **before** WAL was
switched on and were never updated, so both did `shutil.copy2(db.sqlite3)` — wrong in **both**
directions:

- **Backup database** copied ONLY `db.sqlite3`. Everything committed since the last checkpoint
  lives in **`db.sqlite3-wal`**, so the "backup" was an OLDER database while the dialog reported
  success. Measured live: `db.sqlite3` 839,680 B @ 13:39 vs `db.sqlite3-wal` **3,514,392 B @
  22:49** — nine hours of work outside the "backup".
- **Set DB** dropped the chosen file over `db.sqlite3` but left the **OLD `-wal`/`-shm`** beside
  it; SQLite replays that stale WAL on the next open, so its pages **override the database just
  loaded** — old data returns, or two databases mix (real corruption). That is why Set DB
  "did nothing" three times in a row.

**THE CORRECT MECHANISM — `Tlamatini/agent/sqlite_copy.py` (Codex, 2026-08-16). Read it; never
replace it.** `consistent_copy` uses SQLite's **online backup API** (reads through the WAL) then
writes the copy in `DELETE` journal mode so ONE self-contained file lands on disk; `PRAGMA
quick_check` **verifies** before success is reported; `move_with_sidecars` / `remove_sidecars`
keep the `-wal`/`-shm`/`-journal` trio with their own database. Contracts: never claim success
without checking · never delete the source · **fail-SAFE, not fail-open** (unclear ⇒ FAILURE,
because the alternative is telling the user their data is safe when it is not) · stdlib-only,
imports nothing from `agent.*` (used by `manage.py` pre-Django **and** `views.py` inside Django).
Coverage: `agent/test_db_backup_restore_wal.py`, `agent/run_db_wal_tests.ps1`, and the visible
end-to-end `tests_e2e/test_db_backup_set_visible.py`.

**STANDING RULES:**
1. **NEVER re-add a DB guard / smoke alarm / integrity-quarantine / health fingerprint.** Not as
   a helper, not as a test, not "just a check".
2. **Do not edit** `agent/sqlite_copy.py`, `agent/test_db_backup_restore_wal.py`,
   `agent/run_db_wal_tests.ps1`, `tests_e2e/test_db_backup_set_visible.py`, or the DB blocks of
   `agent/views.py` / `manage.py` — unless Angela asks in that same turn, in her own words.
3. **If DB data ever looks lost again: suspect WAL, never Tlamatini — then STOP and ask Angela.**
4. General lesson: before adding any protective layer, **read the mechanism that already exists,
   and the comment sitting next to it.** The existing design is the authority; a reading of it
   is not.

*(Leftovers deliberately untouched: `.gitignore:377` still carries a dead `db_guard.py` comment
and `KIMI.md` still names it. Harmless — Angela decides if they go.)*

---

# Tlamatini - CLAUDE.md

This is the authoritative onboarding document for any AI assistant (Claude Code, Cursor, Gemini CLI, Antigravity IDE, etc.) working on the Tlamatini project. Read this file in full before making any changes, then follow the `@docs/claude/*.md` imports below — each specialized file is automatically included in your context.

---

## PQC agents — integration contract

The six agents KyberKeyGen, KyberEncryptor, KyberDecryptor, KyberSigner, KyberVerifSign, KyberCertIssuer use the same native ML-KEM-1024/ML-DSA-87, CMS and X.509 engine in both editions. Private keys are returned only as DPAPI references. Do not change formats or reintroduce the legacy Kyber routines. [docs/post-quantum-agents.md](docs/post-quantum-agents.md) defines parameters, limits, tests and carriage. No version bump or publication is authorized.

## Project Identity

**Tlamatini** is a locally-deployed AI developer assistant built with Django, featuring:

- An advanced **RAG system** (FAISS + BM25, metadata extraction, context budgeting, fallback mode) — with a **binary-content guard** (`agent/rag/binary_guard.py`) that screens every candidate file by its bytes and drops binary content from the embedding chain, logging each omission as `--- [BINARY-GUARD]` in `tlamatini.log`
- A request-scoped **Multi-Turn orchestration layer** with dynamic tool binding and global execution planning — when Multi-Turn is on it binds the **FULL enabled tool surface** (every tool/agent/skill, ACPX still filtered by its checkbox), never a narrowed planner subset, so the operator loop is never starved of a needed tool; a **Step-by-Step** toolbar mode paces hands-on setup one concrete action at a time (it waits for the user's READY/output before the next)
- A **Visual Agentic Workflow Designer** (ACP) with 95 drag-and-drop agent types
- A **backend Flow Compiler + Agent Contract registry** (`agent/services/flow_compiler.py`, `agent/services/agent_contracts.py`) that turns the live ACP canvas snapshot OR a Chat-generated Create-Flow draft into validated, redacted, source-and-frozen-portable `config.yaml` files in the session pool — exposed over `/agent/compile_flow/`, `/agent/flow_from_tool_calls/`, and `/agent/agent_contracts/`
- **ACPX runtime** (Agent Communication Protocol eXtension) — spawns external coding-agent CLIs (Claude Code, Codex, Cursor, Gemini, Qwen, Kiro/Kimi/iFlow/Kilocode/OpenCode/Pi/Droid/Copilot, and a Tlamatini self-host) as out-of-process children, brokered to the LLM as 12 `acp_*` tools and to the canvas as the visual **ACPXer** agent. Toolbar checkbox **ACPX** filters the entire ACPX/Skills tool surface in or out per-request
- **External MCPs** (2026-06) — a config-driven UNIVERSAL MCP **client**: connect to and use the tools of **any** external MCP server declared in a JSON file (the `mcpServers` shape, like a Claude-Code `.mcp.json`), over **four transports** — `stdio` (a local command, e.g. a Docker `mcp/*` image / npx / uvx / python) plus `streamable-http`, legacy `sse`, and `websocket` for already-running servers — with up to 5 active at once. Engine `agent/external_mcp_manager.py` + catalog `agent/external_mcps.json` (preserved user state and sanitized tracked build input, resolved next to `config.json`); each remote tool is bound for the LLM as `ext__<server>__<tool>`; managed by 10 LLM supervisor tools (`external_mcp_status` / `reconnect` / `doctor` / `runtime_status` / `runtime_install` / `list_tools` / `call` / `import` / `set_active` / `wait`) and the **External ▸ MCPs** navbar dialog (searchable catalog, runtime strip, tick ≤5 active, drag a `.json` to import) over `/agent/external_mcps/` `…/activate/` `…/import/` `…/runtime_install/`. It is DISTINCT from the two built-in `Mcp`-model context providers (System-Metrics / Files-Search), from ACPX (which spawns coding-agent CLIs), and from the per-agent inline MCP clients (STM32er / Kalier). Companion **MCP Doctor** agent (#78, canvas + `chat_agent_mcp_doctor`) statically triages a catalogued MCP before you wire it. Full design contract: `docs/external_mcp_bulletproof_architecture.md`; how-to: `docs/claude/mcp-tools.md`
- **Runtime Provisioner + two DEFAULT MCP servers** (2026-08-15) — the External MCP ecosystem ships almost entirely as `npx -y <pkg>` / `uvx <pkg>`, and a fresh Windows box has neither, so a perfect catalog entry used to die with `[WinError 2]`. `agent/runtime_provisioner.py` gives Tlamatini her **OWN private, self-provisioning** `node` / `npm` / `npx` / `pnpm` / `uv` / `uvx`: downloaded once on demand from the OFFICIAL upstreams into `%LOCALAPPDATA%\Tlamatini\runtimes` — **no admin, no system-PATH change, and NOT carried in the installer** the way Python/the JRE are (the release must stay under 2 GiB). Same pattern as Discoverer's private Go toolchain. Resolution is explicit config → existing Tlamatini private runtime → system PATH → known per-user locations; provisioning runs only for a missing manager, so it does not replace an already usable system tool. Five contracts, none to be weakened: *fail-open always*; *never block startup* (a pre-warm with everything present is a 0.000 s no-op that starts no thread); *atomic or absent* (`.partial-<pid>` → `os.replace`); *verify what upstream signs* (Node's `SHASUMS256.txt` is ENFORCED); and **spawn without a shell** — ⚠️ on Windows `npx` is a `.cmd` shim `CreateProcess` cannot execute, so `resolve_spawn()` rewrites it to `node.exe <npx-cli.js>` (and sees through a `cmd /c npx …` wrapper). Alongside it, `agent/external_mcp_defaults.py` ships **`memory`** (knowledge-graph, 9 tools) and **`sequential-thinking`** in EVERY installation, **both INACTIVE**. ⚠️ Those defaults live in **CODE**, not only in the JSON `build.py` writes: `external_mcps.json` is USER STATE that `apply_update.ps1` PRESERVES, so a JSON-only default would reach fresh installs and *nobody else* — `load_catalog()` seeds on the read path instead. A default the user DELETES is **tombstoned** and never resurrected; one they EDIT is never overwritten. LLM surface: `external_mcp_runtime_status` / `external_mcp_runtime_install`. Proven on a simulated fresh machine (stripped PATH): Node + uv downloaded and sha256-verified in 7 s, then real `server-memory 0.6.3` handshook and exposed its 9 tools. Contract: `docs/claude/recent-fixes.md` (2026-08-15); coverage `agent/test_runtime_provisioner.py`
- **Skills system** — markdown-defined `SKILL.md` packages run by `SkillHarness`. The LLM invokes them through `list_skills` / `invoke_skill`. Built-in skills include `acp-router`, `summarize`, `setup-new-acpx-key`, `skill-creator`, **`adding-external-mcp`** (the authoritative runbook for adding a NEW external MCP server — read it before `external_mcp_import`, before editing `external_mcps.json`, and before activating a server; see *HARD-STONED SKILLS* below), `flow-making` (turn a plain objective into a canvas-loadable `.flw` by wrapping the FlowCreator engine — ships `scripts/make_flow.py` + `scripts/result_to_flw.py`; supersedes the legacy `tlamatini-flow-from-objective`), `code-review`, `security-audit`, `kali-pentest` (authorized Kali Linux / MCP-Kali-Server assessment runbook driving the Kalier agent), `tlamatini_*` (audit / lint / refactor helpers), and integration stubs (gmail, slack, github, jira, notion, todoist, trello, weather). Administered through the **ACPX-Skills navbar dropdown** (Browse / Configure / Diagnostics / Reload — 2026-05-17): Browse and Diagnostics are HTTP-backed read-only inspection; Configure mirrors the existing Mcps/Agents/Tools WebSocket toggle pattern (`set-skills` → `Skill.enabled`); Reload re-runs `boot_skills()` so disk edits show up without a server restart. The DB stays at "enumeration + enable/disable" only — permissions/budgets/body live in SKILL.md on disk
- **Self-Knowledge & Self-Modification** (2026-05-25) — the LLM carries a first-person self-reference file, `agent/Tlamatini.md`, injected into `prompt.pmt`'s `<self_knowledge>` block at prompt-build time by `agent/rag/config.py` (covers every chain; brace-escaped; fails open) — **but ONLY in a `--self-modify` build (2026-08-08)**: the whole `<self_knowledge>` section is sentinel-wrapped and DROPPED when `TlamatiniSourceCode/` is absent, replaced by one short honest line, cutting **≈15.7k tokens from EVERY request** (138,225 → 75,371 chars). Her source and her self-description ship together or not at all; `build.py` bundles `Tlamatini.md` only under the flag, and both `build_complete_*` wrappers default to OFF. An OPTIONAL `TlamatiniSourceCode/` directory at the install root — generated fresh by `copy_source_assets.py` (repo root) when `build.py --self-modify` is passed — holds her own complete, rebuildable source snapshot (all .py/.js/.css/.ps1/build scripts; media + secrets omitted/redacted; ships `_REBUILD_INSTRUCTIONS.md`) so she can read/modify/rebuild herself: present = a "self-able-modify" build, absent = "not-self-able-modify". **Since 2026-10-03 dev (source) mode is ALWAYS self-able, and a toolbar *Self-modify* box — rendered ONLY where self-modify is possible — switches the self-knowledge on or off per request, locked OFF when the model cannot hold it** (see *Self-modify* below). See `docs/claude/architecture.md`
- **Multi-model LLM support** (Ollama local, Anthropic Claude cloud, Qwen vision) — and since `v1.76.0` the **Model Brain** (`agent/model_brain.py`) tunes EVERY model Tlamatini calls from formal sources: sampling, thinking level, the real context window, and the model's own reasoning handed back inside the tool loop (see *The Model Brain* below)
- A full **PyInstaller packaging pipeline** (build.py -> installer -> standalone .exe; `--self-modify` ships the self-source tree; since `v1.82.0` the Installer and Uninstaller share one recoverable setup window, `setup_wizard.py` + `setup_recovery.py` + `setup_windows.py`)

**Repository**: `https://github.com/XAIHT/Tlamatini.git`
**License**: MIT
**Primary developer**: angelahack1
**Platform**: Windows 11 (primary), bash shell in Claude Code

**Demo videos** (linked from README.md):
- First system-usage walkthrough: `https://www.youtube.com/watch?v=CkvDPSd_c-g`
- Loading a complete project and summarizing its source code: `https://www.youtube.com/watch?v=Lrpbt_dPIXw`
- Installing OpenCV end-to-end in Multi-Turn: `https://www.youtube.com/watch?v=bBlqbZVK-Wk`

---

## ⚠️ Agent Naming Convention (CRITICAL — never mis-case a display name)

**⚠️ CORRECTED 2026-07-26 — the source of truth is `agent/services/agent_paths.py::display_name_from_agent_type`, NOT the migration.** `agent/apps.py::AgentConfig.ready()` runs **`Agent.objects.all().delete()` on EVERY server start** and rebuilds the table from the `agents/` folder listing, so a migration's `agentDescription` (and any manual DB edit) is **overwritten on the next launch**. The boot resolver `_canonical_agent_display_name()` reads `display_name_from_agent_type`, so **that override map is where a display name is actually decided** — add your agent there or it will be `str.title()`-mangled ("Pdfer", "Sqler", "Esp32Er"). Still seed the migration with the same exact string (it is what a fresh DB shows before the first boot). `agentic_control_panel.html` renders the resulting name **verbatim** as the sidebar/canvas label (via `consumers.agent_establishment(...)`), so it must keep its exact intended casing. Derive every other surface by lowercasing.

**⚠️ HYPHEN vs SPACE IS FUNCTIONAL, not cosmetic.** `acp-canvas-core.js` compares `targetAgentName.toLowerCase()` **without collapsing whitespace**. For ten agents it tests ONLY the hyphenated literal — `Kyber-Cipher`, `Kyber-DeCipher`, `J-Decompiler`, `Video-Analyzer`, `De-Compresser`, `File-Creator`, `File-Extractor`, `File-Interpreter`, `Image-Interpreter`, `Monitor-Log` — so a spaced name matches nothing and the canvas connection is **silently never saved**. (`Monitor Netstat` / `MCP Doctor` stay SPACED: the JS accepts both forms for those.) And when you change a display name, change **`chat_agent_registry.display_name` in the SAME pass** — it keys the per-agent enable gate `agent_<display>_status`, which fails open, so a one-sided change silently breaks the Configure-Agents checkbox. Pinned by `agent/test_agent_display_names.py`.

| Context | Casing | `STM32er` example |
|---|---|---|
| **Display** — DB `agentDescription`, canvas/sidebar label, tooltips, `agents_descriptions.md` `\| **Name** \|`, `chat_agent_registry.display_name`, docs prose, the agent's `"<Name> AGENT STARTED"` log | **exact, as designed** | `STM32er` |
| Pool/agent dir, `<name>.py`, pool name `<name>_N` | lowercase | `agents/stm32er/`, `stm32er_1` |
| CSS `.canvas-item.<x>-agent`, JS classMap key, `name.toLowerCase()` connection checks | lowercase / dash | `stm32er-agent`, `'stm32er'` |
| JS connector symbol `update<Name>Connection` (code identifier, not a label) | PascalCase-ish | `updateStm32erConnection` |
| `INI_SECTION_<TYPE>` / `END_SECTION_<TYPE>` tokens + FlowHypervisor `<TYPE> SPECIAL NOTES:` headers | **ALL-CAPS** (separate convention — do NOT "fix") | `INI_SECTION_STM32ER` |

**STM32er** is mission-critical (robot firmware) and the user is emphatic: its display name is exactly `S T M 3 2 e r` → **`STM32er`**, NEVER `STM32Er` / `STM32ER` / `Stm32Er` / `Stm32er`. Full reference: the project skill **`tlamatini-agent-naming`** (`.claude/skills/tlamatini-agent-naming/SKILL.md`) and `Tlamatini/.agents/workflows/create_new_agent.md`. Tlamatini's own `SKILL.md` packages auto-load at app start via `agent/acpx/service.py::boot_skills()` (called from `apps.AgentConfig.ready()`); the `tlamatini-agent-naming` Claude Code skill is discovered at session start from `.claude/skills/`.

---

## ⚠️ Use ONLY Tlamatini's Agents When Asked (MANDATORY)

When the user asks to **"use Tlamatini's agents"** — or names any pool agent (**Executer, Pythonxer, Playwrighter, Shoter, Mouser, Keyboarder, Kalier, STM32er**, … any of the 85) — you **MUST** perform the work with **only Tlamatini's pool agents**, never Claude Code's own built-in tools. Your shell is **only the launcher**: copy the agent to an isolated runtime dir, write a tailored `config.yaml`, run `python <agent>.py`; the agent does the work and writes its result to `<agent_dir_basename>.log`. For **visible / desktop** agents (a headed Playwrighter browser, an Executer/Pythonxer `execute_forked_window` console, Shoter/Mouser/Keyboarder) launch in the **foreground with `dangerouslyDisableSandbox: true`** so the window renders on the user's real desktop — the Bash sandbox otherwise hides the GUI in an isolated window station (it reports `WinSta0` but isn't visible), and `run_in_background` detaches it entirely. Do **NOT** substitute your own Bash / Read / Write / Playwright for the agents' job. This rule is re-injected at **every session start** by `.claude/hooks/announce_skills.py` (the SessionStart hook wired in `.claude/settings.json`). Full mechanics: memory `feedback_run_tlamatini_agents_visible`.

---

## 🪨 HARD-STONED SKILLS — BOTH SKILL SETS ARE TRACKED, PERMANENT, AND NEVER DROPPED (Angela, 2026-08-19)

**This codebase carries FOUR tracked skill locations. All are STONE. Every single SKILL.md MUST be tracked in git.**

⚠️ **This section used to describe TWO sets and silently omitted the Gemini
mirrors and the Codex dossier skills** — an onboarding gap, not an untracked
one: all four locations are and were tracked. **Never hand-type these counts.**
Generate them:

```bash
python scripts/skill_inventory.py           # the report
python scripts/skill_inventory.py --check   # CI: fails on an untracked or
                                            # unaccounted SKILL.md
```

That script is the ONE canonical facts source for skill counts, locations and
consumers. Anything below it is a description of *purpose*, not a count to
maintain by hand.

A skill that *runs* but is **untracked is a skill that disappears** — on the next clone, on a fresh
build, on a self-update, on any machine but this one. `adding-external-mcp` was exactly that: live
and auto-loading since it was written, invisible to git until 2026-08-19. **That must never happen
again.**

### Set 1 — Tlamatini's own `SKILL.md` packages (`Tlamatini/agent/skills_pkg/`, **29**)

Loaded at app start by `agent/acpx/service.py::boot_skills()`; invoked by the LLM through
`list_skills` / `invoke_skill`; mirrored into the `Skill` DB table (enable/disable only) and
administered from the **ACPX-Skills** navbar dropdown.

`acp_router` · **`adding_external_mcp`** · `code_review` · `create_new_agent` · `create_new_mcp` ·
`flow_making` · `github` · `gmail` · `hello_world` · `jira` · `kali_pentest` · `notion` ·
`roblox_studio` · `security_audit` · `setup_new_acpx_key` · `skill_creator` · `slack` · `summarize` ·
`tlamatini_allowed_hosts_tighten` · `tlamatini_csrf_exempt_audit` · `tlamatini_exec_report_row_adder` ·
`tlamatini_flow_from_objective` · `tlamatini_flw_doctor` · `tlamatini_new_acp_agent` ·
`tlamatini_planner_trace_replay` · `tlamatini_static_version_bumper` · `todoist` · `trello` · `weather`

### Set 2 — Claude Code's skills for this repo (`.claude/skills/`)

Discovered at session start; they encode how an assistant must work ON Tlamatini.
**This set is CANONICAL** — edit it here, never in a mirror.

`tlamatini-agent-creation` · `tlamatini-agent-naming` · `tlamatini-daily-chat-test` ·
`tlamatini-self-modify-inclusion` · `tlamatini-self-update-inclusion`

### Set 3 — Gemini's mirror of Set 2 (`.gemini/skills/`)

The SAME five skills, for Gemini sessions on this repo.

**⚠️ SYNCHRONIZATION POLICY (settled 2026-09-23).** `.claude/skills/` is the
SOURCE; `.gemini/skills/` is a MIRROR of it. Three pairs were already
byte-identical (naming, self-modify inclusion, self-update inclusion); agent
creation and daily chat testing had drifted, with the Gemini copies missing
Claude-side additions about existing-agent changes, Whisperer's sentinel
default and monitoring bounds, corrected Parametrizer prose, rendering
lessons and PDFer guidance.

1. **Edit `.claude/skills/<name>/SKILL.md`, then propagate the same change to
   `.gemini/skills/<name>/SKILL.md` in the SAME commit.**
2. **Correct a shared mistake BEFORE propagating it** — blind copying spreads
   stale instructions, which is exactly how the drift in this section's own
   history was created.
3. **Line-ending-only differences are NOT drift.** Compare with
   `git diff --no-index --ignore-space-at-eol`; the two inclusion sweep
   scripts have different raw hashes and identical content.
4. **Harness helper scripts are deliberately NOT mirrored.** Twenty-nine tracked files (counted 2026-10-18)
   under `.claude/skills/tlamatini-daily-chat-test/harness/` exist only on the
   Claude side (`preflight.py`, `monitor.py`, `context_gauge_visible.py`,
   `pdfer_nuance_visible.py`, `voice_commands_visible.py`, …). That is
   inventory, not an obligation — they are Claude-session tooling. A harness file that exists on BOTH sides (`questions.py`, `wrapped_questions.py`, `config.py`, `shoter_shot.py`, …) must stay identical ignoring line endings: on 2026-10-18 the Gemini copies had lost PPTXer and the 2026-10-09 first-person chat markers.

### Set 4 — Codex's documentation and release-validation skills (`.codex/skills/`)

`full-project-pdf-dossier` · `overlap-safe-pptx-dossier` · `tlamatini-release-validation`

The release-validation skill covers the real Windows installer, source/frozen
panels, chat, agent lifecycle and cleanup evidence. It was added during the October 4 campaign and committed with it
(`a0b0a35b`, 2026-10-04), so the inventory reports it tracked like the other two.

Assistant-specific by design and **NOT mirrored** to the other two. ⚠️ They
mandate source-derived facts, so keep their examples DATED and explicitly
historical rather than letting an old release number read as current.

### The newest stone — `adding-external-mcp` (tracked 2026-08-19)

The authoritative runbook for adding a **new external MCP server** to Tlamatini's universal MCP
client. `runtime: in-process`; budget 15 iterations / 300 s / 32k tokens; `network: allow`, `db: deny`;
reads `external_mcps.json` + `external_mcp_manager.py` + `external_mcp_defaults.py` +
`runtime_provisioner.py` and writes only `external_mcps.json`. It requires the **11** tools
`external_mcp_import` / `set_active` / `status` / `doctor` / `wait` / `list_tools` / `call` /
`reconnect` / `runtime_status` / `runtime_install` + `chat_agent_mcp_doctor`. Inputs `server_key`,
`server_config`, `activate`, `verify`; outputs `import_status`, `activation_status`, `doctor_report`,
`tools_discovered`. Covers the whole lifecycle — catalog import → transport selection → activation →
runtime provisioning → diagnosis → verification → troubleshooting. **Read it BEFORE calling
`external_mcp_import`, BEFORE editing `external_mcps.json`, and BEFORE activating a server.**
639 lines / 28,218 bytes across `SKILL.md` (225) + `references/external_mcp_catalog_format.md` (99),
`transport_guide.md` (110), `troubleshooting.md` (118), `llm_reflection_research.md` (87).
Companion docs: `docs/claude/mcp-tools.md` → *External MCPs*, `docs/external_mcp_bulletproof_architecture.md`.

### Standing rules (do NOT weaken)

1. **A new skill in ANY of the four locations is COMMITTED in the same pass it is written.**
   Finish by running `python scripts/skill_inventory.py --check` — it fails on a SKILL.md that is
   untracked on disk or sitting outside every known location, which `git status` alone will not
   tell you.
2. **Never delete, rename, or disable a shipped skill** unless Angela asks in that same turn.
   Renaming breaks `Skill.name` rows, the `requires_tools` cross-check in Diagnostics, and every
   prompt that invokes it by name.
3. `skills_pkg/` ships to users through `build.py`; `.claude/`, `.gemini/` and `.codex/` skills are
   tracked and pushed **public** — never put a secret in any of them.
4. Authoring guide: `Tlamatini/.skills/create_new_skill.md`. Validate with
   `skills_pkg/skill_creator/scripts/quick_validate.py` **or** `skills_pkg/_meta/lint.py` — since
   2026-09-23 both run the SAME routine (`agent/skills/validation.py`), so a package can no longer
   pass one and fail the other. Sizes are measured in **UTF-8 BYTES** (8 KiB warns, 16 KiB is a
   hard error); the old check counted CHARACTERS while printing "bytes". A skill that fails to
   parse is silently **skipped** at boot, so validate before assuming it registered.
5. **⚠️ `invoke_skill` on an `in-process` skill is a PLANNING HANDOFF, not an execution.** It
   returns `status: "planned"`, `completed: false`, the COMPLETE body, and `pending_outputs` — the
   contract the caller must still satisfy. `output` is `{}`; there are no placeholder values, and
   reintroducing them would restore the bug where a stub `doctor_ok: false` read like a doctor that
   ran and failed. The `enforcement` block states per field what is enforced versus advisory —
   permissions and `requires_tools` are DECLARED POLICY, not a sandbox.
6. **A credential input never leaves the harness.** Mark it `sensitive: true`
   (`agent/skills/redaction.py` also catches credential-shaped NAMES) and it is redacted from every
   audit event and from the returned envelope — with no prefix, length or hash.

---

## ⚠️ Every Multi-Turn Agent MUST Ship a Catalog-of-Prompts Example (MANDATORY)

When you **create (or make Multi-Turn-capable) any agent** — i.e. it has a wrapped `chat_agent_<name>` tool so the LLM can run it in Multi-Turn — you **MUST** also seed **at least ONE** example prompt for it into the **Catalog of Prompts** (the `#prompts-catalog` modal). This is a **hard completion gate, NON-NEGOTIABLE**: a Multi-Turn agent shipped **without** at least one catalog prompt is **INCOMPLETE** and the task is **not done**. (Canvas-only agents with no wrapped tool are exempt.)

**Catalog of Prompts**. The [catalog guide](docs/prompt-catalog.md) covers 136 visible cards in 14 sections. Migration `0229_compact_prompt_catalog` uses the frozen `Tlamatini/agent/prompt_catalog_v1.py`. Preserve that snapshot. Change existing cards in a new migration by exact previous-text match and preserve user edits, IDs, visibility, category and rank. Check `Tlamatini/agent/test_compact_prompt_catalog.py` and run `python/python.exe -u scripts/prompt_catalog_visible.py` from a foreground console. Python and Playwright check each card in visible Chrome. Keep Chrome in front during the test. Migration `0230_catalog_guard_corrections` corrects tool names and mode instructions only on exact stock matches. Keep `agent/prompt_catalog_v2.py` alongside the first snapshot and both migrations. Run `python/python.exe -u scripts/prompt_catalog_routes.py` in a foreground console to check routing.

Seed new `Prompt` rows in `agent/migrations/<NNNN>_add_<name>_demo_prompts.py` at `max(idPrompt) + 1` with `promptName='prompt-<N>'`, `promptContent`, `category` and `sort_rank`. Leave gaps intact. `GET /agent/list_prompts/` groups visible rows by `views.PROMPT_CATEGORY_ORDER`, then `sort_rank` and `idPrompt`. Use increments of 10, prerequisites first. Reserve 10 for the Step-by-Step opener and keep 0 last. Register new labels in `views.PROMPT_CATEGORY_ORDER` and each guided opener in `agent/test_prompt_catalog_contiguous.py` (`expected_first`). The opener must name the checkbox and wait for the user. The legacy fallback tolerates gaps, with `MAX_PROMPTS=256`. Keep 90–93 retired, 121–122 hidden, Getting Started first and `voice_commands` absent. See `agent/test_voice_commands_catalog.py`.

`tools_dialog.js::classifyPromptModes` reads the text. `chat_agent_*` or Multi-Turn sets Multi-Turn and Exec Report. A supported ACPX tool or skill also enables ACPX. Keep prohibited tools inside a separate “do not use …” clause for the ACPX scan. Mention the Step-by-Step checkbox explicitly for guided pacing. Test the resulting badges and switches.

**Card text**. Give each prompt a short task title. Keep simple requests direct. Put user fields `[[ … ]]` first when needed and state what to do if they are empty. Name any optional default and stop for missing required data. Reserve `{{ … }}` for runtime values and `< … >` for report slots. Preserve exact tool calls, permissions, limits, stop conditions and expected output. Use safe, repeatable `chat_agent_<name>` tasks and follow the Temp/Templates policy for scratch paths.

---

## Quick Orientation

```
Tlamatini/                          # Git root
├── CLAUDE.md                       # THIS FILE (short entry point + import manifest)
├── docs/claude/                    # Specialized onboarding docs (auto-imported below)
│   ├── INDEX.md                    # Map of what lives in each file
│   ├── architecture.md             # Config, Five Layers, app log, DB models
│   ├── multi-turn.md               # Multi-Turn mode, Create Flow, Parametrizer sections
│   ├── exec-report.md              # Exec Report pipeline + ordering contract
│   ├── agents.md                   # Agent creation, 85-type catalog, FlowCreator, FlowHypervisor
│   ├── mcp-tools.md                # Creating a new MCP or tool
│   ├── frontend.md                 # Chat + ACP modules, Canvas DOM contract
│   ├── gotchas.md                  # Claude API client, build/lint, versioning, hardcoded assumptions, roadmap, work-style
│   └── recent-fixes.md             # ** NOT auto-imported ** — dated "do NOT revert" fix log; consult before touching the named subsystems
├── README.md                       # Full user-facing documentation (very large)
├── agents_descriptions.md          # ** Authoritative source for sidebar agent tooltips & canvas Description dialogs ** — Django view parses the `## Workflow Agents` tables and injects them into the page as `agent_purpose_map`. README.md is kept as a legacy fallback only
├── ACPX.md                         # Standalone ACPX overview / OpenClaw compatibility note
├── BookOfTlamatini.md              # Long-form narrative changelog / "Recent Updates" book (separate from README.md since 16b789a)
├── build.py                        # PyInstaller build script
├── build_installer.py              # NSIS-based installer builder
├── build_uninstaller.py            # Uninstaller builder
├── install.py / uninstall.py       # Tkinter GUI installer/uninstaller; since v1.82.0 both drive one recoverable window (setup_wizard.py + setup_recovery.py + setup_windows.py + setup_logging.py)
├── copy_source_assets.py           # Generates the TlamatiniSourceCode self-modify snapshot (called by build.py --self-modify)
├── regen_secrets.py                # Toggle config.json between push-able placeholders and keyed values via data.keys
├── data.keys                       # Gitignored secrets vault (KEY=VALUE lines)
├── CreateShortcut.ps1              # User-Start-Menu shortcut helper (works under restrictive policies)
├── register_flw.ps1                # .flw file association helper
├── requirements.txt                # Python deps
├── eslint.config.mjs               # ESLint config
│
├── Tlamatini/                      # Django project root
│   ├── manage.py
│   ├── db.sqlite3
│   ├── .agents/workflows/
│   ├── .mcps/
│   ├── tlamatini/                  # Django project config (settings, urls, asgi, middleware)
│   ├── agent/                      # Core Django app (ALL business logic lives here)
│   │   ├── Tlamatini.md            # ** LLM SELF-KNOWLEDGE ** — injected into prompt.pmt's <self_knowledge> block at prompt-build time (rag/config.py); resolved beside prompt.pmt in both modes
│   │   ├── TlamatiniSourceCode/    # ** OPTIONAL self-modify source tree ** — bundled only by `build.py --self-modify`; present = self-able-modify build, absent = not-self-able-modify
│   │   ├── agent_verdict.py        # ** DETERMINISTIC EXEC-REPORT VERDICT ENGINE ** (v1.48.2) — parses an agent's INI_SECTION self-report into a typed AST and runs an ORDERED rule table to decide SUCCESS/FAILED; the agent's self-report OUTRANKS the exit code. Stdlib-only, imports nothing from `agent.*` (both tools.py and mcp_agent.py import it)
│   │   ├── run_liveness.py         # ** SIGNS OF LIFE OF A RUNNING AGENT ** (v2.3.2) — log, processor, data and the local programs it talks to; `chat_agent_run_wait` ends after 180 s without any (setting), kills nothing
│   │   ├── exec_permission.py      # Ask-Execs permission broker (sync executor ↔ async consumer bridge; blocking Proceed/Deny)
│   │   ├── model_brain.py          # ** MODEL BRAIN ** (v1.76.0) — per-model sampling / thinking / num_ctx from formal sources (`model_profiles.json` knowledge base › learned Hugging Face profile › Ollama `/api/show`); `BrainChatOllama` hands the model its reasoning back inside the tool loop; `model_brain_chat.py` builds the chat models, `model_brain_views.py` serves the Auto-tuning dialog
│   │   ├── terminal_hub.py         # ** TERMINATER HUB ** (v1.88.0) — ONE TerminalHub per Django process (engine loaded by path), loopback token + rendezvous `<app>/Temp/.terminater_hub.json`, `live_pids()` for the reapers; terminal_consumer.py = `ws/terminals/`, terminal_views.py = `POST /agent/terminater/api/` (loopback + X-Terminater-Token) and the state view; terminater_dock.js mounts the Terminals area on three pages
│   │   ├── prompt_flow_panel_consumer.py  # ** PROMPT FLOW PANEL ** — `ws/prompt-flow-panel/` consumer (one run per connection); `prompt_flow_panel_runtime.py` = per-run RAG/model adapter; graph contract + interpreter in `services/prompt_flow_panel.py`; build gate `management/commands/check_prompt_flow_panel.py`
│   │   ├── acpx/                   # ACPX runtime — agent_registry, runtime, tools, session_store, permissions
│   │   ├── skills/                 # Skill harness, registry, frontmatter parser, IO contract
│   │   ├── skills_pkg/             # SKILL.md packages (acp_router, summarize, setup_new_acpx_key, ...)
│   │   │   ├── _meta/              # JSON schema + lint helpers
│   │   │   ├── flow_making/SKILL.md  # objective → .flw (wraps FlowCreator); ships scripts/{make_flow,result_to_flw}.py + references/flw_schema.md
│   │   │   ├── tlamatini_*/SKILL.md  # Audit / lint / refactor helpers (planner trace replay, csrf audit, flow_from_objective → delegates to flow-making, ...)
│   │   ├── rag/                    # RAG system package
│   │   │   ├── chains/             # basic.py, history_aware.py, unified.py
│   │   ├── agents/                 # 95 workflow agent templates
│   │   │   ├── legacybufferkeys/   # LegacyBufferKeys
│   │   │   ├── kyberkeygen/        # KyberKeyGen
│   │   │   ├── kyberencryptor/     # KyberEncryptor
│   │   │   ├── kyberdecryptor/     # KyberDecryptor
│   │   │   ├── kybersigner/        # KyberSigner
│   │   │   ├── kyberverifsign/     # KyberVerifSign
│   │   │   ├── kybercertissuer/    # KyberCertIssuer
│   │   │   ├── flowcreator/
│   │   │   ├── flowhypervisor/
│   │   │   ├── parametrizer/       # Interconnection engine
│   │   │   ├── teletlamatini/      # Telegram bridge into the full Multi-Turn Tlamatini chat
│   │   │   ├── telegrammer/        # Telegram send/receive via official Telegram surfaces
│   │   │   ├── whatsapper/         # WhatsApp send/receive: official Meta Cloud default + explicit unofficial personal Web route
│   │   │   ├── instant_messaging_doctor/  # Diagnose + optionally safely-repair Telegrammer/Whatsapper readiness (tokens/contacts/templates/24h-window/webhook); non-mutating by default; auto-launched after a messaging failure (canvas + chat_agent_instant_messaging_doctor)
│   │   │   ├── acpxer/             # Visual canvas counterpart of the 12 ACPX tools
│   │   │   ├── playwrighter/       # Scripted interactive browser automation (Playwright; canvas + chat_agent_playwrighter)
│   │   │   ├── windower/           # Window manager (Win32 focus/move/resize/min/max/close/tile/list; canvas + chat_agent_windower)
│   │   │   ├── kalier/             # Kali Linux offensive-security bridge (MCP-Kali-Server HTTP API; canvas + chat_agent_kalier)
│   │   │   ├── stm32er/            # STM32er checks the exact board and framework before building with PlatformIO. Use board=nucleo_f411re or bluepill_f103c8 only for that board. An MCU name alone cannot identify a board. Use stm32_backend=platformio for board projects. Only the matching STM32F407VG template belongs to template_mcp. C031C6 supports Arduino and STM32Cube. H563ZI supports Arduino but has no STM32Cube profile. Check the programmer before a flash.
│   │   │   ├── esp32er/            # ESP32er creates Arduino or native ESP-IDF projects with PlatformIO. Set project_dir, board, framework and platform_profile. For ESP32-S3 or ESP32-C6, choose the exact board ID. The D1 mini uses espressif8266. Use create_project and build before upload. Use scaffold_build_upload for a combined operation. Select the port explicitly if more than one is present.
│   │   │   ├── esphomer/           # ESPHomer builds ESPHome projects. Use new_config with config_path and board, then config and compile. Select esp-idf for C6. Generated devices use encrypted API and OTA. Keep Wi-Fi credentials and each encryption key in secrets.yaml. Never include real passwords or keys in a prompt. Use scaffold_compile_upload only with a confirmed target.
│   │   │   ├── arduiner/           # Arduiner uses Arduino CLI 1.6.0 for managed installations. Set sketch_path, the full fqbn, core_version and the port. Classic Uno uses arduino:avr:uno with AVR 1.8.8. Run device_list, create_project and build before upload. monitor_session uses the same selected port and programmer.
│   │   │   ├── discoverer/          # ProjectDiscovery recon-suite bridge (subfinder/httpx/naabu/katana/nuclei/cvemap→vulnx — cvemap's API was retired Aug 2025, so the CVE-search tool runs vulnx) — direct CLIs (no MCP server) via a self-installing PRIVATE Go toolchain in <install_dir>/Go (no system Go, no PATH change); PDCP key optional (set once via Config ▸ Access Keys Wizard ▸ "Security Recon (ProjectDiscovery)"; auto-injected, redacted from .flw + by regen_secrets.py), naabu connect-scan on Windows, fail-safe preflight, INI_SECTION_DISCOVERER (canvas + chat_agent_discoverer)
│   │   │   ├── camcorder/          # Webcam capture (OpenCV) — photo (default) / video; native-resolution-by-default; saves to Pictures/TlamatiniCamcorder; observational sibling of Shoter (canvas + chat_agent_camcorder)
│   │   │   ├── recorder/           # Microphone / audio-input capture (sounddevice) — WAV; native-sample-rate-by-default (sample_rate:0); default mic with optional device_index/device_name; saves to Music/TlamatiniRecords; observational audio sibling of Camcorder/Shoter (canvas + chat_agent_recorder)
│   │   │   ├── whisperer/          # SPEECH-TO-TEXT (STT): self-contained mic open/configure/record (sounddevice+numpy, NO Recorder dep) OR audio-file input → faster-whisper local transcribe (GPU auto-detect via ctranslate2 + ALWAYS CPU fallback) OR cloud Whisper (Groq/OpenAI) → optional Ollama transcript cleanup → text string; speech-to-text sibling of Talker; observational → not in Exec Report; faster-whisper optional (else status engine_unavailable) (canvas + chat_agent_whisperer)
│   │   │   ├── audioplayer/        # Audio-file PLAYBACK to speakers (soundfile decode + sounddevice stream) — volume_percent, time_played truncate/loop via streaming callback, sample_rate:0=file-native; playback counterpart of Recorder; observational/output → not in Exec Report (canvas + chat_agent_audioplayer)
│   │   │   ├── videoplayer/        # Video-file PLAYBACK WITH audio on a chosen display (ffpyplayer [bundles ffmpeg+SDL via pip] + OpenCV window; silent-cv2 fallback) — display_index, volume_percent, time_played truncate/loop, window size/fullscreen/keep_aspect; on-screen sibling of AudioPlayer; observational/output → not in Exec Report (canvas + chat_agent_videoplayer)
│   │   │   ├── talker/            # TEXT-TO-SPEECH (TTS): speaks input_text via an OLLAMA model (default legraphista/Orpheus:latest) — FEMALE VOICE ONLY by design (Tlamatini is female; a male voice is FORBIDDEN — resolve_voice raises MaleVoiceForbiddenError and main() hard-exits "NOW CLOSING.. BYE", never substitutes); voice(tara/leah/jess/mia/zoe)/emotion/language, SNAC-decoded 24 kHz WAV saved + played; voice-synthesis sibling of AudioPlayer; observational/output → not in Exec Report; snac+torch optional for audio (canvas + chat_agent_talker)
│   │   │   ├── blenderer/          # Blender bridge — official Blender MCP add-on socket (localhost:9876, code-execution protocol); rich action catalog (execute_code + scene/object/render verbs); direct socket, no blmcp bridge (canvas + chat_agent_blenderer)
│   │   │   ├── video_analyzer/       # Video-Analyzer — "eye" of Robotic-Loop-Training: watches a recorded video and rules PASS_OK / FAIL_NO_MOTION / FAIL_WRONG_MOTION / UNCLEAR via a deterministic OpenCV motion gate + triple-model Ollama CLOUD vision (gemma4:cloud ∥ mistral-large-4:cloud → deepseek-v4.1-flash:cloud merge; PASS only if both agree); emits INI_SECTION_VIDEO_ANALYZER + a substring-safe TLM_VERDICT:: line a Forker branches on (canvas + chat_agent_video_analyzer); also analysis_type=transcription (video audio tracks) or summary (visual evidence + speech), TLM_ANALYSIS routing and report artifacts; input may be a WEB LINK (YouTube and other sites) that it downloads itself through the flat sibling video_fetch.py (bundled yt-dlp + a self-updating private copy, PyAV joins picture and sound without ffmpeg, named failures, source_url/source_title; recent-fixes 2026-10-11); see agents/video_analyzer/README.md
│   │   │   ├── nmapper/             # Nmapper — LOCAL use-only nmap bridge for pentesters/CTF: runs a real nmap the user installed (NEVER bundles/redistributes nmap — NPSL); resolves PATH→Program Files→%LOCALAPPDATA%\Tlamatini\nmap; absent → refuses gracefully + `action=install` fetches the OFFICIAL free nmap installer (admin/UAC; brings Npcap). Default = unprivileged TCP connect scan (-sT, no Npcap/admin); SYN/-O/UDP auto-downgrade on Windows w/o Npcap. INI_SECTION_NMAPPER; distinct from Kalier (remote Kali) + Discoverer (ProjectDiscovery); AUTHORIZED TARGETS ONLY (canvas + chat_agent_nmapper)
│   │   │   ├── netspeed_calculator/ # NetSpeed-Calculator — measures THIS machine's Internet connection and reports it WITH its error bar (download/upload/latency/jitter/loss/BUFFERBLOAT) per RFC 6349 + RFC 3550, against SEVERAL keyless providers at once (cloudflare/ookla/fast/librespeed/hetzner/cachefly — no key, no login). N parallel TCP streams per provider per direction, slow-start ramp DISCARDED, throughput sampled as d(bytes)/dt (never total÷elapsed), Tukey outlier rejection + trimmed mean + Student-t interval, then DerSimonian-Laird random-effects fusion publishing a 95% CI and the I² heterogeneity figure. Bufferbloat = RTT increase UNDER LOAD, graded A+..F. Endpoint discovery is live + self-healing (measured 2026-08-22): Ookla/LibreSpeed picked by MEASURED RTT; Cloudflare clamped below the size it 403s; librespeed.org/backend 404 → its public server list; speed.hetzner.de NXDOMAIN → the .com mirror mesh; Hetzner RESETS on a query string → per-provider `cache_bust` off + a runtime self-heal. ⚠️ A zero-byte transfer MUST name its cause (`_record_error`/`_report_dead_transfer`) — a silent 0.00 Mbps is indistinguishable from a slow link. Network/measurement stack is stdlib-only, existing PyYAML reads config, never imports agent.*; actions full/download/upload/latency/validate/providers; artifact to <app>/Temp/NetSpeedCalculator; fail-safe preflight REFUSES rather than publish an untrustworthy number; INI_SECTION_NETSPEED_CALCULATOR; Ask-Execs tier D (saturates the link, ~100-200 MB metered) (canvas + chat_agent_netspeed_calculator)
│   │   │   ├── terminater/          # Terminater (#86, v1.88.0) — VISIBLE, user-supervised CMD / PowerShell terminals: types every key like a person (no paste), hand-over `<<USER:hint>>`, Esc takes the keyboard, hung-command detection, deterministic advisor; stdlib-only engine (terminater_engine / _conpty / _text) loaded BY PATH by terminal_hub.py; INI_SECTION_TERMINATER; Ask-Execs allowlist; docs/terminater.md (canvas + chat_agent_terminater)
│   │   ├── opus_client/            # Claude API client library
│   │   ├── imaging/                # Dual-backend image analysis (Claude + Qwen)
│   │   ├── services/               # filesystem.py, response_parser.py, agent_contracts.py, agent_paths.py, flow_spec.py, flow_compiler.py
│   │   │   ├── agent_contracts.py  # AgentContract registry — per-agent connection-field shape, parametrizer source-fields, secret_paths, never_starts_targets, exclude_from_validation; lru_cached, alias-normalized, disk-discovered + builtin overrides
│   │   │   ├── agent_paths.py      # Frozen/source-aware agent-pool path resolution + canvas-id → pool-name normalization (handles `Monitor Netstat` → `monitor_netstat`, `(2)` cardinal stripping)
│   │   │   ├── flow_spec.py        # `FlowNode` / `FlowConnection` / `FlowSpec` dataclasses + `normalize_flow_payload()` / `flow_spec_to_legacy_json()` — schema_version=2 in-memory representation that both surfaces (canvas snapshot AND chat tool-call log) compile through
│   │   │   └── flow_compiler.py    # `compile_flow_spec()` / `compile_flow_payload()` / `list_pool_agents_for_validation()` — wires connections per contract, redacts secrets, writes `config.yaml` + `interconnection-scheme.csv` to the session pool, used by both the Start sequence (mode='write') and the Validate dialog (mode='dry_run')
│   │   ├── doc_generation/         # refresh_project_docs.py, mardown_to_pdf.py
│   │   ├── templates/agent/        # HTML templates: agent_page.html (chat; toolbar has Multi-Turn / Exec-Report / ACPX / Ask-Execs checkboxes; navbar Panels ▾ + Config ▾ since 2026-09-25), agentic_control_panel.html (ACP, with the editor toolbar), prompt_flow_panel.html (Prompt Flow Panel, 2026-09-25), welcome.html, …
│   │   ├── static/agent/
│   │   │   ├── css/                # 27 stylesheets: ui_tokens.css / ui_shell.css / ui_splitters.css (the shared site theme, v1.80.0), agentic_control_panel.css, agent_page.css, markdown_canvas.css, tools_dialog.css, etc.
│   │   │   ├── js/                 # 60 JS modules (terminater_dock.js — the Terminals area — plus chat + ACP canvas incl. acp-editor-tools.js + shared/runtime + welcome + the Prompt Flow Panel's prompt-flow-panel-model.js / prompt-flow-panel.js; incl. dialog_policy.js, release_notes_renderer.js, welcome_enter_default.js the Model Brain's model_brain_tuning.js, the Markdown canvas's agent_page_markdown.js, the shared ui_splitters.js and the page-wide file_drop_router.js). Count with a file listing, never by hand
│   │   │   └── sounds/             # notification.wav, hypervisor_alert.wav
│   │   └── migrations/             # Django migrations — 217 total (0211 adds the Compact-mode switch `CompactState`, 0212 its `self_modify` field; 0213 adds `UsageDaily` for About ▸ Usage; 0214 maintains the live catalog; latest: 0217 (0215-0217 add Terminater: its Agent row, the Chat-Agent-Terminater Tool row and catalog prompts 127-129); rows remain append-only)
│   ├── manage.py                   # Django entrypoint; tees stdout/stderr into tlamatini.log; sets console window title + icon
│   ├── tlamatini.log               # Unified application log (console + Django loggers)
│   ├── jd-cli/                     # Bundled Java decompiler
│   └── staticfiles/                # Collected static files (WhiteNoise)
```

---

## Architecture Overview

```
Browser (Chat UI / ACP Workflow Designer)
    │ WebSocket (ws://)
    ▼
Django Channels (Daphne ASGI)
    │
    ├── RAG Pipeline (FAISS + BM25 hybrid retrieval, context budgeting)
    ├── Unified Agent (multi-turn tool loop, wrapped agent runtimes)
    └── MCP Services (System-Metrics via WebSocket, Files-Search via gRPC)
    │
    ▼
LLM Backends: Ollama (local) | Anthropic Claude (cloud) | Qwen (vision)
```

### Request Flow
1. User sends message via WebSocket (optionally with `multi_turn_enabled`, `exec_report_enabled`, `acpx_enabled`, `ask_execs_enabled`)
2. `AgentConsumer` receives and routes
3. Context determination (RAG loaded?)
4. Internet check (classify if web search needed)
5. Chain selection (RAG / Basic / Unified Agent)
6. Multi-Turn gate: checked = planner/dynamic binding; unchecked = legacy one-shot
7. ACPX gate: when `acpx_enabled=False`, `agent.acpx.filter_acpx_tools()` strips every ACPX/Skill tool name from the bound tool list before the planner / executor see them, forcing the system back onto its legacy Multi-Turn / one-shot behavior
7b. Ask-Execs gate (Multi-Turn-only): when `ask_execs_enabled=True`, the executor BLOCKS before tools classified as requiring approval by the current selective policy on a browser Proceed/Deny prompt, bridged by `agent/exec_permission.py::ExecPermissionBroker` (consumer registers a per-request broker keyed by user id; executor thread emits `exec_permission_request` onto the consumer loop via `run_coroutine_threadsafe` and waits on a `threading.Event`; the browser's `exec-permission-response` → `resolve_permission` unblocks it). **Deny halts the whole chain** and surfaces a red "Execution interrupted" banner; the round-trip is fail-safe (emit failure / Cancel / `close()` all resolve to *deny*). The flag must stay in `UnifiedAgentChain.invoke`'s payload-rebuild whitelist alongside `conversation_user_id` (same drop-on-rebuild bug class as `exec_report_enabled`). See `docs/claude/multi-turn.md` → *Ask Execs* and `docs/claude/recent-fixes.md` (2026-05-29)
8. Context prefetch (system/file MCP)
9. Execution loop (tool calls, wrapped agent monitoring, ACPX child-process drain); **every model step is wrapped by a per-request self-healing invoker** (`agent/self_healing.py::SelfHealingInvoker`, 2026-07-06) that retries distinct recovery tactics under a per-attempt watchdog (`unified_agent_llm_step_timeout_seconds`, 80 s) up to `unified_agent_llm_step_max_tactics` (4096) — so a transient model failure **never hangs, never discards work already done** (it degrades gracefully from the agents that already ran, preserving the Create-Flow button + Exec report), and **never yields a silent/untruthful answer** (a `recovery_preamble` always tells the user what happened, and live retry status is streamed to the chat via `register_status_broadcaster`). Only the user's Cancel or an exhausted tactic ladder stops it (`ModelStepUnrecoverable`). See `docs/claude/multi-turn.md` → *Self-healing model steps* and `docs/claude/recent-fixes.md` (2026-07-06)
9b. **Per-tool verdict (v1.48.15 vocabulary guard)**: after each wrapped agent returns, `agent/agent_verdict.py` decides SUCCESS/FAILED **deterministically** — it parses the agent's own `INI_SECTION` self-report into a typed AST and runs an ORDERED rule table over it, and **the agent's self-report OUTRANKS the process exit code**. A read-only diagnostic that reports an adverse finding (`invalid`, `findings`, `no_matches`, …) is a **SUCCESS** because the finding is the deliverable; degraded work (`tokens_only`, `compiled_with_errors`, `operator_required`, …), work not done, and agent errors stay red. Intact named completions are explicit greens, and unknown tokens fail open but are identified under `R8b`. The self-report is never dropped: on a key collision the process view stays under `<key>` and the agent view lands on `agent_<key>`. `agent/test_status_vocabulary.py` statically sweeps every pool agent so undeclared tokens and numeric `status:` interpolations cannot ship. See `docs/claude/exec-report.md` → *Success/failure classification* and `docs/claude/recent-fixes.md` (2026-08-16) Since v2.3.2 a row follows its run to the end (RUNNING / STOPPED while it has not ended), and an error the agent only logged makes a row without a `status:` red.
10. Streaming response via WebSocket; whenever Multi-Turn ran with **≥1 successfully-executed agent**, the chat header renders a **Create Flow** button that converts **only the successfully-executed** tool calls into a downloadable `.flw` (the browser POSTs the successful-only draft to `/agent/flow_from_tool_calls/`, which normalizes it through `FlowSpec` and redacts known secret fields before download). There is no whole-answer SUCCESS/FAILURE classifier (removed 2026-07-06)
11. Start sequence (canvas Start button) compiles the live snapshot through `/agent/compile_flow/` (mode=`write`) before it executes any agent — so a flow that was edited or loaded since the last write goes through the **same** Agent Contract validation as a `.flw` saved fresh, and Validate uses mode=`dry_run` to preview the same agent/config shape without touching disk

---

## How to Run

```bash
# From source
cd Tlamatini
python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
python Tlamatini/manage.py migrate
python Tlamatini/manage.py createsuperuser
python Tlamatini/manage.py runserver --noreload
# Visit http://127.0.0.1:8000/
```

> **`--noreload` is optional (since 2026-07-11):** plain `python Tlamatini/manage.py runserver` now boots clean and auto-reloads on code edits. It used to double-start the MCP helper ports `:8765` / `:50051` and crash with `WinError 10048`; fixed by a reloader-aware gate in `agent/apps.py`.

> **The web port is CONFIGURABLE (since v1.40.1 — 2026-07-13):** `8000` is only the *default*. Set **`django_port`** in `config.json` and **every** launch path honours it — the frozen double-click, the `.flw` association, the frozen browser auto-open, source `runserver`, and `startserver`. Resolver: `manage.py::_resolve_django_port()`; injector: `manage.py::_apply_configured_port()`. An explicit `[ipaddr:]port` on the command line (`runserver 9100`) always **wins**; resolution is **fail-open** (a missing / unreadable / out-of-range value falls back to 8000 and never blocks startup). Reason it exists: on a machine where Windows/Hyper-V has **reserved** port 8000, Tlamatini used to die with `WinError 10013` and the only escape was a rebuild. See `docs/claude/architecture.md` → *Configurable web port*.

Default credentials (installer builds): `user` / `changeme`

---

## Orphan-Process Cleanup (the `conhost.exe` reaper)

Tlamatini runs a three-tier reaper (`Tlamatini/agent/orphan_reaper.py`) that cleans up Windows `conhost.exe` companions and zombie descendants every console subprocess can leave behind. Without this, users were seeing `conhost.exe` processes lingering in Task Manager **bearing the Tlamatini icon** (conhost inherits the parent EXE's icon) and reasonably assuming Tlamatini was leaking processes.

| Tier | Hook point | Scope | Surfacing |
|---|---|---|---|
| **Tier 1** | `MultiTurnToolAgentExecutor._reap_after_tool()` in `mcp_agent.py` — after every Multi-Turn tool call in `_PROCESS_SPAWNING_TOOL_NAMES` (`execute_command`, `execute_file`, `unzip_file`, `decompile_java`, `googler`, `agent_starter/stopper/parametrizer`) plus every `chat_agent_*` and every `acp_*`. Also fires on the tool-exception path. | Zombie/dead descendants of `os.getpid()` + orphaned `conhost.exe` / `openconsole.exe` whose parent is in our tree or is gone. **No pool-cmdline scan** (cheap path). | Silent. Survivors accumulate on `self._orphan_survivors` and drop into `global_state['last_orphan_survivors']` for Tier 2 to surface. |
| **Tier 2** | `AgentConsumer._tier2_orphan_sweep()` in `consumers.py` — once, in a thread, **after** `process_llm_response` broadcasts the answer so the main reply is never delayed. Merges Tier 1 leftovers with Tier 2 survivors, de-duped by PID. | Same as Tier 1 **plus** the agent-pool cmdline scan (processes whose `cmdline` references `agents/pools/...` but are no longer tracked). | If anything survives **both** tiers, a SECOND `agent_message` is broadcast to the room listing every `name + PID` so the user can end them manually. Renderer: `orphan_reaper.format_survivors_message()` (returns `None` when survivors list is empty — common case). |
| **Tier 3** | `AgentConfig.ready()` in `apps.py` — registered next to the existing pool-directory cleanup on the `atexit` / SIGINT / SIGBREAK path. | Full sweep (self-tree + pool cmdline + console-host orphans). | Logs `--- [Tier-3 reaper] killed=… survivors=… errors=…` to `tlamatini.log`; survivors listed by `name (PID)` for post-mortem. |

Companion hardening — the reaper is paired with **spawn-site changes** that prevent most orphans from existing in the first place:
- `views.py::execute_starter_agent_view`, `execute_ender_agent_view`, `restart_agent_view`, `execute_flowcreator_view` now spawn with `CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW | DETACHED_PROCESS` and stdio piped to `DEVNULL`.
- `agent/acpx/runtime.py` adds `_windows_creationflags()` (same triple flag) and `_kill_process_tree()` (recursive descendant kill via psutil, terminate → wait 2s → kill).
- Every pool-agent script (`ender.py` and all 50+ siblings in `agents/<name>/<name>.py`) installs a top-of-module `subprocess.Popen.__init__` monkey-patch — `_chg_guarded_init` — that defaults `creationflags` to `CREATE_NO_WINDOW` unless the caller explicitly asked for a console (`CREATE_NEW_CONSOLE` / `DETACHED_PROCESS`). This is the seatbelt: even a future tool that forgets to pass the flag manually gets it for free.

Safety contract: **the reaper must never raise into the caller** — every external call is wrapped in `try/except`, every survivor is recorded rather than re-raised, and a `psutil`-import failure degrades silently. A cleanup that crashes the chat path is worse than the orphans it tries to kill. **It must also never close work that is still running (2026-12-31):** the Tier 1 and Tier 2 sweeps leave alone an agent named by its folder's `agent.pid`, one started less than 30 seconds ago, and the children of any running agent, also in another chat or in a flow. Only the shutdown sweep (Tier 3) closes everything.

When adding a new tool that spawns a console child: either (a) add the tool name to `_PROCESS_SPAWNING_TOOL_NAMES` in `mcp_agent.py` so Tier 1 runs after it, or (b) just rely on Tier 2 catching it (the pool-cmdline scan is wide enough that most cases are covered). Tier 3 is the backstop for either way.

---

## Truthful Exec-Report Verdicts — deterministic engine + closed vocabulary (2026-08-16, v1.48.15)

**Angela's demand:** if the execution really succeeded, the table must say **SUCCESS**; if it really errored and did not do the designated task at all, it must say **FAILED**. Both directions, every agent, no exceptions.

Until v1.48.2 the runtime collapsed **two different questions** into one string — PROCESS (*"did the child exit 0?"* — one bit) and AGENT (*"did the agent do the job, and what did it FIND?"* — a typed record). `tools._launch_wrapped_chat_agent` set `payload["status"]` from the exit code, and the attempt to lift the agent's own `status:` in used `payload.setdefault(...)`, a silent NO-OP on exactly that key — so the agent's truthful self-report was **discarded**. Live consequence: LaTeXer's linter, asked to check a deliberately broken document, found the bug exactly as designed and the Exec Report stamped it a red **FAILURE**.

`agent/agent_verdict.py` replaces the string-sniffing with a small expert system: a lexer/parser turns the `INI_SECTION` self-report into a typed AST (`SectionNode` → `KVNode` → coerced values), and an **ordered** production-rule table returns a `Verdict` carrying the rule id and the evidence that fired it — no model call, no heuristics, 100 % deterministic.

**Contract (do NOT weaken):**

- The agent's own self-report **OUTRANKS** the process exit code.
- A self-report is **NEVER** dropped or overwritten — on a key collision the process view stays under `<key>` and the agent view lands on `agent_<key>`; **both** survive.
- A **read-only diagnostic reporting an adverse finding has SUCCEEDED** — the finding is the DELIVERABLE. This is why the diagnostic rule **must outrank** the `success:` / `errors:` rules: a linter that worked perfectly reports `status: invalid` **and** `success: False` **and** `errors: 2` in the same breath, and the last two describe the **document**, not the agent.
- `WORK_DEGRADED_STATUSES` (`tokens_only`, `compiled_with_errors`, `operator_required`, …) are **FAILED** because the deliverable is compromised or absent; `WORK_NOT_DONE_STATUSES` (`refused`, `not_found`, `not_unique`, `engine_unavailable`, …) stay red because the requested work did not happen. A red row therefore means **no clean requested deliverable**, never merely "the diagnostic found something".
- `WORK_COMPLETED_STATUSES` gives intact completions a named, auditable green (`R7b`); an unknown status keeps fail-open compatibility but is quoted under `R8b.unknown_status` so the anomaly is visible.
- **A row follows its run to the end (v2.3.2).** A launch that is still going reads **RUNNING**, a stopped one **STOPPED**, and an agent without a sign of life is **FAILED**; never paint an unfinished run green. With no `status:` of its own, an ERROR line or a `NOTHING DONE: ` line in the agent's own log makes the row red (rules R1 and R7c); the agent's own status still wins.
- **FAIL-OPEN**: every parse/coercion error resolves to "no opinion" and falls through. Nothing here may raise into a caller.
- The status vocabulary has **exactly ONE definition**: five disjoint sets in `agent_verdict.py`, with `KNOWN_STATUSES` as their union. `mcp_agent` aliases the shared definitions — do **NOT** re-inline a second copy.
- `agent/test_status_vocabulary.py` AST-scans every pool agent, requires every literal status to belong to exactly one set, rejects malformed/unknown tokens, and rejects interpolated exit-code variables in `status:`. Kuberneter is the canonical fix: numeric `returncode`, explicit `success`, tokenized `status: ok|failed`.
- Stdlib-only and imports nothing from `agent.*`, so it can never create an import cycle between `tools.py` and `mcp_agent.py` (both import it) and behaves identically frozen and from source.

**If you author an agent**: its `status:` field is load-bearing — it is READ, not decoration. Reuse a token from `KNOWN_STATUSES`; put numeric process results in `returncode`/`exit_code`, never `status:`. A read-only diagnostic must exit `0` and report its finding in `status` / `errors`; never tie the process exit code to how clean the user's input was. Pinned by `agent/test_agent_verdict.py`, `agent/test_exec_report_verdict.py`, and the repository-wide `agent/test_status_vocabulary.py`. Full contract: `docs/claude/exec-report.md` → *Success/failure classification*; current story: `docs/claude/recent-fixes.md` (2026-08-16).

**If your agent does nothing**, log one line with `NOTHING DONE: <reason>` or an ERROR line. An attempt that a later one repairs is a WARNING, not an ERROR (v2.3.2). Pinned by `agent/test_exec_report_green_rows.py`.

**Waiting for an agent (v2.3.2).** `chat_agent_run_wait` returns when the agent finishes, however long it needs, and ends early only after three minutes without a sign of life (`agent/run_liveness.py`; `chat_agent_run_wait_hang_seconds` = 180, `0` = off; `chat_agent_run_wait_max_seconds` = 1800 in total). Slow is not stuck: a silent agent whose local model is working counts as alive. An agent that runs the user's own script has `runs_a_script=True` in its `ChatWrappedAgentSpec` (Executer, Pythonxer): for it, one printed line is a sign of life. Nothing is killed. While she waits, `tools._RunWaitNotes` shows a line in the chat about every 30 seconds ("Executer is still working, 1 minute so far.") and writes it in `tlamatini.log`. It is never saved and never read by the model ([31 December 2026](docs/changes/2026-12-31-wait-progress-line.md)). Contract: `docs/claude/multi-turn.md` → *Waiting for an agent*.

**The program's own limit is a different thing (v2.5.1).** Three general entries in `config.json`, never one per agent: `command_timeout_seconds` (24 hours: Executer, Pythonxer, SQLer, Mongoxer, and SSHer, Dockerer and Kuberneter, whose work is on another machine), `quick_task_timeout_seconds` (300: SCPer, Gitter, J-Decompiler, Analyzer, netstat) and `long_task_timeout_seconds` (1800: the firmware agents, LaTeXer, De-Compresser, the short Nmapper and Discoverer commands). An agent's own value (`timeout='900'` in the chat) wins; `null` means the general entry; at most one week. **Work that is still going on is never stopped (2027-01-01):** a general entry stops a program only after the limit AND 3 minutes without a sign of work (`_WorkWatch`: text, processor, data, of the program and everything it started); SSHer, Dockerer and Kuberneter, and direct commands such as `ssh` or `docker`, need 24 hours of silence; a named limit (`_OwnLimit`) is exact. Then the whole process tree is stopped, the run is FAILED, and the log says `timed out (900s limit)` with the real number. Run a program through the shared helper block (`_run_bounded`, `_stop_tree`), never `subprocess.run(timeout=…)`: on Windows that leaves the children alive. `_stop_tree` closes a child only when it started after its parent, and never the agent itself. In a window run, look for the result first and at the clock second, and once more after stopping. The command watchdog leaves alone the shells of a running agent script, because the agent's own limit ends them. Settings written after a script of several lines are read by `tools._split_settings_tail`, only when they exist in that agent's `config.yaml`. The same rule holds for the model agents, ACPX, Blenderer and Unrealer. Pinned by `agent/test_shared_time_limits.py` and `agent/test_valid_long_run_tests.py` (set `TLAMATINI_LONG_RUN_MINUTES=31` for the real-time part).

---

## ACPX must tell the truth — `--version` is not health, and exit 0 is not success (2026-09-07, v1.51.2)

**Angela's report:** a Multi-Turn ACPX research relay *"had a way to lot of huge problems"*.
Forensics from the installed build's own transcripts (`C:\Tlamatini\.tlamatini\acpx-state\`)
showed **five of six sessions failed** while the system reported health and success. Full
record + every measured string: `docs/claude/recent-fixes.md` (2026-09-07). Contract:
`docs/claude/acpx.md` → *The delivery verdict*. Coverage: `agent/acpx/tests.py` (65 → **92**).

**THE TWO LIES.** (1) `acp_doctor` ran `<cmd> --version` and nothing else — **all eight**
installed CLIs answered it with exit 0 while four were dead (gemini `IneligibleTierError`,
codex `unknown variant 'default'` in its own `config.toml`, claude *"Credit balance is too
low"*, copilot silent). (2) `claude -p` replied *"the web search was blocked — permission
wasn't granted"* and **exited 0**, so `acp_spawn` returned `ok: true`, the Exec Report row
went GREEN, and the LLM built six further calls on research that never existed. Same
silent-plausible-WRONG class as the PDFer missing-images and LaTeXer linter bugs.

**THE FIX IS ONE SHARED DEFINITION.** `agent/acpx/child_health.py` (stdlib-only, imports
nothing from `agent.*` — the `agent_verdict.py` discipline) answers *"did this child
deliver?"* for BOTH `runtime._oneshot_send_turn` (stamps the verdict on the `done` event) and
`runtime.readiness_probe` (powers `acp_doctor(deep=True)`). `tools._ok_unless_blocked` turns a
non-delivery into `ok: false` with a NAMED code, **keeping the full payload** so the LLM can
still read the transcript and kill the session.

**CONTRACTS (do NOT weaken):**
1. **A long, real answer is NEVER reclassified as a failure.** Only short/empty/letter-less
   output is scanned, and only its HEAD. A 3 KB briefing that mentions "rate limit" is a
   success.
2. **SHORT IS NOT EMPTY.** The first draft flagged a valid 7-char `PEER_OK` as `NO_OUTPUT` —
   exactly the false-failure class this exists to prevent. Chrome needs BOTH "long enough"
   AND "almost no letters".
3. **FAIL-OPEN everywhere** — unrecognised output is DELIVERED; a malformed `config.json`
   override is dropped; an unknown `transport` is discarded (honouring one hangs every spawn).
   Neither module may raise into a caller.
4. **`deep` stays OFF by default** — a readiness probe spends the user's money. `ready: null`
   means "this transport can't be probed without a session", never an invented verdict.
5. Do NOT soften `_ok_unless_blocked` back into an unconditional `_ok`.

**⚠️ THERE ARE TWO ACPX IMPLEMENTATIONS — CHECK BOTH.** `Tlamatini/agent/acpx/` powers the
Django chat; **`tlamatini_acpx.py`** (repo ROOT) is a separate Django-free implementation
backing the root stdio MCP server for external clients (Claude Code, Kimi). All three repairs
are in both, sharing ONE definition: `tlamatini_acpx.py` loads `child_health.py` **by file
path** (stdlib-only, so it loads outside Django) instead of keeping a copy that would drift.
The same pass gave that surface **env injection**, which it had never had — a key in
`acpx.agents.<id>.env` had never reached a child there.

**⚠️ NEVER SPAWN AN ACP CHILD THROUGH THE SHELL.** Measured 2026-09-07: **cmd.exe truncates
its command line at the first newline** — a 2,205-char multi-line prompt reached the child as
**40 chars**, silently, and the child answered the fragment. `shell=True` and `cmd.exe /d /s
/c` fail identically.

**⚠️ `agent/win_shim.py` IS THE ONE DEFINITION OF WINDOWS SPAWNING — do not grow a second.**
Stdlib-only, imports nothing from `agent.*`. It prefers a real `.exe`, rewrites an npm
(`"%dp0%\…"`) or pnpm (`"%~dp0\…"`) shim to `node.exe <script.js>` — byte-exact, 2,647/2,647 —
and asks for the shell only when neither is possible. **THREE subsystems delegate to it**,
because this same bug bit all three wearing different masks:

| subsystem | how it failed |
|---|---|
| **ACPX** (`acpx/windows_spawn.py`) | ran a `.cmd` with `shell=True` → prompt cut at the first newline |
| **the stdio MCP server** (`tlamatini_acpx.py`) | spawned it bare → hung to its timeout |
| **External MCPs** (`runtime_provisioner.resolve_spawn`) | `[WinError 2]` on every npm/pnpm server (see below) |

On the ACPX side the rewritten argv lands in **`ResolvedSpawn.extra_args`**, the slot every
caller already splats, so it needed **no change at any call site**; the two `--version` probes
keep `extra_args` (dropping it probes a bare `node --version`). Measured across Angela's nine
installed peers: **7 spawn with no shell at all**; kilocode and opencode use a shim shape
`win_shim` does not recognise, so they take the fail-open shell path and emit a LOUD warning
on a multi-line prompt. **Never "simplify" that warning away, and never widen the shell back.**

**⚠️ `resolve_spawn` MUST NOT PASS AN UNMANAGED COMMAND THROUGH BLIND.** It used to do
`if tool not in MANAGED_TOOLS: return [raw, *args], ""`, and because
`external_mcp_manager._resolve_argv` does `if argv: return argv`, that non-empty pass-through
made its OWN correct `.cmd`→COMSPEC fallback **unreachable dead code** — so every
npm/pnpm-installed MCP server with a bare command name died with `[WinError 2]`
(`deepwebresearch`, 2026-09-07). Outside `MANAGED_TOOLS` means *"we do not PROVISION this"*,
never *"we cannot RESOLVE this"*. `agent.win_shim` is imported fail-open in two places, so it
is in `build._FROZEN_REQUIRED_AGENT_MODULES` **and** has a `--hidden-import` — a fail-open
import cannot report its own absence. Coverage: **`agent/test_win_shim.py` (27 tests)**,
including a source guard that only `win_shim` may parse a shim path.

**⚠️ `config.json` CAN NOW REPAIR A PEER WITHOUT A REBUILD.** `build_agent_registry` honours
`spec_overrides`, so `acpx.agents.<id>` accepts **`args`, `transport`, `prompt_arg_flag`,
`prompt_subcommand_args`, the three drain budgets and `spawn_returns_immediately`** on top of
`command` / `env`. Five installed peers sat broken while each was one flag away and the only
way to pass it was to edit `agent_registry.py` and rebuild. When you add a peer or find one
misbehaving, **fix it in config first** — reach for `agent_registry.py` only to change a
shipped default for everyone. `OVERRIDABLE_SPEC_FIELDS` and `config._coerce_agents_spec` are
kept in step by a drift test.

---

## PDFer — 24 visual styles, semantic design and measured layouts (2026-09-15)

PDFer composes PDFs from Markdown, HTML, plain text and images, and merges or inspects existing PDFs. **24 explicit visual identities in five families** now sit alongside the **20 content themes**. The [signature collection](Tlamatini/agent/agents/pdfer/STYLES.md) is the canonical catalog, configuration reference and verification guide.

**Keep purpose and appearance separate.** `nuance` selects the document's semantic treatment, or detects it when empty. `style` selects playful/nursery, cyberpunk, cosmic, electronics or Tlamatini appearance; `auto` retains the existing semantic design. Names and aliases match exactly after normalization, never by fuzzy inference from source prose. Unknown styles retain the semantic theme and produce a diagnostic. Existing nuance aliases keep priority: `nuance: astronomy` still means `scientific_dark`, while `style: astronomy` means `astral_atlas`.

**Catalog and flow contract.** `mode: styles` lists IDs, labels, families and aliases with `status: inspected`; it writes no PDF. Other modes remain `auto|markdown|html|text|images|mixed|merge|info|validate`. Atelier renders report `style` and `style_family` alongside the existing `nuance`, `palette`, `layout_clean`, `repairs` and operation fields. Keep `pdfer.py`, `chat_agent_registry.py`, `config.yaml`, `agent_contracts._PARAMETRIZER_OUTPUT_FIELDS['pdfer']` and FlowCreator's reference aligned. Existing field names remain valid.

**Twelve flat helper siblings** live beside `pdfer.py`: `pdfer_color`, `pdfer_typography`, `pdfer_nuance`, `pdfer_theme`, `pdfer_ornament`, `pdfer_docmodel`, `pdfer_tables`, `pdfer_atelier`, `pdfer_audit`, `pdfer_consult`, plus **`pdfer_styles`** (the 24-style registry and palette/type defaults) and **`pdfer_artwork`** (original deterministic ReportLab vector art). Copy the complete template directory to a pool: it runs as `python pdfer.py` without a Django package context. The existing grouped atelier import can fall back to legacy rendering; the style catalog itself needs its style module.

**Layout and design contracts:**

1. Measure against the actual registered font and available frame. Table widths remain bounded; the last repair rung is `split_columns`. A 0.75-point measurement allowance prevents ordinary words breaking because the renderer and solver round widths differently. Unbroken tokens wrap without injected spaces.
2. Cover title/subtitle/author are measured before placement. An opaque reading area separates text from artwork. Long title/subtitle content continues onto later pages; only a repeated footer note may be shortened with an ellipsis after reserving the measured folio width. Small pages retain a usable frame.
3. Apply palette validation after style, seed and per-role overrides. Muted text, H3/H4, quotes, captions, footers and alternating table rows use the normal-text 4.5:1 floor; larger headings use their applicable floor. Check cover ink against its actual opaque background. Sparse host font families must not resolve bold text to an italic file.
4. **A style never raises the content's decoration ceiling.** Legal, clinical and financial treatments keep no ornament; confidence and precision constraints still apply. `decorations` can only lower the ceiling. Signature cover art occupies a clipped, text-free region when rich decoration is permitted.
5. `predominant_color` recolors the palette; explicit per-role/font/page settings take precedence. `background_mode` can change the ground while retaining style identity. `style: auto` preserves existing behavior.
6. Use stable SHA-256 seeds for artwork. Legacy raster cache keys include all palette roles and raster scale; the new cover art remains vector. Host font availability can still change the resolved typeface across machines.
7. `engine: auto` uses atelier unless custom `css` selects the legacy renderer. Signature styling does not redesign legacy CSS, image-only pages or existing merged PDFs.
8. `layout_audit: true` is the default. It reopens the finished PDF and measures glyph overlap, off-sheet ink, blank pages and contrast. `bleeds` and `frame_intrusions` remain distinct. **A saved PDF or `status: created` alone is not proof of a clean layout**; a blank `layout_clean` is not a pass. Report findings and repairs honestly.
9. `ollama_polish` and `ollama_design` remain off by default; unavailable optional services fall back to the existing content/design. The new styles add no runtime dependencies or downloads.

**Dated verification.** On 2026-09-15, the three PDFer suites passed **130 tests**; all **24 two-page style samples (48 pages)** had clean audits with no overlaps, bleeds, blank pages or contrast findings. Coverage includes A4 portrait/A5 landscape, long titles and subtitles, footer fitting, palette overrides, alias compatibility and reproducible artwork. These results describe those fixtures and the tested environment, not every possible document or an installed-build verification. The earlier 2026-09-06 audit recorded 22 documents/92 pages after the original table repair; its history remains in [recent fixes](docs/claude/recent-fixes.md).

**Keep generated previews disposable.** `scripts/verify_pdfer_styles.py` reproduces the gallery, per-style PDFs/PNGs and audit report under ignored `artifacts/pdfer-styles/`, plus ignored `output/pdf/pdfer-style-atlas.pdf`. They were removed after inspection. Keep the generator, source, tests and guide; do not commit regenerated preview assets.

---

## LaTeX Generation — the four defects that made it impossible (2026-08-11)

**Angela asked for a LaTeX document + PDF and got an EMPTY DIRECTORY.** The Exec
Report stored in the DB (`agent_agentmessage` id 50) confessed it: **LaTeXer had
only ever been called with `action='validate'`** — never asked to typeset —
while Pythonxer failed 4× and a PowerShell here-string failed once. LaTeXer was
not broken; **the road to it was**. Four independent defects, all now fixed.
Full line-by-line record: **`TlamatiniImprovementsByClaudeOnLaTeXer.md`** (repo
root). Pinned by `agent/test_latexer_verbatim_channel.py` (**19 tests**).

**1. The byte-exact channel was hardcoded to ONE agent.** `tools.py` gated its
verbatim/base64 immunity on `if spec.template_dir == "file_creator":`, so every
other agent got the generic coercion that collapses `\\` → `\`. **In LaTeX `\\`
is the ROW/LINE BREAK** — every table, matrix and title block was destroyed in
transit (measured: row-breaks `2 → 0`). Worse, the multi-line quote rule glued a
trailing `', filename='x.pdf'` INTO the document body and returned those keys
EMPTY. → Specs now DECLARE their literal fields in
**`ChatWrappedAgentSpec.verbatim_fields`** (file_creator `("content",)`; latexer
`("input_text","content","find_text","replace_text")`); `tools.py` honours
`<field>_b64` first, else re-extracts raw bytes, then
`_recover_swallowed_assignments()` splits off a trailing assignment tail **only
when EVERY key in it exists in that agent's own `config.yaml`** (so real prose is
never cut). `latexer.py::_decode_b64_fields()` decodes the four `*_b64` keys
(fail-open), and they exist in its `config.yaml` — **a missing key is silently
dropped by the assignment applier**. ⚠️ **When you add an agent that takes
literal source text, add its fields to `verbatim_fields`** — it is NOT automatic.

**2. The LLM client timeout was hardcoded to 120 s.** `mcp_agent.py` did
`client_kwargs.setdefault("timeout", 120.0)` and `rag/factory.py` had
`{'timeout': 120.0}` twice. A full Multi-Turn request carries the whole system
prompt **plus every bound tool schema (100+)**, so it ReadTimeout'd at *exactly*
120.0 s on every attempt and self-healing retried forever — while a one-line
probe of the SAME model answered in **1 second**. It is REQUEST SIZE, not a
broken model; the same ReadTimeout notes appear in Angela's ORIGINAL failed
answer. → **`llm_client_timeout_seconds`** (new, fail-open to 120) via
`mcp_agent.resolve_llm_client_timeout()`, used by mcp_agent + both factory sites,
logged as `--- [LLM-TIMEOUT] one Ollama call may take up to Ns ---`. Config: 600,
with `unified_agent_llm_step_timeout_seconds` raised to **900** — ⚠️ **the
watchdog MUST exceed the client bound**, or it abandons the attempt first and
reproduces the symptom with a different number.

**3. The DESTRUCTIVE `bisect` rung fired on an infrastructure blip.** Rung 7
(`model`) timed out on a 60 KB `.tex`, so rung 8 quarantined block 10 and a
27-page CLEAN pdf became a 26-page **DEGRADED** one with Angela's content
deleted. → `latexer.py::_model_rung_never_answered(trace)` now SKIPS bisect when
the model was merely **unreachable** (timeout/connection/refused), records the
skip in the audit trace, and **fail-SAFEs to True (protect the document)** on any
doubt — the opposite direction from the usual fail-open, deliberately, because
losing the user's work is the worst outcome available. `repair_model_timeout`
180 → **600**. ⚠️ Do NOT relax this guard and do NOT move `bisect` off last.

**4. Nothing ever told her the job was DONE.** A clean 27-page/0-error PDF
existed at 14:55; she kept "improving" it for 50+ iterations (v2, v3, a 57 KB
`fix_latex.py`) until one of her own edits broke it → `degraded` → *"compile did
not succeed"* → an unbounded repair loop over an already-good deliverable. →
A clean build now prepends a hard STOP as `notes.insert(0, …)` (the FIRST line
the model reads): *"DONE — a CLEAN PDF now exists: `<path>` (N pages, 0 errors).
THE DOCUMENT IS FINISHED. Do NOT recompile / improve / edit / make a _v2 …
report this absolute path and STOP."* Attached **only** to the `result["ok"]`
branch — a degraded build must still read as a problem.

**Proven end-to-end** through the real chat GUI (visible Chrome,
`.claude/skills/tlamatini-daily-chat-test/harness/latexer_openmp_e2e.py`, verdict
= filesystem truth not prose): Tlamatini wrote a **61,951-char `.tex`** (log:
`file_creator.content re-extracted VERBATIM (61951 chars, no escape decoding)`)
and compiled **`OpenMPCompleteGuide.pdf` — 27 pages, 716,421 bytes, 0 errors**.

---

## Binary-Content Guard on Context Loading (2026-07-26)

Every file entering the RAG context/embedding chain is screened for **binary content** by `agent/rag/binary_guard.py` before it is read as text. Binary files are dropped through the *same* mechanism as the user's **Context ▸ Set file type omissions** list (a `ValueError` swallowed by `DirectoryLoader(silent_errors=True)`), and **every drop is named in `tlamatini.log`** with the grep-able `--- [BINARY-GUARD]` prefix — in frozen and source mode alike, since `manage.py` tees stdout into the log before Django boots.

The two filters are **complementary**: the omissions list decides on the **name** (what the user chooses to ignore), the guard decides on the **bytes** (what is binary no matter what it is called — the `.pyc`, the vendored `.so`, the `.faiss` index, the screenshot dropped into a project folder).

Detection is a short-circuiting cascade, cheapest test first, with **at most ONE `read()` of ONE 8 KiB block** per file: extension denylist (zero I/O) → sample → empty → **BOM** → magic signatures → NUL byte → control-byte ratio → UTF-8 decodability. Wired at **all three** `DirectoryLoader` call sites in `agent/rag/factory.py`.

**Two contracts that must NOT be weakened:** (a) **FAIL-OPEN** — any error, any uncertainty, any malformed config value resolves to "load it as text", because a guard that wrongly drops a file silently deletes the user's real context; (b) **the BOM stage must stay ahead of the NUL stage**, or every UTF-16 document (legitimately full of `0x00`) silently vanishes. Toggle with `binary_context_detection` in `config.json`. Coverage: `agent/test_binary_guard.py` (45 tests). Full contract: `docs/claude/architecture.md` and `docs/claude/recent-fixes.md` (2026-07-26).


## 🛡️ The CONSOLE SHIELD — clicking the console must NEVER freeze Tlamatini (2026-09-10)

**Angela's report:** *"sometimes users when click the screen to copy a segment of the log file or just click it to make sure the window be the active window the core of Tlamatini stop working! … thinks that Tlamatini simply hanged."*

**ROOT CAUSE.** Windows consoles ship with **QuickEdit Mode ON**: a click or drag inside the window puts the console into SELECTION mode and **`WriteConsoleW` stops returning**. It does not fail — it **BLOCKS** for as long as the selection is held. ⚠️ **A block is not an exception**, so the `try/except` around the console write could never catch it, which is exactly why the symptom read as a *hang*. `SetConsoleMode` appeared **nowhere** in the tree before this change.

**IT WAS WORSE THAN "the console pauses."** `_TeeStream.write()` wrote the **console FIRST** and `tlamatini.log` **SECOND**, so one mouse click froze the calling thread, **the log file itself** (the durable record held hostage by the cosmetic one — which is why the log *also* stopped growing and made the freeze look total), and then every other thread as each reached the same line. Django, Channels, the Multi-Turn executor and every pool agent log — so the whole app stopped.

**TWO LAYERED DEFENCES, deliberately opposite in scope:**

| | Mechanism | Scope |
|---|---|---|
| **1** | **`console_quick_edit: false`** (`manage.py::_apply_console_quick_edit_policy`) clears `ENABLE_QUICK_EDIT_INPUT` and `ENABLE_MOUSE_INPUT`, so a click cannot pause the window and Ctrl + wheel still changes its font size | **FROZEN builds ONLY** |
| **2** | **`manage.py::_ConsoleWriter`** — the console becomes a sink that cannot apply backpressure: chunks go to a **bounded queue** drained by **ONE daemon thread** | **BOTH modes, never gated** |

Defence 1 is what the user *sees*; defence 2 is what guarantees correctness and covers everything the flag cannot reach — a source run, **Windows Terminal** (which ignores QuickEdit but obeys the mouse bit), a stalled pipe, and anyone who sets the knob back to `true` to keep mouse-copy.

**CONTRACTS — do NOT weaken:**
1. **The log file is written BEFORE the console is queued.** Reversing the sink order restores the original bug in full.
2. **`submit()` never blocks and never raises** — it is on the hot path of every `print()`.
3. The queue is **BOUNDED** (10,000 chunks), drops the **OLDEST**, and **a drop is NEVER silent** (screen *and* `tlamatini.log`). **Console chunks may be dropped; LOG LINES NEVER ARE.**
4. ⚠️ **Lock ordering is one-way** — never nest `_TeeStream._LOG_LOCK` and `_ConsoleWriter._cond`, or you trade a console freeze for a **deadlock**.
5. ⚠️ **User tags stay on the CALLER's thread** — `_USER_TAG_HOOK` reads a **ContextVar**, so tagging on the drain thread would turn every `[a3]` into the drain thread's identity.
6. ⚠️⚠️ **CTRL+C (`ENABLE_PROCESSED_INPUT`, 0x0001) is FORCED ON, VERIFIED, and ROLLED BACK on doubt.** Different bit, **same DWORD** — which is how programs silently lose it. Losing it here also loses the SIGINT that runs the **Tier-3 orphan reaper** and the pool cleanup. QuickEdit and mouse input (`ENABLE_MOUSE_INPUT`, 0x0010) are the **only** bits that function may ever clear, and they go together: with QuickEdit off and mouse input on, the window gives Ctrl + wheel to the program and its font zoom is lost (fixed in v2.2.2). **Fail toward Ctrl+C, always.**
7. ⚠️ **Disabling QuickEdit is FROZEN-ONLY and the SHIELD is NOT — do not "make them consistent."** Console mode belongs to the **console**: from source it is the developer's own terminal and **outlives** Tlamatini, so the flag would leave their shell unable to select text after exit (save-and-restore was rejected — a hard kill skips `atexit`). The shield is ungated because the freeze is **identical** in dev.
8. **`console_quick_edit` SHIPS `false`; the CODE FALLBACK is `true`.** Two different defaults, both deliberate — and it shipped `true` for one day and produced the exact hang-looking symptom this exists to remove: *"LOG MUST BE STILL INCREMENTING, I DONT CARE IF THE STUPID USER CANT COPY CONTENT FROM THE CONSOLE WINDOW"*. **Invisible correctness is indistinguishable from a hang.** Copy with **right-click ▸ Mark**.
9. **Fail-open everywhere** — nothing here may raise into a caller.

Coverage: `agent/test_console_shield.py` (**30 tests**). Contract: `docs/claude/architecture.md` → *The CONSOLE SHIELD*; full audit record: `TlamatiniConsoleShieldByClaude.md`; dated entry: `docs/claude/recent-fixes.md` (2026-09-10).

---

## ⏎ ENTER is the default action on the welcome page (2026-09-10)

After login, `welcome.html` offers exactly two things — **Go to Chat** and **Logout** — and everyone who lands there is going to the chat. Now **pressing Enter takes you straight in**, with nothing clicked, tabbed or focused first. NEW `agent/static/agent/js/welcome_enter_default.js` (self-contained IIFE, **no cross-file globals**) plus two template lines: `id="go-to-chat"` on the existing link and the `<script>` with the usual `?v={{ STATIC_VERSION }}`. No backend, no view, no config key, no dependency.

**TWO LAYERS:** the link is **focused** on ready so the **browser itself** activates it on Enter (its focus ring shows the user where the key will go), and a **document-level `keydown` fallback** catches Enter when focus was never granted.

**⚠️ The fallback DEFERS to `document.activeElement` — that deferral is the whole point.** It does nothing whenever something activatable already holds focus (`a, button, input, textarea, select, [contenteditable]`), because firing Enter blindly would send a user who Tabbed to **Logout** to the **chat** instead. **Enter belongs to the browser whenever the browser already has a target for it.** It also ignores Alt/Ctrl/Meta/Shift chords, a mid-IME composition (`event.isComposing`), and an event another handler already claimed (`defaultPrevented`). **FAIL-OPEN**: every step is guarded and both buttons always still work by mouse — a broken shortcut must never cost the user the page itself. Contract: `docs/claude/frontend.md` → *Welcome page*.

---

## 🔇 Whisperer LISTENS — the silence gate is the default (2026-09-11)

**Angela's ask:** *"By default operate while recording based on a sound detection gate … when a silence of more than 10 seconds (configurable) is detected then stop recording"*, with the countdown visible in the console bar that already appears.

**`record_seconds` IS THE MODE SWITCH.** `0` (the new default) = no duration was given, so keep recording while the speaker is still talking; any number = record exactly that long with the gate OFF. This is the idiom already sitting one line above it in the same `config.yaml` (`sample_rate: 0` = the native rate). Companions: `silence_timeout_seconds` (**3.5** since 2026-09-18; it shipped at 10), `silence_gate` (auto/on/off), `max_record_seconds` (300 ceiling), `silence_threshold_db` (0 = measure the room).

**CONTRACTS — do NOT weaken:**

1. **The noise floor STARTS pessimistically low**, so the first threshold is the absolute **−50 dBFS** floor and somebody who begins talking on sample one is heard. A gate that "listens to the room first" mistakes that speaker's own voice for the room and gates them out — **the worst failure available here**, because it cuts a person off mid-sentence and reads as a crash.
2. **Unbroken "voice" for 15 s re-baselines the room** to the quietest block of that stretch. A steady −45 dBFS fan sits ABOVE the starting threshold, so without this the gate would never fire at all. People breathe; fans do not.
3. **The floor is never updated from a block we believe is speech**, or a long sentence raises the floor over its own voice.
4. **`SilenceGate.feed()` runs in the PortAudio callback**: plain float arithmetic only — no lock, no logging, no allocation, no disk. A callback that blocks drops samples, and dropped samples are a wrong transcript.
5. **The blocking `sd.rec` fallback CANNOT gate** (no callback) — it records a fixed length and **SAYS SO** (`stop_reason: fixed_fallback`). Silently recording 30 s and still calling it gated is the plausible-but-wrong deliverable this agent must never produce.
6. **`duration_seconds` is the length ACTUALLY captured**, never the length requested.
7. **The 4 new `INI_SECTION_WHISPERER` fields were APPENDED, never renamed** (`capture_mode`, `stop_reason`, `silence_timeout_seconds`, `speech_seconds`), kept in step with `agent_contracts._PARAMETRIZER_OUTPUT_FIELDS['whisperer']`.
8. **In fixed mode the painted console line is byte-for-byte what it always was.** Only a gated run grows the silence bar.

**⚠️ THE HIGHEST RISK IS THE MODEL'S HABIT, NOT THE CODE.** The tool description used to say *"records record_seconds (default 30)"*, so Tlamatini would keep volunteering a duration, the gate would never fire, and the feature would be invisible **while looking like it worked**. It now says **DO NOT PASS record_seconds UNLESS THE USER NAMED A DURATION**, pinned by `test_tool_description_tells_the_model_not_to_volunteer_a_duration`. **A FlowHypervisor note matters too**: a gated Whisperer waiting for a human is silent and healthy for up to 5 minutes — `monitoring-prompt.pmt` → *WHISPERER SPECIAL NOTES* tells the watchdog not to flag it. Full contract: `docs/claude/agents.md` → *Whisperer*; story: `docs/claude/recent-fixes.md` (2026-09-11); coverage `agent/test_whisperer_agent.py` (69 tests).

---

## 📏 The context gauge is REAL — Ollama's own numbers, exact in both modes (2026-09-28)

Angela: *"make that gauge counter to be real, NOT FAKE ... SO BETTER YOU DONT LIE!"* The ring shows Ollama's own `prompt_eval_count` for the exact request (`N tokens REAL`, paired by `seq`) and the ceiling from `/api/show`; an estimate is labelled `est.` until Ollama answers. At rest it shows the NEXT request, rebuilt by `agent/context_baseline.py` with the main chain's OWN builders and probed once (`num_predict=1`, cached by wire hash) at every change point (open, Clear history, Clear context, context loaded, answer finished, toolbar toggles). **Main chain only, per user** — out-of-band calls (Prompter, rewriter, summarizer, ACPX) never reach the ring. The visible lab proves every byte: live = prediction + the question + (Multi-Turn) the planner's `bytes_plan`. ⚠️ Do NOT re-inline the shared builders, narrow the question dedupe in `build_request_messages` (the question used to go out TWICE), or bring back the System-Metrics "No system context required for this question." placeholder (sent with every one-shot question; removed on Angela's decision — the sidecar now sends nothing when no metrics are needed). Contract: `docs/claude/architecture.md` → *The REAL context gauge*; story: `recent-fixes.md` (2026-09-28); proof: `context_gauge_real_lab.py` (60/60). Shipped in **`v1.72.1`**.

---

## 🗑️ Drop — erase ONE message from the chat AND from what the model reads (2026-09-30, shipped in `v1.73.0`)

Angela: *"the LLM most process the history of messages as if the deleted messages have never been existed and previous messages and posterior messages to the deleted one must stay there untouched, AND FOR BOTH TYPE OF MESSAGES."* Every chat card (user's and Tlamatini's) has a **Drop** button beside Copy. A themed `tlmConfirm` (Cancel focused, red **Drop**; Escape/✕ = Cancel) says what will happen; Drop sends a `drop-message` frame and `consumers.delete_message_for_user` deletes that `AgentMessage` row. **No reconnect** — the history the model reads is re-read from the DB on EVERY request (`DBChatHistoryLoader.load(limit=8)`, no cache, no summary), so a deleted row is simply gone and the 8-message window slides back one. Contracts (do NOT weaken): **only the owner's row** is deleted (filtered by `conversation_user`); dropping a prompt also deletes the `Referenced Rephrase:` rows saved right after it (they carry the same words and reappear on reload) but **never** the answer or anything else; **refused while an answer is running** (`_active_run`); the `message-dropped` frame carries `message_ids` so every open tab removes every deleted card; the id comes from `save_message(...).pk` on all three save paths (greeting, prompt, answer) and from `views.initial_messages`. ⚠️ **The `memory` External MCP is SEPARATE** — a fact she wrote to the knowledge graph (`%LOCALAPPDATA%\Tlamatini\memory\memory.json`, shared by every install) survives a Drop, and the dialog says so. A test must never write into that graph. Coverage: `agent/test_drop_message.py`; visible proof `.claude/skills/tlamatini-daily-chat-test/harness/drop_message_visible.py` (42/42, incl. the context ring: after each drop a new REAL count arrives, matches the server log, and ends lower than before). Story: `docs/claude/recent-fixes.md` (2026-09-30).

---

## 🗜️ Compact mode — every request fits the model it is sent to (2026-10-01, shipped in `v1.74.0`; the SWITCH 2026-10-02, shipped in `v1.75.0`)

Angela: *"if the model is too small, reduce everything!, but if it is big, include complete context!, and of course all the one-shot invokes must work using small models"*. Her installed `qwen2.5:latest` (32,768 tokens, split between request slots by `OLLAMA_NUM_PARALLEL=2`) was handed the complete ~52K-token request; Ollama silently kept only the tail (`prompt_eval_count=16386`). Every request is now fitted by `agent/context_fitter.py` + `CapabilityAwareToolAgentExecutor.fit_request`, and since 2026-10-02 COMPACT is a **real switch the user can see and drive** — the toolbar's **Compact mode** box (`agent/compact_mode.py`, model `CompactState`, migration 0211):

- **Ticking it REALLY unticks the rows** behind Config ▸ Configure MCPs, Configure Agents and ACPX-Skills — every MCP, tool, agent and skill — except **System-Metrics, Files-Search, Current-Time and Tlamatini-Controller**, and pauses the External MCPs (the active list is saved, then restored). The user then ticks back, one by one, ONLY what she needs ("DEACTIVATE System Metrics … ACTIVATE FOR EXAMPLE ESPHomer"). **Unticking it re-ticks EVERY row.** A Compact request binds EXACTLY what is ticked (`get_mcp_tools`: a gate with no row reads OFF while Compact is on) with the compact prompt; FULL sends the complete request byte for byte.
- **STRICT = locked ON.** A model that cannot hold **everything activated** (`get_mcp_tools(ignore_gates=True)` + the full prompt, against the REAL window) switches the box ON by itself (`[COMPACT] Compact mode ON (automatic …)`) and locks it — greyed with 🔒; a click explains why; the server refuses a forged untick. A big model unlocks it and **keeps Compact ON** with her picks until she unticks it.
- **Rows apply AT ONCE.** A saved dialog → `compact_mode.after_toggles_saved` chains each agent to its tool row (ticking PDFer ticks Chat-Agent-PDFer, plus `Chat-Agent-Run-Wait/Status` in Compact), copies every row into `global_state` and moves `toggles_version`; the cached executor re-reads its tools on the next request. **No "restart the agent" any more.** `apps.py` keeps each agent's choice across restarts (it used to reset all to on).
- **The gauge tells the truth**: the legend reads **CONTEXT-WINDOW**; the % may pass 100 (`OVER`); a request Ollama cut shows `CUT · read X of ≈Y tokens · N%`. The Configure dialogs price every row (`compact_costs.js`, `GET /agent/compact_mode/costs/`) and project the selection live (green / amber / red "does NOT fit"). An answer produced from a CUT request carries a **CONTEXT-WINDOW warning** line in the chat (re-fit 3×, then the 4th attempt is answered from what the model read — her selection is never dropped behind her back).
- `constants.ERROR_AGENT_NOT_READY` is ONE message (the 4 inline copies are gone) and now says *"make sure your request can be fitted in the CONTEXT WINDOW"*; since 2026-10-09 it speaks in the first person (*"I'm sorry, {name}, I can't process your requests right now…"*) and TeleTlamatini matches both that wording and the old one.

⚠️ A local model's `/api/show` `context_length` is NOT its per-request window. `context_compact_mode` = `auto` (default) | `always` (strict) | `never` (never locked). New tools are registered in **`tools.tool_gate_table()`** — the ONE table both binding and the cost labels read. Proof: unit `agent/test_compact_mode_switch.py`; visible `compact_switch_visible.py` (qwen2.5 local + a free cloud model with no question asked). Contract: `docs/claude/architecture.md` → *Compact mode*; story: `docs/claude/recent-fixes.md` (2026-10-02).

⚠️ **A model's VERDICT never re-measures (2026-10-08, `v1.76.0`).** `compact_mode.VERDICT_KINDS` (`capacity`, `self_modify_fit`): a verdict updates every tab's box and STOPS there — no row re-send, no re-measure. `note_capacity` keeps ONE shared note of the current model, so before this two chat pages on two different models re-measured each other forever: Angela's install logged 61,779 lines in one evening, and on dev two idle pages produced 1,081 row re-sends and 209,006 log lines in 60 seconds (0 after the fix). Proof: `agent/test_compact_mode_pingpong.py`; visible `compact_pingpong_visible.py`.

---

## 🧠 Self-modify — her self-knowledge, switchable, only where it exists (2026-10-03, shipped in `v1.76.0`)

Angela: *"enable/disable self-modify and if and only if the model can fit it (similar to Compact mode) … MAKE THEM VISIBLE IF THE COMPILATION WAS OF TYPE --self-modify OTHERWISE COMPLETELY HIDDEN"* and *"THE DEV MODE MUST ALWAYS BE LIKE --self-modify MODE"*. A toolbar box **Self-modify** (`#self-modify-toggle`, after Compact mode), owned by `self_modify_switch.js`; the switch lives in `agent/compact_mode.py` (`CompactState.self_modify`, migration 0212, **ON by default**).

- **Who sees it**: `rag/config.self_modify_available()` — a **source run of this checkout is ALWAYS self-able** (folder or no folder); a **frozen** build only when `build.py --self-modify` bundled `TlamatiniSourceCode/` beside the exe. Otherwise the box **and its script are not rendered at all** (`{% if self_modify_available %}`, set by `views.agent_page`), and the prompt carries the old one-line "not-self-able-modify" notice.
- **What it does**: ON sends the identity bullets + the whole `<self_knowledge>` section (Tlamatini.md, measured **size measured from the current document per request**) exactly as before; OFF replaces the bullets with `SELF_MODIFY_OFF_NOTICE` (she must not read/edit/rebuild her own code) and drops the section. `rag/config.apply_self_modify_switch()` recomputes the exact injected text from the files (`self_knowledge_segments()`), so **no marker ever stays in a prompt**; every builder reads it — `_build_system_prompt(self_knowledge=…)`, the executor cache key `__self__`, the Compact prompt (appended only when it fits), `unified._non_tool_system_prompt`, and the factory's tool-less chains (read when built).
- **If and only if it fits**: `fit_request` measures the request WITHOUT it, adds it, and `note_self_modify(fits=…)` keeps the verdict; a model that cannot hold it shows the box **unticked, greyed, `Self-modify 🔒`**, a click explains why (themed `tlmAlert`), and the server **refuses a forged tick** (`set_self_modify` → `refused: too_small`). Her choice is never rewritten: the box unlocks by itself on a big model. ⚠️ Compact mode's STRICT check is measured **without** the self-knowledge (`_everything_static_chars(self_knowledge=False)`) — Self-modify must never lock Compact mode ON by itself.

⚠️ **`build.py` ERASES `Tlamatini/db.sqlite3` and wipes `dist/`** (where release zips sit) before it builds — never run it casually to "test the frozen mode". Frozen behaviour is covered by `FrozenPageTests` (the real view rendered under `sys.frozen`). Proof: unit `agent/test_self_modify_switch.py` (+ `test_self_modify_gate.py`); visible `self_modify_visible.py` (qwen2.5 locked OFF + a forged tick refused; a free cloud model: with the same 119 tools ON is 117,517 bytes bigger at rest than OFF — 28/28). Story: `docs/claude/recent-fixes.md` (2026-10-03).

---
## 🧬 The Model Brain — every model tuned from formal sources (2026-10-08, `v1.76.0`)

Angela: *"MAKE IT DYNAMIC BY MODEL IN TLAMATINI brain … do not hardwire code in Tlamatini for using GLM-5.3 OR GLM-5.2!!!"* and *"Taken from the formal documentation from the models from ollama dont just put idiot stupid timers in Tlamatini"*. `agent/model_brain.py` (+ `model_brain_chat.py`, `model_brain_views.py`, `model_profiles.json`) configures EVERY model Tlamatini calls, from formal sources, in this order: an explicit `model_brain_overrides` entry › the sourced knowledge base `model_profiles.json` (GLM-5, DeepSeek-V4, MiniMax-M3, Gemma 4, Qwen 3.5, Qwen 2.5, gpt-oss, Kimi, Mistral Large 3, Nemotron 3 — every entry cites its vendor model card / Hugging Face `generation_config.json` / API docs) › a profile LEARNED once, in the background, for an unknown model (its ollama.com page and Hugging Face `generation_config.json`, saved to `%LOCALAPPDATA%\Tlamatini\model_brain\model_profiles.learned.json`, outside the install so it survives updates) › the Modelfile parameters Ollama publishes (`/api/show`) › the model's own defaults.

- **Sampling and thinking per model**: temperature, top_p, top_k, repeat_penalty, presence_penalty and the `think` level the model publishes; `num_ctx` is clamped to the model's REAL `context_length`. Each chain logs `--- [MODEL-BRAIN] model=… | sampling: … [formal profile '…'] | thinking: … | num_ctx=…` and then its sources.
- **The model's reasoning comes back inside the tool loop**: `BrainChatOllama` (langchain-ollama 0.2.1 has no `think`/`thinking` field) sends `think` only when the installed client accepts that value, and hands the model its own reasoning back inside the CURRENT tool loop, as Z.ai interleaved thinking, OpenAI harmony, DeepSeek, Moonshot and Gemma 4 all require; it is dropped across user turns. Live: glm-5.3 step 2 generated 170 tokens after 3,277 at step 1. The context gauge counts that reasoning (estimate within +1.3 % .. +5.9 % of Ollama's `prompt_eval_count` over 9 steps).
- **Config ▸ Models ▸ Save opens the Auto-tuning dialog** (`model_brain_tuning.js` / `.css`; `GET /agent/model_brain/models/`, `POST /agent/model_brain/tune/`): every configured model is shown being tuned, with the sources each value came from.
- **Keys**: `model_brain` = `auto` (default) | `off` (the legacy fixed 0.0 / 1.2 / 20 sampling, exactly); `model_brain_research` on/off; `model_brain_keep_reasoning` on/off; `model_brain_overrides` per model (full name, base name or `re:<regex>`) — an explicit override always wins.
- ⚠️ **The stall timers are GONE and must not come back.** `llm_liveness.py` (first-chunk / stall clocks) and the "write long files in pieces" prompt rule were erased: a timer cannot tell a dead call from a slow one, so it threw finished work away and retried from scratch. Measured with Ollama's own numbers: reading the prompt is not the bottleneck on Ollama cloud (a 169K-token prompt reached its first byte in 5.5 s on glm-5.2 and 11.2 s on glm-5.3 cold, ~1 s cached); the time is the GENERATED reasoning. File-Creator keeps `append` as an offered capability (one 36K-character document: 260 s in one call, 298 s in pieces).

Carried by `build.py` (`--add-data` for the knowledge base, hidden imports, `_FROZEN_REQUIRED_AGENT_MODULES`). Proof: unit `agent/test_model_brain.py`; visible `model_brain_visible.py` (25/25 in dev, 2026-10-08). Story: `docs/claude/recent-fixes.md` (2026-10-08); contract: `docs/claude/architecture.md` → *The Model Brain*.

---

## 🎨 The console is coloured by level and knows what draws it (2026-10-08, `v1.76.0`)

Angela: *"make the log to be rendered with multicolor depending on debug, info, warn, error, fatals"* and *"make sure the type of console is assured"*. `manage.py::_ConsoleColorizer` paints the WINDOW only (`console_colors`, ships `true`): errors and tracebacks red, CRITICAL/FATAL white on red, warnings yellow, debug grey, successes green; plain INFO keeps the console's own colour with `--- [TAG]` cyan and the user tag `[a3]` magenta. `tlamatini.log` stays plain text — `_TeeStream._plain` even strips the codes Django prints into its access log. At startup `_console_host()` measures which program draws the window (window class `ConsoleWindowClass` = classic conhost; `PseudoConsoleWindow` = a terminal app, named by its OWNER PROCESS: Windows Terminal, VS Code, Antigravity) and logs `--- [CONSOLE] host: … | code page …`. ⚠️ **Windows Terminal is Windows 11's default console**; it ignores the QuickEdit flag, so the queue shield is what protects it.

Contracts (do NOT weaken): painting runs ONLY on the drain thread; every painted piece closes its colour in the same write; the text itself is never changed; a pipe or a file never receives a colour code; `NO_COLOR` is honoured (Claude Code sets it for every program it launches, so a visible colour test must remove it); virtual-terminal processing is only ever ADDED and read back (both modes); the UTF-8 code page is set in FROZEN builds only; `_plain` hands back anything that is not text unchanged, because it runs outside the file write's `try`. Proof: `agent/test_console_colors.py`. Contract: `docs/claude/architecture.md` → *Console colours and the console TYPE*.

---

## 📄 A refused PDF says why — two accounts in one browser (2026-10-08, `v1.76.0`)

Angela's install refused `tutorial_6.pdf` with only *"This PDF context is unavailable"*, and the header stayed on *"pending context"*, even after Clear canvas. Not a regression: a second account signed in from the same browser. A sign-in replaces the session cookie of EVERY open tab, while an open chat WebSocket keeps its first user, so the upload went out as dodoati (user 4) and the angela chat (user 2) rightly refused another account's package. Now `pdf_context.PdfContextAccountMismatch` names the cause and the fix (*"… a different Tlamatini account … Reload this page (F5) …"*); the consumer logs `--- [PDF-CONTEXT] refused for user N: …` (the refusal used to leave no trace); `restorePendingContextSelection()` puts the header back; and the progress dialog marks the step that was running **Failed** instead of leaving "Working…" with a moving bar. A forged or broken token still gets the plain refusal. Proof: `agent/test_pdf_context.py`; visible `pdf_context_visible.py` (20/20 in dev: one account loads; a second account in the same browser is refused with the reason; the header comes back; reloading as the message says loads the same PDF).

---

## 🗣️ Tlamatini speaks in the first person, to the user by name (2026-10-09, shipped in `v1.77.0`)

Angela's direction: every fixed line Tlamatini sends to the chat (and the avatar reads aloud) is written the way she talks — first person, warm, and to the user **by name**: *"I'm ready, Angela! You can start chatting with me now."*, *"I'm working on your request, Angela. Please wait a moment."*, *"I've cleared our chat history, Angela, and I'm connected again."* The lines live in `agent/constants.py`; `display_name(user)` picks the name (first word of the first name, else the username with a capital letter, else nothing; never raises) and `say(template, name)` fills `{name}` — with no name the placeholder and its comma vanish (*"I'm ready, {name}!"* → *"I'm ready!"*). `consumers.py` sends every line through `self._say(...)`, including lines that used to be written inline there. The Compact mode / Self-modify replies, the Drop refusals, the CONTEXT-WINDOW cut warning (`compact_mode`), the orphan-reaper heads-up, the embedding-memory warning, the *"I've saved the file … for you"* line and the Ask-Execs denial banner speak the same way, and the avatar's own completion and cancel lines name the user too.

⚠️ **Several of these lines are RECOGNISED BY THEIR WORDS.** Change a phrase in `constants.py` and update its matchers in the same pass, or the chat page stops knowing it is busy / ready / restored: `agent_page_ui.js` (`isBusyMessageRequest`, `isBusyMessageContext`, `isSessionRestoredInfoMessage`), `agent_page_chat.js` (the context-directory error branch), `avatar.js` (`classify()`), `agents/teletlamatini/teletlamatini.py` (`_NOISE_SUBSTRINGS_LOWER`, `_FAILURE_SUBSTRINGS_LOWER`) and the daily-chat-test harness markers. **The old third-person phrases stay in every matcher on purpose**, so a saved chat history or an older server still reads correctly. A user-supplied value (`{omissions}`, `{touched}`) is filled AFTER `say()`, so the user's own text is never expanded. `avatar.js` classifies *"I can't process your requests"* as an error, never as the answer, and recognises its own voice-send acknowledgement by meaning, because the server may use the first name while the page knows only the username. Coverage: `agent/test_compact_mode_switch.py::MessageAndPageTests`; story: `docs/claude/recent-fixes.md` (2026-10-09).

---

## 🧹 The uninstaller keeps the user's Templates/ (2026-10-09, commit `0520dc97`, shipped in `v1.77.0`)

Uninstalling `C:\Tlamatini` erased the code Angela kept in `Templates/` — the uninstaller's own keep-list (`uninstall.py::PRESERVED_WHEN_NOT_EMPTY`) never had it, while the installer and the self-update always kept it. Angela's rule, now the code: **`application`, `applications`, `content_generated`, `context_files`, `doc_generated` and `Templates` are kept whenever they hold a file; `Temp/` is always erased; `agents/` is always kept.** The window's warning and the confirmation name the same folders, and every kept name must also be in `preserved_user_state.json` (a test enforces it). ⚠️ **Who gets the fix:** a fresh install or a reinstall with the new Installer copies the new `Uninstaller.exe` (`install.py::_copy_uninstaller` overwrites it); an **in-app update keeps the OLD `Uninstaller.exe`** — it is never inside `pkg.zip`, it is in the `$Preserve` set, and the update code that runs is the old install's `self_update.py`, which deletes the extracted bundle before the swap. See `docs/self-management-carriage.md`; story `docs/claude/recent-fixes.md` (2026-10-09); coverage `agent/test_uninstaller_mechanics.py`.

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

Maintainer contract: `usage_provider.py` owns authoritative `/api/balance` data;
`usage_tracking.py` records completed main-chat calls in `UsageDaily` (0213).
Never substitute rolling spend for monthly usage, estimate plan allowances, or
label local model graphs as account-wide. Keep the endpoint authenticated/read-only,
the menu usable while busy, and all backend/template/static/migration carriers aligned.

## 📐 The message box shrinks when her avatar is undocked (2026-10-10, commit `113eddc4`, shipped in `v1.78.0`)

With the avatar undocked (floating), the chat input form can be dragged down to its own action buttons plus a 6 px guard — the old 30% floor is gone; the toolbar, context gauge, attachment chips and dictation status count with their measured heights (`agent_page_layout.js`; a ResizeObserver re-clamps on every change). Docking her again restores room for the portrait above the buttons. The divider takes the keyboard too: arrows move it 1 %, Shift+arrows 5 %, Home or a double-click gives the smallest box, End the tallest, Escape ends a pointer drag, and screen readers hear *"Message composer N pixels high"*. Short windows scroll the composer inside itself; the page fills the real viewport, a collapsed navbar opens over the workspace, and a 640 px minimum workspace pans on narrow screens. `dialog_policy.js::fitDialog` keeps jQuery UI dialogs inside the window after opening, dragging and resizing, short native dialogs scroll as whole cards, and the avatar never covers a modal. Evidence: 18 composer and 38 viewport checks in a verified visible Chrome window (layout only — not a physical phone, and 20% zoom was unavailable). Record and visible harness: `docs/changes/2026-10-10-composer-resize.md`. ⚠️ Do not bring back the 30% floor.

## 🖼️ The docked avatar follows both dividers (2026-10-13, commit `63a62cc1`, shipped in `v1.83.0`)

The vertical composer divider now shrinks the DOCKED portrait as well as the message box. It used to reserve the portrait's current width as the composer's minimum height, so a wide portrait locked the box. The dock's side is `max(120, floor(min(25 % of the form width, available portrait height)))`, where the available height excludes the measured Send/Mic row and the existing insets; the 120 px dock leaves a 106 px face and a 22 px resize handle. The initial quarter-width portrait is kept until the user first moves the bar, and the composer's minimum reserves only 120 px plus its controls — ⚠️ never the avatar's current width, because feeding the current size back into the minimum is exactly what locked vertical shrinking. `agent_page_layout.js` sets the form's `--tlm-avatar-docked-size`, `avatar.css` applies it only while docked, and `avatar_size.js` keeps floating geometry and persistence. At 1440 CSS px the portrait went from 282 px to 120 px, returning about 162 px to the chat history. Verified in headed Chrome: 19 docked-avatar and 18 existing composer checkpoints, plus 7 focused source tests. Credited to Tlamatini's-AutoBot. Record: `docs/changes/2026-10-13-docked-avatar-divider.md`.

## 🖼️ Image-Interpreter reads a comma-separated list of images (2026-10-09, commit `0e6fc72d`, shipped in `v1.78.0`)

`image_interpreter.py::resolve_image_paths` now splits a comma-separated value into entries, resolves each one exactly as a single value is resolved, merges the results and drops repeats while keeping their order; a value that is itself one existing file is never split (a file name may contain a comma), and an entry that resolves to nothing is logged as a warning. The commit — the one the `v1.78.0` tag points to — is credited to **Tlamatini's-AutoBot**: a repair Tlamatini made to her own agent through self-modify. ⚠️ No automated test was added with it.

## 🧩 The setup windows recover instead of half-finishing (2026-10-12, shipped in `v1.82.0`)

`Installer.exe` and `Uninstaller.exe` (`install.py` / `uninstall.py`) now share ONE window, `setup_wizard.py`: the Tlamatini palette, keyboard controls, a destination/review page, real progress and result details that stay on screen. The action row is a window row of its own and is removed while work runs, so the clipped button strips are gone; long paths and large fonts scroll the body, and Escape or the title-bar ✕ during work leaves the operation running and says so. Errors stay in the window with **Retry** and **Change folder**, and every run writes a private transcript to `%LOCALAPPDATA%\Tlamatini\SetupLogs` (the result page shows its path).

- **`setup_recovery.py`** prepares and VERIFIES a recovery copy before installation or removal changes a file. Its journal lives in `Temp/.setup-recovery` inside the chosen installation, and the next setup run restores an interrupted transaction first. A failed restoration keeps the journal and the copies and says so; it never claims a rollback that did not happen. A locked file is retried for at most five seconds, then named together with the program holding it when Windows can tell (Restart Manager, queried read-only; it never closes another program).
- **`setup_windows.py`** snapshots only Tlamatini's own registry trees, its values in shared keys and its Desktop shortcut, and restores only that scope; Windows UserChoice and other programs' Open With entries are never touched. Installed Apps removal is verified, and an ownerless entry is reported as needing repair, not as gone.
- PowerShell helpers run non-interactive, bounded to 120 s inside a Windows job (a timeout closes the job and its descendants); a session mutex refuses a second setup at the same time; `CreateShortcut.ps1` no longer waits on `Read-Host` and reports a failed shortcut instead of swallowing it. `setup_logging.py` writes the transcripts. Both executables carry the Tlamatini icon.
- The preservation contract is unchanged: `agents/` always stays; `application`, `applications`, `content_generated`, `context_files`, `doc_generated` and `Templates` stay whenever they hold a file; `Temp/` is removed after the recovery copy is cleaned up.

⚠️ These are custom EXE recovery mechanics, NOT MSI transactions. Measured on 2026-10-11/12, all in visible windows: 52/52 source UI checkpoints, 28/28 recovery/helper checks, 21/21 uninstaller lifecycle checks and 61/61 mechanics/process-ownership tests. In the desktop campaign five real installations passed their independent audits and four real removals passed; the fifth removal stopped safely before deleting anything, because a Chrome renderer started by the headed crash test had inherited the installation's `Temp` as its `TEMP` and still held a file there. ⚠️ A registry read from a development console saw keys that the same read-only script, launched from Explorer, did not; only checks run in the desktop launch context certify Windows integration. An in-app update still keeps the OLD `Uninstaller.exe`; only a new Installer delivers this window. Guide: `docs/setup-wizards.md`; research and sources: `docs/setup-lifecycle-research.md`.

## 📝 Markdown files open as a page in the chat canvas (2026-10-11, shipped in `v1.82.0`)

Open, Refresh, a file dropped on the canvas, a generated-file link and **Context ▸ Set file as context** treat `.md` / `.markdown` (any case) as Markdown. The canvas opens in **Preview** (CommonMark plus GitHub-flavored tables, task lists, strikethrough, fenced code through the existing highlighter, and safe embedded HTML such as `<details>`); **Source** opens the editable CodeMirror buffer with line numbers (since v1.89.0). `agent_page_markdown.js` + `markdown_canvas.css` use **locally vendored** Marked 18.1.0 and DOMPurify 3.4.16 (no CDN; pinned with integrity and licenses by `scripts/vendor_frontend.py`); the sanitizer allowlists HTML and attributes, scopes ids, removes active markup and restricts resource protocols. **Choose folder** resolves relative images and links to other Markdown files from files the user selects (they stay on the device; a relative URL never reaches an application endpoint; remote images load with no referrer). ⚠️ **Copy**, **Use as context** and **Save** always take the Markdown SOURCE — Save persists the current editor buffer while preserving the source encoding/BOM and line endings — never the flattened preview. Math and Mermaid are not added. Verified 2026-10-11: 30/30 visible checkpoints (`scripts/markdown_canvas_visible.py`, isolated database, headed Chrome). Cache suffix at that change: `-markdown-canvas-1`. Contract: `docs/markdown-canvas.md`.

## 🎨 One look for every page — the GUI standardization (2026-10-11, shipped in `v1.80.0`)

Every first-party page — the chat, the Agentic Control Panel, the Prompt Flow Panel, login, welcome, the Usage dialog, the PDF viewer frame and the Django admin (new `templates/admin/base_site.html` + `admin_theme.css`, which keeps Django's light/dark/auto switch) — shares one slate/teal identity from `ui_tokens.css`; login/welcome use `entry_pages.css`, the workspaces add `ui_shell.css` and `ui_splitters.css`, and **`dialog_theme.css` stays LAST**. `ui_splitters.js` owns pointer capture and interrupted-drag cleanup for all five pane dividers (each layout adapter still owns its bounds and storage): one grip, arrows 1 %, Shift+arrows 5 %, Home/End, and Escape / blur / pointer-cancel / lost-capture cleanup everywhere. The side divider now looks exactly like the composer divider (commit `15e7da98`; `test_drag_divider_look.py`, 26/26 visible checks). jQuery UI dialogs resize from all eight edges and corners (keyboard on the south-east grip), plain footer buttons get the shared look, and the overlay sits above the expanded navbar — at 400 % zoom a modal used to hide under the menu. The floating avatar's corner resize gained pointer capture and keyboard control. Verified 2026-10-11: 175 source tests passed (2 platform skips), 17 composer + 38 zoom/responsive + 13 commentary checkpoints and all eight dialog resize directions, all visibly. Record: `docs/changes/2026-10-11-ui-sweep.md`; contract: `docs/claude/frontend.md` → *Shared site theme and resizing*.

## 🎬 Video-Analyzer reads web links by itself (2026-10-11, shipped in `v1.79.0`)

Hand Video-Analyzer a YouTube (or other site) link and it downloads ONE item itself through the flat sibling `video_fetch.py` — the sound only for `transcription`, the picture (up to `download.max_height`, 720) for `summary` / `robotics` — into `<app>/Temp/video-analysis/downloads`, joining picture and sound with PyAV when ffmpeg is absent. It prefers a private, self-updating yt-dlp (the bundled `yt-dlp==2026.8.19` is the fallback), updates it once and retries on a download failure, and NAMES every failure (`video_unavailable`, `login_required`, `network`, `unsupported_url`, `timeout`, `download_failed`, …). The chat parser no longer reads a link's `?v=` as a setting, a request written in prose fills the link and the mode from its own words, and `INI_SECTION_VIDEO_ANALYZER` APPENDS `source_url` / `source_title`. ⚠️ The model hands links straight to Video-Analyzer and NEVER installs a downloader itself (tool description + `prompt.pmt`). Proof: 141 unit tests and the visible chat run `video_link_visible.py` (12/12). Story: `docs/claude/recent-fixes.md` (2026-10-11).

## 🧯 A wrongly worded request is not a fatal analysis error (2026-10-12, commit `91ff8453`, shipped in `v1.83.0`)

When the wrapped-agent launcher refuses a call BEFORE the agent starts — a setting the agent does not have, or a mandatory one missing — it now returns `error_kind: "request"`, and `tools._is_visual_start_failure` keeps that refusal from raising the red **Fatal analysis errors** dialog and its sound for Image-Interpreter / Video-Analyzer: no vision or speech model ran, and the model corrects the call on its next try. A real start failure still raises the dialog. Video-Analyzer's tool description now says there is NO `transcription.engine` setting (`engine=` belongs to Whisperer; transcription always runs local faster-whisper), and a test keeps that sentence true against its `config.yaml`. Pinned by `agent/test_visual_fatal_errors.py::RequestRefusalIsNotFatalTests` (5 tests); credited to Tlamatini's-AutoBot. It ships in `v1.83.0`.

## Carried release — v1.90.0 (2026-10-22)

**v1.90.0 (tagged 2026-10-22)** brings Interactor: a live tutor inside the editable chat canvas. It reads the exact unsaved buffer, types a small teaching segment, hands the next field to the learner and offers optional local completions. It carries v1.89.0’s CodeMirror editor and native Save As, plus tab-visibility recovery, narrow-canvas layout and account-wizard intent fixes. That source line had **86 workflow agents, 67 wrapped chat agents, 110 built-in tools (21 + 67 + 12 + 10), and 219 migrations**. Interactor is a module/tool, not an additional workflow agent. The tag resolves to `ebc5c3b4`; its GitHub release ("Tlamatini v1.90.0 Win11x64") was published on 2026-10-22 and was marked Latest at that time. `main`/`origin/main` continues after the tag (`d274f89c`, `8c577d3a`, `939acf6b`, `5403fa49`) and reported 1.90.0 at that time; migration 0219 makes the catalog's account wizard ask for local Notifier pop-ups at its checkpoints. Source tests and an existing frozen-package check are dated separately; this documentation does not certify a newly built executable. See the [v1.90.0 release record](docs/changes/2026-10-22-v1.90.0.md).

It carries **`v1.84.0`** (tagged 2026-10-15 at `1a8c5093`; maintenance: catalog/config sanitization and test-fixture scrubbing, with no published release of its own) and **`v1.83.0`** (tagged 2026-10-14 at `a2914019`, published 2026-10-14): the page-wide file-drop router, the docked avatar that follows both composer dividers (`63a62cc1`) and a wrongly worded image/video request that is no longer fatal (`91ff8453`).

It carries **`v1.82.0`** (tagged 2026-10-12): annotated tag `v1.82.0` at `880a335e`, pushed — *"Release v1.82.0 Installation/Uninstallation mechanisms: way too improved!."* It names the new setup windows (see *The setup windows recover* above) and also carries the Markdown canvas. ⚠️ **There is no `v1.81.0` tag** — the number was skipped. It was **published on GitHub on 2026-10-12** ("Tlamatini Release v1.82.0 Win11x64"; it was marked Latest until v1.83.0 replaced it on 2026-10-14). Its asset `Tlamatini_Release_v1.82.0_Win11x64.zip` (1,925,216,664 bytes) was a `--self-modify` build (its `pkg.zip` held `TlamatiniSourceCode/`) and carried the setup windows, the Markdown canvas, the GUI standardization and Video-Analyzer's web links; the three changes of v1.83.0 came after it. No migration was added after 0213; only the frontend counts moved (58 JS modules, 26 stylesheets).

It carries **`v1.80.0`** (tagged 2026-10-11): annotated tag at `82099963`, pushed — *"Release v1.80.0 Standarization stage completed of the GUI elements in every HTML page of Tlamatini."* — the GUI standardization (see *One look for every page* above); and **`v1.79.0`** (tagged 2026-10-11): annotated tag at `5f549868`, pushed — *"Release v1.79.0 Video-Analizer agent way too improved!."* — Video-Analyzer's web links (see *Video-Analyzer reads web links* above). Neither has a published release of its own; both reach users through v1.82.0 and v1.83.0.

It carries **`v1.78.0`** (tagged 2026-10-10): annotated tag `v1.78.0`, pushed — *"Release v1.78.0 Implementing the About -> Usage dialog."* It names the **About ▸ Usage** dialog (see *About → Usage* above). ⚠️ The tag itself points to `0e6fc72d` (Image-Interpreter's comma-separated image list, see above); the Usage commit `7460a147` landed on `main` ONE commit after the tag, and `113eddc4` (the message box that shrinks when the avatar is undocked, plus Usage's outage recovery) one commit after that — the same shape as `v1.76.0`. The tag is pushed, so it is never moved. A build or source run of `main` made before the `v1.79.0` tag reported the bare `1.78.0`. It was **published on GitHub on 2026-10-10** (marked Latest; checked with `gh release list` the same night), so **About ▸ Check for updates** delivered v1.78.0 until v1.82.0 was published on 2026-10-12. ⚠️ Its GitHub release title still reads *"Tlamatini Release v1.77.0 Win11x64"*; the tag and the asset (`Tlamatini_Release_v1.78.0_Win11x64.zip`) are v1.78.0. The published zip is byte-identical (SHA-256) to the local `dist/` build, and its files match `113eddc4`, so it carries the Usage dialog, the message-box resize and the Image-Interpreter fix. Migration 0213 (`UsageDaily`) reaches existing installs through the post-update `migrate`.

It carries **`v1.77.0`** (tagged 2026-10-09): annotated tag `v1.77.0` at `052bfe0f`, pushed — *"Release v1.77.0 Making Tlamatini speak every fixed chat line in the first person and to the user by name, with the word matchers, the avatar and the Telegram bridge updated to recognise both the new and the old wording."* It carries the two changes made on `main` after the v1.76.0 release: every fixed chat line in the first person and to the user by name (`052bfe0f`; see *Tlamatini speaks in the first person* above) and an uninstaller that keeps `Templates/` and the other folders holding the user's files (`0520dc97`; see *The uninstaller keeps the user's Templates/* above). A build or source run of `main` made before the `v1.78.0` tag reported the bare `1.77.0`. It was **published on GitHub on 2026-10-09** (marked Latest), so **About ▸ Check for updates** delivered v1.77.0 until v1.78.0 was published on 2026-10-10 — but an in-app update keeps the OLD `Uninstaller.exe`, so the Templates fix reaches only fresh installs and reinstalls made with the new Installer.

It carries **`v1.76.0`** (tagged 2026-10-08): annotated tag `v1.76.0`, pushed — *"Release v1.76.0 Implementin the Model Brain tunning system (comes into action everytime user config any model."* It names the **Model Brain** (see the section above). ⚠️ The tag itself points to `953ad2d8` (LaTeXer's `<name>.DEGRADED.pdf` naming and region-only model repair); the Model Brain commit `72799950` — which also carries the coloured console and its console-type check, the PDF account-mismatch message, the Compact-mode verdict fix and File-Creator `append` — landed on `main` ONE commit after the tag and is pushed too. A build or source run of `main` made before the `v1.77.0` tag reported the bare `1.76.0` and carried all of it; the tag is pushed, so it is never moved. It was **published on GitHub on 2026-10-09** ("Tlamatini Release v1.76.0 Win11x64", marked Latest; checked with `gh release list` the same day), and its release notes describe the Model Brain, which exists only on `main` after the tag, so the published build was made from `main` and carries it. **About ▸ Check for updates** delivered v1.76.0 until v1.77.0 was published on 2026-10-09. Since v1.75.0 it gathers: the **Self-modify** switch (`70aeeb87`); at most four stop sequences per Ollama request and fail-open history summaries; the Prompt Flow Panel's static User Commentary and separate User Input step, graphical rich-text commentary and Run-output resizing; the Windows `.flw` / `.fpmt` file-association lifecycle; time limits on the context sidecars' own Ollama calls; uninstaller fixes; the security whitelist v2 for every install (Controlled Folder Access); Mover destination preservation; LaTeXer delivery truth, layout findings, `.DEGRADED.pdf` naming and region-only model repair; and document and capture agents that keep a finished file when Windows blocks the folder.

It carries **`v1.75.0`** (annotated tag at `f7eb53ff`, 2026-10-03) — *"Release v1.75.0 Making Compact mode a real checkbox: it unticks the real Configure rows, locks ON for a small model, prices every row, and warns when a request is cut."* The toolbar's **Compact mode** box became a real switch the user drives (see the *Compact mode* section above). It was **published on GitHub on 2026-10-03** ("Tlamatini Release v1.75.0 Win11x64", marked Latest; checked with `gh release list` the same day), so **About ▸ Check for updates** delivered v1.75.0 until v1.76.0 was published on 2026-10-09. Angela's own v1.75.0 install, built from `main` that morning just before the release went up, already carries the Self-modify switch (migration 0212) and the four-stop-sequence fix; the annotated tag itself still points to `f7eb53ff`. The **Self-modify** switch (`70aeeb87`, 2026-10-03) landed on `main` right after that tag and ships in `v1.76.0` (see the *Self-modify* section above). It carries **`v1.74.0`** (annotated tag at `c1fadb90`, 2026-10-01) — *"Release v1.74.0 Making every request fit the model it is sent to: Compact mode for small models, the complete context for big ones, and readable answer tables."* A model whose real window cannot hold Tlamatini's complete request now gets a COMPACT one (System-Metrics, Files-Search and Current-Time only; ACPX and External MCPs paused; in v1.74.0 a dialog and a badge said so — the badge is gone since v1.75.0), a model that can hold it gets the complete request byte for byte, and every answer table is kept readable (see the *Compact mode* section above). It was published on GitHub on 2026-10-01; until then **About ▸ Check for updates** delivered v1.73.0. It carries **`v1.73.1`** (`757b0edc`, a tag with no published release) — Config ▸ Models asks the CONFIGURED Ollama, with its token, for the model catalog instead of the browser's local one — which stands on **`v1.73.0`** (tag at `606470bb`, published 2026-09-30) — *"Release v1.73.0 Implemented the Drop button, which erases one message from the chat AND from the history the model reads."* Every chat card, the user's and Tlamatini's, has a **Drop** button beside Copy; after a themed confirmation (Cancel focused, Escape and ✕ cancel) that one `AgentMessage` row is deleted, so from the next question on the model answers as if it had never existed while the messages before and after it stay untouched — no reconnect, refused while an answer is running, and a note in the `memory` External MCP is NOT erased (see the *Drop* section above). It was the latest *published* release ("Tlamatini Release v1.73.0 Win11x64", checked with `gh release list` on 2026-09-30) until v1.74.0 was published on 2026-10-01. It carries **`v1.72.4`** (`323c1051`, published 2026-09-29) — Crawler and Googler read a page's text with a stack of open tags instead of a counter, so a void element, an omitted `</head>` or a stray `<svg/>` can no longer swallow the rest of the page, and a plain-text safety net replaces any parse that kept less than a quarter of the page's text — and logs a WARNING saying so. That in turn carries two tags with no published release of their own: **`v1.72.3`** (`87db1df8`) — the chat avatar's lips now open and close clearly while she speaks, never wider than her own open-mouth portrait, plus a small refinement of the general prompt — and **`v1.72.2`** (`524a67ff`) — Googler and Crawler became block- and hang-proof: one deadline bounds every run, a CAPTCHA, bot wall or rate limit is reported as `blocked` instead of being read as content, and a search or crawl that read nothing says so plainly instead of returning silence. Those stand on **`v1.72.1`** (`df709d78`, published 2026-09-28): the REAL context gauge — the ring beside the message box shows Ollama's own token count for the exact request (`N tokens REAL`), exact in both one-shot and Multi-Turn — plus the removal of the one-shot System-Metrics "No system context required for this question." line. It follows `v1.72.0` (tag at `e3668a47`, published 2026-09-28): the direct chat microphone and the **Config ▸ Mic** settings. `v1.71.0` (`512973fb`) predates the microphone and has no published release. Runtime version comes from the resolver; feature availability also depends on build contents.


**Current version: v2.5.3**. Tlamatini distinguishes voice input from text on each turn. In Voice Mode she waits until you finish a long request: after 5 s of speech only the sound gate's silence ends your turn (up to three minutes), and up to 12,000 characters of the turn reach the model. Click Talk while her avatar is speaking and the avatar stops at once (no other Tlamatini page speaks while Voice Mode is on), and her avatar and Voice Mode say every toolbar checkbox in the same words. The setup windows install to exactly the folder you type, Abort undoes everything, and `--install-dir`/`--unattended` run setup from scripts. While she works, a **Steer** button beside Cancel sends what you type to her running request, just like Enter. In Voice Mode you can give spoken commands, run Multi-Turn and answer Ask Execs by voice, and choose her voice in Config → Voice Mode, and she listens on the graphics card when there is one. You can also talk over her (she pauses, and stops if you keep talking), and the speech model loads from disk. Steering keeps the message box open while she works, and Voice Mode (Talk, Ctrl+Alt+V) answers sentence by sentence. Torrenter adds account-owned downloads to chat and the Agentic Control Panel. Live Editor and Terminater accept up to 250 WPM. The updater carries the uninstaller and preserves the vault. Release builds lease the Python environment for their requirements fingerprint.

**The carried v1.60.0 line enhances the entire chain of visual agents.** The document family gained a third member — **PPTXer**, the editable-deck composer (36 named treatments = 24 automatic content treatments + 12 explicit visual styles, 17 font pairings, measured full-text pagination that continues long content onto a new slide instead of truncating it, and a native-render audit) — while **PDFer** gained **24** explicit visual identities in five families alongside its 20 semantic themes, and **LaTeXer** gained **30** signature styles in six families, discoverable with `action: list_styles` (no TeX installed required). Alongside them the desktop-control and flow contracts were tightened: Mouser resolves explicit physical, window and screenshot coordinates; Keyboarder binds Unicode/key delivery to a verified window; Shoter publishes its capture geometry; Parametrizer derives its parser registry from the live contracts and validates complete typed mappings; and FlowCreator selects from the complete installed catalog and validates the generated graph before publishing. ⚠️ **`input_sent` is delivery evidence, not proof the application accepted the input** — a failed or interrupted input segment must be observed before replay. Contracts: `docs/desktop-input-and-flow-contracts.md`, `docs/agent-coverage.md`, and the three `STYLES.md` guides.

**The carried v1.51.9 tag repairs the Ollama sampler, opens the Catalog with VOICE COMMANDS, and makes the uninstaller refuse to destroy the user's own work.** `ollama_repeat_penalty` shipped at **1.9** — roughly double any documented ceiling — and it was emptying answers: these are reasoning models, so pushed that hard they spend the whole turn thinking and return empty `content` (measured at **196,003** and once **3,101,216** characters of thinking). It now ships at **1.2**, `ollama_repeat_last_n` is finally WIRED (it had been unsent for months, so setting it did nothing) at **256**, and `ollama_num_ctx` reads the real **1,048,576** instead of a number that described nothing — with the caveat that ⚠️ **this failure is HEAVY-TAILED and must never be tuned from one run** (one 6-trial cell scored 0/6, eight trials of the same cell scored 7/8, at `temperature` 0.0). Full contract: `docs/claude/architecture.md` → *Ollama sampler settings*. Alongside it the Catalog of Prompts gained a **VOICE COMMANDS** section at index 0 (ahead of Getting Started; removed again in v1.96.1) turning the sound gate into a user-facing feature — you speak, Whisperer transcribes, and the transcript becomes the prompt; the **uninstaller** now refuses to run while Tlamatini is still up and never deletes the user's own content; and `chat_agent_run_wait` stopped burning its entire timeout instead of returning the moment the run finished.

**v1.51.7 makes Whisperer LISTEN instead of counting seconds, and gives the avatar a real mouth.** Whisperer used to record a flat `record_seconds: 30`, which cuts a sentence in half or leaves you listening to an empty room. The default is now a **SOUND GATE**: it keeps recording while you are still talking and stops on its own after a window of silence (`silence_timeout_seconds` — it shipped at 10 s and is **3.5 s** since 2026-09-18), bounded by a 300-second ceiling. The obstacle was never the audio — it was telling *"no duration given"* from *"you asked for 30 seconds"*, since `record_seconds` always held a number; solved with the idiom already one line above it in the same config, so **`record_seconds: 0` means "listen until the speaker stops"** exactly as `sample_rate: 0` means the native rate, and any number you name turns the gate off and is honoured to the sample. `SilenceGate` is fed one RMS per ~20 ms block from INSIDE the PortAudio callback (plain float arithmetic — no lock, no logging, no allocation: a callback that blocks drops samples, and dropped samples are a wrong transcript), tracking the room with an asymmetric noise floor that starts deliberately sensitive so **a speaker who begins talking on sample one is heard** — a gate that "listens to the room first" mistakes that speaker for the room and cuts them off mid-sentence — while unbroken "voice" for 15 s re-baselines the room, because a steady fan is not a person. The console REC bar grew a live silence countdown, `duration_seconds` now reports what was actually captured rather than what was requested, and the blocking `sd.rec` fallback cannot gate so it **says so** instead of quietly pretending. The highest risk was never the code but the model's habit of volunteering `record_seconds`, so the tool description now forbids it unless the user named a duration, pinned by a test. Alongside it the chat **avatar** replaced a `setInterval(…, 150)` metronome with a 2-D canvas compositor whose eyes and mouth are continuous values blending the same four portraits, driven by `speechSynthesis` boundary events — no GPU, no LLM, 74/74 visible checks. Contracts: `docs/claude/agents.md` → *Whisperer* and `docs/claude/recent-fixes.md` (2026-09-11); coverage `agent/test_whisperer_agent.py` (**69 tests**).

**v1.51.5 shields the console and gives the welcome page a default key.** Windows consoles ship with QuickEdit ON, so a click or drag inside the window put the console into selection mode and **`WriteConsoleW` stopped returning** — and because a block is not an exception, the `try/except` around the write could never catch it, which is why the symptom read as a *hang*. Worse, `_TeeStream.write()` wrote the console FIRST and `tlamatini.log` SECOND, so one mouse click froze the calling thread, the durable log itself, and then every other thread as each reached the same line. Two layered defences: `console_quick_edit: false` (frozen builds only, because console mode outlives a source-mode run and belongs to the developer's own terminal) and `_ConsoleWriter`, a bounded queue drained by one daemon thread in BOTH modes — the log is written before the console is queued, drops are never silent, and Ctrl+C is forced on, verified and rolled back on doubt. Alongside it, `welcome_enter_default.js` makes **Enter** open the chat straight from the post-login page, in two layers, deferring to `document.activeElement` so a user who tabbed to *Logout* is never sent to the chat instead. Contracts: `docs/claude/architecture.md` → *The CONSOLE SHIELD* and `docs/claude/frontend.md` → *Welcome page*; coverage `agent/test_console_shield.py` (28 tests).

**v1.51.2 makes ACPX tell the truth.** A five-peer research relay collapsed while `acp_doctor` reported every peer healthy, and a child that answered *"the web search was blocked — permission wasn't granted"* **exited 0**, so the Exec Report row went green and the orchestrating LLM built six more tool calls on research that did not exist. Three repairs: a new stdlib-only **`agent/acpx/child_health.py`** — the ONE definition of "did this child deliver?", with a closed non-delivery vocabulary (`PERMISSION_BLOCKED`, `AUTH_FAILED`, `CONFIG_INVALID`, `NO_CREDIT`, `USAGE_LIMIT`, `UPSTREAM_ERROR`, `NO_OUTPUT`, `WORKSPACE_NOT_TRUSTED`, `CHILD_ERROR`); **`acp_doctor(deep=True)`**, which sends a real one-line prompt down each `oneshot-prompt` agent's real transport and NAMES the failure instead of trusting `--version` (all eight installed CLIs answered `--version` with exit 0 while four were dead); and **`ok: false` on a blocked child**, so a refusal can never again be reported as a success. Alongside them, `config.json` can now retune an agent's **`args` / `transport` / `prompt_arg_flag` / `prompt_subcommand_args` / drain budgets**, not just `command` and `env` — which turns "repair a broken peer" from a rebuild into a text edit. `agent/acpx/tests.py` grew 65 → **92 tests**, every failure string copied verbatim from the transcripts of the run that broke. Contract + the full forensic record: `docs/claude/acpx.md` → *The delivery verdict* and `docs/claude/recent-fixes.md` (2026-09-07).

v1.51.0 delivered the **PDFer nuance / typography / layout overhaul** (see the PDFer section below).

v1.50.0 folds in Tlamatini's **security-harnessing arsenal** (`security/`): a self-safe Active Defender (ransomware / credential-theft / persistence / Defender-tamper detection with auto-isolation that never kills Tlamatini's own dual-use tools), a privilege-visibility whitelist, and a persistent VISIBLE asset test. It carries the v1.49.1 line, which added **NetSpeed-Calculator** (multi-provider RFC-6349-style throughput, Student-t confidence intervals, random-effects fusion, I², bufferbloat, named zero-byte failures, and Ask-Execs tier-D bandwidth gating); **WAL-safe SQLite data movement** (`sqlite_copy.py` online backup API + DELETE-journal destination + `quick_check` + sidecar hygiene for Backup DB, Set DB, and pre-Django swap); Googler's **structured Google-dork builder** plus a two-tier resilience path (four plain-HTTP server-rendered routes first, then visible installed Chrome/bundled Chromium across seven direct-results routes, bounded retries, answer-route logging, lawful-source/`links_only` workflows, and explicit Google-only operator semantics); the **External MCP Adder** skill's classify/import/doctor/activate/wait/list/call lifecycle; migration 0194's append-only **Deep Internet Research** starter; Ollama Pro-or-higher complete-operation guidance; and private-build contact synchronization into gitignored `contacts.private.json` while public builds/snapshots remain contact-empty.

## ⌨️ Uniform Dialog Dismissal — ESCAPE CLOSES EVERY DIALOG (2026-08-16, v1.48.17)

**Angela REVERSED the previous rule.** Until 2026-08-13 `dialog_policy.js` deliberately SWALLOWED Escape. The policy is now one line, on **both** pages, for **every** dialog:

> A dialog closes by its titlebar ✕, its Cancel/dismiss button, its Continue/OK button, **or ESCAPE** — and **Escape === ✕ === Cancel**.

The other half is UNCHANGED and must not be relaxed: **an outside click still never dismisses anything.**

**⚠️ THE DISPATCHER NEVER HIDES A NODE.** `dialog_policy.js` `4 is a **bubble-phase `document` keydown** handler that finds the *topmost open dialog* (shape-based selector — `[id$="-overlay"]`, `[class*="-overlay"]`, `[role="dialog"]`, `.ui-dialog`, `.modal.show`, … — ranked by z-index, backdrops excluded) and **invokes THAT dialog's own dismiss control**: the click the user would have made. That is why nothing had to be rewired per dialog and every fail-safe survives Escape — the Ask-Execs prompt still answers **DENY** through its `close:` handler, `acpConfirm` / `tlmConfirm` still resolve **false**, every `body.style.overflow` is restored by the dialog's own close, and the **sealed updater still refuses** (`CloseUpdateDialog` → `mayClose`). A blind hide would have silently skipped all four.

**Contracts that must NOT be reverted:** BUBBLE phase, not capture (the Catalog's search box clears the query on the FIRST Escape; only the SECOND closes the catalog) · `stopImmediatePropagation()` when it dismisses, so one keystroke never closes two stacked layers · `dialog_policy.js` stays the FIRST document keydown handler on both pages · it bails when no dialog is open (Escape still belongs to the page) · Escape can never press an **affirmative** button (the label scan matches only cancel/close/dismiss/cancelar/cerrar/no and the × glyphs; a one-button acknowledgement box uses that button) · backdrops are excluded · a dialog with no ✕ and no Cancel must expose **`el.tlmDismiss`** (the Catalog of Prompts is the one such dialog — a blind hide there leaves the whole chat page unscrollable). **`closeOnEscape: false` is now a FORBIDDEN pattern tree-wide** (seven dialogs carried their own and were flipped).

**The ONE exception — the updater is INVULNERABLE while it downloads.** Not a special case bolted onto the dispatcher: a dialog declares **`el.tlmSealKey`**, and while that key is sealed `dismissDialog()` refuses **FIRST**, before any other path (checked later, the "hide the node" last resort would kill exactly the dialog it must protect). Escape is **swallowed** (`preventDefault` + `stopImmediatePropagation`) plus a 600 ms shake instead of nagging; F5 / Ctrl+R / Ctrl+F4 are guarded too; and a **failed start ALWAYS unseals** (a permanent seal is strictly worse than the interruption it prevents). ⚠️ The seal guard is **CAPTURE** phase — deliberately the opposite of the dispatcher's bubble phase, and both are pinned so neither gets "made consistent" by mistake. Honest limit: Alt+F4, the window ✕, and Chrome-reserved Ctrl+W can never be blocked from a web page — but the swap runs in an **external PowerShell process**, so a closed tab costs the progress bar, not the update.

**No native browser pop-ups inside a themed dialog.** `alert()` / `confirm()` / `prompt()` paint OS chrome carrying the page URL, block the page, and cannot be photographed by a headed Playwright run. Use **`tlmAlert(message, title)` / `tlmConfirm(primary, secondary, title)`** — chat + canvas, exported by `dialog_policy.js`, Promise-based (`tlmConfirm` → `Promise<boolean>`; anything but Continue is `false`), styled from `dialog_theme.css` `.tlmpop-*` tokens, overlay at z-index **100001**, **fail-open** to the native popup — or `acpAlert` / `acpConfirm` on the canvas. ⚠️ They are deliberately **NOT** jQuery-UI dialogs: they are raised BY native modals at `z-index: 20000` (`.emx-dialog` / `.ctb-dialog`) while `.ui-front` is ~100, so a jQuery-UI confirm would render *under* the dialog that asked for it — an invisible modal, i.e. a hang. When you migrate a module, add it to `_THEMED_DIALOG_MODULES` in the test.

Coverage: `agent/test_dialog_dismissal_policy.py` (**35 tests** — bubble phase, `stopImmediatePropagation`, no-affirmative-button, backdrop exclusion, the `tlmDismiss` hook, script load ORDER on both pages, the seal-check index, and the forbidden patterns) + the **visible** headed-Chrome runner `.claude/skills/tlamatini-daily-chat-test/harness/dialog_policy_visible.py` (Playwrighter drives, Shoter photographs). Full contract: `docs/claude/frontend.md`; full story: `docs/claude/recent-fixes.md` (2026-08-16).

---

## 📥 A dropped file is RECOGNISED, not guessed — one router for every page (2026-10-14, shipped in `v1.83.0`)

Angela: dropping an MCP `.json` on the chat reported an error, on the canvas OPENED it as text (killing the import), and on every other page navigated the browser away to the file. Four blind per-page handlers fought each other. `static/agent/js/file_drop_router.js` is now the ONE listener, in the `<head>` of **every** page (chat, ACP, Prompt Flow Panel, welcome, login, admin, and the PDF viewer iframe, which relays to its parent). It claims every `Files` drag in the **capture phase**, classifies each file by its bytes (extension → MIME → magic numbers → BOM-aware text/binary → a real JSON parse that recognises an MCP config in any shape, UTF-16 from PowerShell included) and sends each kind to a DIFFERENT mechanism: MCP `.json` → confirm + External MCP catalog; `.flw` → ACP canvas / new ACP tab; `.fpmt` → Prompt Flow Panel / new tab; image → attached to the message; PDF / Markdown / code / plain JSON → the chat canvas; folder / archive / binary → a plain-words explanation. Pages register what they can do with `TlamatiniFileDrop.register(kinds, fn, {label})`; the label also drives the drag-time overlay. ⚠️ Contracts: capture phase and `Files` only (text and palette drags untouched); an MCP import is **never silent**; the flow tab is reserved **synchronously** in the drop task; a bare name→server map counts only if EVERY value is a server (generic JSON is never hijacked). ⚠️ The Prompt Flow Panel restores a local draft, so a `.fpmt` drop legitimately asks "Replace the current diagram?" — answer it in tests. Proof: `scripts/file_drop_router_cases.mjs` (138 checks), `agent/test_file_drop_router.py`, visible `file_drop_visible.py`. Contract: `docs/claude/frontend.md`; story: `docs/claude/recent-fixes.md` (2026-10-14).

## 🧭 Chat menus and the Agentic Control Panel editor — reorganized 2026-09-25 (shipped in `v1.70.0`)

**The chat navbar is now: Open · Save · Context ▾ · Panels ▾ · ACPX-Skills ▾ · External ▾ · Config ▾ · DB ▾ · Reconnect · About ▾.** The standalone **MCPs**, **Agents** and staff **Admin** menus are gone:

| Old place | New place |
|---|---|
| MCPs ▸ Configure MCPs | **Config ▸ Configure MCPs** (`#enable-mcps`) |
| Agents ▸ Configure Agents | **Config ▸ Configure Agents** (`#enable-agents`) |
| Agents ▸ Agentic Control Panel | **Panels ▸ Agentic Control Panel** |
| *(new)* | **Panels ▸ Prompt Flow Panel** |
| Admin ▸ Open Admin page (staff) | **Panels ▸ Admin Panel** (staff only) |

⚠️ `#mcps-menu-button`, `#agents-menu-button` and `#admin-menu-button` no longer exist — a harness that waits on them dies with a meaningless selector timeout. Wait on `#config-menu-button` / `#panels-menu-button`. **Panels stays usable during a long operation** (it is deliberately absent from `LONG_OPERATION_DISABLED_MENU_BUTTONS`), and every path that ends an operation — completion, Reconnect, Clean History, Cancel, a dropped socket — re-arms the menus through the ONE helper `agent_page_ui.js::restoreMenuControlsAfterOperation()`. Contract + coverage: `docs/claude/frontend.md` → *Chat navbar*; runner `scripts/run_menu_state_checks.py` (visible only, no headless fallback).

**The Agentic Control Panel gained an editor toolbar** (`acp-editor-tools.js`): Undo/Redo · Configure · Duplicate (copies settings and internal connections) · Delete · Starters · Flow settings · zoom −/+/Fit, an **agent search box**, an empty-canvas "Try an example" card, a **Help** entry, and a `• ` unsaved-changes marker in the tab title. ⚠️ **Two new canvas rules:** every pointer→canvas conversion divides by **`ACP.zoom`** (CSS `zoom` on `#canvas-content`; saved coordinates stay unzoomed), and every editing gesture first checks **`ACP.canEdit()`** (false while a flow runs or is paused, or while an edit, a `.flw` load or an undo is in flight). Undo now restores an agent's saved configuration too. Contract: `docs/claude/frontend.md` → *ACP Canvas DOM Contract*; coverage `scripts/acp_editor_visible.py`.

---

## 🧩 Prompt Flow Panel — a diagram editor for chains of prompts (2026-09-25, shipped in `v1.70.0`)

A separate, login-protected page at **`/agent/prompt_flow_panel/`** (view `views.prompt_flow_panel`, URL name `prompt_flow_panel`), opened from the chat navbar's **Panels** menu (**Panels ▸ Prompt Flow Panel**, beside **Panels ▸ Agentic Control Panel**) and from **File ▸ Prompt Flow Panel** in the Agentic Control Panel (both `target="_blank"`). The user draws a flow with eight executable shapes (the seven below plus Terminater) and static notes — Prompt, Programmed Prompt, Decision (Yes/No), Feed embeddings, Flush embeddings, Clean History, User Input, plus static User Commentary. Executable shapes are joined by connections; notes have no ports. The user saves/opens the diagram as a versioned JSON **`.fpmt`** document (JSON `format: "tlamatini-prompting-flow"`, `version: 2`; version 1 imports migrate the executable commentary to User Input), and plays it against the configured model stack. Opening a file never runs it.

**Commentary/Input contract (2026-10-04, shipped in `v1.76.0`):** Executable operations (seven at that date, eight with Terminater on main) remain separate from static **User Commentary**. **User Input** (`user_input`) keeps the question/reply/cancellation mechanism and notched figure. **User Commentary** (`user_commentary`) is edited entirely on the canvas: double-click/Enter writes in the bubble; a floating mini toolbar formats selected text with different fonts, sizes, text colors, bold, italic and underline within the same note. With a caret, formatting applies to newly typed text; outside editing it applies to the whole note. Bubble color and alignment affect the note. There is no commentary configuration dialog or numeric dimension form. Drag any border or corner to resize, including while editing; Fit text removes spare height. Done/Ctrl+Enter saves; Cancel/Escape restores the whole edit. Ctrl+Z/Y works inside the editor; completed edits, moves, resizes and duplicates use flow Undo/Redo. Bubbles contain their full wrapped text without internal scrollbars. Version 2 files persist allowlisted `runs` plus matching literal `text`; older plain notes normalize to one run, and version 1 executable commentary still migrates to User Input with IDs/edges/settings intact. Comments have no ports/Start/runtime/context/history/step effects. The draft key remains `.draft.v1.<user id>`. Cache suffix at that change: `-flow-file-opening-2`. See `docs/prompting-flow-designer.md` and the 2026-10-04 verification record; the October 4 local release-validation campaign tracks subsequent isolated frozen builds and runtime acceptance.

**Run output layout (2026-10-04, shipped in `v1.76.0`):** Drag the horizontal divider to give Run output 5–95% of the combined canvas/output pane height, excluding fixed headers, status and divider (initial share: 20%). Each pane scrolls independently; resizing preserves zoom, node geometry and text size. Up/Down changes one percentage point, Shift+Up/Down five, Home/End selects 5%/95%. Escape, blur or pointer cancellation ends a drag. Collapse/reopen and window resizing retain the ratio. The per-user `tlamatini.prompting-flow.layout.v1.<user id>` preference is separate from flow files, drafts, dirty state and Undo/Redo. Keep the native details log viewport explicitly sized so its scrollbar remains usable. See `docs/changes/2026-10-04-run-output-resize.md`.

**⚠️ The extension is `.fpmt` ("flow prompt"), NOT `.pmt` (changed 2026-09-25)** — `.pmt` already belongs to the plain-text system prompts (`agent/prompt.pmt`, `flowhypervisor/monitoring-prompt.pmt`), and sharing it invited exactly the confusion the editor then had to reject. Where the extension lives: `prompt-flow-panel-model.js` (`EXTENSION = '.fpmt'`, `isFlowFilename` = `/\.fpmt$/i`, and `flowFilename()` converts a legacy `name.pmt` to `name.fpmt` — so an old browser draft or a typed `x.pmt` save name comes back as `.fpmt`), the page's `<input accept=".fpmt">` and **Open .fpmt… / Save as .fpmt…** menu items, the open-time guard (*"Choose a .fpmt Prompt Flow Panel file."* — a `.pmt` file, including `prompt.pmt` itself, is refused), and the backend's error text in `services/prompt_flow_panel.py` + the consumer. The shipped example is **`docs/examples/prompting-kickoff.fpmt`** (the old `.pmt` copy is gone). `.fpmt` is registered as TEXT in `rag/binary_guard.py`, as an editor-routed file type in `agent_page_canvas.js`, as a scrubbable type in `build_complete_public_release.py`, and in `doc_generation/complete_project_docs.py`. ⚠️ **The JSON `format` string deliberately stayed `tlamatini-prompting-flow`** — a rename of the EXTENSION must never invalidate the CONTENTS of flows users already saved. `STATIC_VERSION` carried the `-flow-file-opening-2` suffix at that change (`-file-drop-router-1` since 2026-10-14); read the live value in `tlamatini/settings.py` before changing it. Both `.flw` and `.fpmt` have had Windows association support since `v1.76.0` (implemented 2026-10-04); see `docs/windows-flow-files.md` for registration, ownership, login handoff and running-instance reuse. Visible coverage: `scripts/prompt_flow_extension_visible.py` (15 checkpoints — menus + file filter, default/typed/legacy save names, uppercase + BOM + Unicode, a real reopened-file playback, the bundled example, invalid JSON, an old `.pmt`, `prompt.pmt` itself, wrong version, >5 MiB, New + generated example, a recovered browser draft, and the Help text that tells the two formats apart). Its log (`Temp/fpmt-extension-visible/console.log`, 2026-09-25 16:07) records **all 15 checkpoints PASS, exit code 0**, after an earlier run failed at the example's filename check (the title carries a `•` dirty marker). The same log's `agent.test_binary_guard` run then went `OK` (46 tests); its 5 `test_documentation_mentions_the_feature` failures happened only in a copied runtime under `Temp/` that has no docs beside it — not a real regression.

| Piece | File |
|---|---|
| Page | `agent/templates/agent/prompt_flow_panel.html` |
| Frontend | `static/agent/js/prompt-flow-panel-model.js` (`window.PromptFlowPanelModel`) + `prompt-flow-panel.js`, `css/prompt_flow_panel.css` |
| WebSocket | `ws/prompt-flow-panel/` → `agent/prompt_flow_panel_consumer.py::PromptFlowPanelConsumer` (routing.py) |
| Per-run model adapter | `agent/prompt_flow_panel_runtime.py::PromptFlowPanelRuntime` — own chain, history, embeddings and cancellation per run; scratch under `<app>/Temp/prompt-flow-panel-*` |
| Graph contract + interpreter | `agent/services/prompt_flow_panel.py` (`validate_flow`, `FlowRunner`; the backend re-validates every document, and never evaluates expressions from a file) |
| Build gate | `agent/management/commands/check_prompt_flow_panel.py` — `build.py` runs it inside the freshly frozen app and aborts packaging on failure |
| Tests | `test_prompt_flow_panel.py`, `_runtime.py`, `_websocket.py`, `_carriage.py` |

**Contracts (do NOT weaken):**
1. **It is NOT the system prompt.** The plain-text `agent/prompt.pmt` is a different format with a different extension; the editor REJECTS any `.pmt` by name and any non-`tlamatini-prompting-flow` JSON by content. `.flw` canvas files stay separate too. Never make a `.fpmt` reader fall back to accepting `.pmt`.
2. **Each run is isolated** — it starts with empty history and embeddings and never edits the chat history or the global embedding configuration. Feed-embeddings fails LOUDLY if the context setup fell back to a non-retrieving chain.
3. **Carriage is explicit on both mechanisms.** `build.py` names the three backend modules plus the check command as hidden imports / frozen-required modules; `build_runtime_assets.py` lists the CSS + both JS files in `REQUIRED_STATIC` and the template, `docs/prompting-flow-designer.md` and `docs/examples/prompting-kickoff.fpmt` in `ROOT_SOURCES` (+ its install-root floor list); `build.py` copies the example to `dist/manage/docs/examples/`; `copy_source_assets.py` lists them in `REQUIRED_SNAPSHOT_FILES`; `test_prompt_flow_panel_carriage.py` pins the `.fpmt` path. Both inclusion sweeps passed CLEAN after the `.fpmt` rename (2026-09-25), and a kept snapshot physically contained `prompting-kickoff.fpmt` and no `.pmt` copy.
4. ⚠️ **Commit the whole feature together.** On 2026-09-25 all 22 of its new files (backend, frontend, tests, the visible scripts incl. `scripts/prompt_flow_extension_visible.py`, `docs/prompting-flow-designer.md`, `docs/examples/prompting-kickoff.fpmt`) were UNTRACKED (all were committed the next day, in `ca66745`, 2026-09-26). `build_runtime_assets.py` REQUIRES the two docs files, so a release built from a clean clone or a tag would fail — and a self-update can only deliver what a release contains.
5. **One name survives from the first draft: the guide's FILENAME.** The feature was drafted on 2026-09-23 as the "Prompting Flow Designer" (`prompting_flow_designer.html`, `/ws/prompting-flow/`, `check_prompting_flow`, `.pmt`). Every doc now uses the real names, but the guide is still `docs/prompting-flow-designer.md` because `build.py`, `build_runtime_assets.py`, `copy_source_assets.py` and `test_prompt_flow_panel_carriage.py` pin that exact path, and it ships to users. Rename it only by changing all four in the same pass. The 2026-09-23 entry in `recent-fixes.md` keeps the old names on purpose (it is history) under a "Renamed 2026-09-25" banner. Full contract: `docs/claude/frontend.md` → *Prompt Flow Panel*, `docs/claude/architecture.md` → *Prompt Flow Panel runtime*, `docs/claude/multi-turn.md` → *Multi-Turn and ACPX inside the Prompt Flow Panel*.
6. **Both panels share canvas mechanics.** `flow-canvas-interactions.js` and `flow_canvas.css` own triangle highlighting, connection capture/cancellation, curve geometry, wire hover/selection glow, Fit/zoom, context-menu placement and divider gestures. Keep free dragging, Ctrl/Meta-drag duplication, modifier/marquee selection, keyboard editing and one-step Undo/Redo aligned. Use gold SVG contour glow for selected Prompt Flow figures; playback keeps node status colors, while wire hover/selection feedback takes precedence over traversed-wire green. Load the shared stylesheet after panel styles and before `dialog_theme.css`. Keep eight executable operations (including Terminater), a separate static User Commentary annotation, and no Connection tool. Cache suffix at that change: `-flow-file-opening-2`. The foreground `scripts/prompt_flow_connections_visible.py` run passed all 30 comparison checkpoints on 2026-09-26; `scripts/acp_editor_visible.py` passed 17 regressions.

---

## Temp & Templates Directory Policy (2026-06-02)

Every **transient** file Tlamatini writes lives under ONE directory — `Temp` at the application root (`<exe-dir>/Temp` frozen, `<repo-root>/Temp` source) — and **never** outside Tlamatini (no `C:\Temp`, no `%TEMP%`, no system temp). `Tlamatini/manage.py::_enforce_app_temp_dir()` (before Django) and `tlamatini/settings.py::_pin_temp_directory()` (covers a direct `daphne`/`asgi` launch) pin `TMP`/`TEMP`/`TMPDIR` + Python's `tempfile.tempdir` to it and export `TLAMATINI_TEMP`, which every spawned pool agent inherits (`get_agent_env` does `os.environ.copy()`). The resolver is `agent/path_guard.py` (`get_app_temp_root` / `enforce_app_temp_dir` / `is_within_app_temp` / `resolve_temp_path`). The temp-creating agents (executer, de_compresser, esp32er, stm32er, arduiner, plus historical TelegramRX templates in older installs) also carry an explicit module-top `if (os.environ.get('TLAMATINI_TEMP')…)` guard (an `if`-block, never a top-level `def` — that trips ruff E402 before the imports).

**Chat screenshots land in `Temp` too (2026-07-14).** An image pasted with **Ctrl+V** — or dropped on any page — is persisted by `views.paste_image_view` through `path_guard.resolve_temp_path()` as `<app>/Temp/image_<YYYYmmdd>_<HHMMSS>_<ms>.jpg` (Pillow → JPEG), and its **absolute path is spliced into the chat box at the caret** so the user can immediately ask Tlamatini to analyze it (Image-Interpreter / `launch_view_image`). Frontend: `agent/static/agent/js/chat_image_paste.js` — see `docs/claude/frontend.md` and the 2026-07-14 entry in `docs/claude/recent-fixes.md`.

Separately, the **default parent for the project trees the firmware/engine agents (STM32er / ESP32er / Arduiner / Unrealer) scaffold** is `Templates` at the application root (`TLAMATINI_TEMPLATES`; `path_guard.get_app_templates_root`), **unless the user names another path**. `Temp` = throwaway scratch; `Templates` = deliverable project trees (so it never touches `tempfile`).

The LLM is told this in `prompt.pmt` **Rule 15** (Temp) and **Rule 16** (Templates), with the absolute paths injected as `{temp_directory}` / `{templates_directory}` by `agent/rag/config.py`. `build.py` ships both dirs empty next to the `.exe`; `.gitignore` ignores both. **When you author a new agent/tool/skill that writes scratch, route it through `<app>/Temp`; a new firmware/engine agent that scaffolds projects defaults to `<app>/Templates`.** Full "do-NOT-revert" contract: `docs/claude/recent-fixes.md` (2026-06-02). The `create-new-agent` / `create-new-mcp` / `skill-creator` skills and the two `@`-imported workflow guides carry the same indication.

---

## Specialized Docs (auto-imported)

The rest of the onboarding material is split into topic files under `docs/claude/`. Each `@` line below is imported by Claude Code into your context automatically, so treat the full set as a single document. See `docs/claude/INDEX.md` for one-line descriptions of each file.

- **Architecture & core systems** — config, system prompt & identity, the Five Layers, application log, doc generation, database models: @docs/claude/architecture.md
- **Multi-Turn, Create Flow, Parametrizer** — Multi-Turn mode, short follow-up scoring, Create-Flow pipeline, `INI_SECTION_*` format: @docs/claude/multi-turn.md
- **Exec Report** — per-agent execution tables, capture/render pipeline, strict ordering contract, styling, adding new agents: @docs/claude/exec-report.md
- **Agents** — creating a new agent, naming conventions, lifecycle, all 95 agent types, FlowCreator, FlowHypervisor: @docs/claude/agents.md
- **ACPX** — definition, agent registry, 12 LLM-facing tools, transport profiles, canonical flows, runtime mechanics, ACPX toolbar toggle, "when the user says ACPX" decision matrix: @docs/claude/acpx.md
- **MCPs & Tools** — tool-only vs MCP context provider workflows, Skills system (SKILL.md packages), key warnings: @docs/claude/mcp-tools.md
- **Frontend** — chat modules, ACP modules, ACP Canvas DOM Contract: @docs/claude/frontend.md
- **Gotchas & reference** — Claude API client, build/lint, versioning, hardcoded assumptions, roadmap, work-style preferences: @docs/claude/gotchas.md
- **Creating a new agent (full creation guide)** — backend script + view + migration + CSS gradient + 4 JS files + docs + lint; naming-convention table; lifecycle; connection-field semantics: @Tlamatini/.agents/workflows/create_new_agent.md
- **Creating a new MCP or tool (full guide)** — tool-only vs MCP context-provider vs both; per-workflow checklists; `factory.py` / sidecar chain / `Mcp` row wiring; hardcoded-assumption warnings: @Tlamatini/.mcps/create_new_mcp.md

**Consult-on-demand (deliberately NOT `@`-imported, to keep the auto-loaded context lean):**

- **Recent Fixes / fix log** — `docs/claude/recent-fixes.md`. The dated chronological log of surgical fixes and "do NOT revert this / keep these surfaces aligned" contracts (ACPX, Flow Compiler, planner, Exec Report, ACP canvas, wrapped chat-agent parsing, desktop-UI agents, the STM32er zero-config bootstrap + fail-safe hardware preflight, `prompt.pmt`, `regen_secrets.py`, logging filters). **Read it before modifying or reverting code in any of those subsystems**, and prepend new fix entries there rather than to `gotchas.md`.
- **Creating a new Skill (SKILL.md package)** — `Tlamatini/.skills/create_new_skill.md`. The dedicated authoring guide for a `SKILL.md` (the two runtimes — `in-process` vs `acpx`; the frontmatter contract + schema ranges; discovery / 30 s staleness cache; lint + `quick_validate`; ACPX-surface gotchas). NOT auto-imported — read it when adding or editing a skill. The `flow-making` skill (`agent/skills_pkg/flow_making/`) is the canonical worked example of an in-process skill that shells out to a shipped `scripts/*.py`.
- **Companion-app discovery** — `docs/companion-app-discovery.md`. How Tlamatini lets XAIHT companion apps (**Tlamatini-FlowPills**) find the agents catalog without Python/scans: the `HKCU\Software\XAIHT\Tlamatini` registry key + `<agents_root>\_tlamatini_agents_manifest.json` + the `.tlamatini-preserved-agents.json` preserved marker. Engine `agent/agent_manifest.py` + `agent/windows_app_registration.py`, wired in `apps.py` / `install.py` / `uninstall.py` / `build.py`; HKCU-only, no-admin, fail-open. Implements `Tlamatini-FlowPills-Lookup.md` `15.
- **Setup windows** — `docs/setup-wizards.md` (+ `docs/setup-lifecycle-research.md`). The shared Installer/Uninstaller window (`setup_wizard.py`), its recovery transaction (`setup_recovery.py`), the Windows-state scope (`setup_windows.py`), the preservation contract and the dated visible campaign. Read it before touching `install.py`, `uninstall.py`, `setup_*.py` or `CreateShortcut.ps1`.
- **Terminater** — `docs/terminater.md`. The visible, user-supervised terminals (workflow agent #86, `chat_agent_terminater`, the Terminals area on three pages, the 8th Prompt Flow Panel operation): typing rules, every action, the hub / WebSocket / loopback API, verdict words, frozen carriage and the `check_terminater` build gate. Read it before touching `terminal_hub.py`, `terminal_consumer.py`, `terminal_views.py`, `agents/terminater/*` or `terminater_dock.js`. *New in v1.88.0.*
- **Private release data** — `docs/changes/2026-10-19-private-release-data.md`. What `build_complete_private_release.py` now carries from the builder's machine (External MCP servers, `data.keys`) and the guards that keep the public build clean.

│   │   │   ├── pptxer/             # PPTXer — editable deck composer; 36 treatments (24 automatic + 12 explicit via nuance), 17 font pairings, measured full-text pagination, saved/native-render audits, atomic saves, bounded Office worker. Flat sibling modules travel with pool copies. See pptxer/STYLES.md.
│   │   │   ├── pdfer/              # PDFer document composer; 24 explicit visual styles + 20 semantic themes. Twelve flat helper siblings include pdfer_styles and pdfer_artwork. mode: auto|markdown|html|text|images|mixed|merge|info|validate|styles; catalog is read-only. Atelier measures text/tables, draws deterministic vector art within semantic limits and reports layout_clean; style/style_family are flow fields. See STYLES.md; no new runtime dependencies. Exec Report + Ask-Execs tier A.
│   │   │   ├── latexer/            # LaTeXer — LaTeX TYPESETTING, the typesetting sibling of PDFer (PDFer COMPOSES from Markdown/HTML/images; LaTeXer TYPESETS from .tex: real maths, bibliographies, cross-refs, index). Embeds the WHOLE mcp-latex-server surface NATIVELY (create/template/edit/read/list/validate/structure/compile) — NO MCP server, NO sidecar, NO new dependency (stdlib only: subprocess+shutil+glob+re+urllib) — PLUS whole-PROJECT compile of a .tex SET (master auto-detected, \input followed), a real BibTeX/Biber + makeindex + makeglossaries convergence loop, latexmk pass-through, and LaTeX-log diagnostics a human can read. **Compilation needs a TeX distribution; MiKTeX is recommended** (https://miktex.org/download) — Tlamatini bundles NO TeX distribution (several GB; the release must stay <2 GB); MiKTeX is preferred because `--enable-installer` installs a missing .sty ON DEMAND mid-compile, when the package is available. ⚠️ latexmk is probed for USABILITY not presence (it ships with MiKTeX but is a PERL script; most Windows boxes have no Perl → auto-fallback to the built-in loop). action: compile|compile_project|scaffold_compile|create_file|create_from_template|edit_file|read_file|list_files|validate_tex|structure|clean|validate|install|list_styles; auto_preamble wraps a bare fragment; shell_escape OFF by default (\write18 = RCE); saves to Documents/TlamatiniLaTeX, projects to <app>/Templates/LaTeXer; fail-safe preflight REFUSES rather than mis-typeset; **EIGHT-RUNG REPAIR LADDER (v1.48.2) so a failed build self-heals — lint → preamble → rules → log_directed → acquire → engine_swap → model → bisect, each repair applied to a COPY and re-linted (a repair that worsens the lint is REVERTED), the author's file untouched unless `repair_write_back`, every rung audit-traced, quarantined blocks named; ⚠️ the DESTRUCTIVE `bisect` rung is strictly LAST (reordered 2026-08-05) — do NOT swap it back ahead of `model`**; a DEGRADED build never claims clean success; INI_SECTION_LATEXER; Exec Report + Ask-Execs tier A (canvas + chat_agent_latexer) 30 opt-in styles, independent templates, engine-free list_styles; flat siblings latexer_styles.py, latexer_artwork.py, latexer_design.py; see STYLES.md.
│   │   │   ├── editor/             # Surgical in-place find-and-replace on ONE text file (Claude-Edit equivalent; byte-exact, refuses a non-unique match unless replace_all, base64 channel; emits INI_SECTION_EDITOR) (canvas + chat_agent_editor)
│   │   │   ├── grepper/            # Read-only regex CONTENT search across a file/dir tree (Claude-Grep equivalent; file:line:match, glob filter incl. `*.{js,py}` brace sets, `*.py,*.js` lists and `src/**/*.py` folder globs, prunes noise dirs; emits INI_SECTION_GREPPER). ⚠️ ENCODING-AWARE since 2026-08-16 (`_read_text_lines`): BOM tested BEFORE the NUL byte (UTF-16/32 text is legitimately full of 0x00 — same ordering contract as rag/binary_guard.py; _BOM_CODECS longest-prefix-first), then UTF-8 → cp1252 → latin-1. It used to open() strict-UTF-8 and swallow the UnicodeDecodeError as "binary", so it answered a confident `no_matches` about files it never opened (PowerShell's UTF-16 logs, accented Spanish sources). Pinned by test_grepper_encodings.py. ⚠️ **GAINED `output_mode: lines` on 2026-09-14** — a VERBATIM read of ONE file, no pattern, `start_line`/`end_line` 1-based inclusive, `line_numbers: false` also emits `content_b64` (decode it — the log rewrites newlines) for a byte-exact Editor `old_string`. This is the raw-read capability the pool lacked, and it RETIRES the "Claude's Read is the last-resort exception" carve-out (canvas + chat_agent_grepper)
│   │   │   ├── globber/            # Read-only filename glob search (Claude-Glob equivalent; find files by pattern, newest-first, ** recursive, `{a,b}` brace sets and `*.py,*.js` lists; emits INI_SECTION_GLOBBER) (canvas + chat_agent_globber)
---

## ⛔ MANDATORY DIRECTIVE - Angela 2026-07-07 - FORBIDDEN HEADLESS TESTS: ALL AUTOMATED TESTS MUST BE VISIBLE (HEADED PLAYWRIGHT)

**HEADLESS / INVISIBLE AUTOMATED TESTS ARE FORBIDDEN. EVERY automated test MUST run VISIBLE — a HEADED browser (Playwright `headless=False`, prefer real Chrome) on Angela's REAL desktop, so she can SEE every step live.** This is HARD, NON-NEGOTIABLE, FOREVER.

- **Playwright**: launch HEADED. **NEVER** pass `--headless`. The chat-test harness `--headless` flag is disabled (refuses to run). Drive the **real Tlamatini chat GUI** (`http://127.0.0.1:8000/agent/agent/`, login `angela`) — never fake or bypass the UI.
- **Run it in a VISIBLE FOREGROUND window** (`Start-Process powershell -WindowStyle Normal -ArgumentList '-NoExit', …`, `dangerouslyDisableSandbox:true`) so it renders on her screen — never `run_in_background`, never a hidden/detached job. (Same spirit as the foreground-windows rule.)
- **Verify each step with a FULL-SCREEN screenshot** (the ENTIRE desktop, taskbar **clock** visible) — one photo per test + a live `SUMMARY.html`.
- **NEVER LIE**: a stale chat-history scrape, a transient self-healing "🔁 Tactic #…" status, or a timed-out answer must NEVER be recorded as a pass. Clear chat history per test, re-assert **Multi-Turn ON at every send**, reject already-seen answers.
- If a test cannot be made visible, **do NOT run it** — tell Angela.
- Enforced by: SessionStart hook `~/.claude/hooks/visible_tests_rule_banner.py` (prints every session), memory `feedback_forbidden_headless_visible_tests`, global `~/.claude/CLAUDE.md`, and the `tlamatini-daily-chat-test` skill. Reference runner: `.claude/skills/tlamatini-daily-chat-test/harness/discoverer_1000.py`.

---

## MANDATORY DIRECTIVE - Angela 2026-06-14 - USE ONLY TLAMATINI'S SKILLS/TOOLS/AGENTS, NOT CLAUDE CODE'S BUILT-IN TOOLS

Every session, from the very start, Claude MUST perform the work with Tlamatini's OWN agents, tools and skills - Executer, Pythonxer, File-Creator, Mover, Deleter, Playwrighter, Blenderer, the mcp__tlamatini__ wrapped tools, and the SKILL.md skills - and MUST NOT use Claude Code's built-in tools - Bash, Read, Write, Edit, Grep, Glob, the built-in Playwright - to do the task. Claude's shell is ONLY a launcher of last resort. The purpose is to DOGFOOD Tlamatini's tools: exercise them on real work, surface their errors, and keep fixing them. If a Tlamatini tool lacks a capability, fix or extend that tool instead of falling back to a Claude tool.

### Tool correspondence — Claude built-in → the Tlamatini tool to use INSTEAD

The Tlamatini tools are exposed over MCP as `mcp__tlamatini__<name>` (their schemas are deferred — load them on demand with `ToolSearch`, e.g. `ToolSearch "globber grepper editor"`; `mcp__tlamatini__tlamatini_list_agents` enumerates every one). **Before reaching for ANY Claude built-in, map the action to its Tlamatini tool here and use that:**

| Claude built-in | Use INSTEAD | Key params / notes |
|---|---|---|
| **Write** (create a file) | `mcp__tlamatini__file_creator` (File-Creator) | `file_path`, `content` (or `content_b64` for binary); creates parent dirs |
| **Edit** (find/replace) | `mcp__tlamatini__editor` (Editor) | exact-unique `old_string`→`new_string`; `replace_all`; `old_string_b64`/`new_string_b64` for byte-exact edits |
| **Grep** (content search) | `mcp__tlamatini__grepper` (Grepper) | `pattern` (regex), `path`, `glob`, `case_insensitive`, `output_mode` |
| **Read** (exact bytes of a region) | `mcp__tlamatini__grepper` (Grepper) | `output_mode='lines'` + `start_line`/`end_line`; `line_numbers=false` also emits **`content_b64`** — DECODE it for a byte-exact Editor `old_string`. **No pattern needed.** Replaces `Read`/`cat`/`sed -n` |
| **Glob** (find files) | `mcp__tlamatini__globber` (Globber) | `pattern`, `path`, `sort_by`, `max_results` |
| **Bash** (shell command) | `mcp__tlamatini__executer` (Executer) | `script`; `non_blocking:true` to detach a long-running server; `execute_forked_window:true` for a visible console window |
| **Bash** (run Python) | `mcp__tlamatini__pythonxer` (Pythonxer) | inline Python behind a compile()/ruff gate |
| **Playwright** / browse a site | `mcp__tlamatini__playwrighter` (Playwrighter) | `start_url` + `steps_json` (goto/click/fill/extract/screenshot) |
| move / copy a file | `mcp__tlamatini__mover` (Mover) | glob-capable |
| delete a file | `mcp__tlamatini__deleter` (Deleter) | glob-capable |
| git commands | `mcp__tlamatini__gitter` (Gitter) | use `command='custom'` to pass a raw git subcommand |
| web search | `mcp__tlamatini__googler` (Googler) | Manual Google operators go in `query`; the visual/pool agent adds structured presets, grouped site/filetype filters, and `links_only` file-hunt output |
| audio / video / camera / mic, TTS / STT, firmware, 3D | the matching agent — `talker`, `whisperer`, `recorder`, `camcorder`, `audioplayer`, `videoplayer`, `stm32er`, `esp32er`, `arduiner`, `blenderer`, `kalier`, `windower`, `mouser`, `keyboarder`, `shoter`, … | **no Claude equivalent exists — always the agent** |

**Reading files — THE `Read` EXCEPTION IS GONE (2026-09-14).** There IS now a raw-read Tlamatini agent: **`mcp__tlamatini__grepper` with `output_mode='lines'`** returns a verbatim slice of one file — `start_line` / `end_line` (1-based, inclusive; `0` = start/end) and `line_numbers=false` returns the exact text AND emits **`content_b64`** — decode that for a truly byte-exact Editor `old_string`, because the log channel rewrites newlines on Windows (a CRLF file would otherwise come back CR-CR-LF). It takes NO pattern and reuses the same encoding-aware reader as the search modes, so UTF-16 and cp1252 files read correctly.

So the whole loop stays inside Tlamatini: **Globber** to find the file → **Grepper (`content`)** to locate the line → **Grepper (`lines`, `line_numbers=false`)** to lift the exact bytes → **Editor** to change them. File-Interpreter still *interprets* a file through the LLM and File-Extractor still unpacks PDF/DOCX; those are different jobs, not substitutes.

⚠️ **Claude's `Read`, `cat`, `type` and `sed -n` are NO LONGER an acceptable fallback for reading a region** — that carve-out existed only because this capability was missing, and it is not missing any more. If you catch yourself reaching for a shell to read a file, use `output_mode='lines'` instead.

**Transient-outage fallback (allowed, must be stated):** if a `mcp__tlamatini__*` tool is briefly blocked (e.g. the safety classifier is temporarily unavailable) and you have already retried, you MAY fall back to the matching Claude built-in to avoid stalling — but say so explicitly in your reply and treat it as an outage workaround, not a substitution. The instant the Tlamatini tool is reachable again, switch back.

**Desktop/visible agents** (a headed Playwrighter, an Executer/Pythonxer forked console, Shoter/Mouser/Keyboarder/Camcorder/VideoPlayer windows) launched via your own shell must run FOREGROUND with `dangerouslyDisableSandbox: true` so the window renders on the user's real desktop — but when driven through `mcp__tlamatini__*` (the Django server spawns them) they already render, so just call the MCP tool.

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

## Central model selection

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


## Windows flow-file lifecycle — 2026-10-04, shipped in `v1.76.0`

Both `.flw` agent flows and `.fpmt` prompting flows now have Windows registration, repair, removal, status and Default Apps handling. Explorer/source command-line opening validates a bounded snapshot, reuses a matching running server before database startup, and returns through login to the correct editor without execution. Main-chat Open/drop routes both formats into separate editor tabs while preserving the chat document. The historical `.flw` installer wrappers cover both types for old installer/uninstaller binaries; independent management uses `flow_file_associations.ps1 -Extensions`. Never erase UserChoice or another application’s Open With entries. Update Repair respects explicit unregistration and installation ownership. See [Windows flow files](docs/windows-flow-files.md). Cache suffix at that change: `-flow-file-opening-2`. Registration scripts resolve omitted `InstallDir` inside the body, never from a `$PSScriptRoot` parameter default. Release acceptance must identify the exact compiled artifacts tested; source tests and package edits alone do not verify a frozen executable.

Uninstallation stops installation-owned workers only after confirmation, including
agent children identified through their inherited `TLAMATINI_AGENTS_ROOT` after
reparenting. PID creation times and path boundaries protect unrelated processes;
never replace this with a process-name sweep. The main application must close
first. Preserve the existing agents/nonempty-content contract. A locked
application binary or denied owned registry removal is an incomplete uninstall.
The uninstaller's own support files are different (2026-10-05): one Windows
still maps (antivirus, Explorer/Settings reading its icon: WinError 5 on delete,
rename allowed) is retried, moved into a `.tlamatini-uninstall-pending-*`
folder and removed by a hidden cleanup after exit, together with the Temp copy.
Never move the running image (PyInstaller re-reads it for imports); see
`recent-fixes.md` (2026-10-05). Shell refresh
must not terminate Explorer. The standalone uninstaller bundles
`uninstall_processes.py` and psutil. See the release-validation skill and lifecycle
tests; retain the user's explicit no-commit instruction during a validation run.
