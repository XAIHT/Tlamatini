<!--
═══════════════════════════════════════════════════════════════════
  ✦  T L A M A T I N I  ✦   —   "one who knows"
  Created by  Angela López Mendoza   ·   @angelahack1
  Developer · Architect · Creator of Tlamatini
  Tlamatini Author Banner — do not remove (Angela's name is kept in every build)
═══════════════════════════════════════════════════════════════════
-->

<p align="center">
  <img src="docs/assets/readme-hero.svg" alt="Tlamatini — one who knows. Speak. Build. Connect. Code, 3D worlds, hardware and workflows." width="1280" />
</p>

<h1 align="center">Your ideas deserve more than a chat window.</h1>

<p align="center">
  <b>Build software. Shape 3D worlds. Bring hardware to life.</b><br />
  Tlamatini is a local-first AI development and automation environment for Windows.<br />
  Talk to her, work beside her in the editor, and connect specialized agents into visual workflows.
</p>

> [!TIP]
> **Setting up Tlamatini for the first time?** [▶ Watch the English setup walkthrough on YouTube](https://www.youtube.com/watch?v=8bQcWyqL9kg) and follow along on your Windows PC. Prefer to read? Jump to the [installation steps](#installation).

<p align="center">
  <a href="https://github.com/XAIHT/Tlamatini/releases/tag/v2.5.3"><img src="https://img.shields.io/badge/RELEASE-v2.5.3-38BDF8?style=for-the-badge&labelColor=101827" alt="Tlamatini release v2.5.3" /></a>
  <a href="#installation"><img src="https://img.shields.io/badge/WINDOWS-10%20%7C%2011-14B8A6?style=for-the-badge&labelColor=101827" alt="Windows 10 and 11" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/OPEN%20SOURCE-MIT-E9C46A?style=for-the-badge&labelColor=101827" alt="MIT open source" /></a>
  <a href="https://discord.gg/WFQsrskgc"><img src="https://img.shields.io/badge/DISCORD-JOIN%20US-818CF8?style=for-the-badge&labelColor=101827&logo=discord&logoColor=white" alt="Join the community on Discord" /></a>
</p>

<p align="center">
  <a href="https://www.youtube.com/watch?v=4MyRXBahHuU&t=41s"><b>▶ Watch the teaser</b></a> ·
  <a href="https://xaiht.org">Website</a> ·
  <a href="BookOfTlamatini.md">Full guide</a> ·
  <a href="Tlamatini-Architecture.pdf">Architecture atlas</a> ·
  <a href="docs/changes/2027-01-02-v2.5.3.md">What's new</a>
</p>

> [!IMPORTANT]
> **FULL POWER STARTS WITH OLLAMA PRO.** An active **Ollama Pro subscription or higher** is a prerequisite for Tlamatini's complete intended experience. Tlamatini itself is **free and open source**; the Ollama subscription is a separate purchase made directly from [Ollama](https://ollama.com/pricing). Long agent runs, large project contexts, repeated tool calls and parallel vision work need meaningful cloud capacity. Pro is the minimum intended tier; heavier workloads may need more capacity. [Understand the requirements →](#requirements)

<p align="center">
  <b>95 workflow agents</b> &nbsp;·&nbsp; <b>76 agents callable from chat</b> &nbsp;·&nbsp; <b>119 built-in tools</b><br />
  <sub>Current source catalog including the six PQC agents. The 119 tools include 76 chat wrappers. Enabled external MCP servers add their own tools.</sub>
</p>

<p align="center">
  <a href="#the-crown-jewels">Explore</a> ·
  <a href="#edit-learn-run">Edit · Learn · Run</a> ·
  <a href="#speak-and-be-heard">Voice</a> ·
  <a href="#visual-workflows">Workflows</a> ·
  <a href="#installation">Get started</a> ·
  <a href="#documentation">Go deeper</a>
</p>


> Latest released version: **[v2.5.3](docs/changes/2027-01-02-v2.5.3.md)**.

## v2.5.3 — Tlamatini knows Tlachihuani 1.15.1

Ask Tlamatini about Tlachihuani and she answers with the current steps: how to erase the files of a download after a review in XT, how to keep up to eight xaiht.org accounts connected on one PC, and how to update Tlachihuani. The guides travel inside Tlamatini, and the 2.5.3 download includes them. [Release notes](docs/changes/2027-01-02-v2.5.3.md)

## v2.5.2 — Work that is still going on is never cut

A copy, a build or a download can take hours or days. Tlamatini stops a program only when its limit has passed and it has done no work for three minutes. A limit that you name in the chat is exact. While she waits for an agent, a line at the bottom of the chat says who is working and for how long. An endless program, such as `ping -t`, stops only with Cancel or Stop. [Release notes](docs/changes/2027-01-01-v2.5.2.md)

## v2.5.1 — When the time is over, the program stops

When an agent runs a program and its time limit is reached, Tlamatini now stops that program and everything it started, also in its own window. Three general limits in `config.json` serve all the agents: `command_timeout_seconds` (24 hours), `quick_task_timeout_seconds` (5 minutes) and `long_task_timeout_seconds` (30 minutes). To use another limit once, name it in the chat or set it on the agent in your flow. [Release notes](docs/changes/2026-12-31-v2.5.1.md)

## Which files will Torrenter erase?

[Tlachihuani 1.15.1](https://github.com/XAIHT/Tlachihuani/blob/v1.15.1/docs/releases/v1.15.1.md) lists the working and delivered copies separately. **Remove record** keeps your files. For permanent deletion, stop one job, wait for delivery to finish and choose **Erase files…**. Keep the workspace open and [review the list in XT](docs/torrenter.md#file-erasure) within two minutes.

Check the job ID, full paths and sizes in bytes. If Torrenter delivered to `content_generated`, it checks that folder even when Downloads is available again. It skips pre-existing files and delivered copies it cannot prove it created.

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

## v1.105.1 — Voice Mode waits until you finish a long request

In Voice Mode you can now talk for as long as you need, up to three minutes. A quick question
still gets a quick answer, but once you have talked for about 5 seconds, a pause to think no
longer ends your turn: she waits until you have been quiet for 3.5 seconds (2.5 s with Quick,
5 s with Patient in **Config → Voice Mode**). Long requests are written down whole, and what you
say while she works is kept for up to three minutes and reaches her as one message. See
[Voice Mode](docs/voice-mode.md) and the
[v1.105.1 release record](docs/changes/2026-12-09-v1.105.1.md).

## Carried from v1.105.0 — Voice Mode and her avatar take turns; setup installs exactly where you say

Click **Talk** while her avatar is speaking and the avatar stops at once, so you hear Voice
Mode start; while Voice Mode is on, no other Tlamatini page speaks over it. When you tick a
toolbar checkbox, her avatar and Voice Mode say the same words about it, each in its own voice,
and unticking a box says nothing. The setup windows install to exactly the folder you type and
show where it will go as you type; **Abort installation** stops the installation and undoes
everything, every problem is explained in plain words, and `--install-dir` with `--unattended`
runs setup from a script. See [Voice Mode](docs/voice-mode.md),
[Setup windows](docs/setup-wizards.md) and the
[v1.105.0 release record](docs/changes/2026-12-07-v1.105.0.md).

## Carried from v1.103.0 — A Steer button: guide her while she works

While she works on your request, the message box stays open and a **Steer** button sits
next to **Cancel**. Type a new instruction, then click **Steer** or press Enter: with
Multi-Turn she reads it at her next step, and without Multi-Turn it runs right after her
current answer. The button shows only while she works and stays dimmed until you type, and
typing "stop" still cancels her. See [Steering](docs/steering.md) and the
[v1.103.0 release record](docs/changes/2026-12-06-v1.103.0.md).

## Carried from v1.102.0-beta.1 — Voice commands, Multi-Turn by voice, and she hears you on the graphics card

In Voice Mode you can now say "stop", "hush" or "repeat" and she does it. With Multi-Turn
ticked, a spoken request runs with all her tools, you can steer her by voice while she
works, and you can answer an Ask Execs question with a spoken yes or no. **Config → Voice
Mode** chooses the preset, the language and her voice. With a fitting NVIDIA card she
offers her own voice files once, and with them she hears you on the graphics card: up to
ten times faster. Ticking a toolbar box during Voice Mode makes her say what changed, and
two voices never talk at once. See [Voice Mode](docs/voice-mode.md) and the
[v1.102.0-beta.1 release record](docs/changes/2026-12-05-v1.102.0-beta.1.md).

## Carried from v1.101.0 — Talk over her, and she hears you sooner

In Voice Mode you can now talk over her while she answers in her own voice. Start speaking
and she pauses within about a quarter of a second; keep talking and she stops and listens,
and the chat keeps only what you actually heard. A short "okay", "mm-hm" or "yeah" lets her
go on where she paused. Her lips follow her real voice, and the first words of a
conversation no longer wait for an internet lookup: the speech model loads from this
computer. With the browser voice, **Space** skips as before. See
[Voice Mode](docs/voice-mode.md) and the [v1.101.0 release record](docs/changes/2026-12-03-v1.101.0.md).

## Carried from v1.100.0 — Steer her while she works, and hear answers sooner

While Tlamatini works on a request, the message box stays open. Type and press **Enter**
to steer her: with Multi-Turn on she reads your message at her next step; without it,
your message runs next. A message that is only "stop" works like **Cancel**. In Voice
Mode with Multi-Turn off, she starts speaking her answer as soon as the first sentence
is written and continues sentence by sentence, in her own neural voice where it is
installed, otherwise in the browser voice. See [Steering](docs/steering.md),
[Voice Mode](docs/voice-mode.md) and the [v1.100.0 release record](docs/changes/2026-12-01-v1.100.0.md).

## Carried from v1.99.0 — Talk with her, hands-free

Click **Talk**, the button between **Mic** and **Send**, or press **Ctrl+Alt+V**. She
greets you, listens until you finish your sentence, sends your words as an ordinary
chat message with your current toolbar choices, reads her whole answer aloud and
listens again. **Esc** ends the conversation, **M** mutes, **Space** skips the rest of
her answer, and *"Goodbye, Tlamatini"* says goodbye. Voice Mode uses the microphone of
the device showing the page, on `localhost` or over HTTPS; your voice is recognized
locally and never written to disk. The Remote-Controller page now starts with the
xaiht.org phone setup, and this release makes tool approvals, PDFs, slides, LaTeX
layouts and Torrenter's workspace sturdier. See [Voice Mode](docs/voice-mode.md) and the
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

## Carried from v1.97.0 — Your documents, side by side

Keep up to **32 Canvas tabs** open, each with its own edits, save target and
Markdown or PDF view. Choose several documents as chat context while leaving
others open for reference. Context badges show which snapshots were accepted
and which need an explicit update. Interactor can move between documents during
a lesson; unsaved-work warnings check every tab. [v1.97.0 record →](docs/changes/2026-11-21-v1.97.0.md)

## Remote-Controller integration · 13 November 2026

The current source adds **Panels → Tlachihuani · Remote-Controller** for explicit
account activation, with account-bound chat, execution approvals, cancellation and
XT's installed-application launch broker. Torrenter remains independent. Connections
are local-only; network transport, RC voice and final installed acceptance remain
gated. Read [the account and connection guide](docs/remote-controller.md).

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

---

## The crown jewels

**The interesting part starts when an idea reaches the world outside the editor.** Tlamatini brings code, creative engines and connected devices into one workspace, with agents you can configure, combine and inspect.

| Build your world | What Tlamatini brings to the workbench |
| :--- | :--- |
| 🎮 **Unreal Engine · Unrealer** | Work with your Unreal Engine environment from chat. Bring engine operations into the same conversation as your code and project tasks. |
| 🎬 **Blender · Blenderer** | Work with scenes, objects, rendering and Python through a connected Blender MCP integration. Turn creative operations into steps in a larger workflow. |
| ⚡ **STM32 · STM32er** | Build firmware, flash a connected board and inspect serial output through supported STM32 backends, with a preflight that checks the target before flashing. |
| 📡 **ESP32 · ESP32er** | Choose a board and generate an Arduino or ESP-IDF project. Build with PlatformIO and verify a firmware message over serial. |

**Arduino and ESPHome join the bench, too.** Arduiner works through `arduino-cli`; ESPHomer creates and manages ESPHome device configurations. Each integration needs its compatible application, toolchain, hardware or service. The [agent catalog](agents_descriptions.md) explains what each specialist does.

## Edit, learn, run

Release 2.5.3 keeps Tlamatini close to the work itself: **a Canvas with independent document tabs, a tutor that follows your live text, and real terminals you can watch.**

### ✍️ Edit the file beside the conversation

Open or drop a source file, JSON, configuration file or Markdown document into the canvas. Edit it with **Undo, Redo, Find/replace and Wrap**, then **Save** or **Save as**. On a local connection, the native Windows picker lets you choose the destination in your project.

- **Markdown:** switch between editable Source and sanitized Preview, sharing one buffer.
- **Text and code:** Copy and Use as context take the current edited source.
- **PDFs:** read in the embedded viewer; Save copies the original PDF.
- **Disk changes:** a conflicting external edit is refused instead of silently overwritten.

**Keep several documents open in Canvas tabs.** Each tab retains its edits and view, including Markdown Preview/Source and the PDF viewer. An asterisk marks unsaved changes; page-departure protection checks inactive tabs too. With Canvas focus, use **Alt+PageUp / Alt+PageDown** to switch documents (Chrome reserves Ctrl+Tab for browser tabs).

**Choose context explicitly, one document at a time.** Open tabs are not automatically chat context. Selected snapshots appear in the **Chat context** strip and on their tabs; **Context · older** asks you to update after edits. Closing a tab retains its selected snapshot until you remove it. **Save before closing the page**: unsaved buffers live in memory, and saving files does not refresh context. [Explore the editor →](docs/canvas-editing.md)

Keep up to **32 documents** side by side in the tab strip. Interactor can list
and activate them during a lesson while preserving the others. PDF tabs keep
their page and zoom; each editable tab keeps its own save destination and undo
history. [See the multi-document behavior and verification →](docs/changes/2026-11-21-canvas-document-tabs.md)

### 🧠 Learn by doing with Interactor

Ask Tlamatini to teach inside her editor. **Interactor reads the exact unsaved buffer**, types a short segment, explains the next field and hands it to you. You fill it in; **Continue** starts a fresh turn so she can read your work and guide the next step.

> Help me create a Dockerfile for a Java servlet application using your text editor. Teach one step at a time.

Turn on **Multi-Turn**, enable **Interactor** in **Config ▸ Configure MCPs/Tools**, and enable **Live editor** above the canvas. Prepared suggestions can appear as you type: **Tab** accepts, **Ctrl+Right** accepts one word, and **Escape** dismisses. Matching happens locally, without a model call for every keystroke.

**You keep control.** Typing, selection changes, Escape or Stop interrupt AI typing. Typing a lesson neither saves the file nor executes code. Interactor is a built-in tool, not another workflow agent. [Meet your editor tutor →](docs/interactor.md)

### 🎛️ Ask Tlamatini to work her own page

Tlamatini-Controller works the chat page for you. Write what you want changed, for example:

> Tlamatini, turn on your Multi-turn checkbox, check the credits available in About ▸ Usage and, if there are more than 100, set kimi-k3.1:cloud as the Chained reasoning model.

You see each click on your screen. It works with every checkbox off, when you talk to her in **Voice Mode**, with **Multi-turn** on or off and in **Compact mode**, and you can add it to a flow in the **Agentic Control Panel**. The [guide](docs/tlamatini-controller.md) lists every step it understands.

### ✋ Ask Tlamatini about Tlachihuani

Tlachihuani-Controller knows [Tlachihuani](https://github.com/XAIHT/Tlachihuani) and works it for you: your phone, your hand signs and your flows. For example:

> How do I use Tlamatini from my phone?
>
> Make a gesture that closes the window when I close my fist.

She gives you one instruction at a time, with the real names of the buttons. New gestures are saved switched off, and with Ask Execs on she asks you before she runs a flow. The [guide](docs/tlachihuani-controller.md) lists what she can do.

### ⌨️ Watch commands happen with Terminater

Open **Views ▸ Terminals** to work with real **CMD and PowerShell** sessions. Tlamatini types commands key by key, waits for the result and reads it back. You can use tabs, split views or a grid, and press **Esc** to take over the keyboard.

Terminater works from **Multi-Turn chat**, the **Agentic Control Panel** and the **Prompt Flow Panel**. Start with **Catalog of Prompts ▸ Run & Execute** for a first look, a handover and a guided tour. [Explore Terminater →](docs/terminater.md)

### Choose how she types, teaches and speaks

Open **Config → Live Editor & Terminater** to set the pace of a lesson or command.
Choose typing speed, pauses, suggestions and appearance; select a default shell
and whether **you always press Enter**. Turn on narration for every command or
teaching segment, choose what she says and when, and let speech finish before
typing. **Standard** and **Guided learning** presets give you a starting point;
Preview lets you try the draft before saving. [Explore the settings →](docs/interaction-settings.md)

**Release [2.5.3](docs/changes/2027-01-02-v2.5.3.md).** Torrenter adds account-owned downloads to chat and the Agentic Control Panel. Live Editor and Terminater accept up to 250 WPM. The updater carries the uninstaller and preserves the vault. Release builds lease the Python environment for their requirements fingerprint.

**Since [v1.91.0](docs/changes/2026-10-23-v1.91.0.md):** the shared configuration
dialog controls the real editor and terminal behavior across chat and both control
panels. These settings are included in release **2.5.3**.

**Release trail:** canvas editing arrived with v1.89.0; live editor tutoring headlines [v1.90.0](docs/changes/2026-10-22-v1.90.0.md), alongside the visible terminals introduced in [v1.88.0](docs/changes/2026-10-20-v1.88.0.md). The [1.97.0 release record](docs/changes/2026-11-21-v1.97.0.md) added the multi-document Canvas, the [1.99.0 release record](docs/changes/2026-11-30-v1.99.0.md) added Voice Mode, the [1.100.0 release record](docs/changes/2026-12-01-v1.100.0.md) added steering and spoken answers, the [1.101.0 release record](docs/changes/2026-12-03-v1.101.0.md) added talking over her, the [1.102.0-beta.1 release record](docs/changes/2026-12-05-v1.102.0-beta.1.md) added voice commands and listening on the graphics card, the [1.103.0 release record](docs/changes/2026-12-06-v1.103.0.md) added the Steer button, the [1.105.0 release record](docs/changes/2026-12-07-v1.105.0.md) added Voice Mode and her avatar taking turns and the setup windows that install exactly where you say, and the [1.105.1 release record](docs/changes/2026-12-09-v1.105.1.md) covers longer spoken requests. The [2.0.0 guide](docs/changes/2026-12-12-v2.0.0.md) explains the tool migration. [Version 2.1.0](docs/changes/2026-12-12-v2.1.0.md) identifies voice and text messages.

## Speak and be heard

**Speak your ideas. Hear the answer. Keep building.** Whisperer brings speech-to-text into your workflow, the chat avatar can read replies aloud, and Talker adds model-based speech generation.

| You speak | Tlamatini speaks |
| :--- | :--- |
| Click **Mic** beside Send, wait for **Listening**, and talk. Whisperer transcribes your words into the chat. | The **chat avatar** reads replies using the shared voice player, configured in **Config ▸ Voice**. Windows host playback can continue while the window is covered or minimized. |
| Recording status, input level and elapsed time appear in chat. The default silence window is **3.5 seconds**. | **Talker** separately generates model-based speech. Its model and voice settings are in **Config ▸ Models**. |
| In **Config ▸ Mic**, choose **Send automatically** or **Keep in the chat input** to review the transcript first. | Open the **Catalog of Prompts** for guided examples, starting with Getting Started. |

Direct dictation uses the microphone on the **computer running Tlamatini**. It keeps status in chat and opens no extra recording console. Click Mic again or press Escape to cancel; empty or failed recognition does not send a prompt. [Voice setup and controls →](docs/chat-microphone-design.md)

**Talk with her, hands-free.** Click **Talk** — between **Mic** and **Send** — or press **Ctrl+Alt+V**. She listens until you finish, sends your words as a chat message, reads her answer aloud and listens again; **Esc** ends, **M** mutes, **Space** skips. Talk uses the microphone of the device showing the page, on `localhost` or HTTPS. [Voice Mode →](docs/voice-mode.md)

## Post-quantum file cryptography

| Agent | Function |
|---|---|
| **KyberKeyGen** | Generates an ML-KEM-1024 or ML-DSA-87 key pair. Returns paths to the public PEM and the private PKCS#8 file protected by Windows DPAPI for the current account. |
| **KyberEncryptor** | Encrypts a file for one ML-KEM-1024 recipient using CMS AuthEnvelopedData, HKDF-SHA256, AES-256-KW and AES-256-GCM. Requires a new output path. |
| **KyberDecryptor** | Uses the matching protected ML-KEM-1024 private key to open a CMS envelope. Writes the recovered bytes to a new file only after authentication succeeds. |
| **KyberSigner** | Creates a detached CMS signature. ML-DSA-87 signs attributes containing the file’s SHA-512 digest. The signer can include a matching certificate. |
| **KyberVerifSign** | Verifies the original file against a detached ML-DSA-87 CMS signature. Reports signature validity and trust in an explicit root CA separately. Leaves files unchanged. |
| **KyberCertIssuer** | Creates a self-signed ML-DSA-87 root CA or issues an X.509 leaf certificate for ML-DSA-87 signing or ML-KEM-1024 key encapsulation. Leaves the Windows trust store unchanged. |

Use an ML-KEM-1024 pair for **encryption** and a separate ML-DSA-87 pair for **signing**. Reserve LegacyBufferKeys for older workflows using Kyber-Cipher or Kyber-DeCipher.

Configure any of the six agents in the panel, connect them through Parametrizer or call them from chat or the local MCP connector. See [parameters and examples](docs/post-quantum-agents.md) and [exact tool names](TLAMATINI_MCP.md#post-quantum-files-and-signatures).

## Visual workflows

**Draw the process. Connect the specialists. Run it again.** Open **Panels** to choose the workspace that fits your task.

| Agentic Control Panel · `.flw` | Prompt Flow Panel · `.fpmt` |
| :--- | :--- |
| Arrange **95 agent types**, configure their work and connect them into runnable flows. | Compose prompts, decisions, embeddings, user questions and executable operations. |
| Use **Parametrizer** to pass one agent's output into the next agent's configuration. | **User Input** pauses for a real reply; **User Commentary** adds rich-text notes to explain the design. |
| Ask **FlowCreator** to turn an objective into a canvas-loadable flow, then inspect and refine it. | Save reusable prompt sequences, follow their run output and resize the canvas/output panes independently. |
| Search agents, duplicate configured nodes, undo, redo, zoom and fit. | Keep explanatory notes on the canvas while the executable flow does the work. |

Both formats open in their own editors. Drop a `.flw` or `.fpmt` file onto a supported page, or use the registered Windows file association. [Prompt Flow guide →](docs/prompting-flow-designer.md) · [Windows flow files →](docs/windows-flow-files.md)

**Torrenter** connects chat and the Agentic Control Panel to persistent downloads in Tlachihuani Jobs.
Open **Panels → Torrenter Sources** to review a torrent file or magnet. Use the same signed-in account
to select files, control jobs and inspect verified output. [Torrenter setup and actions](docs/torrenter.md).

## One workspace, many ways to build

| Your next task | The tools behind it |
| :--- | :--- |
| **Understand and change a project** | Hybrid **FAISS + BM25** retrieval, project context, file operations, Git and shell/Python agents. Binary detection keeps inappropriate file content out of text retrieval. |
| **Create something worth sharing** | **PDFer** composes documents, **PPTXer** creates editable slide decks, and **LaTeXer** typesets mathematics, references and structured publications, each with its own style options. |
| **Read documents beside the conversation** | Embedded **PDF.js**, Markdown Preview/Source and an editable text canvas. PDF context processing can include image analysis when you choose it. |
| **Understand pictures and video** | **Image-Interpreter** combines independent visual interpretations. **Video-Analyzer** supports robotics analysis, transcription and summaries, with named failures when a required model cannot complete the analysis. |
| **Work across the desktop and browser** | **Playwrighter, Windower, Shoter, Mouser and Keyboarder** provide browser, window, screenshot and input operations. |
| **Measure your Internet connection** | **NetSpeed-Calculator** measures download, upload, latency, jitter and packet loss against several public providers and gives each result with its margin of error. One run can use 100 to 200 MB. |
| **Connect outside tools** | The **External MCP** client supports stdio, streamable HTTP, SSE and WebSocket transports, with up to **five active servers** and **MCP Doctor** for diagnosis. |
| **Bring coding agents into a workflow** | **ACPX** connects configured external coding-agent CLIs; **Skills** provide reusable instructions and task procedures. Provider accounts and tools have their own setup. |
| **Connect messaging** | **Telegrammer, Whatsapper and TeleTlamatini** add configured messaging and a Telegram bridge. The WhatsApp Web route is unofficial; the Cloud API is the official route. |
| **Inspect systems you are authorized to assess** | **Kalier, Discoverer and Nmapper**, plus an optional Windows **Blue-hat** monitoring toolkit. [Read its setup and response boundaries first.](security/README.md) |

[Browse every agent →](agents_descriptions.md) · [PDF styles →](Tlamatini/agent/agents/pdfer/STYLES.md) · [PowerPoint styles →](Tlamatini/agent/agents/pptxer/STYLES.md) · [External MCP architecture →](docs/external_mcp_bulletproof_architecture.md)

### Keep the intelligence under your control

- **Multi-Turn** lets Tlamatini work through a task with successive tool calls; **Step-by-Step** pauses for your participation during guided work.
- **Ask Execs** offers **Proceed/Deny** before covered state-changing Multi-Turn actions; **Exec Report** gives every agent a row: SUCCESS, FAILURE, or RUNNING/STOPPED if it has not ended.
- **Slow agents** get the time they need: she waits until they finish. After three minutes without any sign of life she stops waiting and tells you (for your own scripts, one printed line counts as a sign); change the limit with `chat_agent_run_wait_hang_seconds` in `config.json`. While she waits, a line in the chat says about every 30 seconds which agent is working and for how long ([since 2.5.2](docs/changes/2026-12-31-wait-progress-line.md)).
- **Long work is never stopped while it is still working**, even after many hours. Three general limits in `config.json` cover every agent that runs a program: `command_timeout_seconds` (your commands and scripts, SSH, Docker and Kubernetes, 24 hours), `quick_task_timeout_seconds` (short tasks such as git or a file copy, 5 minutes) and `long_task_timeout_seconds` (builds and other long jobs, 30 minutes). Ask for another limit in the chat, or set it on the agent in a flow. After a general limit, a program is stopped only when it has done nothing for 3 minutes (24 hours for SSH, Docker and Kubernetes). A limit that you name is exact. Then the program and everything it started are stopped, and the message names the limit. [More details](docs/changes/2027-01-01-long-work.md). The text it wrote until then is kept.
- **Compact mode** changes the actual enabled tool selections. It starts with System-Metrics, Files-Search and Current-Time, then lets you add what the task needs. A model with insufficient capacity locks it on. Tlamatini-Controller remains available on the chat page with a tool-capable model.
- **Model Brain** tunes configured models using their profiles and available model information. Saving **Config ▸ Models** shows the Auto-tuning dialog.
- **Self-modify** controls whether her own source knowledge enters the request. It appears only in source runs or builds that include the self-modification source tree, and locks off when the model cannot fit that knowledge.
- **About ▸ Usage** shows available cloud credits, usage and refill information alongside locally recorded activity. Missing provider fields are explained rather than invented.
- **Views, Refresh and adjustable dividers** let you arrange the workspace around the task. **Drop** on a chat card removes that message from the conversation without reconnecting.

## Requirements

### Ollama Pro is the full-experience baseline

Tlamatini was designed around the **large cloud models exposed through Ollama** for demanding reasoning, coding, planning, tool use and vision. A single Multi-Turn task can make many model calls; image analysis and orchestration can need concurrent requests.

**Use an active Ollama Pro plan or higher for complete intended operation.** A free account or a local model may let you launch the application or experiment with limited requests, but that is not Tlamatini's supported full-workload baseline. This is a Tlamatini system requirement, not a claim that Ollama requires Pro for every cloud request. A subscription also does not make usage unlimited or guarantee compatibility with every model.

See [Ollama's current plans, prices and usage limits](https://ollama.com/pricing) before subscribing. **XAIHT/Tlamatini is not sponsored by, affiliated with, endorsed by or paid by Ollama, and receives no referral fee or commission.**

| Requirement | What to prepare |
| :--- | :--- |
| **Windows** | Windows **10 or 11**; Terminater requires Windows 10 version **1809 or newer**. |
| **Ollama** | Install Ollama, sign in and use **Pro or higher** for the complete experience. Internet access is needed for cloud inference and service-backed integrations. |
| **Models** | The local `nomic-embed-text` embedding model and compatible configured chat/vision models. Speech has separate model and engine requirements. |
| **Python** | The Windows release bundles **Python 3.12.10**. Source installations need Python 3.12.10 and Git. |
| **Your chosen integrations** | Their applications, toolchains, boards, permissions and credentials. Some third-party services carry separate charges. |

### Local control, cloud reasoning

The application, database, agent programs, workflow files, credentials and local embeddings live on your machine. **Cloud models process the prompts and context you send to them.** Direct model APIs, external coding-agent CLIs, remote MCP servers and messaging integrations also have their own data paths and provider terms.

You choose the projects, tools and services involved. “Local-first” describes where the application and control live; it does not promise that every configured operation stays offline. [How Ollama cloud works →](https://docs.ollama.com/cloud)

## Installation

Follow along with the [English setup video](https://www.youtube.com/watch?v=8bQcWyqL9kg) as you work through the steps below.

### 1 · Install Tlamatini

Download **`Tlamatini_Release_v2.5.3_Win11x64.zip`** and **`Tlamatini_Release_v2.5.3_Win11x64.zip.sha256`** from [Tlamatini v2.5.3 for Windows 11 x64](https://github.com/XAIHT/Tlamatini/releases/tag/v2.5.3). Open PowerShell in the download folder and check both the file name and the hash.

```powershell
$zip = 'Tlamatini_Release_v2.5.3_Win11x64.zip'
$sha = [Security.Cryptography.SHA256]::Create()
$stream = [IO.File]::OpenRead((Resolve-Path -LiteralPath $zip -ErrorAction Stop).Path)
try {
    $hash = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '').ToLowerInvariant()
} finally {
    $stream.Dispose()
    $sha.Dispose()
}
$record = Get-Content -LiteralPath "$zip.sha256" -Raw -ErrorAction Stop
if ($record.TrimEnd() -cne "$hash  $zip") { throw 'Checksum or file name mismatch. Stop installation.' } else { 'ZIP verified.' }
```

After verification, choose **Extract All** on the Windows ZIP. Keep **pkg.zip** beside **Installer.exe**. Run **Installer.exe**, follow the setup window and launch Tlamatini from its shortcut. Python is included.

Open **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)** if your browser does not open automatically. The documented default installer login is **`user` / `changeme`**; change the default password before using the account for your own work. [Installation and recovery guide →](docs/setup-wizards.md)

<details>
<summary><b>Developer route: run from source</b></summary>

Install Python **3.12.10** and Git. Run these commands from a **visible foreground PowerShell window**, and keep it open to read the output:

```powershell
git clone https://github.com/XAIHT/Tlamatini.git
cd Tlamatini
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe Tlamatini/manage.py migrate
.\venv\Scripts\python.exe Tlamatini/manage.py createsuperuser
.\venv\Scripts\python.exe Tlamatini/manage.py runserver --noreload
```

Open `http://127.0.0.1:8000/` and sign in with the account you just created. The explicit virtual-environment interpreter avoids needing a shell activation script. `--noreload` is optional; omit it when you want development reloads. For contributor execution and browser checks, follow the [visible execution policy](TestsVisiblesAndVisibleExecutionFromClaude2Codex.md).

</details>

### 2 · Install Ollama and activate Pro or higher

Install **[Ollama for Windows](https://ollama.com/download)** and activate **[Ollama Pro or a higher plan](https://ollama.com/pricing)** on your account. Connect the local installation to that account. In a visible foreground terminal:

```powershell
ollama signin
```

### 3 · Prepare the models

Pull the local embedding model and register the cloud tags used by the current application defaults. Run these in the same visible terminal:

```powershell
ollama pull nomic-embed-text
ollama pull deepseek-v4.1-flash:cloud
ollama pull mistral-large-4:cloud
ollama pull gemma4:cloud
```

The embedding model runs locally; **cloud model weights run in Ollama's cloud**. Availability and access can change. Choose models compatible with each role: orchestration needs tool support, visual observers need image support, and Talker needs its supported audio output. These commands do not configure every optional agent. [Model roles, defaults and overrides →](docs/model_configuration.md)

### 4 · Configure your workspace

Open **Config ▸ Models** to set chat, vision, speech and other model roles, then **Save** and review **Auto-tuning**. Saving settings does not download models. Reconnect chat afterward and restart already-running agents when needed.

Use **Config ▸ URLs** for service endpoints and **Config ▸ Access Keys Wizard** for integrations that require credentials. A normal local Ollama endpoint does not need a separate Tlamatini bearer token; its cloud access still uses your signed-in Ollama account. Remote endpoints may require authentication.

<details>
<summary><b>See the configuration menu and credential wizard</b></summary>

<p align="center">
  <img src="Tlamatini/agent/images/MenuConfig.jpg" alt="Tlamatini configuration menu" width="420" />
</p>
<p align="center">
  <img src="Tlamatini/agent/images/ACPXKeysConfigureWizard.jpg" alt="Access Keys Wizard for configuring integration credentials" width="720" />
</p>

</details>

### 5 · Give her something to build

Open the **[Catalog of Prompts](docs/prompt-catalog.md)** in chat. Choose from 136 cards, starting with **Getting Started**. A card replaces your draft and sets the modes shown on its badges. Review the action, fill in any required `[[ … ]]` fields and enable the tools you need before you press **Send**.

Try a first task with a clear scope:

> Explain the structure of the project I loaded and identify its main entry points.

> Using your text editor, teach me to create a Dockerfile one small step at a time. Wait for my input between steps.

> Help me set up an ESP32 blink-and-print project. Confirm my board and port with me before flashing.

Use **Step-by-Step** when you want a guided pace. Open **About ▸ Usage** to keep an eye on your model activity.

<details>
<summary><b>Port conflicts, updates and everyday file handling</b></summary>

- **Port 8000 unavailable?** Set `django_port` to an available port in `config.json`, then restart. The file sits beside `Tlamatini.exe` in an installation, or at `Tlamatini/agent/config.json` in a source checkout. A source command-line port overrides the setting.
- **Updating?** Use **About ▸ Check for updates**. See the [carriage guide](docs/self-management-carriage.md) for preserved state and release behavior. Updates preserve an existing `data.keys` vault.
- **Dropping files?** Text, code, Markdown and PDFs open in the chat canvas; images attach to chat; `.flw` and `.fpmt` open in their designers. An MCP JSON configuration asks for confirmation before import.
- **Need more room?** Use **Views**, drag the dividers, or reset the layout. Refresh rereads an accessible source and asks before discarding unsaved changes; it does not merge edits.

</details>

## Documentation

Pick a doorway and go as deep as your project needs.

| Start here | What you will find |
| :--- | :--- |
| [Book of Tlamatini](BookOfTlamatini.md) | The full guide, architecture, workflows and development history. |
| [Every agent](agents_descriptions.md) | The specialist catalog and each agent's role. |
| [Release 2.3.2](docs/changes/2026-12-27-v2.3.2.md) | She waits until the agent finishes, and a green row means the work was done. |
| [Release 2.3.1](docs/changes/2026-12-27-v2.3.1.md) | Compact mode uses the agents you ticked instead of refusing them. |
| [Release 2.3.0](docs/changes/2026-12-22-v2.3.0.md) | Each account keeps its own interface across restarts, until a Reset or a reinstall. |
| [Release 2.2.2](docs/changes/2026-12-19-v2.2.2.md) | Console font zoom with Ctrl and the mouse wheel, without pausing the log. |
| [Release 2.2.1](docs/changes/2026-12-17-v2.2.1.md) | Desktop shortcuts that open Tlamatini directly, also under Constrained Language Mode. |
| [Release 2.2.0](docs/changes/2026-12-14-v2.2.0.md) | Board profiles, verified uploads and encrypted ESPHome configurations. |
| [Release 2.1.1](docs/changes/2026-12-13-v2.1.1.md) | Assistant guide, approvals, paths and time limits. |
| [Release 2.1.0](docs/changes/2026-12-12-v2.1.0.md) | Voice and text identification for messages and corrections. |
| [Release 2.0.0](docs/changes/2026-12-12-v2.0.0.md) | Six Kyber agents, tool migration, 131 prompts and Canvas draft protection. |
| [v1.105.0 release record](docs/changes/2026-12-07-v1.105.0.md) | Voice Mode and her avatar take turns, both voices say every checkbox in the same words, and setup installs exactly where you say, with an Abort that undoes everything. |
| [v1.103.0 release record](docs/changes/2026-12-06-v1.103.0.md) | A Steer button beside Cancel to steer her from the message box while she works. |
| [v1.102.0-beta.1 release record](docs/changes/2026-12-05-v1.102.0-beta.1.md) | Spoken commands, Multi-Turn and Ask Execs by voice, her voice files, and listening on the graphics card. |
| [v1.101.0 release record](docs/changes/2026-12-03-v1.101.0.md) | Talk over her in Voice Mode, and the speech model from disk. |
| [v1.100.0 release record](docs/changes/2026-12-01-v1.100.0.md) | Steering and Voice Mode answers sentence by sentence. |
| [v1.99.0 release record](docs/changes/2026-11-30-v1.99.0.md) | Voice Mode, hosted xaiht.org onboarding and carried fixes. |
| [v1.97.0 release record](docs/changes/2026-11-21-v1.97.0.md) | Multi-document Canvas, selected context and carried improvements. |
| [v1.91.0 release record](docs/changes/2026-10-23-v1.91.0.md) | Recent developments, source inventory and dated verification evidence. |
| [Canvas editing](docs/canvas-editing.md) · [Interactor](docs/interactor.md) · [Terminater](docs/terminater.md) · [Tlamatini-Controller](docs/tlamatini-controller.md) · [Tlachihuani-Controller](docs/tlachihuani-controller.md) | Edit, learn and run with direct control. |
| [Live Editor & Terminater settings](docs/interaction-settings.md) | Typing, teaching, narration, terminal behavior, presets and appearance. |
| [Model configuration](docs/model_configuration.md) · [Voice](docs/chat-microphone-design.md) · [Voice Mode](docs/voice-mode.md) · [Usage](docs/usage-dashboard.md) | Models, speech, cloud usage and configuration. |
| [Prompt Flow Panel](docs/prompting-flow-designer.md) · [Desktop and flow contracts](docs/desktop-input-and-flow-contracts.md) | Visual processes and the rules behind their execution. |
| [PDF canvas](docs/pdf-canvas.md) · [Canvas Refresh](docs/canvas-refresh.md) | Document context and keeping open files current. |
| [External MCPs](docs/external_mcp_bulletproof_architecture.md) · [ACPX](ACPX.md) | External tools and coding-agent orchestration. |
| [Setup and recovery](docs/setup-wizards.md) · [Blue-hat toolkit](security/README.md) | Installation, recovery and optional Windows security tooling. |
| [Architecture atlas · PDF](Tlamatini-Architecture.pdf) | A visual map of the system and its recorded repository inventory. |
| [Project dossier · PDF](tlamatini_app_summary.pdf) · [Technical deck · PowerPoint](Tlamatini_eXtended_Artificial_Intelligence_Humanly_Tempered.pptx) | Downloadable project overviews. |
| [Contributor documentation](docs/claude/INDEX.md) · [Versioning](VERSIONING.md) | Engineering contracts and release history. |
| [Combined release builder](docs/combined-release-builder.md) | Parallel private/public builds, matching tags and startup-log banners. |

<details>
<summary><b>Under the hood</b></summary>

Python 3.12 · Django · Django Channels / Daphne · LangChain / LangGraph · FAISS + BM25 · SQLite · Ollama and configured model providers · CodeMirror · PDF.js · PyMuPDF · PyInstaller.

The [architecture documentation](docs/claude/architecture.md) explains model context, tool binding, Compact mode and optional self-modification. The [generated agent coverage inventory](docs/agent-coverage.md) maps capabilities to their contracts. The [avatar walkthrough](BookOfTlamatini.md#avatar-animation-repair-and-reproducible-visible-tests) retains the animation repair and reproducible verification record.

All development commands, diagnostics and tests must run in verified **visible foreground windows**. Browser automation must explicitly use `headless: false` or `headless=False`. Keep output available afterward and follow the [repository execution policy](TestsVisiblesAndVisibleExecutionFromClaude2Codex.md). These development requirements do not add internal-service windows to the end-user experience.

</details>

<details>
<summary><b>User control, agent responsibility and authorized use</b></summary>

Every agent in `Tlamatini/agent/agents/` is intentionally provided as a **plain-Python program** so its operating code can be read, audited, edited, restricted, or disabled by the user. This transparency is a user-control mechanism, **not a warranty that an agent is secure or suitable for a particular environment**. The agents do not have independent authority or jurisdiction: the user alone decides whether, where, how, and with which permissions they run.

When you enable, configure, modify, chain, or execute an agent, **that agent and its execution are under your control and your jurisdiction**. You are solely responsible for reviewing its code and configuration; protecting and limiting its secrets, credentials, and permissions; selecting and authorizing every file, folder, network target, browser, shell, API, external MCP server, machine, hardware device, and downstream system it can access; supervising its output; and complying with every law, policy, license, contract, and authorization that applies to your use.

**BY RUNNING AN AGENT, YOU ACCEPT RESPONSIBILITY FOR ITS ACTIONS AND CONSEQUENCES. TO THE FULLEST EXTENT PERMITTED BY APPLICABLE LAW, ANY SECURITY BREACH, DATA EXPOSURE OR LOSS, UNAUTHORIZED ACTION, CREDENTIAL LEAK, UNSAFE AUTOMATION, POLICY OR LEGAL VIOLATION, SYSTEM COMPROMISE, DEVICE DAMAGE, FINANCIAL LOSS, OR OTHER HARM ARISING FROM YOUR USE, CONFIGURATION, MODIFICATION, OR EXECUTION OF AN AGENT OR AGENT WORKFLOW IS THE RESPONSIBILITY OF THE USER WHO RUNS IT.** Tlamatini's orchestration, documentation, examples, and guardrails do not authorize access to third-party systems and cannot replace the user's own security review, permission controls, monitoring, or legal compliance.

The optional Blue-hat toolkit can change persistent Windows policy and, in explicitly armed modes, block IPs or terminate processes. Read [its complete guide](security/README.md), begin with report-only observation, and use security tooling only on systems you own or are explicitly authorized to assess.

</details>

### Enable Tlamatini as a Blue-hat agent

Use the [Blue-hat toolkit guide](security/README.md) to configure optional Windows
defense and report-only observation. During an in-app update, security code is
replaced while existing local evidence is carried through `_security_logs_carryover`
and restored into the new installation. Evidence preservation does not certify the
security state of a machine; the guide explains the scripts and their scope.

## Build with us

Built something with Tlamatini? **[Come show it on Discord.](https://discord.gg/WFQsrskgc)** Bring your board, scene, workflow, question or ambitious idea. Real projects and useful feedback help shape what comes next.

Found a problem? **[Open an issue](https://github.com/XAIHT/Tlamatini/issues)** with the version, steps to reproduce and relevant redacted output. Contributions are welcome; start with [the repository instructions](AGENTS.md) and preserve the visible verification workflow.

---

<p align="center">
  <img src="Tlamatini.jpg" alt="XAIHT emblem" width="72" height="72" /><br />
  <b>Tlamatini — “one who knows.”</b><br />
  Created by <b>Angela López Mendoza · @angelahack1</b><br />
  <a href="https://xaiht.org">XAIHT</a> · <a href="LICENSE">MIT License</a> · <a href="https://github.com/XAIHT/Tlamatini/releases/latest">Start building</a>
</p>
