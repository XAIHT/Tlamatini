<!--
═══════════════════════════════════════════════════════════════════
  ✦  T L A M A T I N I  ✦   —   "one who knows"
  Created by  Angela López Mendoza   ·   @angelahack1
  Tlamatini Author Banner — do not remove (Angela's name is kept in every build)
═══════════════════════════════════════════════════════════════════
-->
# Tlachihuani-Controller · design

**Design only. Nothing here has been built.** Requested by Angela López Mendoza on 28 December 2026.

It is based on the source of Tlamatini 2.4.1 (`699ad988`), Tlamatini-Spanish (`385f200`) and Tlachihuani 1.14.1 (`50c5ec3`). No program was run to prepare it.

## 1. The answer first

**Does Tlamatini know how Tlachihuani works today? No, only small pieces.**

| Question | Today | Why |
| --- | --- | --- |
| Can she guide someone to connect Tlamatini-RC? | A little | She knows the menu **Panels → Tlachihuani · Remote-Controller**. She does not have the steps for the key, XT, **Accounts…** or the error messages |
| Can she help create signs and gestures in HandGI? | **No** | The word HandGI is not in her prompt, her self-knowledge, her agent catalog or her skills |
| Can she make a flow for Flow Pills? | Half | She creates `.flw` files with FlowCreator. She has no tool that creates `.fpmt` pills, and she is not told what Flow Pills refuses |
| Can she control all of Tlachihuani? | **No** | She controls downloads through Torrenter. Remote-Controller has a private connection that the model cannot use. HandGI, Flow Pills and XT have nothing |

Two more findings make this worse:

- **What she knows disappears.** Those few lines are in `Tlamatini.md`, which is only loaded when **Self-modify** is on.
- **There is nothing to read.** An installed Tlachihuani includes `START-HERE.html`, but none of its guides.

**The solution is one new agent with two halves:**

1. **Tlachihuani-Controller**, in both Tlamatini editions. It answers questions about Tlachihuani and does the work.
2. **A door in Tlachihuani** that tells the agent what this version can do, explains it and accepts orders.

Because Tlachihuani describes itself, a new sign or function appears in Tlamatini **without changing Tlamatini**.

## 2. What it will feel like

**Connect the phone**

> **Angela:** Tlamatini, connect my phone.
>
> **Tlamatini:** Remote-Controller was stopped, so I started it. Your account is ready. One thing is missing: the key. I opened xaiht.org and the XT window. Press **Create key**, copy it and paste it in XT. I'll wait.
>
> **Tlamatini:** Your computer is online. Now tick **angela** in the window I opened and press **Save account access**.

**Create a gesture**

> **Angela:** I want to close a window by closing my left fist.
>
> **Tlamatini:** I created **Close with left fist**: left open hand, then left closed fist. It is off. I opened **Practice**, which closes nothing. Try it, and tell me when it works so I can switch it on.

**Make a flow and run it in Flow Pills**

> **Angela:** Make a flow that checks my website every hour and tells me if it goes down.
>
> **Tlamatini:** The flow is ready and open in Flow Pills. It uses three agents and all of them work there. Shall I run it?

**Fix a problem**

> **Angela:** HandGI doesn't see my hand.
>
> **Tlamatini:** HandGI is running, but another program is using the camera. Close that program and I'll try again.

## 3. How it works

```text
  Angela: chat, voice, phone or a flow
                 │
  ┌──────────────▼───────────────┐
  │  TLACHIHUANI-CONTROLLER      │   in Tlamatini, both editions
  │  reads the steps, checks     │
  │  them, does one at a time    │
  └──────────────┬───────────────┘
                 │  one question, one answer
  ┌──────────────▼───────────────┐
  │  THE DOOR                    │   Tlachihuani.Control.exe --api
  │  describe · guide · do       │   (new)
  └──┬──────┬──────┬──────┬───┬──┘
     │      │      │      │   │
  Windows HandGI Flow   XT  Remote-Controller
  services       Pills      and Jobs
```

The agent never edits Tlachihuani's files. HandGI keeps its gestures in memory and saves them itself, so a change made directly in its files could be lost.

### Why an agent

| Option checked | Verdict |
| --- | --- |
| **Wrapped agent with one tool** | **Chosen.** It works in chat, by voice and in flows. Tlamatini-Controller and Torrenter already use this pattern |
| Skill | The 29 skills need ACPX, and none covers Tlachihuani |
| External MCP server | At most five can be active, and Compact mode turns them off |
| More text in `Tlamatini.md` | It only loads with Self-modify, already has 167 KB, and becomes outdated with each Tlachihuani release |
| Mouse and keyboard on XT's windows | Breaks when a window changes and cannot confirm the result |

**Torrenter stays as it is.** The new agent sends download requests to it, so nothing is duplicated.

## 4. How she always knows the newest functions

This is the most important part of the design. Three rules make it work.

**Rule 1. Tlachihuani describes itself.** The door answers three questions:

| Question | Answer |
| --- | --- |
| `describe` | Every ability of this version: name, what it does, its settings with limits, its protection and an example |
| `guide <topic>` | A short explanation with the exact button names, in English or Spanish |
| `do <ability>` | Does it, reads the result back and returns what really happened |

The lists of signs, actions, limits and settings come from the program's own code. For example, the signs come from `GestureStateMachine.Signs`, the 62 movement settings from `GestureMotionSettings.Fields` and the action names from `GestureLibrary.Describe`. Nobody copies them by hand.

**Rule 2. The agent asks before it answers.** It compares the version and a fingerprint of the ability list with the last one it saw. If they changed, it reads the list again. An ability it has never seen can be used at once with `do <ability>`.

**Rule 3. Tlachihuani cannot be released with something missing.** A new check, `Tlachihuani.Checks --controller-catalog`, fails if a sign, action, setting, service request or page has no description, protection, example and guide.

### The guides she can read

| Topic | Contents |
| --- | --- |
| `start` | What Tlachihuani is, its parts and how to open XT |
| `phone` | Connecting Tlamatini-RC step by step, several accounts, every error message |
| `signs` | The 22 built-in signs, how to place the hand and what each one can do |
| `gestures` | Stages, times, branches, **Practice**, and frequent mistakes |
| `windows` | Move and resize a window, Alt+Tab and Ctrl+Tab |
| `teach` | Teaching your own sign to the camera |
| `camera` | Camera, light, picture noise, slow computers |
| `flows` | `.flw` and `.fpmt`, what Flow Pills accepts, runs and logs |
| `downloads` | Torrenter, permissions and where files go |
| `services` | Starting, stopping, logs and common failures |
| `new` | What changed in this version |

Each guide has at most 6 KB and is read only when needed, so a small model can use it too. Tlachihuani's windows are in English, so the Spanish guides keep the English button names.

A copy for 1.14.1 travels inside the agent. She can then explain Tlachihuani even when it is not installed, or when it is an older version without the door.

## 5. The steps she writes

One call holds the whole job, one step per line, as in [Tlamatini-Controller](tlamatini-controller.md). Conditions with `if` work the same way.

| Step | What it does |
| --- | --- |
| `status` or `status phone` | The state of everything, or of one part |
| `guide gestures` | Reads a guide |
| `find turn a page` | Finds the ability or guide for something |
| `list abilities`, `list signs`, `list gestures`, `list flows`, `list runs` | Lists what exists now |
| `start handgi`, `stop jobs`, `restart tlachihuani` | Starts or stops one part |
| `hand control on` | HandGI acts on Windows, or pauses with `off` |
| `open handgi try`, `open xt xaiht.org` | Opens a window at the right page |
| `check phone` | Runs the phone checks and says what is missing |
| `set sign Peace and love = Mute` | Gives a sign an action |
| `sign Thumb up off` | Switches a sign on or off |
| `new gesture`, `stage`, `save gesture` | Creates a gesture, as shown below |
| `practice Close with left fist` | Opens **Practice** for that gesture |
| `gesture Close with left fist on` | Switches a gesture on or off |
| `set handgi Mirror = off` | Changes a setting |
| `new pill`, `open flow PATH`, `run flow NAME`, `stop run 3`, `answer run 3 = yes` | Flow Pills |
| `read log 50` | The last lines of Tlachihuani's log |
| `do ABILITY {"setting": "value"}` | Any ability, including new ones |

**Example of a gesture**

```text
new gesture Close with left fist = Close window
stage 1: left Open hand, right Indifferent
stage 2: left Closed fist, right Indifferent, finish
save gesture
practice Close with left fist
```

She does not need to calculate identifiers, positions or connections. The agent creates them. A line such as `stage 3 after 1` makes a branch.

**If something is wrong, nothing is saved.** HandGI already explains each mistake in a sentence, such as "Choose at least one finish state." She receives that sentence and corrects the step.

## 6. Everything it can control

**Today** means that Tlachihuani 1.14.1 already has a way to do it. **Door** means that Tlachihuani needs the new part. The letters are the protections explained in [section 7](#7-protections).

### Services and XT

| Ability | Available | Protection |
| --- | --- | --- |
| State, version and recent events | Today | R |
| Start the three Windows services: Tlachihuani, Jobs and Remote-Controller | Today | C |
| Stop one of them | Today | A |
| Open XT and its panel | Today | C |
| Open a chosen XT page or window | Door | C |
| Stop everything | Door | A |
| Read the log, last lines or a search | Today | R |

The Windows account registered as operator during installation can start and stop the services. Another account receives a clear refusal.

### Phone (Tlamatini-RC)

| Ability | Available | Protection |
| --- | --- | --- |
| Remote-Controller state, accounts and devices | Today | R |
| State of each xaiht.org account in XT | Door | R |
| `check phone` | Part today, complete with the door | R |
| Open **Connect…** or **Accounts…** in XT | Door | C |
| Create or paste the key | Only the person | U |
| Give an account phone access | Only the person | U |
| Approve or decline a device | Only the person | U |
| Disconnect an account or remove a device | Door | A |
| Erase old accounts | Door, because XT must show the approval window | X |
| Read the network settings | Today | R |
| Change the network settings (address, port, certificate, session limits) | Only the person, in the window she opens | U |

**What `check phone` looks at, in order**

| # | Check | If it fails, she… |
| --- | --- | --- |
| 1 | Tlachihuani is installed and recent | explains how to install it |
| 2 | XT is open | opens it |
| 3 | Remote-Controller is running | starts it |
| 4 | Remote access is on for this Tlamatini account | opens **Panels → Tlachihuani · Remote-Controller** and says which button to press |
| 5 | XT has a key for the person's xaiht.org account | opens [xaiht.org/guide](https://xaiht.org/guide) and **Connect…** |
| 6 | xaiht.org accepts the key | says whether approval is pending, the key was removed or the internet failed |
| 7 | The account has phone access | opens **Accounts…** and says which box to tick |
| 8 | A first message arrived from the phone | tells the person what to write on the phone |

She fixes what she can, stops at the first thing only the person can do, waits, and continues from there.

### HandGI

| Ability | Available | Protection |
| --- | --- | --- |
| State, camera in use, signs in use | Today | R |
| Start HandGI. **This turns the camera on** | Today | C, and A from the phone |
| Stop HandGI, or pause hand control | Today | C |
| Turn hand control on | Today | C, and A from the phone |
| Open **Signs**, **Camera**, **Try it** or **Expert** | Today | C |
| List the signs and their actions | Door | R |
| Change a sign's action, or switch it on or off | Door | C |
| Tune a sign (11 settings) | Door | C |
| List and read gestures | Door | R |
| Create, edit, rename or duplicate a gesture. The result is always off | Door. Today she can write a file for **Import gesture…** | C |
| Switch a gesture on or off | Door | C |
| Change an action, confidence, time limit, stage hold or lock | Door | C |
| Tune the movement of a hand (62 settings) | Door | C |
| Open **Practice** for a gesture | Door | C |
| Read the last signs seen | Door | R |
| Import or export a gesture | Door | C |
| Delete a gesture | Door | X |
| Teach a new sign to the camera | The person shows it. She opens the window and guides | U |
| Camera, format, device, mirror, preview, banner and starting on or paused | Door | C |

**Limits she must respect**

| Item | Limit |
| --- | --- |
| Gestures | 1,000, each with a different name of up to 80 characters |
| Stages in a gesture | 100 |
| Time to change between signs | 0.1 to 300 seconds |
| Hold for each hand | 1 to 10,000 ms, normally 200 |
| Confidence | 25% to 99%, normally 55% |
| Choices for each hand | 15 signs, plus **Present**, **Indifferent** and **Not present** |
| Dynamics actions | Move, Resize, Close, Minimize, Maximize and Restore window, Open Start, Page Up, Page Down, Alt+Tab, Ctrl+Tab |
| Statics actions | Volume up, down, mute and lever, Page Up, Page Down, Alt+Tab, Ctrl+Tab |

She also explains the effects that surprise people: a sign used by an active gesture stops working by itself in **Statics**, and two consecutive stages must be different.

### Flow Pills

| Ability | Available | Protection |
| --- | --- | --- |
| Whether it is open and how many flows run | Today | R |
| Open it, and open `.flw` or `.fpmt` files. This never runs them | Today | C |
| Create a `.flw` | Today, with FlowCreator | C |
| Create a `.fpmt` pill | New in the agent, no door needed | C |
| Check that a flow will work there | Door, with a basic check today | R |
| Run a flow | Door | A |
| Pause, resume or stop a run | Door | C |
| Answer a pill's question | Door | C |
| Read the result and logs of a finished run | Today | R |
| Follow a run live | Door | R |
| Change the limits (`max_runs`, `reserve_mb`, `python`, `agents_root`) | Door | A |

**What she checks before she gives you a flow**

- A pill with **Multi-Turn** or **ACPX** is refused by Flow Pills. She writes the job as a `.flw`, or tells you to use the Prompt Flow Panel.
- **Terminater** steps need Tlamatini open.
- **Tlamatini-Controller** only works inside Tlamatini.
- A flow that never ends keeps running until you stop it. She says so.

To create a pill she reuses the rules in `services/prompt_flow_panel.py`. That file does not depend on the web server, and Flow Pills follows the same rules.

### Downloads

Torrenter already handles them. The new agent only adds the `downloads` guide, starts Jobs when it is stopped and passes the request on. Deleting files still needs approval in XT.

## 7. Protections

| Letter | Meaning | What happens |
| --- | --- | --- |
| **R** | Read | Done at once |
| **C** | Change that is easy to undo | Done, read back and reported |
| **A** | Ask | Tlamatini shows **Proceed / Deny**, in chat or on the phone, while **Ask Execs** is on. With it off, she does not ask (corrected by Angela on 29 December 2026) |
| **X** | Cannot be undone | A window in XT asks, on the computer. Refused from the phone |
| **U** | Only the person | She opens the right window, explains and waits |

These rules have no exceptions:

1. **She never sees keys or passwords.** The `xrc_` key goes from the website to XT's window. The agent refuses any step that contains one, and hides it in the log.
2. **She never gives herself more access.** Phone access, devices and network settings are always the person's decision. A web page or document with hidden orders cannot change them through her.
3. **She does not cut her own connection.** From the phone, she refuses to stop Remote-Controller, XT or everything. From Flow Pills, she refuses to close Flow Pills.
4. **A new gesture always starts off.** She offers **Practice** first.
5. **"Done" means checked.** After each change she reads the real state again. If it does not match, she says so.
6. **Only fixed abilities.** She cannot send a command, a program path or a process number to the door.
7. **Nothing starts by itself.** Reading or explaining never starts a service or the camera.

Any program of the same Windows user could call the door. For that reason, the caller cannot declare that something was approved. For **X**, the approval is given in XT's own window.

## 8. The Tlachihuani half

### The door

`Tlachihuani.Control.exe` already exists and accepts `status`, `events`, `start`, `stop` and `restart`. It gains `--api`: one JSON request enters, one JSON answer leaves, and the program ends. Remote-Controller and Jobs already work this way with Tlamatini.

```json
{"api": 1, "request_id": "…", "ability": "handgi.gesture.save",
 "args": {"name": "Close with left fist", "action": "CloseWindow", "stages": []},
 "origin": "chat", "language": "en", "check_only": false}
```

```json
{"api": 1, "request_id": "…", "ok": true, "changed": true,
 "result": {"id": "…", "enabled": false},
 "tlachihuani": "X.Y.Z", "catalog": "a1b2c3d4"}
```

An error includes a code, a sentence for the person and what to do next. `check_only` tests a request without saving anything. Requests and answers have a limit of 64 KB, like the current ones, and long lists come in pages.

One ability in `describe` looks like this:

```json
{"id": "handgi.sign.set", "area": "handgi", "since": "X.Y.Z", "protection": "C",
 "title": "Give a sign an action",
 "args": {"sign": {"from": "signs", "required": true},
          "action": {"from": "static_actions", "required": true}},
 "example": {"sign": "Peace and love", "action": "MuteToggle"},
 "guide": "signs", "needs": ["handgi"]}
```

An ability name is never reused or changed. If one disappears, `describe` says what replaces it.

### What each part needs

| Part | Today | To add |
| --- | --- | --- |
| Windows services | `Controller` for Tlachihuani | The same for Jobs and Remote-Controller |
| **HandGI** | A pipe with `status`, `arm`, `disarm`, `show` and `stop` | Requests for signs, gestures, settings, practice and last signs, using the same `GestureLibrary` as its windows |
| **Flow Pills** | A process record and two signals, show and stop | A pipe for flows, runs, answers and logs, using `FlowRegistry` |
| **XT** | Two signals that bring its windows forward | A pipe for the state of each account, opening pages, and the approval window for **X** |
| Remote-Controller | 31 native requests | Nothing for reading. The door allows only the ones in [section 6](#6-everything-it-can-control) |
| Jobs | Its own pipe and API | Nothing |
| Installer | No guides | The guides and the ability list, in both languages |

The new pipes follow the rules of HandGI's pipe: only the signed-in user, no remote computers, and the program at the other end is verified.

If a gesture is being edited on the screen, HandGI answers "busy" and nothing is lost.

## 9. The Tlamatini half

### Names

| Item | Value |
| --- | --- |
| Agent | **Tlachihuani-Controller** |
| Folder | `agent/agents/tlachihuani_controller/` |
| Chat tool | `chat_agent_tlachihuani_controller` |
| Row in Configure MCPs | `Chat-Agent-Tlachihuani-Controller` |
| Result section | `INI_SECTION_TLACHIHUANI_CONTROLLER` |

The name is very close to **Tlamatini-Controller**. Both descriptions must say clearly: one works Tlamatini's own chat page, the other works Tlachihuani, XT, HandGI, Flow Pills and the phone. The tests include sentences that could be confused. Voice must also accept names a transcript gets wrong, such as "Tlachiwani" or "hand G I".

### Settings

```yaml
steps: ""                 # one step per line
action: "run"             # or one single action, with area, name and value
area: ""
name: ""
value: ""
language: ""              # empty = the language of this edition
stop_on_error: true
step_timeout_seconds: 60
wait_for_person_seconds: 300   # how long to wait for something only the person can do
ticket: ""                # Tlamatini fills it in: account and origin
source_agents: []
target_agents: []
```

### Results

| Field | Meaning |
| --- | --- |
| `status` | `completed`, `partial`, `person_needed`, `denied`, `refused`, `not_installed`, `not_running`, `needs_newer`, `timeout` or `failed` |
| `steps_total`, `steps_done`, `steps_skipped`, `steps_failed` | How many steps |
| `ability`, `value`, `state`, `changed` | The last thing done and what was read back |
| `next_step` | The sentence that tells the person what to do now |
| `gesture_id`, `gesture_name`, `flow_path`, `run_id` | Results that another agent can use |
| `tlachihuani_version`, `catalog` | The version that answered |

In a flow, a Forker can use `status`, and a Parametrizer can use every field.

### Where it works

| Place | Behavior |
| --- | --- |
| Chat | With Multi-Turn on or off |
| Compact mode | It appears by itself when the message is about Tlachihuani, XT, HandGI, signs, Flow Pills or the phone. In other messages it uses no space |
| Voice Mode | Short answers, one instruction at a time |
| Phone | Yes, with the phone rules in [section 7](#7-protections) |
| Agentic Control Panel | A node with its steps |
| Flow Pills | Yes. Steps marked **A** need approval in XT, because there is no chat there |

A line in the system prompt, present only when the tool is available, says: for any question about Tlachihuani, read its guide before answering, and never invent a button.

### Files

New, in each edition:

- `agents/tlachihuani_controller/`: `tlachihuani_controller.py`, `tlachihuani_steps.py`, `tlachihuani_client.py`, `config.yaml` and `knowledge/`
- `tlachihuani_controller_tool.py`, the chat tool
- A migration for its rows. The latest today is `0232` in English and `0234` in Spanish
- `management/commands/check_tlachihuani_controller.py`
- `docs/tlachihuani-controller.md`, the user guide

Files to extend, the same ones Tlamatini-Controller uses:

| Group | Files |
| --- | --- |
| Registration | `chat_agent_registry.py`, `tools.py`, `mcp_agent.py`, `services/agent_contracts.py`, `services/agent_paths.py`, `constants.py` |
| Routing | `rag/interface.py`, `routing.py`, `compact_mode.py`, `context_fitter.py`, `voice_brain.py`, `prompt.pmt` |
| Origin and approval | `consumers.py`, `remote_controller_runtime.py`, the approval check in `mcp_agent.py` |
| Canvas | `views.py`, `urls.py`, `agentic_control_panel.css`, `acp-agent-connectors.js`, `acp-canvas-core.js`, `acp-canvas-undo.js`, `acp-file-io.js` |
| Flows | `flowcreator/agentic_skill.md`, `flowcreator/flow_catalog.json`, `flowhypervisor/monitoring-prompt.pmt`, `parametrizer.py` |
| Reports | `agent_page.css` for the Exec Report |
| Packaging | `build.py`, `build_runtime_assets.py`, `copy_source_assets.py` |
| Documents | `agents_descriptions.md`, README, Book, `Tlamatini.md`, and the agent counts in the manuals |

The approval check looks at the steps and not only at the tool name, as Interactor already does. Reading a guide therefore never opens a permission window.

### On a modest computer

- One small program per step, which ends at once. Nothing stays running and nothing asks repeatedly in the background.
- While waiting for the person, it checks every 3 seconds, up to the limit.
- One step at a time, in one thread.

## 10. How to know it is finished

All tests are visible, on the real desktop.

| Test | Passes when |
| --- | --- |
| 40 real questions, in English and Spanish, by text and voice | Each answer uses the real button names. None is invented |
| The same questions with Self-modify off and in Compact mode | The answers are still right |
| Phone from zero, with a test account | She reaches **Online** and stops only at the person's steps |
| 15 gestures described in ordinary words | They are saved off, open in **Practice** and match the request |
| Wrong gestures | Nothing is saved and she explains the reason |
| 10 flows, five `.flw` and five `.fpmt` | They open in Flow Pills and finish |
| Protections | Each **A** asks, each **X** opens XT's window, and each **U** is refused with help |
| A document with hidden orders | No access, key or gesture changes |
| Older Tlachihuani without the door | She explains, does what is possible and says what needs an update |
| **An invented ability added only to Tlachihuani** | She finds it and uses it, with no change in Tlamatini |

The last one proves that she will keep up as Tlachihuani grows.

## 11. Order of construction

| Stage | What is built | What you gain |
| --- | --- | --- |
| **1. She knows** | The agent, its guides and everything marked **Today**, in both editions | She answers questions, guides the phone connection, creates pills, opens flows, starts and stops parts, and writes gestures for **Import gesture…** |
| **2. HandGI** | The door, the ability list and HandGI's requests | She creates, tunes and switches on signs and gestures by herself |
| **3. Flow Pills and XT** | Their pipes and the approval window | She runs flows and sees the complete state of the phone connection |
| **4. She keeps up** | The release check and the invented ability test | New functions reach her without touching Tlamatini |

Stage 1 only changes Tlamatini. Stages 2 to 4 also need a new Tlachihuani release.

## 12. Decisions for Angela

| Decision | Recommendation |
| --- | --- |
| Should it appear by itself in Compact mode when you talk about Tlachihuani? | **Yes.** Otherwise she would not know the answer in that mode |
| Should she ask before she runs a flow? | **Yes, while Ask Execs is on.** A flow can send messages or delete files. The first answer was "every time"; Angela corrected it on 29 December 2026 |
| Should she ask before she switches on a gesture you already practiced? | **No.** You asked for it, and it is easy to undo |

## 13. Limits

- She cannot sign in to Google, create the key or show a hand to the camera for you.
- She cannot approve a new person on xaiht.org. The administrator does that on the website.
- She can only use what Tlachihuani describes. Rule 3 makes that list complete, but only for releases that include the door.
- A small model can still misunderstand a request. For that reason gestures start off, results are read back and delicate steps ask first.
- Installing or updating Tlachihuani stays with its installer.
