# Tlachihuani-Controller

Tlachihuani-Controller knows Tlachihuani and works it for you. Ask Tlamatini in your own words, by text or by voice:

> How do I use Tlamatini from my phone?
>
> Make a gesture that closes the window when I close my fist.
>
> Make a flow for Flow Pills that asks me for a topic and writes a summary.

She answers with the real names of the buttons, one instruction at a time, and she does the parts that a program may do.

## Where you can use it

| Place | How |
| --- | --- |
| Chat | Tlamatini calls it by herself (`chat_agent_tlachihuani_controller`), with Multi-Turn on or off. In Compact mode it appears when your message is about Tlachihuani |
| Voice Mode | Say it: "Connect my phone" or "Pause hand control" |
| Agentic Control Panel | Drag **Tlachihuani-Controller** onto the canvas and write your steps in its dialog |
| Flow Pills | A `.flw` flow may use it |

Outside Compact mode you can switch it off in **Config ▸ Configure Agents** or **Config ▸ Configure MCPs**. For voice or text requests, choose a model that supports tool calls in **Config ▸ Models**.

## Steps

Write one step per line. Upper and lower case do not matter.

| Step | What it does |
| --- | --- |
| `status`, `status phone` | Reads what is running, or one part: `phone`, `handgi`, `flows`, `services` |
| `guide phone` | Reads a guide with the real button names: `start`, `phone`, `signs`, `gestures`, `windows`, `teach`, `camera`, `flows`, `downloads`, `services`, `new` |
| `find turn a page` | Finds the guide or the ability for something |
| `list abilities` | Lists everything it can do. Also `list signs`, `gestures`, `actions`, `flows`, `runs` |
| `check phone` | Checks each part of the phone connection and changes nothing |
| `connect phone` | Opens the right window for the first part that is missing, then says what to do |
| `start handgi`, `stop jobs`, `restart remote-controller` | Starts, stops or restarts a part |
| `hand control off` | Pauses what your hands do. The camera stays on |
| `open handgi signs`, `open xt xaiht.org` | Opens a window at the right page |
| `set sign Open hand = Page Down`, `sign Open hand on` | Changes what one sign does |
| `practice Close it`, `gesture Close it on` | Opens Practice for a gesture, or switches it on |
| `open flow C:/Flows/report.flw` | Opens a flow in Flow Pills without running it |
| `run flow report`, `stop run 1` | Runs or stops a flow. With Ask Execs on, Tlamatini asks before starting it |
| `read log 40` | Reads the last lines of Tlachihuani's log |
| `do ABILITY {"setting": "value"}` | Uses any ability of the list by its name |
| `wait 5` | Waits that many seconds |

Conditions work too: `if phone.state == missing: connect phone`, and then `else: guide flows`.

### A new gesture

```text
new gesture Close it = close window
stage 1: right open hand
stage 2: right closed fist, finish
save gesture
```

A new gesture is always saved **switched off**. Try it in **Practice** first.

### A new flow pill

```text
new pill Topic summary
ask person: What topic?
prompt: Write a short summary about {{last_output}}
save pill
```

## What it asks and what it never does

- **With Ask Execs on**, Tlamatini offers **Proceed** and **Deny** before she runs a flow, stops a service, closes Flow Pills or removes a connection. Turning it off skips that chat prompt. Approvals in XT still apply.
- **From your phone**, with Ask Execs on, she also asks before she turns the camera on. She never cuts the connection you are using.
- **Things that cannot be undone** (deleting a gesture, erasing old accounts) are approved in XT's own window, on the computer.
- **It never reads, types or keeps** passwords or computer keys (`xrc_…`). You paste them yourself.
- **The agent cannot grant itself access.** You allow accounts and approve devices.
- To control the chat page, use [Tlamatini-Controller](tlamatini-controller.md).

## Torrenter downloads

Use [Torrenter](torrenter.md) to manage downloads. Tlachihuani-Controller can show the instructions (`guide downloads`), check the services (`status services`) and open the erasure review window.

