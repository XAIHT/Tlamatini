# Run flows in Flow Pills

Flow Pills lists each run separately in one shared window.
Open it: **XT → Flow Pills…**.

## Two kinds of files

- **.flw**: a flow of agents from Tlamatini's **Agentic Control Panel**.
- **.fpmt**: a flow pill, a list of prompts from Tlamatini's **Prompt Flow Panel**.

## Run one

1. Press **Open…** (Ctrl+O) or drop the file on the window. Opening never runs it.
2. Press **Run** (F5).
3. Watch it: **RUNS** lists each run and **LOGS** shows what each agent says.
4. **Pause** and **Resume** when you need. **Stop** is Shift+F5.

If a pill asks you something, the **Reply** bar appears at the bottom: write the answer and press Enter, or choose **Yes** or **No**.

## Make a pill with Tlamatini

Tell her what it must do, for example: "make a pill that asks me for a topic, writes a summary and then translates it". She saves the .fpmt file and opens it in Flow Pills without running it. With **Ask Execs** on, she asks you before running one.

A pill can: send a prompt, wait some seconds, ask you a question, decide **Yes** or **No**, and clean its history. `{{last_output}}` puts the previous answer into the next prompt.

A pill cannot use Multi-Turn or ACPX in Flow Pills. For work with tools, make a .flw flow.

## What it needs

- Tlamatini installed, because the agents and the models are hers. It does not have to be open, except for flows with **Terminater**.
- For pills, the Ollama models of Tlamatini.

## Limits

The default limit is 256 concurrent runs (adjustable from 1 to 4096). Flow Pills uses an estimate of 192 MiB plus the Windows reserve when deciding whether another agent flow can start. The first run and prompt pills skip that check, but a waiting run ahead of them can delay the queue. To change the limit and reserve, close Flow Pills, then edit `max_runs` and `reserve_mb` in %LOCALAPPDATA%\XAIHT\Tlachihuani\FlowPills\settings.json.

## Close the window

If something is running it asks: **Keep running**, **Stop and close** or **Cancel**.

## If a flow is refused

The message says why: an agent this Tlamatini does not have, a pill with Multi-Turn, or a damaged file. Fix it in Tlamatini, save it and open it again.
