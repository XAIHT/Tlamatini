# Steering — talk to Tlamatini while she works

> Latest released version: **[v1.102.0-beta.1](changes/2026-12-05-v1.102.0-beta.1.md)**.

> **Added on 1 December 2026 and released in v1.100.0.** The unit tests pass and the visible
> suite passed 22 of 22 in both editions. See the [change record](changes/2026-12-01-steering.md).

## Using it

While Tlamatini works on a request, the message box stays open. Its placeholder says
*"Tlamatini is working. Type here, then press Enter or click Steer to steer her. Type stop to
cancel."* A **✍ Steer** button stands beside **Cancel** for as long as she works: it is dimmed
while the box is empty and lights up as soon as you type. It does exactly what Enter does. The
**Cancel** button stays where it is and works as before.

1. Type a correction, an addition or a new detail, and press **Enter** or click **Steer**.
2. A small chip above the message box shows your message while it waits.
3. What happens next depends on **Multi-Turn**:

| Toolbar | The chip says | What she does |
|---|---|---|
| **Multi-Turn on** | *Waiting: she reads it at her next step.* | She reads it at her next step and adjusts her work. Your message then appears in the chat with a **✍ read while working (step N)** badge, and her answer says what she changed. A message that arrives while she is writing her final answer gets one more step, so it is never lost. |
| **Multi-Turn off** | *Waiting: she answers it right after this reply.* | A one-shot answer has no steps. When the current answer is out, your message runs as the next request. Several waiting messages go together, as one request. |

| You type | What happens |
|---|---|
| **stop** alone (or *cancel*, *abort*, *halt*), then Enter or **Steer** | Cancels the request at once, like the **Cancel** button, without the confirmation dialog. |
| A longer sentence that contains "stop" | An ordinary message: *"stop the email part"* is read as an instruction. |
| Enter on an empty box | Nothing. |
| **Steer** on an empty box | Nothing is sent; a short note asks you to type your message first. |

**Cancel gives your words back.** Messages that were still waiting are not sent: they go back
into the message box, ahead of anything you were typing, with the note *"Not sent: the
request was cancelled. Your words are back in the message box."*

**Up to 32 messages can wait** for one request. Past that she answers *"I already have many
messages from you waiting..."* and the words go back into the message box.

**A message she read stays in the chat history,** like any message you send, so later answers
can keep following it. If it was meant only for that request, remove it with its **Drop**
button.

## Where it works

* The desktop chat page, while a request runs, with or without Multi-Turn.
* During **Explain selection** the explanation has no steps: what you type waits and runs
  right after it.
* Not while a context is loading: the message box stays locked, as before.
* Not from the phone (xaiht.org → Tlamatini-RC): a phone request keeps its single question and
  its single answer.

## How it works (maintainers)

```text
browser: chat_steering.js — the open message box, chips, notes, words given back
   │  {type: "steer", message, steer_id, toolbar flags} on the existing /ws/agent/ socket
   ▼
agent/consumers.py  AgentConsumer._route_steer() → steering.SteerBox, one per account,
   │                opened in queue_llm_retrieval() for as long as the account's request runs
   ├── Multi-Turn: mcp_agent.MultiTurnToolAgentExecutor._read_steers()
   │      at the start of every step, and once more before the final answer
   │      → the model reads "[A MESSAGE FROM THE USER, typed while you were working ...]"
   │      → the message is saved to the history; the page gets steer-update "read"
   └── one-shot: AgentConsumer._run_steer_followups()
          when the answer is out → the waiting messages run as ONE next request
```

