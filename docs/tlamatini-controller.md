# Tlamatini-Controller

Tlamatini-Controller works Tlamatini's own chat page for you. It ticks checkboxes, opens menus, fills in dialogs, presses buttons and reads what appears. Ask for it in plain words:

> Tlamatini, please activate your Multi-turn checkbox, then check your Usage credits in the About menu. If the credits are more than 100, set the model Kimi-k3.1:cloud as the Chained reasoning model in Config > Models.

That request becomes three steps in one call:

```text
set checkbox Multi-turn = on
read usage
set model Chained reasoning = Kimi-k3.1:cloud if credits > 100
```

## Where you can use it

For voice or text requests, choose a model that supports tool calls in Config → Models.

| Place | How |
| --- | --- |
| Chat | Tlamatini calls it by herself (`chat_agent_tlamatini_controller`). It works with every checkbox off, with Multi-turn on or off, and in Compact mode |
| Voice Mode | Say it: "Tick Multi-Turn" or "Hide your canvas". She works her page by voice too, with Multi-turn on or off |
| Agentic Control Panel | Drag **Tlamatini-Controller** onto the canvas and write your steps in its dialog |
| Flow Pills (Tlachihuani) | Not available. The agent only works while Tlamatini is running |

It is always available in the chat. Unticking its rows in Config > Configure Agents or Configure MCPs does not remove it, and they come back ticked.

## Steps

Write one step per line. Names are the words you see on the page; upper and lower case do not matter.

| Step | What it does |
| --- | --- |
| `set checkbox Multi-turn = on` | Ticks, unticks or switches a checkbox (`on`, `off`, `toggle`) |
| `read checkbox ACPX` | Reads a checkbox |
| `open menu Config > Models` | Opens any menu entry |
| `set model Chained reasoning = Kimi-k3.1:cloud` | Changes a model in Config > Models, saves, and reads it back |
| `read model Chained reasoning` | Reads a model |
| `read usage` | Reads the credits, the allowance and the refill date in About > Usage |
| `set field <field> = <value>` | Fills in a field, list or checkbox of the open dialog |
| `press Save` | Presses a button of the page or of the open dialog |
| `read dialog` | Reads the open dialog |
| `close` | Closes the open dialog |
| `set context directory = <path>` | Loads a folder as context (`file` and `clear` also work) |
| `send message = <text>` | Writes a message in the chat and sends it |
| `read state` | Reads the checkboxes, the models in use and what is open |
| `list controls` | Lists every checkbox, menu entry and button it can use now |
| `wait idle` | Waits until Tlamatini has finished answering |
| `wait 5` | Waits that many seconds |

### Conditions

A false condition skips the step without an error. The controller reads any missing credit, checkbox or model value first. For messages and fields, put the condition first, as in `if credits > 100 then send message Hello`. A trailing condition becomes part of the text.

```text
read usage
set model Chained reasoning = Kimi-k3.1:cloud if credits > 100
set checkbox ACPX = off if checkbox Multi-turn is off
```

## Settings

| Setting | Default | Meaning |
| --- | --- | --- |
| `steps` | empty | Your steps, one per line |
| `action` | `run` | Single action when `steps` is empty |
| `name`, `value` | Empty | Name and value for that action |
| `stop_on_error` | `true` | Stop at the first step that fails |
| `step_timeout_seconds` | `60` | Longest wait for one step |
| `page_wait_seconds` | `30` | Longest wait for a chat page |
| `open_page` | `true` | Open the chat page if there is none |
| `target_user` | empty | The account to work in. Needed in a flow when several accounts are connected |

## Results

`DONE` means the controller checked the result on the page. `SCHEDULED` means the action is queued for after the reply. Check `steps_scheduled` before confirming a change, even when the overall status is `completed`.

| `status` | Meaning |
| --- | --- |
| `completed` | Each step ran, was scheduled or was skipped by its condition |
| `partial` | Some steps are done and at least one is not |
| `refused` | Check the reason. The chat page may be unavailable, the account unknown or ambiguous, the session ticket invalid or the step disallowed. |
| `operator_required` | The page is waiting for you |
| `timeout` | A step took longer than its limit |
| `failed` | A step could not be done. The message says why |

In a flow, a Forker can use `status`, and a Parametrizer can use `credits_available`, `model`, `checkbox`, `value` and the other fields of `INI_SECTION_TLAMATINI_CONTROLLER`.

### With Parametrizer

**From Tlamatini-Controller to another agent.** Connect Tlamatini-Controller → Parametrizer → the other agent, and map any field of the result, for example `credits_available` or `model`. `model` and `checkbox` hold only the last value that was read or set.

**From another agent to Tlamatini-Controller.** Write a marker such as `{model}` in `steps` and map a field to it:

```text
set model Chained reasoning = {model}
send message {text}
```

- The value stays text. A line break or a `;` inside it never becomes another step.
- A marker alone on its line takes whole steps. Use it only when you trust the agent that writes them.
- You can also leave `steps` empty, choose an `action`, and map fields to `name` and `value`.
- `{{credits}}`, with two braces, is the agent's own variable. Parametrizer leaves it as it is. A model that a step read or set is `{{model.chained_reasoning}}`, and a checkbox is `{{checkbox.multi_turn}}`.

## What it does not do

- It never writes passwords or keys, and never reads them.
- It never answers a permission request. You decide those.
- In the chat, it only works in the page of the account that asked.
- Some steps would end the request that is running, such as Reconnect or Logout. It does those after the answer.

## How it works

The agent does not open a second browser and does not guess positions on the screen. A small script in the chat page presses the page's own controls and confirms each result. The agent sends one step, waits for the confirmation, then sends the next, all in a single thread.

| Piece | File |
| --- | --- |
| Agent and its step reader | `agent/agents/tlamatini_controller/tlamatini_controller.py`, `controller_steps.py` |
| Chat tool | `agent/tlamatini_controller_tool.py` |
| Page script | `agent/static/agent/js/tlamatini_controller.js` |
| Connection between them | `agent/controller_hub.py`, `controller_consumer.py` (`ws/tlamatini-controller/`), `controller_views.py` (`/agent/tlamatini_controller/api/`) |
| Build check | `agent/management/commands/check_tlamatini_controller.py` |

Rules to keep when you change it:

1. The access token lives only in the environment of the running Tlamatini. It is never written to a file, so another program such as Flow Pills cannot use the agent.
2. The API answers only to this computer, and a chat page can only connect with its signed-in session.
3. A chat call carries a ticket for one account. A flow without `target_user` is refused when several accounts are connected.
4. `compact_mode.ALWAYS_ON_TOOLS` and `ALWAYS_ON_AGENTS` keep it available. Do not put it behind a checkbox.
5. The agent stays in one thread and waits for each step.
6. A step counts as done only after the page confirms it.