Choose **Remove record** to keep all the files. To delete files, keep the record and choose [**Erase files…**](torrenter.md#file-erasure) in Torrenter Workspace.

[Tlachihuani 1.15.1](https://github.com/XAIHT/Tlachihuani/blob/v1.15.1/docs/releases/v1.15.1.md), released on 1 January 2027, shows each working and delivered copy separately in XT. You have two minutes to check the job ID and each copy’s full path and size in bytes. Only choose **Authorize erasure** on the PC if you want to delete every listed copy. A chat reply or phone request cannot grant that approval.

## What depends on your Tlachihuani

The agent reads the ability list of the Tlachihuani on this computer. With one that does not have that list, these already work: the guides, `status`, `check phone`, the services, `start handgi`, `hand control`, opening windows, opening flows and writing gesture and pill files. For the rest she tells you where the button is (`needs_newer`).

The installed version determines which actions the agent can perform. Tlamatini also carries its own copies of the guides and ability list. Keep those copies in sync with Tlachihuani when its controls change.

## Results

| `status` | Meaning |
| --- | --- |
| `completed` | Every step was done, or skipped by its condition |
| `partial` | Some steps are done and at least one is not |
| `person_needed` | The next part is yours. `next_step` says which |
| `not_installed` | Tlachihuani is not on this computer |
| `not_running` | The part it needs is closed |
| `needs_newer` | This Tlachihuani cannot do it from here. `next_step` says where the button is |
| `denied` | You pressed Deny, or nobody answered |
| `refused` | It never does that, or the step is not written correctly |
| `timeout`, `failed` | It took too long, or it did not work. The message says why |

In a flow, a Forker can use `status`, and a Parametrizer can use `state`, `next_step`, `flow_path`, `gesture_name`, `run_id` and the other fields of `INI_SECTION_TLACHIHUANI_CONTROLLER`.

### With Parametrizer

**From Tlachihuani-Controller to another agent.** Connect Tlachihuani-Controller → Parametrizer → the other agent, and map any field of the result, for example `status` or `flow_path`. The full answer is `response_body`.

For example, to save what she answers in a file, give File-Creator this `content` and map two fields to it:

```text
Status: {status}
{body}
```

| Field from Tlachihuani-Controller | Setting of File-Creator | Marker |
| --- | --- | --- |
| `status` | `content` | `{status}` |
| `response_body` | `content` | `{body}` |

**From another agent to Tlachihuani-Controller.** Write a marker such as `{text}` in `steps` and map a field to it:

```text
new pill Report
prompt: Summarize this: {text}
save pill
```

- The value stays text. A line break or a `;` inside it never becomes another step.
- A marker alone on its line takes whole steps. Use it only when you trust the agent that writes them.
- You can also leave `steps` empty, choose an `action`, and map fields to `area`, `name` and `value`. That is always one step.
- A computer key is refused, also when another agent sends it.

## Settings

| Setting | Default | Meaning |
| --- | --- | --- |
| `steps` | empty | Your steps, one per line |
| `action`, `area`, `name`, `value` | `run`, empty | One single step when `steps` is empty |
| `language` | empty | `en` or `es` for the guides. Empty uses the language of this Tlamatini |
| `stop_on_error` | `true` | Stop at the first step that fails |
| `step_timeout_seconds` | `60` | Longest wait for one step |
| `wait_for_person_seconds` | `300` | Longest wait for something only you can do. `0` does not wait |
| `ticket` | empty | Tlamatini fills it in from the chat. Leave it empty |

New files go to `Templates\Tlachihuani`, and an existing file is never replaced.

## How it works

| Piece | File |
| --- | --- |
| Agent | `agent/agents/tlachihuani_controller/tlachihuani_controller.py` |
| Step language, shared with the chat | `tlachihuani_steps.py` |
| Everything that touches Tlachihuani | `tlachihuani_client.py` |
| Gestures and pills written as files | `tlachihuani_gestures.py`, `tlachihuani_pills.py` |
| Ability list and guides in English and Spanish | `knowledge/catalog.json`, `knowledge/en`, `knowledge/es` |
| Chat tool, topic words, permission and ticket | `agent/tlachihuani_controller_tool.py` |
| Build check | `agent/management/commands/check_tlachihuani_controller.py` |

Rules to keep when you change it:

1. `tlachihuani_controller_tool.py` is the one definition of a message about Tlachihuani. The chat, the voice and Compact mode all use it.
2. The tool itself asks for permission. The caller can never declare that something was approved.
3. The ticket is good for the exact steps that were approved, in this running Tlamatini.
4. Every ability in the list has a protection (`R` read, `C` change, `A` ask first, `X` XT's own window, `U` only the person) and a guide. An ability without one is treated as `A`.
5. An ability's name is never given another meaning.
6. The agent reads the state again after each change and reports what it saw.
7. A guide only names buttons that exist. Change it when Tlachihuani changes.

8. The build check never uses the Tlachihuani installed on the computer. It works in its own folder and fails if it finds another one.