| File | Role |
|---|---|
| `agent/steering.py` | The per-account box: queue, atomic reads, stop words, the text the model reads (standard library only) |
| `agent/consumers.py` | Opens and closes the box around a request, routes typed messages, runs the follow-up request, gives words back on Cancel |
| `agent/mcp_agent.py` | `_read_steers()`: reads the box at every step and before the final answer |
| `agent/remote_controller_runtime.py` | `STEERING = False` for phone requests |
| `agent/constants.py` | `MSG_STEER_QUEUE_FULL` |
| `static/agent/js/chat_steering.js` | The open box, Enter, the Steer button, chips, notes, words given back, the read badge |
| `static/agent/css/chat_steering.css` | Chips, notes, the open box's outline, the Steer button and the wider button row, the badge |
| `templates/agent/agent_page.html` | `#chat-steer-button`, beside `#chat-message-submit`, hidden until a request runs |
| `static/agent/js/agent_page_state.js` | A lost connection closes the open box and hides the Steer button |
| `static/agent/js/agent_page_init.js` | `cancelCurrentRequest()`, shared by the Cancel button and a typed stop; `TlamatiniChat.cancelRun()` |
| `static/agent/js/agent_page_chat.js` | Enter routing, `steer-update` frames, the card of a read message |
| `agent/test_steering.py` | The box, stop words, the executor, the consumer, the page contracts |
| `.claude/skills/tlamatini-daily-chat-test/harness/steering_visible.py` | The visible suite |

The server answers with `steer-update` frames:

| state | Meaning |
|---|---|
| `queued` | Waiting; `when` is `step` (Multi-Turn) or `next` (one-shot) |
| `read` | Read at a step; carries `step` and the saved card's `message_id` |
| `next` | Sent as the next request (`steer_ids`) |
| `dropped` | Cancel: not sent, the words go back (`steers`) |
| `returned` | The request ended with messages nobody read: the words go back |
| `refused` | The queue was full: the words go back, `reason` says why |

## Contracts — do not weaken

1. One box per account, open only while that account's chat request runs
   (`AgentConsumer.queue_llm_retrieval`). Phone requests never open one
   (`RemoteConsumer.STEERING = False`).
2. Every message is used exactly once: read at a step, sent as the next request, or given
   back. Every drain is atomic, and `close_if_empty()` checks and closes in one step, so a
   message cannot slip in between.
3. No message is lost: the read before the final answer gives a late message one more step;
   messages left when a one-shot answer ends run next; a message that reaches a box that has
   just closed runs as an ordinary request.
4. The busy page is unchanged: the card of a read message is drawn render-only, so the button
   never turns from Cancel to Send early; the message box opens only for requests, never for
   context loading; `#steer-queue` counts in the composer height (`computeFormMinHeight()` and
   its ResizeObserver). The **Steer** button shows only while the box is open and only adds a
   second way to send what Enter sends: Cancel keeps its place, its label and its confirmation.
   Its dimmed state is `aria-disabled`, so it stays focusable and a click explains itself.
5. A stop word cancels only when it is the whole message (case and closing punctuation are
   ignored).
6. `agent/steering.py` uses the standard library only and never raises into a caller; a failed
   read notice is logged and the request goes on.
7. The text the model reads stays in English in both editions, like the executor's other notes.
8. Frozen builds: `agent.steering` is named in `_FROZEN_REQUIRED_AGENT_MODULES` and as a hidden
   import; `chat_steering.js` and `chat_steering.css` are in `REQUIRED_STATIC`.

## Limits

* A waiting message cannot be edited or withdrawn on its own; Cancel gives all of them back.
* No steering from the phone, and none while a context loads.
* A message she read stays in the history (see *Using it*).

## Checks

* Unit tests (visible console): `python Tlamatini/manage.py test agent.test_steering`
* Visible suite (headed Chrome, Shoter photos), four runs and 26 checks:
  `python .claude/skills/tlamatini-daily-chat-test/harness/steering_visible.py` — 26 of 26 on
  6 December 2026 in both editions, with the Steer button (22 of 22 on 1 December 2026, before
  it). Runs 1 and 4 send with Enter, runs 2 and 3 with the Steer button. It starts a fresh
  source server on :8001 and needs Ollama: without it, it stops before Chrome opens, with exit
  code 4 and the reason.
* After changing `chat_steering.js` or the other chat scripts, run
  `python Tlamatini/manage.py collectstatic --noinput`: `test_terminater_reliability` compares
  the collected copy of `agent_page_chat.js` with the source.
